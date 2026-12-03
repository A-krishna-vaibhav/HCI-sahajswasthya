/* SahajSwasthya beta front end.
   Every request goes to the LangChain agent through POST /api/chat.
   The page renders the agent's structured AgentReply as large, spoken cards. */
(() => {
"use strict";

/* ---------- UI strings (labels only; replies come from the agent) ---------- */
const L = {
  en: { tagline: "Your health helper", bigText: "Bigger text", voiceOn: "Voice on", voiceOff: "Voice off",
    greet: "Namaste! How can I help you today?", greetSub: "Tap a picture, or press the orange mic and speak.",
    ph: "Type here, or press the mic and speak", back: "Back", home: "Home", repeat: "Repeat",
    listening: "Listening… speak now", thinking: "Understanding…", wait: "One moment, I am checking.", micNone: "Voice input is not available in this browser. Please type.",
    t_doctor: "See a doctor", t_meds: "My medicines", t_scheme: "Free treatment card", t_help: "Call for help",
    q_help: "Who should I call?", h_amb: "Ambulance (108)", h_asha: "ASHA worker", h_phc: "Health centre (PHC)",
    offline: "The assistant is not reachable. Please try again, or call your ASHA worker.", token: "Token number", slip: "Download visit slip" },
  te: { tagline: "మీ ఆరోగ్య సహాయకుడు", bigText: "పెద్ద అక్షరాలు", voiceOn: "వాయిస్ ఆన్", voiceOff: "వాయిస్ ఆఫ్",
    greet: "నమస్తే! ఈరోజు మీకు ఎలా సహాయం చేయగలను?", greetSub: "బొమ్మను నొక్కండి, లేదా నారింజ మైక్ నొక్కి మాట్లాడండి.",
    ph: "ఇక్కడ టైప్ చేయండి, లేదా మైక్ నొక్కి మాట్లాడండి", back: "వెనక్కి", home: "హోమ్", repeat: "మళ్ళీ వినండి",
    listening: "వింటున్నాను… ఇప్పుడు మాట్లాడండి", thinking: "అర్థం చేసుకుంటున్నాను…", wait: "ఒక్క క్షణం, చూస్తున్నాను.", micNone: "ఇక్కడ వాయిస్ అందుబాటులో లేదు. దయచేసి టైప్ చేయండి.",
    t_doctor: "డాక్టర్‌ను చూడండి", t_meds: "నా మందులు", t_scheme: "ఉచిత వైద్య కార్డు", t_help: "సహాయం కోసం కాల్",
    q_help: "ఎవరికి కాల్ చేయాలి?", h_amb: "అంబులెన్స్ (108)", h_asha: "ఆశా వర్కర్", h_phc: "ఆరోగ్య కేంద్రం (PHC)",
    offline: "సహాయకుడు అందుబాటులో లేరు. మళ్ళీ ప్రయత్నించండి లేదా ఆశా వర్కర్‌కు కాల్ చేయండి.", token: "టోకెన్ నంబర్", slip: "స్లిప్ డౌన్‌లోడ్" },
  hi: { tagline: "आपका स्वास्थ्य सहायक", bigText: "बड़े अक्षर", voiceOn: "आवाज़ चालू", voiceOff: "आवाज़ बंद",
    greet: "नमस्ते! आज मैं आपकी कैसे मदद करूँ?", greetSub: "तस्वीर दबाएँ, या नारंगी माइक दबाकर बोलें।",
    ph: "यहाँ लिखें, या माइक दबाकर बोलें", back: "वापस", home: "होम", repeat: "फिर से सुनें",
    listening: "सुन रहा हूँ… अब बोलिए", thinking: "समझ रहा हूँ…", wait: "एक पल, मैं देख रहा हूँ।", micNone: "यहाँ आवाज़ उपलब्ध नहीं है। कृपया लिखें।",
    t_doctor: "डॉक्टर से मिलें", t_meds: "मेरी दवाइयाँ", t_scheme: "मुफ़्त इलाज कार्ड", t_help: "मदद के लिए कॉल",
    q_help: "किसे कॉल करूँ?", h_amb: "एम्बुलेंस (108)", h_asha: "आशा कार्यकर्ता", h_phc: "स्वास्थ्य केंद्र (PHC)",
    offline: "सहायक उपलब्ध नहीं है। फिर कोशिश करें या आशा कार्यकर्ता को कॉल करें।", token: "टोकन नंबर", slip: "स्लिप डाउनलोड" }
};
const SPEECH = { en: "en-IN", te: "te-IN", hi: "hi-IN" };
/* Tiles send a plain request to the agent, exactly like a typed sentence would. */
const TILE_TEXT = {
  doctor: "I want to book a doctor appointment",
  meds: "I want to set a medicine reminder",
  scheme: "Am I eligible for Ayushman Bharat?",
  amb: "Call the ambulance", asha: "Call the ASHA worker", phc: "Call the PHC"
};
const KLM = { T1: 13.25, T2: 15.85, T3: 7.95, T4: 5.30 };
const SUS_ITEMS = [
  "I think that I would like to use this app frequently.",
  "I found the app unnecessarily complex.",
  "I thought the app was easy to use.",
  "I think that I would need the support of a technical person to be able to use this app.",
  "I found the various functions in this app were well integrated.",
  "I thought there was too much inconsistency in this app.",
  "I would imagine that most people would learn to use this app very quickly.",
  "I found the app very cumbersome to use.",
  "I felt very confident using the app.",
  "I needed to learn a lot of things before I could get going with this app."
];

/* ---------- icons ---------- */
const I = {
  doctor: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 3v6a4 4 0 0 0 8 0V3"/><path d="M10 13v3a5 5 0 0 0 10 0v-2"/><circle cx="20" cy="12" r="2"/></svg>',
  pill: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="8" width="18" height="8" rx="4" transform="rotate(-35 12 12)"/><path d="M9.5 8.5l5 7"/></svg>',
  card: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="M7 10h4M7 14h7"/><path d="M16 9.5l1 1 2-2"/></svg>',
  phone: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 4h4l2 5-3 2a11 11 0 0 0 5 5l2-3 5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2"/></svg>',
  check: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12l5 5L20 7"/></svg>',
  edit: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 20h4L19 9l-4-4L4 16z"/></svg>',
  sun: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M2 12h2M20 12h2M5 5l1.5 1.5M17.5 17.5L19 19M5 19l1.5-1.5M17.5 6.5L19 5"/></svg>',
  noon: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="14" r="4"/><path d="M12 4v4M4 20h16"/></svg>',
  moon: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 14A8 8 0 1 1 10 4a7 7 0 0 0 10 10z"/></svg>',
  cal: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/></svg>',
  clock: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>',
  child: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="6" r="3"/><path d="M8 21v-6l-2-3 3-2h6l3 2-2 3v6"/></svg>',
  woman: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="5" r="3"/><path d="M12 8l-5 9h10z"/><path d="M10 17v4M14 17v4"/></svg>',
  eye: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/></svg>',
  amb: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M2 17V8h11v9M13 11h4l4 4v2h-8"/><circle cx="7" cy="18" r="2"/><circle cx="17" cy="18" r="2"/><path d="M7.5 10.5v3M6 12h3"/></svg>',
  person: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/></svg>',
  hosp: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 21V7l8-4 8 4v14"/><path d="M12 9v6M9 12h6M2 21h20"/></svg>',
  food: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 12h16a8 8 0 0 1-16 0zM12 4v4M8 6v2M16 6v2"/></svg>',
  warn: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l10 18H2z"/><path d="M12 10v5M12 18v.5"/></svg>',
  info: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.5v.5"/></svg>',
  list: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M9 6h11M9 12h11M9 18h11M4 6h.5M4 12h.5M4 18h.5"/></svg>',
  hello: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M7 11V6a1.5 1.5 0 0 1 3 0v5M10 10V4.5a1.5 1.5 0 0 1 3 0V10M13 10V5.5a1.5 1.5 0 0 1 3 0V12M16 9.5a1.5 1.5 0 0 1 3 0V15a6 6 0 0 1-6 6h-1a6 6 0 0 1-5-3l-3-5a1.5 1.5 0 0 1 2.5-1.7L7 13"/></svg>'
};
const INTENT_ICON = { triage: "doctor", book_appointment: "cal", set_reminder: "pill", check_scheme: "card",
  call_help: "phone", show_items: "list", health_info: "info", clarify: "info", other: "info" };

/* ---------- state ---------- */
const S = { lang: "en", voice: true, big: false, user: "beta-user", thread: newThread(),
  lastSpoken: "", lastCard: null, task: null, log: [], busy: false, provider: "…" };
const $ = s => document.querySelector(s);
const feed = $("#feed");
const t = k => L[S.lang][k] ?? L.en[k] ?? k;
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
function newThread() { return "t-" + Math.random().toString(36).slice(2, 9); }

/* ---------- speech out ---------- */
function speak(text, lang) {
  S.lastSpoken = text;
  if (!S.voice || !("speechSynthesis" in window)) return;
  try {
    speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(text);
    const code = SPEECH[lang] || SPEECH[S.lang];
    u.lang = code; u.rate = 0.9;
    const v = speechSynthesis.getVoices().find(v => v.lang && v.lang.toLowerCase().startsWith(code.slice(0, 2)));
    if (v) u.voice = v;
    speechSynthesis.speak(u);
  } catch (e) { /* optional */ }
}

/* ---------- feed ---------- */
const scrollEnd = () => requestAnimationFrame(() => { feed.scrollTop = feed.scrollHeight; });
function add(el) { feed.appendChild(el); scrollEnd(); return el; }
function bubble(text, via) {
  const d = document.createElement("div"); d.className = "msg user";
  d.innerHTML = esc(text) + `<span class="via">${esc(via)}</span>`; add(d);
}
function thinking() {
  const d = document.createElement("div"); d.className = "msg thinking";
  d.innerHTML = `<span class="dots" aria-hidden="true"><span></span><span></span><span></span></span><span>${esc(t("thinking"))}</span>`;
  return add(d);
}
function disableOld() { feed.querySelectorAll("button.opt, .home-tiles button").forEach(b => b.disabled = true); }

function home() {
  feed.innerHTML = ""; S.thread = newThread(); S.lastCard = null;
  const c = document.createElement("div"); c.className = "card msg";
  c.innerHTML = `<div class="say"><span class="ic" aria-hidden="true">${I.hello}</span><span>${esc(t("greet"))}</span></div>
    <div class="sub">${esc(t("greetSub"))}</div>
    <div class="home-tiles">
      <button type="button" class="tile t1" data-k="doctor">${I.doctor}<span>${esc(t("t_doctor"))}</span></button>
      <button type="button" class="tile t2" data-k="meds">${I.pill}<span>${esc(t("t_meds"))}</span></button>
      <button type="button" class="tile t3" data-k="scheme">${I.card}<span>${esc(t("t_scheme"))}</span></button>
      <button type="button" class="tile t4" data-k="help">${I.phone}<span>${esc(t("t_help"))}</span></button>
    </div>`;
  c.querySelectorAll("[data-k]").forEach(b => b.addEventListener("click", () => {
    tap();
    if (b.dataset.k === "help") return helpChoices(b.textContent.trim());
    send(TILE_TEXT[b.dataset.k], "tap", b.textContent.trim());
  }));
  add(c); S.lastSpoken = t("greet") + " " + t("greetSub");
}

function helpChoices(label) {
  bubble(label, "tap"); disableOld();
  card({ say: t("q_help"), language: S.lang, intent: "call_help", status: "needs_input",
    choices: [{ label: t("h_amb"), value: TILE_TEXT.amb }, { label: t("h_asha"), value: TILE_TEXT.asha }, { label: t("h_phc"), value: TILE_TEXT.phc }] }, true);
}

function card(r, local = false) {
  const tone = r.status === "emergency" ? "bad" : r.status === "done" ? "good" : "";
  const c = document.createElement("div"); c.className = "card msg " + tone;
  const det = Object.entries(r.details || {}).filter(([k]) => !k.startsWith("_") && !["token", "number"].includes(k));
  let body = "";
  if (r.details && r.details.token) body += `<div><div class="sub">${esc(t("token"))}</div><div class="token">${esc(r.details.token)}</div></div>`;
  if (det.length) body += `<div class="readback">${det.map(([k, v]) => `<div><span>${esc(k.replace(/_/g, " "))}</span><b>${esc(v)}</b></div>`).join("")}</div>`;
  if (r.details && r.details.number) body += `<div class="phone-num">${esc(r.details.number)}</div>`;
  if (r.status === "done" && r.details && r.details.token) body += `<a class="btn" href="/api/slip/${encodeURIComponent(S.user)}" target="_blank" rel="noopener">${esc(t("slip"))}</a>`;
  c.innerHTML = `<div class="say"><span class="ic" aria-hidden="true">${I[r.status === "emergency" ? "amb" : INTENT_ICON[r.intent] || "info"]}</span><span>${esc(r.say)}</span></div>
    ${r.question && !r.say.includes(r.question) ? `<div class="sub">${esc(r.question)}</div>` : ""}${body}
    ${(r.choices || []).length ? `<div class="opts ${r.choices.length > 4 ? "" : r.choices.length === 1 ? "one" : ""}"></div>` : ""}`;
  const box = c.querySelector(".opts");
  (r.choices || []).slice(0, 4).forEach(ch => {
    const b = document.createElement("button"); b.type = "button";
    const yes = /^(yes|y|ok|confirm)/i.test(ch.value), change = /^(change|no)/i.test(ch.value);
    b.className = "opt " + (yes ? "primary" : change ? "ghost" : r.status === "emergency" ? "danger" : "");
    b.innerHTML = (yes ? I.check : change ? I.edit : "") + `<span>${esc(ch.label)}</span>`;
    b.addEventListener("click", () => { tap(); if (change && S.task) S.task.errors++; send(ch.value, "tap", ch.label); });
    box.appendChild(b);
  });
  add(c); speak(r.say, r.language); if (!local) S.lastCard = r;
  return c;
}

/* ---------- talk to the agent ---------- */
async function send(text, via, shown) {
  text = String(text || "").trim();
  if (!text || S.busy) return;
  S.busy = true; disableOld(); bubble(shown || text, via === "voice" ? "voice" : via);
  if (S.task) S.task.turns++;
  const th = thinking();
  const waitCue = setTimeout(() => speak(t("wait")), 1000);  // users who listen need to hear that we are working
  try {
    const res = await fetch("/api/chat", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: text, user_id: S.user, thread_id: S.thread, language: S.lang, via }) });
    if (!res.ok) throw new Error((await res.json().catch(() => ({}))).detail || res.status);
    const out = await res.json();
    clearTimeout(waitCue); th.remove();
    if (S.task) S.task.agentMs.push(out.latency_ms);
    if (out.reply.intent === "clarify" && S.task) S.task.errors++;
    card(out.reply); addTrace(shown || text, via, out); checkTaskDone(out.reply);
  } catch (e) {
    clearTimeout(waitCue); th.remove();
    card({ say: t("offline"), language: S.lang, intent: "other", status: "info", details: { error: String(e.message || e).slice(0, 120) } }, true);
  } finally { S.busy = false; }
}

