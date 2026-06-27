"""
Main Analyzer — orchestrates all modules and assembles the full SEO report.
"""
from bs4 import BeautifulSoup
from datetime import datetime, timezone
from urllib.parse import urlparse

from .crawler import fetch_url
from .seo_audit import analyze_seo_audit
from .technical_seo import analyze_technical_seo
from .content_analysis import analyze_content
from .performance import analyze_performance
from .social_meta import analyze_social_meta
from .scoring import calculate_scores


def normalize_url(url: str) -> str:
    url = url.strip()
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    return url


async def run_analysis(url: str) -> dict:
    url = normalize_url(url)
    parsed = urlparse(url)
    domain = parsed.netloc

    # 1. Fetch the page
    fetch_result = await fetch_url(url)
    if fetch_result.get("error"):
        return {
            "url": url,
            "domain": domain,
            "error": fetch_result["error"],
            "analyzed_at": datetime.now(timezone.utc).isoformat(),
        }

    html = fetch_result["html"]
    soup = BeautifulSoup(html, "lxml")

    # 2. Run all analysis modules
    seo_audit = analyze_seo_audit(soup, url)
    technical_seo = await analyze_technical_seo(soup, url, fetch_result)
    content_analysis = analyze_content(soup, url)
    performance = analyze_performance(soup, html, fetch_result)
    social_meta = analyze_social_meta(soup, url)

    # 3. Assemble report
    report = {
        "url": url,
        "final_url": fetch_result.get("final_url", url),
        "domain": domain,
        "status_code": fetch_result.get("status_code"),
        "analyzed_at": datetime.now(timezone.utc).isoformat(),
        "seo_audit": seo_audit,
        "technical_seo": technical_seo,
        "content_analysis": content_analysis,
        "performance": performance,
        "social_meta": social_meta,
    }

    # 4. Calculate scores
    report["scores"] = calculate_scores(report)

    # 5. Generate priority recommendations
    report["priority_recommendations"] = generate_priorities(report)

    return report


def generate_priorities(report: dict) -> list:
    """
    Generate a sorted list of top-priority recommendations.
    Each item: {priority: high|medium|low, category: str, issue: str, recommendation: str}
    """
    issues = []

    def add(priority, category, issue, rec):
        issues.append({"priority": priority, "category": category, "issue": issue, "recommendation": rec})

    scores = report.get("scores", {})
    tech = report.get("technical_seo", {})
    onpage = report.get("seo_audit", {})
    perf = report.get("performance", {})
    content = report.get("content_analysis", {})
    social = report.get("social_meta", {})

    # Technical
    if not tech.get("https", {}).get("is_https"):
        add("high", "Technical SEO", "No HTTPS", "Migrate to HTTPS immediately.")
    if not tech.get("indexability", {}).get("indexable", True):
        add("high", "Technical SEO", "Page blocked from indexing", "Remove noindex directive if unintentional.")
    if not tech.get("canonical", {}).get("found"):
        add("medium", "Technical SEO", "Missing canonical tag", "Add <link rel='canonical'> to prevent duplicate content.")
    if not tech.get("robots_txt", {}).get("found"):
        add("medium", "Technical SEO", "robots.txt missing", "Create robots.txt to guide search crawlers.")
    if not tech.get("sitemap", {}).get("found"):
        add("medium", "Technical SEO", "sitemap.xml missing", "Create and submit a sitemap.xml.")
    if not tech.get("mobile_friendliness", {}).get("is_responsive"):
        add("high", "Technical SEO", "Not mobile-friendly", "Add viewport meta tag for mobile responsiveness.")

    # On-Page
    title_st = onpage.get("meta_title", {}).get("status", "")
    if title_st != "good":
        add("high", "On-Page SEO", f"Meta title issue ({title_st})", onpage.get("meta_title", {}).get("recommendation", ""))
    desc_st = onpage.get("meta_description", {}).get("status", "")
    if desc_st != "good":
        add("high", "On-Page SEO", f"Meta description issue ({desc_st})", onpage.get("meta_description", {}).get("recommendation", ""))
    h1_st = onpage.get("headings", {}).get("status", "")
    if h1_st != "good":
        add("medium", "On-Page SEO", f"H1 issue ({h1_st})", onpage.get("headings", {}).get("recommendation", ""))

    # Content
    wc = content.get("content_length", {}).get("word_count", 0)
    if wc < 300:
        add("high", "Content", "Very thin content", f"Only {wc} words. Aim for 900+.")
    elif wc < 900:
        add("medium", "Content", "Low word count", f"{wc} words. Consider adding more content.")

    # Performance
    rt = perf.get("response_time", {}).get("value_ms", 0)
    if rt > 1500:
        add("high", "Performance", f"Slow response ({rt}ms)", "Optimize server, use CDN, or enable caching.")
    if perf.get("compression", {}).get("status") != "good":
        add("medium", "Performance", "No compression", "Enable GZIP/Brotli on the server.")

    # Social
    if social.get("open_graph", {}).get("status") == "poor":
        add("low", "Social", "Missing Open Graph tags", "Add og:title, og:description, og:image, og:url.")

    priority_order = {"high": 0, "medium": 1, "low": 2}
    issues.sort(key=lambda x: priority_order[x["priority"]])
    return issues[:15]
