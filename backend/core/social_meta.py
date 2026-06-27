"""
Social / Trust Metadata Module — Open Graph, Twitter Cards, favicon.
"""
from bs4 import BeautifulSoup
import re


def analyze_social_meta(soup: BeautifulSoup, url: str) -> dict:
    results = {}

    # ── Open Graph ────────────────────────────────────────────────
    og_tags = {}
    for tag in soup.find_all("meta", property=re.compile(r"^og:", re.I)):
        prop = tag.get("property", "").lower()
        content = tag.get("content", "")
        og_tags[prop] = content

    required_og = {"og:title", "og:description", "og:image", "og:url"}
    missing_og = required_og - set(og_tags.keys())
    results["open_graph"] = {
        "tags": og_tags,
        "missing": list(missing_og),
        "status": "good" if not missing_og else ("warning" if len(missing_og) <= 2 else "poor"),
        "recommendation": (
            "All essential Open Graph tags present." if not missing_og
            else f"Missing OG tags: {', '.join(missing_og)}."
        ),
    }

    # ── Twitter Card ─────────────────────────────────────────────
    twitter_tags = {}
    for tag in soup.find_all("meta", attrs={"name": re.compile(r"^twitter:", re.I)}):
        name = tag.get("name", "").lower()
        content = tag.get("content", "")
        twitter_tags[name] = content

    required_tw = {"twitter:card", "twitter:title", "twitter:description"}
    missing_tw = required_tw - set(twitter_tags.keys())
    results["twitter_card"] = {
        "tags": twitter_tags,
        "missing": list(missing_tw),
        "status": "good" if not missing_tw else ("warning" if len(missing_tw) <= 1 else "poor"),
        "recommendation": (
            "Twitter Card tags are properly set." if not missing_tw
            else f"Missing Twitter tags: {', '.join(missing_tw)}."
        ),
    }

    # ── Favicon ───────────────────────────────────────────────────
    favicon = (
        soup.find("link", rel=lambda r: r and ("icon" in r or "shortcut" in r))
        or soup.find("link", rel="icon")
    )
    results["favicon"] = {
        "found": favicon is not None,
        "href": favicon.get("href") if favicon else None,
        "status": "good" if favicon else "warning",
        "recommendation": "Favicon found." if favicon else "No favicon detected. Add a favicon for brand recognition.",
    }

    # ── Language ──────────────────────────────────────────────────
    html_tag = soup.find("html")
    lang = html_tag.get("lang", "") if html_tag else ""
    results["language"] = {
        "lang_attribute": lang or None,
        "status": "good" if lang else "warning",
        "recommendation": f"Language set to '{lang}'." if lang else "HTML lang attribute is missing. Add lang attribute to <html> tag.",
    }

    return results
