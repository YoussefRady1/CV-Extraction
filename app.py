"""CV → role screening desk. Run with:  streamlit run app.py"""

import html
import tempfile
from pathlib import Path

import pandas as pd
import streamlit as st

from src.jobs import JOBS
from src.matcher import THRESHOLD, get_encoder, rank_all, score_one
from src.parser import read_bytes
from src.sheet import load_sheet, run_batch

st.set_page_config(page_title="Screening desk", page_icon="◧", layout="wide")

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;700&family=Inter:wght@400;500&family=IBM+Plex+Mono:wght@400;600&display=swap');

:root{
  --ink:#14161A; --surface:#1C1F26; --line:#2C313B;
  --text:#EDEFF2; --muted:#8B94A3;
  --signal:#E3B341; --yes:#4FB286; --no:#C9615F;
}

html, body, [class*="css"]{ font-family:'Inter',sans-serif; }
.stApp{ background:var(--ink); }
#MainMenu, footer, header{ visibility:hidden; }

.masthead{ border-bottom:1px solid var(--line); padding-bottom:18px; margin-bottom:28px; }
.masthead .eyebrow{
  font-family:'IBM Plex Mono',monospace; font-size:11px; letter-spacing:.22em;
  text-transform:uppercase; color:var(--signal); margin-bottom:6px;
}
.masthead h1{
  font-family:'Space Grotesk',sans-serif; font-weight:700; font-size:38px;
  line-height:1.05; margin:0; color:var(--text);
}
.masthead p{ color:var(--muted); font-size:14px; margin:8px 0 0; max-width:46ch; }

.panel{
  background:var(--surface); border:1px solid var(--line);
  border-radius:4px; padding:22px 24px; margin-bottom:16px;
}
.panel .label{
  font-family:'IBM Plex Mono',monospace; font-size:10px; letter-spacing:.2em;
  text-transform:uppercase; color:var(--muted); margin-bottom:14px;
}

.readout{ display:flex; align-items:baseline; gap:16px; }
.readout .num{
  font-family:'IBM Plex Mono',monospace; font-weight:600; font-size:76px;
  line-height:1; color:var(--text); letter-spacing:-.03em;
}
.readout .pct{ font-family:'IBM Plex Mono',monospace; font-size:22px; color:var(--muted); }
.verdict{
  display:inline-block; font-family:'IBM Plex Mono',monospace; font-size:11px;
  letter-spacing:.18em; text-transform:uppercase; padding:5px 12px;
  border-radius:2px; margin-top:16px;
}
.verdict.yes{ background:rgba(79,178,134,.14); color:var(--yes); border:1px solid rgba(79,178,134,.4); }
.verdict.no{ background:rgba(201,97,95,.12); color:var(--no); border:1px solid rgba(201,97,95,.4); }

