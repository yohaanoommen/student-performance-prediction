"""Design system for EduPredict AI: CSS, HTML components, icons and Plotly theme.

Every piece of user-supplied text passed to these helpers is HTML-escaped.
"""

from html import escape

import streamlit as st

NAVY = "#0f1b4c"
NAVY_2 = "#1b2a6b"
ROYAL = "#2f4bdb"
VIOLET = "#7c3aed"
LAVENDER = "#ede9fe"
INK = "#1d2545"
MUTED = "#5b6488"
SURFACE = "#ffffff"
BG = "#f5f6fc"

RISK_COLORS = {"High Risk": "#e11d48", "Moderate Risk": "#f59e0b", "Low Risk": "#10b981"}
PERF_COLORS = {"Low": "#e11d48", "Average": "#6366f1", "High": "#10b981"}
SEQ = [ROYAL, VIOLET, "#06b6d4", "#a855f7", "#3b82f6", "#ec4899"]

# Lucide-style icons (24x24, stroke-based).
_ICONS = {
    "users": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
    "book": '<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/>',
    "gauge": '<path d="m12 14 4-4"/><path d="M3.34 19a10 10 0 1 1 17.32 0"/>',
    "alert": '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3"/><path d="M12 9v4"/><path d="M12 17h.01"/>',
    "shield": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10"/>',
    "check": '<path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><path d="m9 11 3 3L22 4"/>',
    "trend": '<path d="m22 7-8.5 8.5-5-5L2 17"/><path d="M16 7h6v6"/>',
    "layers": '<path d="m12 2 10 5-10 5L2 7z"/><path d="m2 17 10 5 10-5"/><path d="m2 12 10 5 10-5"/>',
    "target": '<circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/>',
    "cap": '<path d="M22 10 12 5 2 10l10 5 10-5z"/><path d="M6 12v5c3 3 9 3 12 0v-5"/>',
    "spark": '<path d="M12 3l1.9 5.8L20 10l-6.1 1.2L12 17l-1.9-5.8L4 10l6.1-1.2z"/>',
    "heart": '<path d="M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7z"/>',
    "inbox": '<path d="M22 12h-6l-2 3h-4l-2-3H2"/><path d="M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z"/>',
    "search": '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
    "lock": '<rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
    "chart": '<path d="M3 3v18h18"/><path d="M18 17V9"/><path d="M13 17V5"/><path d="M8 17v-3"/>',
}


def icon(name, size=20, color="currentColor"):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 24 24" '
        f'fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round" '
        f'stroke-linejoin="round" aria-hidden="true">{_ICONS.get(name, _ICONS["spark"])}</svg>'
    )


def html(markup):
    st.markdown(markup, unsafe_allow_html=True)


CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

:root {{
  --navy:{NAVY}; --navy2:{NAVY_2}; --royal:{ROYAL}; --violet:{VIOLET}; --lavender:{LAVENDER};
  --ink:{INK}; --muted:{MUTED}; --bg:{BG}; --surface:{SURFACE};
  --radius:18px; --shadow:0 1px 2px rgba(16,24,64,.05), 0 8px 24px -8px rgba(31,41,120,.14);
  --shadow-hover:0 2px 4px rgba(16,24,64,.06), 0 18px 40px -12px rgba(60,50,190,.28);
}}
html, body, .stApp, .stApp p, .stApp label, .stApp input, .stApp textarea, .stApp h1, .stApp h2,
.stApp h3, .stApp h4, .stApp li, .stApp button, .stApp [data-testid="stMarkdownContainer"],
.stApp [data-baseweb="select"], .stApp [data-baseweb="tab"] {{
  font-family: 'Plus Jakarta Sans', 'Segoe UI', system-ui, -apple-system, sans-serif;
}}
.stApp [data-testid="stIconMaterial"], .stApp span[class*="material-symbols"] {{
  font-family: 'Material Symbols Rounded' !important;
}}
.stApp {{
  background:
    radial-gradient(1200px 500px at 100% -10%, rgba(124,58,237,.08), transparent 60%),
    radial-gradient(900px 400px at -10% 0%, rgba(47,75,219,.07), transparent 60%),
    var(--bg);
  color: var(--ink);
}}
[data-testid="stHeader"] {{ background: transparent; }}
#MainMenu, footer, [data-testid="stDecoration"] {{ visibility: hidden; height: 0; }}
.block-container {{ padding-top: 2rem; padding-bottom: 3rem; max-width: 1280px; }}
h1, h2, h3, h4 {{ color: var(--ink); letter-spacing: -.02em; }}
* {{ overflow-wrap: anywhere; }}

