from __future__ import annotations

import pickle
import re
import time
from html import unescape
from collections import Counter
from functools import lru_cache
from pathlib import Path

import faiss
import numpy as np
import pandas as pd
from sentence_transformers import SentenceTransformer

import os
os.environ["TOKENIZERS_PARALLELISM"] = "false"
BASE_DIR = Path(__file__).resolve().parent
MODEL_DIR = BASE_DIR / "models_v2"
NOT_MENTIONED = "No reliable related guidance found"

MODEL_NAME = "sentence-transformers/all-MiniLM-L3-v2"
TOP_K_RETRIEVAL = 25
TOP_K_RESULTS = 5
MIN_FALLBACK_SIMILARITY = 0.24
MIN_GLOBAL_FALLBACK_SIMILARITY = 0.30
MAX_FALLBACK_CANDIDATES = 80
FALLBACK_SEMANTIC_POOL = 48
MAX_CHAPTER_FALLBACK_ROWS = 52
MAX_NEIGHBORING_VERSES = 28
MAX_CATEGORY_FALLBACK_ROWS = 36
MAX_DOSHA_FALLBACK_ROWS = 28
MAX_FALLBACK_ROWS_PER_FIELD = 145

DOMAIN_SYNONYMS = {
    "fever": ["jwara", "pyrexia", "temperature", "febrile"],
    "thirst": ["trishna", "morbid thirst", "dryness of mouth"],
    "burning": ["burning sensation", "daha", "pitta"],
    "obesity": ["sthaulya", "meda", "overnutrition", "corpulent"],
    "insomnia": ["sleeplessness", "nidra", "lack of sleep"],
    "constipation": ["flatulence", "abdominal swelling", "udara", "vata"],
    "itching": ["kandu", "skin disease", "kushtha"],
    "blood": ["rakta", "shonita", "blood vitiation"],
    "cough": ["kasa", "sputum", "phlegm", "respiratory"],
    "urination": ["prameha", "urine", "polyuria", "diabetes"],
    "joint": ["sandhi", "pain", "swelling", "vata"],
    "skin": ["kushtha", "twak", "dryness", "eruption"],
}

DOSHA_TERMS = {
    "vata": ["vata", "dry", "rough", "pain", "joint", "constipation", "tremor", "insomnia"],
    "pitta": ["pitta", "burning", "heat", "fever", "thirst", "sweat", "yellow", "blood"],
    "kapha": ["kapha", "cough", "sputum", "phlegm", "heaviness", "sleep", "mucus", "swelling"],
}

SECTION_LABELS = {
    "treatment": "Related Ayurvedic Guidance",
    "pathya": "Related Dietary Guidance",
    "apathya": "Related Dietary Guidance",
    "clinical_interpretation": "Related Clinical Interpretation",
    "tattva_vimarsha": "Related Ayurvedic Guidance",
    "vidhi_vimarsha": "Related Ayurvedic Guidance",
    "introduction": "Related Ayurvedic Guidance",
}

FALLBACK_LEVELS = [
    ("same_chapter", "Same chapter semantic guidance"),
    ("same_disease_category", "Same disease category retrieval"),
    ("same_dosha_category", "Related Dosha-Based Recommendation"),
    ("semantic_nearest", "Top semantic nearest Ayurvedic guidance"),
]

STOPWORDS = {
    "and",
    "are",
    "for",
    "from",
    "have",
    "having",
    "the",
    "this",
    "that",
    "with",
    "without",
}

NULL_TEXT_VALUES = {"nan", "none", "null"}
STRIP_CHARS = " \n\t-\u2022|"
LINE_STRIP_CHARS = " \t-\u2022|"
SUSPICIOUS_MARKERS = (
    "<",
    ">",
    "&nbsp;",
    "&lt;",
    "&gt;",
    "backtotop",
    "back to the top",
    "style=",
    "class=",
    "position:",
    "z-index",
    "font-size:",
    "font-face",
    "background-color",
    "padding:",
    "margin:",
    "document.",
    "window.",
)
CSS_LINE_MARKERS = (
    "position:",
    "z-index",
    "font-size",
    "font-face",
    "background-color",
    "border:",
    "padding:",
    "margin:",
    "class=",
    "style=",
)
DEBRIS_TERMS = (
    "position:fixed",
    "z-index",
    "font-face",
    "background-color",
    "backtotop",
    "<div",
    "<span",
    "</",
    "{",
    "}",
)
BLOCK_TAG_RE = re.compile(r"(?is)<(script|style|noscript|iframe|svg|canvas)[^>]*>.*?</\1>")
COMMENT_RE = re.compile(r"(?is)<!--.*?-->")
BR_RE = re.compile(r"(?is)<br\s*/?>")
BLOCK_END_RE = re.compile(r"(?is)</(p|div|li|h[1-6]|tr|section|article|blockquote)>")
HTML_TAG_RE = re.compile(r"(?is)<[^>]+>")
JUNK_RES = (
    re.compile(r"\bBack\s+to\s+(?:the\s+)?Top\b", re.IGNORECASE),
    re.compile(r"\bSend\s+us\s+your\s+suggestions\s+and\s+feedback\s+on\s+this\s+page\.?", re.IGNORECASE),
    re.compile(r"\bSkip\s+to\s+(?:main\s+)?content\b", re.IGNORECASE),
    re.compile(r"\bShare\s+(?:this|on)\b.*", re.IGNORECASE),
    re.compile(r"\bPrint\s+this\s+page\b", re.IGNORECASE),
    re.compile(r"\bRelated\s+Posts?\b", re.IGNORECASE),
    re.compile(r"\bLeave\s+a\s+Reply\b", re.IGNORECASE),
    re.compile(r"\bYou\s+are\s+here\b", re.IGNORECASE),
)
CSS_RES = (
    re.compile(r"(?im)^\s*[-\w]+\s*:\s*[^;\n{}]{0,180};?\s*$"),
    re.compile(r"(?is)\{[^{}]*(?:position|z-index|font-size|font-face|background|border|padding|margin|display|color)\s*:[^{}]*\}"),
    re.compile(r"(?i)\b(?:position|z-index|font-size|font-face|background(?:-color)?|border|padding|margin|display|float|clear|width|height|left|right|top|bottom|opacity)\s*:\s*[^.;\n]{1,90};?"),
    re.compile(r"(?i)\b(?:div|span|style|class|id)\s*=\s*[\"'][^\"']*[\"']"),
    re.compile(r"(?i)\b(?:function|var|let|const|document\.|window\.|onclick|onload)\b[^.\n]{0,140}"),
)
INLINE_SPACE_RE = re.compile(r"[ \t]+")
MULTILINE_SPACE_RE = re.compile(r"\s+")
EXCESS_NEWLINE_RE = re.compile(r"\n{3,}")
REPEATED_PUNCT_RE = re.compile(r"([.!?\u0964]){3,}")
SPACE_BEFORE_PUNCT_RE = re.compile(r"\s+([,.;:!?\u0964])")
OPEN_BRACKET_SPACE_RE = re.compile(r"([(\[])\s+")
CLOSE_BRACKET_SPACE_RE = re.compile(r"\s+([)\]])")
ALPHA_RE = re.compile(r"[A-Za-z\u0900-\u097F]")
MEANINGFUL_WORD_RE = re.compile(r"[A-Za-z\u0900-\u097F]{4,}")
NON_KEY_CHARS_RE = re.compile(r"[^a-z0-9 ]+")
TOKEN_RE = re.compile(r"[a-zA-Z][a-zA-Z\-]{2,}")

HIGH_SIGNAL_FIELDS = [
    "topic_heading",
    "disease_terms",
    "symptoms",
    "keywords",
    "clinical_summary",
    "patient_friendly_summary",
]

SEARCH_FIELDS = [
    "chapter_name_english",
    "chapter_name_sanskrit",
    "topic_heading",
    "parent_topic_heading",
    "disease_terms",
    "symptoms",
    "english_translation",
    "keywords",
    "clinical_summary",
    "patient_friendly_summary",
    "search_text",
]


