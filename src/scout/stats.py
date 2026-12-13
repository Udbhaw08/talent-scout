"""All numbers in the brief come from here, never from the LLM."""
from collections import Counter
from statistics import quantiles

SKILL_ALIASES = {
    "postgres": "postgresql",
    "js": "javascript",
    "ts": "typescript",
    "py": "python",
    "python3": "python",
    "powerbi": "power bi",
    "ms excel": "excel",
    "microsoft excel": "excel",
    "k8s": "kubernetes",
    "reactjs": "react",
    "react.js": "react",
    "nodejs": "node.js",
    "nextjs": "next.js",
    "vuejs": "vue.js",
    "vue": "vue.js",
    "amazon web services": "aws",
    "google cloud": "gcp",
    "google cloud platform": "gcp",
    "microsoft azure": "azure",
    "mssql": "sql server",
    "sklearn": "scikit-learn",
    "ml": "machine learning",
    "ai": "artificial intelligence",
    "genai": "generative ai",
    "pyspark": "spark",
    "apache spark": "spark",
    "apache airflow": "airflow",
    "cpp": "c++",
    "csharp": "c#",
    "golang": "go",
    "cicd": "ci/cd",
    "rest apis": "rest api",
    "restful": "rest api",
}


def normalise(skill):
    s = " ".join(skill.lower().split())
    return SKILL_ALIASES.get(s, s)


def skill_counts(extractions):
    return Counter(s for e in extractions for s in {normalise(x) for x in e["skills"]} if s)


def annualise(value, country):
    """Heuristic period detection. Returns an annual figure or None if implausible."""
    if not value or value <= 0:
        return None
    if (country or "").lower() == "in":
        if value >= 100_000:
            return value
        return value * 12 if value >= 5_000 else None
    if value >= 10_000:
        return value
    return value * 2080 if value < 200 else None


def pay_stats(postings, country):
    pay = []
    for p in postings:
        if p["predicted"]:
            continue
        vals = [a for v in (p["salary_min"], p["salary_max"]) if (a := annualise(v, country))]
        if vals:
            pay.append(sum(vals) / len(vals))
    share = len(pay) / len(postings) if postings else 0
    if len(pay) < 5:
        return {"n": len(pay), "share": share}
    q1, med, q3 = quantiles(pay, n=4, method="inclusive")
    return {"n": len(pay), "share": share, "p25": q1, "median": med, "p75": q3}


def confidence(n, share=None):
    level = "High" if n >= 50 else "Medium" if n >= 15 else "Low"
    if level == "High" and share is not None and share < 0.4:
        return "Medium"
    return level
