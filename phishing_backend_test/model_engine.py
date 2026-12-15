import os
import sys
import io
import re
import json
import math
import logging
import threading
import importlib
from pathlib import Path

# Configure the Windows environment BEFORE Spark is initialised.
BASE = Path(
    r"C:\Users\dell\Downloads\Phishing dataset V2.0\Phishing dataset"
)

# Scripts run inside Docker (fit_fusion.py) point BASE at the mounted project.
if os.environ.get("PHISHGUARD_BASE"):
    BASE = Path(os.environ["PHISHGUARD_BASE"])

HADOOP_HOME = Path(r"C:\hadoop")
JAVA_HOME = Path(r"C:\Program Files\jdk-17")

if HADOOP_HOME.exists():
    os.environ["HADOOP_HOME"] = str(HADOOP_HOME)
    os.environ["PATH"] = (
        str(HADOOP_HOME / "bin")
        + os.pathsep
        + os.environ.get("PATH", "")
    )

if JAVA_HOME.exists():
    os.environ["JAVA_HOME"] = str(JAVA_HOME)

os.environ["PYSPARK_PYTHON"] = sys.executable
os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable
os.environ["SPARK_LOCAL_IP"] = "127.0.0.1"

import torch
from torch import nn
from torchvision import models, transforms
from PIL import Image, ImageOps, UnidentifiedImageError
from bs4 import BeautifulSoup
from fastapi import HTTPException, UploadFile

from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.ml import PipelineModel

# --------------------------------------------------
# Project paths
# --------------------------------------------------

HERE = Path(__file__).resolve().parent

# The domain-only model (train_zenodo_host_model.py) replaces
# url_live_gbt_api, which had learned "URL has a path => phishing"
# because every Zenodo legitimate URL is a bare home page.
ZENODO_URL_HOST_MODEL_DIR = (
    BASE / "model_results"
    / "02_url_network"
    / "url_host_gbt_api"
)

ZENODO_URL_LEGACY_MODEL_DIR = (
    BASE / "model_results"
    / "02_url_network"
    / "url_live_gbt_api"
)

ZENODO_URL_USES_HOST_MODEL = ZENODO_URL_HOST_MODEL_DIR.exists()

ZENODO_URL_MODEL_DIR = (
    ZENODO_URL_HOST_MODEL_DIR
    if ZENODO_URL_USES_HOST_MODEL
    else ZENODO_URL_LEGACY_MODEL_DIR
)

IMAGE_DIR = BASE / "model_results" / "03_screenshot_mobilenet"
IMAGE_MODEL_FILE = IMAGE_DIR / "mobilenetv3_small_best.pt"
IMAGE_CONFIG_FILE = IMAGE_DIR / "image_model_config.json"  # optional

PHISH360 = BASE / "phish360_output"

PHISH360_URL_MODEL_DIR = PHISH360 / "models" / "url"
PHISH360_URL_CONFIG_FILE = PHISH360 / "url_model_config.json"

PHISH360_HTML_MODEL_DIR = PHISH360 / "models" / "html"
# Length-robust text model (train_text_model_v2.py), used when it exists.
PHISH360_HTML_V2_DIR = PHISH360 / "models" / "html_v2"
if PHISH360_HTML_V2_DIR.exists():
    PHISH360_HTML_MODEL_DIR = PHISH360_HTML_V2_DIR
PHISH360_HTML_CONFIG_FILE = PHISH360 / "html_model_config.json"

FUSION_CONFIG_FILE = (
    BASE / "hierarchical_fusion_output"
    / "hierarchical_fusion_config.json"
)

# --------------------------------------------------
# Runtime settings
# --------------------------------------------------

SPARK_DRIVER_MEMORY = "2g"

MAX_URL_CHARS = 4096
# Starlette refuses form fields above about 1 MB, whatever the value here.
MAX_TEXT_CHARS = 400_000
MAX_HTML_CHARS = 800_000
MAX_IMAGE_BYTES = 8 * 1024 * 1024

# Notebook 04 kept the first 100 000 characters of the page text.
NOTEBOOK_04_TEXT_LIMIT = 100_000

# Refuse decompression bombs (about 50 megapixels).
MAX_IMAGE_PIXELS = 50_000_000
Image.MAX_IMAGE_PIXELS = MAX_IMAGE_PIXELS

