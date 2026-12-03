const API = "http://127.0.0.1:5000/api";

const $ = (s) => document.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const form = $("#form"), modal = $("#modal");
let cache = {};

async function api(path, opts = {}) {
  let res;
  try { res = await fetch(API + path, { headers: { "Content-Type": "application/json" }, ...opts }); }
  catch { throw new Error("Can't reach the backend. Start it and check that it runs on port 5000."); }
  const data = await res.json().catch(() => ({}));
  if (!res.ok || data.success === false) throw new Error(data.error || "Request failed.");
  return data;
}

let timer;
function toast(msg, bad) {
  const t = $("#toast");
  t.textContent = msg; t.className = "show" + (bad ? " bad" : "");
  clearTimeout(timer); timer = setTimeout(() => (t.className = ""), 3500);
}

/* ---------- theme ---------- */
const root = document.documentElement, themeBtn = $("#theme");
function applyTheme(t, save) {
  root.dataset.theme = t;
  themeBtn.textContent = t === "dark" ? "☀️" : "🌙";
  themeBtn.setAttribute("aria-label", t === "dark" ? "Switch to light mode" : "Switch to dark mode");
  if (save) { try { localStorage.setItem("sa_theme", t); } catch {} }
}
applyTheme(root.dataset.theme === "dark" ? "dark" : "light", false);
themeBtn.addEventListener("click", () => applyTheme(root.dataset.theme === "dark" ? "light" : "dark", true));

