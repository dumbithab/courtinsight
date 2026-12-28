"""
CourtInsight - AI-Based Court Case Delay Analysis and Prioritization
Run with:  streamlit run app.py

Files in this project:
  app.py            the website (styling, charts, all pages, navigation)
  database.py       all SQLite code (add, edit, delete, CSV import, statistics)
  requirements.txt  libraries to install
  sample_cases.csv  fictional sample data
"""
import altair as alt
import pandas as pd
import streamlit as st

import database
import modules      # ADD THIS LINE
import html
import sqlite3
from datetime import date, datetime

import altair as alt
import pandas as pd
import streamlit as st

import database

# ======================================================================
# 1. STYLING (HTML and CSS)
# ======================================================================
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Libre+Baskerville:wght@400;700&family=Source+Sans+3:wght@400;500;600;700&display=swap');

:root {
  --ci-navy: #0B2A4A;
  --ci-blue: #1F5FA8;
  --ci-blue-soft: #2A6FBF;
  --ci-sky: #E8F1FB;
  --ci-line: #D6E2F0;
  --ci-ink: #12263F;
  --ci-muted: #5B6F87;
  --ci-serif: 'Libre Baskerville', Georgia, 'Times New Roman', serif;
  --ci-sans: 'Source Sans 3', 'Segoe UI', Roboto, Arial, sans-serif;
}

/* ---------- page basics ---------- */
.stApp { font-family: var(--ci-sans); color: var(--ci-ink); }
.block-container { padding-top: 2.2rem; padding-bottom: 3rem; max-width: 1180px; }
#MainMenu, footer { visibility: hidden; }
header[data-testid="stHeader"] { background: transparent; }
h1, h2, h3 { font-family: var(--ci-serif); color: var(--ci-navy); }

