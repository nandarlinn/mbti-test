"""MBTI calculator: scoring features -> dimension RDR -> type -> profile RDR."""

from __future__ import annotations

import json
from pathlib import Path

from .rdr import KnowledgeBase
from .scoring import DIMENSIONS, dimension_features

ROOT = Path(__file__).resolve().parent.parent
APP_DIR = Path(__file__).resolve().parent


class MBTICalculator:
    def __init__(
        self,
        data_path: Path = ROOT / "data.json",
        dimension_rules: Path = APP_DIR / "rules" / "dimension_rules.json",
        profile_rules: Path = APP_DIR / "rules" / "profile_rules.json",
        profiles_path: Path = APP_DIR / "content" / "profiles_my.json",
    ):
        with open(data_path, encoding="utf-8") as f:
            self.questions: list[dict] = json.load(f)["questions"]
        with open(profiles_path, encoding="utf-8") as f:
            self.content: dict = json.load(f)
        self.dimension_kb = KnowledgeBase.load(dimension_rules)
        self.profile_kb = KnowledgeBase.load(profile_rules)
        self.question_ids = {q["id"] for q in self.questions}

    def public_questions(self) -> list[dict]:
        return [{"id": q["id"], "statement": q["statement"]} for q in self.questions]

    def calculate(self, answers: dict[int, int]) -> dict:
        feats = dimension_features(self.questions, answers)
        trace: list[dict] = []
        dims: list[dict] = []
        for dim in DIMENSIONS:
            case = feats[dim]
            concl, fired = self.dimension_kb.evaluate(case)
            trace.extend({**t, "dimension": dim} for t in fired)
            dims.append(
                {
                    "dimension": dim,
                    "first": case["first"],
                    "second": case["second"],
                    "pct_first": case["pct_first"],
                    "pct_second": round(100 - case["pct_first"], 1),
                    "letter": concl["letter"],
                    "tie": concl.get("tie", False),
                    "clarity": concl["clarity"],
                    "clarity_label": concl["clarity_label"],
                    "borderline": concl["borderline"],
                    "low_confidence": concl["low_confidence"],
                    "description": self.content["dimensions"][dim],
                }
            )

        mbti_type = "".join(d["letter"] for d in dims)
        borderline_dims = [d["dimension"] for d in dims if d["borderline"]]
        low_conf_dims = [d["dimension"] for d in dims if d["low_confidence"]]
        profile_case = {
            "type": mbti_type,
            "borderline_dims": borderline_dims,
            "borderline_count": len(borderline_dims),
            "low_confidence_dims": low_conf_dims,
            "low_confidence_count": len(low_conf_dims),
        }
        concl, fired = self.profile_kb.evaluate(profile_case)
        trace.extend(fired)

        similar = []
        if concl.get("show_similar"):
            for d in dims:
                if d["borderline"]:
                    other = d["second"] if d["letter"] == d["first"] else d["first"]
                    t = mbti_type.replace(d["letter"], other, 1)
                    similar.append({"type": t, "title": self.content["types"][t]["title"]})

        return {
            "type": mbti_type,
            "dimensions": dims,
            "profile": {"type": concl["profile_key"], **self.content["types"][concl["profile_key"]]},
            "letters": {d["letter"]: self.content["letters"][d["letter"]] for d in dims},
            "similar_types": similar,
            "warnings": concl.get("warnings", []),
            "notes": concl.get("notes", []),
            "trace": trace,
        }