# Error messages kept in /health are cut to this length
# (the full text is written to the terminal log).
MAX_ERROR_CHARS = 1200

IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]

LABELS = {0: "legitimate", 1: "phishing"}

PROBE_URL = "https://www.example.com/login?user=1"

FUSION_STATUS_VALIDATED = "validation_fitted"

logger = logging.getLogger("phishing_backend")

MODEL_NAMES = [
    "zenodo_url",
    "zenodo_image",
    "phish360_url",
    "phish360_html"
]

# --------------------------------------------------
# Loaded models (filled once, when this module is imported)
# --------------------------------------------------

STATE = {
    "spark": None,
    "zenodo_url_model": None,
    "zenodo_url_extractor": None,
    "zenodo_image_model": None,
    "zenodo_image_config": None,
    "zenodo_image_transform": None,
    "phish360_url_model": None,
    "phish360_url_config": None,
    "phish360_html_model": None,
    "phish360_html_config": None,
    "fusion_config": None,
    "errors": {},
    "notes": []
}

# Spark and PyTorch models are shared by all requests.
INFERENCE_LOCK = threading.Lock()


def read_json(path):
    path = Path(path)

    if not path.is_file():
        raise FileNotFoundError(f"File not found: {path}")

    return json.loads(path.read_text(encoding="utf-8"))


def require_keys(config, keys, name):
    missing = [key for key in keys if key not in config]

    if missing:
        raise KeyError(f"{name} is missing the keys: {missing}")


# --------------------------------------------------
# Input validation
# --------------------------------------------------

# Same pattern as Notebook 04 (ASCII, case-insensitive).
HOST_PATTERN = (
    r"(?i)^[a-z][a-z0-9+.-]*://(?:[^/@]+@)?([^/:?#]+)"
)

PYTHON_HOST_PATTERN = re.compile(
    r"^([a-z][a-z0-9+.-]*)://(?:[^/@]+@)?([^/:?#]+)",
    re.IGNORECASE | re.ASCII
)


def validate_url(raw_url):
    """Notebook 04 trimmed spaces only; the URL is otherwise kept
    exactly as submitted. Only http(s) URLs are accepted."""
    url = (raw_url or "").strip(" ")

    if not url:
        raise HTTPException(status_code=422, detail="url is empty.")

    if len(url) > MAX_URL_CHARS:
        raise HTTPException(
            status_code=422,
            detail=f"url is longer than {MAX_URL_CHARS} characters."
        )

    match = PYTHON_HOST_PATTERN.match(url)

    if match is None or match.group(1).lower() not in ("http", "https"):
        raise HTTPException(
            status_code=422,
            detail=(
                "The URL must start with http:// or https:// "
                "and contain a host name."
            )
        )

    return url


def html_to_text(html):
    soup = BeautifulSoup(html, "html.parser")

    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()

    return soup.get_text(separator=" ", strip=True)


def resolve_text(web_text, html, warnings):
    """Returns the webpage text, from web_text or from html."""
    if web_text is not None and web_text.strip():
        if len(web_text) > MAX_TEXT_CHARS:
            raise HTTPException(
                status_code=413,
                detail=f"web_text is longer than {MAX_TEXT_CHARS} characters."
            )

        return web_text

    if html is not None and html.strip():
        if len(html) > MAX_HTML_CHARS:
            raise HTTPException(
                status_code=413,
                detail=f"html is longer than {MAX_HTML_CHARS} characters."
            )

        text = html_to_text(html)

        if not text.strip():
            raise HTTPException(
                status_code=422,
                detail="No text could be extracted from the HTML."
            )

        warnings.append(
            "The text was extracted from the submitted HTML with "
            "BeautifulSoup. It may differ from the text field that "
            "the Phish360 HTML model was trained on."
        )

        return text

    raise HTTPException(
        status_code=422,
        detail="web_text (or html) is required and is empty."
    )


def has_upload(upload):
    """A browser sends an empty part when no file was selected."""
    if upload is None:
        return False

    return bool(upload.filename)