/* ---------- sidebar ---------- */
[data-testid="stSidebar"] { background: #FFFFFF; border-right: 1px solid var(--ci-line); }
.ci-brand { display: flex; align-items: center; gap: .75rem; padding: .9rem 1rem;
  background: var(--ci-navy); border-radius: 12px; margin-bottom: 1.2rem; }
.ci-brand-logo { font-size: 1.5rem; width: 2.6rem; height: 2.6rem; border-radius: 10px;
  background: rgba(255,255,255,.14); display: flex; align-items: center; justify-content: center; }
.ci-brand-name { font-family: var(--ci-serif); color: #FFFFFF; font-size: 1.2rem; font-weight: 700; line-height: 1.15; }
.ci-brand-tag { color: #B9D2EE; font-size: .78rem; }
[data-testid="stSidebar"] .stRadio label { padding: .55rem .8rem; border-radius: 10px; width: 100%; cursor: pointer; }
[data-testid="stSidebar"] .stRadio label:hover { background: var(--ci-sky); }
[data-testid="stSidebar"] .stRadio label:has(input:checked) { background: var(--ci-sky); font-weight: 700; }
.ci-sidebar-note { color: var(--ci-muted); font-size: .82rem; line-height: 1.45;
  margin-top: 1.6rem; padding-top: .9rem; border-top: 1px solid var(--ci-line); }

/* ---------- home hero ---------- */
.ci-hero { background: var(--ci-navy); color: #FFFFFF; border-radius: 16px;
  padding: 2.3rem 2.5rem; margin-bottom: 1.8rem; box-shadow: 0 10px 28px rgba(11,42,74,.22); }
.ci-hero-brand { display: flex; align-items: center; gap: 1rem; margin-bottom: .9rem; }
.ci-logo { font-size: 2rem; width: 3.4rem; height: 3.4rem; border-radius: 14px;
  background: rgba(255,255,255,.14); display: flex; align-items: center; justify-content: center; }
.ci-hero-name { font-family: var(--ci-serif); font-size: 2.5rem; font-weight: 700; color: #FFFFFF; line-height: 1.1; }
.ci-hero-title { font-size: 1.3rem; font-weight: 600; color: #CFE2F7; margin-bottom: .6rem; }
.ci-hero-sub { max-width: 62ch; color: #DCE9F8; line-height: 1.6; margin: 0; }
.ci-chips { margin-top: 1rem; }
.ci-chips span { display: inline-block; border: 1px solid rgba(255,255,255,.4); border-radius: 999px;
  padding: .2rem .85rem; margin: .3rem .5rem 0 0; font-size: .85rem; color: #E8F1FB; }

/* ---------- inner page header ---------- */
.ci-page-header { display: flex; align-items: center; gap: 1rem; margin-bottom: 1.2rem; }
.ci-page-icon { font-size: 1.6rem; width: 3.2rem; height: 3.2rem; border-radius: 12px; background: var(--ci-sky);
  display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
.ci-page-title { font-family: var(--ci-serif); font-size: 1.8rem; font-weight: 700; color: var(--ci-navy); line-height: 1.2; }
.ci-page-sub { color: var(--ci-muted); margin-top: .15rem; }

.ci-section { font-family: var(--ci-serif); font-size: 1.2rem; color: var(--ci-navy);
  margin: 1.8rem 0 .8rem; padding-bottom: .4rem; border-bottom: 2px solid var(--ci-sky); }

/* ---------- cards ---------- */
.ci-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap: 1rem; }
.ci-stat { background: #FFFFFF; border: 1px solid var(--ci-line); border-left: 5px solid var(--ci-blue);
  border-radius: 12px; padding: 1rem 1.1rem; display: flex; align-items: center; gap: .9rem;
  box-shadow: 0 2px 8px rgba(11,42,74,.06); }
.ci-stat-icon { font-size: 1.4rem; width: 2.8rem; height: 2.8rem; border-radius: 50%; background: var(--ci-sky);
  display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
.ci-stat-value { font-family: var(--ci-serif); font-size: 1.65rem; font-weight: 700; color: var(--ci-navy); line-height: 1.15; }
.ci-stat-label { color: var(--ci-muted); font-size: .9rem; }
.ci-card { background: #FFFFFF; border: 1px solid var(--ci-line); border-radius: 12px; padding: 1.1rem 1.2rem;
  box-shadow: 0 2px 8px rgba(11,42,74,.05); }
.ci-card-icon { font-size: 1.5rem; margin-bottom: .35rem; }
.ci-card-step { display: inline-block; font-size: .8rem; font-weight: 700; color: var(--ci-blue);
  background: var(--ci-sky); border-radius: 6px; padding: .1rem .55rem; margin-bottom: .45rem; }
.ci-card-title { font-weight: 700; color: var(--ci-navy); margin-bottom: .25rem; }
.ci-card-text { color: var(--ci-ink); font-size: .95rem; line-height: 1.55; }

/* ---------- badges, notices, tables ---------- */
.ci-badge { display: inline-block; padding: .15rem .75rem; border-radius: 999px; font-size: .8rem; font-weight: 600; }
.ci-badge-done { background: var(--ci-blue); color: #FFFFFF; }
.ci-badge-future { background: var(--ci-sky); color: var(--ci-blue); border: 1px dashed var(--ci-blue-soft); }
.ci-notice { background: var(--ci-sky); border-left: 5px solid var(--ci-blue); border-radius: 10px;
  padding: 1rem 1.2rem; line-height: 1.55; margin-bottom: 1rem; }
.ci-table { width: 100%; border-collapse: collapse; background: #FFFFFF; border: 1px solid var(--ci-line);
  border-radius: 12px; overflow: hidden; }
.ci-table th { background: var(--ci-sky); color: var(--ci-navy); text-align: left; padding: .65rem .9rem; }
.ci-table td { padding: .6rem .9rem; border-top: 1px solid var(--ci-line); }

/* ---------- Streamlit widgets ---------- */
.stButton > button, .stDownloadButton > button, .stFormSubmitButton > button { border-radius: 8px; font-weight: 600; }
[data-testid="stForm"] { background: #FFFFFF; border: 1px solid var(--ci-line); border-radius: 14px; padding: 1.2rem; }
.stTabs [data-baseweb="tab"] { font-weight: 600; }

/* ---------- small screens ---------- */
@media (max-width: 640px) {
  .ci-hero { padding: 1.5rem 1.2rem; }
  .ci-hero-name { font-size: 1.9rem; }
  .ci-page-title { font-size: 1.45rem; }
  .block-container { padding-left: 1rem; padding-right: 1rem; }
}
</style>
"""


def load_css():
    """Inject the CSS into the page."""
    st.markdown(CSS, unsafe_allow_html=True)

# ======================================================================
# 2. REUSABLE INTERFACE PIECES (cards, headers, tables, messages)
# ======================================================================
# Friendly column titles used when records are shown in a table
COLUMN_LABELS = {
    "case_id": "Case ID",
    "case_number": "Case Number",
    "case_title": "Case Title",
    "court_name": "Court Name",
    "filing_date": "Filing Date",
    "case_type": "Case Type",
    "case_status": "Status",
    "priority": "Priority",
    "description": "Description",
}


def render_html(markup):
    """
    Show HTML in the page.
    Streamlit treats indented lines as code, so we join everything into one line first.
    """
    one_line = " ".join(line.strip() for line in markup.strip().splitlines() if line.strip())
    st.markdown(one_line, unsafe_allow_html=True)


def _e(value):
    """Escape text so it is safe to put inside HTML."""
    return html.escape(str(value))


# ------------------------------------------------------------------ layout
def sidebar_brand():
    render_html("""
        <div class="ci-brand">
            <div class="ci-brand-logo">⚖️</div>
            <div>
                <div class="ci-brand-name">CourtInsight</div>
                <div class="ci-brand-tag">Case delay analysis</div>
            </div>
        </div>
    """)


def sidebar_footer():
    render_html("""
        <div class="ci-sidebar-note">
            Mini-project<br>Computer Science Engineering<br>
            AI in High-Performance Computing
        </div>
    """)


def page_header(icon, title, subtitle):
    render_html(f"""
        <div class="ci-page-header">
            <div class="ci-page-icon">{_e(icon)}</div>
            <div>
                <div class="ci-page-title">{_e(title)}</div>
                <div class="ci-page-sub">{_e(subtitle)}</div>
            </div>
        </div>
    """)


def section_title(text):
    render_html(f'<div class="ci-section">{_e(text)}</div>')


def badge(text, kind="done"):
    """Return the HTML for a small pill label. kind is 'done' or 'future'."""
    return f'<span class="ci-badge ci-badge-{kind}">{_e(text)}</span>'


def notice(text):
    render_html(f'<div class="ci-notice">{_e(text)}</div>')


def stat_cards(cards):
    """cards = list of dicts with icon, value, label."""
    items = "".join(
        f'<div class="ci-stat"><div class="ci-stat-icon">{_e(c["icon"])}</div>'
        f'<div><div class="ci-stat-value">{_e(c["value"])}</div>'
        f'<div class="ci-stat-label">{_e(c["label"])}</div></div></div>'
        for c in cards)
    render_html(f'<div class="ci-grid">{items}</div>')


def info_cards(cards):
    """cards = list of dicts with title, text and optionally icon or step."""
    items = []
    for c in cards:
        top = ""
        if c.get("step"):
            top += f'<div class="ci-card-step">{_e(c["step"])}</div>'
        if c.get("icon"):
            top += f'<div class="ci-card-icon">{_e(c["icon"])}</div>'
        items.append(f'<div class="ci-card">{top}<div class="ci-card-title">{_e(c["title"])}</div>'
                     f'<div class="ci-card-text">{_e(c["text"])}</div></div>')
    render_html(f'<div class="ci-grid">{"".join(items)}</div>')


# ------------------------------------------------------------------ tables
def display_table(df):
    """Rename database columns to friendly titles for display."""
    return df.rename(columns=COLUMN_LABELS)


def show_table(df):
    """Show a DataFrame full width (works on old and new Streamlit versions)."""
    try:
        st.dataframe(df, hide_index=True, use_container_width=True)
    except TypeError:
        st.dataframe(df, hide_index=True)


# ---------------------------------------------------------- flash messages
def set_flash(kind, message):
    """Remember a message so it can be shown after the page reruns."""
    st.session_state["flash"] = (kind, message)


def show_flash():
    """Show (and then forget) the remembered message."""
    flash = st.session_state.pop("flash", None)
    if flash:
        kind, message = flash
        {"success": st.success, "error": st.error, "warning": st.warning}.get(kind, st.info)(message)

# ======================================================================
# 3. CHARTS
# ======================================================================
BLUE = "#2A6FBF"


def _style(chart, height):
    """Common look for every chart."""
    return (chart.properties(width="container", height=height)
            .configure_axis(gridColor="#E3ECF7", domainColor="#B8CBE0", labelColor="#33475F",
                            titleColor="#33475F", labelFontSize=12, titleFontSize=12)
            .configure_legend(labelFontSize=12, titleFontSize=12)
            .configure_view(strokeWidth=0))


def show_chart(chart):
    """Display a chart full width (works on old and new Streamlit versions)."""
    try:
        st.altair_chart(chart, use_container_width=True, theme=None)
    except TypeError:
        st.altair_chart(chart, theme=None)


def bar_chart(df, category, order=None, colors=None, horizontal=False, height=300):
    """
    Bar chart with the number written on each bar.
    order  : list giving the order of the bars (optional)
    colors : dict {category value: hex colour} (optional)
    """
    if horizontal:
        sort = order or "-x"
        base = alt.Chart(df).encode(
            y=alt.Y(f"{category}:N", sort=sort, title=None, axis=alt.Axis(labelLimit=230)),
            x=alt.X("cases:Q", title="Number of cases", axis=alt.Axis(tickMinStep=1)))
        label_style = dict(align="left", baseline="middle", dx=5, color="#12263F")
    else:
        sort = order or "-y"
        base = alt.Chart(df).encode(
            x=alt.X(f"{category}:N", sort=sort, title=None, axis=alt.Axis(labelAngle=-25, labelLimit=160)),
            y=alt.Y("cases:Q", title="Number of cases", axis=alt.Axis(tickMinStep=1)))
        label_style = dict(align="center", baseline="bottom", dy=-4, color="#12263F")

    bars = base.mark_bar(cornerRadiusEnd=4, color=BLUE).encode(tooltip=[category, "cases"])
    if colors:
        bars = base.mark_bar(cornerRadiusEnd=4).encode(
            color=alt.Color(f"{category}:N", legend=None,
                            scale=alt.Scale(domain=list(colors.keys()), range=list(colors.values()))),
            tooltip=[category, "cases"])
    labels = base.mark_text(fontWeight="bold", **label_style).encode(text="cases:Q")
    return _style(bars + labels, height)


def donut_chart(df, category, colors, height=300):
    """Donut chart, for example Pending vs Disposed."""
    chart = alt.Chart(df).mark_arc(innerRadius=62, stroke="#FFFFFF", strokeWidth=2).encode(
        theta="cases:Q",
        color=alt.Color(f"{category}:N", title=None,
                        scale=alt.Scale(domain=list(colors.keys()), range=list(colors.values())),
                        legend=alt.Legend(orient="bottom")),
        tooltip=[category, "cases"])
    return _style(chart, height)


def stacked_year_chart(df, colors, height=320):
    """Cases filed each year, split into Pending and Disposed."""
    chart = alt.Chart(df).mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3).encode(
        x=alt.X("year:O", title="Year filed", axis=alt.Axis(labelAngle=0)),
        y=alt.Y("cases:Q", title="Number of cases", axis=alt.Axis(tickMinStep=1)),
        color=alt.Color("case_status:N", title=None,
                        scale=alt.Scale(domain=list(colors.keys()), range=list(colors.values())),
                        legend=alt.Legend(orient="top")),
        tooltip=["year", "case_status", "cases"])
    return _style(chart, height)

# ======================================================================
# 4. HOME PAGE
# ======================================================================
def show_home():
    render_html("""
        <div class="ci-hero">
            <div class="ci-hero-brand">
                <div class="ci-logo">⚖️</div>
                <div class="ci-hero-name">CourtInsight</div>
            </div>
            <div class="ci-hero-title">AI-Based Court Case Delay Analysis and Prioritization</div>
            <p class="ci-hero-sub">A court case management and analytics dashboard that builds the data
            foundation for AI-driven delay prediction and case prioritization on High-Performance Computing.</p>
            <div class="ci-chips">
                <span>Domain: Artificial Intelligence in HPC</span>
                <span>Python</span><span>Streamlit</span><span>SQLite</span>
            </div>
        </div>
    """)

    section_title("Introduction")
    st.write(
        "Court backlogs are a long-standing problem. When cases wait for years, people lose access "
        "to timely justice and courts struggle to decide where to focus first. Any solution to this "
        "problem starts with clean, organised and searchable case data."
    )
    st.write(
        "CourtInsight provides that foundation. Court staff or analysts can record cases, keep them "
        "permanently in a database and see the state of the docket at a glance. In later phases, AI "
        "models will estimate delays and suggest which cases need attention first, and High-Performance "
        "Computing (HPC) will be used to run these models on very large collections of court data."
    )

    section_title("Project objectives")
    info_cards([
        {"icon": "🗃️", "title": "Centralise case data",
         "text": "Store court case records in one permanent, structured SQLite database."},
        {"icon": "📊", "title": "Make the backlog visible",
         "text": "Show live statistics on pending and disposed cases, priority and case category."},
        {"icon": "✏️", "title": "Keep records accurate",
         "text": "Add, edit, delete and bulk-upload cases with validation and no duplicate case numbers."},
        {"icon": "🔮", "title": "Prepare for AI",
         "text": "Create a data model and workflow that delay prediction and prioritization can build on."},
        {"icon": "⚡", "title": "Plan for scale",
         "text": "Describe how HPC can process court data at a much larger scale in the future."},
    ])

    section_title("Technologies used")
    info_cards([
        {"icon": "🐍", "title": "Python", "text": "Application logic and data validation."},
        {"icon": "🎈", "title": "Streamlit", "text": "Web pages, forms, buttons and sidebar navigation."},
        {"icon": "🗄️", "title": "SQLite", "text": "Permanent database stored in a single file."},
        {"icon": "🐼", "title": "Pandas", "text": "Data tables, CSV import and export."},
        {"icon": "🎨", "title": "HTML and CSS", "text": "Custom blue and white styling of the interface."},
        {"icon": "📈", "title": "Altair", "text": "Interactive charts, installed together with Streamlit."},
    ])

    section_title("Project overview")
    info_cards([
        {"step": "Step 1", "title": "Collect",
         "text": "Cases are entered through a form or uploaded as a CSV file."},
        {"step": "Step 2", "title": "Validate and store",
         "text": "Each record is checked, duplicate case numbers are rejected and the rest is saved in SQLite."},
        {"step": "Step 3", "title": "Analyse",
         "text": "The dashboard counts and charts are calculated live from the database."},
        {"step": "Step 4", "title": "Predict and prioritise (future)",
         "text": "AI and HPC modules will be added on top of the stored data."},
    ])

    section_title("Current status")
    rows = [
        ("Home page", "done", "Implemented"),
        ("Dashboard with live statistics and charts", "done", "Implemented"),
        ("Update Database: add, edit, delete, CSV upload", "done", "Implemented"),
        ("AI-based court delay prediction", "future", "Future development"),
        ("Case prioritization", "future", "Future development"),
        ("High-Performance Computing", "future", "Future development"),
        ("Large-scale court data processing", "future", "Future development"),
    ]
    body = "".join(f"<tr><td>{name}</td><td>{badge(label, kind)}</td></tr>" for name, kind, label in rows)
    render_html(f'<table class="ci-table"><tr><th>Module</th><th>Status</th></tr>{body}</table>')

    section_title("Future scope")
    info_cards([
        {"icon": "⏱️", "title": "Delay prediction",
         "text": "Train and evaluate models that estimate how long a case is likely to take."},
        {"icon": "🎯", "title": "Priority scoring",
         "text": "Suggest an explainable priority for each case instead of setting it only by hand."},
        {"icon": "🧮", "title": "Parallel processing",
         "text": "Use multiple CPU cores, clusters or GPUs to process court data faster."},
        {"icon": "🧾", "title": "Richer case data",
         "text": "Add disposal dates, hearing history and judge or bench details."},
        {"icon": "🏛️", "title": "Larger database",
         "text": "Move from SQLite to a server database when data and users grow."},
        {"icon": "🔐", "title": "Users and roles",
         "text": "Add login and different permissions for clerks, judges and administrators."},
    ])

# ======================================================================
# 5. DASHBOARD PAGE
# ======================================================================
STATUS_COLORS = {"Pending": "#1F5FA8", "Disposed": "#9CC3E6"}
PRIORITY_COLORS = {"High": "#0B2A4A", "Medium": "#3B82C4", "Low": "#9CC3E6"}


def show_dashboard():
    page_header("📊", "Dashboard", "Live statistics calculated from the SQLite database.")

    summary = database.get_summary()
    if summary["total"] == 0:
        st.info("The database is empty. Open **Update Database** to add a case, "
                "upload a CSV file or load the sample data.")
        return

    # ---- headline numbers
    average_age = summary["avg_pending_age_days"]
    stat_cards([
        {"icon": "📁", "value": f"{summary['total']:,}", "label": "Total cases"},
        {"icon": "⏳", "value": f"{summary['pending']:,}", "label": "Pending cases"},
        {"icon": "✅", "value": f"{summary['disposed']:,}", "label": "Disposed cases"},
        {"icon": "🚩", "value": f"{summary['high_pending']:,}", "label": "High-priority pending"},
        {"icon": "🕒", "value": f"{average_age:,} days" if average_age is not None else "-",
         "label": "Average age of pending cases"},
    ])

    # ---- priority and status
    left, right = st.columns(2)
    with left:
        section_title("Cases by priority")
        show_chart(bar_chart(database.count_by("priority"), "priority",
                             order=database.PRIORITIES, colors=PRIORITY_COLORS))
    with right:
        section_title("Pending and disposed")
        show_chart(donut_chart(database.count_by("case_status"), "case_status", STATUS_COLORS))

    # ---- category and court
    left, right = st.columns(2)
    with left:
        section_title("Cases by category")
        show_chart(bar_chart(database.count_by("case_type"), "case_type", horizontal=True))
    with right:
        section_title("Cases by court")
        show_chart(bar_chart(database.count_by("court_name", limit=8), "court_name", horizontal=True))

    # ---- year trend
    section_title("Cases filed per year")
    show_chart(stacked_year_chart(database.count_by_year_and_status(), STATUS_COLORS))

    # ---- recent records
    section_title("Recent case records")
    st.caption("The 10 most recently filed cases.")
    show_table(display_table(database.get_recent_cases(10)))

# ======================================================================
# 6. UPDATE DATABASE PAGE
# ======================================================================
MIN_DATE = date(1950, 1, 1)


# ------------------------------------------------------------------ helpers
def empty_case():
    """Starting values for the 'Add case' form."""
    return {"case_number": "", "case_title": "", "court_name": "", "filing_date": date.today(),
            "case_type": database.CASE_TYPES[0], "case_status": "Pending",
            "priority": "Medium", "description": ""}


def index_of(options, value):
    """Position of value in a list (0 if it is not there)."""
    return options.index(value) if value in options else 0


def to_date(text):
    """Turn 'YYYY-MM-DD' text into a date object."""
    try:
        return datetime.strptime(text, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return date.today()


def read_csv_file(source):
    """
    Read a CSV file (uploaded file or file path).
    Returns (DataFrame, "") on success or (None, error message) on failure.
    """
    for encoding in ("utf-8-sig", "latin-1"):    # utf-8-sig also handles Excel files
        try:
            if hasattr(source, "seek"):
                source.seek(0)
            # dtype=str keeps case numbers exactly as written
            return pd.read_csv(source, dtype=str, keep_default_na=False, encoding=encoding), ""
        except UnicodeDecodeError:
            continue
        except pd.errors.EmptyDataError:
            return None, "The file is empty."
        except pd.errors.ParserError:
            return None, "The file could not be read. Please check that it is a valid CSV file."
        except FileNotFoundError:
            return None, "The file was not found."
    return None, "The file encoding is not supported."


def case_fields(key, values):
    """Draw the input boxes for one case (used by both the Add and Edit forms)."""
    col1, col2 = st.columns(2)
    case_number = col1.text_input("Case number *", value=values["case_number"],
                                  placeholder="e.g. CIV/2024/0101", key=f"{key}_number")
    case_title = col2.text_input("Case title *", value=values["case_title"],
                                 placeholder="e.g. Sharma vs. Rao", key=f"{key}_title")
    court_name = col1.text_input("Court name *", value=values["court_name"],
                                 placeholder="e.g. District Court, Pune", key=f"{key}_court")
    filing_date = col2.date_input("Filing date *", value=values["filing_date"], min_value=MIN_DATE,
                                  max_value=date.today(), format="DD/MM/YYYY", key=f"{key}_date")
    col3, col4, col5 = st.columns(3)
    case_type = col3.selectbox("Case type *", database.CASE_TYPES, key=f"{key}_type",
                               index=index_of(database.CASE_TYPES, values["case_type"]))
    case_status = col4.selectbox("Case status *", database.CASE_STATUSES, key=f"{key}_status",
                                 index=index_of(database.CASE_STATUSES, values["case_status"]))
    priority = col5.selectbox("Priority *", database.PRIORITIES, key=f"{key}_priority",
                              index=index_of(database.PRIORITIES, values["priority"]))
    description = st.text_area("Description", value=values["description"], height=110,
                               key=f"{key}_description")
    return {"case_number": case_number, "case_title": case_title, "court_name": court_name,
            "filing_date": filing_date, "case_type": case_type, "case_status": case_status,
            "priority": priority, "description": description}


def show_import_result(result):
    """Explain what happened after a CSV import."""
    if result["fatal"]:
        st.error(result["fatal"])
        return
    summary = (f"Imported {result['added']} new case(s). "
               f"Skipped {result['duplicates']} duplicate(s) and {result['invalid']} invalid row(s).")
    (st.success if result["added"] else st.warning)(summary)
    if result["messages"]:
        with st.expander(f"Details ({len(result['messages'])} skipped rows)"):
            for message in result["messages"][:50]:
                st.write(message)
            if len(result["messages"]) > 50:
                st.write("...and more.")


# --------------------------------------------------------------------- tabs
def add_tab():
    # The version number changes after a successful save, which gives a fresh, empty form.
    version = st.session_state.get("add_version", 0)
    with st.form(f"add_form_{version}"):
        data = case_fields(f"add{version}", empty_case())
        submitted = st.form_submit_button("Add case", type="primary")
    if submitted:
        ok, message = database.add_case(data)
        if ok:
            st.session_state["add_version"] = version + 1
            set_flash("success", message)
            st.rerun()
        else:
            st.error(message)


def edit_tab():
    df = database.get_all_cases()
    if df.empty:
        st.info("There are no records to edit yet. Add a case first.")
        return

    labels = {int(row.case_id): f"ID {row.case_id} | {row.case_number} | {row.case_title}"
              for row in df.itertuples()}
    case_id = st.selectbox("Select a case (you can type to search)", list(labels.keys()),
                           format_func=lambda cid: labels[cid], key="edit_select")
    case = database.get_case(case_id)
    if case is None:
        st.warning("This case no longer exists.")
        return
    case["filing_date"] = to_date(case["filing_date"])

    # ---- edit
    with st.form(f"edit_form_{case_id}"):
        data = case_fields(f"edit{case_id}", case)
        saved = st.form_submit_button("Save changes", type="primary")
    if saved:
        ok, message = database.update_case(case_id, data)
        if ok:
            set_flash("success", message)
            st.rerun()
        else:
            st.error(message)

    # ---- delete (needs a tick in the box first)
    st.markdown("##### Delete this case")
    st.warning(f"Case **{case['case_number']}** will be removed permanently. This cannot be undone.")
    confirm = st.checkbox("Yes, delete this case permanently", key=f"confirm_delete_{case_id}")
    if st.button("Delete case", key=f"delete_{case_id}", disabled=not confirm):
        ok, message = database.delete_case(case_id)
        set_flash("success" if ok else "error", message)
        st.rerun()


def upload_tab():
    st.write("Upload a CSV file with these columns: **" + ", ".join(database.INPUT_FIELDS) + "**. "
             "Dates can be YYYY-MM-DD or DD-MM-YYYY. Rows with a case number that already "
             "exists are skipped.")
    template = pd.DataFrame(columns=database.INPUT_FIELDS).to_csv(index=False)
    st.download_button("Download blank CSV template", template,
                       file_name="courtinsight_template.csv", mime="text/csv", key="download_template")

    uploaded = st.file_uploader("Choose a CSV file", type=["csv"], key="csv_uploader")
    if uploaded is not None:
        df, error = read_csv_file(uploaded)
        if error:
            st.error(error)
        else:
            st.write(f"Preview: first 10 of {len(df)} rows")
            show_table(df.head(10))
            if st.button("Import records into database", type="primary", key="import_button"):
                with st.spinner("Importing..."):
                    result = database.import_dataframe(df)
                show_import_result(result)

    with st.expander("Try the app with sample data"):
        st.write("Loads the fictional records from `sample_cases.csv`. "
                 "It is safe to click more than once because duplicates are skipped.")
        if st.button("Load sample data", key="load_sample"):
            df, error = read_csv_file(database.SAMPLE_CSV_PATH)
            if error:
                st.error(error)
            else:
                show_import_result(database.import_dataframe(df))


def records_tab():
    df = database.get_all_cases()
    if df.empty:
        st.info("No records yet. Use the other tabs to add or upload cases.")
        return

    col1, col2, col3 = st.columns([2, 1, 1])
    search = col1.text_input("Search", placeholder="Case number, title or court", key="records_search")
    statuses = col2.multiselect("Status", database.CASE_STATUSES, key="records_status")
    priorities = col3.multiselect("Priority", database.PRIORITIES, key="records_priority")

    shown = df
    if search.strip():
        text = search.strip().lower()
        match = (df["case_number"].str.lower().str.contains(text, regex=False)
                 | df["case_title"].str.lower().str.contains(text, regex=False)
                 | df["court_name"].str.lower().str.contains(text, regex=False))
        shown = shown[match]
    if statuses:
        shown = shown[shown["case_status"].isin(statuses)]
    if priorities:
        shown = shown[shown["priority"].isin(priorities)]

    st.caption(f"Showing {len(shown)} of {len(df)} records.")
    show_table(display_table(shown))
    st.download_button("Download these records as CSV", shown.to_csv(index=False),
                       file_name="courtinsight_cases.csv", mime="text/csv", key="download_records")


# --------------------------------------------------------------------- page
def show_update_database():
    page_header("🗂️", "Update Database",
                "Add, edit, delete and upload court cases. Everything is saved permanently in SQLite.")
    show_flash()
    tabs = st.tabs(["➕ Add case", "✏️ Edit or delete", "📤 Upload CSV", "📋 All records"])
    with tabs[0]:
        add_tab()
    with tabs[1]:
        edit_tab()
    with tabs[2]:
        upload_tab()
    with tabs[3]:
        records_tab()

# ======================================================================
# 7. AI AND HPC MODULES PAGE (future development)
# ======================================================================
MODULES = [
    {
        "tab": "🔮 Delay prediction",
        "title": "AI-based court delay prediction",
        "goal": "Estimate how long a case is likely to stay pending so that courts can spot "
                "cases at risk of long delays early.",
        "plan": ["Collect historical cases that include filing and disposal dates.",
                 "Create features such as case type, court and case age.",
                 "Train and compare machine learning models (for example regression or classification).",
                 "Test them on cases the model has not seen and report the errors honestly."],
        "needs": ["Disposal date and hearing history are not stored yet, so real delays cannot be measured.",
                  "A large enough set of real, anonymised historical cases."],
        "today": "The dashboard shows the age of pending cases and how many were filed each year.",
    },
    {
        "tab": "🎯 Case prioritization",
        "title": "Case prioritization",
        "goal": "Suggest which cases need attention first, using clear and explainable factors.",
        "plan": ["Start with transparent rules, such as case age, case type and urgency.",
                 "Compare the suggestions with decisions made by court staff.",
                 "Later, combine the rules with delay predictions."],
        "needs": ["Agreed prioritization criteria from legal experts.",
                  "Fields such as next hearing date and urgency reason."],
        "today": "Priority (High, Medium or Low) is set manually when a case is added or edited.",
    },
    {
        "tab": "⚡ High-Performance Computing",
        "title": "High-Performance Computing (HPC)",
        "goal": "Use parallel computing to make data processing and model training much faster.",
        "plan": ["Measure the current run time on a single processor core.",
                 "Split the work across several cores (for example with Python multiprocessing or joblib).",
                 "Scale to a cluster or GPUs with tools such as Dask, MPI or CUDA.",
                 "Report the speed-up compared with a single core."],
        "needs": ["Access to a multi-core machine or a cluster.",
                  "A data set large enough for the speed-up to matter."],
        "today": "Not started. The current app runs on a single machine with SQLite.",
    },
    {
        "tab": "🗄️ Large-scale processing",
        "title": "Large-scale court data processing",
        "goal": "Handle millions of case records reliably.",
        "plan": ["Read large files in chunks instead of loading everything at once.",
                 "Move from SQLite to a server database such as PostgreSQL.",
                 "Add database indexes and batch pipelines for cleaning and loading data."],
        "needs": ["A server database.", "Real large-scale data and clear data-privacy rules."],
        "today": "CSV upload imports many rows in one database transaction, which is a small first step.",
    },
]


def show_module(module):
    st.markdown(f"### {module['title']}")
    render_html(badge("Under future development", "future"))
    st.write("")
    st.write(f"**Goal:** {module['goal']}")
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**Planned approach**")
        st.markdown("\n".join(f"- {item}" for item in module["plan"]))
    with col2:
        st.markdown("**What is needed first**")
        st.markdown("\n".join(f"- {item}" for item in module["needs"]))
    st.info(f"**Available in CourtInsight today:** {module['today']}")
    st.button("Run analysis (coming soon)", disabled=True, key=f"disabled_{module['tab']}",
              help="This module has not been built yet.")


def show_ai_modules():
    page_header("🤖", "AI & HPC Modules", "Planned modules for future development.")
    render_html("""
        <div class="ci-notice"><b>These modules are under future development.</b>
        CourtInsight does not generate any AI prediction, priority score or delay estimate at this stage.
        Nothing on this page is calculated from your data.</div>
    """)
    tabs = st.tabs([module["tab"] for module in MODULES])
    for tab, module in zip(tabs, MODULES):
        with tab:
            show_module(module)

# ======================================================================
# MAIN PROGRAM: page setup, sidebar navigation, show the chosen page
# ======================================================================
st.set_page_config(page_title="CourtInsight", page_icon="⚖️",
                   layout="wide", initial_sidebar_state="expanded")
load_css()

# Make sure the database and its table exist
try:
    database.init_db()
except sqlite3.Error as error:
    st.error(f"The database could not be opened: {error}")
    st.stop()

# Sidebar navigation: page name -> function that draws the page
PAGES = {
    "🏠  Home": show_home,
    "📊  Dashboard": show_dashboard,
    "🗂️  Update Database": show_update_database,
    "🤖  AI & HPC Modules": show_ai_modules,
}

with st.sidebar:
    sidebar_brand()
    choice = st.radio("Navigation", list(PAGES.keys()), label_visibility="collapsed")
    sidebar_footer()

# Show the chosen page, with friendly error messages
try:
    PAGES[choice]()
except sqlite3.Error as error:
    st.error(f"A database error occurred: {error}")
except Exception as error:  # last safety net so the app never shows a raw traceback
    st.error(f"Something went wrong: {error}")