/* ---------- trace ---------- */
let traceN = 0;
function addTrace(text, via, out) {
  const box = $("#trace"); if (!traceN) box.innerHTML = ""; traceN++;
  const tools = out.trace.filter(s => s.type === "tool_call").map(s => s.tool);
  const stages = [via === "voice" ? "Speech → text" : via === "tap" ? "Tap" : "Typed", `LLM (${out.provider})`, ...tools.map(x => "Tool: " + x), "AgentReply"];
  const d = document.createElement("div"); d.className = "trace-item";
  d.innerHTML = `<div class="q">#${traceN} “${esc(text)}” <span class="sub">${out.latency_ms} ms</span></div>
    <div class="pipeline">${stages.map(s => `<span class="st ${s.startsWith("Tool") ? "hit" : ""}">${esc(s)}</span>`).join('<span class="arrow">→</span>')}</div>
    <pre class="json">${esc(JSON.stringify({ trace: out.trace, reply: out.reply }, null, 1))}</pre>`;
  box.prepend(d);
}

/* ---------- study session ---------- */
let timerId = null;
function tap() { if (S.task) S.task.taps++; }
function startTask() {
  S.task = { participant: $("#pid").value.trim() || "P00", task: $("#taskSel").value, mode: $("#modeSel").value,
    start: performance.now(), turns: 0, taps: 0, errors: 0, agentMs: [] };
  S.user = "study-" + S.task.participant; $("#slipLink").href = "/api/slip/" + encodeURIComponent(S.user);
  home(); $("#failTask").disabled = false; $("#startTask").disabled = true;
  clearInterval(timerId); timerId = setInterval(() => { if (S.task) $("#timer").textContent = ((performance.now() - S.task.start) / 1000).toFixed(1) + " s"; }, 100);
}
function checkTaskDone(r) {
  if (!S.task) return;
  const k = S.task.task;
  const done = (k === "T1" && r.status === "done" && r.details && r.details.token)
    || (k === "T2" && r.status === "done" && r.intent === "set_reminder")
    || (k === "T3" && r.intent === "check_scheme" && r.status === "info")
    || (k === "T4" && (r.intent === "call_help" && (r.status === "done" || r.status === "emergency")));
  if (done) endTask(true);
}
async function endTask(completed) {
  const tk = S.task; if (!tk) return;
  S.task = null; clearInterval(timerId);
  const secs = (performance.now() - tk.start) / 1000;
  const avg = tk.agentMs.length ? Math.round(tk.agentMs.reduce((a, b) => a + b, 0) / tk.agentMs.length) : null;
  const row = { participant: tk.participant, task: tk.task, mode: tk.mode, seconds: secs, turns: tk.turns, taps: tk.taps,
    errors: tk.errors, completed, avg_agent_ms: avg, language: S.lang };
  S.log.push(row); renderLog();
  $("#timer").textContent = secs.toFixed(1) + " s"; $("#failTask").disabled = true; $("#startTask").disabled = false;
  try { await fetch("/api/log", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(row) }); } catch (e) {}
}
function renderLog() {
  $("#logBody").innerHTML = S.log.length ? S.log.map(r => `<tr><td>${esc(r.participant)}</td><td>${r.task}</td><td>${r.mode}</td>
    <td class="num">${r.seconds.toFixed(1)}</td><td class="num">${KLM[r.task] ? KLM[r.task].toFixed(2) : "–"}</td><td class="num">${r.turns}</td>
    <td class="num">${r.errors}</td><td class="num">${r.avg_agent_ms ?? "–"}</td><td class="${r.completed ? "ok" : "no"}">${r.completed ? "yes" : "no"}</td></tr>`).join("")
    : `<tr><td colspan="9"><span class="sub">No tasks logged in this browser session yet.</span></td></tr>`;
  const n = S.log.length, done = S.log.filter(r => r.completed).length;
  const avg = a => a.length ? a.reduce((x, y) => x + y, 0) / a.length : null;
  const tt = avg(S.log.filter(r => r.completed).map(r => r.seconds));
  $("#logStats").innerHTML = [["Tasks", n], ["Completed", n ? Math.round(done / n * 100) + "%" : "–"], ["Avg time (done)", tt != null ? tt.toFixed(1) + " s" : "–"],
    ["Avg errors", n ? avg(S.log.map(r => r.errors)).toFixed(2) : "–"]].map(([k, v]) => `<div class="stat"><div class="k">${k}</div><div class="v">${v}</div></div>`).join("");
}

