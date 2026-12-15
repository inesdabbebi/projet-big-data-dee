# zenodo_live_features.py
# Created by Notebook 11. Must stay identical to the extractor that
# the url_live_gbt_api model was trained with.

import ipaddress
import math
from collections import Counter
from urllib.parse import urlsplit

FEATURE_VERSION = "live_lexical_v1"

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

DIGITS = "0123456789"


def shannon_entropy(text):
    if not text:
        return 0.0

    counts = Counter(text)
    n = len(text)

    entropy = -sum(
        (count / n) * math.log2(count / n)
        for count in counts.values()
    )

    # "+ 0.0" turns a negative zero into 0.0.
    return entropy + 0.0


def count_digits(text):
    return sum(1 for char in text if char in DIGITS)


def is_ip_address(hostname):
    try:
        ipaddress.ip_address(hostname)
        return True
    except ValueError:
        return False


def extract_zenodo_features(url):
    if not isinstance(url, str) or not url.strip():
        raise ValueError("URL must be a non-empty string.")

    url = url.strip()

    # Raises ValueError for malformed URLs (for example a broken IPv6 host).
    parsed = urlsplit(url)

    if parsed.scheme.lower() not in ("http", "https"):
        raise ValueError("Only http and https URLs are supported.")

    hostname = (parsed.hostname or "").lower()

    if not hostname:
        raise ValueError("The URL has no host name.")

    # Simple hostname-based approximation, not a Public Suffix List
    # calculation: labels beyond the last two count as subdomains.
    # IP addresses have no subdomains.
    if is_ip_address(hostname):
        num_subdomains = 0
    else:
        num_subdomains = max(len(hostname.split(".")) - 2, 0)

    features = {
        "entropy": shannon_entropy(url),
        "url_length": len(url),
        "num_www": url.lower().count("www"),
        "ratio_digits_url": count_digits(url) / len(url),
        "num_subdomains": num_subdomains,
        "length_hostname": len(hostname),
        "num_dots": url.count("."),
        "num_hyphens": url.count("-"),
        "ratio_digits_host": count_digits(hostname) / len(hostname),
        "prefix_suffix": 1 if "-" in hostname else 0,
        "num_question_mark": url.count("?"),
        "num_eq": url.count("="),
    }

    return {name: float(features[name]) for name in FEATURES}


def origin_url(url):
    """scheme://host of a URL (lower-case, no port, path, query or fragment).

    The Zenodo legitimate URLs are all bare home pages, so the Zenodo URL
    model is trained and applied on the origin only (see
    train_zenodo_host_model.py)."""
    if not isinstance(url, str) or not url.strip():
        raise ValueError("URL must be a non-empty string.")

    parsed = urlsplit(url.strip())
    scheme = parsed.scheme.lower()

    if scheme not in ("http", "https"):
        raise ValueError("Only http and https URLs are supported.")

    hostname = (parsed.hostname or "").lower()

    if not hostname:
        raise ValueError("The URL has no host name.")

    if ":" in hostname:  # IPv6 literal
        hostname = f"[{hostname}]"

    return f"{scheme}://{hostname}"


def extract_zenodo_host_features(url):
    """Features of the url_host_gbt_api model: the 12 lexical features
    computed on the origin of the URL."""
    return extract_zenodo_features(origin_url(url))