def read_screenshot(upload: UploadFile):
    """Reads and validates the uploaded screenshot."""
    if upload is None:
        raise HTTPException(
            status_code=422,
            detail="screenshot is required."
        )

    data = upload.file.read(MAX_IMAGE_BYTES + 1)

    if not data:
        raise HTTPException(
            status_code=422,
            detail="screenshot is empty."
        )

    if len(data) > MAX_IMAGE_BYTES:
        raise HTTPException(
            status_code=413,
            detail=(
                "Screenshot is larger than "
                f"{MAX_IMAGE_BYTES // (1024 * 1024)} MB."
            )
        )

    try:
        image = Image.open(io.BytesIO(data))

        # Pillow only refuses images above twice its own limit,
        # so the limit is enforced here, before decoding.
        if image.width * image.height > MAX_IMAGE_PIXELS:
            raise HTTPException(
                status_code=422,
                detail=(
                    "The screenshot has too many pixels (limit: "
                    f"{MAX_IMAGE_PIXELS // 1_000_000} megapixels)."
                )
            )

        image.load()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        raise HTTPException(
            status_code=422,
            detail="screenshot is not a readable image."
        )

    # Same as the training notebook (zenodo_dataset_notebook03):
    # ImageOps.exif_transpose(image).convert("RGB")
    return ImageOps.exif_transpose(image).convert("RGB")


# --------------------------------------------------
# Spark helpers
# --------------------------------------------------

def start_spark():
    spark = (
        SparkSession.builder
        .master("local[2]")
        .appName("phishing-backend-test")
        .config("spark.driver.memory", SPARK_DRIVER_MEMORY)
        .config("spark.ui.enabled", "false")
        .config("spark.sql.shuffle.partitions", "2")
        .config("spark.sql.session.timeZone", "UTC")
        .getOrCreate()
    )

    spark.sparkContext.setLogLevel("ERROR")

    return spark


def load_spark_model(model_dir):
    if not Path(model_dir).exists():
        raise FileNotFoundError(f"Model not found: {model_dir}")

    return PipelineModel.load(str(model_dir))


def first_stage_inputs(model):
    """Input columns of the first pipeline stage, if they can be read."""
    stages = getattr(model, "stages", [])

    if not stages:
        return None

    stage = stages[0]

    for getter in ("getInputCols", "getInputCol"):
        method = getattr(stage, getter, None)

        if method is None:
            continue

        try:
            value = method()
        except Exception:
            continue

        if isinstance(value, (list, tuple)):
            return list(value)

        return [value]

    return None


def check_inputs(model, available, name):
    """Stops the model from loading if it needs columns that this API
    does not provide."""
    expected = first_stage_inputs(model)

    if expected is None:
        return

    missing = [column for column in expected if column not in available]

    if missing:
        raise RuntimeError(
            f"The {name} pipeline expects the input columns "
            f"{missing}, which this API does not supply "
            f"(supplied: {sorted(available)})."
        )


def probability_of_phishing(frame, model):
    row = (
        model.transform(frame)
        .select("probability")
        .first()
    )

    return float(row["probability"][1])


# --------------------------------------------------
# Phish360 URL features: identical to Notebook 04
# (computed on the trimmed URL exactly as submitted)
# --------------------------------------------------

def url_feature_expressions():
    url = F.col("url")

    def count(pattern):
        return (
            F.length(url)
            - F.length(F.regexp_replace(url, pattern, ""))
        )

    return {
        "url_length": F.length(url),
        "n_dots": count(r"\."),
        "n_hyphens": count("-"),
        "n_digits": count(r"[0-9]"),
        "n_slashes": count("/"),
        "n_at": count("@"),
        "n_question": count(r"\?"),
        "n_equal": count("="),
        "uses_https": F.when(
            F.lower(url).startswith("https://"), 1
        ).otherwise(0),
        "host_length": F.length(F.col("host"))
    }


def predict_phish360_url(url):
    spark = STATE["spark"]

    # The frame is built on the JVM side (no Python-origin RDD).
    frame = (
        spark.range(1)
        .select(F.trim(F.lit(url)).alias("url"))
        .withColumn(
            "host",
            F.lower(F.regexp_extract(F.col("url"), HOST_PATTERN, 1))
        )
    )

    for name, expression in url_feature_expressions().items():
        frame = frame.withColumn(name, expression)

    row = (
        STATE["phish360_url_model"]
        .transform(frame)
        .select("host", "probability")
        .first()
    )

    if not row["host"]:
        raise HTTPException(
            status_code=422,
            detail="Could not read a host name from the URL."
        )

    return float(row["probability"][1])


