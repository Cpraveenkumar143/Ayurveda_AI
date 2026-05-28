"""Extract structured Ayurveda datasets from Charaka-style DOCX exports.

The parser is designed for files that contain wiki-like paragraph text:
chapter headings, MediaWiki section headings, collapsible Sanskrit verse
blocks, transliteration blocks, English translations, Tattva Vimarsha, and
Vidhi Vimarsha sections.
"""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

import pandas as pd
from docx import Document


HEADING_RE = re.compile(r"^(=+)\s*(.*?)\s*\1$")
CHAPTER_RE = re.compile(r"^chapter\s+(\d+)\s*[\.:]\s*(.+)$", re.IGNORECASE)
VERSE_DELIMITER_RE = re.compile(r"(?:\|\|?|\u0965)\s*([0-9]+)\s*(?:\|\|?|\u0965)")
ENGLISH_VERSE_RE = re.compile(r"\[([0-9]+)(?:\s*[-–]\s*([0-9]+))?\]")
WIKI_LINK_RE = re.compile(r"\[\[(?:[^|\]]*\|)?([^\]]+)\]\]")
URL_LINK_RE = re.compile(r"\[(https?://[^\s\]]+)\s+([^\]]+)\]")
HTML_TAG_RE = re.compile(r"<[^>]+>")


@dataclass
class Chapter:
    source_file: str
    chapter_number: int | None = None
    chapter_title: str = ""
    chapter_name_sanskrit: str = ""
    abstract: str = ""
    keywords: str = ""
    introduction: str = ""
    tattva_vimarsha: str = ""
    vidhi_vimarsha: str = ""


@dataclass
class SectionState:
    h1: str = ""
    h2: str = ""
    h3: str = ""
    h4: str = ""
    h5: str = ""
    current_major: str = ""
    buffers: dict[str, list[str]] = field(
        default_factory=lambda: {
            "abstract": [],
            "keywords": [],
            "introduction": [],
            "tattva_vimarsha": [],
            "vidhi_vimarsha": [],
        }
    )


def read_docx_paragraphs(path: str | Path) -> list[str]:
    doc = Document(str(path))
    return [p.text.strip() for p in doc.paragraphs if p.text.strip()]


