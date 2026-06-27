"""
Content Analysis Module — keyword density, readability, content length, heading hierarchy.
"""
from bs4 import BeautifulSoup
import re
import textstat
from collections import Counter


def clean_text(soup: BeautifulSoup) -> str:
    """Extract clean visible text from HTML."""
    for tag in soup(["script", "style", "noscript", "header", "footer", "nav"]):
        tag.decompose()
    text = soup.get_text(separator=" ")
    text = re.sub(r"\s+", " ", text).strip()
    return text


def extract_keywords(text: str, top_n: int = 15) -> list:
    """Simple keyword extraction: most frequent meaningful words."""
    STOP_WORDS = set("""
        a about above after again against all am an and any are aren't as at be because been
        before being below between both but by can't cannot could couldn't did didn't do does
        doesn't doing don't down during each few for from further get got had hadn't has hasn't
        have haven't having he he'd he'll he's her here here's hers herself him himself his how
        how's i i'd i'll i'm i've if in into is isn't it it's its itself let's me more most
        mustn't my myself no nor not of off on once only or other ought our ours ourselves out
        over own same shan't she she'd she'll she's should shouldn't so some such than that that's
        the their theirs them themselves then there there's these they they'd they'll they're
        they've this those through to too under until up very was wasn't we we'd we'll we're
        we've were weren't what what's when when's where where's which while who who's whom why
        why's will with won't would wouldn't you you'd you'll you're you've your yours yourself
        yourselves also just like get us go one may
    """.split())
    words = re.findall(r"\b[a-zA-Z]{3,}\b", text.lower())
    filtered = [w for w in words if w not in STOP_WORDS]
    counter = Counter(filtered)
    total = len(filtered) or 1
    return [{"word": w, "count": c, "density": round(c / total * 100, 2)} for w, c in counter.most_common(top_n)]


def analyze_content(soup: BeautifulSoup, url: str) -> dict:
    results = {}
    text = clean_text(BeautifulSoup(str(soup), "lxml"))
    word_count = len(text.split())
    char_count = len(text)

    # ── Content Length ───────────────────────────────────────────
    if word_count >= 900:
        length_status = "good"
        length_rec = f"Good content length ({word_count} words)."
    elif word_count >= 300:
        length_status = "warning"
        length_rec = f"Content is a bit thin ({word_count} words). Aim for 900+ words for better SEO."
    else:
        length_status = "poor"
        length_rec = f"Very thin content ({word_count} words). Add more high-quality content."

    results["content_length"] = {
        "word_count": word_count,
        "character_count": char_count,
        "status": length_status,
        "recommendation": length_rec,
    }

    # ── Readability ──────────────────────────────────────────────
    try:
        flesch = textstat.flesch_reading_ease(text)
        grade = textstat.flesch_kincaid_grade(text)
        fog = textstat.gunning_fog(text)
        if flesch >= 60:
            read_status = "good"
            read_rec = f"Good readability (Flesch score: {flesch:.1f}). Easy to read."
        elif flesch >= 30:
            read_status = "warning"
            read_rec = f"Moderate readability (Flesch score: {flesch:.1f}). Simplify sentences where possible."
        else:
            read_status = "poor"
            read_rec = f"Difficult to read (Flesch score: {flesch:.1f}). Use shorter sentences and simpler words."
    except Exception:
        flesch = grade = fog = None
        read_status = "unknown"
        read_rec = "Could not calculate readability."

    results["readability"] = {
        "flesch_reading_ease": round(flesch, 1) if flesch is not None else None,
        "flesch_kincaid_grade": round(grade, 1) if grade is not None else None,
        "gunning_fog_index": round(fog, 1) if fog is not None else None,
        "status": read_status,
        "recommendation": read_rec,
    }

    # ── Keyword Analysis ─────────────────────────────────────────
    keywords = extract_keywords(text)
    results["keywords"] = {
        "top_keywords": keywords,
        "total_words": word_count,
        "status": "good" if keywords else "warning",
        "recommendation": f"Top keyword: '{keywords[0]['word']}' (density: {keywords[0]['density']}%)." if keywords else "No meaningful keywords detected.",
    }

    # ── Heading Hierarchy ────────────────────────────────────────
    headings_order = []
    for tag in soup.find_all(re.compile(r"^h[1-6]$")):
        headings_order.append(tag.name)

    hierarchy_issues = []
    prev_level = 0
    for h in headings_order:
        level = int(h[1])
        if prev_level and level > prev_level + 1:
            hierarchy_issues.append(f"Skipped from H{prev_level} to H{level}")
        prev_level = level

    results["heading_hierarchy"] = {
        "order": headings_order,
        "issues": hierarchy_issues,
        "status": "good" if not hierarchy_issues else "warning",
        "recommendation": (
            "Heading hierarchy is well structured." if not hierarchy_issues
            else f"Heading hierarchy issues: {'; '.join(hierarchy_issues)}."
        ),
    }

    return results
