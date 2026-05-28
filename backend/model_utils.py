from __future__ import annotations

import pickle
import re
from collections import Counter
from pathlib import Path

import faiss
import numpy as np
import pandas as pd
from sentence_transformers import SentenceTransformer


BASE_DIR = Path(__file__).resolve().parent
MODEL_DIR = BASE_DIR / "models_v2"
NOT_MENTIONED = "This section is not mentioned in this source"

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
TOP_K_RETRIEVAL = 25
TOP_K_RESULTS = 5

DOMAIN_SYNONYMS = {
    "fever": ["jwara", "pyrexia", "temperature"],
    "thirst": ["trishna", "morbid thirst", "dryness of mouth"],
    "burning": ["burning sensation", "daha", "pitta"],
    "obesity": ["sthaulya", "meda", "overnutrition", "corpulent"],
    "insomnia": ["sleeplessness", "nidra", "lack of sleep"],
    "constipation": ["flatulence", "abdominal swelling", "udara", "vata"],
    "itching": ["kandu", "skin disease", "kushtha"],
    "blood": ["rakta", "shonita", "blood vitiation"],
}


print("Loading Ayurveda AI v2 retrieval system...")
embedder = SentenceTransformer(MODEL_NAME)
index = faiss.read_index(str(MODEL_DIR / "faiss_index_baseline.index"))
with open(MODEL_DIR / "metadata_baseline.pkl", "rb") as f:
    df: pd.DataFrame = pickle.load(f)

df = df.fillna("")
if "search_text" not in df.columns:
    df["search_text"] = ""

print(f"Ayurveda AI v2 ready: {len(df)} clinical chunks indexed.")


def _safe(value) -> str:
    text = str(value).strip()
    if not text or text.lower() == "nan":
        return NOT_MENTIONED
    return text


def _tokens(text: str) -> set[str]:
    return set(re.findall(r"[a-zA-Z][a-zA-Z\-]{2,}", text.lower()))


def _expanded_query(query: str) -> str:
    query_lower = query.lower()
    additions: list[str] = []
    for trigger, synonyms in DOMAIN_SYNONYMS.items():
        if trigger in query_lower:
            additions.extend(synonyms)
    return " ".join([query, *additions])


def _domain_score(query: str, row: pd.Series) -> float:
    query_lower = query.lower()
    text = " ".join(
        str(row.get(col, ""))
        for col in [
            "chapter_name_english",
            "chapter_name_sanskrit",
            "topic_heading",
            "english_translation",
            "keywords",
            "search_text",
        ]
    ).lower()

    score = 0.0
    for trigger, synonyms in DOMAIN_SYNONYMS.items():
        if trigger in query_lower and any(term in text for term in synonyms + [trigger]):
            score += 0.08

    overlap = _tokens(query_lower).intersection(_tokens(text))
    score += min(len(overlap) * 0.015, 0.12)
    return score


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


def _format_result(row: pd.Series) -> dict:
    meaning = _safe(row.get("patient_friendly_summary") or row.get("clinical_summary") or row.get("english_translation"))
    source_verses = _safe(row.get("source_verses"))
    topic = _safe(row.get("topic_heading"))

    return {
        "disease": topic,
        "dosha": _safe(row.get("dosha")),
        "treatment": _safe(row.get("treatment")),
        "pathya": _safe(row.get("pathya")),
        "apathya": _safe(row.get("apathya")),
        "sanskrit": _safe(row.get("sanskrit_devanagari")),
        "iast": NOT_MENTIONED,
        "meaning": meaning,
        "chapter": _safe(row.get("chapter_name_english")),
        "verse_id": source_verses,
        "sthana": _safe(row.get("section_name")),
        "sthana_abbr": "Cha.Su.",
        "adhyaya_num": _safe(row.get("chapter_number")),
        "chapter_number": _safe(row.get("chapter_number")),
        "verse_number": source_verses,
        "abstract": _safe(row.get("abstract")),
        "introduction": NOT_MENTIONED,
        "slp1": NOT_MENTIONED,
        "summary_shlokas": NOT_MENTIONED,
        "tattva_vimarsha": _safe(row.get("tattva_vimarsha")),
        "vidhi_vimarsha": _safe(row.get("vidhi_vimarsha")),
        "topic_heading": topic,
        "parent_topic_heading": _safe(row.get("parent_topic_heading")),
        "source_file": _safe(row.get("source_file")),
        "score": float(row.get("final_score", row.get("similarity_score", 0.0))),
    }


def analyze_query(query: str) -> dict:
    query = query.strip()
    if not query:
        return {"query": query, "dosha": "", "results": [], "error": "Please enter symptoms or a question."}

    expanded = _expanded_query(query)
    query_vec = embedder.encode([query], normalize_embeddings=True).astype("float32")
    scores, indices = index.search(query_vec, TOP_K_RETRIEVAL)

    candidates = df.iloc[indices[0]].copy()
    candidates["similarity_score"] = scores[0]
    candidates["domain_score"] = candidates.apply(lambda row: _domain_score(query, row), axis=1)
    candidates["final_score"] = candidates["similarity_score"] + candidates["domain_score"]

    dedupe_cols = [col for col in ["source_verses", "topic_heading", "english_translation"] if col in candidates.columns]
    if dedupe_cols:
        candidates = candidates.drop_duplicates(subset=dedupe_cols)

    results = candidates.sort_values("final_score", ascending=False).head(TOP_K_RESULTS)

    return {
        "query": query,
        "expanded_query": expanded,
        "dosha": _predict_dosha(results),
        "results": [_format_result(row) for _, row in results.iterrows()],
    }