# --------------------------------------------------
# Phish360 HTML / text: identical to Notebooks 04 and 06
# --------------------------------------------------

def predict_html(text):
    spark = STATE["spark"]
    max_length = int(STATE["phish360_html_config"]["max_text_length"])

    raw = F.coalesce(F.col("raw_text"), F.lit(""))

    # Notebook 04
    cleaned = F.substring(
        F.trim(raw), 1, NOTEBOOK_04_TEXT_LIMIT
    )

    # Notebook 06
    cleaned = F.lower(F.trim(cleaned))
    cleaned = F.regexp_replace(cleaned, r"\s+", " ")
    cleaned = F.substring(cleaned, 1, max_length)

    frame = (
        spark.range(1)
        .select(F.lit(text).alias("raw_text"))
        .select(cleaned.alias("web_text"))
    )

    return probability_of_phishing(
        frame, STATE["phish360_html_model"]
    )


# --------------------------------------------------
# Zenodo URL: features come from zenodo_features.py
# --------------------------------------------------

def clean_feature_dictionary(features):
    if not isinstance(features, dict) or not features:
        raise ValueError(
            "extract_zenodo_features must return a non-empty dictionary."
        )

    cleaned = {}

    for name, value in features.items():
        if not isinstance(name, str) or not name:
            raise ValueError("Feature names must be non-empty strings.")

        if hasattr(value, "item"):
            value = value.item()

        if isinstance(value, bool) or isinstance(value, str):
            cleaned[name] = value
            continue

        if not isinstance(value, (int, float)):
            raise ValueError(
                f"Feature {name} has an unsupported type: "
                f"{type(value).__name__}"
            )

        if isinstance(value, float) and not math.isfinite(value):
            raise ValueError(f"Feature {name} is not finite.")

        cleaned[name] = value

    return cleaned


def predict_zenodo_url(url):
    spark = STATE["spark"]

    try:
        features = clean_feature_dictionary(
            STATE["zenodo_url_extractor"](url)
        )
    except HTTPException:
        raise
    except NotImplementedError:
        raise HTTPException(
            status_code=503,
            detail="zenodo_features.py has not been implemented."
        )
    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=f"Zenodo URL features could not be computed: {error}"
        )

    expected = first_stage_inputs(STATE["zenodo_url_model"])

    if expected is not None:
        missing = [name for name in expected if name not in features]

        if missing:
            raise RuntimeError(
                f"The adapter did not return the features {missing}."
            )

    frame = spark.range(1).select(*[
        F.lit(value).alias(name)
        for name, value in features.items()
    ])

    return probability_of_phishing(frame, STATE["zenodo_url_model"])


# --------------------------------------------------
# Screenshot: MobileNetV3-Small
# --------------------------------------------------

def extract_state_dict(checkpoint):
    if not isinstance(checkpoint, dict):
        raise RuntimeError(
            "The image checkpoint is not a state dictionary. "
            "Save it with torch.save(model.state_dict(), path)."
        )

    for key in ("model_state_dict", "state_dict", "model"):
        value = checkpoint.get(key)

        if isinstance(value, dict):
            checkpoint = value
            break

    state = {
        (k[7:] if k.startswith("module.") else k): v
        for k, v in checkpoint.items()
    }

    if not state or not all(
        isinstance(v, torch.Tensor) for v in state.values()
    ):
        raise RuntimeError(
            "The image checkpoint does not contain a plain "
            "state dictionary of tensors."
        )

    return state