print("Loading Ayurveda AI v2 retrieval system...")
embedder = SentenceTransformer(MODEL_NAME, local_files_only=True)
index = faiss.read_index(str(MODEL_DIR / "faiss_index_baseline.index"))
embeddings = np.load(MODEL_DIR / "embeddings_baseline.npy").astype("float32")
with open(MODEL_DIR / "metadata_baseline.pkl", "rb") as f:
    df: pd.DataFrame = pickle.load(f)

df = df.fillna("")
if "search_text" not in df.columns:
    df["search_text"] = ""
DF_INDEX_TO_POSITION = {index_value: position for position, index_value in enumerate(df.index)}

print(f"Ayurveda AI v2 ready: {len(df)} clinical chunks indexed.")


def _build_row_context(row: pd.Series) -> str:
    return " ".join(
        str(row.get(col, ""))
        for col in [
            "topic_heading",
            "parent_topic_heading",
            "chapter_name_english",
            "english_translation",
            "abstract",
            "tattva_vimarsha",
            "vidhi_vimarsha",
            "search_text",
        ]
    )


def _safe_text(value) -> str:
    text = str(value).strip()
    if not text or text.lower() == "nan":
        return ""
    return text


VERSE_LOOKUP: dict[tuple[str, str, str], dict[str, str]] = {}
VERSE_ID_LOOKUP: dict[str, list[dict[str, str]]] = {}
try:
    verse_df = pd.read_csv(MODEL_DIR / "final_ayurveda_verses.csv").fillna("")
    for _, verse_row in verse_df.iterrows():
        source_file = _safe_text(verse_row.get("source_file"))
        chapter_number = _safe_text(verse_row.get("chapter_number"))
        verse_id = _safe_text(verse_row.get("verse_id"))
        payload = {
            "sanskrit_devanagari": _safe_text(verse_row.get("sanskrit_devanagari")),
            "iast_transliteration": _safe_text(verse_row.get("iast_transliteration")),
            "slp1_transliteration": _safe_text(verse_row.get("slp1_transliteration")),
            "english_translation": _safe_text(verse_row.get("english_translation")),
            "verse_id": verse_id,
        }
        if source_file and chapter_number and verse_id:
            VERSE_LOOKUP[(source_file, chapter_number, verse_id)] = payload
        if verse_id:
            VERSE_ID_LOOKUP.setdefault(verse_id, []).append(
                {"source_file": source_file, "chapter_number": chapter_number, **payload}
            )
except Exception:
    verse_df = pd.DataFrame()


def clean_text(value) -> str:
    return _clean_text_cached(str(value or ""))


@lru_cache(maxsize=8192)
def _clean_text_cached(text: str) -> str:
    if not text or text.strip().lower() in NULL_TEXT_VALUES:
        return ""

    text_lower = text.lower()
    if not any(marker in text_lower for marker in SUSPICIOUS_MARKERS):
        text = text.replace("\u00a0", " ")
        text = INLINE_SPACE_RE.sub(" ", text)
        text = EXCESS_NEWLINE_RE.sub("\n\n", text)
        text = REPEATED_PUNCT_RE.sub(r"\1", text)
        return text.strip(STRIP_CHARS)

    text = unescape(text).replace("\u00a0", " ")
    text = BLOCK_TAG_RE.sub(" ", text)
    text = COMMENT_RE.sub(" ", text)
    text = BR_RE.sub("\n", text)
    text = BLOCK_END_RE.sub("\n", text)
    text = HTML_TAG_RE.sub(" ", text)

    for pattern in JUNK_RES:
        text = pattern.sub(" ", text)

    for pattern in CSS_RES:
        text = pattern.sub(" ", text)

    lines: list[str] = []
    for line in text.splitlines():
        cleaned = MULTILINE_SPACE_RE.sub(" ", line).strip(LINE_STRIP_CHARS)
        if not cleaned:
            continue
        lower = cleaned.lower()
        css_markers = sum(marker in lower for marker in CSS_LINE_MARKERS)
        alpha_count = len(ALPHA_RE.findall(cleaned))
        if css_markers >= 1 or alpha_count < 3:
            continue
        lines.append(cleaned)

    text = "\n".join(lines)
    text = INLINE_SPACE_RE.sub(" ", text)
    text = EXCESS_NEWLINE_RE.sub("\n\n", text)
    text = REPEATED_PUNCT_RE.sub(r"\1", text)
    text = SPACE_BEFORE_PUNCT_RE.sub(r"\1", text)
    text = OPEN_BRACKET_SPACE_RE.sub(r"\1", text)
    text = CLOSE_BRACKET_SPACE_RE.sub(r"\1", text)
    text = text.strip(STRIP_CHARS)

    if not text or text == NOT_MENTIONED:
        return ""
    text_lower = text.lower()
    if any(term in text_lower for term in DEBRIS_TERMS):
        meaningful_words = MEANINGFUL_WORD_RE.findall(text)
        if len(meaningful_words) < 18:
            return ""
    return text


def sanitize_guidance(value, fallback: str = NOT_MENTIONED) -> str:
    cleaned = clean_text(value)
    return cleaned if cleaned else fallback


def _safe(value) -> str:
    text = clean_text(value)
    if not text:
        return NOT_MENTIONED
    return text


def _is_missing(value) -> bool:
    text = clean_text(value)
    return not text or text.lower() in NULL_TEXT_VALUES or text == NOT_MENTIONED


def _tokens(text: str) -> set[str]:
    return {
        token
        for token in TOKEN_RE.findall(text.lower())
        if token not in STOPWORDS
    }


def _normalized_text(value: str) -> str:
    return MULTILINE_SPACE_RE.sub(" ", str(value).strip().lower())


def _content_key(value: str) -> str:
    return _content_key_cached(str(value or ""))


@lru_cache(maxsize=8192)
def _content_key_cached(value: str) -> str:
    text = _normalized_text(clean_text(value))
    text = NON_KEY_CHARS_RE.sub(" ", text)
    return MULTILINE_SPACE_RE.sub(" ", text)[:420]


def _has_phrase_or_token(text: str, term: str) -> bool:
    return _has_term(text, _tokens(text), term)


def _has_term(text: str, tokens: set[str], term: str) -> bool:
    term = term.lower().strip()
    if not term:
        return False
    if " " in term:
        return term in text
    return term in tokens


def _expanded_query(query: str) -> str:
    query_lower = query.lower()
    additions: list[str] = []
    for trigger, synonyms in DOMAIN_SYNONYMS.items():
        if trigger in query_lower:
            additions.extend(synonyms)
    return " ".join([query, *additions])


def _row_context(row: pd.Series) -> str:
    cached = row.get("_row_context_cache", "")
    if cached:
        return str(cached)
    idx = _row_idx(row)
    if idx is not None:
        return ROW_CONTEXT_CACHE[idx]
    return _build_row_context(row)


def _matched_categories(text: str, query: str = "") -> set[str]:
    haystack = f"{text} {query}".lower()
    haystack_tokens = _tokens(haystack)
    categories: set[str] = set()
    for trigger, synonyms in DOMAIN_SYNONYMS.items():
        if any(_has_term(haystack, haystack_tokens, term) for term in [trigger, *synonyms]):
            categories.add(trigger)
    return categories


def _matched_doshas(text: str, query: str = "") -> set[str]:
    haystack = f"{text} {query}".lower()
    haystack_tokens = _tokens(haystack)
    doshas: set[str] = set()
    for dosha, terms in DOSHA_TERMS.items():
        if any(_has_term(haystack, haystack_tokens, term) for term in terms):
            doshas.add(dosha)
    return doshas


def _query_focus(query: str) -> tuple[set[str], set[str]]:
    return _matched_categories("", query), _matched_doshas("", query)


def _row_idx(row: pd.Series) -> int | None:
    idx = DF_INDEX_TO_POSITION.get(row.name)
    if idx is None:
        try:
            idx = int(row.name)
        except Exception:
            return None
    if idx < 0 or idx >= len(df):
        return None
    return idx


def _field_text(row_idx: int, field: str) -> str:
    try:
        return ROW_FIELD_TEXT_CACHE[field][row_idx]
    except Exception:
        return ""


def _row_categories(row: pd.Series) -> set[str]:
    idx = _row_idx(row)
    if idx is None:
        return _matched_categories(_row_context(row))
    return ROW_CATEGORY_CACHE[idx]