/* ---------- SUS ---------- */
function buildSUS() {
  $("#susForm").innerHTML = SUS_ITEMS.map((q, i) => `<div class="sus-item"><span>${i + 1}. ${esc(q)}</span>
    <div class="likert" role="radiogroup" aria-label="Item ${i + 1}">${[1, 2, 3, 4, 5].map(v =>
      `<label><input type="radio" name="q${i}" value="${v}" id="q${i}_${v}"><span>${v}</span></label>`).join("")}</div></div>`).join("")
    + `<div class="scale-note">1 = strongly disagree · 5 = strongly agree</div>`;
}
async function submitSUS() {
  const answers = SUS_ITEMS.map((_, i) => { const x = document.querySelector(`input[name=q${i}]:checked`); return x ? +x.value : null; });
  if (answers.includes(null)) { $("#susResult").innerHTML = `<div class="stat"><div class="k">Missing</div><div class="v" style="font-size:1em">Answer all 10 items</div></div>`; return; }
  try {
    const r = await (await fetch("/api/feedback", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ participant: $("#pid").value.trim(), answers, comment: $("#susComment").value, preferred_mode: $("#prefMode").value }) })).json();
    $("#susResult").innerHTML = `<div class="stat"><div class="k">SUS score · ${esc($("#pid").value)}</div><div class="v">${r.sus.toFixed(1)}</div></div>`;
    $("#susForm").reset(); $("#susComment").value = "";
  } catch (e) { $("#susResult").textContent = "Could not save. Is the server running?"; }
}

