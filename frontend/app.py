import ast
import html as html_mod
import os
import time
from datetime import datetime
import streamlit.components.v1 as components
import requests
import streamlit as st

try:
    import plotly.graph_objects as go
except Exception:
    go = None


API_URL = os.getenv("AYURVEDA_API_URL", "http://127.0.0.1:8000/analyze")
API_BASE = API_URL.rsplit("/", 1)[0]
NM = "No reliable related guidance found"

PRESETS = [
    "fever with burning thirst and restlessness",
    "severe joint pain and swelling in mornings",
    "excessive urination with sweet taste",
    "dry skin with intense itching",
    "breathlessness and cough with sputum",
    "loss of appetite with heaviness and nausea",
    "insomnia with anxiety and dry mouth",
    "obesity with lethargy and excessive sleep",
]

SUGGESTIONS = [
    "fever with burning sensation and thirst",
    "cough with sputum and breathlessness",
    "joint pain with swelling and morning stiffness",
    "skin itching with dryness and eruptions",
    "excessive urination with sweet taste",
    "constipation with abdominal distension",
    "insomnia with restlessness",
    "burning urination with blood traces",
]


st.set_page_config(
    page_title="AyurvedaAI - Sanskrit Medical Intelligence",
    page_icon="AI",
    layout="wide",
    initial_sidebar_state="collapsed",
)