def _row_doshas(row: pd.Series) -> set[str]:
    idx = _row_idx(row)
    if idx is None:
        return _matched_doshas(_row_context(row))
    return ROW_DOSHA_CACHE[idx]


@lru_cache(maxsize=256)
def _query_focus_cached(query: str) -> tuple[frozenset[str], frozenset[str]]:
    categories, doshas = _query_focus(query)
    return frozenset(categories), frozenset(doshas)


def _domain_score(query: str, row: pd.Series) -> float:
    query_lower = query.lower()
    query_tokens = _tokens(query_lower)
    idx = _row_idx(row)
    if idx is not None:
        high_signal_text = ROW_HIGH_SIGNAL_TEXT_CACHE[idx]
        text = ROW_SEARCH_TEXT_CACHE[idx]
        text_tokens = ROW_SEARCH_TOKEN_CACHE[idx]
    else:
        high_signal_text = " ".join(str(row.get(col, "")) for col in HIGH_SIGNAL_FIELDS).lower()
        text = " ".join(str(row.get(col, "")) for col in SEARCH_FIELDS).lower()
        text_tokens = _tokens(text)

    score = 0.0
    for trigger, synonyms in DOMAIN_SYNONYMS.items():
        if _has_term(query_lower, query_tokens, trigger):
            matched_terms = [
                term for term in [trigger, *synonyms] if _has_term(text, text_tokens, term)
            ]
            if matched_terms:
                score += min(len(matched_terms) * 0.025, 0.075)
                high_signal_tokens = _tokens(high_signal_text)
                if any(_has_term(high_signal_text, high_signal_tokens, term) for term in matched_terms):
                    score += 0.025

    overlap = query_tokens.intersection(text_tokens)
    score += min(len(overlap) * 0.012, 0.096)
    if query_tokens:
        score += min((len(overlap) / len(query_tokens)) * 0.06, 0.06)
    return score


def _build_row_caches() -> dict:
    row_contexts: list[str] = []
    search_texts: list[str] = []
    high_signal_texts: list[str] = []
    search_tokens: list[set[str]] = []
    compact_context_tokens: list[set[str]] = []
    field_tokens: dict[str, list[set[str]]] = {
        field: [] for field in ["dosha", "disease_terms", "symptoms", "keywords"]
    }
    field_text: dict[str, list[str]] = {field: [] for field in set(SEARCH_FIELDS + HIGH_SIGNAL_FIELDS)}
    categories: list[set[str]] = []
    doshas: list[set[str]] = []
    metadata: list[dict] = []
    chapter_indices: dict[str, list[int]] = {}
    category_indices: dict[str, list[int]] = {category: [] for category in DOMAIN_SYNONYMS}
    dosha_indices: dict[str, list[int]] = {dosha: [] for dosha in DOSHA_TERMS}

    for row_idx, (_, row) in enumerate(df.iterrows()):
        context = _build_row_context(row)
        search_text = " ".join(str(row.get(col, "")) for col in SEARCH_FIELDS).lower()
        high_signal_text = " ".join(str(row.get(col, "")) for col in HIGH_SIGNAL_FIELDS).lower()
        compact_context = " ".join(
            str(row.get(col, ""))
            for col in ["topic_heading", "parent_topic_heading", "disease_terms", "symptoms", "keywords"]
        )
        row_categories = _matched_categories(context)
        row_doshas = _matched_doshas(context)
        chapter_key = _safe_text(row.get("chapter_number"))

        row_contexts.append(context)
        search_texts.append(search_text)
        high_signal_texts.append(high_signal_text)
        search_tokens.append(_tokens(search_text))
        compact_context_tokens.append(_tokens(compact_context))
        categories.append(row_categories)
        doshas.append(row_doshas)
        metadata.append(
            {
                "source_file": _safe_text(row.get("source_file")),
                "chapter_number": chapter_key,
                "concept_type": _safe_text(row.get("concept_type")),
                "verse_start": row.get("verse_start", ""),
                "source_verses": _safe_text(row.get("source_verses")),
                "topic_heading": _safe_text(row.get("topic_heading")),
                "chapter_name_english": _safe_text(row.get("chapter_name_english")),
            }
        )
        if chapter_key:
            chapter_indices.setdefault(chapter_key, []).append(row_idx)
        for category in row_categories:
            category_indices.setdefault(category, []).append(row_idx)
        for dosha in row_doshas:
            dosha_indices.setdefault(dosha, []).append(row_idx)
        for field in field_tokens:
            field_tokens[field].append(_tokens(str(row.get(field, ""))))
        for field in field_text:
            field_text[field].append(str(row.get(field, "")).lower())

    neighboring: dict[int, list[int]] = {}
    for row_idx, meta in enumerate(metadata):
        chapter_rows = chapter_indices.get(meta["chapter_number"], [])
        try:
            verse = float(meta["verse_start"])
        except Exception:
            verse = None

        def distance(candidate_idx: int) -> tuple[float, int]:
            if candidate_idx == row_idx:
                return (float("inf"), candidate_idx)
            if verse is None:
                return (abs(candidate_idx - row_idx), candidate_idx)
            try:
                candidate_verse = float(metadata[candidate_idx]["verse_start"])
            except Exception:
                return (abs(candidate_idx - row_idx), candidate_idx)
            return (abs(verse - candidate_verse), candidate_idx)

        neighboring[row_idx] = [
            idx
            for idx in sorted(chapter_rows, key=distance)
            if idx != row_idx
        ][:MAX_NEIGHBORING_VERSES]

    return {
        "row_contexts": row_contexts,
        "search_texts": search_texts,
        "high_signal_texts": high_signal_texts,
        "search_tokens": search_tokens,
        "compact_context_tokens": compact_context_tokens,
        "field_tokens": field_tokens,
        "field_text": field_text,
        "categories": categories,
        "doshas": doshas,
        "metadata": metadata,
        "chapter_indices": chapter_indices,
        "category_indices": category_indices,
        "dosha_indices": dosha_indices,
        "neighboring": neighboring,
    }


_ROW_CACHES = _build_row_caches()
ROW_CONTEXT_CACHE = _ROW_CACHES["row_contexts"]
ROW_SEARCH_TEXT_CACHE = _ROW_CACHES["search_texts"]
ROW_HIGH_SIGNAL_TEXT_CACHE = _ROW_CACHES["high_signal_texts"]
ROW_SEARCH_TOKEN_CACHE = _ROW_CACHES["search_tokens"]
ROW_COMPACT_CONTEXT_TOKEN_CACHE = _ROW_CACHES["compact_context_tokens"]
ROW_FIELD_TOKEN_CACHE = _ROW_CACHES["field_tokens"]
ROW_FIELD_TEXT_CACHE = _ROW_CACHES["field_text"]
ROW_CATEGORY_CACHE = _ROW_CACHES["categories"]
ROW_DOSHA_CACHE = _ROW_CACHES["doshas"]
ROW_METADATA_CACHE = _ROW_CACHES["metadata"]
CHAPTER_INDEX_CACHE = _ROW_CACHES["chapter_indices"]
DISEASE_CATEGORY_CACHE = _ROW_CACHES["category_indices"]
DOSHA_CATEGORY_CACHE = _ROW_CACHES["dosha_indices"]
NEIGHBORING_VERSE_CACHE = _ROW_CACHES["neighboring"]
df["_row_context_cache"] = ROW_CONTEXT_CACHE


def _first_available(row: pd.Series, columns: list[str]) -> tuple[str, str]:
    for col in columns:
        value = clean_text(row.get(col, ""))
        if value:
            return value, col
    return "", ""


def _row_embedding(row: pd.Series) -> np.ndarray | None:
    idx = _row_idx(row)
    if idx is None or idx >= len(embeddings):
        return None
    return embeddings[idx]