def clean_markup(text: str) -> str:
    text = text.replace("\xa0", " ")
    text = WIKI_LINK_RE.sub(r"\1", text)
    text = URL_LINK_RE.sub(r"\2", text)
    text = HTML_TAG_RE.sub(" ", text)
    text = text.replace("'''", "").replace("''", "")
    text = re.sub(r"\{\{.*?\}\}", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def has_devanagari(text: str) -> bool:
    return bool(re.search(r"[\u0900-\u097F]", text))


def is_control_line(text: str) -> bool:
    stripped = text.strip()
    return (
        stripped.startswith("{{")
        or stripped.startswith("|")
        or stripped in {"}}", "</div>", "</div></div>"}
        or stripped.startswith("<div")
    )


def normalize_heading(raw: str) -> str:
    return clean_markup(raw).strip("= ").strip()


def split_chapter_title(title: str) -> tuple[str, str]:
    title = clean_markup(title)
    match = re.search(r"(.+?)\(([^()]*(?:Adhyaya|Sthana)[^()]*)\)\s*$", title, re.IGNORECASE)
    if match:
        return match.group(1).strip(), match.group(2).strip()
    return title.strip(), ""


def extract_verse_range(text: str) -> tuple[int | None, int | None, str]:
    nums: list[int] = []
    for match in VERSE_DELIMITER_RE.finditer(text):
        nums.append(int(match.group(1)))
    if not nums:
        for match in ENGLISH_VERSE_RE.finditer(text):
            nums.append(int(match.group(1)))
            if match.group(2):
                nums.append(int(match.group(2)))
    if not nums:
        return None, None, ""
    start, end = min(nums), max(nums)
    if start == end:
        return start, end, str(start)
    return start, end, f"{start}-{end}"


def split_transliteration(lines: list[str]) -> tuple[str, str]:
    cleaned = [clean_markup(line) for line in lines if clean_markup(line)]
    if not cleaned:
        return "", ""
    midpoint = max(1, len(cleaned) // 2)
    return "\n".join(cleaned[:midpoint]), "\n".join(cleaned[midpoint:])


def collect_translation(paragraphs: list[str], start_idx: int) -> tuple[str, int]:
    translation: list[str] = []
    idx = start_idx
    while idx < len(paragraphs):
        text = paragraphs[idx].strip()
        if not text:
            idx += 1
            continue
        if HEADING_RE.match(text) or text.startswith("<div class=\"mw-collapsible"):
            break
        if is_control_line(text):
            idx += 1
            continue
        translation.append(clean_markup(text))
        idx += 1
        if "]" in text and re.search(r"\[[0-9]+(?:\s*[-–]\s*[0-9]+)?\]", text):
            break
    return " ".join(translation).strip(), idx


def active_topic(state: SectionState) -> tuple[str, str]:
    topic = state.h5 or state.h4 or state.h3 or state.h2 or state.h1
    parent = state.h4 if state.h5 else state.h3 if state.h4 else state.h2 if state.h3 else state.h1
    return topic, parent


def append_context_buffer(state: SectionState, text: str) -> None:
    cleaned = clean_markup(text)
    if not cleaned:
        return
    major = state.current_major.lower()
    if major == "abstract":
        state.buffers["abstract"].append(cleaned)
    elif major == "keywords":
        state.buffers["keywords"].append(cleaned.replace("Keywords:", "").strip())
    elif major == "introduction":
        state.buffers["introduction"].append(cleaned)
    elif "tattva vimarsha" in major:
        state.buffers["tattva_vimarsha"].append(cleaned)
    elif "vidhi vimarsha" in major:
        state.buffers["vidhi_vimarsha"].append(cleaned)


def finalize_chapter(chapter: Chapter | None, state: SectionState) -> Chapter | None:
    if chapter is None:
        return None
    chapter.abstract = " ".join(state.buffers["abstract"]).strip()
    chapter.keywords = " ".join(state.buffers["keywords"]).strip()
    chapter.introduction = " ".join(state.buffers["introduction"]).strip()
    chapter.tattva_vimarsha = " ".join(state.buffers["tattva_vimarsha"]).strip()
    chapter.vidhi_vimarsha = " ".join(state.buffers["vidhi_vimarsha"]).strip()
    return chapter


def parse_docx(path: str | Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    path = Path(path)
    paragraphs = read_docx_paragraphs(path)
    chapters: list[Chapter] = []
    verse_rows: list[dict[str, object]] = []
    current: Chapter | None = None
    state = SectionState()
    idx = 0

    while idx < len(paragraphs):
        text = paragraphs[idx]
        chapter_match = CHAPTER_RE.match(clean_markup(text))
        if chapter_match:
            finalized = finalize_chapter(current, state)
            if finalized:
                chapters.append(finalized)
            chapter_title, chapter_sanskrit = split_chapter_title(chapter_match.group(2))
            current = Chapter(
                source_file=path.name,
                chapter_number=int(chapter_match.group(1)),
                chapter_title=chapter_title,
                chapter_name_sanskrit=chapter_sanskrit,
            )
            state = SectionState()
            idx += 1
            continue

        heading_match = HEADING_RE.match(text)
        if heading_match:
            level = len(heading_match.group(1))
            heading = normalize_heading(heading_match.group(2))
            if level <= 2:
                state.h1 = heading
                state.h2 = state.h3 = state.h4 = state.h5 = ""
                state.current_major = heading
            elif level == 3:
                state.h2 = heading
                state.h3 = state.h4 = state.h5 = ""
            elif level == 4:
                state.h3 = heading
                state.h4 = state.h5 = ""
            elif level == 5:
                state.h4 = heading
                state.h5 = ""
            else:
                state.h5 = heading
            idx += 1
            continue

        if text.startswith("'''Keywords'''") or text.startswith("'''Keywords''':"):
            state.current_major = "keywords"
            append_context_buffer(state, text)
            idx += 1
            continue

        if text.startswith("'''Abstract'''"):
            state.current_major = "abstract"
            idx += 1
            continue

        if text.startswith("<div class=\"mw-collapsible") and current is not None:
            devanagari: list[str] = []
            translit: list[str] = []
            in_translit = False
            idx += 1
            while idx < len(paragraphs):
                block_line = paragraphs[idx]
                if "mw-collapsible-content" in block_line:
                    in_translit = True
                    idx += 1
                    continue
                if "</div></div>" in block_line:
                    idx += 1
                    break
                if not is_control_line(block_line):
                    if in_translit:
                        translit.append(block_line)
                    elif has_devanagari(block_line):
                        devanagari.append(block_line)
                idx += 1

            english_translation, idx = collect_translation(paragraphs, idx)
            iast, slp1 = split_transliteration(translit)
            verse_start, verse_end, verse_range = extract_verse_range(
                "\n".join(devanagari + translit) + " " + english_translation
            )
            topic, parent_topic = active_topic(state)
            verse_id = ""
            if current.chapter_number and verse_range:
                verse_id = f"Cha.Su.{current.chapter_number}.{verse_range}"

            if devanagari or english_translation:
                verse_rows.append(
                    {
                        "record_id": f"{path.stem}_ch{current.chapter_number}_v{verse_range or len(verse_rows)+1}",
                        "source_file": path.name,
                        "section_name": "Sutra Sthana",
                        "chapter_number": current.chapter_number,
                        "chapter_name_english": current.chapter_title,
                        "chapter_name_sanskrit": current.chapter_name_sanskrit,
                        "topic_heading": topic,
                        "parent_topic_heading": parent_topic,
                        "verse_start": verse_start,
                        "verse_end": verse_end,
                        "verse_id": verse_id,
                        "sanskrit_devanagari": "\n".join(clean_markup(x) for x in devanagari),
                        "iast_transliteration": iast,
                        "slp1_transliteration": slp1,
                        "english_translation": english_translation,
                        "keywords": current.keywords if current else "",
                        "search_text": " ".join(
                            x
                            for x in [
                                current.chapter_title,
                                current.chapter_name_sanskrit,
                                topic,
                                parent_topic,
                                english_translation,
                            ]
                            if x
                        ),
                    }
                )
            continue

        append_context_buffer(state, text)
        idx += 1

    finalized = finalize_chapter(current, state)
    if finalized:
        chapters.append(finalized)

    chapter_df = pd.DataFrame([chapter.__dict__ for chapter in chapters])
    verse_df = pd.DataFrame(verse_rows)
    if not chapter_df.empty and not verse_df.empty:
        verse_df = verse_df.merge(
            chapter_df[
                [
                    "source_file",
                    "chapter_number",
                    "abstract",
                    "keywords",
                    "introduction",
                    "tattva_vimarsha",
                    "vidhi_vimarsha",
                ]
            ],
            on=["source_file", "chapter_number"],
            how="left",
            suffixes=("", "_chapter"),
        )
        verse_df["keywords"] = verse_df["keywords"].fillna(verse_df.get("keywords_chapter", ""))
        if "keywords_chapter" in verse_df.columns:
            verse_df = verse_df.drop(columns=["keywords_chapter"])
    return chapter_df, verse_df


def build_clinical_chunks(verse_df: pd.DataFrame) -> pd.DataFrame:
    if verse_df.empty:
        return pd.DataFrame()
    group_cols = [
        "source_file",
        "section_name",
        "chapter_number",
        "chapter_name_english",
        "chapter_name_sanskrit",
        "topic_heading",
        "parent_topic_heading",
    ]
    rows: list[dict[str, object]] = []
    for key, group in verse_df.groupby(group_cols, dropna=False):
        first = group.iloc[0]
        verse_start = group["verse_start"].dropna().min()
        verse_end = group["verse_end"].dropna().max()
        translations = " ".join(group["english_translation"].dropna().astype(str).tolist())
        sanskrit = "\n".join(group["sanskrit_devanagari"].dropna().astype(str).tolist())
        source_verses = ", ".join(group["verse_id"].dropna().astype(str).unique().tolist())
        rows.append(
            {
                "record_id": f"chunk_{first['source_file']}_ch{first['chapter_number']}_{len(rows)+1}",
                "source_file": first["source_file"],
                "section_name": first["section_name"],
                "chapter_number": first["chapter_number"],
                "chapter_name_english": first["chapter_name_english"],
                "chapter_name_sanskrit": first["chapter_name_sanskrit"],
                "topic_heading": first["topic_heading"],
                "parent_topic_heading": first["parent_topic_heading"],
                "verse_start": verse_start,
                "verse_end": verse_end,
                "source_verses": source_verses,
                "english_translation": translations,
                "sanskrit_devanagari": sanskrit,
                "abstract": first.get("abstract", ""),
                "keywords": first.get("keywords", ""),
                "tattva_vimarsha": first.get("tattva_vimarsha", ""),
                "vidhi_vimarsha": first.get("vidhi_vimarsha", ""),
                "concept_type": "",
                "disease_terms": "",
                "symptoms": "",
                "dosha": "",
                "dhatu": "",
                "srotas": "",
                "agni": "",
                "ama": "",
                "herbs_drugs": "",
                "formulations": "",
                "treatment": "",
                "therapy_type": "",
                "pathya": "",
                "apathya": "",
                "indications": "",
                "contraindications": "",
                "lifestyle_advice": "",
                "seasonal_context": "",
                "clinical_summary": "",
                "patient_friendly_summary": "",
                "possible_user_queries": "",
            }
        )
    chunk_df = pd.DataFrame(rows)
    chunk_df["search_text"] = chunk_df[
        [
            "chapter_name_english",
            "chapter_name_sanskrit",
            "topic_heading",
            "parent_topic_heading",
            "keywords",
            "english_translation",
            "clinical_summary",
            "patient_friendly_summary",
            "disease_terms",
            "symptoms",
            "dosha",
            "treatment",
            "pathya",
            "apathya",
        ]
    ].fillna("").agg(" ".join, axis=1)
    return chunk_df


def parse_many(paths: Iterable[str | Path]) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    chapter_frames: list[pd.DataFrame] = []
    verse_frames: list[pd.DataFrame] = []
    for path in paths:
        chapter_df, verse_df = parse_docx(path)
        chapter_frames.append(chapter_df)
        verse_frames.append(verse_df)
    chapters = pd.concat(chapter_frames, ignore_index=True) if chapter_frames else pd.DataFrame()
    verses = pd.concat(verse_frames, ignore_index=True) if verse_frames else pd.DataFrame()
    chunks = build_clinical_chunks(verses)
    return chapters, verses, chunks


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("docx", nargs="+", help="One or more DOCX files to parse")
    parser.add_argument("--out-dir", default="data/processed", help="Output folder")
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    chapters, verses, chunks = parse_many(args.docx)
    chapters.to_csv(out_dir / "final_ayurveda_chapters.csv", index=False, encoding="utf-8-sig")
    verses.to_csv(out_dir / "final_ayurveda_verses.csv", index=False, encoding="utf-8-sig")
    chunks.to_csv(out_dir / "final_ayurveda_clinical_chunks.csv", index=False, encoding="utf-8-sig")
    summary = {
        "chapters": int(len(chapters)),
        "verses": int(len(verses)),
        "clinical_chunks": int(len(chunks)),
        "files": list(map(str, args.docx)),
    }
    (out_dir / "dataset_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
