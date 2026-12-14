import os
import time
import requests
from langchain_core.tools import tool

URL = "https://api.adzuna.com/v1/api/jobs/{country}/search/{page}"


def _get(url, params):
    for attempt in range(3):
        try:
            r = requests.get(url, params=params, timeout=20)
            if r.status_code == 429 or r.status_code >= 500:
                error = f"Adzuna API: HTTP {r.status_code}"
            elif r.ok:
                return r.json(), None
            else:
                return None, f"Adzuna API: HTTP {r.status_code}"  # do not log URL: it has keys
        except (requests.RequestException, ValueError) as e:
            error = f"Adzuna API: {type(e).__name__}"
        time.sleep(5 * (attempt + 1))
    return None, error


def _clean(j):
    return {
        "id": str(j.get("id")),
        "title": j.get("title", ""),
        "company": (j.get("company") or {}).get("display_name", ""),
        "location": (j.get("location") or {}).get("display_name", ""),
        "description": j.get("description", ""),
        "created": j.get("created", ""),
        "salary_min": j.get("salary_min"),
        "salary_max": j.get("salary_max"),
        "predicted": str(j.get("salary_is_predicted", "0")) == "1",
        "url": j.get("redirect_url", ""),
    }


@tool(response_format="content_and_artifact")
def search_jobs(title: str, country: str, location: str = "", max_days_old: int = 30, pages: int = 3):
    """Search real job ads by title. country is an Adzuna code (in, us, gb). Up to 50 ads per page."""
    app_id, app_key = os.getenv("ADZUNA_APP_ID"), os.getenv("ADZUNA_APP_KEY")
    if not app_id or not app_key:
        err = "Adzuna API: Missing ADZUNA_APP_ID or ADZUNA_APP_KEY"
        return f"{title!r}: error {err}", {"jobs": [], "total": 0, "error": err}
    jobs, total, error = [], 0, None
    for page in range(1, min(pages, 5) + 1):
        params = {"app_id": app_id, "app_key": app_key,
                  "title_only": title, "results_per_page": 50, "max_days_old": max_days_old}
        if location:
            params["where"] = location
        data, error = _get(URL.format(country=country.lower(), page=page), params)
        if error:
            break
        total = data.get("count", total)
        jobs += [_clean(j) for j in data.get("results", [])]
        if len(data.get("results", [])) < 50:
            break
        time.sleep(2.5)  # stay under the per-minute limit
    summary = f"{title!r}: fetched {len(jobs)} of {total}" + (f"; error {error}" if error else "")
    return summary, {"jobs": jobs, "total": total, "error": error}


def dedupe(jobs):
    seen, out = set(), []
    for j in jobs:
        key = tuple(" ".join(j[k].lower().split()) for k in ("title", "company", "location"))
        if j["id"] not in seen and key not in seen:
            seen.update([j["id"], key])
            out.append(j)
    return out