def _verse_distance_score(source: pd.Series, candidate: pd.Series) -> float:
    source_idx = _row_idx(source)
    candidate_idx = _row_idx(candidate)
    try:
        src = float(
            ROW_METADATA_CACHE[source_idx]["verse_start"]
            if source_idx is not None
            else source.get("verse_start", "")
        )
        cand = float(
            ROW_METADATA_CACHE[candidate_idx]["verse_start"]
            if candidate_idx is not None
            else candidate.get("verse_start", "")
        )
    except Exception:
        return 0.0
    distance = abs(src - cand)
    if distance == 0:
        return 0.20
    if distance <= 2:
        return 0.18
    if distance <= 5:
        return 0.12
    if distance <= 10:
        return 0.06
    return 0.0


def _fallback_score(source: pd.Series, candidate: pd.Series, source_vec: np.ndarray | None) -> float:
    score = 0.0
    source_idx = _row_idx(source)
    candidate_idx = _row_idx(candidate)
    source_meta = ROW_METADATA_CACHE[source_idx] if source_idx is not None else {}
    candidate_meta = ROW_METADATA_CACHE[candidate_idx] if candidate_idx is not None else {}
    source_file = source_meta.get("source_file", source.get("source_file"))
    candidate_file = candidate_meta.get("source_file", candidate.get("source_file"))
    source_chapter = source_meta.get("chapter_number", source.get("chapter_number"))
    candidate_chapter = candidate_meta.get("chapter_number", candidate.get("chapter_number"))
    source_concept = source_meta.get("concept_type", source.get("concept_type"))
    candidate_concept = candidate_meta.get("concept_type", candidate.get("concept_type"))

    if source_file == candidate_file:
        score += 0.16
    if source_chapter == candidate_chapter:
        score += 0.28
        score += _verse_distance_score(source, candidate)
    if source_concept and source_concept == candidate_concept:
        score += 0.06

    for field, weight in [("dosha", 0.12), ("disease_terms", 0.14), ("symptoms", 0.12), ("keywords", 0.08)]:
        if source_idx is not None and candidate_idx is not None:
            source_tokens = ROW_FIELD_TOKEN_CACHE[field][source_idx]
            candidate_tokens = ROW_FIELD_TOKEN_CACHE[field][candidate_idx]
        else:
            source_tokens = _tokens(str(source.get(field, "")))
            candidate_tokens = _tokens(str(candidate.get(field, "")))
        if source_tokens and candidate_tokens:
            overlap = source_tokens.intersection(candidate_tokens)
            score += min((len(overlap) / len(source_tokens)) * weight, weight)

    if source_idx is not None and candidate_idx is not None:
        source_context = ROW_COMPACT_CONTEXT_TOKEN_CACHE[source_idx]
        candidate_context = ROW_COMPACT_CONTEXT_TOKEN_CACHE[candidate_idx]
    else:
        source_context = _tokens(
            " ".join(
                str(source.get(col, ""))
                for col in ["topic_heading", "parent_topic_heading", "disease_terms", "symptoms", "keywords"]
            )
        )
        candidate_context = _tokens(
            " ".join(
                str(candidate.get(col, ""))
                for col in ["topic_heading", "parent_topic_heading", "disease_terms", "symptoms", "keywords"]
            )
        )
    if source_context and candidate_context:
        score += min(len(source_context.intersection(candidate_context)) * 0.018, 0.18)

    candidate_vec = _row_embedding(candidate)
    if source_vec is not None and candidate_vec is not None:
        score += max(float(np.dot(source_vec, candidate_vec)), 0.0) * 0.22

    return score


def _semantic_similarity(left_vec: np.ndarray | None, right_vec: np.ndarray | None) -> float:
    if left_vec is None or right_vec is None:
        return 0.0
    return max(float(np.dot(left_vec, right_vec)), 0.0)


def _top_embedding_indices(vector: np.ndarray | None, limit: int) -> list[int]:
    if vector is None:
        return []
    scores = embeddings @ vector
    if len(scores) <= limit:
        return np.argsort(scores)[::-1].astype(int).tolist()
    partition = np.argpartition(scores, -limit)[-limit:]
    return partition[np.argsort(scores[partition])[::-1]].astype(int).tolist()


@lru_cache(maxsize=512)
def _top_embedding_indices_for_row(row_idx: int, limit: int) -> tuple[int, ...]:
    if row_idx < 0 or row_idx >= len(embeddings):
        return tuple()
    return tuple(_top_embedding_indices(embeddings[row_idx], limit))


def _query_runtime(query: str, query_vec: np.ndarray) -> dict:
    categories, doshas = _query_focus_cached(query)
    query_vector = query_vec[0] if getattr(query_vec, "ndim", 1) > 1 else query_vec
    return {
        "query_categories": set(categories),
        "query_doshas": set(doshas),
        "query_top_indices": _top_embedding_indices(query_vector, FALLBACK_SEMANTIC_POOL),
        "domain_scores": {},
        "fallback_scores": {},
    }


def _fallback_candidate_indices(
    row: pd.Series,
    query_vec: np.ndarray | None,
    source_vec: np.ndarray | None,
    runtime: dict | None = None,
) -> list[int]:
    indices: list[int] = []
    row_idx = _row_idx(row)
    query_categories = runtime.get("query_categories", set()) if runtime else set()
    query_doshas = runtime.get("query_doshas", set()) if runtime else set()
    if row_idx is not None:
        source_meta = ROW_METADATA_CACHE[row_idx]
        chapter_matches = CHAPTER_INDEX_CACHE.get(source_meta["chapter_number"], [])
        neighboring = NEIGHBORING_VERSE_CACHE.get(row_idx, [])
        chapter_limited = neighboring + [
            idx for idx in chapter_matches if idx != row_idx and idx not in set(neighboring)
        ][:MAX_CHAPTER_FALLBACK_ROWS]
        indices.extend(chapter_limited)
        source_categories = ROW_CATEGORY_CACHE[row_idx].union(query_categories)
        source_doshas = ROW_DOSHA_CACHE[row_idx].union(query_doshas)
        for category in source_categories:
            indices.extend(DISEASE_CATEGORY_CACHE.get(category, [])[:MAX_CATEGORY_FALLBACK_ROWS])
        for dosha in source_doshas:
            indices.extend(DOSHA_CATEGORY_CACHE.get(dosha, [])[:MAX_DOSHA_FALLBACK_ROWS])
        indices.extend(_top_embedding_indices_for_row(row_idx, FALLBACK_SEMANTIC_POOL))
    elif "chapter_number" in df.columns:
        chapter_key = _safe_text(row.get("chapter_number"))
        indices.extend(CHAPTER_INDEX_CACHE.get(chapter_key, [])[:MAX_CHAPTER_FALLBACK_ROWS])

    if runtime and "query_top_indices" in runtime:
        indices.extend(runtime["query_top_indices"])
    else:
        indices.extend(_top_embedding_indices(query_vec, FALLBACK_SEMANTIC_POOL))
    if row_idx is None:
        indices.extend(_top_embedding_indices(source_vec, FALLBACK_SEMANTIC_POOL))

    seen: set[int] = set()
    ordered: list[int] = []
    for idx in indices:
        if idx == row_idx or idx in seen or idx < 0 or idx >= len(df):
            continue
        seen.add(idx)
        ordered.append(idx)
        if len(ordered) >= MAX_FALLBACK_ROWS_PER_FIELD:
            break
    return ordered


def _candidate_relation(
    source: pd.Series,
    candidate: pd.Series,
    query_categories: set[str],
    query_doshas: set[str],
) -> str | None:
    source_idx = _row_idx(source)
    candidate_idx = _row_idx(candidate)
    if source_idx is not None and candidate_idx is not None:
        if ROW_METADATA_CACHE[source_idx]["chapter_number"] == ROW_METADATA_CACHE[candidate_idx]["chapter_number"]:
            return "same_chapter"
        source_categories = ROW_CATEGORY_CACHE[source_idx].union(query_categories)
        candidate_categories = ROW_CATEGORY_CACHE[candidate_idx]
        if source_categories and candidate_categories and source_categories.intersection(candidate_categories):
            return "same_disease_category"
        source_doshas = ROW_DOSHA_CACHE[source_idx].union(query_doshas)
        candidate_doshas = ROW_DOSHA_CACHE[candidate_idx]
        if source_doshas and candidate_doshas and source_doshas.intersection(candidate_doshas):
            return "same_dosha_category"
        return "semantic_nearest"

    if source.get("chapter_number") == candidate.get("chapter_number"):
        return "same_chapter"

    source_context = _row_context(source)
    candidate_context = _row_context(candidate)
    source_categories = _matched_categories(source_context).union(query_categories)
    candidate_categories = _matched_categories(candidate_context)
    if source_categories and candidate_categories and source_categories.intersection(candidate_categories):
        return "same_disease_category"

    source_doshas = _matched_doshas(source_context).union(query_doshas)
    candidate_doshas = _matched_doshas(candidate_context)
    if source_doshas and candidate_doshas and source_doshas.intersection(candidate_doshas):
        return "same_dosha_category"

    return "semantic_nearest"


