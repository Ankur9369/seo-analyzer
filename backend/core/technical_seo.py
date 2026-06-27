"""
Technical SEO Module — HTTPS, robots.txt, sitemap, canonical, structured data, indexability, etc.
"""
from bs4 import BeautifulSoup
from urllib.parse import urlparse, urljoin
from .crawler import fetch_text_resource
import re
import json


async def analyze_technical_seo(soup: BeautifulSoup, url: str, fetch_result: dict) -> dict:
    results = {}
    parsed = urlparse(url)
    base = f"{parsed.scheme}://{parsed.netloc}"

    # ── HTTPS / SSL ──────────────────────────────────────────────
    is_https = parsed.scheme == "https"
    ssl_valid = fetch_result.get("ssl_valid")
    results["https"] = {
        "is_https": is_https,
        "ssl_valid": ssl_valid,
        "status": "good" if is_https and ssl_valid else ("warning" if is_https and not ssl_valid else "poor"),
        "recommendation": (
            "HTTPS is properly configured." if is_https and ssl_valid
            else "HTTPS enabled but SSL certificate has issues." if is_https
            else "Site is not using HTTPS. Migrate to HTTPS for security and SEO."
        ),
    }

    # ── Redirect Handling ────────────────────────────────────────
    redirect_chain = fetch_result.get("redirect_chain", [])
    final_url = fetch_result.get("final_url", url)
    results["redirects"] = {
        "redirect_count": len(redirect_chain),
        "chain": redirect_chain,
        "final_url": final_url,
        "status": "good" if len(redirect_chain) <= 1 else ("warning" if len(redirect_chain) <= 3 else "poor"),
        "recommendation": (
            "No redirects or a single clean redirect." if len(redirect_chain) <= 1
            else f"Redirect chain has {len(redirect_chain)} hops — consider reducing."
        ),
    }

    # ── robots.txt ───────────────────────────────────────────────
    robots_url = urljoin(base, "/robots.txt")
    robots_content = await fetch_text_resource(robots_url)
    results["robots_txt"] = {
        "found": robots_content is not None,
        "url": robots_url,
        "content_preview": robots_content[:500] if robots_content else None,
        "status": "good" if robots_content else "warning",
        "recommendation": "robots.txt found." if robots_content else "robots.txt not found. Create one to guide crawlers.",
    }

    # ── Sitemap.xml ──────────────────────────────────────────────
    sitemap_url = urljoin(base, "/sitemap.xml")
    sitemap_content = await fetch_text_resource(sitemap_url)
    # Also check if robots.txt mentions a sitemap
    sitemap_from_robots = None
    if robots_content:
        m = re.search(r"Sitemap:\s*(\S+)", robots_content, re.I)
        if m:
            sitemap_from_robots = m.group(1)

    results["sitemap"] = {
        "found": sitemap_content is not None,
        "url": sitemap_url,
        "sitemap_in_robots": sitemap_from_robots,
        "status": "good" if sitemap_content else "warning",
        "recommendation": "sitemap.xml found." if sitemap_content else "sitemap.xml not found. Create and submit a sitemap.",
    }

    # ── Canonical Tag ────────────────────────────────────────────
    canonical = soup.find("link", rel=lambda r: r and "canonical" in r)
    canonical_href = canonical.get("href", "").strip() if canonical else None
    results["canonical"] = {
        "found": canonical is not None,
        "value": canonical_href,
        "matches_url": canonical_href == final_url if canonical_href else None,
        "status": "good" if canonical else "warning",
        "recommendation": (
            f"Canonical set to: {canonical_href}" if canonical
            else "No canonical tag. Add <link rel='canonical'> to avoid duplicate content."
        ),
    }

    # ── Indexability ─────────────────────────────────────────────
    robots_meta = soup.find("meta", attrs={"name": re.compile("^robots$", re.I)})
    robots_meta_content = robots_meta.get("content", "").lower() if robots_meta else ""
    x_robots = fetch_result.get("headers", {}).get("X-Robots-Tag", "").lower()
    is_noindex = "noindex" in robots_meta_content or "noindex" in x_robots
    is_nofollow = "nofollow" in robots_meta_content or "nofollow" in x_robots
    results["indexability"] = {
        "indexable": not is_noindex,
        "noindex": is_noindex,
        "nofollow": is_nofollow,
        "robots_meta_content": robots_meta_content or None,
        "x_robots_tag": x_robots or None,
        "status": "poor" if is_noindex else "good",
        "recommendation": (
            "Page is blocked from indexing (noindex directive found)." if is_noindex
            else "Page is indexable."
        ),
    }

    # ── Mobile Friendliness ──────────────────────────────────────
    viewport = soup.find("meta", attrs={"name": re.compile("^viewport$", re.I)})
    viewport_content = viewport.get("content", "") if viewport else ""
    has_viewport = viewport is not None
    is_responsive = "width=device-width" in viewport_content
    results["mobile_friendliness"] = {
        "has_viewport_meta": has_viewport,
        "viewport_content": viewport_content or None,
        "is_responsive": is_responsive,
        "status": "good" if is_responsive else ("warning" if has_viewport else "poor"),
        "recommendation": (
            "Viewport meta tag is correctly configured for mobile." if is_responsive
            else "Viewport meta tag is missing or incorrectly set. Add: <meta name='viewport' content='width=device-width, initial-scale=1'>."
        ),
    }

    # ── Structured Data ──────────────────────────────────────────
    ld_json_tags = soup.find_all("script", type="application/ld+json")
    structured_data = []
    for tag in ld_json_tags:
        try:
            data = json.loads(tag.string or "{}")
            structured_data.append(data.get("@type", "Unknown"))
        except Exception:
            pass
    microdata = bool(soup.find(attrs={"itemscope": True}))
    results["structured_data"] = {
        "json_ld_count": len(ld_json_tags),
        "types_found": structured_data,
        "microdata_present": microdata,
        "status": "good" if structured_data or microdata else "warning",
        "recommendation": (
            f"Structured data found: {', '.join(structured_data)}." if structured_data
            else "No structured data detected. Add JSON-LD schema markup to improve rich snippets."
        ),
    }

    return results
