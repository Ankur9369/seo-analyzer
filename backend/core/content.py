"""
Content Analysis Module
Analyzes keyword density, content length, readability,
and heading hierarchy.
"""
import re
from collections import Counter
from bs4 import BeautifulSoup


# Common English stop words to exclude from keyword analysis
STOP_WORDS = {
    "a","an","the","and","or","but","in","on","at","to","for","of","with",
    "by","from","as","is","are","was","were","be","been","being","have","has",
    "had","do","does","did","will","would","could","should","may","might",
    "that","this","these","those","it","its","he","she","they","we","you",
    "i","me","him","her","us","them","my","your","his","our","their","what",
    "which","who","when","where","how","not","no","so","if","then","than",
    "more","also","just","about","up","out","can","all","get","into",
}


def analyze_content(html: str, url: str) -> dict:
    soup = BeautifulSoup(html, "lxml")

    # Remove script/style tags for clean text extraction
    for tag in soup(["script", "style", "noscript", "nav", "footer", "header"]):
        tag.decompose()

    text = soup.get_text(separator=" ", strip=True)
    words = _tokenize(text)

    keyword_analysis = _analyze_keywords(words)
    readability = _analyze_readability(text, words)
    content_length = _analyze_content_length(words, text)
    hierarchy = _analyze_heading_hierarchy(BeautifulSoup(html, "lxml"))

    issues = []
    issues.extend(content_length["issues"])
    issues.extend(readability["issues"])
    issues.extend(hierarchy["issues"])

    return {
        "keyword_analysis": keyword_analysis,
        "readability": readability,
        "content_length": content_length,
        "heading_hierarchy": hierarchy,
        "issues": issues,
    }


def _tokenize(text: str) -> list:
    words = re.findall(r"\b[a-zA-Z]{2,}\b", text.lower())
    return [w for w in words if w not in STOP_WORDS]


def _analyze_keywords(words: list) -> dict:
    total = len(words)
    if not total:
        return {"top_keywords": [], "total_words": 0}

    freq = Counter(words)
    top = freq.most_common(20)
    top_keywords = [
        {
            "keyword": word,
            "count": count,
            "density": round(count / total * 100, 2),
        }
        for word, count in top
    ]

    # Bigrams
    bigrams = []
    for i in range(len(words) - 1):
        bigrams.append(f"{words[i]} {words[i+1]}")
    bigram_freq = Counter(bigrams).most_common(10)
    top_bigrams = [{"phrase": p, "count": c} for p, c in bigram_freq]

    return {
        "total_meaningful_words": total,
        "unique_words": len(freq),
        "top_keywords": top_keywords,
        "top_bigrams": top_bigrams,
    }


def _analyze_readability(text: str, words: list) -> dict:
    """
    Approximate Flesch Reading Ease.
    FRE = 206.835 - 1.015*(words/sentences) - 84.6*(syllables/words)
    """
    sentences = re.split(r"[.!?]+", text)
    sentences = [s.strip() for s in sentences if s.strip()]
    sentence_count = max(1, len(sentences))
    word_count = max(1, len(words))

    total_syllables = sum(_syllable_count(w) for w in words)
    avg_sentence_length = word_count / sentence_count
    avg_syllables_per_word = total_syllables / word_count

    fre = 206.835 - (1.015 * avg_sentence_length) - (84.6 * avg_syllables_per_word)
    fre = max(0, min(100, round(fre, 1)))

    level = _fre_level(fre)
    issues = []
    if fre < 30:
        issues.append("Content is very difficult to read (Flesch score < 30). Simplify sentences.")
    elif fre < 50:
        issues.append("Content readability is below average. Try shorter sentences.")

    return {
        "flesch_reading_ease": fre,
        "reading_level": level,
        "sentence_count": sentence_count,
        "avg_sentence_length": round(avg_sentence_length, 1),
        "avg_syllables_per_word": round(avg_syllables_per_word, 2),
        "issues": issues,
    }


def _fre_level(score: float) -> str:
    if score >= 90: return "Very Easy"
    if score >= 80: return "Easy"
    if score >= 70: return "Fairly Easy"
    if score >= 60: return "Standard"
    if score >= 50: return "Fairly Difficult"
    if score >= 30: return "Difficult"
    return "Very Difficult"


def _syllable_count(word: str) -> int:
    """Rough syllable counter."""
    word = word.lower()
    count = len(re.findall(r"[aeiou]+", word))
    if word.endswith("e") and count > 1:
        count -= 1
    return max(1, count)


def _analyze_content_length(words: list, text: str) -> dict:
    word_count = len(words)
    char_count = len(text)
    issues = []
    if word_count < 300:
        issues.append(f"Thin content: only {word_count} words. Aim for at least 300 words for better rankings.")
    elif word_count < 600:
        issues.append(f"Content is on the shorter side ({word_count} words). 600+ is better for competitive topics.")

    return {
        "word_count": word_count,
        "character_count": char_count,
        "is_thin_content": word_count < 300,
        "content_depth": _content_depth(word_count),
        "issues": issues,
    }


def _content_depth(word_count: int) -> str:
    if word_count >= 2000: return "Long-form"
    if word_count >= 1000: return "Comprehensive"
    if word_count >= 600: return "Adequate"
    if word_count >= 300: return "Minimal"
    return "Thin"


def _analyze_heading_hierarchy(soup: BeautifulSoup) -> dict:
    """Check heading order for hierarchy violations."""
    headings = []
    for tag in soup.find_all(re.compile(r"^h[1-6]$")):
        level = int(tag.name[1])
        headings.append((level, tag.get_text(strip=True)))

    issues = []
    prev_level = 0
    skips = []
    for level, text in headings:
        if prev_level and level > prev_level + 1:
            skips.append(f"H{prev_level} → H{level} (skipped levels)")
        prev_level = level

    if skips:
        issues.append("Heading hierarchy skips levels: " + "; ".join(skips[:3]))

    return {
        "heading_count": len(headings),
        "hierarchy_valid": len(skips) == 0,
        "skip_details": skips[:5],
        "issues": issues,
    }
