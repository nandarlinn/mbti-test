(() => {
  "use strict";

  const PAGE_SIZE = 8;
  const STORE_KEY = "mbti-my-answers-v1";
  const OPTIONS = [
    { v: 2, my: "လုံးဝသဘောတူ", en: "Strongly agree" },
    { v: 1, my: "သဘောတူ", en: "Agree" },
    { v: 0, my: "ကြားနေ", en: "Neutral" },
    { v: -1, my: "သဘောမတူ", en: "Disagree" },
    { v: -2, my: "လုံးဝသဘောမတူ", en: "Strongly disagree" },
  ];

  const $ = (id) => document.getElementById(id);
  const screens = ["intro", "quiz", "loading", "result"];

  let questions = [];
  let answers = {};
  let page = 0;

  // ---------- storage (best-effort) ----------
  const store = {
    load() {
      try { return JSON.parse(localStorage.getItem(STORE_KEY)) || {}; } catch { return {}; }
    },
    save() {
      try { localStorage.setItem(STORE_KEY, JSON.stringify({ answers, page })); } catch { /* ignore */ }
    },
    clear() {
      try { localStorage.removeItem(STORE_KEY); } catch { /* ignore */ }
    },
  };

  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const pageCount = () => Math.ceil(questions.length / PAGE_SIZE);
  const pageQuestions = () => questions.slice(page * PAGE_SIZE, (page + 1) * PAGE_SIZE);
  const answeredCount = () => Object.keys(answers).length;

  function show(name) {
    screens.forEach((s) => { $(s).hidden = s !== name; });
    $("progress").hidden = name !== "quiz";
    $("error").hidden = true;
    window.scrollTo({ top: 0 });
  }

  function showError(msg) {
    $("error").textContent = msg;
    $("error").hidden = false;
  }

  function updateProgress() {
    const pct = questions.length ? Math.round((answeredCount() / questions.length) * 100) : 0;
    $("progress-fill").style.width = pct + "%";
    $("progress-text").textContent = pct + "%";
    const done = pageQuestions().every((q) => q.id in answers);
    $("next-btn").disabled = !done;
    $("nav-hint").hidden = done;
    $("prev-btn").style.visibility = page === 0 ? "hidden" : "visible";
    $("next-btn").textContent = page === pageCount() - 1 ? "ရလဒ်ကြည့်မည် ✓" : "ရှေ့ဆက် →";
  }

  function renderPage() {
    $("page-label").textContent = `စာမျက်နှာ ${page + 1} / ${pageCount()}`;
    $("question-list").innerHTML = pageQuestions().map((q) => `
      <fieldset class="question${q.id in answers ? " answered" : ""}" id="q-${q.id}" data-id="${q.id}">
        <legend>${esc(q.statement)}</legend>
        <div class="likert">
          <span class="likert-side agree" aria-hidden="true">သဘောတူ</span>
          <div class="options">
            ${OPTIONS.map((o) => `
              <div class="option" data-v="${o.v}">
                <input type="radio" name="q${q.id}" id="q${q.id}_${o.v}" value="${o.v}" ${answers[q.id] === o.v ? "checked" : ""}>
                <label for="q${q.id}_${o.v}" title="${o.my} (${o.en})">
                  <span class="circle"></span>
                  <span class="sr-only" style="position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)">${o.my}</span>
                </label>
                <span class="option-text" aria-hidden="true">${o.my}</span>
              </div>`).join("")}
          </div>
          <span class="likert-side disagree" aria-hidden="true">သဘောမတူ</span>
        </div>
      </fieldset>`).join("");
    updateProgress();
  }

  function onAnswer(e) {
    const input = e.target;
    if (input.type !== "radio") return;
    const fs = input.closest(".question");
    const id = Number(fs.dataset.id);
    const isNew = !(id in answers);
    answers[id] = Number(input.value);
    fs.classList.add("answered");
    store.save();
    updateProgress();

    if (isNew) {
      const next = fs.nextElementSibling;
      const target = next && !next.classList.contains("answered") ? next : $("next-btn");
      setTimeout(() => target.scrollIntoView({ behavior: "smooth", block: "center" }), 150);
    }
  }

  async function submit() {
    show("loading");
    try {
      const res = await fetch("/api/result", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ answers }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Error");
      renderResult(data);
      show("result");
    } catch (err) {
      show("quiz");
      renderPage();
      const offline = err instanceof TypeError; // fetch() network failure
      showError(offline
        ? "Server နဲ့ ချိတ်ဆက်လို့ မရပါ။ Server run နေမနေ စစ်ပြီး “ရလဒ်ကြည့်မည်” ကို ပြန်နှိပ်ပါ။ (သင့်အဖြေတွေ သိမ်းထားပြီးသားပါ)"
        : "ရလဒ် တွက်ချက်ရာမှာ အမှားဖြစ်သွားပါတယ်: " + err.message);
    }
  }

  function list(id, items) {
    $(id).innerHTML = items.map((x) => `<li>${esc(x)}</li>`).join("");
  }

  function renderResult(r) {
    const p = r.profile;
    $("r-type").textContent = r.type;
    $("r-title").textContent = p.title;
    $("r-summary").textContent = p.summary;
    list("r-strengths", p.strengths);
    list("r-weaknesses", p.weaknesses);
    list("r-careers", p.careers);
    $("r-work").textContent = p.work_style;

    $("r-warnings").innerHTML = r.warnings.map((w) => `<p class="notice">⚠ ${esc(w)}</p>`).join("");
    $("r-notes").innerHTML = r.notes.map((n) => `<p class="notice info">💡 ${esc(n)}</p>`).join("");

    $("r-dims").innerHTML = r.dimensions.map((d) => {
      const winFirst = d.letter === d.first;
      const tag = d.borderline
        ? `<span class="tag borderline">${d.first}/${d.second} ကြား</span>`
        : `<span class="tag">${esc(d.clarity_label)}</span>`;
      return `
        <div class="dim">
          <div class="dim-head"><b>${d.letter} — ${esc(r.letters[d.letter].my)}</b>${tag}</div>
          <div class="dim-bar" role="img" aria-label="${d.first} ${d.pct_first}%, ${d.second} ${d.pct_second}%">
            <span class="a" style="width:${d.pct_first}%"></span>
            <span class="b" style="width:${d.pct_second}%"></span>
          </div>
          <div class="dim-labels">
            <span class="${winFirst ? "win" : ""}">${d.first} ${d.pct_first}%</span>
            <span class="${!winFirst ? "win" : ""}">${d.pct_second}% ${d.second}</span>
          </div>
          <p class="dim-desc">${esc(d.description)}</p>
        </div>`;
    }).join("");

    $("r-similar").innerHTML = r.similar_types.length
      ? `<h3 class="section-title">ဆင်တူ type များ</h3>
         <div class="similar">${r.similar_types.map((s) => `<span class="chip"><b>${s.type}</b> · ${esc(s.title)}</span>`).join("")}</div>`
      : "";
  }

  function start(resume) {
    if (!resume) { answers = {}; page = 0; store.clear(); }
    show("quiz");
    renderPage();
  }

  async function init() {
    try {
      const res = await fetch("/api/questions");
      const data = await res.json();
      questions = data.questions;
      $("q-count").textContent = data.count;
    } catch {
      showError("မေးခွန်းများကို ဆွဲယူ၍ မရပါ။ Server run နေမနေ စစ်ပါ။");
      return;
    }

    const saved = store.load();
    if (saved.answers && Object.keys(saved.answers).length) {
      answers = Object.fromEntries(Object.entries(saved.answers).map(([k, v]) => [Number(k), v]));
      page = Math.min(saved.page || 0, pageCount() - 1);
      $("resume-btn").hidden = false;
      $("resume-btn").textContent = `ဆက်ဖြေမည် (${answeredCount()}/${questions.length})`;
    }

    $("start-btn").addEventListener("click", () => start(false));
    $("resume-btn").addEventListener("click", () => start(true));
    $("restart-btn").addEventListener("click", () => { store.clear(); answers = {}; page = 0; $("resume-btn").hidden = true; show("intro"); });
    $("question-list").addEventListener("change", onAnswer);
    $("prev-btn").addEventListener("click", () => { if (page > 0) { page--; store.save(); renderPage(); window.scrollTo({ top: 0 }); } });
    $("next-btn").addEventListener("click", () => {
      if (page < pageCount() - 1) { page++; store.save(); renderPage(); window.scrollTo({ top: 0 }); }
      else submit();
    });
  }

  init();
})();
