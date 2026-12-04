from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .calculator import ROOT, MBTICalculator
from .scoring import SCALE

STATIC_DIR = ROOT / "static"

app = FastAPI(title="MBTI Test (မြန်မာ)")
calculator = MBTICalculator()


class AnswersIn(BaseModel):
    answers: dict[int, int] = Field(
        ..., description="question id -> 2 (Strongly agree) .. -2 (Strongly disagree)"
    )


@app.get("/api/questions")
def get_questions():
    return {"count": len(calculator.questions), "questions": calculator.public_questions()}


@app.post("/api/result")
def post_result(body: AnswersIn):
    unknown = set(body.answers) - calculator.question_ids
    if unknown:
        raise HTTPException(422, f"မသိသော မေးခွန်း id: {sorted(unknown)}")
    bad = {k: v for k, v in body.answers.items() if v not in SCALE}
    if bad:
        raise HTTPException(422, f"အဖြေတန်ဖိုး -2 မှ 2 အတွင်း ဖြစ်ရမည်: {bad}")
    missing = calculator.question_ids - set(body.answers)
    if missing:
        raise HTTPException(422, f"မဖြေရသေးသော မေးခွန်း {len(missing)} ခု ရှိပါသည်: {sorted(missing)}")
    return calculator.calculate(body.answers)


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(STATIC_DIR / "index.html")


# check_dir=False: on Cloudflare Workers the static files are served as assets instead.
app.mount("/static", StaticFiles(directory=Path(STATIC_DIR), check_dir=False), name="static")
