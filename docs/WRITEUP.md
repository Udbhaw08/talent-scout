# Talent Market Scout Agent — 1-Page Write-Up

## 1. Architecture
The agent is built as a typed LangGraph `StateGraph` (`ScoutState`) separating LLM reasoning, external tool execution, and deterministic math:
- **Intake & Planning (`intake`, `plan`)**: Pydantic structured output (`Intake`, `SearchPlan`) parses role, location, Adzuna country code, and optional preferences, generating 2–3 realistic title variants.
- **Search & Retry Loop (`fetch`, `broaden`)**: `search_jobs` is bound as a `@tool(response_format="content_and_artifact")` so raw Adzuna payloads stay in tool artifacts while summaries return to the model. If fewer than `MIN_POSTINGS` (30) unique ads are found, `broaden` widens `max_days_old` to 90 and, on the second retry, clears the city/state filter to search the full country (capped at `MAX_RETRIES = 2`).
- **Parallel Batch Analysis (`Send("analyse_batch")`)**: Postings are chunked into batches of 25 and analysed in parallel with `operator.add` reducing `extractions`.
- **Deterministic Stats (`stats.py`) & Brief (`write_brief`)**: Every number (median/IQR pay, disclosure %, skill counts with `SKILL_ALIASES` merging, recency, and confidence tags) is computed in Python. The LLM only writes the 2–3 sentence `Narrative` from those verified facts (with a deterministic fallback if the LLM fails).

## 2. Human-in-the-Loop & Memory
Two `interrupt()` checkpoints keep the user in control without losing state (`InMemorySaver` checkpointer):
1. **Clarification (`clarify`)**: Triggered only when role or location is genuinely ambiguous (e.g., `"Engineer, Texas"`), asking 1–3 targeted questions and resuming via `Command(resume=...)`. Clear requests like `"Data Analyst, Bangalore"` skip straight to `plan`.
2. **Plan Approval (`approve_plan`)**: Pauses before calling Adzuna so the user can approve or edit the search title variants and lookback window (`max_days_old`).
Both CLI (`run.py`) and Streamlit (`app.py`) handle these interrupts on a stable `thread_id`. A LangGraph `InMemoryStore` persists the user's preferred currency across separate `thread_id` runs.

## 3. Failure Modes
- **Truncated descriptions**: Adzuna snippets truncate full job descriptions, causing skill counts to be a lower bound.
- **Heuristic pay normalisation**: Detecting hourly vs. monthly vs. annual pay from raw numbers can miss unusual rates (e.g., daily contractor rates), and Adzuna-predicted salaries are excluded, reducing sample size.
- **API rate limits & outages**: Adzuna `429` or timeouts retry 3 times with backoff; if all retries fail, the graph records the error in `run_notes` and produces a directional brief (or placeholder if 0 postings) instead of crashing.
- **Ambiguous user answers**: One clarification round is enforced; vague answers become explicit stated assumptions in `run_notes` to prevent infinite loops.

## 4. What's Next
With more time:
- Replace `InMemorySaver` / `InMemoryStore` with `SqliteSaver` / `PostgresStore` for durable persistence across server restarts.
- Add full-description enrichment where publisher terms permit, plus currency conversion for multi-country comparisons.
- Deploy the Streamlit app with LangSmith tracing for production observability.
