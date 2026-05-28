import streamlit as st
import requests, ast, html as html_mod
from collections import Counter

API_URL = "http://127.0.0.1:8000/analyze"
NM = "This section is not mentioned in this verse"

st.set_page_config(page_title="AyurVedaAI — चरकसंहिता",
                   page_icon="🪔", layout="wide",
                   initial_sidebar_state="collapsed")

# Read query params for routing
page_param = st.query_params.get("page", "home")

for k, v in {"data": None, "verse": 0, "pq": "", "lq": ""}.items():
    if k not in st.session_state:
        st.session_state[k] = v

def esc(v): return html_mod.escape(str(v)) if v else ""
def safe(v):
    s = str(v).strip() if v else ""
    return s if s and s.lower() not in ("nan","") else NM
def parse_list(v):
    if not v or v == NM: return []
    s = str(v).strip()
    try:
        p = ast.literal_eval(s)
        if isinstance(p, list): return [str(i).strip() for i in p if str(i).strip()]
    except Exception: pass
    if "\n" in s: return [l.strip() for l in s.split("\n") if l.strip()]
    if ";" in s:  return [l.strip() for l in s.split(";") if l.strip()]
    return [s]

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=IM+Fell+English:ital@0;1&family=Cormorant+Garamond:ital,wght@0,300;0,400;0,500;0,600;1,300;1,400;1,500&family=JetBrains+Mono:wght@300;400;500;700&display=swap');

*, *::before, *::after { box-sizing: border-box; }

