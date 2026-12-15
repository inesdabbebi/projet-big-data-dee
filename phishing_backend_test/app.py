
from contextlib import asynccontextmanager
import json
from typing import Optional
from pathlib import Path

import model_engine as engine

from fastapi import (
    FastAPI,
    UploadFile,
    File,
    Form,
    HTTPException
)

from fastapi.responses import FileResponse

from url_reputation import analyse_url, adjust_score


# ==================================================
# IMPORT MODEL ENGINE
# ==================================================

from model_engine import (
    health,
    validate_url,
    resolve_text,
    has_upload,
    read_screenshot,
    require,
    run_inference,
    predict_zenodo_url,
    predict_phish360_url,
    predict_html,
    predict_image,
    fusion,
    shutdown,
    LABELS,
    MAX_IMAGE_BYTES
)


# ==================================================
# FRONTEND CONFIGURATION
# ==================================================

BASE_DIR = Path(__file__).resolve().parent

PROJECT_DIR = BASE_DIR.parent

FRONTEND_PATH = PROJECT_DIR / "index (3).html"


# ==================================================
# APPLICATION LIFESPAN
# ==================================================

@asynccontextmanager
async def lifespan(app: FastAPI):

    try:
        yield

    finally:
        shutdown()


# ==================================================
# FASTAPI APPLICATION
# ==================================================

app = FastAPI(
    title="PhishGuard AI",
    description=(
        "Adaptive multimodal phishing detection "
        "using Zenodo and Phish360. "
        "Two URL classifiers are always executed. "
        "Screenshot and HTML analysis are optional. "
        "The API never visits submitted URLs."
    ),
    version="2.0.0",
    lifespan=lifespan
)


# ==================================================
# HELPERS
# ==================================================

def rounded(value):

    if value is None:
        return None

    return round(float(value), 6)


MODE_DESCRIPTIONS = {

    "url_only":
        "Adaptive fusion - two URL models",

    "url_text":
        "Adaptive fusion - URL and page content",

    "url_image":
        "Adaptive fusion - URL and screenshot",

    "full_multimodal":
        "Full hierarchical late fusion"
}


# ==================================================
# BUILD API RESPONSE
# ==================================================

def build_response(endpoint, scores, warnings=None, url=None):

    result = fusion(scores)

    model_score = result["final"]

    if model_score is None:

        raise HTTPException(
            status_code=500,
            detail="The fusion engine returned no final score."
        )

    # Domain reputation and explicit indicators (no network access).
    facts = analyse_url(url) if url else None

    if facts is not None:
        score, rules = adjust_score(
            model_score,
            facts,
            threshold=result["threshold"]
        )
    else:
        score, rules = model_score, []

    threshold = result["threshold"]

    prediction = int(score >= threshold)

    mode = result["analysis_mode"]

    reputation_notes = []

    if facts is not None:
        reputation_notes = (
            rules
            + facts["strong_indicators"]
            + facts["medium_indicators"]
            + facts["info_indicators"]
        )

    all_warnings = (
        reputation_notes
        + list(warnings or [])
        + result["warnings"]
    )

    return {

        "endpoint": endpoint,

        "analysis_mode": mode,

        "decision_basis": MODE_DESCRIPTIONS.get(
            mode,
            "Adaptive hierarchical fusion"
        ),

        "prediction": prediction,

        "label": LABELS[prediction],

        "score": rounded(score),

        "threshold": rounded(threshold),

        "scores": {

            "p_url_zenodo": rounded(
                scores.get("p_url_zenodo")
            ),

            "p_image": rounded(
                scores.get("p_image")
            ),

            "p_url_phish360": rounded(
                scores.get("p_url_phish360")
            ),

            "p_html": rounded(
                scores.get("p_html")
            )
        },

        "text_reliability": {
            "chars": result.get("text_chars"),
            "factor": rounded(result.get("text_reliability"))
        },

        "branch_scores": {

            "zenodo": rounded(
                result["zenodo_branch"]
            ),

            "phish360": rounded(
                result["phish360_branch"]
            )
        },

        "final_score": rounded(score),

        "model_score": rounded(model_score),

        "reputation": (
            None if facts is None else {
                **facts,
                "rules_applied": rules,
                "score_adjusted": abs(score - model_score) > 1e-9
            }
        ),

        "models_used": result["models_used"],

        "modalities": result["modalities"],

        "missing_scores": result["missing_scores"],

        "weights": result["weights"],

        "effective_weights": {
            key: rounded(value)
            for key, value
            in result["effective_weights"].items()
        },

        "fusion_status": result["status"],

        "warnings": all_warnings,

        "disclaimer": (
            "Research prototype. Scores are experimental "
            "and do not guarantee that a website is safe. "
            "Submitted URLs are never visited."
        )
    }


# ==================================================
# SERVE FRONTEND
# ==================================================

@app.get("/", include_in_schema=False)
def home():

    if not FRONTEND_PATH.is_file():

        raise HTTPException(
            status_code=404,
            detail=f"Frontend not found: {FRONTEND_PATH}"
        )

    return FileResponse(
        path=str(FRONTEND_PATH),
        media_type="text/html"
    )


# ==================================================
# HEALTH ENDPOINT
# ==================================================

@app.get("/health")
def get_health():

    result = health()

    models = result["models"]

    fusion_ready = result["fusion_config_loaded"]

    urls_ready = (
        models["zenodo_url"]
        and models["phish360_url"]
        and fusion_ready
    )

    result["analysis_modes"] = {

        "url_only": urls_ready,

        "url_text": (
            urls_ready
            and models["phish360_html"]
        ),

        "url_image": (
            urls_ready
            and models["zenodo_image"]
        ),

        "full_multimodal": (
            urls_ready
            and models["phish360_html"]
            and models["zenodo_image"]
        )
    }

    result["endpoints"] = {

        "url": urls_ready,

        "final": urls_ready,

        "zenodo": (
            urls_ready
            and models["zenodo_image"]
        ),

        "phish360": (
            urls_ready
            and models["phish360_html"]
        )
    }

    result["api_version"] = "2.0.0"

    result["adaptive_fusion"] = True

    return result


