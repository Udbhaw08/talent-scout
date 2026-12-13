# Talent Market Scout Agent

Turns a hiring request into an evidence-backed talent market brief using **LangGraph**, **LangChain**, and the **Adzuna API**.

## Architecture

- **Explicit `StateGraph`** (`src/scout/graph.py`, `src/scout/state.py`):
  `intake -> (unclear?) clarify [interrupt #1] -> intake -> plan -> approve_plan [interrupt #2] -> fetch <-> broaden (max 2 retries) -> Send(analyse_batch) x N -> write_brief`
- **Human-in-the-loop (2 pauses)**:
  1. `clarify`: pauses with 1–3 targeted questions when role or location is ambiguous; resumes via `Command(resume=...)`.
  2. `approve_plan`: pauses before fetching so the user can approve or edit title variants and `max_days_old`.
- **Deterministic stats** (`src/scout/stats.py`): All counts, median/IQR pay, disclosure share, and skill frequencies are computed in Python from fetched postings — never invented by the LLM.
- **Confidence thresholds**:
  - `High`: `n >= 50` postings (and `>= 40%` salary disclosure for pay insights).
  - `Medium`: `n >= 15` postings (or `n >= 50` with `< 40%` disclosure).
  - `Low`: `n < 15` postings (directional only).
- **Long-term memory**: Uses LangGraph `InMemoryStore` keyed by `user_id` to remember preferred currency across runs.

## Setup

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate  |  macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill ADZUNA_APP_ID, ADZUNA_APP_KEY, MODEL, GOOGLE_API_KEY
```

## Run

- **CLI**:
  ```bash
  python run.py "Data Analyst, Bangalore"
  python run.py "Engineer, Texas"
  ```
  Outputs are saved to `samples/` as JSON and Markdown.
- **Web UI (Streamlit)**:
  ```bash
  streamlit run app.py
  ```
- **Tests (offline, mocked)**:
  ```bash
  pytest -v
  ```

## Known Limitations

- Adzuna returns shortened descriptions, so extracted skill counts are a lower bound.
- Only countries supported by Adzuna are covered; no cross-currency conversion is performed.
- Salary period detection (hourly vs monthly vs annual) is heuristic; Adzuna-predicted salaries are excluded.
- Deduplication uses `(title, company, location)` and posting `id`, which may miss identical roles posted with slightly different titles.
- Job-ad volume reflects employer demand, not active talent supply.

Data: The Adzuna API.