def _relation_label(relation: str, section: str) -> str:
    if relation == "same_dosha_category":
        return "Related Dosha Interpretation"
    if section in {"pathya", "apathya"}:
        return "Related Therapeutic Insight"
    if section == "clinical_interpretation":
        return "Related Clinical Commentary"
    if section in {"tattva_vimarsha", "vidhi_vimarsha"}:
        return "Related Sanskrit Commentary"
    return SECTION_LABELS.get(section, "Related Ayurvedic Guidance")


def _source_detail(candidate: pd.Series, relation_label: str) -> str:
    verse = _safe(candidate.get("source_verses"))
    topic = _safe(candidate.get("topic_heading"))
    chapter = _safe(candidate.get("chapter_name_english"))
    return sanitize_guidance(f"{relation_label}: {verse} - {topic} ({chapter})", "")


def _empty_guidance() -> dict:
    return {
        "value": NOT_MENTIONED,
        "source_type": "unavailable",
        "source_label": "Not available",
        "source_detail": "",
        "source_relation": "unavailable",
        "semantic_relation_label": "",
    }


def _fallback_candidate_score(
    row: pd.Series,
    candidate: pd.Series,
    query: str,
    query_vec: np.ndarray | None,
    source_vec: np.ndarray | None,
    relation: str,
    runtime: dict | None = None,
) -> tuple[float, float]:
    source_idx = _row_idx(row)
    candidate_idx = _row_idx(candidate)
    candidate_vec = _row_embedding(candidate)
    query_similarity = _semantic_similarity(query_vec, candidate_vec)
    source_similarity = _semantic_similarity(source_vec, candidate_vec)
    fallback_key = (source_idx, candidate_idx)
    score_cache = runtime.get("fallback_scores", {}) if runtime else {}
    if fallback_key in score_cache:
        base = score_cache[fallback_key]
    else:
        base = _fallback_score(row, candidate, source_vec)
        if runtime is not None:
            runtime.setdefault("fallback_scores", {})[fallback_key] = base
    domain_cache = runtime.get("domain_scores", {}) if runtime else {}
    if candidate_idx in domain_cache:
        domain = domain_cache[candidate_idx]
    else:
        domain = _domain_score(query, candidate) if query else 0.0
        if runtime is not None and candidate_idx is not None:
            runtime.setdefault("domain_scores", {})[candidate_idx] = domain

    relation_boost = {
        "same_chapter": 0.22,
        "same_disease_category": 0.16,
        "same_dosha_category": 0.11,
        "semantic_nearest": 0.0,
    }.get(relation, 0.0)

    if runtime:
        query_categories = runtime.get("query_categories", set())
        query_doshas = runtime.get("query_doshas", set())
    else:
        query_categories, query_doshas = _query_focus(query)
    if candidate_idx is not None:
        candidate_categories = ROW_CATEGORY_CACHE[candidate_idx]
        candidate_doshas = ROW_DOSHA_CACHE[candidate_idx]
    else:
        candidate_context = _row_context(candidate)
        candidate_categories = _matched_categories(candidate_context)
        candidate_doshas = _matched_doshas(candidate_context)
    category_bonus = 0.0
    if query_categories and candidate_categories:
        category_bonus += min(len(query_categories.intersection(candidate_categories)) * 0.08, 0.16)
    if query_doshas and candidate_doshas:
        category_bonus += min(len(query_doshas.intersection(candidate_doshas)) * 0.04, 0.08)

    score = (
        relation_boost
        + (query_similarity * 0.46)
        + (source_similarity * 0.18)
        + (base * 0.20)
        + domain
        + category_bonus
    )
    return score, query_similarity


def _acceptable_fallback(
    relation: str,
    query_similarity: float,
    query_categories: set[str],
    candidate: pd.Series,
) -> bool:
    threshold = MIN_GLOBAL_FALLBACK_SIMILARITY if relation == "semantic_nearest" else MIN_FALLBACK_SIMILARITY
    if query_similarity < threshold:
        return False
    if query_categories:
        candidate_categories = _row_categories(candidate)
        if candidate_categories and not query_categories.intersection(candidate_categories):
            return relation in {"same_chapter", "same_dosha_category"} and query_similarity >= 0.36
    return True


def _related_guidance(
    row: pd.Series,
    columns: list[str],
    section: str,
    query: str,
    query_vec: np.ndarray | None,
    used_content: set[str],
    runtime: dict | None = None,
) -> dict:
    source_vec = _row_embedding(row)
    if runtime:
        query_categories = runtime.get("query_categories", set())
        query_doshas = runtime.get("query_doshas", set())
    else:
        query_categories, query_doshas = _query_focus(query)
    best_by_relation: dict[str, tuple[float, float, pd.Series, str, str] | None] = {
        relation: None for relation, _ in FALLBACK_LEVELS
    }

    for candidate_idx in _fallback_candidate_indices(row, query_vec, source_vec, runtime):
        candidate = df.iloc[candidate_idx]
        value, field = _first_available(candidate, columns)
        if not value:
            continue
        if _content_key(value) in used_content:
            continue
        relation = _candidate_relation(row, candidate, query_categories, query_doshas)
        if relation not in best_by_relation:
            relation = "semantic_nearest"
        score, query_similarity = _fallback_candidate_score(
            row, candidate, query, query_vec, source_vec, relation, runtime
        )
        if not _acceptable_fallback(relation, query_similarity, query_categories, candidate):
            continue
        current_best = best_by_relation.get(relation)
        if current_best is None or score > current_best[0]:
            best_by_relation[relation] = (score, query_similarity, candidate, value, field)

    for relation, semantic_label in FALLBACK_LEVELS:
        candidate_match = best_by_relation[relation]
        if not candidate_match:
            continue
        score, query_similarity, candidate, value, field = candidate_match
        source_label = _relation_label(relation, section)
        return {
            "value": value,
            "source_type": relation,
            "source_label": source_label,
            "source_detail": _source_detail(candidate, semantic_label),
            "source_field": field,
            "source_relation": relation,
            "semantic_relation_label": semantic_label,
            "fallback_score": round(float(score), 4),
            "fallback_similarity": round(float(query_similarity), 4),
        }

    return _empty_guidance()


def _guidance_field(
    row: pd.Series,
    direct_columns: list[str],
    fallback_columns: list[str],
    section: str,
    query: str,
    query_vec: np.ndarray | None,
    used_content: set[str],
    runtime: dict | None = None,
) -> dict:
    value, field = _first_available(row, direct_columns)
    if value:
        used_content.add(_content_key(value))
        return {
            "value": value,
            "source_type": "direct",
            "source_label": "Retrieved Source Text",
            "source_detail": _safe(row.get("source_verses")),
            "source_field": field,
            "source_relation": "exact_field_match",
            "semantic_relation_label": "Exact field match",
        }

    same_verse_value, same_verse_field = _first_available(row, fallback_columns)
    if same_verse_value and _content_key(same_verse_value) not in used_content:
        used_content.add(_content_key(same_verse_value))
        label = SECTION_LABELS.get(section, "Related Ayurvedic Guidance")
        return {
            "value": same_verse_value,
            "source_type": "same_verse",
            "source_label": label,
            "source_detail": f"Same verse neighboring field: {_safe(row.get('source_verses'))}",
            "source_field": same_verse_field,
            "source_relation": "same_verse_neighboring_field",
            "semantic_relation_label": "Same verse neighboring field",
            "fallback_score": 1.0,
            "fallback_similarity": 1.0,
        }

    guidance = _related_guidance(row, fallback_columns, section, query, query_vec, used_content, runtime)
    if not _is_missing(guidance["value"]):
        used_content.add(_content_key(guidance["value"]))
    return guidance


