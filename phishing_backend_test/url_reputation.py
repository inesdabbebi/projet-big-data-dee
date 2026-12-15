"""
Domain reputation and explicit risk indicators.

The ML models only see lexical features. This module adds two things a
real phishing filter always has, without visiting the URL:

1. A small allowlist of very well-known registrable domains. Pages on
   those domains are capped to a low score, EXCEPT on hosts where anyone
   can publish content (sites.google.com, *.s3.amazonaws.com, forms ...),
   which are often abused by phishing kits.
2. Strong, explainable phishing indicators (IP address host, "@" in the
   authority, punycode, a famous brand inside a foreign domain, ...).
   They raise the score to a minimum value.

Every adjustment is reported in the API answer ("reputation" block), and
the raw fused model score stays available as "model_score".
"""

import ipaddress
import re
from urllib.parse import urlsplit

# Multi-label public suffixes that matter for the domains below.
# (Simplified: no full Public Suffix List, to avoid a new dependency.)
MULTI_PART_SUFFIXES = {
    "co.uk", "org.uk", "ac.uk", "gov.uk", "com.au", "net.au", "org.au",
    "co.jp", "ne.jp", "or.jp", "com.br", "com.mx", "com.tr", "com.tn",
    "co.in", "co.za", "com.cn", "com.hk", "com.sg", "co.kr", "co.nz",
    "com.ar", "com.eg", "com.sa", "co.id", "com.my", "com.ph", "com.pk",
}

# Brand -> registrable domains owned by the brand.
BRANDS = {
    "google": {"google.com", "google.fr", "google.co.uk", "google.de", "google.tn",
               "gmail.com", "youtube.com", "googleusercontent.com", "gstatic.com",
               "googleapis.com", "goo.gl", "g.co", "android.com", "blogger.com"},
    "microsoft": {"microsoft.com", "live.com", "outlook.com", "office.com",
                  "office365.com", "microsoftonline.com", "bing.com", "msn.com",
                  "sharepoint.com", "onedrive.com", "skype.com", "xbox.com",
                  "windows.com", "azure.com", "1drv.ms"},
    "office365": {"office.com", "office365.com", "microsoft.com"},
    "outlook": {"outlook.com", "live.com", "microsoft.com", "office.com"},
    "apple": {"apple.com", "icloud.com", "me.com"},
    "icloud": {"icloud.com", "apple.com"},
    "paypal": {"paypal.com", "paypal.me", "paypalobjects.com"},
    "amazon": {"amazon.com", "amazon.fr", "amazon.de", "amazon.co.uk", "amazon.it",
               "amazon.es", "amazon.ca", "amazon.co.jp", "amazon.in", "amazonaws.com",
               "amazon.com.br", "amazon.com.mx", "amazon.com.au", "a2z.com", "amzn.to"},
    "facebook": {"facebook.com", "fb.com", "fb.me", "fbcdn.net", "meta.com", "messenger.com"},
    "instagram": {"instagram.com", "cdninstagram.com"},
    "whatsapp": {"whatsapp.com", "whatsapp.net", "wa.me"},
    "netflix": {"netflix.com", "nflxext.com", "nflximg.net"},
    "linkedin": {"linkedin.com", "lnkd.in", "licdn.com"},
    "twitter": {"twitter.com", "x.com", "t.co", "twimg.com"},
    "dropbox": {"dropbox.com", "dropboxusercontent.com", "db.tt"},
    "docusign": {"docusign.com", "docusign.net"},
    "adobe": {"adobe.com", "adobelogin.com", "typekit.net"},
    "dhl": {"dhl.com", "dhl.de", "dhl.fr"},
    "fedex": {"fedex.com"},
    "ups": {"ups.com"},
    "wellsfargo": {"wellsfargo.com"},
    "chase": {"chase.com", "jpmorganchase.com"},
    "bankofamerica": {"bankofamerica.com", "bofa.com"},
    "citibank": {"citibank.com", "citi.com"},
    "hsbc": {"hsbc.com", "hsbc.co.uk", "hsbc.fr"},
    "binance": {"binance.com"},
    "coinbase": {"coinbase.com"},
    "metamask": {"metamask.io"},
    "steam": {"steampowered.com", "steamcommunity.com"},
    "ebay": {"ebay.com", "ebay.fr", "ebay.de", "ebay.co.uk"},
    "yahoo": {"yahoo.com", "yahoo.fr", "yimg.com"},
    "github": {"github.com", "githubusercontent.com", "github.io"},
    "laposte": {"laposte.fr", "laposte.net"},
    "ameli": {"ameli.fr"},
}

# Brand tokens are only searched in the host name (not in the path).
# Short or ambiguous tokens are left out on purpose (e.g. "ups" alone).
BRAND_TOKENS = sorted(
    (brand for brand in BRANDS if len(brand) >= 5), key=len, reverse=True
)