/* ═══ BASE ═══ */
html, body { margin:0; padding:0; background:#0b0a07 !important; }
.stApp, [class*="stApp"] {
    background: #0b0a07 !important;
    color: #c8b47a !important;
    font-family: 'Cormorant Garamond', Georgia, serif !important;
}

/* ═══ HIDE STREAMLIT CHROME ═══ */
#MainMenu, header[data-testid="stHeader"], footer,
.stDeployButton, [data-testid="stToolbar"],
section[data-testid="stSidebar"],
[data-testid="stStatusWidget"] { display:none !important; }

/* ═══ REMOVE ALL DEFAULT PADDING BUT KEEP LATERAL MARGINS ═══ */
.main .block-container {
    padding: 0 4% !important;
    max-width: 1400px !important;
}
[data-testid="stVerticalBlock"],
[data-testid="stVerticalBlockBorderWrapper"] {
    padding: 0 !important;
    gap: 0 !important;
}

/* Base generic link fix so they don't turn blue */
a { color: #a0885a; text-decoration: none; }
a:hover { color: #c8a850; }

/* Side padding wrapper */
.ay-pad-wrap { padding: 0 4rem; }

/* ═══ KILL WHITE BACKGROUNDS ═══ */
.stTextInput > div,
.stTextInput > div > div,
.stTextInput > div > div > div {
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    padding: 0 !important;
}
.stTextInput > div > div > input {
    background: rgba(200,170,80,0.06) !important;
    border: 1px solid rgba(200,170,80,0.30) !important;
    border-radius: 6px !important;
    color: #e0cc90 !important;
    font-family: 'Cormorant Garamond', serif !important;
    font-size: 1.1rem !important;
    padding: 0.78rem 1.2rem !important;
    height: auto !important;
    caret-color: #c8a850 !important;
}
.stTextInput > div > div > input:focus {
    border-color: rgba(200,170,80,0.60) !important;
    box-shadow: 0 0 0 3px rgba(200,170,80,0.07) !important;
    outline: none !important;
}
.stTextInput > div > div > input::placeholder { color: #4a3c18 !important; }
.stTextInput label { display:none !important; }

/* ═══ NAVBAR ═══ */
.ay-nav {
    position: sticky; top: 0; z-index: 9999;
    display: flex; align-items: center; justify-content: space-between;
    height: 58px;
    background: rgba(11,10,7,0.97);
    border-bottom: 1px solid rgba(200,170,80,0.10);
    backdrop-filter: blur(12px);
    width: 100vw;
    margin-left: -4vw;
    padding: 0 5vw;
}
.ay-nav-left { display:flex; align-items:center; gap:.75rem; text-decoration:none; }
.ay-logo-box {
    width:34px; height:34px; border-radius:7px;
    background: linear-gradient(145deg, #c8a850 0%, #7a5f20 100%);
    display:flex; align-items:center; justify-content:center;
    font-family:'IM Fell English',serif; font-size:1rem;
    font-weight:700; color:#0b0a07; flex-shrink:0;
}
.ay-brand { font-family:'Cormorant Garamond',serif; font-size:1.15rem; font-weight:500; color:#d4b870; letter-spacing:.3px; }
.ay-nav-links { display:flex; align-items:center; gap:2.5rem; }
.ay-nav-lnk { font-family:'JetBrains Mono',monospace; font-size:.68rem; letter-spacing:2px; color:#a0885a !important; text-transform:uppercase; text-decoration:none; transition:color .2s; cursor:pointer;}
.ay-nav-lnk:hover { color:#c8a850 !important; }
.ay-nav-badge {
    padding:.3rem 1rem; border-radius:30px;
    border:1px solid rgba(200,170,80,0.28);
    background:rgba(200,170,80,0.07);
    font-family:'JetBrains Mono',monospace; font-size:.65rem;
    color:#b09040; letter-spacing:1px;
}

/* ═══ HERO ═══ */
.ay-hero {
    min-height: calc(100vh - 58px);
    display: flex; flex-direction: column;
    align-items: center; justify-content: center;
    text-align: center; padding: 5rem 1.5rem 3rem;
    background:
        radial-gradient(ellipse 65% 50% at 50% 45%, rgba(180,140,50,.055) 0%, transparent 68%),
        radial-gradient(ellipse 40% 30% at 20% 70%, rgba(120,90,30,.025) 0%, transparent 50%),
        radial-gradient(ellipse 40% 30% at 80% 30%, rgba(120,90,30,.025) 0%, transparent 50%);
}
.ay-hero-eyebrow {
    font-family:'JetBrains Mono',monospace; font-size:.65rem;
    letter-spacing:4.5px; color:#9a7e3a; text-transform:uppercase;
    margin-bottom:1.5rem; opacity:.75;
}
.ay-hero-bg-text {
    font-family:'IM Fell English',serif;
    font-size: clamp(4rem,10vw,7.5rem);
    color:#c8a850; opacity:.15; line-height:1;
    margin-bottom:-.8rem; pointer-events:none;
    user-select:none;
}
.ay-hero-h1 {
    font-family:'IM Fell English',serif;
    font-size: clamp(2.4rem,5.5vw,4.5rem);
    color:#f0e2b8; font-weight:400; line-height:1.12;
    margin:0 0 .2rem;
}
.ay-hero-h1 em { color:#c8a850; font-style:italic; }
.ay-hero-sub {
    font-size:1.05rem; font-weight:300; color:#7a6230;
    max-width:540px; line-height:1.7; margin:1rem auto 2.8rem;
}

/* ═══ SEARCH ROW ═══ */
/* Controlled via native streamlit columns now */

/* ═══ ANALYSE BUTTON ═══ */
.ay-analyse-btn .stButton > button {
    background: linear-gradient(135deg, #c8a850, #a07828) !important;
    color: #08080a !important; border:none !important;
    font-family:'JetBrains Mono',monospace !important;
    font-size:.72rem !important; font-weight:500 !important;
    letter-spacing:1.5px !important; text-transform:uppercase !important;
    padding:.78rem 1.6rem !important; border-radius:6px !important;
    height:auto !important; white-space:nowrap !important;
    transition: opacity .2s !important;
}
.ay-analyse-btn .stButton > button:hover { opacity:.88 !important; }

/* ═══ STATS ═══ */
.ay-stats {
    display:flex; align-items:center; justify-content:center;
    flex-wrap:wrap; gap:0;
    border-top:1px solid rgba(200,170,80,.1);
    padding:1.5rem 0 0;
    max-width:660px; width:100%; margin:0 auto;
}
.ay-stat { text-align:center; padding:0 2.2rem; }
.ay-stat-n {
    font-family:'IM Fell English',serif; font-size:1.7rem;
    font-weight:400; color:#d4b060; line-height:1;
}
.ay-stat-l {
    font-family:'JetBrains Mono',monospace; font-size:.55rem;
    letter-spacing:2px; color:#3e3010; text-transform:uppercase;
    margin-top:.2rem;
}
.ay-stat-sep { width:1px; height:32px; background:rgba(200,170,80,.1); }

/* ═══ STATUS BAR ═══ */
.ay-status {
    margin:.4rem 4rem .6rem;
    padding:.65rem 1.6rem;
    background:#0e0d09;
    border:1px solid rgba(200,170,80,.13);
    border-radius:8px;
    display:flex; align-items:center; justify-content:space-between;
    gap:1rem; flex-wrap:wrap;
}
.ay-status-label { font-family:'JetBrains Mono',monospace; font-size:.58rem; letter-spacing:2.5px; color:#3e3010; text-transform:uppercase; margin-bottom:.15rem; }
.ay-status-q { font-style:italic; color:#c8a850; font-size:1rem; }
.ay-status-tags { display:flex; gap:.4rem; }
.ay-stag { background:rgba(200,170,80,.09); border:1px solid rgba(200,170,80,.2); color:#7a6230; padding:.16rem .55rem; border-radius:4px; font-family:'JetBrains Mono',monospace; font-size:.6rem; letter-spacing:.8px; }

/* ═══ TWO-PANEL RESULTS ═══ */
.ay-results { display:flex; border-top:1px solid rgba(200,170,80,.1); min-height:85vh; padding: 0; }
.ay-left { width:320px; min-width:300px; flex-shrink:0; background:#0e0d09; border-right:1px solid rgba(200,170,80,.09); padding:1.8rem 1.6rem; }
.ay-right { flex:1; min-width:0; background:#0b0a07; padding:1.8rem 2.5rem; }

/* Panel headers */
.ay-phdr { display:flex; align-items:center; justify-content:space-between; margin-bottom:1.3rem; }
.ay-plbl { font-family:'JetBrains Mono',monospace; font-size:.6rem; letter-spacing:2.5px; color:#6a5828; text-transform:uppercase; font-weight:700;}
.ay-pbadge { font-family:'JetBrains Mono',monospace; font-size:.6rem; letter-spacing:.8px; color:#c8a850; padding:.15rem .5rem; border-radius:4px; background:rgba(200,170,80,.1); border:1px solid rgba(200,170,80,.22); }

/* Left Panel specifics */
.ay-dis-name { font-family:'IM Fell English',serif; font-size:3.2rem; color:#e0bf60; font-weight:400; line-height:1; margin-bottom:.2rem; }
.ay-dis-t2 { font-size:1.1rem; color:#8a7238; margin-bottom:1.5rem; font-style:italic; border-bottom: 1px solid rgba(200,170,80,.1); padding-bottom: 1.5rem;}
.ay-slbl { font-family:'JetBrains Mono',monospace; font-size:.65rem; font-weight:700; letter-spacing:2px; text-transform:uppercase; color:#c8a850; margin-bottom:.6rem; margin-top:.5rem; }

/* Feature tags */
.ay-ftags { display:flex; flex-wrap:wrap; gap:.4rem; margin:.4rem 0 1.5rem; }
.ay-ftag { font-family:'JetBrains Mono',monospace; font-size:.65rem; font-weight:700; color:#e0bf60; background:rgba(200,170,80,.1); border:1px solid rgba(200,170,80,.25); padding:.25rem .65rem; border-radius:4px; }

/* Verse list UI fix */
.ay-div { height:1px; background:rgba(200,170,80,.08); margin:1.5rem 0 1rem; }
.ay-vitem-wrap { margin-bottom: .8rem; padding:.5rem; border: 1px solid transparent; border-radius:6px; transition: all .2s; }
.ay-vitem-wrap.on { background:rgba(200,170,80,.06); border-color:rgba(200,170,80,.2); }
.ay-vnum { font-family:'JetBrains Mono',monospace; font-size:.65rem; color:#6a5828; font-weight:700;}
.ay-vid { font-family:'JetBrains Mono',monospace; font-size:.75rem; color:#c8a850; margin-bottom:.2rem; font-weight:700;}
.ay-vprev { font-size:.9rem; color:#8a7238; line-height:1.4; margin-bottom: .6rem; }

/* ═══ VERSE VIEWER ═══ */
.ay-vv-hdr { display:flex; align-items:center; justify-content:space-between; margin-bottom:1rem; }
.ay-bc { display:flex; align-items:center; gap:.4rem; font-family:'JetBrains Mono',monospace; font-size:.62rem; color:#6a5828; text-transform:uppercase; letter-spacing:1px; }
.ay-bc-sep { opacity:.5; }
.ay-bc-cur { color:#a08848; font-weight:700;}
.ay-vid-badge { font-family:'JetBrains Mono',monospace; font-size:.68rem; font-weight:700; color:#c8a850; background:rgba(200,170,80,.09); border:1px solid rgba(200,170,80,.22); padding:.18rem .65rem; border-radius:4px; }

/* verse nav row */
.ay-vnav { display:flex; align-items:center; justify-content:space-between; padding:.55rem 0; border-top:1px solid rgba(200,170,80,.07); border-bottom:1px solid rgba(200,170,80,.07); margin:.8rem 0 1.3rem; }
.ay-vnav-info { font-family:'JetBrains Mono',monospace; font-size:.6rem; color:#6a5828; letter-spacing:1.5px; text-transform:uppercase;}

/* verse text panels */
.ay-v-dev { font-size:2rem; color:#f0e2b8; line-height:1.65; padding:1.1rem 0; }
.ay-v-iast { font-style:italic; font-size:1.15rem; color:#d4b870; line-height:1.85; padding:1.1rem 0; }
.ay-v-eng { font-size:1.1rem; color:#a0885a; line-height:1.8; padding:1.1rem 0; }
.ay-v-nm { font-size:.9rem; color:#4a3c18; font-style:italic; padding:1.1rem 0; }

/* ═══ SECTION CARDS (DETAILS/SUMMARY) ═══ */
details.ay-card { background:#0e0d09; border:1px solid rgba(200,170,80,.1); border-radius:8px; margin-bottom:1rem; }
details.ay-card[open] { padding-bottom:1.5rem; }
summary.ay-card-hdr {
    display:flex; align-items:center; justify-content:space-between; padding:1.2rem 1.5rem;
    cursor:pointer; list-style:none; outline:none;
}
summary.ay-card-hdr::-webkit-details-marker { display:none; }
.ay-card-ttl { font-family:'JetBrains Mono',monospace; font-size:.65rem; font-weight:700; letter-spacing:2px; text-transform:uppercase; color:#a08848; display:flex; align-items:center; gap:.5rem; }
.ay-emoji-icon { font-size: 1.3rem; margin-right: .2rem; }
.ay-card-body { padding: 0 1.5rem; }
.ay-card-tag { font-family:'JetBrains Mono',monospace; font-size:.58rem; font-weight:700; letter-spacing:1px; }

/* Tags */
.tag-green { color:#60aa70; background:rgba(90,160,90,.09); border:1px solid rgba(90,160,90,.2); padding:.15rem .5rem; border-radius:4px; }
.tag-gold  { color:#c8a850; background:rgba(200,170,80,.09); border:1px solid rgba(200,170,80,.2); padding:.15rem .5rem; border-radius:4px; }
.tag-blue  { color:#5090b8; background:rgba(70,130,180,.09); border:1px solid rgba(70,130,180,.2); padding:.15rem .5rem; border-radius:4px; }

.ay-intro-text { font-size:.98rem; color:#8a7238; line-height:1.75; }
.ay-btags { display:flex; gap:.4rem; margin-bottom:.8rem; flex-wrap:wrap; }
.ay-btag { font-family:'JetBrains Mono',monospace; font-size:.58rem; letter-spacing:.8px; color:#8a7238; background:rgba(200,170,80,.07); border:1px solid rgba(200,170,80,.15); padding:.12rem .5rem; border-radius:3px; }

/* Numbered points */
.ay-npt { display:flex; gap:.8rem; margin-bottom:.85rem; align-items:flex-start; }
.ay-nnum { width:24px; height:24px; border-radius:50%; flex-shrink:0; background:rgba(200,170,80,.08); border:1px solid rgba(200,170,80,.2); display:flex; align-items:center; justify-content:center; font-family:'JetBrains Mono',monospace; font-size:.55rem; color:#c8a850; font-weight:700; margin-top:2px; }
.ay-ntxt { font-size:.98rem; color:#8a7238; line-height:1.65; }

/* Pathya/Apathya (Not collapsible for immediate visibility usually, but styled consistently) */
.ay-pa-div { background:#0e0d09; border:1px solid rgba(200,170,80,.1); border-radius:8px; padding:1.2rem 1.5rem; margin-bottom:1rem; }
.ay-pa-hdr { display:flex; align-items:center; margin-bottom:.85rem; }
.ay-pa-hdr .ay-card-ttl { font-family:'JetBrains Mono',monospace; font-size:.65rem; font-weight:700; letter-spacing:2px; text-transform:uppercase; color:#a08848; display:flex; align-items:center; gap:.5rem; }
.ay-pa-grid { display:grid; grid-template-columns:1fr 1fr; gap:.8rem; margin-top:.4rem; }
.ay-pa { background:#0b0a07; border-radius:8px; padding:.9rem 1.1rem; }
.ay-pa.p { border:1px solid rgba(80,150,80,.17); }
.ay-pa.a { border:1px solid rgba(170,70,50,.17); }
.ay-pa-t { font-family:'JetBrains Mono',monospace; font-size:.6rem; letter-spacing:2px; text-transform:uppercase; margin-bottom:.6rem; font-weight:700;}
.ay-pa-t.p { color:#60aa70; }
.ay-pa-t.a { color:#c07050; }
.ay-pa-item { display:flex; gap:.4rem; font-size:.95rem; color:#8a7238; margin-bottom:.32rem; line-height:1.45; align-items:flex-start; }
.pa-dot-p { color:#60aa70; flex-shrink:0; font-weight:700;}
.pa-dot-a { color:#c07050; flex-shrink:0; font-weight:700;}

/* ═══ TABS OVERRIDE ═══ */
div[data-testid="stTabs"] [data-baseweb="tab-list"] { background:transparent !important; border-bottom:1px solid rgba(200,170,80,.12) !important; gap:0 !important; }
div[data-testid="stTabs"] [data-baseweb="tab"] { background:transparent !important; color:#5a4c28 !important; font-family:'JetBrains Mono',monospace !important; font-size:.65rem !important; letter-spacing:2.5px !important; text-transform:uppercase !important; padding:.5rem 1.2rem !important; border-radius:0 !important; border-bottom:2px solid transparent !important; }
div[data-testid="stTabs"] [aria-selected="true"] { color:#c8a850 !important; border-bottom:2px solid #c8a850 !important; font-weight:700 !important;}
div[data-testid="stTabs"] [data-baseweb="tab-panel"] { background:transparent !important; padding:0 !important; }

/* ═══ DEFAULT BUTTONS ═══ */
.stButton > button {
    background: transparent !important;
    border: 1px solid rgba(200,170,80,.25) !important;
    color: #c8a850 !important;
    font-family: 'JetBrains Mono', monospace !important;
    font-size: .65rem !important; font-weight: 700 !important; letter-spacing: 1.5px !important; text-transform: uppercase !important;
    padding: .45rem 1rem !important; border-radius: 6px !important;
    transition: all .15s !important;
}
.stButton > button:hover { background: rgba(200,170,80,.1) !important; border-color: rgba(200,170,80,.45) !important; }
.stButton > button:disabled { opacity: .3 !important; cursor: not-allowed !important; }

/* Select Button Specifically */
.sel-btn .stButton > button { font-size: .6rem !important; letter-spacing: 1px !important; background: rgba(200,170,80,.05) !important;}

/* ═══ FOOTER / DISCLAIMER ═══ */
.ay-footer { margin:2rem 4rem 1.5rem; padding:.85rem 1.5rem; background:#0e0d09; border:1px solid rgba(200,170,80,.1); border-radius:8px; text-align:center; font-size:.9rem; color:#4a3c18; }
.ay-footer strong { color:#8a7238; }

/* ═══ EMPTY STATE ═══ */
.ay-empty { text-align:center; padding:1.5rem; font-family:'JetBrains Mono',monospace; font-size:.63rem; letter-spacing:2px; color:#4a3c18; text-transform:uppercase; margin-top:2rem;}
</style>
""", unsafe_allow_html=True)

# ── NAVBAR ──────────────────────────────────────────────────────────────────
nav_links = ""
if page_param == "explore":
    nav_links = """<a href="?page=home" class="ay-nav-lnk" target="_self">Ask Charaka</a>
<span class="ay-nav-badge">Charaka Samhita · 8,002 Verses</span>"""
else:
    nav_links = """<a href="?page=explore" class="ay-nav-lnk" target="_self">Explore</a>
<span class="ay-nav-badge">Charaka Samhita · 8,002 Verses</span>"""


st.markdown(f"""
<div class="ay-nav">
  <a href="?page=home" class="ay-nav-left" target="_self">
    <div class="ay-logo-box">आ</div>
    <span class="ay-brand">AyurVedaAI</span>
  </a>
  <div class="ay-nav-links">
    {nav_links}
  </div>
</div>
""", unsafe_allow_html=True)

# ── EXPLORE PAGE ─────────────────────────────────────────────────────────────
if page_param == "explore":
    st.markdown("""
    <div style="padding: 4rem; max-width: 900px; margin: 0 auto; color: #a0885a;">
        <h1 style="font-family: 'IM Fell English', serif; font-size: 3.5rem; color: #f0e2b8; margin-bottom: 1rem;">About AyurVedaAI</h1>
        <p style="font-size: 1.15rem; line-height: 1.8; margin-bottom: 2rem;">
            AyurVedaAI is an advanced ancient knowledge retrieval system designed to bridge the gap between
            classical Sanskrit wisdom and modern computational intelligence. By mapping natural language
            symptoms to the precise verses of the <em>Charaka Samhita</em>, it empowers researchers, practitioners,
            and scholars to navigate 8,002 foundational Ayurvedic texts with unprecedented semantic accuracy.
        </p>
        <h2 style="font-family: 'IM Fell English', serif; font-size: 2rem; color: #d4b870; margin-top: 2rem; border-bottom: 1px solid rgba(200,170,80,0.2); padding-bottom: 0.5rem; margin-bottom: 1rem;">Project Report Overview</h2>
        <ul style="font-size: 1.1rem; line-height: 2;">
            <li><strong>Data Foundation:</strong> A meticulously curated dataset encompassing all 8 Sthanas and 120 Chapters of the Charaka Samhita.</li>
            <li><strong>Vector Embeddings:</strong> Utilizing SentenceTransformers (<code>all-MiniLM-L6-v2</code>) to create 384-dimensional dense vectors for semantic understanding.</li>
            <li><strong>Exact Search:</strong> Backed by FAISS <code>IndexFlatL2</code>, supporting exact nearest-neighbor inferences across the corpus.</li>
            <li><strong>Hybrid Scoring:</strong> Combining deep semantic similarity with domain-specific keyword boosting for authoritative retrieval.</li>
            <li><strong>Scholarly Context:</strong> Delivering 19 rich verse metadata fields, including Devanagari, IAST, English translation, Tattva Vimarsha, and Vidhi Vimarsha.</li>
        </ul>
    </div>
    """, unsafe_allow_html=True)
    st.stop()

# ── HOME PAGE ────────────────────────────────────────────────────────────────

# HERO
st.markdown("""
<div class="ay-hero">
  <div class="ay-hero-eyebrow">Charaka Samhita · Sanskrit Medical Intelligence</div>
  <div class="ay-hero-bg-text">चरकसंहिता</div>
  <h1 class="ay-hero-h1">Ancient Wisdom,<br><em>Modern Intelligence</em></h1>
  <p class="ay-hero-sub">
    Query 8,002 verses from the Charaka Samhita using natural language.<br>
    Disease predictions · Dosha analysis · Sanskrit verses · FAISS semantic search.
  </p>
</div>
""", unsafe_allow_html=True)

# SEARCH BOX
sc1, sc2, sc3, sc4 = st.columns([1.5, 6.5, 1.5, 2.5])
with sc2:
    pq_val = st.session_state.get("pq", "")
    query  = st.text_input("q", value=pq_val, placeholder="e.g. fever with burning thirst and restlessness...", label_visibility="collapsed", key="qi")
with sc3:
    st.markdown('<div class="ay-analyse-btn">', unsafe_allow_html=True)
    go = st.button("⊕ Analyse", use_container_width=True, key="go_btn")
    st.markdown('</div>', unsafe_allow_html=True)

# QUICK PRESETS
PRESETS = [
    "fever with burning thirst and restlessness",
    "severe joint pain and swelling in mornings",
    "excessive urination with sweet taste",
    "dry skin with intense itching",
    "breathlessness and cough with sputum"
]

with st.expander("▸  Quick Symptom Presets"):
    pc1, pc2, pc_cnt, pc3, pc4 = st.columns([1,1,10,1,1])
    
    def apply_preset(val):
        st.session_state.qi = val
        st.session_state.pq = val

    with pc_cnt:
        pre_tabs = st.columns(len(PRESETS), gap="small")
        for i, p in enumerate(PRESETS):
            with pre_tabs[i]:
                st.button(p[:25]+"...", help=p, key=f"pre_{i}", use_container_width=True, on_click=apply_preset, args=(p,))

# STATS
st.markdown("""
<div class="ay-stats">
  <div class="ay-stat"><div class="ay-stat-n">8,002</div><div class="ay-stat-l">Verses</div></div>
  <div class="ay-stat-sep"></div>
  <div class="ay-stat"><div class="ay-stat-n">120</div><div class="ay-stat-l">Chapters</div></div>
  <div class="ay-stat-sep"></div>
  <div class="ay-stat"><div class="ay-stat-n">8</div><div class="ay-stat-l">Sthanas</div></div>
  <div class="ay-stat-sep"></div>
  <div class="ay-stat"><div class="ay-stat-n">384</div><div class="ay-stat-l">Dim Vectors</div></div>
  <div class="ay-stat-sep"></div>
  <div class="ay-stat"><div class="ay-stat-n">51</div><div class="ay-stat-l">Data Fields</div></div>
</div>
""", unsafe_allow_html=True)

# ── TRIGGER ANALYSIS ──
if go and query.strip():
    st.session_state["pq"] = ""
    with st.spinner("Consulting ancient texts…"):
        try:
            r = requests.post(API_URL, json={"query": query}, timeout=60)
            if r.status_code == 200:
                d = r.json()
                if "error" not in d:
                    st.session_state.update({"data": d, "verse": 0, "lq": query})
                else:
                    st.error(f"⚠️ {d['error']}")
            else:
                st.error(f"Backend error {r.status_code}")
        except requests.exceptions.ConnectionError:
            st.error("❌ FastAPI not running — start it on port 8000.")
        except Exception as e:
            st.error(f"❌ {e}")

# ── RESULTS ──
data = st.session_state.get("data")
lq   = st.session_state.get("lq","")

if data and lq:
    results = data.get("results", [])
    predicted_dosha = data.get("dosha","")
    cv = min(st.session_state.get("verse",0), max(0,len(results)-1))

    # STATUS BAR
    st.markdown(f"""
    <div class="ay-status" style="margin: .4rem 0 .6rem;">
      <div>
        <div class="ay-status-label">Analysing Query</div>
        <div class="ay-status-q">"{esc(lq)}"</div>
      </div>
      <div class="ay-status-tags">
        <span class="ay-stag">FAISS top-{len(results)}</span>
        <span class="ay-stag">NLP ✓</span>
        <span class="ay-stag">Hybrid score ✓</span>
      </div>
    </div>
    """, unsafe_allow_html=True)

    # TWO-PANEL RESULTS
    L, R = st.columns([32, 68], gap="medium")

    # LEFT PANEL
    with L:
        st.markdown('<div class="ay-left">', unsafe_allow_html=True)
        if not results:
            st.warning("No results found.")
        else:
            r0 = results[cv]

            st.markdown(f"""
            <div class="ay-phdr">
              <span class="ay-plbl">🏥 Disease Prediction</span>
              <span class="ay-pbadge">⚡ Ensemble</span>
            </div>
            <div class="ay-dis-name">{esc(r0.get('disease','–'))}</div>
            <div class="ay-dis-t2">Predicted Dosha: <strong style="color:#c8a850; font-family:'JetBrains Mono', monospace; letter-spacing:1px; text-transform:uppercase;">{esc(predicted_dosha)}</strong></div>
            """, unsafe_allow_html=True)

            # Highlighting Top Symptom Features (properly aligned and bolder)
            tokens = [t for t in lq.replace(","," ").split() if len(t)>3][:6]
            if tokens:
                st.markdown('<div class="ay-slbl">Top Symptom Features</div>'
                            '<div class="ay-ftags">' +
                            "".join(f'<span class="ay-ftag">{esc(t)}</span>' for t in tokens) +
                            '</div>', unsafe_allow_html=True)

            st.markdown('<div class="ay-div"></div>', unsafe_allow_html=True)

            st.markdown(f"""
            <div class="ay-phdr">
              <span class="ay-plbl">🔍 Retrieved Verses</span>
              <span class="ay-pbadge">top {len(results)}</span>
            </div>
            """, unsafe_allow_html=True)

            # Custom Verse UI with Streamlit button proper alignment
            for i, rv in enumerate(results):
                on = "on" if i == cv else ""
                prev_txt = str(rv.get("meaning",""))[:65]
                if prev_txt and prev_txt != NM:
                    prev_txt += "…"
                else:
                    prev_txt = str(rv.get("disease",""))[:65]

                st.markdown(f"""
                <div class="ay-vitem-wrap {on}">
                  <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:.3rem;">
                    <div style="display:flex; gap:.5rem; align-items:center;">
                        <span class="ay-vnum">{i+1}</span>
                        <span class="ay-vid">{esc(rv.get('verse_id',''))}</span>
                    </div>
                  </div>
                  <div class="ay-vprev">{esc(prev_txt)}</div>
                """, unsafe_allow_html=True)

                st.markdown('<div class="sel-btn">', unsafe_allow_html=True)
                if st.button("Select", key=f"vbtn{i}", use_container_width=True):
                    st.session_state["verse"] = i; st.rerun()
                st.markdown('</div></div>', unsafe_allow_html=True)

        st.markdown('</div>', unsafe_allow_html=True)

    # RIGHT PANEL
    with R:
        st.markdown('<div class="ay-right">', unsafe_allow_html=True)
        if results:
            r = results[cv]
            sthana = r.get("sthana",""); ch = r.get("chapter_number",""); vn = r.get("verse_number","")
            vid = r.get("verse_id","N/A")

            # Header
            st.markdown(f"""
            <div class="ay-vv-hdr">
              <div class="ay-bc">
                <span>{esc(sthana) or 'Sthana'}</span>
                <span class="ay-bc-sep">/</span>
                <span>Chapter {esc(ch)}</span>
                <span class="ay-bc-sep">/</span>
                <span class="ay-bc-cur">Verse {esc(vn)}</span>
              </div>
              <span class="ay-vid-badge">{esc(vid)}</span>
            </div>
            """, unsafe_allow_html=True)

            # Tabs
            t_dev, t_iast, t_eng = st.tabs(["DEVANAGARI","IAST","ENGLISH"])
            def vtext(val, css):
                v = r.get(val,"")
                if v and v != NM: return f'<div class="{css}">{esc(v)}</div>'
                return f'<div class="ay-v-nm">{NM}</div>'
            with t_dev:  st.markdown(vtext("sanskrit","ay-v-dev"),  unsafe_allow_html=True)
            with t_iast: st.markdown(vtext("iast","ay-v-iast"), unsafe_allow_html=True)
            with t_eng:  st.markdown(vtext("meaning","ay-v-eng"), unsafe_allow_html=True)

            # Next/Prev
            st.markdown('<div class="ay-vnav">', unsafe_allow_html=True)
            nc1, nc2, nc3 = st.columns([2, 6, 2])
            with nc1:
                if st.button("← Previous", key="prev", disabled=(cv==0), use_container_width=True):
                    st.session_state["verse"] = cv-1; st.rerun()
            with nc2:
                st.markdown(f'<div style="text-align:center; padding-top:.5rem;"><span class="ay-vnav-info">Result {cv+1} of {len(results)}</span></div>', unsafe_allow_html=True)
            with nc3:
                if st.button("Next →", key="nxt", disabled=(cv>=len(results)-1), use_container_width=True):
                    st.session_state["verse"] = cv+1; st.rerun()
            st.markdown('</div>', unsafe_allow_html=True)

            # Helpers for Dropdowns
            def html_expander(title, tag_cls, tag_text, icon, content_html, open_state=False):
                opn = "open" if open_state else ""
                return f"""
                <details class="ay-card" {opn}>
                  <summary class="ay-card-hdr">
                    <span class="ay-card-ttl"><span class="ay-emoji-icon">{icon}</span> {title}</span>
                    <span class="ay-card-tag {tag_cls}">{tag_text}</span>
                  </summary>
                  <div class="ay-card-body">
                    {content_html}
                  </div>
                </details>
                """

            # Introduction
            intro = r.get("introduction",""); abstr = r.get("abstract","")
            body = intro if (intro and intro != NM) else abstr
            if not body or body == NM: body = f'<span style="color:#4a3c18;font-style:italic">{NM}</span>'
            intro_html = f"""
              <div class="ay-btags">
                <span class="ay-btag">{esc(sthana).upper()}</span>
                <span class="ay-btag">{esc(r.get('chapter',''))[:50]}</span>
              </div>
              <div class="ay-intro-text">{esc(body) if "span" not in body else body}</div>
            """
            st.markdown(html_expander("Chapter Introduction", "tag-green", f"{esc(sthana)} — Ch. {esc(ch)}", "📖", intro_html, open_state=False), unsafe_allow_html=True)

            # Tattva Vimarsha
            tv = parse_list(r.get("tattva_vimarsha",""))
            tv_html = ""
            if tv:
                for i,pt in enumerate(tv, 1):
                    tv_html += f'<div class="ay-npt"><div class="ay-nnum">{i}</div><div class="ay-ntxt">{esc(pt)}</div></div>'
            else:
                tv_html = f'<div style="color:#4a3c18;font-style:italic;font-size:.95rem">{NM}</div>'
            st.markdown(html_expander("Tattva Vimarsha", "tag-gold", "Fundamental Principles", "🧘", tv_html, open_state=False), unsafe_allow_html=True)

            # Vidhi Vimarsha
            vv = parse_list(r.get("vidhi_vimarsha",""))
            vv_html = ""
            if vv:
                for i,pt in enumerate(vv, 1):
                    vv_html += f'<div class="ay-npt"><div class="ay-nnum">{i}</div><div class="ay-ntxt">{esc(pt)}</div></div>'
            else:
                vv_html = f'<div style="color:#4a3c18;font-style:italic;font-size:.95rem">{NM}</div>'
            st.markdown(html_expander("Vidhi Vimarsha", "tag-blue", "Applied Clinical Information", "⚖️", vv_html, open_state=False), unsafe_allow_html=True)

            # Treatment (Not collapsible, crucial info)
            trx = r.get("treatment","")
            st.markdown(f"""
            <div class="ay-pa-div">
              <div class="ay-pa-hdr">
                <span class="ay-card-ttl"><span class="ay-emoji-icon">💊</span> Herbal Treatment</span>
                <span class="ay-card-tag tag-gold" style="margin-left:auto">Therapeutic Protocol</span>
              </div>
              <div class="ay-intro-text">{esc(trx) if trx and trx!=NM else f'<span style="color:#4a3c18;font-style:italic">{NM}</span>'}</div>
            </div>
            """, unsafe_allow_html=True)

            # Assign Dynamic Emojis Function
            def get_emoji_for_diet(word):
                w = word.lower()
                if any(x in w for x in ['milk', 'ksheer']): return '🥛'
                if any(x in w for x in ['water', 'jala', 'pani']): return '💧'
                if any(x in w for x in ['rice', 'shali', 'odana']): return '🍚'
                if any(x in w for x in ['alcohol', 'wine', 'madya', 'sura']): return '🍷'
                if any(x in w for x in ['ghee', 'ghrita', 'butter']): return '🧈'
                if any(x in w for x in ['meat', 'mamsa', 'flesh']): return '🥩'
                if any(x in w for x in ['fish', 'matsya']): return '🐟'
                if any(x in w for x in ['fruit', 'phala']): return '🍎'
                if any(x in w for x in ['veg', 'shaka']): return '🥬'
                if any(x in w for x in ['wheat', 'yava', 'barley', 'godhuma']): return '🌾'
                if any(x in w for x in ['curd', 'yogurt', 'dahi', 'takra', 'buttermilk']): return '🥣'
                if any(x in w for x in ['honey', 'madhu']): return '🍯'
                if any(x in w for x in ['oil', 'taila']): return '🛢️'
                if any(x in w for x in ['sleep', 'nidra']): return '😴'
                if any(x in w for x in ['exercise', 'vyayama']): return '🏃'
                if any(x in w for x in ['sun', 'atapa']): return '☀️'
                if any(x in w for x in ['cold', 'sheeta']): return '❄️'
                if any(x in w for x in ['hot', 'ushna', 'heat']): return '🔥'
                return '🔸'

            # Pathya/Apathya (Not collapsible)
            def pa_html(raw, is_pathya=True):
                items = parse_list(raw)
                dot_cls = 'pa-dot-p' if is_pathya else 'pa-dot-a'
                if items:
                    html_arr = []
                    for it in items[:6]:
                        emj = get_emoji_for_diet(it)
                        html_arr.append(f'<div class="ay-pa-item"><span class="{dot_cls}">{emj}</span>{esc(it)}</div>')
                    return "".join(html_arr)
                if raw and raw != NM:
                    emj = get_emoji_for_diet(raw)
                    return f'<div class="ay-pa-item"><span class="{dot_cls}">{emj}</span>{esc(raw)}</div>'
                return f'<div style="color:#4a3c18;font-style:italic;font-size:.9rem">{NM}</div>'

            st.markdown(f"""
            <div class="ay-pa-div">
              <div class="ay-pa-hdr"><span class="ay-card-ttl"><span class="ay-emoji-icon">🥗</span> Dietary Guidelines</span></div>
              <div class="ay-pa-grid">
                <div class="ay-pa p"><div class="ay-pa-t p">✓ Pathya (Beneficial)</div>{pa_html(r.get('pathya',''), True)}</div>
                <div class="ay-pa a"><div class="ay-pa-t a">✗ Apathya (Avoid)</div>{pa_html(r.get('apathya',''), False)}</div>
              </div>
            </div>
            """, unsafe_allow_html=True)

        st.markdown('</div>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

    # Footer
    st.markdown("""
    <div class="ay-footer">
      ⚕️ <strong>Medical Disclaimer:</strong> This tool is for educational and research purposes only. Always consult a qualified Ayurvedic practitioner.
    </div>
    """, unsafe_allow_html=True)

else:
    st.markdown('<div class="ay-empty">Enter symptoms above and run an analysis</div>', unsafe_allow_html=True)