/* ---------- router test ---------- */
let stopEval = false;
async function runEval() {
  const cases = await (await fetch("/api/cases")).json();
  $("#runEval").disabled = true; $("#stopEval").hidden = false; stopEval = false;
  const rows = [];
  $("#evalBody").innerHTML = cases.map(c => `<tr id="ev${c.id}"><td>${c.id}</td><td>${esc(c.request)}${c.gloss ? `<br><span class="sub">${esc(c.gloss)}</span>` : ""}</td><td>${c.expected}</td><td>…</td><td class="num">–</td></tr>`).join("");
  for (const c of cases) {
    if (stopEval) break;
    try {
      const r = await (await fetch(`/api/route/${c.id}`, { method: "POST" })).json();
      rows.push(r);
      const tr = $("#ev" + c.id);
      tr.children[3].innerHTML = `<span class="${r.correct ? "ok" : "no"}">${r.correct ? "✓" : "✗"}</span> ${esc(r.predicted)}`;
      tr.children[4].textContent = r.ms;
    } catch (e) { break; }
    const ok = rows.filter(r => r.correct).length, ms = rows.map(r => r.ms);
    $("#evalStats").innerHTML = `<div class="stat"><div class="k">Accuracy (${esc(S.provider)})</div><div class="v">${Math.round(ok / rows.length * 100)}%</div><div class="sub">${ok} of ${rows.length}</div><div class="bar"><i style="width:${ok / rows.length * 100}%"></i></div></div>
      <div class="stat"><div class="k">Mean time</div><div class="v">${Math.round(ms.reduce((a, b) => a + b, 0) / ms.length)} ms</div></div>`;
  }
  $("#runEval").disabled = false; $("#stopEval").hidden = true;
}

