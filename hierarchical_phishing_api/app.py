import os
import sys
import re
import io
import json
import math
import logging
import threading
import importlib
from pathlib import Path
from typing import Optional
from contextlib import asynccontextmanager

import torch
from torch import nn
from torchvision import models, transforms
from PIL import Image, UnidentifiedImageError
from bs4 import BeautifulSoup
from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.responses import HTMLResponse

from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.ml import PipelineModel
from pathlib import Path
# --------------------------------------------------
# Project paths (written by the notebook, Cell 5)
# --------------------------------------------------

BASE = Path('C:\\Users\\dell\\Downloads\\Phishing dataset V2.0\\Phishing dataset')

# Edit this line if your Zenodo URL model moves.
# None = the Zenodo URL model is reported as unavailable.

ZENODO_URL_PATH = Path(
    r"C:\Users\dell\Downloads\Phishing dataset V2.0\Phishing dataset\model_results\02_url_network\best_spark_pipeline"
)

PHISH360 = BASE / "phish360_output"
ZENODO_RESULTS = BASE / "model_results"
IMAGE_DIR = ZENODO_RESULTS / "03_screenshot_mobilenet"
FUSION = BASE / "hierarchical_fusion_output"

HERE = Path(__file__).resolve().parent
INDEX_FILE = HERE / "index.html"

IMAGE_MODEL_FILE = IMAGE_DIR / "mobilenetv3_small_best.pt"
IMAGE_CONFIG_FILE = IMAGE_DIR / "image_model_config.json"  # optional

PHISH360_URL_MODEL_DIR = PHISH360 / "models" / "url"
PHISH360_URL_CONFIG_FILE = PHISH360 / "url_model_config.json"

PHISH360_HTML_MODEL_DIR = PHISH360 / "models" / "html"
PHISH360_HTML_CONFIG_FILE = PHISH360 / "html_model_config.json"

FUSION_CONFIG_FILE = FUSION / "hierarchical_fusion_config.json"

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

IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]

LABELS = {0: "legitimate", 1: "phishing"}

PROBE_URL = "https://www.example.com/login?user=1"

logger = logging.getLogger("hierarchical_phishing_api")

MODEL_NAMES = [
    "zenodo_url",
    "zenodo_image",
    "phish360_url",
    "phish360_html"
]

# --------------------------------------------------
# Loaded models (filled at start-up)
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

# Spark sessions and PyTorch models are shared by all requests.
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


def read_screenshot(upload):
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

    return image.convert("RGB")


def has_upload(upload):
    """A browser sends an empty part when no file was selected."""
    if upload is None:
        return False

    return bool(upload.filename)


# --------------------------------------------------
# Spark helpers
# --------------------------------------------------

