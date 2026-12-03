"""Ripple Down Rules (RDR) engine.

Each knowledge base is a set of independent trees. A tree is a Single-Classification
RDR tree: every node has a condition, a conclusion, an ``except`` child (tried when the
node fires, to refine/override it) and an ``else`` child (tried when it does not fire).

Conclusions are dicts. Along the path of fired nodes they are merged: later (more
specific) nodes override keys of earlier ones, list values are appended. String values
starting with ``$`` are replaced by the case attribute of that name (e.g. ``"$first"``).

Rules are stored as JSON so that new exception rules can be added without code changes.
Conditions are declarative and never ``eval``-ed:

    {"attr": "diff", "op": "<", "value": 10}
    {"all": [cond, ...]}   {"any": [cond, ...]}   {"not": cond}   true
"""

from __future__ import annotations

import json
import operator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

OPS = {
    "<": operator.lt,
    "<=": operator.le,
    ">": operator.gt,
    ">=": operator.ge,
    "==": operator.eq,
    "!=": operator.ne,
    "in": lambda a, b: a in b,
    "contains": lambda a, b: b in a,
}


class RuleError(ValueError):
    pass


@dataclass
class Node:
    id: str
    condition: Any
    conclusion: dict
    description: str = ""
    except_child: Node | None = None
    else_child: Node | None = None
    cornerstone: dict | None = None

    @classmethod
    def from_dict(cls, d: dict) -> Node:
        if "id" not in d:
            raise RuleError(f"rule without id: {d}")
        return cls(
            id=d["id"],
            condition=d.get("if", True),
            conclusion=d.get("then", {}),
            description=d.get("desc", ""),
            except_child=cls.from_dict(d["except"]) if d.get("except") else None,
            else_child=cls.from_dict(d["else"]) if d.get("else") else None,
            cornerstone=d.get("cornerstone"),
        )


def check(cond: Any, case: dict) -> bool:
    if cond is True or cond is None:
        return True
    if cond is False:
        return False
    if not isinstance(cond, dict):
        raise RuleError(f"invalid condition: {cond!r}")
    if "all" in cond:
        return all(check(c, case) for c in cond["all"])
    if "any" in cond:
        return any(check(c, case) for c in cond["any"])
    if "not" in cond:
        return not check(cond["not"], case)
    op = cond.get("op")
    if op not in OPS:
        raise RuleError(f"unknown operator: {op!r}")
    attr = cond.get("attr")
    if attr not in case:
        raise RuleError(f"case has no attribute {attr!r}")
    return OPS[op](case[attr], cond.get("value"))


def _resolve(value: Any, case: dict) -> Any:
    if isinstance(value, str) and value.startswith("$"):
        return case.get(value[1:], value)
    if isinstance(value, list):
        return [_resolve(v, case) for v in value]
    return value


def _merge(acc: dict, conclusion: dict, case: dict) -> None:
    for key, value in conclusion.items():
        value = _resolve(value, case)
        if isinstance(value, list) and isinstance(acc.get(key), list):
            acc[key] = acc[key] + value
        else:
            acc[key] = value


@dataclass
class TreeResult:
    conclusion: dict = field(default_factory=dict)
    fired: list[dict] = field(default_factory=list)


def evaluate_tree(root: Node, case: dict, tree_name: str = "") -> TreeResult:
    result = TreeResult()
    node: Node | None = root
    while node is not None:
        if check(node.condition, case):
            _merge(result.conclusion, node.conclusion, case)
            result.fired.append(
                {"tree": tree_name, "rule": node.id, "desc": node.description}
            )
            node = node.except_child
        else:
            node = node.else_child
    return result


class KnowledgeBase:
    def __init__(self, trees: dict[str, Node]):
        self.trees = trees

    @classmethod
    def from_dict(cls, data: dict) -> KnowledgeBase:
        return cls({name: Node.from_dict(t) for name, t in data["trees"].items()})

    @classmethod
    def load(cls, path: str | Path) -> KnowledgeBase:
        with open(path, encoding="utf-8") as f:
            return cls.from_dict(json.load(f))

    def evaluate(self, case: dict) -> tuple[dict, list[dict]]:
        conclusion: dict = {}
        trace: list[dict] = []
        for name, root in self.trees.items():
            r = evaluate_tree(root, case, name)
            for key, value in r.conclusion.items():
                if isinstance(value, list) and isinstance(conclusion.get(key), list):
                    conclusion[key] = conclusion[key] + value
                else:
                    conclusion[key] = value
            trace.extend(r.fired)
        return conclusion, trace
