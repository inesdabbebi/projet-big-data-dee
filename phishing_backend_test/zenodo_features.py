
import math
from collections import Counter
from urllib.parse import urlsplit


FEATURES = [
    "entropy",
    "url_length",
    "num_www",
    "ratio_digits_url",
    "num_subdomains",
    "length_hostname",
    "num_dots",
    "num_hyphens",
    "ratio_digits_host",
    "prefix_suffix",
    "num_question_mark",
    "num_eq",
]


def shannon_entropy(text):
    if not text:
        return 0.0

    counts = Counter(text)
    length = len(text)

    return -sum(
        (count / length) * math.log2(count / length)
        for count in counts.values()
    )


def extract_zenodo_features(url: str) -> dict:

    if not isinstance(url, str) or not url.strip():
        raise ValueError("URL must be a non-empty string.")

    url = url.strip()

    parsed = urlsplit(url)

    if parsed.scheme.lower() not in ("http", "https"):
        raise ValueError("Only HTTP and HTTPS URLs are supported.")

    try:
        hostname = (parsed.hostname or "").lower()
    except ValueError as exc:
        raise ValueError("Invalid URL hostname.") from exc

    if not hostname:
        raise ValueError("URL hostname is missing.")

    host_parts = [
        part for part in hostname.split(".")
        if part
    ]

    # Simple lexical estimate of subdomain count.
    num_subdomains = max(0, len(host_parts) - 2)

    url_digits = sum(c.isdigit() for c in url)
    host_digits = sum(c.isdigit() for c in hostname)

    return {
        "entropy": shannon_entropy(url),
        "url_length": float(len(url)),
        "num_www": float(url.lower().count("www")),
        "ratio_digits_url": url_digits / max(len(url), 1),
        "num_subdomains": float(num_subdomains),
        "length_hostname": float(len(hostname)),
        "num_dots": float(url.count(".")),
        "num_hyphens": float(url.count("-")),
        "ratio_digits_host": host_digits / max(len(hostname), 1),
        "prefix_suffix": float("-" in hostname),
        "num_question_mark": float(url.count("?")),
        "num_eq": float(url.count("=")),
    }
