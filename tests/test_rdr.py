import pytest

from app.rdr import KnowledgeBase, Node, RuleError, check, evaluate_tree

TREE = {
    "id": "R0", "if": True, "then": {"x": "default", "tags": ["root"]},
    "except": {
        "id": "R1", "if": {"attr": "n", "op": ">", "value": 10}, "then": {"x": "big"},
        "except": {"id": "R2", "if": {"attr": "n", "op": ">", "value": 100},
                   "then": {"x": "huge", "tags": ["huge"]}},
        "else": {"id": "R3", "if": {"attr": "n", "op": "==", "value": 0}, "then": {"x": "$name"}},
    },
}


def run(n, name="zero"):
    return evaluate_tree(Node.from_dict(TREE), {"n": n, "name": name}, "t")


def test_default_when_no_exception_fires():
    r = run(5)
    assert r.conclusion["x"] == "default"
    assert [f["rule"] for f in r.fired] == ["R0"]


def test_exception_overrides_parent():
    assert run(50).conclusion["x"] == "big"


def test_nested_exception_and_list_merge():
    r = run(500)
    assert r.conclusion == {"x": "huge", "tags": ["root", "huge"]}
    assert [f["rule"] for f in r.fired] == ["R0", "R1", "R2"]


def test_else_branch_and_placeholder():
    r = run(0, name="ZERO")
    assert r.conclusion["x"] == "ZERO"
    assert [f["rule"] for f in r.fired] == ["R0", "R3"]


def test_compound_conditions():
    case = {"a": 1, "b": [1, 2]}
    assert check({"all": [{"attr": "a", "op": "==", "value": 1}, {"attr": "b", "op": "contains", "value": 2}]}, case)
    assert check({"any": [{"attr": "a", "op": "==", "value": 9}, {"attr": "a", "op": "in", "value": [1, 3]}]}, case)
    assert check({"not": {"attr": "a", "op": "<", "value": 0}}, case)


def test_unknown_operator_and_attribute():
    with pytest.raises(RuleError):
        check({"attr": "a", "op": "~", "value": 1}, {"a": 1})
    with pytest.raises(RuleError):
        check({"attr": "zzz", "op": "==", "value": 1}, {"a": 1})


def test_kb_merges_lists_across_trees():
    kb = KnowledgeBase.from_dict({"trees": {
        "a": {"id": "A", "if": True, "then": {"notes": ["a"]}},
        "b": {"id": "B", "if": True, "then": {"notes": ["b"]}},
    }})
    concl, trace = kb.evaluate({})
    assert concl["notes"] == ["a", "b"]
    assert len(trace) == 2