# Very popular registrable domains (in addition to all brand domains).
TRUSTED_EXTRA = {
    "wikipedia.org", "wikimedia.org", "wiktionary.org", "stackoverflow.com",
    "stackexchange.com", "reddit.com", "mozilla.org", "python.org", "pypi.org",
    "npmjs.com", "gitlab.com", "bitbucket.org", "docker.com", "kaggle.com",
    "zoom.us", "slack.com", "notion.so", "spotify.com", "twitch.tv", "tiktok.com",
    "pinterest.com", "tumblr.com", "medium.com", "quora.com", "imdb.com",
    "bbc.co.uk", "bbc.com", "cnn.com", "nytimes.com", "lemonde.fr", "france24.com",
    "aliexpress.com", "alibaba.com", "booking.com", "airbnb.com", "tripadvisor.com",
    "w3schools.com", "coursera.org", "udemy.com", "edx.org", "openai.com",
    "anthropic.com", "claude.ai", "cloudflare.com", "oracle.com", "ibm.com",
    "salesforce.com", "intel.com", "nvidia.com", "samsung.com", "sony.com",
    "gouv.fr", "service-public.fr", "europa.eu", "who.int", "un.org",
}

TRUSTED_DOMAINS = set(TRUSTED_EXTRA).union(*BRANDS.values())

# Hosts / domains where anyone can publish a page: never trusted blindly.
USER_CONTENT_HOSTS = {
    "sites.google.com", "docs.google.com", "drive.google.com", "forms.gle",
    "script.google.com", "storage.googleapis.com", "firebasestorage.googleapis.com",
    "googleusercontent.com", "blogger.com", "goo.gl", "g.co",
    "github.io", "githubusercontent.com", "gitlab.io",
    "amazonaws.com", "s3.amazonaws.com", "cloudfront.net",
    "sharepoint.com", "1drv.ms", "onedrive.com", "forms.office.com",
    "dropboxusercontent.com", "db.tt", "paypal.me", "t.co", "lnkd.in", "amzn.to",
    "wa.me", "fb.me", "medium.com", "notion.so", "tumblr.com", "reddit.com",
    "pages.dev", "workers.dev", "vercel.app", "netlify.app", "web.app",
    "firebaseapp.com", "herokuapp.com", "glitch.me", "repl.co", "weebly.com",
    "wixsite.com", "000webhostapp.com", "blogspot.com", "ipfs.io",
    "forms.app", "jotform.com", "typeform.com", "wufoo.com", "webflow.io",
    "wordpress.com", "canva.site", "square.site", "mystrikingly.com", "godaddysites.com",
    "translate.goog", "r2.dev", "ngrok.io", "ngrok-free.app", "surge.sh", "framer.app",
}

URL_SHORTENERS = {
    "bit.ly", "tinyurl.com", "t.co", "goo.gl", "is.gd", "ow.ly", "buff.ly",
    "cutt.ly", "rebrand.ly", "shorturl.at", "rb.gy", "t.ly", "did.li", "citly.me",
    "tiny.cc", "s.id", "v.gd", "qrco.de",
}

SUSPICIOUS_TLDS = {
    "zip", "mov", "xyz", "top", "tk", "ml", "ga", "cf", "gq", "icu", "cyou",
    "rest", "sbs", "cfd", "click", "country", "kim", "work", "support", "buzz",
    "monster", "quest", "lol", "shop", "live", "online", "site",
}

SENSITIVE_WORDS = (
    "login", "log-in", "signin", "sign-in", "verify", "verification", "account",
    "update", "secure", "security", "unlock", "suspend", "confirm", "password",
    "billing", "wallet", "recover", "webscr", "authenticate",
)

# Score bounds applied by the rules.
TRUSTED_MAX_SCORE = 0.10
UNVERIFIABLE_MIN_SCORE = 0.55
STRONG_MIN_SCORE = 0.85
MEDIUM_MIN_SCORE = 0.65


def registrable_domain(host):
    labels = host.split(".")
    if len(labels) >= 3 and ".".join(labels[-2:]) in MULTI_PART_SUFFIXES:
        return ".".join(labels[-3:])
    return ".".join(labels[-2:])


# Brands that are also ordinary words: only an exact host label counts.
AMBIGUOUS_BRANDS = {"steam", "chase", "ameli", "adobe", "apple"}

# Common character swaps used to imitate a brand (amaz0n, paypa1, g00gle).
LOOKALIKE = str.maketrans({"0": "o", "1": "l", "3": "e", "4": "a", "5": "s", "7": "t"})


def brands_in_host(host):
    """Brands whose name starts a label of the host (labels split on '.' and '-')."""
    parts = [p for p in re.split(r"[.\-]", host) if p]
    variants = set(parts) | {p.translate(LOOKALIKE) for p in parts}
    found = []
    for brand in BRAND_TOKENS:
        for part in variants:
            if part == brand or (
                brand not in AMBIGUOUS_BRANDS and part.startswith(brand)
            ) or (
                brand == "apple" and part in ("appleid", "applecare", "applestore")
            ):
                found.append(brand)
                break
    return found