def _predict_dosha(results: pd.DataFrame) -> str:
    candidates: list[str] = []
    for _, row in results.iterrows():
        text = " ".join(
            str(row.get(col, ""))
            for col in ["dosha", "topic_heading", "english_translation", "keywords", "search_text"]
        ).lower()
        for dosha in ["vata", "pitta", "kapha"]:
            if dosha in text:
                candidates.append(dosha.title())

    if not candidates:
        return "Not clearly mentioned in the retrieved sources"
    return Counter(candidates).most_common(1)[0][0]


def _clamp_percent(value: float) -> int:
    return int(max(0, min(100, round(value))))


def _score_norm(value: float, max_score: float) -> float:
    if max_score <= 0:
        return 0.0
    return max(0.0, min(float(value) / max_score, 1.0))


def _symptom_overlap_score(query: str, row: pd.Series) -> float:
    query_tokens = _tokens(query)
    if not query_tokens:
        return 0.0
    idx = _row_idx(row)
    context_tokens = ROW_SEARCH_TOKEN_CACHE[idx] if idx is not None else _tokens(_row_context(row))
    return len(query_tokens.intersection(context_tokens)) / max(len(query_tokens), 1)


def _dosha_distribution(query: str, results: pd.DataFrame) -> dict:
    weights = {"vata": 0.0, "pitta": 0.0, "kapha": 0.0}
    max_score = max(float(results["final_score"].max()), 0.001) if not results.empty else 0.001

    for _, row in results.iterrows():
        row_weight = 0.55 + _score_norm(float(row.get("final_score", 0.0)), max_score)
        doshas = _row_doshas(row).union(set(_query_focus_cached(query)[1]))
        for dosha in doshas:
            weights[dosha] += row_weight

    query_doshas = _matched_doshas("", query)
    for dosha in query_doshas:
        weights[dosha] += 1.2

    total = sum(weights.values())
    if total <= 0:
        return {"vata": 34, "pitta": 33, "kapha": 33}
    return {dosha: _clamp_percent((score / total) * 100) for dosha, score in weights.items()}


def _dominant_dosha(dosha_percentages: dict) -> str:
    return max(dosha_percentages.items(), key=lambda item: item[1])[0].title()


def _imbalance_pattern(dosha_percentages: dict) -> str:
    ranked = sorted(dosha_percentages.items(), key=lambda item: item[1], reverse=True)
    if ranked[0][1] - ranked[-1][1] <= 12:
        return "Tridoshic aggravation"
    if ranked[1][1] >= 28:
        return f"{ranked[0][0].title()}-{ranked[1][0].title()} imbalance"
    return f"{ranked[0][0].title()} dominant"


def _severity_indicator(confidence: int, top_score: float, symptom_overlap: float) -> str:
    if confidence >= 82 and (top_score >= 0.62 or symptom_overlap >= 0.55):
        return "High"
    if confidence >= 62:
        return "Moderate"
    return "Mild"


def _temporal_indication(query: str, results: pd.DataFrame) -> str:
    text = f"{query} {' '.join(str(row.get('english_translation', '')) for _, row in results.iterrows())}".lower()
    acute_terms = {"acute", "sudden", "severe", "fever", "burning", "pain", "vomiting", "thirst"}
    chronic_terms = {"chronic", "long", "recurrent", "persistent", "dry", "skin", "urination", "obesity"}
    acute = sum(1 for term in acute_terms if term in text)
    chronic = sum(1 for term in chronic_terms if term in text)
    if acute > chronic:
        return "Acute pattern likely"
    if chronic > acute:
        return "Chronic tendency likely"
    return "Mixed acute/chronic signal"


def _aggregate_prediction(query: str, results: pd.DataFrame) -> dict:
    if results.empty:
        return {
            "disease": "Not clear",
            "confidence": 0,
            "dominant_dosha": "Not clear",
            "imbalance_pattern": "Insufficient evidence",
            "dosha_percentages": {"vata": 0, "pitta": 0, "kapha": 0},
            "probable_prakriti_imbalance": "Insufficient evidence",
            "severity_indicator": "Unknown",
            "temporal_indication": "Unknown",
            "evidence_summary": [],
        }

    max_score = max(float(results["final_score"].max()), 0.001)
    disease_scores: dict[str, float] = {}
    disease_evidence: dict[str, list[str]] = {}

    for rank, (_, row) in enumerate(results.iterrows(), start=1):
        disease = _safe(row.get("topic_heading"))
        if disease == NOT_MENTIONED:
            disease = _safe(row.get("parent_topic_heading"))
        semantic = _score_norm(float(row.get("similarity_score", 0.0)), max_score)
        reranker = _score_norm(float(row.get("final_score", 0.0)), max_score)
        domain = float(row.get("domain_score", 0.0))
        overlap = _symptom_overlap_score(query, row)
        dosha_hits = len(_row_doshas(row).union(set(_query_focus_cached(query)[1])))
        metadata_bonus = sum(
            1
            for col in ["abstract", "tattva_vimarsha", "vidhi_vimarsha", "english_translation"]
            if not _is_missing(row.get(col, ""))
        ) / 8.0
        rank_boost = max(0.0, 0.14 - ((rank - 1) * 0.025))
        ensemble = (
            (semantic * 0.30)
            + (reranker * 0.34)
            + min(domain, 0.18)
            + (overlap * 0.16)
            + min(dosha_hits * 0.045, 0.12)
            + metadata_bonus
            + rank_boost
        )
        disease_scores[disease] = disease_scores.get(disease, 0.0) + ensemble
        disease_evidence.setdefault(disease, []).append(
            f"{_safe(row.get('source_verses'))}: {_safe(row.get('chapter_name_english'))}"
        )

    ranked = sorted(disease_scores.items(), key=lambda item: item[1], reverse=True)
    disease, top_value = ranked[0]
    total_value = sum(disease_scores.values()) or 1.0
    top_share = top_value / total_value
    avg_top_signal = top_value / max(len(disease_evidence.get(disease, [])), 1)
    confidence = _clamp_percent((top_share * 58) + (min(avg_top_signal, 1.0) * 34) + 8)

    dosha_percentages = _dosha_distribution(query, results)
    dominant_dosha = _dominant_dosha(dosha_percentages)
    imbalance = _imbalance_pattern(dosha_percentages)
    overlap_values = [_symptom_overlap_score(query, row) for _, row in results.iterrows()]
    top_overlap = max(overlap_values) if overlap_values else 0.0

    evidence_summary = [
        f"Top-5 ensemble favored {disease} across {len(disease_evidence.get(disease, []))} retrieved passage(s).",
        f"Dominant dosha signal: {dominant_dosha}; pattern: {imbalance}.",
        f"Best symptom overlap: {_clamp_percent(top_overlap * 100)}%; weighted confidence: {confidence}%.",
    ]
    for source in disease_evidence.get(disease, [])[:3]:
        evidence_summary.append(f"Supporting source: {source}")

    return {
        "disease": disease,
        "confidence": confidence,
        "dominant_dosha": dominant_dosha,
        "imbalance_pattern": imbalance,
        "dosha_percentages": dosha_percentages,
        "probable_prakriti_imbalance": imbalance,
        "severity_indicator": _severity_indicator(confidence, max_score, top_overlap),
        "temporal_indication": _temporal_indication(query, results),
        "evidence_summary": evidence_summary,
        "ensemble_components": {
            "semantic_similarity": "weighted",
            "reranker_score": "weighted",
            "symptom_overlap": _clamp_percent(top_overlap * 100),
            "dosha_evidence": dominant_dosha,
            "metadata_evidence": "chapter, verse, commentary, translation",
        },
    }