def load_image_model():
    config = {}

    if IMAGE_CONFIG_FILE.is_file():
        config = read_json(IMAGE_CONFIG_FILE)
    else:
        config["defaults_used"] = True
        STATE["notes"].append(
            "image_model_config.json not found: default screenshot "
            "preprocessing (224x224 resize, ImageNet normalisation, "
            "phishing = class 1) is used. Check it against your "
            "Zenodo image notebook."
        )

    if not IMAGE_MODEL_FILE.is_file():
        raise FileNotFoundError(
            f"File not found: {IMAGE_MODEL_FILE}"
        )

    checkpoint = torch.load(
        IMAGE_MODEL_FILE,
        map_location="cpu",
        weights_only=True
    )

    state = extract_state_dict(checkpoint)

    head = state.get("classifier.3.weight")

    if head is None:
        raise RuntimeError(
            "The checkpoint has no 'classifier.3.weight'. It does "
            "not look like a torchvision MobileNetV3-Small."
        )

    n_outputs = int(head.shape[0])

    if n_outputs not in (1, 2):
        raise RuntimeError(
            f"Unsupported classifier size: {n_outputs} outputs "
            "(expected 2 with softmax, or 1 with sigmoid)."
        )

    model = models.mobilenet_v3_small(weights=None)

    model.classifier[3] = nn.Linear(
        model.classifier[3].in_features,
        n_outputs
    )

    try:
        model.load_state_dict(state, strict=True)
    except RuntimeError as error:
        raise RuntimeError(
            "The checkpoint does not match the MobileNetV3-Small "
            "classifier structure used by this API: "
            f"{str(error)[:400]}"
        ) from error

    model.eval()

    size = config.get("image_size", 224)

    if isinstance(size, (list, tuple)):
        size = (int(size[0]), int(size[1]))
    else:
        size = (int(size), int(size))

    transform = transforms.Compose([
        transforms.Resize(size),
        transforms.ToTensor(),
        transforms.Normalize(
            config.get("mean", IMAGENET_MEAN),
            config.get("std", IMAGENET_STD)
        )
    ])

    config["n_outputs"] = n_outputs
    config["positive_class_index"] = int(
        config.get("positive_class_index", 1)
    )

    if (
        n_outputs == 2
        and config["positive_class_index"] not in (0, 1)
    ):
        raise ValueError("positive_class_index must be 0 or 1.")

    return model, config, transform


def predict_image(image):
    """image: a PIL RGB image (see read_screenshot)."""
    config = STATE["zenodo_image_config"]

    tensor = STATE["zenodo_image_transform"](image).unsqueeze(0)

    with torch.inference_mode():
        output = STATE["zenodo_image_model"](tensor)

    if config["n_outputs"] == 1:
        return float(torch.sigmoid(output)[0, 0])

    return float(
        torch.softmax(output, dim=1)[0, config["positive_class_index"]]
    )


# --------------------------------------------------
# Fusion configuration (Notebook 08)
# --------------------------------------------------

def load_fusion_config():
    config = read_json(FUSION_CONFIG_FILE)

    require_keys(
        config,
        ["architecture", "weights", "threshold", "status"],
        "hierarchical_fusion_config.json"
    )

    if config["architecture"] != "hierarchical_late_fusion":
        raise ValueError(
            "Unexpected fusion architecture: "
            f"{config['architecture']}"
        )

    require_keys(
        config["weights"], ["a", "b", "alpha"], "fusion weights"
    )

    by_mode = config.get("thresholds_by_mode") or {}

    for name, value in list(config["weights"].items()) + [
        ("threshold", config["threshold"])
    ] + [(f"threshold[{k}]", v) for k, v in by_mode.items()]:
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not 0 <= value <= 1
        ):
            raise ValueError(f"Fusion {name} must be a number in [0, 1].")

    return config


def load_phish360_url_config():
    config = read_json(PHISH360_URL_CONFIG_FILE)

    require_keys(
        config, ["features"], "url_model_config.json"
    )

    unknown = set(config["features"]) - set(url_feature_expressions())

    if unknown:
        raise ValueError(
            "The Phish360 URL model uses features this API cannot "
            f"compute: {sorted(unknown)}"
        )

    return config


def load_phish360_html_config():
    config = read_json(PHISH360_HTML_CONFIG_FILE)

    require_keys(
        config, ["max_text_length"], "html_model_config.json"
    )

    return config