.track{ margin-top:18px; }
.track .row{
  display:flex; justify-content:space-between; font-family:'IBM Plex Mono',monospace;
  font-size:11px; color:var(--muted); margin-bottom:6px;
}
.track .bar{ height:5px; background:#262B34; border-radius:3px; overflow:hidden; }
.track .fill{ height:100%; background:var(--signal); border-radius:3px; }
.track .fill.alt{ background:#6F87C2; }

.chips{ display:flex; flex-wrap:wrap; gap:7px; }
.chip{
  font-family:'IBM Plex Mono',monospace; font-size:11px; padding:5px 10px;
  border-radius:2px; background:rgba(79,178,134,.12);
  color:var(--yes); border:1px solid rgba(79,178,134,.35);
}
.chip.gap{ background:transparent; color:var(--muted); border:1px dashed var(--line); }
.empty{ color:var(--muted); font-size:13px; }

.rank{ display:flex; align-items:center; gap:14px; padding:9px 0; border-bottom:1px solid rgba(44,49,59,.6); }
.rank .name{ width:150px; font-size:13px; color:var(--text); }
.rank .meter{ flex:1; height:4px; background:#262B34; border-radius:2px; overflow:hidden; }
.rank .meter span{ display:block; height:100%; background:var(--line); }
.rank .meter span.lead{ background:var(--signal); }
.rank .val{ font-family:'IBM Plex Mono',monospace; font-size:12px; color:var(--muted); width:44px; text-align:right; }

.tally{ display:flex; gap:34px; }
.tally .cell .n{
  font-family:'IBM Plex Mono',monospace; font-size:30px; font-weight:600; color:var(--text);
}
.tally .cell .k{
  font-family:'IBM Plex Mono',monospace; font-size:10px; letter-spacing:.16em;
  text-transform:uppercase; color:var(--muted);
}
.tally .cell.ok .n{ color:var(--yes); }
.tally .cell.bad .n{ color:var(--no); }

section[data-testid="stSidebar"]{ background:var(--surface); border-right:1px solid var(--line); }
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


@st.cache_resource(show_spinner="Loading the language model (first run downloads ~80 MB)…")
def warm_up():
    return get_encoder()


@st.cache_data(show_spinner=False)
def analyse(text: str, title: str):
    return score_one(text, title), rank_all(text)


def chips(items, missing=False):
    if not items:
        return "<p class='empty'>Nothing found.</p>"
    kind = "chip gap" if missing else "chip"
    tags = "".join(f"<span class='{kind}'>{html.escape(str(i))}</span>" for i in items)
    return f"<div class='chips'>{tags}</div>"


def track(name, value):
    alt = " alt" if name.startswith("Skill") else ""
    return (
        "<div class='track'>"
        f"<div class='row'><span>{name}</span><span>{value:.0%}</span></div>"
        f"<div class='bar'><div class='fill{alt}' style='width:{value * 100:.1f}%'></div></div></div>"
    )


st.markdown(
    "<div class='masthead'>"
    "<div class='eyebrow'>CV → Role</div>"
    "<h1>Screening desk</h1>"
    "<p>Score one CV, or rank a whole spreadsheet of applicants — "
    "with the evidence behind every number.</p>"
    "</div>",
    unsafe_allow_html=True,
)

with st.sidebar:
    mode = st.radio("Mode", ["Single CV", "Applicant sheet"])
    st.divider()
    role = st.selectbox("Role to score against", list(JOBS))
    st.divider()
    st.caption(
        f"A CV passes at {THRESHOLD:.0%}. Every score is half semantic "
        "similarity, half skill coverage."
    )


# ─────────────────────────────  single CV  ─────────────────────────────
if mode == "Single CV":
    with st.sidebar:
        upload = st.file_uploader("CV file", type=["pdf", "docx", "txt"])

    if upload is None:
        st.markdown(
            "<div class='panel'><div class='label'>Waiting</div>"
            "<p class='empty'>Drop a PDF or DOCX in the sidebar to start.</p></div>",
            unsafe_allow_html=True,
        )
        st.stop()

    warm_up()
    try:
        text = read_bytes(upload.getvalue(), upload.name)
    except Exception as exc:  # noqa: BLE001
        st.error(str(exc))
        st.stop()

    result, ranking = analyse(text, role)
    left, right = st.columns([1, 1.15], gap="medium")

    with left:
        css_class = "yes" if result["verdict"] == "Match" else "no"
        st.markdown(
            "<div class='panel'>"
            f"<div class='label'>{html.escape(role)}</div>"
            "<div class='readout'>"
            f"<span class='num'>{result['score'] * 100:.0f}</span><span class='pct'>/100</span>"
            "</div>"
            f"<span class='verdict {css_class}'>{result['verdict']}</span>"
            + track("Semantic similarity", result["similarity"])
            + track("Skill coverage", result["coverage"])
            + "</div>",
            unsafe_allow_html=True,
        )

        rows = ""
        top = ranking[0]["score"] or 1
        for item in ranking:
            width = item["score"] / top * 100
            lead = "lead" if item["title"] == role else ""
            rows += (
                "<div class='rank'>"
                f"<span class='name'>{html.escape(item['title'])}</span>"
                f"<span class='meter'><span class='{lead}' style='width:{width:.0f}%'></span></span>"
                f"<span class='val'>{item['score'] * 100:.0f}</span>"
                "</div>"
            )
        st.markdown(
            f"<div class='panel'><div class='label'>All roles ranked</div>{rows}</div>",
            unsafe_allow_html=True,
        )

    with right:
        st.markdown(
            "<div class='panel'><div class='label'>Skills found</div>"
            + chips(result["matched"]) + "</div>",
            unsafe_allow_html=True,
        )
        st.markdown(
            "<div class='panel'><div class='label'>Core skills missing</div>"
            + chips(result["missing"], missing=True) + "</div>",
            unsafe_allow_html=True,
        )
        with st.expander("Extracted CV text"):
            st.text(text[:4000])


# ───────────────────────────  applicant sheet  ───────────────────────────
else:
    with st.sidebar:
        sheet_file = st.file_uploader("Applicant sheet", type=["xlsx", "xls", "csv"])

    if sheet_file is None:
        st.markdown(
            "<div class='panel'><div class='label'>Waiting</div>"
            "<p class='empty'>Upload the Excel or CSV export of your applicant form. "
            "It needs a column of Google Drive CV links — the name of that column "
            "does not matter.</p></div>",
            unsafe_allow_html=True,
        )
        st.stop()

    suffix = Path(sheet_file.name).suffix
    tmp = Path(tempfile.gettempdir()) / f"upload{suffix}"
    tmp.write_bytes(sheet_file.getvalue())

    try:
        preview, cols = load_sheet(tmp)
    except Exception as exc:  # noqa: BLE001
        st.error(str(exc))
        st.stop()

    st.markdown(
        "<div class='panel'><div class='label'>Sheet read</div>"
        f"<p class='empty'>{len(preview)} rows &nbsp;·&nbsp; links from "
        f"<b>{html.escape(str(cols['link']))}</b> &nbsp;·&nbsp; names from "
        f"<b>{html.escape(str(cols['name']))}</b></p></div>",
        unsafe_allow_html=True,
    )

    if st.button(f"Score all {len(preview)} applicants against {role}", type="primary"):
        warm_up()
        bar = st.progress(0.0, text="Downloading CVs from Drive…")

        def progress(done, total):
            bar.progress(done / total, text=f"Downloading CVs… {done}/{total}")

        with st.spinner("Working — downloads run in parallel, scoring is sequential."):
            table = run_batch(tmp, role, folder="data/cvs", on_progress=progress)
        bar.empty()
        st.session_state["batch"] = table

    table = st.session_state.get("batch")
    if table is None:
        st.stop()

    scored = table[table["score"].notna()]
    passed = int((scored["verdict"] == "Match").sum()) if len(scored) else 0
    failed = len(table) - len(scored)

    st.markdown(
        "<div class='panel'><div class='label'>Batch result</div><div class='tally'>"
        f"<div class='cell'><div class='n'>{len(table)}</div><div class='k'>Applicants</div></div>"
        f"<div class='cell ok'><div class='n'>{passed}</div><div class='k'>Match</div></div>"
        f"<div class='cell'><div class='n'>{len(scored) - passed}</div><div class='k'>No match</div></div>"
        f"<div class='cell bad'><div class='n'>{failed}</div><div class='k'>Unreadable</div></div>"
        "</div></div>",
        unsafe_allow_html=True,
    )

    show = [c for c in ["name", "university", "University", "score", "similarity",
                        "coverage", "verdict", "matched_skills", "missing_core",
                        "note", "link"] if c in table.columns]

    st.dataframe(
        table[show],
        width="stretch",
        hide_index=True,
        column_config={
            "score": st.column_config.ProgressColumn(
                "Score", min_value=0, max_value=100, format="%.0f"),
            "similarity": st.column_config.NumberColumn("Similarity", format="%.0f"),
            "coverage": st.column_config.NumberColumn("Coverage", format="%.0f"),
            "link": st.column_config.LinkColumn("CV", display_text="open"),
        },
    )

    st.download_button(
        "Download ranked results as CSV",
        table.to_csv(index=False).encode("utf-8"),
        file_name=f"ranked_{role.lower().replace(' ', '_')}.csv",
        mime="text/csv",
    )

    if failed:
        with st.expander(f"{failed} CVs could not be read — why"):
            st.dataframe(
                table[table["score"].isna()][["name", "verdict", "note", "link"]],
                width="stretch", hide_index=True,
            )