def start_spark():
    os.environ.setdefault("PYSPARK_PYTHON", sys.executable)
    os.environ.setdefault("PYSPARK_DRIVER_PYTHON", sys.executable)

    spark = (
        SparkSession.builder
        .master("local[2]")
        .appName("hierarchical-phishing-api")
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

def predict_phish360_html(text):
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


def predict_zenodo_image(image):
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
# Configuration files
# --------------------------------------------------

FUSION_STATUS_VALIDATED = "validation_fitted"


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

    for name, value in list(config["weights"].items()) + [
        ("threshold", config["threshold"])
    ]:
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


# --------------------------------------------------
# Start-up: every model is loaded independently
# --------------------------------------------------

def attempt(name, function):
    try:
        function()
        logger.info("Loaded: %s", name)
    except Exception as error:
        STATE["errors"][name] = f"{type(error).__name__}: {error}"
        logger.error("Could not load %s: %s", name, error)


def load_everything():
    def fusion():
        STATE["fusion_config"] = load_fusion_config()

    def image():
        model, config, transform = load_image_model()
        STATE["zenodo_image_config"] = config
        STATE["zenodo_image_transform"] = transform
        STATE["zenodo_image_model"] = model

    def spark():
        STATE["spark"] = start_spark()

    attempt("fusion", fusion)
    attempt("zenodo_image", image)
    attempt("spark", spark)

    if STATE["spark"] is None:
        for name in ("zenodo_url", "phish360_url", "phish360_html"):
            STATE["errors"][name] = (
                "Spark could not be started: "
                + STATE["errors"].get("spark", "unknown error")
            )
        return

    def phish360_url():
        config = load_phish360_url_config()
        model = load_spark_model(PHISH360_URL_MODEL_DIR)

        check_inputs(
            model,
            set(url_feature_expressions()) | {"url", "host"},
            "Phish360 URL"
        )

        STATE["phish360_url_config"] = config
        STATE["phish360_url_model"] = model

    def phish360_html():
        config = load_phish360_html_config()
        model = load_spark_model(PHISH360_HTML_MODEL_DIR)

        check_inputs(model, {"web_text"}, "Phish360 HTML")

        STATE["phish360_html_config"] = config
        STATE["phish360_html_model"] = model

    def zenodo_url():
        if ZENODO_URL_PATH in (None, "") or str(ZENODO_URL_PATH).startswith("__"):
            raise RuntimeError(
                "ZENODO_URL_PATH is not set in app.py. Set it to the "
                "Zenodo URL model selected in Notebook 02."
            )

        model = load_spark_model(ZENODO_URL_PATH)

        if str(HERE) not in sys.path:
            sys.path.insert(0, str(HERE))

        module = importlib.import_module("zenodo_features")
        extractor = getattr(module, "extract_zenodo_features")

        try:
            probe = clean_feature_dictionary(extractor(PROBE_URL))
        except NotImplementedError:
            raise RuntimeError(
                "zenodo_features.py still contains the placeholder. "
                "Copy the URL feature extraction of Notebook 02 into "
                "extract_zenodo_features()."
            )

        check_inputs(model, set(probe), "Zenodo URL")

        STATE["zenodo_url_extractor"] = extractor
        STATE["zenodo_url_model"] = model

    attempt("phish360_url", phish360_url)
    attempt("phish360_html", phish360_html)
    attempt("zenodo_url", zenodo_url)


@asynccontextmanager
async def lifespan(app):
    logging.basicConfig(level=logging.INFO)
    load_everything()

    yield

    spark = STATE.get("spark")

    if spark is not None:
        spark.stop()


app = FastAPI(
    title="Hierarchical Multimodal Phishing Detection API",
    description=(
        "Local prototype. Zenodo branch (URL + screenshot), Phish360 "
        "branch (URL + webpage text) and their hierarchical late "
        "fusion. The API never visits the submitted URL."
    ),
    version="2.0.0",
    lifespan=lifespan
)


# --------------------------------------------------
# Availability
# --------------------------------------------------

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
                + STATE["errors"].get(name, "not loaded")
            )

    if problems:
        raise HTTPException(
            status_code=503,
            detail="Unavailable: " + " | ".join(problems)
        )


# --------------------------------------------------
# Fusion and responses
# --------------------------------------------------

def fusion_parameters():
    config = STATE["fusion_config"]
    weights = config["weights"]

    return (
        float(weights["a"]),
        float(weights["b"]),
        float(weights["alpha"]),
        float(config["threshold"])
    )


def fusion_warnings():
    config = STATE["fusion_config"]
    notes = []

    if config["status"] != FUSION_STATUS_VALIDATED:
        notes.append(
            "The fusion weights and threshold are demonstration "
            f"defaults (status: {config['status']}), not fitted on "
            "validation data. The verdict has no validated accuracy."
        )
    elif not config.get("training_leakage_audited"):
        notes.append(
            "The fusion weights were fitted on validation data, but "
            "the configuration does not record a training-leakage "
            "audit."
        )

    notes.append(
        "The API cannot check that the URL, the text and the "
        "screenshot belong to the same webpage."
    )

    return notes


def build_response(
    endpoint,
    scores,
    zenodo_branch=None,
    phish360_branch=None,
    final=None,
    warnings=None
):
    a, b, alpha, threshold = fusion_parameters()

    if endpoint == "final":
        score, basis = final, "hierarchical late fusion"
    elif endpoint == "zenodo":
        score, basis = zenodo_branch, "Zenodo branch alone"
    else:
        score, basis = phish360_branch, "Phish360 branch alone"

    prediction = int(score >= threshold)

    def rounded(value):
        return None if value is None else round(float(value), 6)

    result = {
        "endpoint": endpoint,
        "decision_basis": basis,
        "prediction": prediction,
        "label": LABELS[prediction],
        "score": rounded(score),
        "threshold": round(threshold, 6),
        "scores": {k: rounded(v) for k, v in scores.items()},
        "branch_scores": {
            "zenodo": rounded(zenodo_branch),
            "phish360": rounded(phish360_branch)
        },
        "final_score": rounded(final),
        "weights": {"a": a, "b": b, "alpha": alpha},
        "fusion_status": STATE["fusion_config"]["status"],
        "warnings": list(warnings or []) + fusion_warnings(),
        "disclaimer": (
            "Research prototype. The URL is analysed as text and is "
            "never visited."
        )
    }

    if endpoint != "final":
        result["warnings"].append(
            "A single branch has no threshold of its own: the final "
            "fusion threshold is applied to it, so this label is "
            "indicative only."
        )

    if (
        "p_image" in scores
        and STATE["zenodo_image_config"].get("defaults_used")
    ):
        result["warnings"].append(
            "Default screenshot preprocessing was used because "
            "image_model_config.json is missing."
        )

    return result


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
# Endpoints
# --------------------------------------------------

