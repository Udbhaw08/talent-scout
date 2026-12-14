import html
import json
import sys
import uuid
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

sys.path.insert(0, str(Path(__file__).parent / "src"))
from run import to_markdown  # noqa: E402
from scout.graph import build_graph  # noqa: E402
from scout.state import Brief  # noqa: E402
from scout.store import SqliteStore  # noqa: E402

load_dotenv()

st.set_page_config(page_title="Talent Market Scout", layout="wide", initial_sidebar_state="collapsed")

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Fira+Code:wght@500;600&family=Fira+Sans:wght@400;500;600;700&display=swap');

:root {
  --bg: #0B1120;
  --card: #111827;
  --card-2: #1E293B;
  --primary: #3B82F6;
  --accent: #F59E0B;
  --text: #F8FAFC;
  --muted: #94A3B8;
  --border: #1E293B;
  --border-hi: #334155;
}

html, body, [data-testid="stAppViewContainer"], [class*="css"] {
  font-family: 'Fira Sans', -apple-system, BlinkMacSystemFont, sans-serif;
  background-color: var(--bg) !important;
  color: var(--text) !important;
}

.block-container {
  padding: 0.65rem 1.3rem 0.5rem 1.3rem !important;
  max-width: 100% !important;
}

header[data-testid="stHeader"], footer, #MainMenu {
  display: none !important;
}

/* Top bar */
.brand-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 0.4rem;
}
.brand-title {
  font-size: 1.15rem;
  font-weight: 700;
  color: #60A5FA;
  letter-spacing: -0.02em;
}
.brand-sub {
  font-size: 0.76rem;
  color: var(--muted);
  margin-left: 0.55rem;
}
.mem-pill {
  font-family: 'Fira Code', monospace;
  font-size: 0.7rem;
  background: #1E293B;
  color: #93C5FD;
  border: 1px solid #334155;
  padding: 0.16rem 0.55rem;
  border-radius: 999px;
}

