from scout import stats


def test_skill_variants_counted_once_per_posting():
    counts = stats.skill_counts([
        {"skills": ["Postgres", "PostgreSQL", "PySpark", "Apache Spark", "k8s", "Kubernetes"]}
    ])
    assert counts["postgresql"] == 1
    assert counts["spark"] == 1
    assert counts["kubernetes"] == 1


def test_annualise():
    assert stats.annualise(20, "US") == 41600
    assert stats.annualise(50_000, "IN") == 600_000
    assert stats.annualise(None, "us") is None
    assert stats.annualise(1000, "in") is None


def test_predicted_salary_excluded_and_min_five():
    p = {"predicted": True, "salary_min": 90_000, "salary_max": 90_000}
    assert stats.pay_stats([p], "us")["n"] == 0
    real = [{"predicted": False, "salary_min": 100_000, "salary_max": 120_000} for _ in range(4)]
    res = stats.pay_stats(real, "us")
    assert res["n"] == 4 and "median" not in res


def test_confidence_thresholds():
    assert stats.confidence(50, 0.5) == "High"
    assert stats.confidence(50, 0.3) == "Medium"
    assert stats.confidence(15) == "Medium"
    assert stats.confidence(14) == "Low"