def _is_ip(host):
    try:
        ipaddress.ip_address(host.strip("[]"))
        return True
    except ValueError:
        return bool(re.fullmatch(r"(0x[0-9a-f]+|\d+)", host))  # 0x7f000001, 2130706433


def _host_matches(host, domains):
    return any(host == d or host.endswith("." + d) for d in domains)


def analyse_url(url):
    """Returns the reputation facts of a URL (no network access)."""
    parsed = urlsplit(url.strip())
    host = (parsed.hostname or "").lower().rstrip(".")
    domain = registrable_domain(host)
    tld = host.rsplit(".", 1)[-1] if "." in host else ""
    lowered = url.lower()

    strong, medium, info = [], [], []

    if _is_ip(host):
        strong.append("L'hôte est une adresse IP brute au lieu d'un nom de domaine.")

    if "@" in (parsed.netloc or ""):
        strong.append("L'URL contient « @ » avant l'hôte, ce qui masque la vraie destination.")

    if "xn--" in host:
        medium.append("L'hôte utilise du punycode (xn--), qui peut imiter un autre domaine.")

    if host and "." not in host and host != "localhost" and not _is_ip(host):
        strong.append(
            f"L'hôte « {host} » n'a pas d'extension (.com, .fr…) : ce n'est pas "
            "une adresse publique valide. Vérifiez l'URL (ex. www.{host}.com)."
            .replace("{host}", host)
        )

    for brand in brands_in_host(host if "." in host else ""):
        # Brand TLDs such as lens.google or about.google belong to the brand.
        if domain not in BRANDS[brand] and tld != brand:
            strong.append(
                f"L'hôte cite la marque « {brand} » mais ne lui appartient pas "
                f"(domaine enregistrable : {domain})."
            )
            break

    if tld in SUSPICIOUS_TLDS:
        medium.append(f"L'extension « .{tld} » est fréquemment utilisée pour le phishing.")

    if host.count(".") >= 4 and not _is_ip(host):
        medium.append("L'hôte comporte de nombreux niveaux de sous-domaines.")

    if host.count("-") >= 3:
        medium.append("L'hôte contient de nombreux tirets.")

    shortener = domain in URL_SHORTENERS or host in URL_SHORTENERS
    if shortener:
        medium.append("Lien raccourci : la destination finale est masquée et ne peut pas être vérifiée.")

    if re.search(r"/wp-(includes|content|admin)/.*\.php", parsed.path.lower()):
        strong.append("Script PHP dans un dossier système WordPress, typique d'un site piraté hébergeant un kit de phishing.")

    hits = [w for w in SENSITIVE_WORDS if w in lowered]
    if hits:
        info.append("Mots sensibles dans l'URL : " + ", ".join(hits[:4]) + ".")

    if parsed.scheme.lower() == "http":
        info.append("La connexion n'est pas chiffrée (http).")

    user_content = _host_matches(host, USER_CONTENT_HOSTS)
    trusted = (
        not user_content
        and not strong
        and _host_matches(host, TRUSTED_DOMAINS)
        and "xn--" not in host
    )

    if user_content:
        medium.append(
            f"« {host} » héberge du contenu publié par n'importe qui : la "
            "réputation du domaine ne garantit pas cette page."
        )

    return {
        "url_shortener": shortener,
        "host": host,
        "registrable_domain": domain,
        "trusted_domain": trusted,
        "user_content_host": user_content,
        "strong_indicators": strong,
        "medium_indicators": medium,
        "info_indicators": info,
    }


def adjust_score(model_score, facts, threshold=0.5):
    """Combine the fused model score with the reputation facts.

    The bounds follow the decision threshold of the analysis mode, so a
    rule always produces the decision it states:
    - known legitimate domain: score <= min(0.10, threshold / 2);
    - strong indicator: score >= max(0.85, threshold + 0.10);
    - shortened link: score >= max(0.55, threshold + 0.05);
    - two or more medium indicators: score >= max(0.65, threshold + 0.05).
    """
    score = model_score
    rules = []

    def raise_to(bound, message):
        nonlocal score
        bound = min(bound, 0.99)
        if score < bound:
            rules.append(f"{message} (score relevé à {bound:.2f}).")
        score = max(score, bound)

    if facts["trusted_domain"]:
        cap = min(TRUSTED_MAX_SCORE, threshold / 2)
        if score > cap:
            rules.append(
                f"Domaine légitime connu ({facts['registrable_domain']}) : "
                f"score plafonné à {cap:.2f}."
            )
        score = min(score, cap)
    elif facts["strong_indicators"]:
        raise_to(max(STRONG_MIN_SCORE, threshold + 0.10), "Indicateur fort de phishing")
    elif facts["url_shortener"]:
        raise_to(
            max(UNVERIFIABLE_MIN_SCORE, threshold + 0.05),
            "Lien raccourci : la destination ne peut pas être vérifiée, l'URL est donc traitée comme suspecte",
        )
    elif len(facts["medium_indicators"]) >= 2:
        raise_to(max(MEDIUM_MIN_SCORE, threshold + 0.05), "Plusieurs indicateurs suspects")

    return score, rules
