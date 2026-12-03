# MBTI ကိုယ်ရည်ကိုယ်သွေး စစ်ဆေးမှု (မြန်မာ)

အလုပ်ခွင်ဆိုင်ရာ မေးခွန်း ၈၈ ခုနဲ့ MBTI type ၁၆ မျိုးထဲက အနီးစပ်ဆုံး type ကို ရှာပေးတဲ့ web app ပါ။
ရလဒ်ကို **Ripple Down Rules (RDR)** နဲ့ တွက်ပါတယ်။

🔗 **စမ်းကြည့်ရန်:** https://mbti-test-my.onrender.com/

> Free server ဖြစ်လို့ အချိန်ကြာကြာ မသုံးထားရင် ပထမဆုံး ဖွင့်တဲ့အခါ စက္ကန့် ၃၀–၅၀ ခန့် ကြာနိုင်ပါတယ်။

- Backend: Python **FastAPI**
- Frontend: HTML / CSS / JavaScript (build tool မလို၊ FastAPI ကပဲ serve)
- အဖြေ ၅ မျိုး: လုံးဝသဘောတူ (+2) · သဘောတူ (+1) · ကြားနေ (0) · သဘောမတူ (-1) · လုံးဝသဘောမတူ (-2)

## Project ဖွဲ့စည်းပုံ

```
data.json                     မေးခွန်း ၈၈ ခု (dimension, agree_trait, disagree_trait)
app/
  main.py                     FastAPI routes
  calculator.py               scoring → dimension RDR → type → profile RDR
  scoring.py                  Likert အဖြေ → dimension features (% normalize)
  rdr.py                      RDR engine (JSON rules, except/else tree)
  rules/dimension_rules.json  dimension တစ်ခုချင်း rules (letter, clarity, confidence)
  rules/profile_rules.json    type အဆင့် rules (ဆင်တူ type, သတိပေးချက်, မှတ်ချက်)
  content/profiles_my.json    type ၁၆ မျိုး မြန်မာ ရှင်းလင်းချက်
static/                       index.html, style.css, app.js
tests/                        pytest
render.yaml                   Render.com deploy config
```

## Local မှာ run နည်း

Ubuntu/Debian ဆိုရင် venv package လိုပါတယ်: `sudo apt install python3-venv`

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/pytest
.venv/bin/uvicorn app.main:app --reload
```

ပြီးရင် http://localhost:8000 ကို ဖွင့်ပါ။ API docs: http://localhost:8000/docs

## API

| Method | Path | ရှင်းလင်းချက် |
|---|---|---|
| GET | `/api/questions` | `[{id, statement}]` |
| POST | `/api/result` | body `{"answers": {"1": 2, "2": -1, ...}}` (မေးခွန်းအားလုံး) → type, dimensions, profile, similar_types, warnings, notes, trace |

## RDR rules ပြင်နည်း

Rule node တစ်ခုမှာ `id`, `if`, `then`, `except` (rule မှန်ရင် ဆက်စစ်မယ့် ပိုတိကျတဲ့ exception), `else` (rule မှားရင် စစ်မယ့် rule) ပါပါတယ်။
Code ပြင်စရာ မလိုဘဲ JSON မှာ `except` node အသစ် ထည့်ရုံပါပဲ။

```json
{
  "id": "C4",
  "desc": "diff < 10 → နှစ်ဖက်ကြား (borderline)",
  "if": {"attr": "diff", "op": "<", "value": 10},
  "then": {"borderline": true}
}
```

- Operators: `<` `<=` `>` `>=` `==` `!=` `in` `contains`၊ ပေါင်းစပ်ရန် `all` / `any` / `not`
- `then` ထဲက `"$first"` လို တန်ဖိုးတွေကို case attribute နဲ့ အစားထိုးပါတယ်
- Dimension rules ရဲ့ attributes: `pct_first`, `diff`, `neutral_ratio`, `first`, `second`, `tiebreak`, ...
- Profile rules ရဲ့ attributes: `type`, `borderline_dims`, `borderline_count`, `low_confidence_count`

## Deploy (GitHub + Render)

1. GitHub မှာ repository အသစ် ဖန်တီးပြီး push လုပ်ပါ:
   ```bash
   git remote add origin https://github.com/<username>/mbti-test.git
   git push -u origin main
   ```
   Push တိုင်း GitHub Actions က test တွေကို run ပါတယ်။
2. [render.com](https://render.com) → GitHub နဲ့ sign in → **New → Blueprint** → repo ကို ရွေး → **Apply**
3. `render.yaml` အတိုင်း build/deploy လုပ်ပြီး `https://mbti-test-my.onrender.com/` URL ရပါမယ်။
   နောက်ပိုင်း `main` ကို push တိုင်း အလိုလို ပြန် deploy ပါတယ်။

> Free plan မှာ ၁၅ မိနစ် မသုံးရင် server sleep ဖြစ်ပြီး ပြန်ဖွင့်ရင် စက္ကန့် ၃၀–၅၀ ခန့် ကြာနိုင်ပါတယ်။

---
ဤစစ်ဆေးမှုသည် ကိုယ့်ကိုယ်ကို နားလည်ရန် ရည်ရွယ်ချက်သာ ဖြစ်ပြီး စိတ်ပညာဆိုင်ရာ ရောဂါရှာဖွေမှု မဟုတ်ပါ။
