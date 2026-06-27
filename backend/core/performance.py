"""
Performance Analysis Module — page size, response time, resource hints, basic speed metrics.
"""
from bs4 import BeautifulSoup
import re


def analyze_performance(soup: BeautifulSoup, html: str, fetch_result: dict) -> dict:
    results = {}
    response_time = fetch_result.get("response_time_ms", 0)
    html_size_kb = round(len(html.encode("utf-8")) / 1024, 2)

    # ── Response Time ────────────────────────────────────────────
    if response_time < 600:
        rt_status = "good"
        rt_rec = f"Fast server response time ({response_time}ms)."
    elif response_time < 1500:
        rt_status = "warning"
        rt_rec = f"Moderate response time ({response_time}ms). Aim for under 600ms."
    else:
        rt_status = "poor"
        rt_rec = f"Slow response time ({response_time}ms). Investigate server performance."

    results["response_time"] = {
        "value_ms": response_time,
        "status": rt_status,
        "recommendation": rt_rec,
    }

    # ── HTML Size ────────────────────────────────────────────────
    if html_size_kb < 100:
        size_status = "good"
        size_rec = f"HTML size is optimal ({html_size_kb} KB)."
    elif html_size_kb < 300:
        size_status = "warning"
        size_rec = f"HTML is moderately large ({html_size_kb} KB). Minify HTML if possible."
    else:
        size_status = "poor"
        size_rec = f"HTML is very large ({html_size_kb} KB). Reduce HTML size."

    results["page_size"] = {
        "html_size_kb": html_size_kb,
        "status": size_status,
        "recommendation": size_rec,
    }

    # ── Scripts & Stylesheets ────────────────────────────────────
    scripts = soup.find_all("script", src=True)
    async_scripts = [s for s in scripts if s.get("async") is not None or s.get("defer") is not None]
    blocking_scripts = [s for s in scripts if s.get("async") is None and s.get("defer") is None]
    stylesheets = soup.find_all("link", rel=lambda r: r and "stylesheet" in r)

    results["resources"] = {
        "total_scripts": len(scripts),
        "async_or_defer_scripts": len(async_scripts),
        "blocking_scripts": len(blocking_scripts),
        "total_stylesheets": len(stylesheets),
        "status": "good" if len(blocking_scripts) <= 2 else "warning",
        "recommendation": (
            f"{len(blocking_scripts)} render-blocking scripts found. Use async/defer attributes."
            if len(blocking_scripts) > 2
            else "Scripts are loaded efficiently."
        ),
    }

    # ── Resource Hints ────────────────────────────────────────────
    preload = soup.find_all("link", rel=lambda r: r and "preload" in r)
    prefetch = soup.find_all("link", rel=lambda r: r and "prefetch" in r)
    preconnect = soup.find_all("link", rel=lambda r: r and "preconnect" in r)
    results["resource_hints"] = {
        "preload": len(preload),
        "prefetch": len(prefetch),
        "preconnect": len(preconnect),
        "status": "good" if (preload or preconnect) else "warning",
        "recommendation": (
            "Resource hints detected (preload/preconnect)." if (preload or preconnect)
            else "No resource hints found. Consider preload/preconnect for critical assets."
        ),
    }

    # ── Image Optimization ───────────────────────────────────────
    images = soup.find_all("img")
    lazy_images = [img for img in images if img.get("loading") == "lazy"]
    webp_images = [img for img in images if ".webp" in (img.get("src") or "")]
    results["image_optimization"] = {
        "total_images": len(images),
        "lazy_loaded": len(lazy_images),
        "webp_format": len(webp_images),
        "status": "good" if len(lazy_images) >= len(images) * 0.5 or len(images) == 0 else "warning",
        "recommendation": (
            "Images are using lazy loading." if len(lazy_images) >= len(images) * 0.5 or len(images) == 0
            else f"Only {len(lazy_images)}/{len(images)} images use lazy loading. Add loading='lazy' attribute."
        ),
    }

    # ── Compression Hints ─────────────────────────────────────────
    headers = fetch_result.get("headers", {})
    content_encoding = headers.get("Content-Encoding", headers.get("content-encoding", "none"))
    results["compression"] = {
        "encoding": content_encoding,
        "status": "good" if content_encoding in ("gzip", "br", "deflate", "zstd") else "warning",
        "recommendation": (
            f"Compression enabled ({content_encoding})." if content_encoding not in ("none", "")
            else "No compression detected. Enable GZIP or Brotli on your server."
        ),
    }

    return results
