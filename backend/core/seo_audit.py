"""
SEO Audit Module — On-page SEO checks.
"""
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import re


def analyze_seo_audit(soup: BeautifulSoup, url: str) -> dict:
    results = {}
    parsed = urlparse(url)
    base = f"{parsed.scheme}://{parsed.netloc}"

    # ── Meta Title ──────────────────────────────────────────────
    title_tag = soup.find("title")
    title_text = title_tag.get_text(strip=True) if title_tag else ""
    title_len = len(title_text)
    results["meta_title"] = {
        "value": title_text,
        "length": title_len,
        "status": "good" if 30 <= title_len <= 60 else ("too_short" if title_len < 30 else "too_long"),
        "recommendation": (
            "Title looks good." if 30 <= title_len <= 60
            else f"Title is {'too short' if title_len < 30 else 'too long'} ({title_len} chars). Aim for 30–60 characters."
        ),
    }

    # ── Meta Description ────────────────────────────────────────
    desc_tag = soup.find("meta", attrs={"name": re.compile("^description$", re.I)})
    desc_text = desc_tag.get("content", "").strip() if desc_tag else ""
    desc_len = len(desc_text)
    results["meta_description"] = {
        "value": desc_text,
        "length": desc_len,
        "status": "good" if 50 <= desc_len <= 160 else ("missing" if desc_len == 0 else ("too_short" if desc_len < 50 else "too_long")),
        "recommendation": (
            "Description looks good." if 50 <= desc_len <= 160
            else "Missing meta description." if desc_len == 0
            else f"Description is {'too short' if desc_len < 50 else 'too long'} ({desc_len} chars). Aim for 50–160 characters."
        ),
    }

    # ── Heading Structure ───────────────────────────────────────
    headings = {}
    for level in range(1, 7):
        tags = soup.find_all(f"h{level}")
        headings[f"h{level}"] = [t.get_text(strip=True) for t in tags]

    h1_count = len(headings["h1"])
    results["headings"] = {
        "structure": headings,
        "h1_count": h1_count,
        "status": "good" if h1_count == 1 else ("missing" if h1_count == 0 else "multiple"),
        "recommendation": (
            "H1 is present and unique." if h1_count == 1
            else "No H1 tag found. Add exactly one H1." if h1_count == 0
            else f"Multiple H1 tags found ({h1_count}). Use only one H1 per page."
        ),
    }

    # ── Image Alt Tags ──────────────────────────────────────────
    images = soup.find_all("img")
    total_imgs = len(images)
    missing_alt = [img.get("src", "")[:80] for img in images if not img.get("alt")]
    results["images"] = {
        "total": total_imgs,
        "missing_alt_count": len(missing_alt),
        "missing_alt_examples": missing_alt[:5],
        "status": "good" if len(missing_alt) == 0 else ("warning" if len(missing_alt) < total_imgs / 2 else "poor"),
        "recommendation": (
            "All images have alt text." if len(missing_alt) == 0
            else f"{len(missing_alt)} of {total_imgs} images missing alt attributes."
        ),
    }

    # ── URL Structure ────────────────────────────────────────────
    path = parsed.path
    url_issues = []
    if "_" in path:
        url_issues.append("URL contains underscores; prefer hyphens.")
    if re.search(r"[A-Z]", path):
        url_issues.append("URL contains uppercase letters.")
    if len(path) > 115:
        url_issues.append("URL is very long (>115 chars).")
    results["url_structure"] = {
        "url": url,
        "path": path,
        "issues": url_issues,
        "status": "good" if not url_issues else "warning",
        "recommendation": "; ".join(url_issues) if url_issues else "URL structure looks clean.",
    }

    # ── Internal & External Links ────────────────────────────────
    all_links = soup.find_all("a", href=True)
    internal, external, nofollow = [], [], []
    for a in all_links:
        href = a["href"].strip()
        if not href or href.startswith("#") or href.startswith("mailto:") or href.startswith("tel:"):
            continue
        abs_href = urljoin(url, href)
        link_parsed = urlparse(abs_href)
        rel = a.get("rel", [])
        if isinstance(rel, str):
            rel = [rel]
        is_nf = "nofollow" in rel
        if link_parsed.netloc == parsed.netloc or not link_parsed.netloc:
            internal.append(abs_href[:120])
        else:
            external.append(abs_href[:120])
        if is_nf:
            nofollow.append(abs_href[:120])

    results["internal_links"] = {
        "count": len(internal),
        "examples": list(set(internal))[:10],
        "status": "good" if len(internal) >= 3 else "warning",
        "recommendation": f"Found {len(internal)} internal links." if len(internal) >= 3 else "Low internal links count. Add more internal links.",
    }
    results["external_links"] = {
        "count": len(external),
        "nofollow_count": len(nofollow),
        "examples": list(set(external))[:10],
        "status": "good",
        "recommendation": f"Found {len(external)} external links ({len(nofollow)} nofollow).",
    }

    return results