def fusion(scores):
    """
    Adaptive hierarchical late fusion.

    Both URL models are always used by the adaptive API.
    Image and HTML scores are optional.

    Missing modalities are excluded, not replaced by zero.
    """

    config = STATE["fusion_config"]

    if config is None:
        raise HTTPException(
            status_code=503,
            detail="Fusion configuration is unavailable."
        )

    a = float(config["weights"]["a"])
    b = float(config["weights"]["b"])
    alpha = float(config["weights"]["alpha"])
    threshold = float(config["threshold"])

    # --------------------------------------------------
    # Validate available scores
    # --------------------------------------------------

    score_keys = [
        "p_url_zenodo",
        "p_image",
        "p_url_phish360",
        "p_html"
    ]

    available = {}

    for key in score_keys:

        value = scores.get(key)

        if value is None:
            continue

        value = float(value)

        if not math.isfinite(value) or not 0 <= value <= 1:

            raise HTTPException(
                status_code=500,
                detail=f"Invalid model score: {key}"
            )

        available[key] = value

    if not available:

        raise HTTPException(
            status_code=422,
            detail="No model scores are available."
        )

    # --------------------------------------------------
    # Weighted fusion of available inputs
    # --------------------------------------------------

    def combine(first, second, weight):

        if first is None and second is None:
            return None

        if first is None:
            return second

        if second is None:
            return first

        return (
            weight * first
            + (1.0 - weight) * second
        )

    # Individual predictions

    p_url_zenodo = available.get("p_url_zenodo")
    p_image = available.get("p_image")

    p_url_phish360 = available.get("p_url_phish360")
    p_html = available.get("p_html")

    # --------------------------------------------------
    # Level 1: Zenodo branch
    # --------------------------------------------------

    zenodo_branch = combine(
        p_url_zenodo,
        p_image,
        a
    )

    # --------------------------------------------------
    # Level 1: Phish360 branch
    # --------------------------------------------------

    # Short texts: the Phish360 text model learned "short text => phishing"
    # (texts under 1,000 characters are ~90 % phishing in training), so a
    # short text gets less weight. Rule fitted by fit_text_reliability.py.
    text_reliability = None
    rel_cfg = config.get("text_reliability")
    text_chars = scores.get("text_chars")

    if p_html is not None and rel_cfg and text_chars is not None:
        floor = float(rel_cfg["floor"])
        full_length = float(rel_cfg["full_length"])
        text_reliability = floor + (1.0 - floor) * min(1.0, float(text_chars) / full_length)
        b = b / (b + (1.0 - b) * text_reliability)

    phish360_branch = combine(
        p_url_phish360,
        p_html,
        b
    )

    # --------------------------------------------------
    # Level 2: final fusion
    # --------------------------------------------------

    final = combine(
        zenodo_branch,
        phish360_branch,
        alpha
    )

    # --------------------------------------------------
    # Determine the available analysis mode
    # --------------------------------------------------

    has_image = p_image is not None
    has_text = p_html is not None

    if has_image and has_text:

        mode = "full_multimodal"

    elif has_text:

        mode = "url_text"

    elif has_image:

        mode = "url_image"

    else:

        mode = "url_only"

    # Decision threshold fitted for this analysis mode (fit_fusion.py).
    threshold = float(
        (config.get("thresholds_by_mode") or {}).get(mode, threshold)
    )

    complete = all(
        key in available
        for key in score_keys
    )

    validated_modes = config.get("validated_modes") or []

    missing_scores = [
        key
        for key in score_keys
        if key not in available
    ]

    # --------------------------------------------------
    # Calculate effective model weights
    # --------------------------------------------------

    effective_weights = {}

    def branch_weights(first_key, second_key, weight):

        first_available = first_key in available
        second_available = second_key in available

        if first_available and second_available:

            return {
                first_key: weight,
                second_key: 1.0 - weight
            }

        if first_available:
            return {first_key: 1.0}

        if second_available:
            return {second_key: 1.0}

        return {}

    z_weights = branch_weights(
        "p_url_zenodo",
        "p_image",
        a
    )

    p_weights = branch_weights(
        "p_url_phish360",
        "p_html",
        b
    )

    if zenodo_branch is not None and phish360_branch is not None:

        z_factor = alpha
        p_factor = 1.0 - alpha

    elif zenodo_branch is not None:

        z_factor = 1.0
        p_factor = 0.0

    else:

        z_factor = 0.0
        p_factor = 1.0

    for key, weight in z_weights.items():

        effective_weights[key] = z_factor * weight

    for key, weight in p_weights.items():

        effective_weights[key] = p_factor * weight

    # --------------------------------------------------
    # Validation status and warnings
    # --------------------------------------------------

    warnings = []

    status = config["status"]

    if validated_modes:

        # Weights and threshold were fitted per analysis mode.
        if mode not in validated_modes:

            status = "demonstration_unvalidated"

            warnings.append(
                f"The '{mode}' threshold could not be validated: no "
                "dataset contains the URL, a screenshot and the page "
                "text of the same page."
            )

    # Validation of full fusion cannot automatically
    # be transferred to incomplete modality combinations.

    elif not complete:

        status = "demonstration_unvalidated"

        warnings.append(
            "Adaptive fusion was used because some modalities "
            "are missing. The available URL and modality scores "
            "were combined without replacing missing scores "
            "with zero."
        )

        warnings.append(
            "This partial-modality configuration has not been "
            "independently validated."
        )

    if status != FUSION_STATUS_VALIDATED:

        warnings.append(
            "The fusion weights and decision threshold are "
            "experimental and have no validated accuracy "
            "for this configuration."
        )

    elif not config.get("training_leakage_audited"):

        warnings.append(
            "The fusion configuration does not record "
            "a training-leakage audit."
        )

    if has_image or has_text:

        warnings.append(
            "The API cannot verify that the supplied URL, "
            "text and screenshot belong to the same webpage."
        )

    image_config = STATE["zenodo_image_config"] or {}

    if has_image and image_config.get("defaults_used"):

        warnings.append(
            "Default screenshot preprocessing was used "
            "because image_model_config.json is missing."
        )

    # --------------------------------------------------
    # Return fusion results
    # --------------------------------------------------

    if text_reliability is not None and text_reliability < 1.0:
        warnings.insert(0,
            f"Texte court ({int(text_chars)} caractères) : trop peu de mots pour "
            "juger le contenu de la page, le poids du modèle de texte est donc "
            f"réduit (fiabilité {text_reliability:.0%})."
        )

    return {
        "text_reliability": text_reliability,
        "text_chars": text_chars,
        "zenodo_branch": zenodo_branch,
        "phish360_branch": phish360_branch,
        "final": final,

        "weights": {
            "a": a,
            "b": b,
            "alpha": alpha
        },

        "effective_weights": effective_weights,

        "threshold": threshold,
        "status": status,

        "analysis_mode": mode,
        "models_used": len(available),

        "missing_scores": missing_scores,

        "modalities": {
            "url": (
                p_url_zenodo is not None
                or p_url_phish360 is not None
            ),
            "screenshot": has_image,
            "html": has_text
        },

        "warnings": warnings
    }