def init_state() -> None:
    defaults = {
        "query_text": "",
        "pending_query": "",
        "active_query": "",
        "data": None,
        "selected_result": 0,
        "last_query": "",
        "history": [],
        "is_loading": False,
        "last_error": "",
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


init_state()


def apply_pending_query() -> None:
    pending = str(st.session_state.get("pending_query", "")).strip()
    if pending:
        st.session_state["query_text"] = pending
        st.session_state["pending_query"] = ""


apply_pending_query()


def esc(value) -> str:
    return html_mod.escape(str(value)) if value is not None else ""


def safe(value, fallback: str = NM) -> str:
    text = str(value).strip() if value is not None else ""
    if not text or text.lower() in {"nan", "none", "null"}:
        return fallback
    junk_markers = [
        "<div",
        "<span",
        "position:fixed",
        "z-index",
        "font-size:",
        "font-face",
        "background-color",
        "BackToTop",
        "Back to the Top",
    ]
    if any(marker.lower() in text.lower() for marker in junk_markers):
        return fallback
    return text


def is_missing(value) -> bool:
    text = safe(value, "")
    return (
        not text
        or text.lower().startswith("this section is not mentioned")
        or text.lower().startswith("no reliable related guidance found")
    )


def parse_list(value) -> list[str]:
    if is_missing(value):
        return []
    text = str(value).strip()
    try:
        parsed = ast.literal_eval(text)
        if isinstance(parsed, list):
            return [str(item).strip() for item in parsed if str(item).strip()]
    except Exception:
        pass
    for separator in ["\n", ";", "|", "*"]:
        if separator in text:
            return [part.strip(" -") for part in text.split(separator) if part.strip(" -")]
    return [text]


def guidance_empty_message(key: str = "") -> str:
    labels = {
        "treatment": "No reliable related therapeutic insight found.",
        "pathya": "No reliable related dietary guidance found.",
        "apathya": "No reliable related avoidance guidance found.",
        "clinical_interpretation": "No reliable related clinical commentary found.",
        "introduction": "No reliable related chapter introduction found.",
        "tattva_vimarsha": "No reliable related Sanskrit commentary found.",
        "vidhi_vimarsha": "No reliable related clinical commentary found.",
        "abstract": "No reliable related guidance found.",
    }
    return labels.get(key, NM)


def source_empty_message(kind: str = "source") -> str:
    labels = {
        "sanskrit": "No direct Sanskrit source text available.",
        "iast": "No direct IAST source text available.",
        "english": "No direct English translation available.",
        "guidance": "Related semantic guidance shown.",
    }
    return labels.get(kind, "No direct source text available.")


def preview_text(value, limit: int = 130, fallback: str = "") -> str:
    text = safe(value, "")
    if not text:
        return fallback
    compact = " ".join(text.split())
    if len(compact) <= limit:
        return compact
    return compact[:limit].rstrip(" ,.;:-") + "..."


def render_guidance_text(value, key: str = "", as_list: bool = False, limit: int | None = None) -> None:
    if as_list:
        items = parse_list(value)
        if items:
            for item in items[: limit or len(items)]:
                st.markdown(f"- {esc(safe(item, ''))}")
            return
    else:
        text = safe(value, "")
        if text:
            st.markdown(f'<div class="translation">{esc(text)}</div>', unsafe_allow_html=True)
            return
    st.markdown(f'<div class="guidance-note">{esc(guidance_empty_message(key))}</div>', unsafe_allow_html=True)


def confidence_from_score(score) -> int:
    try:
        value = float(score)
    except Exception:
        return 0
    return max(0, min(100, int(round(value * 100))))


def as_percent(value, default: int = 0) -> int:
    try:
        return max(0, min(100, int(round(float(value)))))
    except Exception:
        return default


def api_get(path: str, timeout: int = 12) -> dict:
    response = requests.get(f"{API_BASE}{path}", timeout=timeout)
    response.raise_for_status()
    return response.json()


def api_post(path: str, payload: dict, timeout: int = 30) -> dict:
    response = requests.post(f"{API_BASE}{path}", json=payload, timeout=timeout)
    response.raise_for_status()
    return response.json()


def show_api_error(context: str, exc: Exception) -> None:
    if isinstance(exc, requests.exceptions.ConnectionError):
        message = "FastAPI backend is not reachable. Start the backend on port 8000."
    elif isinstance(exc, requests.exceptions.Timeout):
        message = "The backend request timed out. Try a shorter query or restart the backend."
    elif isinstance(exc, requests.exceptions.HTTPError):
        status = exc.response.status_code if exc.response is not None else "unknown"
        message = f"Backend returned HTTP {status}."
    else:
        message = str(exc)
    st.session_state.last_error = f"{context}: {message}"
    st.error(st.session_state.last_error)


def push_history(query: str, response: dict) -> None:
    top = response.get("results", [{}])[0] if response.get("results") else {}
    entry = {
        "time": datetime.now().strftime("%H:%M"),
        "query": query,
        "dosha": response.get("dosha", "Not clear"),
        "top_result": top.get("disease", "No result"),
        "score": top.get("score", 0),
    }
    st.session_state.history = [entry, *st.session_state.history[:9]]


def analyze(query: str) -> None:
    query = query.strip()
    if not query:
        st.warning("Enter symptoms or a research question first.")
        return

    st.session_state.is_loading = True
    st.session_state.last_error = ""
    try:
        started = time.perf_counter()
        data = api_post("/analyze", {"query": query}, timeout=80)
        latency_ms = int((time.perf_counter() - started) * 1000)
    except Exception as exc:
        st.session_state.is_loading = False
        show_api_error("Analysis failed", exc)
        return

    if data.get("error"):
        st.session_state.is_loading = False
        st.error(data["error"])
        return

    st.session_state.data = data
    st.session_state.data["latency_ms"] = data.get("meta", {}).get("latency_ms", latency_ms)
    st.session_state.active_query = query
    st.session_state.last_query = query
    st.session_state.selected_result = 0
    st.session_state.is_loading = False
    push_history(query, data)


@st.cache_data(ttl=60)
def fetch_stats() -> dict:
    return api_get("/stats", timeout=12)


@st.cache_data(ttl=30)
def fetch_verses(search: str, disease: str, dosha: str, chapter: str, limit: int) -> dict:
    return api_post(
        "/explore",
        {
            "search": search,
            "disease": disease,
            "dosha": dosha,
            "chapter": chapter,
            "limit": limit,
        },
        timeout=20,
    )


def set_query(value: str) -> None:
    st.session_state.pending_query = value


st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Cinzel:wght@400;500;600;700&family=Inter:wght@400;500;600;700;800&family=Noto+Serif+Devanagari:wght@400;600;700&display=swap');

:root {
  --bg: #070604;
  --panel: rgba(19, 16, 10, 0.84);
  --panel-2: rgba(29, 23, 13, 0.74);
  --gold: #d6ad55;
  --gold-2: #f0d997;
  --muted: #9b8252;
  --line: rgba(214, 173, 85, 0.18);
  --green: #70c087;
  --blue: #71b7ff;
  --red: #d37a68;
  --text: #f3e7cb;
}

* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
body, .stApp {
  background:
    radial-gradient(circle at 15% 8%, rgba(214, 173, 85, 0.16), transparent 32rem),
    radial-gradient(circle at 88% 18%, rgba(113, 183, 255, 0.10), transparent 28rem),
    linear-gradient(180deg, #070604 0%, #0d0b08 44%, #070604 100%) !important;
  color: var(--text) !important;
  font-family: Inter, system-ui, sans-serif !important;
}

#MainMenu, header[data-testid="stHeader"], footer, [data-testid="stToolbar"],
.stDeployButton, section[data-testid="stSidebar"], [data-testid="stStatusWidget"] {
  display: none !important;
}

.main .block-container {
  max-width: 1480px !important;
  padding: 1.1rem 3.2rem 3rem !important;
}

button, input, textarea { font-family: Inter, system-ui, sans-serif !important; }
a { color: var(--gold-2); text-decoration: none; }

.shell {
  position: relative;
  overflow: hidden;
}

.aurora {
  position: fixed;
  inset: 0;
  pointer-events: none;
  z-index: 0;
}
.aurora:before {
  content: "चरक  सुश्रुत  दोष  धातु  अग्नि  ओजस्  आयुर्वेद";
  position: absolute;
  top: 7vh;
  left: -10vw;
  width: 120vw;
  color: rgba(240, 217, 151, 0.035);
  font-family: "Noto Serif Devanagari", serif;
  font-size: clamp(4rem, 11vw, 11rem);
  white-space: nowrap;
  animation: drift 34s linear infinite;
}
@keyframes drift {
  from { transform: translateX(0); }
  to { transform: translateX(-22vw); }
}

.nav {
  position: sticky;
  top: 0;
  z-index: 20;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  padding: 0.9rem 1.1rem;
  margin: -0.4rem 0 1rem;
  border: 1px solid var(--line);
  border-radius: 16px;
  background: rgba(8, 7, 5, 0.82);
  backdrop-filter: blur(18px);
  box-shadow: 0 18px 70px rgba(0,0,0,0.32);
}
.brand {
  display: flex;
  align-items: center;
  gap: 0.8rem;
}
.brand-mark {
  width: 42px;
  height: 42px;
  border-radius: 13px;
  display: grid;
  place-items: center;
  background: linear-gradient(135deg, #f3d98c, #9b6b22);
  color: #090704;
  font-family: "Noto Serif Devanagari", serif;
  font-weight: 700;
  box-shadow: 0 0 32px rgba(214,173,85,0.22);
}
.brand-title {
  font-family: Cinzel, serif;
  font-weight: 700;
  letter-spacing: 0.04em;
  color: var(--gold-2);
}
.brand-sub {
  color: var(--muted);
  font-size: 0.74rem;
  margin-top: 0.1rem;
}
.nav-pill {
  border: 1px solid rgba(214,173,85,0.26);
  border-radius: 999px;
  padding: 0.42rem 0.75rem;
  color: var(--gold);
  background: rgba(214,173,85,0.07);
  font-size: 0.78rem;
  white-space: nowrap;
}

.hero {
  min-height: 76vh;
  display: grid;
  grid-template-columns: minmax(0, 1.1fr) minmax(360px, 0.9fr);
  align-items: center;
  gap: 2rem;
  padding: 4.2rem 0 3rem;
}
.eyebrow {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  border: 1px solid rgba(214,173,85,0.24);
  border-radius: 999px;
  padding: 0.42rem 0.78rem;
  background: rgba(214,173,85,0.07);
  color: var(--gold);
  font-size: 0.75rem;
  text-transform: uppercase;
  letter-spacing: 0.16em;
}
.hero h1 {
  margin: 1.35rem 0 1rem;
  font-family: Cinzel, serif;
  font-size: clamp(3.2rem, 7vw, 7.3rem);
  line-height: 0.93;
  letter-spacing: 0;
  color: var(--text);
}
.hero h1 span {
  color: transparent;
  background: linear-gradient(120deg, #fff5ca, #d6ad55 42%, #7ab7ff);
  -webkit-background-clip: text;
  background-clip: text;
}
.lead {
  color: #c8b58b;
  font-size: clamp(1rem, 1.3vw, 1.2rem);
  line-height: 1.8;
  max-width: 760px;
}
.hero-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.8rem;
  margin-top: 1.8rem;
}
.cta {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-height: 44px;
  border-radius: 999px;
  padding: 0.75rem 1.05rem;
  font-weight: 800;
  letter-spacing: 0.02em;
}
.cta.primary {
  background: linear-gradient(135deg, #f1d37e, #b98028);
  color: #0c0905;
  box-shadow: 0 18px 56px rgba(214,173,85,0.2);
}
.cta.secondary {
  border: 1px solid rgba(214,173,85,0.28);
  color: var(--gold-2);
  background: rgba(214,173,85,0.06);
}


  position: relative;
  min-height: 460px;
  border: 1px solid rgba(214,173,85,0.24);
  border-radius: 28px;
  background:
    linear-gradient(145deg, rgba(240,217,151,0.10), rgba(113,183,255,0.05)),
    rgba(13, 11, 8, 0.80);
  overflow: hidden;
  box-shadow: inset 0 1px 0 rgba(255,255,255,0.08), 0 26px 90px rgba(0,0,0,0.38);
}

@keyframes pulse {
  0%, 100% { transform: scale(0.94); opacity: 0.7; }
  50% { transform: scale(1.04); opacity: 1; }
}
.orbital-card {
  position: relative;
  min-height: 460px;
  border: 1px solid rgba(214,173,85,0.24);
  border-radius: 28px;
  background:
    linear-gradient(145deg, rgba(240,217,151,0.10), rgba(113,183,255,0.05)),
    rgba(13, 11, 8, 0.80);
  overflow: hidden;
  box-shadow: inset 0 1px 0 rgba(255,255,255,0.08), 0 26px 90px rgba(0,0,0,0.38);
}
.orbital-card:before {
  content: "";
  position: absolute;
  width: 320px;
  height: 320px;
  border-radius: 50%;
  border: 1px solid rgba(214,173,85,0.20);
  top: 70px;
  left: calc(50% - 160px);
  animation: pulse 4s ease-in-out infinite;
}
.orbital-card:after {
  content: "AI";
  position: absolute;
  inset: 0;
  display: grid;
  place-items: center;
  color: rgba(240,217,151,0.16);
  font-family: Cinzel, serif;
  font-size: 12rem;
}
@keyframes pulse {
  0%, 100% { transform: scale(0.94); opacity: 0.7; }
  50% { transform: scale(1.04); opacity: 1; }
}
.orbital-inner {
  position: absolute;
  inset: auto 1.3rem 1.3rem;
  z-index: 2;
}

.grid-3, .grid-4, .grid-2 {
  display: grid;
  gap: 1rem;
}

.grid-4 { grid-template-columns: repeat(4, minmax(0, 1fr)); }
.grid-3 { grid-template-columns: repeat(3, minmax(0, 1fr)); }
.grid-2 { grid-template-columns: repeat(2, minmax(0, 1fr)); }

.section {
  margin: 2.5rem 0;
  padding: 1.4rem 0;
}
.section-title {
  font-family: Cinzel, serif;
  font-size: clamp(1.8rem, 3vw, 3.2rem);
  margin: 0 0 0.7rem;
  color: var(--gold-2);
}
.section-copy {
  color: #bda87b;
  max-width: 920px;
  line-height: 1.75;
}
.card {
  border: 1px solid var(--line);
  border-radius: 18px;
  padding: 1.15rem;
  background: linear-gradient(145deg, rgba(255,255,255,0.045), rgba(214,173,85,0.035));
  box-shadow: 0 18px 60px rgba(0,0,0,0.22);
  transition: transform 180ms ease, border-color 180ms ease, background 180ms ease;
}
.card:hover {
  transform: translateY(-3px);
  border-color: rgba(240,217,151,0.38);
  background: linear-gradient(145deg, rgba(255,255,255,0.065), rgba(214,173,85,0.055));
}
.card h3 {
  margin: 0 0 0.45rem;
  color: var(--gold-2);
  font-size: 1.02rem;
}
.card p, .muted {
  color: #a99364;
  line-height: 1.65;
  margin: 0;
}
.stat {
  text-align: left;
  min-height: 122px;
}
.stat-num {
  font-family: Cinzel, serif;
  color: var(--gold-2);
  font-size: clamp(2rem, 3vw, 3.2rem);
  line-height: 1;
}
.stat-label {
  color: var(--muted);
  text-transform: uppercase;
  letter-spacing: 0.12em;
  font-size: 0.74rem;
  margin-top: 0.5rem;
}
.workflow {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 0.8rem;
}
.step {
  position: relative;
  min-height: 140px;
}
.step-num {
  color: var(--blue);
  font-size: 0.78rem;
  font-weight: 800;
  letter-spacing: 0.14em;
  margin-bottom: 0.6rem;
}

.stTabs [data-baseweb="tab-list"] {
  gap: 0.4rem !important;
  border-bottom: 1px solid rgba(214,173,85,0.12) !important;
  flex-wrap: wrap !important;
}
.stTabs [data-baseweb="tab"] {
  border: 1px solid rgba(214,173,85,0.15) !important;
  border-radius: 999px !important;
  padding: 0.5rem 0.85rem !important;
  background: rgba(214,173,85,0.045) !important;
  color: #bfa76f !important;
}
.stTabs [aria-selected="true"] {
  background: rgba(214,173,85,0.18) !important;
  color: var(--gold-2) !important;
  border-color: rgba(214,173,85,0.42) !important;
}
.stTabs [data-baseweb="tab-highlight"] {
  background: linear-gradient(90deg, transparent, var(--gold), transparent) !important;
  height: 2px !important;
}
.stTabs [data-baseweb="tab-border"] {
  background-color: rgba(214,173,85,0.14) !important;
}

.stTextArea textarea, .stTextInput input, .stSelectbox div[data-baseweb="select"] > div {
  background: rgba(8,7,5,0.76) !important;
  color: var(--text) !important;
  border: 1px solid rgba(214,173,85,0.24) !important;
  border-radius: 14px !important;
}
.stButton > button {
  border-radius: 999px !important;
  border: 1px solid rgba(214,173,85,0.28) !important;
  background: rgba(214,173,85,0.07) !important;
  color: var(--gold-2) !important;
  font-weight: 800 !important;
  transition: all 170ms ease !important;
}
.stButton > button:hover {
  border-color: rgba(240,217,151,0.52) !important;
  background: rgba(214,173,85,0.14) !important;
  transform: translateY(-1px);
}
.primary-button .stButton > button {
  background: linear-gradient(135deg, #f1d37e, #a96f20) !important;
  color: #0a0704 !important;
  border: none !important;
}

.result-shell {
  border: 1px solid rgba(214,173,85,0.18);
  border-radius: 24px;
  background: rgba(12, 10, 7, 0.76);
  padding: 1rem;
}
.result-row {
  display: grid;
  grid-template-columns: 340px minmax(0, 1fr);
  gap: 1rem;
}
.result-list {
  display: grid;
  gap: 0.7rem;
}
.verse-card {
  border: 1px solid rgba(214,173,85,0.15);
  border-radius: 16px;
  padding: 0.9rem;
  background: rgba(214,173,85,0.045);
}
.verse-card.active {
  border-color: rgba(240,217,151,0.42);
  background: rgba(214,173,85,0.12);
}
.verse-id {
  color: var(--gold);
  font-weight: 800;
  font-size: 0.82rem;
}
.verse-title {
  color: var(--text);
  font-weight: 800;
  margin: 0.35rem 0;
}
.verse-preview {
  color: #bca875;
  line-height: 1.55;
  font-size: 0.86rem;
  margin: 0.45rem 0 0;
}
.verse-preview.sanskrit-mini {
  font-family: "Noto Serif Devanagari", serif;
  color: #ebd79e;
  font-size: 0.98rem;
}
.evidence-panel {
  border: 1px solid rgba(214,173,85,0.18);
  border-radius: 18px;
  padding: 1rem;
  background: rgba(255,255,255,0.025);
}
.iast-text {
  color: #f0dca8;
  font-family: Georgia, "Times New Roman", serif;
  font-size: 1.16rem;
  line-height: 1.9;
}
.metadata-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0.75rem;
}
.metadata-item {
  border: 1px solid rgba(214,173,85,0.14);
  border-radius: 12px;
  padding: 0.8rem;
  background: rgba(214,173,85,0.04);
}
.metadata-item strong {
  display: block;
  color: var(--gold-2);
  font-size: 0.78rem;
  text-transform: uppercase;
  letter-spacing: 0.09em;
  margin-bottom: 0.35rem;
}
.scorebar {
  width: 100%;
  height: 9px;
  border-radius: 999px;
  background: rgba(255,255,255,0.08);
  overflow: hidden;
  margin-top: 0.7rem;
}
.scorebar > span {
  display: block;
  height: 100%;
  border-radius: 999px;
  background: linear-gradient(90deg, #71b7ff, #f0d997);
}
.sanskrit {
  font-family: "Noto Serif Devanagari", serif;
  font-size: clamp(1.4rem, 2.2vw, 2.1rem);
  line-height: 1.85;
  color: #fff2c8;
}
.translation {
  color: #d8c49a;
  line-height: 1.82;
  font-size: 1.03rem;
}
.badge-row {
  display: flex;
  gap: 0.45rem;
  flex-wrap: wrap;
  margin: 0.8rem 0;
}
.badge {
  border: 1px solid rgba(214,173,85,0.20);
  border-radius: 999px;
  padding: 0.28rem 0.55rem;
  background: rgba(214,173,85,0.06);
  color: #c9ae70;
  font-size: 0.76rem;
}
.badge.exact {
  border-color: rgba(112,192,135,0.32);
  color: #a5deb2;
  background: rgba(112,192,135,0.07);
}
.badge.related {
  border-color: rgba(113,183,255,0.32);
  color: #afd8ff;
  background: rgba(113,183,255,0.07);
}
.guidance-note {
  border-left: 3px solid rgba(113,183,255,0.56);
  padding: 0.55rem 0.75rem;
  margin: 0.55rem 0 0.8rem;
  background: rgba(113,183,255,0.055);
  color: #a9c6df;
  line-height: 1.45;
  font-size: 0.82rem;
}
.prediction-grid {
  display: grid;
  grid-template-columns: minmax(280px, 0.9fr) minmax(0, 1.1fr);
  gap: 1rem;
  margin: 1rem 0;
}
.diagnosis-card {
  border: 1px solid rgba(240,217,151,0.28);
  border-radius: 18px;
  padding: 1.15rem;
  background: linear-gradient(145deg, rgba(214,173,85,0.12), rgba(113,183,255,0.055));
}
.diagnosis-name {
  font-family: Cinzel, serif;
  color: #fff0bf;
  font-size: clamp(2rem, 4vw, 3.8rem);
  line-height: 1;
  margin: 0.25rem 0;
}
.confidence-meter {
  width: 100%;
  height: 14px;
  border-radius: 999px;
  background: rgba(255,255,255,0.09);
  overflow: hidden;
  margin: 0.8rem 0 0.4rem;
}
.confidence-meter > span {
  display: block;
  height: 100%;
  border-radius: 999px;
  background: linear-gradient(90deg, #70c087, #f0d997, #d37a68);
  animation: fillBar 900ms ease both;
}
@keyframes fillBar {
  from { width: 0; }
}
.dosha-dashboard {
  border: 1px solid rgba(113,183,255,0.18);
  border-radius: 18px;
  padding: 1rem;
  background: rgba(8, 7, 5, 0.48);
}
.dosha-row {
  display: grid;
  grid-template-columns: 72px minmax(0, 1fr) 48px;
  gap: 0.7rem;
  align-items: center;
  margin: 0.72rem 0;
}
.dosha-track {
  height: 12px;
  border-radius: 999px;
  background: rgba(255,255,255,0.08);
  overflow: hidden;
}
.dosha-fill {
  height: 100%;
  border-radius: 999px;
  animation: fillBar 900ms ease both;
}
.dosha-fill.vata { background: linear-gradient(90deg, #71b7ff, #c8e7ff); }
.dosha-fill.pitta { background: linear-gradient(90deg, #d37a68, #ffd39b); }
.dosha-fill.kapha { background: linear-gradient(90deg, #70c087, #d8f5c7); }
.radial-row {
  display: flex;
  gap: 0.8rem;
  flex-wrap: wrap;
  margin-top: 0.8rem;
}
.radial {
  --value: 0;
  --color: #f0d997;
  width: 92px;
  height: 92px;
  border-radius: 50%;
  display: grid;
  place-items: center;
  background: conic-gradient(var(--color) calc(var(--value) * 1%), rgba(255,255,255,0.08) 0);
  position: relative;
}
.radial:before {
  content: "";
  position: absolute;
  inset: 9px;
  border-radius: 50%;
  background: #0b0906;
}
.radial span {
  position: relative;
  z-index: 1;
  color: var(--text);
  font-weight: 800;
}
.dominant {
  box-shadow: 0 0 0 2px rgba(240,217,151,0.42), 0 0 28px rgba(240,217,151,0.12);
}
.metric-strip {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 0.85rem;
  margin: 1rem 0;
}
.metric-card {
  border: 1px solid rgba(214,173,85,0.16);
  border-radius: 16px;
  padding: 1rem;
  background: rgba(255,255,255,0.045);
}
.metric-card strong {
  display: block;
  color: var(--gold-2);
  font-size: clamp(1.5rem, 2.5vw, 2.45rem);
  line-height: 1;
}
.metric-card span {
  color: var(--muted);
  font-size: 0.78rem;
  text-transform: uppercase;
  letter-spacing: 0.08em;
}
.insight-panel {
  border: 1px solid rgba(214,173,85,0.18);
  border-radius: 22px;
  padding: 1.25rem;
  margin: 1rem 0;
  background:
    linear-gradient(135deg, rgba(214,173,85,0.075), rgba(113,183,255,0.035)),
    rgba(8,7,5,0.60);
}
.flow-line {
  display: grid;
  grid-template-columns: repeat(6, minmax(0, 1fr));
  gap: 0.7rem;
  margin: 1rem 0;
}
.flow-node {
  position: relative;
  min-height: 112px;
  border: 1px solid rgba(214,173,85,0.18);
  border-radius: 16px;
  padding: 0.9rem;
  background: rgba(255,255,255,0.04);
  overflow: hidden;
}
.flow-node:after {
  content: "";
  position: absolute;
  right: -22px;
  top: 50%;
  width: 42px;
  height: 1px;
  background: linear-gradient(90deg, rgba(240,217,151,0.45), transparent);
}
.flow-node:last-child:after { display: none; }
.flow-node strong {
  display: block;
  color: var(--gold-2);
  margin-bottom: 0.35rem;
}
.flow-node span {
  color: #aa9568;
  font-size: 0.88rem;
  line-height: 1.48;
}
.mini-label {
  display: inline-block;
  color: var(--blue);
  font-size: 0.72rem;
  font-weight: 800;
  letter-spacing: 0.13em;
  text-transform: uppercase;
  margin-bottom: 0.35rem;
}
.anatomy {
  display: grid;
  grid-template-columns: 1fr 1.1fr;
  gap: 1rem;
  align-items: stretch;
}
.anatomy-map {
  border: 1px solid rgba(113,183,255,0.18);
  border-radius: 18px;
  padding: 1rem;
  background: rgba(113,183,255,0.045);
}
.timeline {
  display: grid;
  gap: 0.75rem;
  margin: 1rem 0;
}
.timeline-item {
  display: grid;
  grid-template-columns: 96px minmax(0, 1fr);
  gap: 0.85rem;
  align-items: start;
  border-left: 2px solid rgba(240,217,151,0.28);
  padding-left: 0.9rem;
}
.timeline-item strong {
  color: var(--gold-2);
}
.timeline-item p {
  color: #ad9768;
  margin: 0;
  line-height: 1.55;
}
.trust-strip {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 0.7rem;
  margin: 1rem 0;
}
.trust-item {
  border: 1px solid rgba(112,192,135,0.18);
  border-radius: 14px;
  padding: 0.85rem;
  background: rgba(112,192,135,0.045);
}
.trust-item strong {
  display: block;
  color: #bce7c4;
  margin-bottom: 0.25rem;
}
.trust-item span {
  color: #99bca2;
  font-size: 0.85rem;
  line-height: 1.45;
}
.explorer-layout {
  display: grid;
  grid-template-columns: minmax(280px, 0.34fr) minmax(0, 0.66fr);
  gap: 1rem;
}
.filter-panel {
  position: sticky;
  top: 92px;
  align-self: start;
  border: 1px solid rgba(214,173,85,0.18);
  border-radius: 18px;
  padding: 1rem;
  background: rgba(8,7,5,0.62);
  backdrop-filter: blur(18px);
}
.verse-detail-card {
  border: 1px solid rgba(113,183,255,0.18);
  border-radius: 18px;
  padding: 1rem;
  background: linear-gradient(145deg, rgba(113,183,255,0.06), rgba(214,173,85,0.045));
}
.soft-divider {
  height: 1px;
  background: linear-gradient(90deg, transparent, rgba(214,173,85,0.24), transparent);
  margin: 1rem 0;
}
.skeleton {
  position: relative;
  overflow: hidden;
  min-height: 108px;
}
.skeleton:after {
  content: "";
  position: absolute;
  inset: 0;
  transform: translateX(-100%);
  background: linear-gradient(90deg, transparent, rgba(255,255,255,0.08), transparent);
  animation: shimmer 1.2s infinite;
}
@keyframes shimmer {
  100% { transform: translateX(100%); }
}
.dosha-pill {
  border-radius: 18px;
  padding: 1rem;
  min-height: 138px;
}
.dosha-pill.vata { border: 1px solid rgba(113,183,255,0.34); background: rgba(113,183,255,0.06); }
.dosha-pill.pitta { border: 1px solid rgba(214,122,104,0.34); background: rgba(214,122,104,0.06); }
.dosha-pill.kapha { border: 1px solid rgba(112,192,135,0.34); background: rgba(112,192,135,0.06); }
.footer {
  margin-top: 3rem;
  border-top: 1px solid rgba(214,173,85,0.16);
  padding: 1.3rem 0;
  color: #8e7a52;
  font-size: 0.9rem;
}

@media (max-width: 1100px) {
  .hero, .result-row, .prediction-grid, .explorer-layout, .anatomy { grid-template-columns: 1fr; }
  .grid-4, .grid-3, .grid-2, .workflow, .metric-strip, .flow-line, .trust-strip { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .filter-panel { position: relative; top: auto; }
}
@media (max-width: 720px) {
  .main .block-container { padding: 0.8rem 1rem 2rem !important; }
  .nav { align-items: flex-start; flex-direction: column; }
  .grid-4, .grid-3, .grid-2, .workflow, .metric-strip, .flow-line, .trust-strip { grid-template-columns: 1fr; }
  .timeline-item { grid-template-columns: 1fr; }
  .hero { padding-top: 2rem; min-height: auto; }
}

</style>
<div class="aurora"></div>
""",
    unsafe_allow_html=True,
)


def nav() -> None:
    st.markdown(
        """
<div class="nav">
  <div class="brand">
    <div class="brand-mark">आ</div>
    <div>
      <div class="brand-title">AyurvedaAI</div>
      <div class="brand-sub">Charaka Samhita semantic retrieval engine</div>
    </div>
  </div>
  <div class="nav-pill">FastAPI + FAISS + SentenceTransformers</div>
</div>
""",
        unsafe_allow_html=True,
    )


def card(title: str, body: str) -> None:
    st.markdown(
        f"""
<div class="card">
  <h3>{esc(title)}</h3>
  <p>{esc(body)}</p>
</div>
""",
        unsafe_allow_html=True,
    )


def metric_card(value, label: str) -> str:
    return f'<div class="metric-card"><strong>{esc(value)}</strong><span>{esc(label)}</span></div>'


def render_loading_skeleton() -> None:
    st.markdown(
        """
<div class="prediction-grid">
  <div class="diagnosis-card skeleton"><div class="stat-label">Preparing prediction</div></div>
  <div class="dosha-dashboard skeleton"><h3>Reading retrieved evidence</h3></div>
</div>
<div class="grid-3">
  <div class="card skeleton"></div>
  <div class="card skeleton"></div>
  <div class="card skeleton"></div>
</div>
""",
        unsafe_allow_html=True,
    )


def section_header(title: str, body: str = "") -> None:
    st.markdown(
        f"""
<div class="section">
  <h2 class="section-title">{esc(title)}</h2>
  <p class="section-copy">{esc(body)}</p>
</div>
""",
        unsafe_allow_html=True,
    )

def render_home() -> None:
    st.markdown(
        """
<section class="hero" id="home">
  <div>
    <div class="eyebrow">Sanskrit medical intelligence</div>
    <h1>Ancient clinical wisdom, <span>modern AI retrieval.</span></h1>
    <p class="lead">
      AyurvedaAI maps natural-language symptoms to relevant Charaka Samhita passages,
      extracts clinical context, and presents dosha-oriented explanations through  a 
      research-grade semantic search interface.
    </p>
    <div class="hero-actions">
      <a class="cta primary" href="#analyze">Analyze symptoms</a>
      <a class="cta secondary" href="#methodology">View methodology</a>
    </div>
  </div>
  <div class="orbital-card">
    <div class="orbital-inner">
      <div class="card">
        <h3>Live retrieval stack</h3>
        <p>Original query embedding, FAISS top-k search, Ayurvedic reranking, and structured verse rendering.</p>
      </div>
    </div>
  </div>
</section>
""",
        unsafe_allow_html=True,
    )

    cols = st.columns(4)
    stats = [
        ("3,022", "Clinical chunks indexed"),
        ("384", "Embedding dimensions"),
        ("Top 5", "Returned evidence passages"),
        ("39", "V2 metadata fields"),
    ]
    for col, (num, label) in zip(cols, stats):
        with col:
            st.markdown(
                f'<div class="card stat"><div class="stat-num">{num}</div><div class="stat-label">{label}</div></div>',
                unsafe_allow_html=True,
            )

    section_header(
        "What is AyurvedaAI?",
        "A focused AI retrieval system for Ayurvedic clinical study. It does not replace a practitioner; it helps students, researchers, and clinicians navigate source-linked passages quickly.",
    )
    c1, c2, c3 = st.columns(3)
    with c1:
        card("Semantic retrieval", "Natural symptom language is embedded and matched against curated Ayurveda clinical chunks.")
    with c2:
        card("Ayurvedic reranking", "Domain terms such as jwara, trishna, daha, kushtha, and prameha help refine result order.")
    with c3:
        card("Evidence-first UI", "Every output is tied back to a passage, chapter, Sanskrit text, and explanatory metadata when available.")

    section_header("How it works", "The system keeps retrieval transparent so the result feels inspectable, not magical.")
    st.markdown(
        """
<div class="workflow">
  <div class="card step"><div class="step-num">01 INPUT</div><h3>Symptoms</h3><p>User enters free-form symptoms or a research question.</p></div>
  <div class="card step"><div class="step-num">02 EMBED</div><h3>Query vector</h3><p>The original query is encoded using MiniLM embeddings.</p></div>
  <div class="card step"><div class="step-num">03 SEARCH</div><h3>FAISS</h3><p>Nearest clinical chunks are retrieved from the local vector index.</p></div>
  <div class="card step"><div class="step-num">04 RERANK</div><h3>Hybrid score</h3><p>Semantic similarity is refined with Ayurvedic domain signals.</p></div>
  <div class="card step"><div class="step-num">05 PRESENT</div><h3>Verse evidence</h3><p>The top passages render with dosha, context, treatment, and diet fields.</p></div>
</div>
""",
        unsafe_allow_html=True,
    )

    section_header("Quick symptom demo")
    cols = st.columns(4)
    for idx, preset in enumerate(PRESETS[:4]):
        with cols[idx]:
            if st.button(preset, key=f"home_preset_{idx}", use_container_width=True):
                set_query(preset)
                st.toast("Preset loaded. Open Analyze Symptoms to run it.")
                st.rerun()  


def render_analyze() -> None:
    st.markdown('<div id="analyze"></div>', unsafe_allow_html=True)
    section_header(
        "Analyze Symptoms",
        "Run the working AI pipeline: original-query semantic search, FAISS retrieval, Ayurvedic reranking, dosha inference, and source-linked verse rendering.",
    )

    left, right = st.columns([0.62, 0.38], gap="large")
    with left:
        st.text_area(
            "Advanced symptom input",
            key="query_text",
            height=150,
            placeholder="Example: fever with burning sensation, morbid thirst, delirium, and restlessness",
        )
        st.caption("Tip: include sensation, location, severity, duration, associated symptoms, and appetite/sleep changes.")
        b1, b2 = st.columns([0.35, 0.65])
        with b1:
            st.markdown('<div class="primary-button">', unsafe_allow_html=True)
            if st.button("Run analysis", use_container_width=True):
                analyze(st.session_state.query_text)
            st.markdown("</div>", unsafe_allow_html=True)
        with b2:
            suggestion = st.selectbox("Autocomplete suggestions", SUGGESTIONS, label_visibility="collapsed")
            if st.button("Use selected suggestion", use_container_width=True):
                set_query(suggestion)
                st.rerun()

    with right:
        st.markdown(
            """
<div class="card">
  <h3>Inference pipeline</h3>
  <p>Original user query is embedded directly. Synonym expansion only supports reranking, protecting retrieval from over-broad expansion.</p>
  <div class="badge-row">
    <span class="badge">MiniLM</span><span class="badge">FAISS IP</span><span class="badge">Top-25 candidates</span><span class="badge">Top-5 results</span>
  </div>
</div>
""",
            unsafe_allow_html=True,
        )

    st.markdown('<div class="badge-row">', unsafe_allow_html=True)
    chip_cols = st.columns(4)
    for idx, preset in enumerate(PRESETS):
        with chip_cols[idx % 4]:
            if st.button(preset, key=f"preset_{idx}", use_container_width=True):
                set_query(preset)
                st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)

    if st.session_state.is_loading:
        render_loading_skeleton()

    render_results()


def render_results() -> None:
    data = st.session_state.data
    if not data:
        if st.session_state.last_error:
            st.info("Resolve the backend issue above, then run the analysis again.")
        st.markdown(
            """
<div class="card">
  <h3>No analysis yet</h3>
  <p>Enter symptoms above and run the AI pipeline. Results will appear here with confidence bars, source details, Sanskrit text, and clinical sections.</p>
</div>
""",
            unsafe_allow_html=True,
        )
        return

    results = data.get("results", [])
    if not results:
        st.warning("No results returned.")
        return

    render_prediction_dashboard(data)

    selected = min(st.session_state.selected_result, len(results) - 1)
    st.session_state.selected_result = selected
    active = results[selected]
    confidence = confidence_from_score(active.get("score", 0))

    st.markdown(
        f"""
<div class="result-shell">
  <div class="grid-3">
    <div class="card"><h3>Predicted dosha</h3><div class="stat-num">{esc(data.get("dosha", "Not clear"))}</div><p>Majority signal from retrieved evidence.</p></div>
    <div class="card"><h3>Top result confidence</h3><div class="stat-num">{confidence}%</div><div class="scorebar"><span style="width:{confidence}%"></span></div></div>
    <div class="card"><h3>Evidence set</h3><div class="stat-num">{len(results)}</div><p>Ranked passages returned from the backend.</p></div>
  </div>
</div>
""",
        unsafe_allow_html=True,
    )

    st.markdown('<div class="result-row">', unsafe_allow_html=True)
    list_col, detail_col = st.columns([0.32, 0.68], gap="large")
    with list_col:
        st.markdown("#### Retrieved evidence")
        for idx, result in enumerate(results):
            score = confidence_from_score(result.get("score", 0))
            active_class = "active" if idx == selected else ""
            sanskrit_preview = preview_text(result.get("sanskrit"), 90, source_empty_message("sanskrit"))
            english_preview = preview_text(
                result.get("full_english_translation") or result.get("english_translation") or result.get("meaning"),
                118,
                source_empty_message("english"),
            )
            dosha_tag = safe(result.get("dosha"), "Dosha not tagged")
            topic_tag = preview_text(result.get("topic_heading") or result.get("disease"), 44, "Topic not tagged")
            st.markdown(
                f"""
<div class="verse-card {active_class}">
  <div class="badge-row">
    <span class="badge exact">Rank {idx + 1}</span>
    <span class="badge">{esc(dosha_tag)}</span>
  </div>
  <div class="verse-id">{esc(result.get("verse_id", "Verse"))}</div>
  <div class="verse-title">{esc(result.get("disease", "Untitled"))}</div>
  <p class="verse-preview sanskrit-mini">{esc(sanskrit_preview)}</p>
  <p class="verse-preview">{esc(english_preview)}</p>
  <div class="badge-row"><span class="badge related">{esc(topic_tag)}</span></div>
  <div class="scorebar"><span style="width:{score}%"></span></div>
</div>
""",
                unsafe_allow_html=True,
            )
            if st.button(f"Open Result {idx + 1}", key=f"open_result_{idx}", use_container_width=True):
                st.session_state.selected_result = idx
                st.rerun()

    with detail_col:
        render_result_detail(active)
    st.markdown("</div>", unsafe_allow_html=True)


def render_prediction_dashboard(data: dict) -> None:
    prediction = data.get("disease_prediction") or {}
    dosha = data.get("dosha_analysis") or {}
    percentages = dosha.get("percentages") or prediction.get("dosha_percentages") or {}
    vata = as_percent(percentages.get("vata", 0))
    pitta = as_percent(percentages.get("pitta", 0))
    kapha = as_percent(percentages.get("kapha", 0))
    dominant = safe(dosha.get("dominant") or prediction.get("dominant_dosha"), "Not clear")
    confidence = as_percent(prediction.get("confidence", 0))
    disease = safe(prediction.get("disease"), "Not clear")
    imbalance = safe(prediction.get("imbalance_pattern") or dosha.get("imbalance_pattern"), "Insufficient evidence")
    severity = safe(prediction.get("severity_indicator") or dosha.get("severity_indicator"), "Unknown")
    temporal = safe(prediction.get("temporal_indication") or dosha.get("temporal_indication"), "Unknown")
    prakriti = safe(prediction.get("probable_prakriti_imbalance") or dosha.get("probable_prakriti_imbalance"), "Unknown")
    evidence = prediction.get("evidence_summary") or []
    dominant_key = dominant.lower()

    def dom_class(name: str) -> str:
        return " dominant" if dominant_key.startswith(name) else ""

    st.markdown(
        f"""
<div class="prediction-grid">
  <div class="diagnosis-card">
    <div class="badge-row">
      <span class="badge exact">Aggregated top-5 prediction</span>
      <span class="badge">{esc(severity)}</span>
      <span class="badge">{esc(temporal)}</span>
    </div>
    <div class="diagnosis-name">{esc(disease)}</div>
    <div class="stat-label">{confidence}% confidence</div>
    <div class="confidence-meter"><span style="width:{confidence}%"></span></div>
    <p class="muted">{esc(dominant)} dominant · {esc(imbalance)} · {esc(prakriti)}</p>
  </div>
  <div class="dosha-dashboard">
    <h3>Dosha Imbalance Analytics</h3>
    <div class="dosha-row"><strong>Vata</strong><div class="dosha-track"><span class="dosha-fill vata" style="width:{vata}%"></span></div><span>{vata}%</span></div>
    <div class="dosha-row"><strong>Pitta</strong><div class="dosha-track"><span class="dosha-fill pitta" style="width:{pitta}%"></span></div><span>{pitta}%</span></div>
    <div class="dosha-row"><strong>Kapha</strong><div class="dosha-track"><span class="dosha-fill kapha" style="width:{kapha}%"></span></div><span>{kapha}%</span></div>
    <div class="radial-row">
      <div class="radial{dom_class("vata")}" style="--value:{vata}; --color:#71b7ff"><span>V {vata}%</span></div>
      <div class="radial{dom_class("pitta")}" style="--value:{pitta}; --color:#d37a68"><span>P {pitta}%</span></div>
      <div class="radial{dom_class("kapha")}" style="--value:{kapha}; --color:#70c087"><span>K {kapha}%</span></div>
    </div>
  </div>
</div>
""",
        unsafe_allow_html=True,
    )
    if evidence:
        st.markdown("##### Diagnostic evidence summary")
        for item in evidence[:5]:
            st.markdown(f"- {item}")


def guidance_badge(result: dict, key: str) -> None:
    source_type = result.get(f"{key}_source_type", "direct")
    label = result.get(f"{key}_source_label", "")
    detail = result.get(f"{key}_source_detail", "")
    relation = result.get(f"{key}_semantic_relation_label", "")
    similarity = result.get(f"{key}_fallback_similarity", 0)
    is_fallback = source_type not in {"direct", "unavailable", ""}
    if is_fallback:
        sim_text = ""
        try:
            sim_value = float(similarity)
            if sim_value > 0:
                sim_text = f'<span class="badge related">Similarity {int(round(sim_value * 100))}%</span>'
        except Exception:
            pass
        st.markdown(
            f"""
<div class="badge-row">
  <span class="badge related">{esc(label or "Related Ayurvedic Guidance")}</span>
  <span class="badge related">{esc(relation or source_type.replace("_", " ").title())}</span>
  {sim_text}
</div>
<div class="guidance-note">{esc(detail)}</div>
""",
            unsafe_allow_html=True,
        )
    elif source_type == "direct":
        st.markdown(
            f'<div class="badge-row"><span class="badge exact">{esc(label or "Retrieved Source Text")}</span></div>',
            unsafe_allow_html=True,
        )


def render_result_detail(result: dict) -> None:
    rank = result.get("retrieval_rank") or (st.session_state.selected_result + 1)
    semantic = confidence_from_score(result.get("semantic_score", result.get("score", 0)))
    final = confidence_from_score(result.get("final_score", result.get("score", 0)))
    st.markdown(
        f"""
<div class="card">
  <div class="badge-row">
    <span class="badge exact">Result {esc(rank)}</span>
    <span class="badge">{esc(result.get("sthana", "Sthana"))}</span>
    <span class="badge">Chapter {esc(result.get("chapter_number", "-"))}</span>
    <span class="badge">{esc(result.get("verse_id", "Verse"))}</span>
    <span class="badge">Semantic {semantic}%</span>
    <span class="badge">Final {final}%</span>
  </div>
  <h3>{esc(result.get("disease", "Retrieved passage"))}</h3>
  <p class="muted">{esc(result.get("chapter", ""))}</p>
</div>
""",
        unsafe_allow_html=True,
    )

    sanskrit_tab, clinical_tab, interpretation_tab, commentary_tab, metadata_tab = st.tabs(
        [
            "Sanskrit",
            "Clinical Explanation",
            "Interpretation",
            "Commentary",
            "Metadata",
        ]
    )

    with sanskrit_tab:
        if is_missing(result.get("sanskrit")):
            st.markdown(f'<div class="guidance-note">{esc(source_empty_message("sanskrit"))}</div>', unsafe_allow_html=True)
        else:
            st.markdown(f'<div class="evidence-panel"><div class="sanskrit">{esc(result.get("sanskrit"))}</div></div>', unsafe_allow_html=True)

    # with iast_tab:
    #     if is_missing(result.get("iast")):
    #         st.markdown(f'<div class="guidance-note">{esc(source_empty_message("iast"))}</div>', unsafe_allow_html=True)
    #     else:
    #         st.markdown(f'<div class="evidence-panel"><div class="iast-text">{esc(result.get("iast"))}</div></div>', unsafe_allow_html=True)
    #     if not is_missing(result.get("slp1")):
    #         with st.expander("SLP1 transliteration"):
    #             st.code(str(result.get("slp1")), language="text")

    # with english_tab:
    #     english = result.get("full_english_translation") or result.get("english_translation")
    #     if is_missing(english):
    #         st.markdown(f'<div class="guidance-note">{esc(source_empty_message("english"))}</div>', unsafe_allow_html=True)
    #     else:
    #         st.markdown(f'<div class="evidence-panel"><div class="translation">{esc(english)}</div></div>', unsafe_allow_html=True)

    with clinical_tab:
        st.markdown("##### Retrieved Clinical Summary")
        render_guidance_text(result.get("meaning"), "meaning")
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("##### Dosha")
            st.write(safe(result.get("dosha"), "No direct dosha tag available"))
            st.markdown("##### Treatment")
            guidance_badge(result, "treatment")
            render_guidance_text(result.get("treatment"), "treatment")
        with c2:
            st.markdown("##### Pathya")
            guidance_badge(result, "pathya")
            render_guidance_text(result.get("pathya"), "pathya", as_list=True, limit=8)
            st.markdown("##### Apathya")
            guidance_badge(result, "apathya")
            render_guidance_text(result.get("apathya"), "apathya", as_list=True, limit=8)

    with interpretation_tab:
        guidance_badge(result, "clinical_interpretation")
        render_guidance_text(result.get("clinical_interpretation"), "clinical_interpretation")
        st.markdown("##### Chapter Introduction")
        guidance_badge(result, "introduction")
        render_guidance_text(result.get("introduction"), "introduction")

    with commentary_tab:
        for label, key in [
            ("Tattva Vimarsha", "tattva_vimarsha"),
            ("Vidhi Vimarsha", "vidhi_vimarsha"),
            ("Abstract", "abstract"),
        ]:
            with st.expander(label):
                if key != "abstract":
                    guidance_badge(result, key)
                render_guidance_text(result.get(key), key, as_list=True)

    with metadata_tab:
        neighbors = result.get("neighboring_verses") or []
        neighbor_text = "<br>".join(esc(item) for item in neighbors) or "No neighboring verse linkage available"
        st.markdown(
            f"""
<div class="metadata-grid">
  <div class="metadata-item"><strong>Verse Reference</strong>{esc(result.get("verse_id", "Unknown"))}</div>
  <div class="metadata-item"><strong>Retrieval Rank</strong>{esc(rank)}</div>
  <div class="metadata-item"><strong>Semantic Score</strong>{semantic}%</div>
  <div class="metadata-item"><strong>Final Reranked Score</strong>{final}%</div>
  <div class="metadata-item"><strong>Topic Tag</strong>{esc(safe(result.get("topic_heading") or result.get("disease"), "No direct topic tag available"))}</div>
  <div class="metadata-item"><strong>Parent Category</strong>{esc(safe(result.get("parent_topic_heading"), "No parent category available"))}</div>
  <div class="metadata-item"><strong>Source File</strong>{esc(safe(result.get("source_file"), "No source file available"))}</div>
</div>
""",
            unsafe_allow_html=True,
        )


def render_dosha_analysis() -> None:
    section_header("Dosha Analysis", "Interpret the current result set through Vata, Pitta, and Kapha signals.")
    data = st.session_state.data
    if data:
        render_prediction_dashboard(data)
    else:
        st.markdown('<div class="card"><h3>Current prediction</h3><div class="stat-num">Run an analysis first</div></div>', unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown('<div class="dosha-pill vata"><h3>Vata</h3><p class="muted">Dryness, pain, movement disturbance, insomnia, constipation, tremor, variable appetite.</p></div>', unsafe_allow_html=True)
    with c2:
        st.markdown('<div class="dosha-pill pitta"><h3>Pitta</h3><p class="muted">Burning, heat, thirst, inflammation, bleeding tendency, sharp appetite, irritability.</p></div>', unsafe_allow_html=True)
    with c3:
        st.markdown('<div class="dosha-pill kapha"><h3>Kapha</h3><p class="muted">Heaviness, lethargy, mucus, swelling, coldness, slow digestion, excessive sleep.</p></div>', unsafe_allow_html=True)


def render_verse_explorer() -> None:
    section_header("Verse Explorer", "Search Sanskrit, English, disease topics, dosha signals, and chapters from the indexed corpus.")
    st.markdown('<div class="explorer-layout">', unsafe_allow_html=True)
    filter_col, result_col = st.columns([0.34, 0.66], gap="large")
    with filter_col:
        st.markdown('<div class="filter-panel">', unsafe_allow_html=True)
        st.markdown("##### Filters")
        search = st.text_input("Sanskrit / English search", placeholder="jwara, thirst, अग्नि, cough")
        disease = st.text_input("Disease or topic", placeholder="Jwara, Prameha, Kasa")
        dosha = st.selectbox("Dosha signal", ["", "vata", "pitta", "kapha"])
        chapter = st.text_input("Chapter", placeholder="1 or Longevity")
        limit = st.slider("Result limit", 10, 120, 40, 10)
        transliteration = st.toggle("Show transliteration placeholder", value=False)
        st.markdown("</div>", unsafe_allow_html=True)

    with result_col:
        try:
            payload = fetch_verses(search, disease, dosha, chapter, limit)
        except Exception:
            payload = {"total_matches": 0, "returned": 0, "results": []}
            st.warning("Backend explorer endpoint is not reachable. Start FastAPI to browse the full corpus.")

        results = payload.get("results", [])
        st.markdown(
            f"""
<div class="metric-strip">
  <div class="metric-card"><strong>{payload.get("total_matches", 0)}</strong><span>Total matches</span></div>
  <div class="metric-card"><strong>{payload.get("returned", 0)}</strong><span>Displayed</span></div>
  <div class="metric-card"><strong>{len(payload.get("chapters", []))}</strong><span>Chapters</span></div>
  <div class="metric-card"><strong>{safe(dosha or "All")}</strong><span>Dosha filter</span></div>
</div>
""",
            unsafe_allow_html=True,
        )
        if not results:
            st.info("No verses match the current filters.")
            st.markdown("</div>", unsafe_allow_html=True)
            return

        options = [
            f"{idx + 1}. {safe(item.get('verse_id'))} - {safe(item.get('topic'))}"
            for idx, item in enumerate(results)
        ]
        selected = st.selectbox("Verse navigation", options)
        item = results[options.index(selected)]
        st.markdown(
            f"""
<div class="verse-detail-card">
  <div class="badge-row">
    <span class="badge">Chapter {esc(item.get("chapter_number", ""))}</span>
    <span class="badge">{esc(item.get("section", ""))}</span>
    <span class="badge">{esc(item.get("verse_id", ""))}</span>
  </div>
  <h3>{esc(item.get("topic", "Retrieved verse"))}</h3>
  <p class="muted">{esc(item.get("chapter", ""))}</p>
</div>
""",
            unsafe_allow_html=True,
        )
        view_sanskrit, view_english, view_meta = st.tabs(["Sanskrit", "English Explanation", "Metadata"])
        with view_sanskrit:
            st.markdown(f'<div class="sanskrit">{esc(safe(item.get("sanskrit")))}</div>', unsafe_allow_html=True)
            if transliteration:
                st.markdown('<div class="guidance-note">IAST transliteration is not populated in the current metadata index.</div>', unsafe_allow_html=True)
        with view_english:
            render_guidance_text(item.get("english"), "english")
            st.markdown('<div class="soft-divider"></div>', unsafe_allow_html=True)
            st.markdown("##### Clinical Commentary")
            render_guidance_text(item.get("vidhi_vimarsha"), "vidhi_vimarsha")
        with view_meta:
            c1, c2 = st.columns(2)
            with c1:
                card("Parent Topic", safe(item.get("parent_topic")))
                card("Source File", safe(item.get("source_file")))
            with c2:
                card("Dosha Signals", ", ".join(item.get("dosha_signals", [])) or "No explicit signal")
                card("Tattva Vimarsha", safe(item.get("tattva_vimarsha"))[:420])
    st.markdown("</div>", unsafe_allow_html=True)


def render_evaluation() -> None:
    section_header("AI Evaluation", "Operational metrics for retrieval quality, model confidence, corpus coverage, and system health.")
    data = st.session_state.data or {}
    prediction = data.get("disease_prediction") or {}
    results = data.get("results", [])
    confidence = as_percent(prediction.get("confidence", 0))
    latency = int(data.get("latency_ms", 0) or 0)
    top_score = confidence_from_score(results[0].get("score", 0)) if results else 0
    avg_score = as_percent((sum(float(r.get("score", 0)) for r in results) / max(len(results), 1)) * 100) if results else 0
    fallback_count = sum(
        1
        for r in results
        for key in ["treatment", "pathya", "apathya", "clinical_interpretation"]
        if r.get(f"{key}_source_type") not in {"direct", "unavailable", "", None}
    )
    try:
        stats = fetch_stats()
    except Exception:
        stats = {
            "retrieval": {"top_k_retrieval": 25, "top_k_results": 5},
            "faiss": {"index_type": "IndexFlatIP", "ntotal": 0, "dimension": 384},
            "embeddings": {"model": "MiniLM", "rows": 0, "dimensions": 384, "norm_mean": 1.0},
            "dataset": {"rows": 0, "columns": 0, "chapters": 0, "sections": 0, "chapter_counts": {}, "section_counts": {}, "populated_fields": {}},
            "health": {"api": "offline", "faiss": "unknown", "embeddings": "unknown", "metadata": "unknown"},
        }
        st.warning("Backend stats endpoint is not reachable. Showing session-level metrics where available.")

    retrieval = stats.get("retrieval", {})
    faiss_stats = stats.get("faiss", {})
    embedding_stats = stats.get("embeddings", {})
    dataset_stats = stats.get("dataset", {})
    health = stats.get("health", {})

    st.markdown(
        f"""
<div class="metric-strip">
  <div class="metric-card"><strong>{confidence}%</strong><span>Model confidence</span></div>
  <div class="metric-card"><strong>{top_score}%</strong><span>Top semantic score</span></div>
  <div class="metric-card"><strong>{latency or "N/A"}</strong><span>Latency ms</span></div>
  <div class="metric-card"><strong>{fallback_count}</strong><span>Fallback evidence</span></div>
</div>
""",
        unsafe_allow_html=True,
    )

    if go:
        c1, c2 = st.columns(2)
        with c1:
            fig = go.Figure(go.Indicator(
                mode="gauge+number",
                value=confidence,
                title={"text": "Aggregated Confidence"},
                gauge={"axis": {"range": [0, 100]}, "bar": {"color": "#f0d997"}},
            ))
            fig.update_layout(height=280, paper_bgcolor="rgba(0,0,0,0)", font_color="#f3e7cb")
            st.plotly_chart(fig, use_container_width=True)
        with c2:
            scores = [confidence_from_score(r.get("score", 0)) for r in results] or [0]
            fig = go.Figure(go.Bar(x=[f"Top {i+1}" for i in range(len(scores))], y=scores, marker_color="#71b7ff"))
            fig.update_layout(height=280, title="Top-K Reranker Scores", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(255,255,255,0.03)", font_color="#f3e7cb")
            st.plotly_chart(fig, use_container_width=True)
    else:
        st.markdown(
            f"""
<div class="prediction-grid">
  <div class="diagnosis-card"><h3>Confidence Gauge</h3><div class="diagnosis-name">{confidence}%</div><div class="confidence-meter"><span style="width:{confidence}%"></span></div></div>
  <div class="dosha-dashboard"><h3>Top-K Retrieval Metrics</h3>
    <div class="dosha-row"><strong>Top</strong><div class="dosha-track"><span class="dosha-fill vata" style="width:{top_score}%"></span></div><span>{top_score}%</span></div>
    <div class="dosha-row"><strong>Avg</strong><div class="dosha-track"><span class="dosha-fill pitta" style="width:{avg_score}%"></span></div><span>{avg_score}%</span></div>
    <div class="dosha-row"><strong>K</strong><div class="dosha-track"><span class="dosha-fill kapha" style="width:{retrieval.get("top_k_results", 5) * 20}%"></span></div><span>{retrieval.get("top_k_results", 5)}</span></div>
  </div>
</div>
""",
            unsafe_allow_html=True,
        )

    s1, s2, s3 = st.columns(3)
    with s1:
        card("Retrieval Accuracy", f"Proxy confidence {top_score}%; top-{retrieval.get('top_k_results', 5)} results from top-{retrieval.get('top_k_retrieval', 25)} FAISS candidates.")
        card("Precision Placeholder", "Awaiting labeled expert evaluation set for precision@k.")
    with s2:
        card("Semantic Similarity", f"Average visible score {avg_score}%; fallback threshold {retrieval.get('similarity_threshold', 'N/A')}.")
        card("Recall Placeholder", "Awaiting gold-standard disease/topic labels for recall@k.")
    with s3:
        card("Reranker Score", f"Domain reranker contributes synonym, symptom, and metadata overlap to final ranking.")
        card("System Health", " · ".join(f"{k}: {v}" for k, v in health.items()))

    st.markdown("##### FAISS / Embedding / Dataset Statistics")
    st.markdown(
        f"""
<div class="metric-strip">
  <div class="metric-card"><strong>{faiss_stats.get("ntotal", 0)}</strong><span>FAISS vectors</span></div>
  <div class="metric-card"><strong>{faiss_stats.get("dimension", 0)}</strong><span>Index dimensions</span></div>
  <div class="metric-card"><strong>{dataset_stats.get("rows", 0)}</strong><span>Dataset rows</span></div>
  <div class="metric-card"><strong>{dataset_stats.get("chapters", 0)}</strong><span>Chapters</span></div>
</div>
""",
        unsafe_allow_html=True,
    )

    chapter_counts = dataset_stats.get("chapter_counts", {})
    populated = dataset_stats.get("populated_fields", {})
    if go and chapter_counts:
        c1, c2 = st.columns(2)
        with c1:
            fig = go.Figure(go.Pie(labels=list(chapter_counts.keys()), values=list(chapter_counts.values()), hole=0.48))
            fig.update_layout(height=330, title="Chapter Coverage", paper_bgcolor="rgba(0,0,0,0)", font_color="#f3e7cb")
            st.plotly_chart(fig, use_container_width=True)
        with c2:
            fig = go.Figure(go.Scatter(x=list(populated.keys()), y=list(populated.values()), fill="tozeroy", mode="lines+markers", line={"color": "#70c087"}))
            fig.update_layout(height=330, title="Metadata Field Population", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(255,255,255,0.03)", font_color="#f3e7cb")
            st.plotly_chart(fig, use_container_width=True)
    else:
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("##### Chapter Coverage")
            for name, value in list(chapter_counts.items())[:8]:
                pct = as_percent((value / max(dataset_stats.get("rows", 1), 1)) * 100)
                st.markdown(f"**{name[:42]}**")
                st.markdown(f'<div class="scorebar"><span style="width:{pct}%"></span></div>', unsafe_allow_html=True)
        with c2:
            st.markdown("##### Metadata Population")
            for name, value in populated.items():
                pct = as_percent((value / max(dataset_stats.get("rows", 1), 1)) * 100)
                st.markdown(f"**{name}**")
                st.markdown(f'<div class="scorebar"><span style="width:{pct}%"></span></div>', unsafe_allow_html=True)

    st.markdown("##### Evaluation Roadmap")
    st.markdown(
        "- 30-50 clinically meaningful symptom queries\n"
        "- Expected disease/topic labels such as jwara, kushtha, prameha, kasa, shwasa\n"
        "- Top-1 and Top-5 relevance scoring\n"
        "- Precision@k, recall@k, MRR, nDCG, and expert false-positive review\n"
        "- Latency percentiles after repeated local backend runs"
    )


def render_about() -> None:
    section_header(
        "About Project",
        "A professional semantic retrieval system that helps users move from modern symptom language to source-linked Charaka Samhita evidence.",
    )
    st.markdown(
        """
<div class="insight-panel">
  <span class="mini-label">Project Vision</span>
  <h3>Make classical Ayurvedic knowledge searchable, inspectable, and clinically understandable.</h3>
  <p class="muted">AyurvedaAI is designed for education and research: it accepts plain-language symptoms, retrieves relevant classical passages, shows Sanskrit and English evidence, and explains the dosha and clinical reasoning signals that influenced the result.</p>
</div>
<div class="trust-strip">
  <div class="trust-item"><strong>Source linked</strong><span>Every result keeps chapter, verse, and source metadata visible.</span></div>
  <div class="trust-item"><strong>Transparent</strong><span>The top-5 evidence set and confidence components are shown instead of a black-box answer.</span></div>
  <div class="trust-item"><strong>Semantic</strong><span>Embeddings match symptom meaning, not only exact keyword spelling.</span></div>
  <div class="trust-item"><strong>Ayurvedic</strong><span>Terms such as jwara, trishna, daha, kushtha, kasa, and prameha guide reranking.</span></div>
  <div class="trust-item"><strong>Conservative</strong><span>Fallback text is labeled as related guidance when it comes from nearby or semantically similar passages.</span></div>
</div>
""",
        unsafe_allow_html=True,
    )
    st.image(
    "frontend/assets/ayurveda_AI_workflow.png",
    use_container_width=True,
)
    c1, c2 = st.columns(2)
    with c1:
        card("Why Classical Ayurveda Is Hard To Search", "Classical passages use Sanskrit concepts, layered commentaries, chapter context, and disease names that do not always match modern symptom wording.")
        card("Problem Statement", "Keyword search misses meaning when symptoms are paraphrased, distributed across verses, or described through dosha and samprapti language.")
        card("FAISS + Embeddings Explanation", "Each clinical chunk is encoded into a 384-dimensional vector. FAISS performs fast inner-product search to find passages whose meaning is close to the user query.")
        card("Dosha Prediction Explanation", "Dosha is weighted from retrieved passages, explicit dosha mentions, symptom overlap, and query signals such as burning, dryness, mucus, heaviness, pain, thirst, or swelling.")
    with c2:
        card("Solution Architecture", "Streamlit provides the research UI, FastAPI exposes retrieval endpoints, SentenceTransformers generates embeddings, FAISS searches the corpus, and a local formatter returns structured evidence.")
        card("How User Symptoms Become AI Retrieval", "The original query is embedded directly to preserve intent. Synonym expansion supports reranking while top-k candidates remain grounded in semantic similarity.")
        card("Reranking Explanation", "After FAISS retrieval, a domain-aware score boosts rows that share disease terms, symptoms, chapter context, high-signal metadata, and Ayurvedic synonym matches.")
        card("How Confidence Is Calculated", "Confidence combines top-5 score share, semantic similarity, reranker signal, symptom overlap, dosha evidence, metadata availability, and source agreement.")

    st.markdown(
        """
<div class="anatomy">
  <div class="anatomy-map">
    <span class="mini-label">Sanskrit Knowledge Linking</span>
    <h3>Why multiple retrieved verses matter</h3>
    <p class="muted">One verse may name a condition, another may explain clinical features, and a nearby passage may contain treatment or commentary. AyurvedaAI keeps these relationships visible with exact, same-verse, same-chapter, disease-category, dosha-category, and semantic-nearest labels.</p>
  </div>
  <div class="anatomy-map">
    <span class="mini-label">Real-Time Semantic Reasoning</span>
    <h3>Why users should trust the result</h3>
    <p class="muted">The app does not generate unsupported medical advice. It retrieves indexed source passages, exposes scores and provenance, labels fallback guidance, and preserves the medical disclaimer so users treat the output as research assistance rather than diagnosis.</p>
  </div>
</div>
""",
        unsafe_allow_html=True,
    )
    with st.expander("Clinical Interpretation Flow"):
        st.markdown(
            "- Read the top verse first for the primary semantic match.\n"
            "- Compare the top-5 evidence set to see whether multiple passages agree.\n"
            "- Use dosha percentages as interpretive signals, not a constitutional diagnosis.\n"
            "- Treat related guidance labels as contextual support when the exact source row lacks that field.\n"
            "- Confirm health decisions with a qualified clinician or Ayurvedic practitioner."
        )
    with st.expander("Limitations & Medical Disclaimer"):
        st.markdown(
            "AyurvedaAI can retrieve and organize classical evidence, but it cannot examine a patient, assess emergencies, account for medications, or replace professional care. Sparse metadata can require fallback retrieval, and fallback sections are explicitly labeled when they are related rather than exact."
        )


def render_methodology() -> None:
    st.markdown('<div id="methodology"></div>', unsafe_allow_html=True)
    section_header("Dataset & Methodology", "Research methodology and AI pipeline dashboard for the active v2 clinical-chunk backend.")
    try:
        stats = fetch_stats()
    except Exception:
        stats = {"dataset": {}, "embeddings": {}, "faiss": {}, "retrieval": {}}
    dataset = stats.get("dataset", {})
    embeddings = stats.get("embeddings", {})
    faiss_stats = stats.get("faiss", {})
    timings = (st.session_state.data or {}).get("meta", {}).get("timings_ms", {})
    st.markdown(
        f"""
<div class="metric-strip">
  {metric_card(dataset.get("rows", 3022), "Semantic chunks")}
  {metric_card(dataset.get("chapters", "N/A"), "Chapters")}
  {metric_card(dataset.get("sections", "N/A"), "Sections")}
  {metric_card(dataset.get("columns", 39), "Metadata columns")}
</div>
<div class="metric-strip">
  {metric_card(embeddings.get("dimensions", 384), "Embedding dimension")}
  {metric_card(faiss_stats.get("ntotal", 3022), "FAISS vectors")}
  {metric_card(timings.get("reranker", "Run query"), "Reranker ms")}
  {metric_card(timings.get("fallback_formatting", "Run query"), "Fallback ms")}
</div>
""",
        unsafe_allow_html=True,
    )
    st.markdown(
        """

""",
        unsafe_allow_html=True,
    )
    st.image(
    "frontend/assets/ayurveda_AI_datapipeline.png",
    use_container_width=True,
)
    method_sections = [
        ("Data Collection Pipeline", "Documents and processed CSV artifacts are consolidated into verse, chapter, and clinical chunk tables."),
        ("Charaka Samhita Source Structure", "The corpus keeps sthana, chapter number, chapter name, verse references, Sanskrit text, translation, and commentary fields."),
        ("Verse Extraction Process", "Rows retain source_verses and verse_start metadata so nearby-verse fallback can stay local to the classical structure."),
        ("Sanskrit Cleaning Pipeline", "Devanagari text is preserved while HTML, navigation fragments, CSS, and scraped UI debris are removed from guidance fields."),
        ("Metadata Engineering", "Topic headings, parent topics, disease terms, symptoms, dosha signals, summaries, and commentary fields become searchable metadata."),
        ("Clinical Chunking Strategy", "The active backend searches clinical chunks rather than isolated verse rows, improving symptom-to-context matching."),
        ("Feature Engineering", "High-signal fields such as topic_heading, symptoms, keywords, clinical_summary, and patient_friendly_summary are emphasized in reranking."),
        ("Embedding Generation", "sentence-transformers/all-MiniLM-L6-v2 creates normalized 384-dimensional vectors for fast semantic comparison."),
        ("Semantic Index Construction", "The embedding matrix and FAISS index are kept aligned with metadata_baseline.pkl row order."),
        ("FAISS Indexing Method", "IndexFlatIP performs inner-product similarity search over normalized vectors, approximating cosine similarity."),
        ("Reranking Architecture", "FAISS candidates receive extra domain score from synonym matches, token overlap, and high-signal field matches."),
        ("Dosha Mapping Methodology", "Vata, Pitta, and Kapha signals are extracted from query terms and retrieved row context, then weighted by final scores."),
        ("Disease Prediction Aggregation", "Top-5 passages vote through an ensemble of semantic score, reranker score, overlap, dosha evidence, and metadata coverage."),
        ("Sparse Fallback Retrieval Logic", "Missing fields are filled by exact same-verse fields first, then same chapter, disease category, dosha category, and semantic-nearest candidates."),
        ("Retrieval Optimization Pipeline", "Chapter, category, dosha, row metadata, neighboring verse, and semantic pool caches prevent repeated dataframe scans."),
        ("Cache Optimization Strategy", "Query embeddings, row semantic pools, row tokens, row categories, and fallback scores are reused within the request."),
        ("Model Training Flow", "The current system is retrieval-first: embeddings and dosha/reranker heuristics are local and inspectable."),
        ("Evaluation Strategy", "Sample queries are checked for latency, dosha prediction, verse relevance, Sanskrit availability, fallback quality, and frontend rendering."),
        ("Retrieval Benchmark Results", "Recent local tests averaged about 3 seconds per analyze request after fallback optimization."),
        ("Query Processing Lifecycle", "A request moves from Streamlit input to FastAPI, embedding, FAISS, reranking, aggregation, fallback formatting, and sanitized rendering."),
    ]
    for idx in range(0, len(method_sections), 4):
        cols = st.columns(4)
        for col, (title, body) in zip(cols, method_sections[idx : idx + 4]):
            with col:
                card(title, body)
    with st.expander("Active Artifacts"):
        st.markdown(
            "- `backend/models_v2/metadata_baseline.pkl`\n"
            "- `backend/models_v2/faiss_index_baseline.index`\n"
            "- `backend/models_v2/embeddings_baseline.npy`\n"
            "- `backend/model_utils.py` for retrieval, fallback, caching, sanitization, and response formatting"
        )


def render_clinical_insights() -> None:
    section_header("Clinical Insights", "AI interpretation and real-world usage guide for reading retrieved Ayurvedic evidence safely.")
    st.markdown(
        """
<div class="anatomy">
  <div class="anatomy-map">
    <span class="mini-label">Result Anatomy</span>
    <h3>What users are seeing</h3>
    <p class="muted">A result is not a diagnosis. It is a ranked evidence passage with a verse id, chapter, semantic score, Sanskrit text, English meaning, clinical fields, dietary guidance, commentary, and source labels explaining whether a section is exact or related fallback evidence.</p>
  </div>
  <div class="anatomy-map">
    <span class="mini-label">Top-5 Evidence</span>
    <h3>Why multiple sources are retrieved</h3>
    <p class="muted">Classical reasoning often spans symptoms, dosha, disease stage, and treatment context. The top-5 set lets users compare agreement across related verses instead of trusting one isolated passage.</p>
  </div>
</div>
""",
        unsafe_allow_html=True,
    )
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown('<div class="dosha-pill vata"><h3>Vata</h3><p class="muted">Signals: dryness, pain, movement disturbance, insomnia, tremor, constipation, variable appetite. Interpret as a movement and depletion pattern, not a standalone diagnosis.</p></div>', unsafe_allow_html=True)
    with c2:
        st.markdown('<div class="dosha-pill pitta"><h3>Pitta</h3><p class="muted">Signals: heat, burning, thirst, inflammation, sweating, yellow discoloration, bleeding tendency, sharp appetite. Interpret as a heat and transformation pattern.</p></div>', unsafe_allow_html=True)
    with c3:
        st.markdown('<div class="dosha-pill kapha"><h3>Kapha</h3><p class="muted">Signals: heaviness, lethargy, mucus, swelling, coldness, slow digestion, excessive sleep. Interpret as a structure, fluid, and stagnation pattern.</p></div>', unsafe_allow_html=True)
    st.markdown(
        """
<div class="timeline">
  <div class="timeline-item"><strong>1. Read the verse</strong><p>Start with the top retrieved English explanation and Sanskrit passage. Look for symptoms that match the query.</p></div>
  <div class="timeline-item"><strong>2. Compare context</strong><p>Check chapter, parent topic, and nearby evidence. A fever query may retrieve jwara features, stages, treatment, and hot-water rationale.</p></div>
  <div class="timeline-item"><strong>3. Inspect labels</strong><p>Retrieved Source Text means exact field evidence. Related guidance means the same source row lacked a field and the backend used nearby or semantic fallback.</p></div>
  <div class="timeline-item"><strong>4. Weigh confidence</strong><p>Confidence reflects agreement and overlap among retrieved passages. It is retrieval confidence, not medical certainty.</p></div>
  <div class="timeline-item"><strong>5. Apply safely</strong><p>Use the output for study, literature review, and discussion with qualified practitioners, never as self-diagnosis.</p></div>
</div>
""",
        unsafe_allow_html=True,
    )
    topics = [
        ("Understanding Retrieved Verses", "Verse id and chapter show where the evidence comes from. The title describes the indexed clinical topic, while the meaning summarizes the passage."),
        ("Pathya / Apathya Meaning", "Pathya refers to supportive diet or conduct; apathya refers to avoidances or contraindicated patterns."),
        ("Clinical Interpretation Meaning", "This section translates classical language into a more accessible clinical explanation when metadata is available."),
        ("Related Guidance Meaning", "Related guidance fills sparse fields through same-verse, same-chapter, disease-category, dosha-category, or semantic-nearest retrieval."),
        ("Symptom-to-Concept Mapping", "Everyday language such as burning thirst can map to daha, trishna, pitta, and jwara passages."),
        ("Semantic Similarity Explanation", "The model compares meaning in vector space, so it can retrieve fever material even if the exact user wording is absent."),
        ("Why Some Results Differ", "A query can contain mixed signals. Joint pain and swelling may retrieve vata pain plus swelling chapters."),
        ("Sanskrit Commentary Interpretation", "Tattva and vidhi fields may explain rationale, application, or interpretation. When unavailable, the UI labels related commentary."),
    ]
    for idx in range(0, len(topics), 4):
        cols = st.columns(4)
        for col, (title, body) in zip(cols, topics[idx : idx + 4]):
            with col:
                card(title, body)
    with st.expander("Example Query Walkthrough: fever with burning thirst and restlessness"):
        st.markdown(
            "This query contains strong pitta and jwara signals: burning, thirst, heat, and restlessness. A strong result should retrieve jwara passages, show Sanskrit and verse references, mark Pitta as dominant or highly represented, and include related clinical commentary when exact treatment or pathya fields are sparse."
        )
    with st.expander("Example Query Walkthrough: dry skin with intense itching"):
        st.markdown(
            "This query mixes dryness and itching. The system may connect dryness to Vata and itching or skin disease to kushtha-related passages. Users should compare top results and look for symptom overlap rather than relying only on the first title."
        )
    with st.expander("Safety + Non-Diagnostic Notice"):
        st.markdown(
            "AyurvedaAI is for education, research, and source navigation. It does not assess severity, emergencies, pregnancy, medication interactions, lab findings, or individual prakriti. Seek professional medical care for symptoms or treatment decisions."
        )


def render_history() -> None:
    section_header("Search History", "Recent queries from this Streamlit session.")
    if not st.session_state.history:
        st.info("No search history yet.")
        return
    for item in st.session_state.history:
        score = confidence_from_score(item.get("score", 0))
        st.markdown(
            f"""
<div class="card">
  <div class="badge-row"><span class="badge">{esc(item["time"])}</span><span class="badge">{esc(item["dosha"])}</span><span class="badge">{score}%</span></div>
  <h3>{esc(item["query"])}</h3>
  <p>{esc(item["top_result"])}</p>
</div>
""",
            unsafe_allow_html=True,
        )


def render_architecture() -> None:

    section_header(
        "System Architecture",
        "The current implementation is intentionally local-first and inspectable."
    )

    st.image(
        "frontend/assets/ayurveda_AI_systemArch.png",
        use_container_width=True,
    )

    st.markdown(
        """
### Architecture Explanation

This architecture represents the complete end-to-end semantic retrieval pipeline of AyurvedaAI.

---

#### 1. Client Layer (Streamlit Frontend)

The left section represents the Streamlit-based user interface where users interact with the system.

Main responsibilities:
- Accepting natural-language symptom queries
- Managing session state and search history
- Rendering charts, evidence cards, and analytics
- Displaying retrieved Sanskrit evidence and clinical interpretation

Example query:
> “burning sensation with acidity and thirst”

The frontend converts this into an HTTP JSON request and sends it to FastAPI.

---

#### 2. FastAPI Application Layer

The FastAPI backend acts as the communication and validation layer between the frontend and the retrieval engine.

Responsibilities:
- API routing
- Request validation using Pydantic
- JSON response generation
- Query handling
- Backend orchestration

Main endpoint:

POST /analyze

The validated query is forwarded to the semantic retrieval engine.

---

#### 3. Semantic Retrieval Engine

This is the core intelligence layer of AyurvedaAI.

The user query is converted into dense semantic embeddings using:

sentence-transformers/all-MiniLM-L6-v2

The engine performs:
- Semantic vector retrieval
- Ayurvedic reranking
- Dosha inference
- Evidence scoring
- Top-5 evidence selection
- Structured response generation

The reranker combines:
- Semantic similarity
- Symptom overlap
- Disease keyword overlap
- Dosha relevance
- Metadata signals

This creates explainable Ayurvedic retrieval instead of simple keyword matching.

---

#### 4. FAISS Vector Index & Storage

The FAISS vector index stores:
- Ayurvedic metadata embeddings
- Semantic vectors
- Indexed clinical chunks

The current dataset contains:
- 3,022 clinical chunks
- 39 metadata fields
- Sanskrit verses
- Clinical summaries
- Dosha annotations
- Treatment and dietary guidance

FAISS enables extremely fast similarity search over semantic vectors.

---

#### 5. Performance Cache Layer

To reduce latency, AyurvedaAI uses multiple runtime caches.

Optimization caches include:
- Row context cache
- Search text cache
- Dosha cache
- Chapter cache
- Neighbor verse cache
- Semantic pool cache
- Fallback score cache

These caches eliminate repeated dataframe scans and recomputation.

This optimization reduced response latency from:

~142 seconds → ~3 seconds

---

#### 6. Query Flow & Performance Pipeline

The lower-center section represents the runtime execution flow.

Pipeline:
1. User enters symptoms
2. Frontend sends JSON request
3. FastAPI validates request
4. Query converted into embeddings
5. FAISS semantic retrieval begins
6. Top-25 candidates retrieved
7. Ayurvedic reranking applied
8. Top-5 evidence selected
9. Dosha aggregation computed
10. Fallback guidance added
11. Structured explainable JSON generated

This creates a clinically interpretable retrieval pipeline.

---

#### 7. Result Output Layer

The final output includes:
- Predicted disease/topic
- Dominant dosha
- Confidence score
- Sanskrit verse evidence
- Clinical interpretation
- Treatment guidance
- Pathya/Apathya recommendations
- Source-linked explainable evidence

The system is evidence-grounded rather than hallucination-based.

Every result shown to the user can be traced back to indexed Ayurvedic source material.
"""
    )


nav()

tabs = st.tabs(
    [
        "Home",
        "Analyze Symptoms",
        "Dosha Analysis",
        "Verse Explorer",
        "Evaluation / AI Performance",
        "About Project",
        "Dataset & Methodology",
        "Clinical Insights",
        "Search History",
        "System Architecture",
    ]
)

with tabs[0]:
    render_home()
with tabs[1]:
    render_analyze()
with tabs[2]:
    render_dosha_analysis()
with tabs[3]:
    render_verse_explorer()
with tabs[4]:
    render_evaluation()
with tabs[5]:
    render_about()
with tabs[6]:
    render_methodology()
with tabs[7]:
    render_clinical_insights()
with tabs[8]:
    render_history()
with tabs[9]:
    render_architecture()

st.markdown(
    """
<div class="footer">
  <strong>Medical disclaimer:</strong> AyurvedaAI is for education and research. It is not a diagnosis tool and does not replace a qualified Ayurvedic practitioner or medical professional.
</div>
""",
    unsafe_allow_html=True,
)