/* ---------- voice in ---------- */
let rec = null, listening = false;
function micState(on) {
  listening = on; $("#mic").dataset.state = on ? "listening" : "idle";
  $("#micHint").hidden = !on; $("#micHint").textContent = on ? t("listening") : ""; $("#ask").placeholder = on ? t("listening") : t("ph");
}
function mic() {
  if (listening) { rec && rec.stop(); return; }
  try { speechSynthesis.cancel(); } catch (e) {}
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) { $("#micHint").hidden = false; $("#micHint").textContent = t("micNone"); return; }
  rec = new SR(); rec.lang = SPEECH[S.lang]; rec.interimResults = true;
  let fin = "";
  rec.onresult = ev => { let mid = ""; for (let i = ev.resultIndex; i < ev.results.length; i++) { const r = ev.results[i]; if (r.isFinal) fin += r[0].transcript; else mid += r[0].transcript; } $("#ask").value = fin + mid; };
  rec.onerror = () => micState(false);
  rec.onend = () => { micState(false); const v = (fin || $("#ask").value).trim(); if (v) { $("#ask").value = ""; send(v, "voice"); } };
  rec.start(); micState(true);
}

/* ---------- chrome ---------- */
function applyLang() {
  document.querySelectorAll(".lang button").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.lang === S.lang)));
  document.documentElement.lang = SPEECH[S.lang];
  $("#tagline").textContent = t("tagline"); $("#bigTextLbl").textContent = t("bigText");
  $("#voiceOutLbl").textContent = S.voice ? t("voiceOn") : t("voiceOff");
  $("#lblBack").textContent = t("back"); $("#lblHome").textContent = t("home"); $("#lblRepeat").textContent = t("repeat");
  $("#ask").placeholder = t("ph");
}
document.querySelectorAll(".lang button").forEach(b => b.addEventListener("click", () => { S.lang = b.dataset.lang; applyLang(); home(); speak(t("greet")); }));
$("#bigText").addEventListener("click", () => { S.big = !S.big; document.documentElement.style.setProperty("--scale", S.big ? "1.2" : "1"); $("#bigText").setAttribute("aria-pressed", String(S.big)); });
$("#voiceOut").addEventListener("click", () => { S.voice = !S.voice; $("#voiceOut").setAttribute("aria-pressed", String(S.voice)); applyLang(); if (!S.voice) try { speechSynthesis.cancel(); } catch (e) {} });
$("#navHome").addEventListener("click", () => { tap(); home(); });
$("#navRepeat").addEventListener("click", () => { tap(); const v = S.voice; S.voice = true; speak(S.lastSpoken || t("greet")); S.voice = v; });
$("#navBack").addEventListener("click", () => { tap(); if (S.task) S.task.errors++; if (S.lastCard) card(S.lastCard, true); else home(); });
$("#askForm").addEventListener("submit", e => { e.preventDefault(); const v = $("#ask").value; $("#ask").value = ""; send(v, "text"); });
$("#mic").addEventListener("click", mic);
document.querySelectorAll(".tabs button").forEach(b => b.addEventListener("click", () => {
  document.querySelectorAll(".tabs button").forEach(x => x.setAttribute("aria-selected", String(x === b)));
  document.querySelectorAll(".tabpanel").forEach(p => p.hidden = p.dataset.panel !== b.dataset.tab);
}));
$("#startTask").addEventListener("click", startTask);
$("#failTask").addEventListener("click", () => endTask(false));
$("#susSubmit").addEventListener("click", submitSUS);
$("#runEval").addEventListener("click", runEval);
$("#stopEval").addEventListener("click", () => { stopEval = true; });

applyLang(); buildSUS(); renderLog(); home();
fetch("/api/health").then(r => r.json()).then(h => {
  S.provider = h.provider;
  const p = $("#routerStatus"); p.classList.add("on");
  p.querySelector("span").textContent = `Agent connected · model: ${h.provider}`;
}).catch(() => { $("#routerStatus span").textContent = "Agent server not reachable"; });
})();