# --------------------------------------------------
# Availability and health
# --------------------------------------------------

def short(message, limit=300):
    """Keeps 503 answers readable; /health has the full text."""
    if len(message) <= limit:
        return message

    return message[:limit] + " ... (full text in /health)"


def models_status():
    return {
        "zenodo_url": STATE["zenodo_url_model"] is not None,
        "zenodo_image": STATE["zenodo_image_model"] is not None,
        "phish360_url": STATE["phish360_url_model"] is not None,
        "phish360_html": STATE["phish360_html_model"] is not None
    }


def require(*names):
    """names: model names, or 'fusion'."""
    status = models_status()
    status["fusion"] = STATE["fusion_config"] is not None

    problems = []

    for name in names:
        if not status[name]:
            problems.append(
                f"{name}: "
                + short(STATE["errors"].get(name, "not loaded"))
            )

    if problems:
        raise HTTPException(
            status_code=503,
            detail="Unavailable: " + " | ".join(problems)
        )


# Texts that identify the Windows Hadoop problem in a Java error.
HADOOP_SIGNS = (
    "winutils",
    "hadoop_home",
    "nativeio",
    "unsatisfiedlinkerror",
    "hadoop.dll"
)


def hadoop_problem_suspected(errors):
    for message in errors.values():
        lowered = message.lower()

        if any(sign in lowered for sign in HADOOP_SIGNS):
            return True

    return False


