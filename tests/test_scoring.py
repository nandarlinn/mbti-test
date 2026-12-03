from app.calculator import MBTICalculator
from app.scoring import dimension_features

calc = MBTICalculator()
Q = calc.questions


def all_answers(value):
    return {q["id"]: value for q in Q}


def answers_toward(letters, strength=2):
    """Answer every question so that the given letters win."""
    out = {}
    for q in Q:
        out[q["id"]] = strength if q["agree_trait"] in letters else -strength
    return out


def test_all_neutral_is_tie_and_uses_tiebreak():
    r = calc.calculate(all_answers(0))
    assert r["type"] == "INFP"
    assert all(d["tie"] and d["borderline"] and d["low_confidence"] for d in r["dimensions"])
    assert r["warnings"]  # low confidence + unclear warnings
    assert len(r["notes"]) == 4


def test_strong_answers_give_full_clarity():
    for t in ("ESTJ", "INFP", "ENTP", "ISFJ"):
        r = calc.calculate(answers_toward(set(t)))
        assert r["type"] == t
        for d in r["dimensions"]:
            assert d["clarity"] == "very_clear"
            assert max(d["pct_first"], d["pct_second"]) == 100
        assert r["warnings"] == [] and r["similar_types"] == []
        assert r["profile"]["type"] == t


def test_percentages_normalised_per_dimension():
    feats = dimension_features(Q, all_answers(2))
    for f in feats.values():
        assert 0 <= f["pct_first"] <= 100
        assert f["answered_count"] > 0


def test_borderline_dimension_gives_similar_type():
    ans = answers_toward(set("INTJ"))
    # make J-P nearly even: flip answers on J-P questions until ~50/50
    jp = [q for q in Q if q["dimension"] == "J-P"]
    for q in jp[: len(jp) // 2]:
        ans[q["id"]] = -ans[q["id"]]
    r = calc.calculate(ans)
    jp_dim = next(d for d in r["dimensions"] if d["dimension"] == "J-P")
    assert jp_dim["borderline"]
    sims = {s["type"] for s in r["similar_types"]}
    other = "INTP" if r["type"] == "INTJ" else "INTJ"
    assert other in sims
