"""
SEO Scoring Engine

Scoring Philosophy:
- Each category has a max of 100 points
- Points are deducted for issues, not awarded per check
- Final overall score = weighted average of all category scores

Category Weights:
  Technical SEO   : 30%
  On-Page SEO     : 30%
  Performance     : 20%
  Content Quality : 20%
"""


def _score(checks: list[tuple[str, bool, int]]) -> int:
    """
    checks = [(label, passed, deduction_if_failed), ...]
    Returns score from 0–100.
    """
    total_deduction = sum(d for _, passed, d in checks if not passed)
    return max(0, 100 - total_deduction)


def calculate_scores(report: dict) -> dict:
    tech = report.get("technical_seo", {})
    onpage = report.get("seo_audit", {})
    perf = report.get("performance", {})
    content = report.get("content_analysis", {})
    social = report.get("social_meta", {})

    # ─── Technical SEO Score (max 100) ───────────────────────────
    tech_checks = [
        ("HTTPS enabled", tech.get("https", {}).get("is_https", False), 20),
        ("SSL valid", tech.get("https", {}).get("ssl_valid", False), 10),
        ("robots.txt present", tech.get("robots_txt", {}).get("found", False), 5),
        ("sitemap.xml present", tech.get("sitemap", {}).get("found", False), 10),
        ("Canonical tag present", tech.get("canonical", {}).get("found", False), 10),
        ("Page is indexable", tech.get("indexability", {}).get("indexable", True), 20),
        ("Mobile viewport configured", tech.get("mobile_friendliness", {}).get("is_responsive", False), 15),
        ("Structured data present", tech.get("structured_data", {}).get("json_ld_count", 0) > 0, 10),
    ]
    technical_score = _score(tech_checks)

    # ─── On-Page SEO Score (max 100) ─────────────────────────────
    title_status = onpage.get("meta_title", {}).get("status", "poor")
    desc_status = onpage.get("meta_description", {}).get("status", "poor")
    h1_status = onpage.get("headings", {}).get("status", "poor")
    img_missing = onpage.get("images", {}).get("missing_alt_count", 99)
    total_imgs = onpage.get("images", {}).get("total", 1) or 1

    onpage_checks = [
        ("Meta title good", title_status == "good", 20),
        ("Meta description good", desc_status == "good", 20),
        ("Single H1 tag", h1_status == "good", 15),
        ("Images have alt text", img_missing / total_imgs <= 0.2, 15),
        ("URL structure clean", onpage.get("url_structure", {}).get("status", "poor") == "good", 10),
        ("Internal links present", onpage.get("internal_links", {}).get("status", "poor") == "good", 10),
        ("OG tags present", social.get("open_graph", {}).get("status", "poor") in ("good", "warning"), 5),
        ("Favicon present", social.get("favicon", {}).get("found", False), 5),
    ]
    onpage_score = _score(onpage_checks)

    # ─── Performance Score (max 100) ─────────────────────────────
    rt = perf.get("response_time", {}).get("value_ms", 9999)
    blocking = perf.get("resources", {}).get("blocking_scripts", 99)
    compression = perf.get("compression", {}).get("status", "poor")

    perf_checks = [
        ("Response time < 600ms", rt < 600, 30),
        ("Response time < 1500ms", rt < 1500, 20),  # partial credit
        ("Low blocking scripts", blocking <= 2, 20),
        ("Compression enabled", compression == "good", 15),
        ("Resource hints present", perf.get("resource_hints", {}).get("status") == "good", 10),
        ("Lazy loading images", perf.get("image_optimization", {}).get("status") == "good", 5),
    ]
    performance_score = _score(perf_checks)

    # ─── Content Quality Score (max 100) ─────────────────────────
    wc = content.get("content_length", {}).get("word_count", 0)
    flesch = content.get("readability", {}).get("flesch_reading_ease", 0) or 0
    hier_issues = content.get("heading_hierarchy", {}).get("issues", [])
    lang_status = social.get("language", {}).get("status", "poor")

    content_checks = [
        ("Sufficient word count (300+)", wc >= 300, 20),
        ("Good word count (900+)", wc >= 900, 15),
        ("Good readability (Flesch >= 60)", flesch >= 60, 20),
        ("Acceptable readability (Flesch >= 30)", flesch >= 30, 15),
        ("No heading hierarchy issues", len(hier_issues) == 0, 20),
        ("HTML lang set", lang_status == "good", 10),
    ]
    content_score = _score(content_checks)

    # ─── Overall Score (weighted) ─────────────────────────────────
    overall = round(
        technical_score * 0.30
        + onpage_score * 0.30
        + performance_score * 0.20
        + content_score * 0.20
    )

    def grade(score: int) -> str:
        if score >= 85: return "A"
        if score >= 70: return "B"
        if score >= 55: return "C"
        if score >= 40: return "D"
        return "F"

    return {
        "technical_seo_score": technical_score,
        "onpage_seo_score": onpage_score,
        "performance_score": performance_score,
        "content_quality_score": content_score,
        "overall_score": overall,
        "grade": grade(overall),
        "weights": {
            "technical_seo": "30%",
            "onpage_seo": "30%",
            "performance": "20%",
            "content_quality": "20%",
        },
        "breakdown": {
            "technical_checks": [{"check": c[0], "passed": c[1], "deduction": c[2]} for c in tech_checks],
            "onpage_checks": [{"check": c[0], "passed": c[1], "deduction": c[2]} for c in onpage_checks],
            "performance_checks": [{"check": c[0], "passed": c[1], "deduction": c[2]} for c in perf_checks],
            "content_checks": [{"check": c[0], "passed": c[1], "deduction": c[2]} for c in content_checks],
        },
    }