# ==================================================
# METRICS ENDPOINT (dashboard / reports page)
# ==================================================

def _read_json_file(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except Exception:
        return None


@app.get("/metrics")
def get_metrics():
    """Validation / test metrics written by the training scripts.
    Only stored results are returned: nothing is computed here."""
    base = engine.BASE

    fusion_config = _read_json_file(
        base / "hierarchical_fusion_output" / "hierarchical_fusion_config.json")
    fit_report = _read_json_file(
        base / "hierarchical_fusion_output" / "fusion_fit_report.json")

    models = {
        "zenodo_url": _read_json_file(
            base / "model_results" / "02_url_network" / "url_host_gbt_metrics.json"),
        "zenodo_image": _read_json_file(
            base / "model_results" / "03_screenshot_mobilenet" / "image_metrics.json"),
        "phish360_url": _read_json_file(
            base / "phish360_output" / "url_model_config.json"),
        "phish360_html": _read_json_file(
            base / "phish360_output" / "html_model_config.json"),
    }

    return {
        "fusion": fusion_config,
        "fusion_test": (fit_report or {}).get("test"),
        "fusion_validation_auc": (fit_report or {}).get("validation_auc"),
        "sanity_url_only": (fit_report or {}).get("sanity_url_only"),
        "models": {
            name: (None if data is None else {
                key: data.get(key)
                for key in (
                    "model", "selected_model", "architecture", "features",
                    "feature_names", "threshold", "validation_metrics",
                    "test_metrics", "input", "reason", "note"
                )
                if key in data
            })
            for name, data in models.items()
        }
    }


# ==================================================
# ADAPTIVE PREDICTION ENGINE
# ==================================================

def adaptive_prediction(
    url,
    web_text=None,
    html=None,
    screenshot=None
):

    # ----------------------------------------------
    # 1. Validate URL
    # ----------------------------------------------

    url = validate_url(url)

    warnings = []

    text = None

    image = None

    # ----------------------------------------------
    # 2. Detect available modalities
    # ----------------------------------------------

    text_available = bool(
        (web_text and web_text.strip())
        or (html and html.strip())
    )

    image_available = has_upload(screenshot)

    # ----------------------------------------------
    # 3. Validate required models
    # ----------------------------------------------

    required_models = [
        "zenodo_url",
        "phish360_url",
        "fusion"
    ]

    if text_available:

        required_models.append(
            "phish360_html"
        )

    if image_available:

        required_models.append(
            "zenodo_image"
        )

    require(*required_models)

    # ----------------------------------------------
    # 4. Prepare text if available
    # ----------------------------------------------

    if text_available:

        text = resolve_text(
            web_text,
            html,
            warnings
        )

    # ----------------------------------------------
    # 5. Prepare screenshot if available
    # ----------------------------------------------

    if image_available:

        image = read_screenshot(screenshot)

    # ----------------------------------------------
    # 6. Execute available models
    # ----------------------------------------------

    def infer():

        scores = {}

        # Always execute BOTH URL classifiers

        scores["p_url_zenodo"] = (
            predict_zenodo_url(url)
        )

        scores["p_url_phish360"] = (
            predict_phish360_url(url)
        )

        # Execute screenshot model if available

        if image is not None:

            scores["p_image"] = (
                predict_image(image)
            )

        # Execute text model if available

        if text is not None:

            scores["p_html"] = (
                predict_html(text)
            )
            scores["text_chars"] = len(" ".join(text.split()))

        return scores

    scores = run_inference(infer)

    # ----------------------------------------------
    # 7. Adaptive hierarchical fusion
    # ----------------------------------------------

    return build_response(
        endpoint="final",
        scores=scores,
        warnings=warnings,
        url=url
    )


# ==================================================
# URL-ONLY PREDICTION
# ==================================================

@app.post("/predict/url")
def predict_url(
    url: str = Form(...)
):

    return adaptive_prediction(
        url=url
    )


# ==================================================
# URL + SCREENSHOT
# ==================================================

@app.post("/predict/zenodo")
def predict_zenodo(
    url: str = Form(...),
    screenshot: Optional[UploadFile] = File(None)
):

    if not has_upload(screenshot):

        raise HTTPException(
            status_code=422,
            detail="A screenshot is required for this endpoint."
        )

    return adaptive_prediction(
        url=url,
        screenshot=screenshot
    )


# ==================================================
# URL + HTML / TEXT
# ==================================================

@app.post("/predict/phish360")
def predict_phish360(
    url: str = Form(...),
    web_text: Optional[str] = Form(None),
    html: Optional[str] = Form(None)
):

    if not (
        (web_text and web_text.strip())
        or (html and html.strip())
    ):

        raise HTTPException(
            status_code=422,
            detail="Page content is required for this endpoint."
        )

    return adaptive_prediction(
        url=url,
        web_text=web_text,
        html=html
    )


# ==================================================
# ADAPTIVE FINAL PREDICTION
# ==================================================

@app.post("/predict/final")
def predict_final(
    url: str = Form(...),
    web_text: Optional[str] = Form(None),
    html: Optional[str] = Form(None),
    screenshot: Optional[UploadFile] = File(None)
):

    return adaptive_prediction(
        url=url,
        web_text=web_text,
        html=html,
        screenshot=screenshot
    )
