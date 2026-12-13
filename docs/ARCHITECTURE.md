# Architecture
intake -> (unclear?) clarify [interrupt] -> intake
intake -> plan -> fetch -> (too few and retries<2?) broaden -> fetch
fetch -> Send(analyse_batch) x N -> write_brief -> END
fetch -> write_brief (when nothing found)

## State (state.py)
request: raw text | intake: parsed role/location/country | questions, answers: clarification Q&A
plan: search plan | postings: deduped ads | total_matches: API match count | retries
api_errors | extractions: per-posting skills (reducer: list add) | assumptions | brief

## Decisions
- One clarification round; a still-vague answer becomes a stated assumption (no endless loop).
- Enough = 30 unique postings (MIN_POSTINGS).
- Target 250, batches of 25 run in parallel.
- Confidence: High n>=50, Medium n>=15, else Low. Pay High also needs >=40% disclosure.
- Adzuna-predicted salaries are excluded from pay stats.

## Known limits (verify and keep honest in the write-up)
Adzuna descriptions are truncated snippets, so skills are under-counted. Limited countries. No currency conversion.
Hourly/monthly detection is a heuristic. Dedupe is by title+company+location. Talent supply is not observable from job ads.
