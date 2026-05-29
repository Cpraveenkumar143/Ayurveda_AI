# 🕉️ AyurvedaAI

### Explainable Semantic Retrieval Engine for Classical Ayurvedic Intelligence

<div align="center">

![Python](https://img.shields.io/badge/Python-3.11-blue?style=for-the-badge)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-green?style=for-the-badge)
![Streamlit](https://img.shields.io/badge/Streamlit-Frontend-red?style=for-the-badge)
![FAISS](https://img.shields.io/badge/FAISS-Vector_Search-orange?style=for-the-badge)
![NLP](https://img.shields.io/badge/NLP-Semantic_Search-purple?style=for-the-badge)
![AI](https://img.shields.io/badge/AI-Explainable_AI-gold?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Completed-success?style=for-the-badge)

### Bridging Ancient Clinical Wisdom with Modern Artificial Intelligence

</div>

---

# 📖 Executive Summary

AyurvedaAI is a research-oriented Explainable Semantic Retrieval Engine designed to make the knowledge of the **Charaka Samhita** searchable, explainable, and clinically interpretable using modern Artificial Intelligence, Natural Language Processing, Semantic Search, and Vector Database technologies.

Unlike conventional healthcare chatbots that generate responses using Large Language Models, AyurvedaAI follows a fundamentally different philosophy:

> **It does not invent answers.**
>
> **It retrieves, ranks, aggregates, and explains knowledge directly from classical Ayurvedic sources.**

The system bridges the gap between modern natural-language symptom descriptions and ancient Ayurvedic medical knowledge while preserving transparency, explainability, and source attribution.

---

# 🎯 Problem Statement

The Charaka Samhita is one of the most important classical texts in Ayurveda and contains thousands of Sanskrit verses describing:

* Diseases
* Symptoms
* Dosha imbalances
* Clinical reasoning
* Dietary regulations
* Treatment principles
* Preventive healthcare concepts

However, several challenges exist:

* Ancient knowledge is difficult to search.
* Users describe symptoms in modern language.
* Ayurvedic concepts are represented using Sanskrit terminology.
* Traditional keyword search fails to capture semantic meaning.
* Existing AI systems often provide black-box responses without evidence.

The central research question behind AyurvedaAI was:

> Can modern AI bridge natural-language symptom descriptions with authentic Ayurvedic knowledge while preserving transparency, explainability, and source attribution?

---

# 🇮🇳 Why AyurvedaAI?

India possesses one of the world's richest knowledge systems through Ayurveda.

Despite the depth of this knowledge, access remains challenging because the information is distributed across numerous chapters and Sanskrit verses.

AyurvedaAI was developed to demonstrate how modern AI technologies can be used to preserve, explore, and interact with Indian Knowledge Systems while maintaining academic rigor and transparency.

This project is not intended to replace practitioners.

Instead, it serves as:

* A research platform
* A semantic retrieval system
* A clinical knowledge exploration tool
* A digital bridge between ancient and modern knowledge

---

# ✨ Key Features

## 🔍 Semantic Symptom Retrieval

Converts natural-language symptom descriptions into semantic embeddings and retrieves clinically relevant Ayurvedic evidence.

Example:

```text
fever with burning sensation and excessive thirst
```

Can retrieve concepts related to:

```text
Jwara
Daha
Trishna
Pitta
```

without requiring exact keyword matches.

---

## 📚 Source-Grounded Knowledge Retrieval

Every result includes:

* Sanskrit evidence
* Clinical interpretation
* Source references
* Chapter metadata
* Dosha metadata
* Confidence metrics

No hallucinated outputs.

---

## 🧠 Explainable Disease Prediction

The system aggregates evidence across multiple retrieved passages instead of relying on a single result.

Prediction is based on:

* Semantic similarity
* Symptom overlap
* Disease metadata
* Dosha indicators
* Confidence aggregation

---

## ⚕️ Dosha Analytics Engine

Displays:

* Vata %
* Pitta %
* Kapha %

Additional analytics:

* Dominant Dosha
* Imbalance Pattern
* Evidence Contribution
* Clinical Interpretation

---

## 🔄 Intelligent Fallback Retrieval

When direct information is unavailable, the system retrieves context from:

1. Neighboring verses
2. Same chapter
3. Disease category
4. Dosha category
5. Semantic nearest evidence

This prevents empty sections and improves interpretability.

---

# 🚀 Unique Innovations

### Hybrid Ayurvedic Retrieval Pipeline

AyurvedaAI combines:

* Sentence Transformers
* Semantic Search
* FAISS Vector Retrieval
* Metadata Engineering
* Domain-Aware Reranking
* Dosha Aggregation
* Confidence Scoring

to create a clinically explainable retrieval system.

---

### Explainable AI Architecture

Every output can be traced back to source evidence.

Users can inspect:

* Retrieved verses
* Confidence values
* Clinical reasoning
* Dosha indicators
* Metadata provenance

---

### Top-5 Evidence Aggregation

Instead of trusting a single passage:

```text
Top 25 Retrieval Candidates
          ↓
Domain-Aware Reranking
          ↓
Top 5 Evidence Selection
          ↓
Disease Aggregation
          ↓
Dosha Prediction
          ↓
Explainable Output
```

This improves retrieval robustness and transparency.

---

# 📊 Dataset Overview

## Knowledge Source

**Charaka Samhita**

### Corpus Statistics

| Metric                    |  Value |
| ------------------------- | -----: |
| Clinical Knowledge Chunks |  3,022 |
| Chapter Representations   |    110 |
| Embedding Dimensions      |    384 |
| Retrieval Candidates      | Top 25 |
| Final Evidence Set        |  Top 5 |

---

## Metadata Fields

The dataset contains structured fields including:

```text
source_file
chapter_number
chapter_name
source_verses
sanskrit_devanagari
clinical_summary
patient_friendly_summary
disease_terms
symptoms
dosha
keywords
pathya
apathya
treatment
tattva_vimarsha
vidhi_vimarsha
```

These metadata fields support retrieval, reranking, confidence aggregation, and explainability.

---

# 🏗️ System Architecture

```text
User Query
     │
     ▼
Streamlit Frontend
     │
     ▼
FastAPI Backend
     │
     ▼
MiniLM Embedding Model
     │
     ▼
FAISS Semantic Retrieval
     │
     ▼
Ayurvedic Domain Reranking
     │
     ▼
Top-5 Evidence Selection
     │
     ▼
Disease & Dosha Aggregation
     │
     ▼
Fallback Retrieval Engine
     │
     ▼
Explainable Clinical Response
```

---

# 🔄 Retrieval Workflow

```text
User Symptoms
      │
      ▼
Embedding Generation
      │
      ▼
FAISS Search
      │
      ▼
Top 25 Candidates
      │
      ▼
Domain Reranking
      │
      ▼
Top 5 Evidence
      │
      ▼
Disease Prediction
      │
      ▼
Dosha Analytics
      │
      ▼
Fallback Retrieval
      │
      ▼
Final Response
```

---

# ⚙️ Technology Stack

## Frontend

* Streamlit
* HTML/CSS
* Plotly
* Interactive Dashboards

## Backend

* FastAPI
* Uvicorn
* Pydantic

## AI & NLP

* Sentence Transformers
* MiniLM Embeddings
* Semantic Search
* Explainable AI
* Hybrid Retrieval

## Vector Search

* FAISS
* IndexFlatIP
* Cosine Similarity Search

## Data Processing

* Pandas
* NumPy
* Metadata Engineering

---

# 📈 Performance Evaluation

## Benchmark Results

| Query                                      | Dominant Dosha | Latency |
| ------------------------------------------ | -------------- | ------: |
| Fever with burning thirst and restlessness | Pitta          |    2.9s |
| Severe joint pain and swelling             | Vata           |    3.2s |
| Dry skin with intense itching              | Vata           |    2.9s |
| Excessive urination with fatigue           | Vata           |    2.7s |
| Breathlessness and cough                   | Kapha          |    2.6s |
| Indigestion with bloating                  | Kapha          |    3.3s |
| Insomnia with anxiety                      | Vata           |    3.0s |
| Burning sensation with acidity             | Pitta          |    3.2s |

---

## Optimization Results

| Metric               | Before Optimization | After Optimization |
| -------------------- | ------------------: | -----------------: |
| Total Retrieval Time |            ~142 sec |             ~3 sec |
| Fallback Processing  |          141,700 ms |           2,822 ms |
| Average User Latency |            140+ sec |            1–3 sec |

---

## Performance Optimizations

Implemented:

* LRU Query Cache
* Metadata Cache
* Neighbor Verse Cache
* Disease Category Cache
* Dosha Category Cache
* Semantic Pool Cache
* Query Embedding Reuse
* Fallback Score Cache

---
# 📸 Project Screenshots

---

# 🏠 Home Page

<div align="center">
<img src="screenshots/home.png" width="95%">
</div>

The landing page provides an overview of AyurvedaAI, project vision, retrieval workflow, system statistics, and quick navigation to all major modules.

---

# 🔍 Analyze Symptoms

<div align="center">
<img src="screenshots/analyze.png" width="95%">
</div>

The Analyze Symptoms page accepts natural-language symptom descriptions and performs semantic retrieval over the Charaka Samhita knowledge base to identify the most relevant clinical evidence.

---

# ⚕️ Dosha Analytics Dashboard

<div align="center">
<img src="screenshots/dosha.png" width="95%">
</div>

Displays Vata, Pitta, and Kapha distribution percentages, dominant dosha prediction, imbalance patterns, and aggregated evidence-based dosha interpretation.

---

# 📊 Evaluation Dashboard

<div align="center">
<img src="screenshots/evaluation.png" width="95%">
</div>

Provides performance benchmarks, retrieval latency measurements, confidence analytics, system statistics, and model evaluation metrics.

---

# 🏗️ System Architecture

<div align="center">
<img src="screenshots/architecture.png" width="95%">
</div>

Illustrates the complete end-to-end architecture including the Streamlit frontend, FastAPI backend, embedding model, FAISS retrieval engine, reranking layer, disease aggregation engine, and explainable response generation.

---

# 🔄 Data Pipeline

<div align="center">
<img src="screenshots/datapipeline.png" width="95%">
</div>

Shows how raw Charaka Samhita knowledge is transformed into structured clinical chunks, enriched with metadata, converted into embeddings, indexed using FAISS, and utilized during semantic retrieval.

---


# 🚀 Local Installation

## Clone Repository

```bash
git clone https://github.com/Raman-nag/Ayurveda_AI.git
cd Ayurveda_AI
```

---

## Create Virtual Environment

### Windows

```bash
python -m venv .venv
```

Activate:

```bash
.venv\Scripts\activate
```

### Linux / macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
```

---

## Install Dependencies

```bash
pip install -r requirements.txt
```

---

# ▶️ Running AyurvedaAI

The application consists of:

* FastAPI Backend
* Streamlit Frontend

Both services must run simultaneously.

---

## Terminal 1 — Start Backend

```bash
uvicorn backend.main:app --reload
```

Backend URL:

```text
http://127.0.0.1:8000
```

Swagger Docs:

```text
http://127.0.0.1:8000/docs
```

---

## Terminal 2 — Start Frontend

```bash
streamlit run frontend/app.py
```

Frontend URL:

```text
http://localhost:8501
```

---

# 🧪 Recommended Queries

```text
fever with burning thirst and restlessness

dry skin with intense itching

excessive urination with fatigue

insomnia with anxiety

burning sensation with acidity
```

---

# 📖 Understanding Results

## Disease Prediction

Displays the most probable Ayurvedic disease/topic inferred from the retrieved evidence.

---

## Confidence Score

Represents the strength of evidence supporting the prediction.

---

## Dosha Analytics

Displays:

* Vata %
* Pitta %
* Kapha %

along with imbalance interpretation.

---

## Top-5 Evidence

Displays:

* Sanskrit Evidence
* Clinical Interpretation
* Chapter Information
* Source Metadata

---

## Guidance Section

Provides:

* Treatment Guidance
* Pathya
* Apathya
* Clinical Interpretation

using intelligent fallback retrieval when necessary.

---

# 📁 Project Structure

```text
Ayurveda_AI/
│
├── backend/
│   ├── main.py
│   ├── model_utils.py
│   ├── models_v2/
│
├── frontend/
│   ├── app.py
│   ├── assets/
│
├── screenshots/
│
├── requirements.txt
│
├── runtime.txt
│
└── README.md
```

---

# 🔮 Future Roadmap

* 📱 Mobile Application
* ☁️ Public Cloud Deployment
* 🧠 Knowledge Graph Integration
* 📚 Expanded Charaka Samhita Corpus
* 🌐 Multilingual Search
* ⚡ Production-Scale Retrieval Infrastructure
* 🔬 Advanced Explainable Retrieval Models
* 🏥 Clinical Knowledge Networks


---

# 👨‍💻 Author

## Raman Nag N

**Artificial Intelligence & Machine Learning Engineering Student**
**Siddaganga Institute of Technology**
Tumakuru, Karnataka, India

### Areas of Interest

* Artificial Intelligence and Machine Learning
* Natural Language Processing
* Semantic Search and Information Retrieval 
* Explainable AI and Auto agents
* Retrieval-Augmented Intelligence

---

## ⭐ Support

If you found this project interesting, consider:

⭐ Starring the repository

🍴 Forking the project

📢 Sharing it with others interested in AI and Indian Knowledge Systems

---

### "Bridging Ancient Clinical Wisdom with Modern Artificial Intelligence"