def health():
    status = models_status()
    fusion_config = STATE["fusion_config"]
    fusion_ready = fusion_config is not None

    notes = list(STATE["notes"])

    if hadoop_problem_suspected(STATE["errors"]):
        notes.append(
            "At least one error mentions winutils, hadoop.dll, "
            "HADOOP_HOME or NativeIO. That points to the Windows "
            "Hadoop problem: check that C:\\hadoop\\bin contains "
            "winutils.exe and hadoop.dll built for the Hadoop "
            "version bundled with your PySpark (Notebook 10, Cell 3)."
        )

    return {
        "status": (
            "ready"
            if all(status.values()) and fusion_ready
            else "degraded"
        ),
        "models": status,
        "fusion_config_loaded": fusion_ready,
        "fusion_status": (
            fusion_config["status"] if fusion_ready else None
        ),
        "endpoints": {
            "zenodo": (
                status["zenodo_url"]
                and status["zenodo_image"]
                and fusion_ready
            ),
            "phish360": (
                status["phish360_url"]
                and status["phish360_html"]
                and fusion_ready
            ),
            "final": all(status.values()) and fusion_ready
        },
        "model_errors": dict(STATE["errors"]),
        "notes": notes
    }


def run_inference(function):
    try:
        with INFERENCE_LOCK:
            return function()
    except HTTPException:
        raise
    except Exception as error:
        logger.exception("Inference failed")

        raise HTTPException(
            status_code=500,
            detail=f"Inference failed: {type(error).__name__}"
        )


# --------------------------------------------------
# Start-up: every model is loaded independently
# --------------------------------------------------

def attempt(name, function):
    try:
        function()
        logger.info("Loaded: %s", name)
    except Exception as error:
        message = f"{type(error).__name__}: {error}"

        logger.error("Could not load %s: %s", name, message)

        if len(message) > MAX_ERROR_CHARS:
            message = message[:MAX_ERROR_CHARS] + " ... (cut)"

        STATE["errors"][name] = message


def load_everything():
    def load_fusion():
        STATE["fusion_config"] = load_fusion_config()

    def load_image():
        model, config, transform = load_image_model()
        STATE["zenodo_image_config"] = config
        STATE["zenodo_image_transform"] = transform
        STATE["zenodo_image_model"] = model

    def load_spark():
        STATE["spark"] = start_spark()

    attempt("fusion", load_fusion)
    attempt("zenodo_image", load_image)
    attempt("spark", load_spark)

    if STATE["spark"] is None:
        for name in ("zenodo_url", "phish360_url", "phish360_html"):
            STATE["errors"][name] = (
                "Spark could not be started: "
                + STATE["errors"].get("spark", "unknown error")
            )
        return

    def load_phish360_url():
        config = load_phish360_url_config()
        model = load_spark_model(PHISH360_URL_MODEL_DIR)

        check_inputs(
            model,
            set(url_feature_expressions()) | {"url", "host"},
            "Phish360 URL"
        )

        STATE["phish360_url_config"] = config
        STATE["phish360_url_model"] = model

    def load_phish360_html():
        config = load_phish360_html_config()
        model = load_spark_model(PHISH360_HTML_MODEL_DIR)

        check_inputs(model, {"web_text"}, "Phish360 HTML")

        STATE["phish360_html_config"] = config
        STATE["phish360_html_model"] = model

    
    def load_zenodo_url():

        model = load_spark_model(
            ZENODO_URL_MODEL_DIR
        )

        if str(HERE) not in sys.path:
            sys.path.insert(0, str(HERE))

        module = importlib.import_module(
            "zenodo_live_features"
        )

        if ZENODO_URL_USES_HOST_MODEL:
            extractor = module.extract_zenodo_host_features
        else:
            extractor = module.extract_zenodo_features
            STATE["notes"].append(
                "url_host_gbt_api not found: the legacy Zenodo URL model "
                "is used. It scores every URL with a path as phishing. "
                "Run train_zenodo_host_model.py."
            )

        # Verify automatic URL extraction
        features = clean_feature_dictionary(
            extractor("https://www.wikipedia.org/")
        )

        check_inputs(
            model,
            set(features),
            "Zenodo URL"
        )

        STATE["zenodo_url_extractor"] = extractor
        STATE["zenodo_url_model"] = model


    attempt("phish360_url", load_phish360_url)
    attempt("phish360_html", load_phish360_html)
    attempt("zenodo_url", load_zenodo_url)


def shutdown():
    spark = STATE.get("spark")

    if spark is not None:
        spark.stop()
        STATE["spark"] = None


logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s:     %(message)s"
)

print("Loading the models. This can take a minute...", flush=True)

load_everything()

print("Model loading finished. See /health for the result.", flush=True)