/* ---------- dates ---------- */
const iso = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
const addDays = (n) => { const d = new Date(); d.setDate(d.getDate() + n); return iso(d); };
const niceDate = (s) => { const [y, m, d] = s.split("-").map(Number); return new Date(y, m - 1, d).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" }); };
const parseList = (s) => { try { return JSON.parse(s) || []; } catch { return []; } };

/* ---------- navigation ---------- */
const loaders = { dashboard: loadDashboard, all: loadAll, plan: loadPlan, predictor: async () => {} };
const store = {
  get: (k) => { try { return JSON.parse(sessionStorage.getItem(k)); } catch { return null; } },
  set: (k, v) => { try { sessionStorage.setItem(k, JSON.stringify(v)); } catch {} },
};
function show(view) {
  store.set("sa_view", view);
  document.querySelectorAll("main section").forEach((s) => (s.hidden = s.id !== view));
  document.querySelectorAll("#nav button").forEach((b) => b.classList.toggle("on", b.dataset.view === view));
  loaders[view]().catch((e) => toast(e.message, true));
}
document.addEventListener("click", (e) => {
  const v = e.target.closest("[data-view]");
  if (!v) return;
  show(v.dataset.view);
  // "Add" buttons: jump to the form and put the cursor in the title field.
  if (v.dataset.view === "predictor") { window.scrollTo({ top: 0, behavior: "smooth" }); form.elements.title.focus({ preventScroll: true }); }
});

/* ---------- table ---------- */
const status = (a) => (a.completion_percentage >= 100 ? "Completed" : a.completion_percentage <= 0 ? "Not Started" : "In Progress");
const cls = (s) => s.replace(/ /g, "");
const riskText = (a) => `${a.late_probability}% ${a.risk_level === "Moderate" ? "Mod" : a.risk_level}`;

function tableHTML(list) {
  if (!list.length) return `<p class="empty">No assignments yet. Choose Add Assignment to create your first one.</p>`;
  return `<table><thead><tr><th>Assignment Name</th><th>Subject</th><th>Due Date</th><th>Priority</th><th>Delay Risk</th><th>Status</th><th>Action</th></tr></thead><tbody>` +
    list.map((a) => { const st = status(a); return `<tr data-id="${a.id}">
      <td><button class="t" data-act="diag">${esc(a.title)}</button></td>
      <td>${esc(a.subject)}</td><td>${niceDate(a.due_date)}</td>
      <td><span class="pill ${esc(a.assignment_difficulty)}">${esc(a.assignment_difficulty)}</span></td>
      <td><span class="pill ${a.risk_level}">${riskText(a)}</span></td>
      <td><button class="pill ${cls(st)}" data-act="status" title="Update progress">${st}</button></td>
      <td><button class="del" data-act="del" aria-label="Delete ${esc(a.title)}">🗑️</button></td></tr>`; }).join("") + `</tbody></table>`;
}
// Suggestions in the Subject and Type boxes: the defaults plus anything you have used before.
function fillSuggestions(id, values) {
  const dl = $("#" + id), have = new Set([...dl.options].map((o) => o.value.toLowerCase()));
  values.forEach((v) => { if (v && !have.has(v.toLowerCase())) { have.add(v.toLowerCase()); dl.appendChild(new Option(v)); } });
}
const remember = (list) => {
  cache = Object.fromEntries(list.map((a) => [a.id, a]));
  fillSuggestions("subjects", list.map((a) => a.subject));
  fillSuggestions("types", list.map((a) => a.assignment_type));
};

async function loadDashboard() {
  const [{ dashboard: d }, { assignments }] = await Promise.all([api("/dashboard"), api("/assignments")]);
  remember(assignments);
  $("#stats").innerHTML = [
    ["📋", "rgba(124,108,240,.18)", "Total Assignments", d.total_assignments], ["📅", "rgba(59,130,246,.18)", "Upcoming", d.pending_assignments],
    ["⚠️", "rgba(249,115,22,.18)", "High AI Risk", d.high_risk_assignments], ["✅", "rgba(34,197,94,.18)", "Completed", d.completed_assignments],
  ].map(([i, c, k, v]) => `<div class="stat"><i style="background:${c}">${i}</i><div><small>${k}</small><b>${v}</b></div></div>`).join("");
  $("#dashTable").innerHTML = tableHTML(assignments.slice(0, 6));
}
async function loadAll() {
  const { assignments } = await api("/assignments");
  remember(assignments);
  $("#allTable").innerHTML = tableHTML(assignments);
}

document.querySelector("main").addEventListener("click", async (e) => {
  const act = e.target.closest("[data-act]");
  if (!act) return;
  const a = cache[act.closest("tr").dataset.id];
  if (act.dataset.act === "diag") openDiagnosis(a);
  else if (act.dataset.act === "status") openStatus(a);
  else if (confirm(`Delete "${a.title}"?`)) {
    try { await api(`/assignments/${a.id}`, { method: "DELETE" }); toast("Assignment deleted."); refresh(); }
    catch (err) { toast(err.message, true); }
  }
});
const refresh = () => loaders[document.querySelector("main section:not([hidden])").id]().catch((e) => toast(e.message, true));

/* ---------- modals ---------- */
function openDiagnosis(a) {
  const li = (arr) => arr.map((r) => `<li>${esc(r)}</li>`).join("");
  modal.innerHTML = `<h2>${esc(a.title)}</h2>
    <p><span class="pill ${a.risk_level}">${riskText(a)}</span> &nbsp;${a.prediction_label ? esc(a.prediction_label) : ""}</p>
    <b>Why this rating</b><ul>${li(parseList(a.diagnosis))}</ul>
    <b>What to do</b><ul>${li(parseList(a.recommendations))}</ul>
    <div class="row"><button class="sec" value="close">Close</button></div>`;
  modal.showModal();
}
function openStatus(a) {
  modal.innerHTML = `<h2>Update progress</h2><p>${esc(a.title)}</p>
    <label class="sl">Current Completion<output>${a.completion_percentage}%</output>
    <input type="range" id="newc" min="0" max="100" step="5" value="${a.completion_percentage}"></label>
    <div class="row"><button class="sec" value="close">Cancel</button><button class="pbtn" id="savec">Save</button></div>`;
  const r = $("#newc");
  r.addEventListener("input", () => (r.previousElementSibling.textContent = r.value + "%"));
  $("#savec").addEventListener("click", async () => {
    try {
      await api(`/assignments/${a.id}`, { method: "PATCH", body: JSON.stringify({ completion_percentage: Number(r.value) }) });
      modal.close(); toast("Progress saved."); refresh();
    } catch (err) { toast(err.message, true); }
  });
  modal.showModal();
}
modal.addEventListener("click", (e) => { if (e.target === modal || e.target.value === "close") modal.close(); });

/* ---------- study plan ---------- */
async function loadPlan() {
  const p = await api("/study-plan");
  // High first, then Moderate, then Low. Within a level, the backend order (closest deadline first) is kept.
  const rank = { High: 0, Moderate: 1, Low: 2 };
  p.study_plan.sort((a, b) => rank[a.priority] - rank[b.priority]);
  $("#plannote").textContent = p.study_plan.length ? p.note : "";
  $("#planrows").innerHTML = p.study_plan.length ? p.study_plan.map((s) => `<div class="pl">
    <div><b>${esc(s.title)}</b><small>${s.days_remaining} day(s) left, ${s.remaining_hours} hrs of work remaining</small></div>
    <span class="pill ${s.priority}">${esc(s.priority)} priority</span>
    <div><span class="hrs">${s.recommended_hours_per_day} hrs/day</span><small>recommended</small></div></div>`).join("")
    : `<p class="empty">No active assignments to plan for.</p>`;
}

/* ---------- predictor ---------- */
form.querySelectorAll("input[type=range]").forEach((r) => {
  const out = () => (r.previousSibling.nodeType === 1 ? r.previousElementSibling : r.parentNode.querySelector("output")).textContent = r.value + r.dataset.unit;
  r.addEventListener("input", out);
});

function gauge(p, level) {
  const C = 2 * Math.PI * 54, col = { Low: "#16a34a", Moderate: "#d97706", High: "#ef4444" }[level];
  return `<div class="gauge"><svg viewBox="0 0 140 140"><circle class="bg" cx="70" cy="70" r="54"/>
    <circle class="fg" cx="70" cy="70" r="54" stroke="${col}" stroke-dasharray="${C}" stroke-dashoffset="${C * (1 - p / 100)}" transform="rotate(-90 70 70)"/></svg>
    <div><b>${p}%</b><span>Delay Risk</span></div></div>`;
}
function showResult(pred, diag, days) {
  store.set("sa_result", { pred, diag, days });
  const over = diag.required_daily_hours > diag.available_daily_hours;
  $("#result").innerHTML = `<h2>✨ AI Risk Diagnosis</h2>${gauge(pred.late_probability, pred.risk_level)}
    <p class="verdict"><span class="pill ${pred.risk_level}">${pred.risk_level} risk of delay</span></p>
    <div class="predbox ${pred.prediction === 1 ? "High" : "Low"}"><small>Model Prediction</small><b>${esc(pred.prediction_label)}</b></div>
    <div class="boxes"><div class="box"><small>Work Remaining</small><b>${diag.remaining_hours} hrs</b></div>
    <div class="box"><small>Required Pace</small><b>${diag.required_daily_hours} hrs/day</b></div></div>
    <div class="action"><h3>SmartAssign Action Plan</h3>
      ${pred.risk_level === "High" ? "Immediate action needed: " : ""}${diag.remaining_hours} hrs left over ${days} day(s) requires ${diag.required_daily_hours} hrs/day (${over ? "above" : "within"} your ${diag.available_daily_hours} hrs/day pace).
      <ul>${diag.recommendations.map((r) => `<li>${esc(r)}</li>`).join("")}</ul></div>`;
}

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const v = (n) => form.elements[n].value.trim(), days = parseInt(v("days_remaining"), 10);
  for (const [name, label] of [["title", "an assignment title"], ["subject", "a subject"], ["assignment_type", "an assignment type"]]) {
    if (!v(name)) { toast(`Enter ${label} first.`, true); form.elements[name].focus(); return; }
  }
  const data = {
    title: v("title"), subject: v("subject"), assignment_type: v("assignment_type"), assignment_difficulty: v("assignment_difficulty"),
    due_date: addDays(days), days_remaining: days,
    estimated_hours: parseFloat(v("estimated_hours")), completion_percentage: parseFloat(v("completion_percentage")),
    daily_study_hours: parseFloat(v("daily_study_hours")), pending_assignments: parseInt(v("pending_assignments"), 10),
    previous_late_submissions: parseInt(v("previous_late_submissions"), 10), attendance_percentage: parseFloat(v("attendance_percentage")),
    days_since_assigned: parseInt(v("days_since_assigned"), 10),
  };
  try {
    const r = await api("/assignments", { method: "POST", body: JSON.stringify(data) });
    showResult(r.prediction, r.diagnosis, days);
    fillSuggestions("subjects", [data.subject]); fillSuggestions("types", [data.assignment_type]);
    toast("Saved to dashboard.");
    form.elements.title.value = "";
  } catch (err) { toast(err.message, true); }
});

// Restore the last tab and result, so an automatic page refresh doesn't lose them.
const last = store.get("sa_result");
if (last) showResult(last.pred, last.diag, last.days);
show(store.get("sa_view") || "dashboard");