/* ---------- Sidebar ---------- */
[data-testid="stSidebar"] {{
  background: linear-gradient(180deg, var(--navy) 0%, #1a1f5e 55%, #2a1a6e 100%);
  border-right: none;
}}
[data-testid="stSidebar"] * {{ color: #e6e9ff; }}
[data-testid="stSidebar"] .stButton > button {{
  justify-content: flex-start; background: transparent; border: 1px solid transparent;
  color: #cfd5ff; font-weight: 600; border-radius: 12px; padding: .55rem .85rem;
  box-shadow: none; transition: background .18s ease, color .18s ease, transform .18s ease;
}}
[data-testid="stSidebar"] .stButton > button:hover {{
  background: rgba(255,255,255,.08); color: #fff; transform: translateX(2px);
}}
[data-testid="stSidebar"] .stButton > button[kind="primary"] {{
  background: linear-gradient(90deg, rgba(124,58,237,.9), rgba(47,75,219,.9));
  color: #fff; box-shadow: 0 8px 20px -8px rgba(124,58,237,.8);
}}
[data-testid="stSidebar"] .stButton > button p {{ color: inherit; }}
[data-testid="stSidebar"] .stButton > button > div {{ justify-content: flex-start; width: 100%; }}
.sb-brand {{ display:flex; align-items:center; gap:.7rem; padding:.3rem 0 1.1rem; }}
.sb-logo {{
  width:42px; height:42px; border-radius:12px; display:grid; place-items:center;
  background: linear-gradient(135deg, var(--violet), var(--royal));
  box-shadow: 0 8px 20px -6px rgba(124,58,237,.7);
}}
.sb-title {{ font-weight:800; font-size:1.12rem; color:#fff; line-height:1.1; }}
.sb-sub {{ font-size:.74rem; color:#aab3ff; }}
.sb-user {{
  margin-top:.4rem; padding:.85rem; border-radius:14px;
  background: rgba(255,255,255,.07); border:1px solid rgba(255,255,255,.1);
}}
.sb-user b {{ color:#fff; display:block; }}
.sb-user span {{ font-size:.78rem; color:#b9c0ff; }}
.sb-label {{ font-size:.7rem; letter-spacing:.12em; text-transform:uppercase; color:#8f98e8 !important;
  margin: 1.2rem 0 .35rem .3rem; font-weight:700; }}

/* ---------- Buttons ---------- */
.stButton > button, .stFormSubmitButton > button, .stDownloadButton > button {{
  border-radius: 12px; font-weight: 650; min-height: 2.75rem;
  transition: transform .16s ease, box-shadow .16s ease, background .16s ease;
}}
.stButton > button[kind="primary"], .stFormSubmitButton > button[kind="primary"] {{
  background: linear-gradient(100deg, var(--violet), var(--royal)); border: none; color: #fff;
  box-shadow: 0 10px 24px -10px rgba(91,60,230,.75);
}}
.stButton > button:hover, .stFormSubmitButton > button:hover {{ transform: translateY(-1px); }}
.stButton > button[kind="primary"]:hover, .stFormSubmitButton > button[kind="primary"]:hover {{
  box-shadow: 0 14px 30px -10px rgba(91,60,230,.9); color:#fff;
}}
button:focus-visible, input:focus-visible, [role="tab"]:focus-visible, [role="radio"]:focus-visible {{
  outline: 3px solid rgba(124,58,237,.55) !important; outline-offset: 2px;
}}

/* ---------- Forms, tabs, inputs ---------- */
[data-testid="stForm"] {{
  background: var(--surface); border: 1px solid #e7e9f6; border-radius: var(--radius);
  padding: 1.4rem 1.4rem 1rem; box-shadow: var(--shadow);
}}
[data-baseweb="input"], [data-baseweb="select"] > div {{ border-radius: 12px !important; }}
.stTabs [data-baseweb="tab-list"] {{ gap: .35rem; background:#eceefa; padding:.3rem; border-radius:14px; }}
.stTabs [data-baseweb="tab"] {{ border-radius: 10px; padding: .45rem 1rem; font-weight: 650; height:auto; }}
.stTabs [aria-selected="true"] {{ background: #fff; box-shadow: 0 2px 8px rgba(31,41,120,.12); color: var(--violet); }}
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] {{ display:none; }}
[data-testid="stVerticalBlockBorderWrapper"] > div > [data-testid="stVerticalBlock"] {{ gap: .9rem; }}
div[data-testid="stDataFrame"] {{ border-radius: 14px; overflow: hidden; border: 1px solid #e7e9f6; }}
[data-testid="stPlotlyChart"] {{
  background: var(--surface); border-radius: var(--radius); border: 1px solid #e7e9f6;
  box-shadow: var(--shadow); padding: .4rem .3rem; transition: box-shadow .2s ease;
}}
[data-testid="stPlotlyChart"]:hover {{ box-shadow: var(--shadow-hover); }}
[data-testid="stExpander"] details {{ border-radius: 14px; border: 1px solid #e7e9f6; background: #fff; }}

/* ---------- Components ---------- */
@keyframes rise {{ from {{ opacity:0; transform: translateY(8px); }} to {{ opacity:1; transform:none; }} }}
.hero {{
  position:relative; overflow:hidden; border-radius: 24px; padding: 1.8rem 2rem; margin-bottom: 1.4rem;
  background: linear-gradient(120deg, var(--navy) 0%, #2b2f8f 52%, var(--violet) 100%);
  color:#fff; box-shadow: 0 24px 48px -24px rgba(40,30,140,.6); animation: rise .45s ease both;
}}
.hero::after {{
  content:""; position:absolute; right:-80px; top:-80px; width:280px; height:280px; border-radius:50%;
  background: radial-gradient(circle, rgba(255,255,255,.22), transparent 65%);
}}
.hero .eyebrow {{ font-size:.75rem; letter-spacing:.14em; text-transform:uppercase; color:#c7cdff; font-weight:700; }}
.hero h1 {{ color:#fff; font-size: clamp(1.5rem, 2.6vw, 2.2rem); margin:.3rem 0 .35rem; font-weight:800; }}
.hero p {{ color:#dfe3ff; margin:0; max-width: 70ch; }}
[data-testid="stHeaderActionElements"], .hero h1 a, .login-hero h1 a {{ display: none !important; }}
.hero .chips {{ margin-top: .9rem; display:flex; flex-wrap:wrap; gap:.45rem; }}
.chip {{ display:inline-flex; align-items:center; gap:.35rem; padding:.3rem .7rem; border-radius:999px;
  background: rgba(255,255,255,.14); border:1px solid rgba(255,255,255,.2); font-size:.8rem; color:#fff; }}

.grid {{ display:grid; gap: 1rem; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); margin-bottom: 1.1rem; }}
.grid.cols-3 {{ grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); }}
.card {{
  background: var(--surface); border: 1px solid #e7e9f6; border-radius: var(--radius);
  padding: 1.1rem 1.2rem; box-shadow: var(--shadow); animation: rise .45s ease both;
  transition: transform .2s ease, box-shadow .2s ease;
}}
.card:hover {{ transform: translateY(-3px); box-shadow: var(--shadow-hover); }}
.metric .top {{ display:flex; justify-content:space-between; align-items:center; }}
.metric .label {{ color: var(--muted); font-size:.82rem; font-weight:650; }}
.metric .ico {{ width:38px; height:38px; border-radius:11px; display:grid; place-items:center; }}
.metric .value {{ font-size: 1.85rem; font-weight: 800; color: var(--ink); margin-top:.45rem;
  font-variant-numeric: tabular-nums; letter-spacing:-.02em; }}
.metric .hint {{ color: var(--muted); font-size:.76rem; margin-top:.1rem; }}
.tone-violet .ico {{ background:#f1ebff; color: var(--violet); }}
.tone-blue .ico {{ background:#e8edff; color: var(--royal); }}
.tone-rose .ico {{ background:#ffe8ee; color:#e11d48; }}
.tone-amber .ico {{ background:#fff3dc; color:#d97706; }}
.tone-green .ico {{ background:#ddf8ee; color:#059669; }}
.tone-cyan .ico {{ background:#dcf6fb; color:#0891b2; }}

.section-title {{ display:flex; align-items:center; gap:.55rem; margin: 1.3rem 0 .7rem; }}
.section-title h3 {{ margin:0; font-size:1.15rem; font-weight:750; }}
.section-title .bar {{ width:6px; height:22px; border-radius:4px; background: linear-gradient(var(--violet), var(--royal)); }}
.section-sub {{ color: var(--muted); font-size:.88rem; margin: -.4rem 0 .8rem; }}

.badge {{ display:inline-flex; align-items:center; gap:.3rem; padding:.22rem .65rem; border-radius:999px;
  font-size:.75rem; font-weight:700; white-space:nowrap; }}
.badge.high {{ background:#ffe4ea; color:#be123c; }}
.badge.moderate {{ background:#fff1d6; color:#b45309; }}
.badge.low {{ background:#d9f7ea; color:#047857; }}
.badge.neutral {{ background:#eef0fb; color:#3b4572; }}

.result {{ text-align:center; padding: 1.5rem 1.2rem; }}
.result .big {{ font-size: 3.4rem; font-weight: 800; line-height:1; letter-spacing:-.03em;
  background: linear-gradient(100deg, var(--violet), var(--royal)); -webkit-background-clip:text;
  background-clip:text; color: transparent; font-variant-numeric: tabular-nums; }}
.result .of {{ color: var(--muted); font-weight:600; }}
.track {{ height: 10px; border-radius: 999px; background: #eceefa; overflow:hidden; margin:.9rem 0 .5rem; }}
.track > div {{ height:100%; border-radius:999px; background: linear-gradient(90deg, var(--violet), var(--royal));
  transition: width .6s ease; }}
.subject-card h4 {{ margin:0 0 .25rem; font-size:1rem; }}
.subject-card .row {{ display:flex; justify-content:space-between; align-items:center; gap:.5rem; flex-wrap:wrap; }}
.subject-card .mk {{ font-size:1.5rem; font-weight:800; font-variant-numeric: tabular-nums; }}
.subject-card .meta {{ color: var(--muted); font-size:.78rem; }}

.tip {{ display:flex; gap:.75rem; align-items:flex-start; padding:.8rem .9rem; border-radius:14px;
  background: #f7f5ff; border:1px solid #ebe5ff; margin-bottom:.55rem; }}
.tip .ti {{ color: var(--violet); flex: 0 0 auto; margin-top:.1rem; }}
.tip b {{ display:block; font-size:.84rem; color: var(--ink); }}
.tip span {{ font-size:.88rem; color:#3c456e; }}

.alert-card h4 {{ margin:.1rem 0; font-size:1rem; }}
.alert-card .sub {{ color: var(--muted); font-size:.8rem; }}
.alert-card ul {{ margin:.4rem 0 0 1.1rem; padding:0; font-size:.84rem; color:#36406a; }}
.alert-card .lbl {{ font-size:.7rem; letter-spacing:.08em; text-transform:uppercase; color: var(--muted);
  font-weight:700; margin-top:.6rem; }}
.alert-card.high {{ border-left: 5px solid #e11d48; }}
.alert-card.moderate {{ border-left: 5px solid #f59e0b; }}
.alert-card.low {{ border-left: 5px solid #10b981; }}

.empty {{ text-align:center; padding: 2.4rem 1.5rem; border: 1.5px dashed #cfd3f2; border-radius: 20px;
  background: rgba(255,255,255,.7); }}
.empty .ei {{ width:56px; height:56px; margin:0 auto .8rem; border-radius:16px; display:grid; place-items:center;
  background: var(--lavender); color: var(--violet); }}
.empty h4 {{ margin:0 0 .3rem; }}
.empty p {{ color: var(--muted); margin:0; }}

.note {{ font-size:.8rem; color: var(--muted); background:#f0f2fb; border-radius:12px; padding:.6rem .85rem;
  border:1px solid #e3e6f6; margin:.6rem 0; }}

/* ---------- Login ---------- */
.login-hero {{
  border-radius: 28px; padding: 2.4rem 2.2rem; min-height: 100%; color:#fff; position:relative; overflow:hidden;
  background: linear-gradient(150deg, var(--navy) 0%, #23288a 50%, #6d28d9 100%);
  box-shadow: 0 30px 60px -30px rgba(40,30,140,.7); animation: rise .5s ease both;
}}
.login-hero::before {{ content:""; position:absolute; width:340px; height:340px; border-radius:50%;
  right:-120px; bottom:-120px; background: radial-gradient(circle, rgba(167,139,250,.45), transparent 65%); }}
.login-hero h1 {{ color:#fff; font-size: clamp(2rem, 3.4vw, 2.8rem); font-weight:800; margin:1.2rem 0 .4rem; line-height:1.05; }}
.login-hero .tag {{ color:#d5d9ff; font-size:1.05rem; font-weight:600; }}
.login-hero .feat {{ display:flex; gap:.8rem; align-items:flex-start; margin-top:1.05rem; position:relative; }}
.login-hero .feat .fi {{ width:38px; height:38px; flex:0 0 38px; border-radius:11px; display:grid; place-items:center;
  background: rgba(255,255,255,.12); border:1px solid rgba(255,255,255,.18); }}
.login-hero .feat b {{ display:block; color:#fff; }}
.login-hero .feat span {{ color:#c9cfff; font-size:.88rem; }}
.login-title {{ font-size:1.5rem; font-weight:800; margin:.2rem 0 .1rem; }}
.login-sub {{ color: var(--muted); margin-bottom: 1rem; }}
.role-hint {{ font-size:.8rem; color: var(--muted); text-align:center; margin-top:.5rem; }}

@media (max-width: 768px) {{
  .block-container {{ padding-left: 1rem; padding-right: 1rem; padding-top: 1rem; }}
  .hero {{ padding: 1.3rem 1.2rem; }}
  .login-hero {{ padding: 1.6rem 1.3rem; }}
  .metric .value {{ font-size: 1.5rem; }}
}}
@media (prefers-reduced-motion: reduce) {{
  *, *::before, *::after {{ animation: none !important; transition: none !important; }}
}}
</style>
"""


def inject_css():
    html(CSS)


def hero(title, subtitle, eyebrow="", chips=()):
    chip_html = "".join(f'<span class="chip">{escape(str(c))}</span>' for c in chips)
    html(
        f'<div class="hero"><div class="eyebrow">{escape(eyebrow)}</div>'
        f'<h1>{escape(title)}</h1><p>{escape(subtitle)}</p>'
        f'{f"<div class=chips>{chip_html}</div>" if chip_html else ""}</div>'
    )


def metric_card(label, value, hint="", icon_name="spark", tone="violet"):
    return (
        f'<div class="card metric tone-{tone}"><div class="top"><span class="label">{escape(label)}</span>'
        f'<span class="ico">{icon(icon_name, 19)}</span></div>'
        f'<div class="value">{escape(str(value))}</div><div class="hint">{escape(hint)}</div></div>'
    )


def metric_grid(cards):
    html(f'<div class="grid">{"".join(cards)}</div>')


def section(title, subtitle=""):
    html(f'<div class="section-title"><span class="bar"></span><h3>{escape(title)}</h3></div>')
    if subtitle:
        html(f'<div class="section-sub">{escape(subtitle)}</div>')


def badge(text):
    t = str(text)
    kind = ("high" if t in ("High Risk", "Low") else
            "moderate" if t in ("Moderate Risk",) else
            "low" if t in ("Low Risk", "High") else "neutral")
    return f'<span class="badge {kind}">{escape(t)}</span>'


def empty_state(title, text, icon_name="inbox"):
    html(
        f'<div class="empty"><div class="ei">{icon(icon_name, 26)}</div>'
        f'<h4>{escape(title)}</h4><p>{escape(text)}</p></div>'
    )


def note(text):
    html(f'<div class="note">{escape(text)}</div>')


def progress(value):
    pct = max(0.0, min(100.0, float(value)))
    return f'<div class="track" role="progressbar" aria-valuenow="{pct:.0f}" aria-valuemin="0" aria-valuemax="100"><div style="width:{pct:.1f}%"></div></div>'


def style_fig(fig, height=340, legend=True):
    fig.update_layout(
        height=height,
        margin=dict(l=12, r=12, t=48, b=24),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Plus Jakarta Sans, Segoe UI, sans-serif", color=INK, size=12),
        title=dict(font=dict(size=15, color=INK), x=0.02, xanchor="left"),
        hoverlabel=dict(bgcolor="#ffffff", bordercolor="#d9dcf3", font=dict(color=INK)),
        showlegend=legend,
        legend=dict(orientation="h", yanchor="top", y=-0.26, xanchor="left", x=0, title=None),
        colorway=SEQ,
    )
    fig.update_xaxes(gridcolor="#eceefa", zerolinecolor="#e2e5f5", linecolor="#e2e5f5")
    fig.update_yaxes(gridcolor="#eceefa", zerolinecolor="#e2e5f5", linecolor="#e2e5f5")
    return fig


def short_subjects(fig, axis="x"):
    """Show compact subject names on a categorical subject axis (full name stays in hover)."""
    from src import config
    names = list(config.SUBJECT_SHORT)
    labels = [config.SUBJECT_SHORT[n] for n in names]
    if axis == "x":
        fig.update_xaxes(tickmode="array", tickvals=names, ticktext=labels, tickangle=0)
    else:
        fig.update_yaxes(tickmode="array", tickvals=names, ticktext=labels)
    return fig