/* Flow Pipeline (Screenshot 3) */
.flow-wrap {
  display: flex;
  align-items: stretch;
  gap: 0.35rem;
  background: var(--card);
  border: 1px solid var(--border-hi);
  border-radius: 10px;
  padding: 0.45rem 0.6rem;
  margin-bottom: 0.55rem;
}
.flow-node {
  flex: 1;
  border-radius: 8px;
  padding: 0.34rem 0.5rem;
  border: 1px solid #334155;
  background: #0F172A;
  display: flex;
  flex-direction: column;
  justify-content: center;
  min-width: 0;
}
.flow-node.done {
  background: rgba(59, 130, 246, 0.14);
  border-color: #3B82F6;
}
.flow-node.paused {
  background: rgba(245, 158, 11, 0.14);
  border: 1.5px solid #F59E0B;
}
.flow-node.skipped {
  background: #0F172A;
  border-style: dashed;
  border-color: #334155;
  opacity: 0.6;
}
.flow-title {
  font-size: 0.74rem;
  font-weight: 700;
  color: #F8FAFC;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.flow-sub {
  font-size: 0.65rem;
  color: #94A3B8;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.flow-tag {
  font-family: 'Fira Code', monospace;
  font-size: 0.6rem;
  font-weight: 600;
  margin-top: 0.1rem;
  text-transform: uppercase;
}
.tag-done { color: #60A5FA; }
.tag-paused { color: #FBBF24; }
.tag-skipped { color: #64748B; }
.tag-pending { color: #64748B; }
.flow-arrow {
  display: flex;
  align-items: center;
  color: #475569;
  font-weight: 700;
  font-size: 0.85rem;
}

/* Bento Cards */
.bento-card {
  background: var(--card);
  border: 1px solid var(--border-hi);
  border-radius: 10px;
  padding: 0.62rem 0.78rem;
  margin-bottom: 0.45rem;
  color: var(--text);
}
.card-label {
  font-size: 0.65rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: #94A3B8;
  margin-bottom: 0.28rem;
}
.outlook-badge {
  display: inline-block;
  font-size: 0.73rem;
  font-weight: 700;
  padding: 0.14rem 0.52rem;
  border-radius: 999px;
  margin-right: 0.4rem;
}
.out-fav { background: rgba(16, 185, 129, 0.18); color: #34D399; border: 1px solid rgba(16, 185, 129, 0.4); }
.out-comp { background: rgba(245, 158, 11, 0.18); color: #FBBF24; border: 1px solid rgba(245, 158, 11, 0.4); }
.out-hard { background: rgba(239, 68, 68, 0.18); color: #F87171; border: 1px solid rgba(239, 68, 68, 0.4); }

.summary-txt {
  font-size: 0.81rem;
  line-height: 1.38;
  color: #E2E8F0;
  margin: 0;
}
.rec-grid {
  display: grid;
  grid-template-columns: 1fr;
  gap: 0.34rem;
}
.rec-val {
  font-size: 0.86rem;
  font-weight: 700;
  color: #93C5FD;
  line-height: 1.25;
}
.skill-chip {
  display: inline-block;
  font-family: 'Fira Code', monospace;
  font-size: 0.68rem;
  background: rgba(59, 130, 246, 0.15);
  color: #93C5FD;
  border: 1px solid rgba(59, 130, 246, 0.35);
  padding: 0.1rem 0.42rem;
  border-radius: 6px;
  margin: 0.1rem 0.18rem 0.1rem 0;
}

/* Insights panel */
.insights-scroll {
  max-height: 62vh;
  overflow-y: auto;
  padding-right: 0.25rem;
}
.insight-item {
  background: #0F172A;
  border: 1px solid #1E293B;
  border-left: 3px solid #3B82F6;
  border-radius: 8px;
  padding: 0.44rem 0.58rem;
  margin-bottom: 0.38rem;
}
.conf-pill {
  font-family: 'Fira Code', monospace;
  font-size: 0.64rem;
  font-weight: 600;
  padding: 0.08rem 0.38rem;
  border-radius: 5px;
  margin-right: 0.3rem;
}
.conf-High { background: rgba(16, 185, 129, 0.2); color: #34D399; }
.conf-Medium { background: rgba(245, 158, 11, 0.2); color: #FBBF24; }
.conf-Low { background: rgba(148, 163, 184, 0.2); color: #CBD5E1; }
.n-pill {
  font-family: 'Fira Code', monospace;
  font-size: 0.64rem;
  color: #CBD5E1;
  background: #1E293B;
  border: 1px solid #334155;
  padding: 0.08rem 0.35rem;
  border-radius: 5px;
}
.insight-txt {
  font-size: 0.79rem;
  color: #F1F5F9;
  margin: 0.22rem 0 0.2rem 0;
  line-height: 1.32;
}
.ev-row {
  display: flex;
  flex-wrap: wrap;
  gap: 0.26rem;
}
.ev-link {
  font-size: 0.66rem;
  color: #93C5FD !important;
  background: rgba(59, 130, 246, 0.14);
  border: 1px solid rgba(59, 130, 246, 0.3);
  border-radius: 5px;
  padding: 0.06rem 0.38rem;
  text-decoration: none;
  max-width: 230px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.ev-link:hover {
  background: rgba(59, 130, 246, 0.28);
}

.notes-scroll {
  max-height: 62vh;
  overflow-y: auto;
}
.note-line {
  font-size: 0.75rem;
  color: #CBD5E1;
  padding: 0.22rem 0;
  border-bottom: 1px solid #1E293B;
  line-height: 1.32;
}
.note-line:last-child { border-bottom: none; }
</style>
""",
    unsafe_allow_html=True,
)


@st.cache_resource
def get_runtime():
    checkpointer = InMemorySaver()
    store = SqliteStore()
    return build_graph(checkpointer=checkpointer, store=store), store


graph, store = get_runtime()

if "thread_id" not in st.session_state:
    st.session_state.thread_id = str(uuid.uuid4())
if "result" not in st.session_state:
    st.session_state.result = None
if "request_text" not in st.session_state:
    st.session_state.request_text = ""
if "user_id" not in st.session_state:
    st.session_state.user_id = "default"
if "last_error" not in st.session_state:
    st.session_state.last_error = ""


def _run_graph(payload, cfg):
    st.session_state.last_error = ""
    try:
        return graph.invoke(payload, cfg)
    except Exception as e:
        st.session_state.last_error = f"Gemini LLM / Graph API error ({type(e).__name__}): {e}"
        return None

user_id = st.session_state.user_id
saved = store.get(("preferences", user_id), "currency")
pref_currency = saved.value.get("currency", "") if saved else ""
config = {"configurable": {"thread_id": st.session_state.thread_id, "user_id": user_id}}

# --- Row 1: Header & Controls ---
past_runs = store.list_runs(limit=12)
h_left, h_mem, h_hist = st.columns([5.8, 1.5, 1.5])
with h_left:
    st.markdown(
        "<div class='brand-row'><div><span class='brand-title'>Talent Market Scout</span>"
        "<span class='brand-sub'>LangGraph StateGraph · Human-in-the-Loop · Adzuna API</span></div></div>",
        unsafe_allow_html=True,
    )
with h_mem:
    mem_lbl = f"Memory: {pref_currency or 'none'}"
    with st.popover(mem_lbl, use_container_width=True):
        new_uid = st.text_input("User ID", value=user_id)
        cur_opts = ["", "INR", "USD", "GBP", "EUR", "CAD", "AUD", "SGD"]
        cur_idx = cur_opts.index(pref_currency) if pref_currency in cur_opts else 0
        new_cur = st.selectbox("Preferred Currency", cur_opts, index=cur_idx)
        if st.button("Save Memory", use_container_width=True):
            st.session_state.user_id = new_uid.strip() or "default"
            if new_cur:
                store.put(("preferences", st.session_state.user_id), "currency", {"currency": new_cur})
            else:
                store.delete(("preferences", st.session_state.user_id), "currency")
            st.rerun()
with h_hist:
    with st.popover(f"History ({len(past_runs)})", use_container_width=True):
        if not past_runs:
            st.caption("No saved runs yet.")
        for r in past_runs:
            if st.button(f"{r['request']} ({r['created_at']})", key=f"hist_{r['id']}", use_container_width=True):
                st.session_state.request_text = r["request"]
                st.session_state.result = {"brief": Brief(**r["brief"]), "answers": "loaded"}
                st.rerun()

result = st.session_state.result
has_brief = bool(result and "brief" in result)

c_in, c_go, c_new, c_md, c_json = st.columns([5.2, 1.2, 0.8, 1.0, 1.0])
with c_in:
    req_input = st.text_input(
        "Hiring request",
        value=st.session_state.request_text,
        placeholder="Enter hiring request (e.g. Data Analyst, Bangalore  or  Engineer, Texas)",
        label_visibility="collapsed",
    )
with c_go:
    scout_clicked = st.button("Scout Market", type="primary", use_container_width=True)
with c_new:
    if st.button("Reset", use_container_width=True):
        st.session_state.thread_id = str(uuid.uuid4())
        st.session_state.result = None
        st.session_state.request_text = ""
        st.rerun()
with c_md:
    if has_brief:
        md_text = to_markdown(st.session_state.request_text or "Market Brief", result["brief"])
        st.download_button("Export MD", md_text, file_name="market-brief.md", mime="text/markdown", use_container_width=True)
with c_json:
    if has_brief:
        st.download_button(
            "Export JSON",
            json.dumps(result["brief"].model_dump(), indent=2),
            file_name="market-brief.json",
            mime="application/json",
            use_container_width=True,
        )

if scout_clicked and req_input.strip():
    st.session_state.thread_id = str(uuid.uuid4())
    st.session_state.request_text = req_input.strip()
    config = {"configurable": {"thread_id": st.session_state.thread_id, "user_id": user_id}}
    with st.spinner("Running Intake & Planning..."):
        out = _run_graph({"request": req_input.strip()}, config)
        if out is not None:
            st.session_state.result = out
    st.rerun()

result = st.session_state.result
if st.session_state.last_error:
    st.error(st.session_state.last_error)


# --- Row 2: Live Agent Flow Diagram (Screenshot 3) ---
def _flow_statuses(res):
    if not res:
        return ["pending"] * 6
    if "__interrupt__" in res:
        ptype = res["__interrupt__"][0].value.get("type")
        if ptype == "clarify":
            return ["done", "paused", "pending", "pending", "pending", "pending"]
        clarify_st = "done" if res.get("answers") else "skipped"
        return ["done", clarify_st, "done", "paused", "pending", "pending"]
    clarify_st = "done" if res.get("answers") else "skipped"
    return ["done", clarify_st, "done", "done", "done", "done"]


statuses = _flow_statuses(result)
steps_meta = [
    ("1. Intake Request", "Role, location, currency"),
    ("2. Clarify [HITL]", "Request clear? 1-3 Qs"),
    ("3. Plan & Gather", "Titles, fetch, broaden <=2"),
    ("3b. Approve Plan [HITL]", "Edit titles & lookback"),
    ("4. Analyse Batches", "Demand, Pay, Skills"),
    ("5. Market Brief", "Summary, Insights, Notes"),
]
flow_parts = []
for idx, ((title, sub), st_cls) in enumerate(zip(steps_meta, statuses)):
    tag_cls = f"tag-{st_cls}"
    flow_parts.append(
        f"<div class='flow-node {st_cls}'>"
        f"<div class='flow-title'>{title}</div>"
        f"<div class='flow-sub'>{sub}</div>"
        f"<div class='flow-tag {tag_cls}'>{st_cls}</div>"
        f"</div>"
    )
    if idx < len(steps_meta) - 1:
        flow_parts.append("<div class='flow-arrow'>&rarr;</div>")

st.markdown(f"<div class='flow-wrap'>{''.join(flow_parts)}</div>", unsafe_allow_html=True)

# --- Row 3: Single-Screen Main Stage ---
if not result:
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown(
            "<div class='bento-card'><div class='card-label'>Steps 1-2 · Intake & Clarify</div>"
            "<p class='summary-txt'>Parses role, location, country & currency into typed <code>ScoutState</code>. "
            "If ambiguous (e.g. <b>Engineer, Texas</b>), pauses via <code>interrupt()</code> for 1-3 targeted questions. "
            "Clear requests skip straight to planning.</p></div>",
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            "<div class='bento-card'><div class='card-label'>Steps 3-4 · Gather & Analyse</div>"
            "<p class='summary-txt'>Generates title variants, pauses for plan approval, fetches real Adzuna ads via "
            "<code>@tool</code>, deduplicates, and broadens up to 2 times if &lt;30 postings. Analyses batches in parallel "
            "using LangGraph <code>Send</code> across Demand, Pay & Skills.</p></div>",
            unsafe_allow_html=True,
        )
    with c3:
        st.markdown(
            "<div class='bento-card'><div class='card-label'>Step 5 · Confidence & Outlook</div>"
            "<p class='summary-txt'><b>High:</b> n&ge;50 (&ge;40% pay disclosure) &nbsp;|&nbsp; "
            "<b>Medium:</b> n&ge;15 &nbsp;|&nbsp; <b>Low:</b> n&lt;15.<br/>"
            "<b>Outlook:</b> <i>Favourable</i>, <i>Competitive</i>, or <i>Hard to fill</i> with a one-line reason "
            "and clickable evidence links.</p></div>",
            unsafe_allow_html=True,
        )

elif "__interrupt__" in result:
    payload = result["__interrupt__"][0].value
    _, mid, _ = st.columns([1, 2.2, 1])
    with mid:
        if payload.get("type") == "plan_approval":
            st.markdown(
                f"<div class='bento-card'><div class='card-label'>Human-in-the-Loop · Search Plan Approval</div>"
                f"<p class='summary-txt'>Market: <b>{html.escape(payload['country'].upper())}</b> &nbsp;|&nbsp; "
                f"Location: <b>{html.escape(payload['location'] or 'Whole country')}</b></p></div>",
                unsafe_allow_html=True,
            )
            with st.form("plan_form"):
                titles_str = st.text_input("Job title variants (comma-separated, max 4)", value=", ".join(payload["titles"]))
                days = st.number_input("Lookback window (max_days_old)", min_value=7, max_value=90, value=int(payload["max_days_old"]))
                if st.form_submit_button("Approve & Fetch Postings", type="primary", use_container_width=True):
                    titles = [t.strip() for t in titles_str.split(",") if t.strip()][:4]
                    with st.spinner("Fetching Adzuna postings & analysing batches..."):
                        out = _run_graph(
                            Command(resume={"titles": titles, "max_days_old": int(days)}), config
                        )
                        if out is not None:
                            st.session_state.result = out
                    st.rerun()
        else:
            qs_html = "".join(
                f"<li style='margin:0.3rem 0;color:#F8FAFC'>{html.escape(q)}</li>"
                for q in payload.get("questions", [])
            )
            st.markdown(
                f"<div class='bento-card'><div class='card-label'>Human-in-the-Loop · Clarification Needed</div>"
                f"<ul style='margin:0.25rem 0 0 1.1rem;padding:0;font-size:0.9rem;color:#F8FAFC'>{qs_html}</ul></div>",
                unsafe_allow_html=True,
            )
            with st.form("clarify_form"):
                answer = st.text_input("Your answer", placeholder="e.g. Software Engineer in Austin")
                if st.form_submit_button("Resume Graph", type="primary", use_container_width=True):
                    with st.spinner("Updating search plan..."):
                        out = _run_graph(Command(resume=answer), config)
                        if out is not None:
                            st.session_state.result = out
                    st.rerun()

elif has_brief:
    b = result["brief"]
    if result.get("api_errors"):
        st.warning(
            "Partial API error recovered gracefully — "
            + " | ".join(dict.fromkeys(result["api_errors"]))
        )
    col_left, col_mid, col_right = st.columns([1.05, 1.45, 0.95])

    # Left: Outlook, Summary, Recommendations
    with col_left:
        out_cls = "out-fav" if b.outlook == "Favourable" else "out-hard" if b.outlook == "Hard to fill" else "out-comp"
        st.markdown(
            f"<div class='bento-card'><div class='card-label'>Hiring Outlook</div>"
            f"<span class='outlook-badge {out_cls}'>{html.escape(b.outlook)}</span>"
            f"<span style='font-size:0.78rem;color:#CBD5E1'>{html.escape(b.outlook_reason)}</span></div>",
            unsafe_allow_html=True,
        )
        st.markdown(
            f"<div class='bento-card'><div class='card-label'>Executive Summary</div>"
            f"<p class='summary-txt'>{html.escape(b.summary)}</p></div>",
            unsafe_allow_html=True,
        )
        skills_html = (
            "".join(f"<span class='skill-chip'>{html.escape(s)}</span>" for s in b.top_skills)
            or "<span class='summary-txt'>n/a</span>"
        )
        st.markdown(
            f"<div class='bento-card'><div class='card-label'>Recommendations</div>"
            f"<div class='rec-grid'>"
            f"<div><span style='font-size:0.68rem;color:#94A3B8'>Suggested Title</span>"
            f"<div class='rec-val'>{html.escape(b.recommended_title)}</div></div>"
            f"<div><span style='font-size:0.68rem;color:#94A3B8'>Salary Band</span>"
            f"<div class='rec-val'>{html.escape(b.salary_band)}</div></div>"
            f"<div><span style='font-size:0.68rem;color:#94A3B8'>Lead Skills</span>"
            f"<div style='margin-top:0.12rem'>{skills_html}</div></div>"
            f"</div></div>",
            unsafe_allow_html=True,
        )

    # Center: Insights with Confidence, n, and Inline Evidence Links
    with col_mid:
        cards_html = []
        for item in b.insights:
            ev_links = []
            for ev in getattr(item, "evidence", []) or []:
                lbl = f"{ev.get('title', 'Posting')} · {ev.get('company', '')}".strip(" ·")
                ev_links.append(
                    f"<a class='ev-link' href='{html.escape(ev['url'])}' target='_blank' rel='noopener'>"
                    f"{html.escape(lbl)} &nearr;</a>"
                )
            ev_block = f"<div class='ev-row'>{''.join(ev_links)}</div>" if ev_links else ""
            cards_html.append(
                f"<div class='insight-item'>"
                f"<div><span class='conf-pill conf-{item.confidence}'>{item.confidence}</span>"
                f"<span class='n-pill'>n={item.postings}</span></div>"
                f"<div class='insight-txt'>{html.escape(item.finding)}</div>"
                f"{ev_block}</div>"
            )
        inner = "".join(cards_html) or "<p class='summary-txt'>No insights available for 0 relevant postings.</p>"
        st.markdown(
            f"<div class='bento-card'><div class='card-label'>Market Insights &amp; Traceable Evidence</div>"
            f"<div class='insights-scroll'>{inner}</div></div>",
            unsafe_allow_html=True,
        )

    # Right: Run Notes & Assumptions
    with col_right:
        notes_html = "".join(f"<div class='note-line'>&bull; {html.escape(n)}</div>" for n in b.run_notes)
        st.markdown(
            f"<div class='bento-card'><div class='card-label'>Run Notes &amp; Assumptions</div>"
            f"<div class='notes-scroll'>{notes_html}</div></div>",
            unsafe_allow_html=True,
        )