@lru_cache(maxsize=1)
def get_system_stats() -> dict:
    chapter_counts = df["chapter_name_english"].astype(str).value_counts().head(12).to_dict()
    section_counts = df["section_name"].astype(str).value_counts().head(8).to_dict()
    embedding_norms = np.linalg.norm(embeddings, axis=1)
    populated_fields = {
        col: int((df[col].astype(str).str.strip() != "").sum())
        for col in [
            "english_translation",
            "sanskrit_devanagari",
            "abstract",
            "tattva_vimarsha",
            "vidhi_vimarsha",
            "topic_heading",
            "parent_topic_heading",
        ]
        if col in df.columns
    }
    return {
        "retrieval": {
            "top_k_retrieval": TOP_K_RETRIEVAL,
            "top_k_results": TOP_K_RESULTS,
            "similarity_threshold": MIN_FALLBACK_SIMILARITY,
            "global_fallback_threshold": MIN_GLOBAL_FALLBACK_SIMILARITY,
        },
        "faiss": {
            "index_type": type(index).__name__,
            "ntotal": int(index.ntotal),
            "dimension": int(index.d),
        },
        "embeddings": {
            "model": MODEL_NAME,
            "rows": int(embeddings.shape[0]),
            "dimensions": int(embeddings.shape[1]),
            "norm_mean": round(float(embedding_norms.mean()), 4),
            "norm_min": round(float(embedding_norms.min()), 4),
            "norm_max": round(float(embedding_norms.max()), 4),
        },
        "dataset": {
            "rows": int(len(df)),
            "columns": int(len(df.columns)),
            "chapters": int(df["chapter_number"].nunique()) if "chapter_number" in df.columns else 0,
            "sections": int(df["section_name"].nunique()) if "section_name" in df.columns else 0,
            "chapter_counts": chapter_counts,
            "section_counts": section_counts,
            "populated_fields": populated_fields,
        },
        "health": {
            "api": "ready",
            "faiss": "ready" if int(index.ntotal) == len(df) else "check index/data count",
            "embeddings": "ready" if embeddings.shape[0] == len(df) else "check embedding/data count",
            "metadata": "ready",
        },
    }


def explore_verses(
    search: str = "",
    disease: str = "",
    dosha: str = "",
    chapter: str = "",
    limit: int = 80,
) -> dict:
    working = df.copy()
    search = search.strip().lower()
    disease = disease.strip().lower()
    dosha = dosha.strip().lower()
    chapter = chapter.strip().lower()

    if search:
        mask = (
            working["sanskrit_devanagari"].astype(str).str.lower().str.contains(search, regex=False)
            | working["english_translation"].astype(str).str.lower().str.contains(search, regex=False)
            | working["topic_heading"].astype(str).str.lower().str.contains(search, regex=False)
        )
        working = working[mask]
    if disease:
        mask = (
            working["topic_heading"].astype(str).str.lower().str.contains(disease, regex=False)
            | working["parent_topic_heading"].astype(str).str.lower().str.contains(disease, regex=False)
            | working["chapter_name_english"].astype(str).str.lower().str.contains(disease, regex=False)
        )
        working = working[mask]
    if dosha:
        mask = working.apply(lambda row: dosha in _matched_doshas(_row_context(row)), axis=1)
        working = working[mask]
    if chapter:
        mask = (
            working["chapter_number"].astype(str).str.lower().eq(chapter)
            | working["chapter_name_english"].astype(str).str.lower().str.contains(chapter, regex=False)
        )
        working = working[mask]

    selected = working.head(max(1, min(int(limit), 200)))
    records = []
    for _, row in selected.iterrows():
        records.append(
            {
                "verse_id": _safe(row.get("source_verses")),
                "chapter_number": _safe(row.get("chapter_number")),
                "chapter": _safe(row.get("chapter_name_english")),
                "section": _safe(row.get("section_name")),
                "topic": _safe(row.get("topic_heading")),
                "parent_topic": _safe(row.get("parent_topic_heading")),
                "sanskrit": _safe(row.get("sanskrit_devanagari")),
                "english": _safe(row.get("english_translation")),
                "tattva_vimarsha": _safe(row.get("tattva_vimarsha")),
                "vidhi_vimarsha": _safe(row.get("vidhi_vimarsha")),
                "dosha_signals": sorted(_matched_doshas(_row_context(row))),
                "source_file": _safe(row.get("source_file")),
            }
        )

    chapters = (
        df[["chapter_number", "chapter_name_english"]]
        .drop_duplicates()
        .sort_values(["chapter_number", "chapter_name_english"])
        .astype(str)
        .to_dict("records")
    )
    return {
        "total_matches": int(len(working)),
        "returned": int(len(records)),
        "chapters": chapters,
        "results": records,
    }


def _split_verse_ids(value: str) -> list[str]:
    return [part.strip() for part in str(value or "").split(",") if part.strip()]


def _verse_evidence(row: pd.Series) -> dict[str, str]:
    source_file = _safe_text(row.get("source_file"))
    chapter_number = _safe_text(row.get("chapter_number"))
    source_verses = _safe_text(row.get("source_verses"))
    matches: list[dict[str, str]] = []
    for verse_id in _split_verse_ids(source_verses) or [source_verses]:
        match = VERSE_LOOKUP.get((source_file, chapter_number, verse_id))
        if not match:
            candidates = [
                candidate
                for candidate in VERSE_ID_LOOKUP.get(verse_id, [])
                if candidate.get("source_file") == source_file
                and candidate.get("chapter_number") == chapter_number
            ]
            match = candidates[0] if candidates else None
        if match:
            matches.append(match)

    def join_field(field: str) -> str:
        parts = [clean_text(match.get(field, "")) for match in matches]
        parts = [part for part in parts if part]
        return "\n\n".join(dict.fromkeys(parts))

    return {
        "sanskrit": join_field("sanskrit_devanagari") or clean_text(row.get("sanskrit_devanagari")),
        "iast": join_field("iast_transliteration"),
        "slp1": join_field("slp1_transliteration"),
        "english_translation": join_field("english_translation") or clean_text(row.get("english_translation")),
    }


def _neighboring_verse_links(row: pd.Series, limit: int = 5) -> list[str]:
    row_idx = _row_idx(row)
    if row_idx is None:
        return []
    links: list[str] = []
    for candidate_idx in NEIGHBORING_VERSE_CACHE.get(row_idx, [])[:limit]:
        meta = ROW_METADATA_CACHE[candidate_idx]
        verse = meta.get("source_verses", "")
        topic = meta.get("topic_heading", "")
        if verse:
            links.append(f"{verse} - {topic}" if topic else verse)
    return links


def _source_meta(field: dict, prefix: str) -> dict:
    return {
        f"{prefix}_source_type": field.get("source_type", "unavailable"),
        f"{prefix}_source_label": field.get("source_label", ""),
        f"{prefix}_source_detail": field.get("source_detail", ""),
        f"{prefix}_source_relation": field.get("source_relation", ""),
        f"{prefix}_semantic_relation_label": field.get("semantic_relation_label", ""),
        f"{prefix}_source_field": field.get("source_field", ""),
        f"{prefix}_fallback_score": field.get("fallback_score", 0.0),
        f"{prefix}_fallback_similarity": field.get("fallback_similarity", 0.0),
    }


