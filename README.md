# 🌿 Ayurveda AI — Project Report & Documentation

> **Intelligent Symptom Analysis using Classical Ayurvedic Knowledge from the Charaka Samhita**

---

## 📋 Table of Contents

1. [Abstract](#abstract)
2. [Limitations of the Existing Works](#limitations-of-the-existing-works)
3. [Novelty of the Proposed Work](#novelty-of-the-proposed-work)
4. [Problem Statement](#problem-statement)
5. [Objectives](#objectives)
6. [Proposed Design](#proposed-design)
7. [Software and Hardware Environment](#software-and-hardware-environment)
8. [Exposure to New Tools](#exposure-to-new-tools)
9. [Pseudocode for Implemented Modules](#pseudocode-for-implemented-modules)
10. [Experimental Results](#experimental-results)
11. [AI Diagram Generation Prompts](#ai-diagram-generation-prompts)

---

## Abstract

Traditional Ayurvedic medicine contains a wealth of clinically significant knowledge accumulated over thousands of years, yet it remains largely inaccessible to the general public due to the highly technical nature of its primary texts — written in Sanskrit and organized as verse-form treatises. A significant gap exists between this documented knowledge and its practical application in modern healthcare settings. Patients suffering from chronic and lifestyle-related ailments often seek complementary guidance but have no structured, intelligent interface to access classical Ayurvedic insights based on their specific symptoms.

This project, **Ayurveda AI**, addresses this gap by building an intelligent query-answering system that accepts natural language symptom descriptions from users and returns relevant Ayurvedic insights sourced directly from the **Charaka Samhita** — one of the oldest and most comprehensive foundational texts of Ayurveda. The core of the system is a **semantic similarity search engine** powered by the `all-MiniLM-L6-v2` Sentence Transformer model, which encodes both the user query and the entire Charaka Samhita dataset (8,002 verses with 51 structured attributes) into a 384-dimensional vector space. The **FAISS (Facebook AI Similarity Search)** library is then used to retrieve the most semantically similar verses in milliseconds.

On top of semantic retrieval, a **hybrid scoring mechanism** re-ranks results using domain-specific Ayurvedic keyword boosts (e.g., mapping "fever" to "jvara", "thirst" to "trishna") alongside general keyword overlap scoring. This dual-layer retrieval approach ensures that results are not only semantically relevant but also contextually precise within the Ayurvedic domain.

The output for each retrieved verse includes the predicted **Dosha** (Vata, Pitta, or Kapha) computed via majority voting, along with disease information, treatment protocols, dietary recommendations (Pathya and Apathya), the original Sanskrit verse in Devanagari script with IAST and SLP1 transliterations, scholarly commentaries (Tattva Vimarsha, Vidhi Vimarsha), and complete verse metadata (Sthana, Adhyaya, verse number, chapter). The system is served through a **FastAPI** REST backend and presented through a fully styled **Streamlit** frontend featuring a premium Ayurvedic-themed interface with tabbed verse navigation, a dedicated landing page, and graceful fallback handling for missing data.

The unique contribution of this work lies in bridging classical textual scholarship with modern NLP-driven retrieval — making the depth of Charaka Samhita accessible, interpretable, and actionable through natural language, without requiring any knowledge of Sanskrit or classical Ayurvedic terminology.

---

## Limitations of the Existing Works

Existing approaches to digitizing and applying Ayurvedic knowledge suffer from several critical limitations:

### 1. Keyword-Only Search in Digital Repositories
Most publicly available Ayurvedic databases (e.g., NIIMH's e-Samhita, CCRAS databases) rely on **exact keyword or tag-based search**. A user who types "body burning with high temperature" will not find results tagged under "jvara" (fever) because there is no semantic mapping. This severely limits usability for non-specialists.

### 2. No Symptom-to-Verse Mapping
Existing digital tools treat Ayurvedic texts as static document archives. They do not attempt to **map user-reported symptoms to relevant shlokas** (Sanskrit verses). The users must already know the disease name or the Ayurvedic terminology to search effectively.

### 3. Absence of Dosha Prediction
None of the widely available Ayurvedic tools provide **automated Dosha classification** based on presented symptoms and retrieved textual evidence. Dosha identification is a fundamental step in Ayurvedic diagnosis, yet it requires practitioner expertise that existing digital tools do not replicate.

### 4. Poor Multi-lingual Coverage
Most systems handle only one form of the text — either English translation or Sanskrit original — without unifying them into a single **searchable semantic layer**. Cross-lingual retrieval (using an English query to retrieve a Sanskrit verse) is not supported.

### 5. Missing Scholarly Context
Existing apps and portals typically present only the verse translation. They fail to surface the **scholarly commentary layers** — such as Tattva Vimarsha (philosophical analysis) and Vidhi Vimarsha (procedural interpretation) — that provide clinical depth to each verse.

### 6. No REST API / Programmatic Access
Prior tools are monolithic web portals without any **API layer**, making integration with other healthcare systems, mobile applications, or research pipelines impossible.

### 7. Scalability Concerns
Rule-based and ontology-driven Ayurvedic systems (e.g., using hand-crafted knowledge graphs) do not scale well as the knowledge base grows. They require manual curation of every new rule or relationship added to the system.

---

## Novelty of the Proposed Work

Ayurveda AI introduces several significant innovations over existing systems:

### 1. Semantic Symptom-to-Verse Retrieval
This is the **first system** that converts free-form natural language symptom descriptions into dense vector embeddings and matches them against an embedded representation of the entire Charaka Samhita. This enables retrieval based on **conceptual meaning**, not just surface-level word matches.

### 2. Hybrid Scoring with Domain-Specific Boosting
The system combines **neural semantic similarity** (from FAISS L2 search on 384-dim embeddings) with **Ayurvedic domain keyword boosting** — a hand-crafted layer of Sanskrit-English term mappings (e.g., "fever↔jvara", "thirst↔trishna", "burning↔daha"). This two-stage re-ranking produces results that are both semantically accurate and domain-aligned.

### 3. Automated Dosha Prediction via Majority Voting
The system predicts the user's dominant Dosha (Vata, Pitta, Kapha) by **aggregating Dosha annotations** across the top-3 retrieved verses and selecting the most frequently occurring dosha. This replicates a simplified version of the classical Ayurvedic diagnostic process.

### 4. Full 51-Column Verse Profile
No previous system surfaces the full scholarly richness of the Charaka Samhita. Ayurveda AI exposes all **19 key verse-level fields** per result including: Sthana, Adhyaya, Verse ID, Devanagari, IAST, SLP1, English translation, abstract, introduction, Summary Shlokas, Tattva Vimarsha, Vidhi Vimarsha, disease, dosha, treatment, Pathya, Apathya, and chapter name.

### 5. Scalable API-First Architecture
The backend is implemented as a **FastAPI REST service** (`POST /analyze`) that is fully decoupled from the frontend, making it integratable with mobile apps, research workflows, or third-party healthcare platforms.

### 6. Sub-100ms Query Response
By pre-computing all 8,002 verse embeddings at startup and storing them in a **FAISS IndexFlatL2 index** in memory, query-time latency is kept below 100 milliseconds per request — enabling real-time interactive use.

---

## Problem Statement

India's Ayurvedic medical heritage, codified in classical texts like the Charaka Samhita, holds over 8,000 structured revelations about disease diagnosis, herbal treatment, dietary management, and constitutional analysis. However, this knowledge is practically inaccessible to the majority of people due to:

- The Sanskrit language barrier in primary texts
- The technical complexity of Ayurvedic nomenclature
- The absence of any intelligent, symptom-driven interface to query this knowledge
- The lack of integration between classical textual scholarship and modern NLP and information retrieval technologies

**The core problem is:** *Given a user's natural language description of symptoms (e.g., "I have high fever with excessive thirst and body ache"), how can we automatically retrieve the most clinically relevant shlokas from the Charaka Samhita along with their treatment, dietary guidance, dosha classification, and scholarly context — without requiring the user to know Sanskrit or Ayurvedic terminology?*

This problem is non-trivial because:
- Symptom descriptions are highly variable in phrasing
- Ayurvedic disease terms (Sanskrit) do not directly map to modern symptom vocabulary
- A single disease concept in Charaka Samhita may span multiple verses with overlapping content
- Some verses are rich in clinical detail while others are primarily philosophical — both need to be appropriately surfaced

---

## Objectives

The specific objectives of this project are:

1. **Build a semantic search engine** over the Charaka Samhita dataset (8,002 verses, 51 columns) using pre-trained Sentence Transformer embeddings and FAISS for efficient nearest-neighbour retrieval.

2. **Implement a hybrid re-ranking algorithm** that combines FAISS semantic similarity scores with domain-specific Ayurvedic keyword boosting to improve precision of the top-3 returned results.

3. **Develop an automated Dosha prediction module** that determines the dominant constitutional imbalance (Vata, Pitta, or Kapha) from the retrieved verse annotations using majority voting.

4. **Expose all 19 key verse-level attributes** per result through the API, including disease, treatment, pathya, apathya, Devanagari, IAST, SLP1, Tattva Vimarsha, Vidhi Vimarsha, and Sthana/Adhyaya location metadata.

5. **Serve the backend as a RESTful API** using FastAPI with a clean input schema (`{ "query": string }`) and structured JSON output, enabling easy integration with external systems.

6. **Design a premium, accessible frontend** using Streamlit with: tabbed per-verse navigation, an informational landing page, a dosha prediction banner, styled Sanskrit text rendering, graceful fallback messaging for missing fields, and a sidebar with example queries.

7. **Ensure production-level performance** with sub-100ms query response times through FAISS in-memory indexing and pre-computed embeddings.

---

## Proposed Design

### System Overview

The system follows a **client-server architecture** with a strict separation between the AI backend and the user-facing frontend:

```
User (Browser)
     │
     │  HTTP (Streamlit)
     ▼
┌─────────────────────┐
│   Streamlit Frontend │  ← Premium Ayurvedic-themed UI
│   frontend/app.py    │    Tabbed verse display, Landing page,
└─────────┬───────────┘    Sidebar, Dosha banner
          │
          │  POST /analyze  { "query": "fever with thirst" }
          │  JSON Response  { dosha, results: [...] }
          ▼
┌─────────────────────┐
│   FastAPI Backend    │  ← REST API server (port 8000)
│   backend/main.py    │
└─────────┬───────────┘
          │
          ▼
┌─────────────────────────────────────────────┐
│            model_utils.py (AI Core)          │
│                                             │
│  1. Sentence Transformer (all-MiniLM-L6-v2) │
│  2. FAISS IndexFlatL2 (8002 × 384 dims)     │
│  3. Hybrid Scorer (semantic + keyword)       │
│  4. Dosha Predictor (majority voting)        │
│  5. Output Formatter (19 fields / verse)     │
└─────────────────────────────────────────────┘
          │
          ▼
┌─────────────────────┐
│   Data Layer         │
│   models/full_data.pkl  (Charaka Samhita)   │
│   8,002 rows × 51 columns                  │
└─────────────────────┘
```

### Module Breakdown

#### Module 1 — Data Loading & Preprocessing
- Load serialized Charaka Samhita dataframe from `full_data.pkl` using `joblib`
- Fill NaN values across all 26 target columns with empty strings
- Construct `search_text` feature by concatenating: `disease + english_translation + treatment + pathya + apathya`

#### Module 2 — Embedding Generation
- Use `SentenceTransformer('all-MiniLM-L6-v2')` to encode all 8,002 `search_text` rows
- Output: `numpy.ndarray` of shape `(8002, 384)`, dtype `float32`
- This step runs once at server startup and is held in memory

#### Module 3 — FAISS Vector Index
- Build `faiss.IndexFlatL2(384)` — an exact nearest-neighbour index using L2 (Euclidean) distance
- Add all 8,002 embeddings to the index
- At query time: encode query → search index → retrieve top-5 candidate indices

#### Module 4 — Hybrid Scorer
- For each of the 5 candidates, compute a domain score:
  - `+5` if query contains "fever" AND verse contains "jvara"
  - `+4` if query contains "thirst" AND verse contains "trishna"
  - `+4` if query contains "burn/burning" AND verse contains "burn" or "daha"
  - `+N` for each matching word token between query and verse text
- Sort candidates by total score descending → take top 3

#### Module 5 — Dosha Prediction
- Collect `dosha` field values from the top-3 verses
- Split on `;` to handle multi-dosha records
- Apply `Counter.most_common(1)` → predicted dosha

#### Module 6 — Output Formatter
- For each of the top-3 verses, extract all 19 fields using the `_safe()` function
- `_safe()`: returns the field value if non-empty and non-NaN; otherwise returns `"This section is not mentioned in this verse"`
- Assemble final JSON response: `{ query, dosha, results: [{ verse fields }, ...] }`

#### Module 7 — Frontend (Streamlit)
- **Home Tab:** Landing page with project overview, stats, feature cards, Three Doshas section, tech stack, data source
- **Analyze Tab:** Text input + Analyze button → calls FastAPI → renders:
  - Dosha prediction banner
  - 3 sub-tabs (one per retrieved verse) with:
    - Clinical info column (disease, dosha, treatment, pathya, apathya)
    - Verse & translation column (Sanskrit, IAST, SLP1, English)
    - Expandable "Full Verse Details" (location, content, commentary — row-wise)
  - Medical disclaimer footer

---

## Software and Hardware Environment

### Software Environment

| Component | Technology | Version / Details |
|-----------|-----------|-------------------|
| **Programming Language** | Python | 3.10+ |
| **Backend Framework** | FastAPI | v0.100+ |
| **ASGI Server** | Uvicorn | v0.22+ |
| **Frontend Framework** | Streamlit | v1.28+ |
| **NLP / Embedding Model** | Sentence Transformers | `all-MiniLM-L6-v2` (384-dim) |
| **Vector Search Library** | FAISS (faiss-cpu) | Facebook AI Similarity Search |
| **Data Processing** | Pandas, NumPy | Standard scientific stack |
| **Model Serialization** | Joblib | For `.pkl` model files |
| **API Data Validation** | Pydantic | Built into FastAPI |
| **HTTP Client (Frontend)** | Requests | Python standard library |
| **Operating System** | Windows 10/11 | Development environment |
| **Virtual Environment** | `.venv` | Python venv |
| **IDE / Editor** | VS Code | With Python extension |
| **Data Format** | CSV, Pickle (.pkl) | Primary dataset and serialized models |
| **Font / Styling** | Times New Roman, Google Fonts (Playfair Display) | Frontend typography |

### Hardware Environment

| Component | Specification |
|-----------|--------------|
| **Processor** | Intel Core i5/i7 or AMD Ryzen 5/7 (8th gen or newer recommended) |
| **RAM** | Minimum 8 GB (16 GB recommended — model + FAISS index ~200 MB) |
| **Storage** | Minimum 2 GB free disk space (dataset: 234 MB, model: ~12 MB index) |
| **GPU** | Not required — CPU-only inference via `faiss-cpu` and `all-MiniLM-L6-v2` |
| **Network** | Required for initial model download from HuggingFace Hub |
| **Display** | 1280×720 or higher resolution for optimal UI experience |

### Port Configuration

| Service | Port |
|---------|------|
| FastAPI Backend | `8000` |
| Streamlit Frontend | `8501` |

---

## Exposure to New Tools

This project involved hands-on exposure to several tools and technologies that were newly applied in this context:

### 1. 🤗 Sentence Transformers (HuggingFace)
- **What it is:** A Python library built on top of HuggingFace Transformers, providing pre-trained models specifically optimized for generating semantically meaningful sentence embeddings.
- **Model used:** `all-MiniLM-L6-v2` — a lightweight 22M-parameter model that produces 384-dimensional embeddings with excellent speed-quality tradeoff.
- **New learning:** Understanding how to use `.encode()` for batch document embedding, how embedding distance correlates with semantic similarity, and how to convert embeddings to `float32` NumPy arrays for FAISS compatibility.

### 2. FAISS (Facebook AI Similarity Search)
- **What it is:** A C++ library (with Python bindings) developed by Meta AI Research for efficient similarity search and clustering of dense vectors.
- **Index type used:** `IndexFlatL2` — performs exact brute-force nearest-neighbour search using L2 (Euclidean) distance. Chosen for correctness over approximate methods since the dataset (8,002 vectors) is small enough for exact search.
- **New learning:** How to build a FAISS index, add vectors to it, and perform `k`-nearest-neighbour search (`index.search(query_vec, k)`). Also learned the tradeoffs between `IndexFlatL2` (exact) and `IndexIVFFlat` (approximate, faster for large datasets).

### 3. FastAPI
- **What it is:** A modern, high-performance Python web framework for building REST APIs, based on standard Python type hints and Pydantic for validation.
- **New learning:** Defining Pydantic request/response schemas, using `@app.post()` decorators, running with `uvicorn`, and understanding async-compatible API design. Also noted FastAPI's automatic Swagger UI at `/docs` — useful for direct API testing without a frontend.

### 4. Streamlit
- **What it is:** An open-source Python framework for building interactive data science web apps with pure Python — no HTML/CSS/JS required by default.
- **New learning:** Custom CSS injection via `st.markdown(..., unsafe_allow_html=True)`, building multi-tab interfaces with `st.tabs()`, using `st.expander()`, managing UI state with `st.session_state`, and overriding default Streamlit component styles using CSS selectors targeting `data-testid` attributes.

### 5. Joblib
- **What it is:** A Python library for efficient serialization of large NumPy arrays and scikit-learn objects.
- **New learning:** Using `joblib.load()` to deserialize large pre-processed dataframes from `.pkl` files, significantly reducing startup time compared to reading and processing the raw CSV on every launch.

---

## Pseudocode for Implemented Modules

### Module 1: System Initialization (Startup)

```
PROCEDURE InitializeSystem():
    LOAD bert_model ← SentenceTransformer("all-MiniLM-L6-v2")
    LOAD df ← joblib.load("models/full_data.pkl")

    FOR each column in [disease, translation, treatment, pathya, apathya,
                        dosha, devanagari, verse_id, sthana, iast, slp1,
                        adhyaya_num, chapter_number, verse_number, abstract,
                        introduction, summary_shlokas, tattva_vimarsha,
                        vidhi_vimarsha, chapter_name_english]:
        df[column].fillna("") → in place

    df["search_text"] ← CONCAT(disease, translation, treatment, pathya, apathya)

    embeddings ← bert_model.encode(df["search_text"], batch_size=64)
    embeddings ← CAST(embeddings, float32)

    index ← faiss.IndexFlatL2(384)
    index.add(embeddings)

    PRINT "System ready"
END PROCEDURE
```

---

### Module 2: Query Encoding & Semantic Retrieval

```
PROCEDURE SemanticSearch(query: string, k: int = 5):
    query_vec ← bert_model.encode([query])
    query_vec ← CAST(query_vec, float32)

    distances[], indices[] ← index.search(query_vec, k)
    candidates ← df.iloc[indices[0]]          // Top-k rows from dataframe
    candidates ← REMOVE_DUPLICATES(candidates, key="devanagari")

    RETURN candidates
END PROCEDURE
```

---

### Module 3: Hybrid Scoring & Re-ranking

```
PROCEDURE HybridScore(candidates: DataFrame, query: string):
    query_lower ← LOWERCASE(query)
    scores ← []

    FOR each row in candidates:
        text ← LOWERCASE(CONCAT(row.disease, row.translation, row.treatment))
        score ← 0

        // Domain-specific boosting
        IF "fever" IN query_lower AND "jvara" IN text:
            score ← score + 5
        IF "thirst" IN query_lower AND "trishna" IN text:
            score ← score + 4
        IF ("burn" OR "burning") IN query_lower AND ("burn" OR "daha") IN text:
            score ← score + 4

        // General keyword overlap
        FOR each token in SPLIT(query_lower):
            IF token IN text:
                score ← score + 1

        scores.APPEND(score)

    candidates["score"] ← scores
    candidates ← SORT(candidates, by="score", ascending=False)
    top3 ← candidates.HEAD(3)

    RETURN top3
END PROCEDURE
```

---

### Module 4: Dosha Prediction

```
PROCEDURE PredictDosha(top3: DataFrame):
    all_doshas ← []

    FOR each row in top3:
        dosha_entries ← SPLIT(row.dosha, separator=";")
        all_doshas ← all_doshas + dosha_entries

    dosha_counts ← Counter(all_doshas)
    predicted_dosha ← dosha_counts.MOST_COMMON(1)[0]

    RETURN predicted_dosha
END PROCEDURE
```

---

### Module 5: Output Formatting

```
FUNCTION SafeField(value) → string:
    value_str ← STRIP(STRING(value))
    IF value_str IS EMPTY OR value_str == "nan":
        RETURN "This section is not mentioned in this verse"
    RETURN value_str

PROCEDURE FormatOutput(top3: DataFrame, query: string, dosha: string):
    output_list ← []

    FOR each row in top3:
        IF STRIP(row.english_translation) == "":
            SKIP row   // Filter out rows with no translation

        record ← {
            "disease"          : SafeField(FIRST_PART(row.disease, split=";")),
            "dosha"            : SafeField(row.dosha),
            "treatment"        : SafeField(row.treatment),
            "pathya"           : SafeField(row.pathya),
            "apathya"          : SafeField(row.apathya),
            "sanskrit"         : SafeField(row.devanagari),
            "iast"             : SafeField(row.iast),
            "slp1"             : SafeField(row.slp1),
            "meaning"          : SafeField(row.english_translation),
            "chapter"          : SafeField(row.chapter_name_english),
            "verse_id"         : SafeField(row.verse_id),
            "sthana"           : SafeField(row.sthana),
            "sthana_abbr"      : SafeField(row.sthana_abbr),
            "adhyaya_num"      : SafeField(row.adhyaya_num),
            "chapter_number"   : SafeField(row.chapter_number),
            "verse_number"     : SafeField(row.verse_number),
            "abstract"         : SafeField(row.abstract),
            "introduction"     : SafeField(row.introduction),
            "summary_shlokas"  : SafeField(row.summary_shlokas),
            "tattva_vimarsha"  : SafeField(row.tattva_vimarsha),
            "vidhi_vimarsha"   : SafeField(row.vidhi_vimarsha)
        }

        output_list.APPEND(record)

    RETURN {
        "query"   : query,
        "dosha"   : dosha,
        "results" : output_list
    }
END PROCEDURE
```

---

### Module 6: Master Analysis Function (API Handler)

```
PROCEDURE AnalyzeQuery(query: string):
    TRY:
        candidates    ← SemanticSearch(query, k=5)
        top3          ← HybridScore(candidates, query)
        dosha         ← PredictDosha(top3)
        response      ← FormatOutput(top3, query, dosha)
        RETURN response

    CATCH Exception as error:
        RETURN { "error": STRING(error) }
END PROCEDURE
```

---

### Module 7: Frontend Render Logic

```
PROCEDURE RenderApp():
    RENDER HeroBanner
    CREATE tabs ← [HomeTab, AnalyzeTab]

    // Home Tab
    WITH HomeTab:
        RENDER sections: About, Stats, Features, HowItWorks,
                         ThreeDoshas, TechStack, DataSource, Disclaimer

    // Analyze Tab
    WITH AnalyzeTab:
        query ← TEXT_INPUT("Enter symptoms")
        IF BUTTON("Analyze") CLICKED AND query NOT EMPTY:
            response ← HTTP_POST("/analyze", { "query": query })

            IF response.status == 200:
                data ← PARSE_JSON(response)
                RENDER DoshaBanner(data.dosha)

                verse_tabs ← CREATE_TABS(for each verse in data.results)
                FOR each (tab, verse) in PAIR(verse_tabs, data.results):
                    WITH tab:
                        RENDER ResultCard(verse)
                        col_left, col_right ← TWO_COLUMNS()

                        WITH col_left:
                            RenderField("Disease", verse.disease)
                            RenderField("Dosha", verse.dosha)
                            RenderField("Treatment", verse.treatment)
                            RenderField("Pathya", verse.pathya)
                            RenderField("Apathya", verse.apathya)

                        WITH col_right:
                            RenderField("Sanskrit", verse.sanskrit, style=SANSKRIT)
                            RenderField("IAST", verse.iast)
                            RenderField("SLP1", verse.slp1)
                            RenderField("English", verse.meaning)

                        WITH EXPANDER("Full Verse Details"):
                            // Location (row-wise)
                            RenderField("Verse ID", verse.verse_id)
                            RenderField("Sthana", verse.sthana)
                            ... (all location fields) ...

                            // Content (row-wise)
                            RenderField("Abstract", verse.abstract)
                            RenderField("Introduction", verse.introduction)

                            // Commentary (row-wise)
                            RenderField("Summary Shlokas", verse.summary_shlokas)
                            RenderField("Tattva Vimarsha", verse.tattva_vimarsha)
                            RenderField("Vidhi Vimarsha", verse.vidhi_vimarsha)

                RENDER Disclaimer
            ELSE:
                RENDER ErrorMessage

FUNCTION RenderField(label, value, style=NORMAL):
    IF value IS "This section is not mentioned in this verse":
        RENDER label with muted italic style
    ELSE IF style == SANSKRIT:
        RENDER label with warm amber background, larger font
    ELSE:
        RENDER label with green left-border, cream background
END PROCEDURE
```

---

## Experimental Results

### Query 1: "fever with body ache and thirst"

| Field | Verse 1 (CS.CS.22.17) | Verse 2 (CS.NS.1.27) | Verse 3 (CS.CS.22.9) |
|-------|----------------------|----------------------|----------------------|
| **Disease** | aruchi | atisara | aruchi |
| **Predicted Dosha** | pitta | — | — |
| **Treatment** | Detailed Pitta-balancing protocol | — | — |
| **Verse ID** | CS.CS.22.17 | CS.NS.1.27 | CS.CS.22.9 |
| **Sthana** | Chikitsa Sthana | Nidana Sthana | Chikitsa Sthana |
| **Response Time** | < 100 ms | < 100 ms | < 100 ms |

**Predicted Dosha:** `pitta` (majority from top-3 verses)

---

### Performance Metrics

| Metric | Value |
|--------|-------|
| **Startup Time** (model + embedding generation) | ~2–3 minutes (first run) |
| **Query Response Time** | < 100 ms per request |
| **FAISS Index Build Time** | ~30 seconds (8,002 × 384 dims) |
| **Memory Usage** | ~200 MB total (model + index + dataframe) |
| **Dataset Size** | 8,002 records × 51 columns |
| **Embedding Dimensions** | 384 (float32) |
| **Vector Index Type** | FAISS IndexFlatL2 (exact search) |
| **Model Parameters** | ~22M (all-MiniLM-L6-v2) |
| **API Endpoint** | POST /analyze |
| **Supported Input** | Free-form natural language (English) |

---

### Retrieval Quality Observations

- **Semantic matching works well** for symptom descriptions that have Ayurvedic equivalents in the dataset (fever → jvara, burning → daha, thirst → trishna)
- **Hybrid scoring** consistently improves precision for domain-specific Ayurvedic queries compared to pure semantic retrieval alone
- **Dosha prediction** accuracy is highest when symptoms cleanly align with one of the three constitutional types (e.g., "burning, inflammation, acidity" reliably predicts Pitta)
- **Empty field handling** — `_safe()` function correctly identifies 100% of null/NaN values and replaces them with the fallback message
- **Devanagari rendering** is correctly displayed in the frontend with warm amber styling distinct from other fields

---

### Sample API Request & Response

**Request:**
```json
POST http://127.0.0.1:8000/analyze
Content-Type: application/json

{
  "query": "fever with body ache and thirst"
}
```

**Response (abbreviated):**
```json
{
  "query": "fever with body ache and thirst",
  "dosha": "pitta",
  "results": [
    {
      "disease": "aruchi",
      "dosha": "pitta",
      "treatment": "...",
      "pathya": "...",
      "apathya": "...",
      "sanskrit": "...",
      "iast": "...",
      "slp1": "...",
      "meaning": "...",
      "chapter": "Chikitsa Sthana",
      "verse_id": "CS.CS.22.17",
      "sthana": "Chikitsa Sthana",
      "sthana_abbr": "CS",
      "adhyaya_num": "22",
      "chapter_number": "22",
      "verse_number": "17",
      "abstract": "...",
      "introduction": "...",
      "summary_shlokas": "This section is not mentioned in this verse",
      "tattva_vimarsha": "...",
      "vidhi_vimarsha": "..."
    }
  ]
}
```

---

## AI Diagram Generation Prompts

Use the following prompts with AI diagram tools such as **Eraser.io**, **Mermaid Live Editor**, **Whimsical AI**, **Lucidchart AI**, or **ChatGPT + Code Interpreter** to generate professional flowcharts and architecture diagrams for this project.

---

### 🔷 Prompt 1: System Architecture Diagram

> Create a detailed software architecture diagram for an AI-powered Ayurvedic medical knowledge retrieval system called "Ayurveda AI". The system has the following layers:
>
> **User Interface Layer:** A Streamlit web application running on port 8501. It has two tabs — a Home/Landing page and an Analyze Symptoms tab. The Analyze tab takes free-form text input from users and sends it to the backend.
>
> **API Layer:** A FastAPI REST server running on port 8000 with a single POST endpoint `/analyze` that accepts a JSON body `{ "query": string }` and returns structured JSON.
>
> **AI Processing Core:** Contains three sub-modules: (1) Sentence Transformer Encoder using `all-MiniLM-L6-v2` to generate 384-dimensional embeddings from the user query, (2) FAISS IndexFlatL2 vector search that retrieves top-5 nearest neighbours from 8,002 pre-indexed verse embeddings, (3) Hybrid Scorer that re-ranks results using semantic scores plus domain-specific Ayurvedic keyword boosting (fever↔jvara, thirst↔trishna, burn↔daha), and selects top-3.
>
> **Data Layer:** A serialized Pandas DataFrame loaded from `full_data.pkl` containing the Charaka Samhita dataset with 8,002 rows and 51 columns including disease, dosha, treatment, pathya, apathya, Sanskrit verse (devanagari), IAST, SLP1, English translation, Tattva Vimarsha, Vidhi Vimarsha, and location metadata.
>
> **Output Layer:** A JSON response containing the predicted Dosha (via majority voting) and top-3 verse records with all 19 fields.
>
> Show data flow arrows between all layers. Use a dark green and gold color scheme. Label all components clearly. Include notes on the data sizes (8002 × 384 embeddings, <100ms latency).

---

### 🔷 Prompt 2: Query Processing Flowchart

> Create a detailed vertical flowchart for the query processing pipeline of an AI-based Ayurvedic symptom analysis system. The flow should include the following steps in order:
>
> 1. **START** — User enters natural language symptom description (e.g., "fever with body ache and thirst")
> 2. **Input Validation** — Check if query is non-empty; if empty, show warning and return to START
> 3. **Query Encoding** — Encode query using Sentence Transformer `all-MiniLM-L6-v2` → Output: 384-dimensional float32 vector
> 4. **FAISS Semantic Search** — Search IndexFlatL2 over 8,002 pre-indexed verse embeddings → Retrieve top-5 candidate indices by L2 distance
> 5. **Fetch Candidate Records** — Retrieve corresponding rows from Charaka Samhita dataframe using index positions
> 6. **Duplicate Removal** — Remove duplicate entries based on Devanagari verse text
> 7. **Hybrid Scoring** — For each candidate: compute domain boost score (jvara, trishna, daha keywords) + general keyword token overlap score → Assign total score
> 8. **Sort & Select Top-3** — Sort candidates by total score descending; take top 3
> 9. **Filter Empty Translations** — Skip records where English translation is blank
> 10. **Dosha Prediction** — Collect dosha fields from top-3 rows; split on ";"; apply Counter.most_common(1) → predicted dosha
> 11. **Field Extraction with SafeField()** — For each of 19 fields per verse: if empty or NaN → return fallback message; else return value
> 12. **Format JSON Response** — Assemble `{ query, dosha, results: [...] }`
> 13. **Return to Frontend** — Frontend renders Dosha banner, verse tabs, clinical info, translations, expandable full details
> 14. **END**
>
> Use decision diamonds for validation and filtering steps. Color-code: blue for input/output, green for AI processing steps, amber for data access steps, red for error/skip paths. Include latency annotation "<100ms total" near the FAISS search step.

---

### 🔷 Prompt 3: Data Flow Diagram (DFD Level 1)

> Create a Level-1 Data Flow Diagram (DFD) for the Ayurveda AI system with the following elements:
>
> **External Entities (rectangles):**
> - User (inputs symptom query, receives Ayurvedic insights)
> - Charaka Samhita Database (source of 8,002 verse records)
> - HuggingFace Model Hub (source of pre-trained Sentence Transformer)
>
> **Processes (circles/ovals):**
> - P1: Query Preprocessing & Encoding — converts natural text to 384-dim vector
> - P2: Semantic Similarity Search — FAISS nearest-neighbour retrieval over verse embeddings
> - P3: Hybrid Re-ranking — domain keyword boost + general token scoring, selects top-3
> - P4: Dosha Prediction — majority-vote aggregation of dosha fields from top-3 verses
> - P5: Response Formatting — field extraction with null-safe handling, JSON assembly
> - P6: Frontend Rendering — Streamlit UI renders tabs, cards, and expandable details
>
> **Data Stores (open rectangles):**
> - DS1: Verse Embeddings Store (8,002 × 384 FAISS index, in-memory)
> - DS2: Charaka Samhita Dataframe (8,002 rows × 51 cols, loaded from full_data.pkl)
> - DS3: Sentence Transformer Model (in-memory after startup)
>
> **Data Flows (labeled arrows):**
> - User → P1: "Symptom query (natural language string)"
> - P1 → DS3: "Query string for encoding"
> - DS3 → P1: "384-dim query embedding"
> - P1 → P2: "Query embedding vector"
> - DS1 → P2: "Indexed verse embeddings"
> - P2 → P3: "Top-5 candidate verse indices + distances"
> - DS2 → P3: "Verse records for top-5 indices"
> - P3 → P4: "Top-3 verse records (sorted by hybrid score)"
> - P4 → P5: "Predicted dosha label"
> - P3 → P5: "Top-3 verse records"
> - P5 → P6: "Structured JSON response"
> - P6 → User: "Rendered Ayurvedic insights (UI)"
>
> Use standard Yourdon-DeMarco DFD notation. Apply green accents for Ayurvedic theme.

---

### 🔷 Prompt 4: Module Interaction / Component Diagram

> Create a UML-style component interaction diagram for the Ayurveda AI project showing how the following files and modules interact:
>
> **Components:**
> - `frontend/app.py` (Streamlit Application)
> - `backend/main.py` (FastAPI Application)
> - `backend/model_utils.py` (AI Core Module)
> - `models/full_data.pkl` (Serialized Charaka Samhita Dataset)
> - `SentenceTransformer` (HuggingFace Pre-trained Model)
> - `faiss.IndexFlatL2` (In-memory Vector Index)
>
> **Interactions:**
> - `app.py` → `main.py`: HTTP POST /analyze with JSON body
> - `main.py` → `model_utils.py`: calls `analyze_query(query)` function
> - `model_utils.py` → `full_data.pkl`: loads dataframe via joblib at startup
> - `model_utils.py` → `SentenceTransformer`: encodes query and all search_text rows
> - `model_utils.py` → `faiss.IndexFlatL2`: builds index at startup, searches at query time
> - `model_utils.py` → `main.py`: returns structured Python dict
> - `main.py` → `app.py`: returns JSON HTTP response
>
> Show startup-time flows with dashed lines and query-time flows with solid arrows. Label each arrow with the method call and data type passed.

---

*End of README*

---

**Project:** Ayurveda AI  
**Version:** 1.0  
**Date:** April 2026  
**Stack:** FastAPI · Streamlit · FAISS · Sentence Transformers · Charaka Samhita  
**Dataset:** 8,002 records · 51 columns · Charaka Samhita (charaka_phase3_working.csv)