@app.get("/", response_class=HTMLResponse)
def home():
    if not INDEX_FILE.is_file():
        raise HTTPException(
            status_code=404, detail="index.html not found."
        )

    return INDEX_FILE.read_text(encoding="utf-8")


@app.get("/health")
def health():
    status = models_status()
    fusion = STATE["fusion_config"]

    result = {
        "status": (
            "ready"
            if all(status.values()) and fusion is not None
            else "degraded"
        ),
        "models": status,
        "fusion_config_loaded": fusion is not None,
        "fusion_status": None if fusion is None else fusion["status"],
        "endpoints": {
            "zenodo": (
                status["zenodo_url"]
                and status["zenodo_image"]
                and fusion is not None
            ),
            "phish360": (
                status["phish360_url"]
                and status["phish360_html"]
                and fusion is not None
            ),
            "final": all(status.values()) and fusion is not None
        }
    }

    if STATE["errors"]:
        result["errors"] = STATE["errors"]

    if STATE["notes"]:
        result["notes"] = STATE["notes"]

    return result


@app.post("/predict/zenodo")
def predict_zenodo(
    url: str = Form(...),
    screenshot: Optional[UploadFile] = File(None)
):
    url = validate_url(url)

    require("zenodo_url", "zenodo_image", "fusion")

    image = read_screenshot(screenshot if has_upload(screenshot) else None)

    def infer():
        return predict_zenodo_url(url), predict_zenodo_image(image)

    p_url_zenodo, p_image = run_inference(infer)

    a, _, _, _ = fusion_parameters()

    branch = a * p_url_zenodo + (1 - a) * p_image

    return build_response(
        "zenodo",
        {"p_url_zenodo": p_url_zenodo, "p_image": p_image},
        zenodo_branch=branch
    )


@app.post("/predict/phish360")
def predict_phish360(
    url: str = Form(...),
    web_text: Optional[str] = Form(None),
    html: Optional[str] = Form(None)
):
    url = validate_url(url)

    warnings = []
    text = resolve_text(web_text, html, warnings)

    require("phish360_url", "phish360_html", "fusion")

    def infer():
        return predict_phish360_url(url), predict_phish360_html(text)

    p_url_phish360, p_html = run_inference(infer)

    _, b, _, _ = fusion_parameters()

    branch = b * p_url_phish360 + (1 - b) * p_html

    return build_response(
        "phish360",
        {"p_url_phish360": p_url_phish360, "p_html": p_html},
        phish360_branch=branch,
        warnings=warnings
    )


@app.post("/predict/final")
def predict_final(
    url: str = Form(...),
    web_text: Optional[str] = Form(None),
    html: Optional[str] = Form(None),
    screenshot: Optional[UploadFile] = File(None)
):
    url = validate_url(url)

    warnings = []
    text = resolve_text(web_text, html, warnings)

    require(*MODEL_NAMES, "fusion")

    image = read_screenshot(screenshot if has_upload(screenshot) else None)

    def infer():
        return (
            predict_zenodo_url(url),
            predict_zenodo_image(image),
            predict_phish360_url(url),
            predict_phish360_html(text)
        )

    p_url_zenodo, p_image, p_url_phish360, p_html = run_inference(infer)

    a, b, alpha, _ = fusion_parameters()

    zenodo_branch = a * p_url_zenodo + (1 - a) * p_image
    phish360_branch = b * p_url_phish360 + (1 - b) * p_html
    final = alpha * zenodo_branch + (1 - alpha) * phish360_branch

    return build_response(
        "final",
        {
            "p_url_zenodo": p_url_zenodo,
            "p_image": p_image,
            "p_url_phish360": p_url_phish360,
            "p_html": p_html
        },
        zenodo_branch=zenodo_branch,
        phish360_branch=phish360_branch,
        final=final,
        warnings=warnings
    )