def _format_result(
    row: pd.Series,
    query: str,
    query_vec: np.ndarray | None,
    runtime: dict | None = None,
    rank: int = 0,
) -> dict:
    meaning = _safe(row.get("patient_friendly_summary") or row.get("clinical_summary") or row.get("english_translation"))
    source_verses = _safe(row.get("source_verses"))
    topic = _safe(row.get("topic_heading"))
    verse_evidence = _verse_evidence(row)
    used_content: set[str] = {_content_key(meaning)}
    treatment = _guidance_field(
        row,
        ["treatment"],
        [
            "treatment",
            "formulations",
            "herbs_drugs",
            "therapy_type",
            "vidhi_vimarsha",
            "tattva_vimarsha",
            "english_translation",
            "abstract",
        ],
        "treatment",
        query,
        query_vec,
        used_content,
        runtime,
    )
    pathya = _guidance_field(
        row,
        ["pathya"],
        [
            "pathya",
            "lifestyle_advice",
            "indications",
            "vidhi_vimarsha",
            "tattva_vimarsha",
            "english_translation",
            "abstract",
        ],
        "pathya",
        query,
        query_vec,
        used_content,
        runtime,
    )
    apathya = _guidance_field(
        row,
        ["apathya"],
        [
            "apathya",
            "contraindications",
            "lifestyle_advice",
            "vidhi_vimarsha",
            "tattva_vimarsha",
            "english_translation",
            "abstract",
        ],
        "apathya",
        query,
        query_vec,
        used_content,
        runtime,
    )
    tattva = _guidance_field(
        row,
        ["tattva_vimarsha"],
        ["tattva_vimarsha", "clinical_summary", "abstract", "patient_friendly_summary"],
        "tattva_vimarsha",
        query,
        query_vec,
        used_content,
        runtime,
    )
    vidhi = _guidance_field(
        row,
        ["vidhi_vimarsha"],
        ["vidhi_vimarsha", "treatment", "therapy_type", "indications", "clinical_summary"],
        "vidhi_vimarsha",
        query,
        query_vec,
        used_content,
        runtime,
    )
    introduction = _guidance_field(
        row,
        ["abstract"],
        ["abstract", "clinical_summary", "patient_friendly_summary", "keywords"],
        "introduction",
        query,
        query_vec,
        used_content,
        runtime,
    )
    clinical_interpretation = _guidance_field(
        row,
        ["clinical_summary", "patient_friendly_summary"],
        ["clinical_summary", "patient_friendly_summary", "english_translation", "tattva_vimarsha", "vidhi_vimarsha"],
        "clinical_interpretation",
        query,
        query_vec,
        used_content,
        runtime,
    )

    result = {
        "disease": topic,
        "dosha": _safe(row.get("dosha")),
        "treatment": _safe(treatment["value"]),
        "pathya": _safe(pathya["value"]),
        "apathya": _safe(apathya["value"]),
        "sanskrit": _safe(verse_evidence.get("sanskrit")),
        "iast": _safe(verse_evidence.get("iast")),
        "meaning": meaning,
        "english_translation": _safe(verse_evidence.get("english_translation") or row.get("english_translation")),
        "full_english_translation": _safe(verse_evidence.get("english_translation") or row.get("english_translation")),
        "clinical_interpretation": _safe(clinical_interpretation["value"]),
        "chapter": _safe(row.get("chapter_name_english")),
        "verse_id": source_verses,
        "sthana": _safe(row.get("section_name")),
        "sthana_abbr": "Cha.Su.",
        "adhyaya_num": _safe(row.get("chapter_number")),
        "chapter_number": _safe(row.get("chapter_number")),
        "verse_number": source_verses,
        "abstract": _safe(row.get("abstract")),
        "introduction": _safe(introduction["value"]),
        "slp1": _safe(verse_evidence.get("slp1")),
        "summary_shlokas": NOT_MENTIONED,
        "tattva_vimarsha": _safe(tattva["value"]),
        "vidhi_vimarsha": _safe(vidhi["value"]),
        "topic_heading": topic,
        "parent_topic_heading": _safe(row.get("parent_topic_heading")),
        "source_file": _safe(row.get("source_file")),
        "score": float(row.get("final_score", row.get("similarity_score", 0.0))),
        "semantic_score": float(row.get("similarity_score", 0.0)),
        "final_score": float(row.get("final_score", row.get("similarity_score", 0.0))),
        "retrieval_rank": rank,
        "concept_type": _safe(row.get("concept_type")),
        "disease_terms": _safe(row.get("disease_terms")),
        "symptoms": _safe(row.get("symptoms")),
        "keywords": _safe(row.get("keywords")),
        "neighboring_verses": _neighboring_verse_links(row),
    }
    for key, field in [
        ("treatment", treatment),
        ("pathya", pathya),
        ("apathya", apathya),
        ("clinical_interpretation", clinical_interpretation),
        ("introduction", introduction),
        ("tattva_vimarsha", tattva),
        ("vidhi_vimarsha", vidhi),
    ]:
        result.update(_source_meta(field, key))
    return result


@lru_cache(maxsize=128)
def _encode_query_cached(query: str) -> bytes:
    return embedder.encode([query], normalize_embeddings=True).astype("float32").tobytes()


def _encode_query(query: str) -> np.ndarray:
    return np.frombuffer(_encode_query_cached(query), dtype="float32").reshape(1, -1).copy()


def _retrieve_candidates(query_vec: np.ndarray) -> pd.DataFrame:
    scores, indices = index.search(query_vec, TOP_K_RETRIEVAL)
    candidates = df.iloc[indices[0]].copy()
    candidates["similarity_score"] = scores[0]
    return candidates


def _rerank_candidates(query: str, candidates: pd.DataFrame) -> pd.DataFrame:
    ranked = candidates.copy()
    ranked["domain_score"] = ranked.apply(lambda row: _domain_score(query, row), axis=1)
    ranked["final_score"] = ranked["similarity_score"] + ranked["domain_score"]
    return ranked


def _dedupe_candidates(candidates: pd.DataFrame) -> pd.DataFrame:
    dedupe_cols = [col for col in ["source_verses", "topic_heading", "english_translation"] if col in candidates.columns]
    if dedupe_cols:
        return candidates.drop_duplicates(subset=dedupe_cols)
    return candidates


def _select_top_results(candidates: pd.DataFrame) -> pd.DataFrame:
    return candidates.sort_values("final_score", ascending=False).head(TOP_K_RESULTS)


def _format_results(results: pd.DataFrame, query: str, query_vec: np.ndarray, runtime: dict | None = None) -> list[dict]:
    return [
        _format_result(row, query, query_vec[0], runtime, rank=rank)
        for rank, (_, row) in enumerate(results.iterrows(), start=1)
    ]


def _response_meta(started: float, results: pd.DataFrame, timings: dict[str, float] | None = None) -> dict:
    return {
        "latency_ms": int((time.perf_counter() - started) * 1000),
        "timings_ms": {key: int(value * 1000) for key, value in (timings or {}).items()},
        "retrieval": {
            "top_k_requested": TOP_K_RETRIEVAL,
            "top_k_returned": int(len(results)),
            "reranker": "semantic_similarity_plus_domain_score",
            "fallback_hierarchy": [label for _, label in FALLBACK_LEVELS],
        },
        "model": {
            "embedding_model": MODEL_NAME,
            "faiss_index_type": type(index).__name__,
            "faiss_vectors": int(index.ntotal),
            "embedding_dimensions": int(index.d),
        },
    }


def analyze_query(query: str) -> dict:
    started = time.perf_counter()
    timings: dict[str, float] = {}

    def mark(name: str, previous: float) -> float:
        now = time.perf_counter()
        timings[name] = now - previous
        return now

    query = query.strip()
    if not query:
        return {"query": query, "dosha": "", "results": [], "error": "Please enter symptoms or a question."}

    expanded = _expanded_query(query)
    checkpoint = time.perf_counter()
    query_vec = _encode_query(query)
    checkpoint = mark("embedding", checkpoint)
    runtime = _query_runtime(query, query_vec)
    checkpoint = mark("fallback_runtime", checkpoint)
    candidates = _retrieve_candidates(query_vec)
    checkpoint = mark("faiss_retrieval", checkpoint)
    candidates = _rerank_candidates(query, candidates)
    checkpoint = mark("reranker", checkpoint)
    candidates = _dedupe_candidates(candidates)
    checkpoint = mark("dedupe", checkpoint)
    results = _select_top_results(candidates)
    checkpoint = mark("selection", checkpoint)
    aggregate = _aggregate_prediction(query, results)
    checkpoint = mark("aggregate_prediction", checkpoint)
    formatted_results = _format_results(results, query, query_vec, runtime)
    mark("fallback_formatting", checkpoint)

    return {
        "query": query,
        "expanded_query": expanded,
        "dosha": aggregate["dominant_dosha"] if aggregate["dominant_dosha"] != "Not clear" else _predict_dosha(results),
        "disease_prediction": aggregate,
        "dosha_analysis": {
            "dominant": aggregate["dominant_dosha"],
            "percentages": aggregate["dosha_percentages"],
            "imbalance_pattern": aggregate["imbalance_pattern"],
            "probable_prakriti_imbalance": aggregate["probable_prakriti_imbalance"],
            "severity_indicator": aggregate["severity_indicator"],
            "temporal_indication": aggregate["temporal_indication"],
        },
        "meta": _response_meta(started, results, timings),
        "results": formatted_results,
    }
