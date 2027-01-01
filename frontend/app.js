const people = ["Ajay", "Giri", "Rohith", "Logesh", "Akaash"];
const $ = (selector) => document.querySelector(selector);
const api = async (url, options = {}) => {
  const response = await fetch(url, { headers: { "Content-Type": "application/json" }, ...options });
  const data = response.status === 204 ? null : await response.json();
  if (!response.ok) throw new Error(data.error || "Request failed");
  return data;
};
let expenses = [];
const escapeHtml = (value) => String(value ?? "").replace(/[&<>]/g, (character) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[character]));
const money = (value) => `$${Number(value || 0).toFixed(2)}`;
const dateValue = (value) => new Date(`${value}T00:00:00`).getTime();
const categoryKey = (value) => String(value ?? "").trim().replace(/\s+/g, " ").toLowerCase();
const categoryLabel = (value) => {
  const text = String(value ?? "").trim().replace(/\s+/g, " ");
  if (!text) return "Uncategorized";
  return text.replace(/\S+/g, (word) => word.charAt(0).toUpperCase() + word.slice(1).toLowerCase());
};

function loadFilterOptions() {
  $("#person-filter").innerHTML += people.map((person) => `<option value="${person}">${person}</option>`).join("");
  const categories = [...new Map(expenses.filter((item) => categoryKey(item.category)).map((item) => [categoryKey(item.category), categoryLabel(item.category)])).values()].sort((a, b) => a.localeCompare(b));
  $("#category-filter").innerHTML = `<option value="">All categories</option>${categories.map((category) => `<option value="${escapeHtml(category)}">${escapeHtml(category)}</option>`).join("")}`;
}
function openCreateModal() {
  $("#expense-form").reset(); $("#expense-id").value = ""; $("#modal-title").textContent = "Add expense";
  $("#form-error").textContent = ""; $("#date").value = new Date().toISOString().slice(0, 10); $("#modal").hidden = false;
}
function openEditModal(id) {
  const item = expenses.find((expense) => String(expense.id) === String(id));
  if (!item) return;
  $("#expense-id").value = item.id; $("#modal-title").textContent = `Edit ${item.person || "person"}'s expense`;
  $("#title").value = item.title || ""; $("#amount").value = item.amount ?? ""; $("#category").value = item.category || "";
  $("#person").value = item.person || ""; $("#date").value = item.date || ""; $("#description").value = item.description || "";
  $("#form-error").textContent = ""; $("#modal").hidden = false;
}
function filteredExpenses() {
  const title = $("#title-filter").value.trim().toLowerCase();
  const person = $("#person-filter").value; const category = $("#category-filter").value;
  const start = $("#start-date").value; const end = $("#end-date").value;
  const result = expenses.filter((item) => (!title || item.title.toLowerCase().includes(title)) && (!person || item.person === person) && (!category || categoryKey(item.category) === categoryKey(category)) && (!start || item.date >= start) && (!end || item.date <= end));
  const sort = $("#sort-filter").value;
  return result.sort((a, b) => sort === "date-asc" ? dateValue(a.date) - dateValue(b.date) : sort === "amount-desc" ? Number(b.amount) - Number(a.amount) : sort === "amount-asc" ? Number(a.amount) - Number(b.amount) : sort === "person-asc" ? (a.person || "").localeCompare(b.person || "") : dateValue(b.date) - dateValue(a.date));
}
function renderSummaries(items) {
  const total = expenses.reduce((sum, item) => sum + Number(item.amount || 0), 0);
  const now = new Date(); const month = now.toISOString().slice(0, 7); const today = now.toISOString().slice(0, 10);
  $("#total-amount").textContent = money(total); $("#monthly-total").textContent = money(expenses.filter((item) => item.date.startsWith(month)).reduce((sum, item) => sum + Number(item.amount || 0), 0));
  $("#today-total").textContent = money(expenses.filter((item) => item.date === today).reduce((sum, item) => sum + Number(item.amount || 0), 0));
  $("#month-label").textContent = now.toLocaleString(undefined, { month: "long", year: "numeric" }); $("#expense-count").textContent = items.length;
  $("#people-count").textContent = `${new Set(items.map((item) => item.person).filter(Boolean)).size} people`;
  const categories = {};
  items.forEach((item) => {
    const label = categoryLabel(item.category);
    const current = categories[label] || { total: 0, count: 0 };
    current.total += Number(item.amount || 0);
    current.count += 1;
    categories[label] = current;
  });
  const max = Math.max(...Object.values(categories).map((item) => item.total), 1);
  $("#category-chart").innerHTML = Object.entries(categories).sort((a, b) => b[1].total - a[1].total).map(([name, value]) => `<div class="chart-row"><span>${escapeHtml(name)}${value.count > 1 ? ` (${value.count})` : ""}</span><div class="bar"><i style="width:${value.total / max * 100}%"></i></div><strong>${money(value.total)}</strong></div>`).join("") || `<p class="empty">No category data.</p>`;
  const peopleTotals = {}; items.forEach((item) => { peopleTotals[item.person || "Unassigned"] = (peopleTotals[item.person || "Unassigned"] || 0) + Number(item.amount || 0); });
  $("#person-summary").innerHTML = Object.entries(peopleTotals).sort((a, b) => b[1] - a[1]).map(([name, value]) => `<div class="person-total"><span>${escapeHtml(name)}</span><strong>${money(value)}</strong></div>`).join("") || `<p class="empty">No person data.</p>`;
}
function render() {
  const items = filteredExpenses(); renderSummaries(items);
  const average = expenses.length ? expenses.reduce((sum, item) => sum + Number(item.amount || 0), 0) / expenses.length : Infinity;
  $("#expense-table-body").innerHTML = items.map((item) => `<tr class="${Number(item.amount) >= average * 1.5 ? "high-value" : ""}"><td style="color:var(--ink, #193b2a)">${escapeHtml(item.date)}</td><td style="color:var(--ink, #193b2a)"><strong style="color:inherit">${escapeHtml(item.title)}</strong><button class="text-button details-expense" type="button" data-expense-id="${item.id}">Details</button></td><td style="color:var(--ink, #193b2a)">${escapeHtml(item.person || "Unassigned")}</td><td style="color:var(--ink, #193b2a)">${escapeHtml(item.category)}</td><td class="amount-column" style="color:var(--ink, #193b2a)">${money(item.amount)}</td><td><button class="text-button edit-expense" type="button" data-expense-id="${item.id}">Edit</button><button class="text-button delete-expense" type="button" data-expense-id="${item.id}">Delete</button></td></tr><tr class="details-row" id="details-${item.id}" hidden><td colspan="6">${escapeHtml(item.description || "No description provided.")}</td></tr>`).join("") || `<tr><td class="empty" colspan="6">No expenses found.</td></tr>`;
  $("#status").textContent = `${items.length} expense(s) shown`;
}
async function loadData() { expenses = await api("/expenses"); loadFilterOptions(); render(); }

function confirmDialog({ title, message, confirmText = "Delete", cancelText = "Cancel" }) {
  return new Promise((resolve) => {
    const overlay = document.createElement("div");
    overlay.className = "confirm-overlay";
    overlay.innerHTML = `<div class="confirm-box" role="dialog" aria-modal="true" aria-labelledby="confirm-title"><h3 id="confirm-title">${escapeHtml(title)}</h3><p>${escapeHtml(message)}</p><div class="confirm-actions"><button type="button" class="confirm-cancel">${escapeHtml(cancelText)}</button><button type="button" class="confirm-ok">${escapeHtml(confirmText)}</button></div></div>`;
    const finish = (result) => {
      document.removeEventListener("keydown", onKey, true);
      overlay.remove();
      resolve(result);
    };
    const onKey = (event) => {
      if (event.key === "Escape") { event.preventDefault(); finish(false); }
    };
    overlay.addEventListener("click", (event) => { if (event.target === overlay) finish(false); });
    overlay.querySelector(".confirm-cancel").addEventListener("click", () => finish(false));
    overlay.querySelector(".confirm-ok").addEventListener("click", () => finish(true));
    document.addEventListener("keydown", onKey, true);
    document.body.appendChild(overlay);
    overlay.querySelector(".confirm-cancel").focus();
  });
}

document.addEventListener("click", async (event) => {
  const button = event.target.closest && event.target.closest(".delete-expense");
  if (!button) return;
  event.preventDefault();
  event.stopImmediatePropagation();
  const id = button.dataset.expenseId;
  const item = expenses.find((expense) => String(expense.id) === String(id));
  const label = item ? `"${item.title}"${item.person ? ` for ${item.person}` : ""}` : "this expense";
  const confirmed = await confirmDialog({ title: "Delete expense?", message: `Are you sure you want to delete ${label}? This action cannot be undone.` });
  if (!confirmed) return;
  try {
    await api(`/expenses/${id}`, { method: "DELETE" });
    expenses = expenses.filter((expense) => String(expense.id) !== String(id));
    render();
  } catch (error) {
    $("#status").textContent = error.message;
  }
}, true);$("#open-add").onclick = openCreateModal; $("#cancel-modal").onclick = () => { $("#modal").hidden = true; };
$("#help-button").onclick = () => { $("#help-modal").hidden = false; };
$("#close-help").onclick = () => { $("#help-modal").hidden = true; };
$("#close-help-button").onclick = () => { $("#help-modal").hidden = true; };
["#title-filter", "#person-filter", "#category-filter", "#start-date", "#end-date", "#sort-filter"].forEach((selector) => $(selector).addEventListener("input", render));
$("#clear-filters").onclick = () => { ["#title-filter", "#person-filter", "#category-filter", "#start-date", "#end-date"].forEach((selector) => $(selector).value = ""); $("#sort-filter").value = "date-desc"; render(); };
$("#expense-table-body").onclick = async (event) => { const button = event.target.closest("button"); if (!button) return; const id = button.dataset.expenseId; if (button.classList.contains("edit-expense")) openEditModal(id); if (button.classList.contains("details-expense")) $("#details-" + id).hidden = !$("#details-" + id).hidden; if (button.classList.contains("delete-expense") && confirm("Delete this expense? This cannot be undone.")) { await api(`/expenses/${id}`, { method: "DELETE" }); await loadData(); } };
$("#expense-form").onsubmit = async (event) => { event.preventDefault(); const id = $("#expense-id").value; const payload = { title: $("#title").value, amount: Number($("#amount").value), category: $("#category").value, person: $("#person").value, date: $("#date").value, description: $("#description").value }; try { await api(id ? `/expenses/${id}` : "/expenses", { method: id ? "PATCH" : "POST", body: JSON.stringify(payload) }); $("#modal").hidden = true; await loadData(); } catch (error) { $("#form-error").textContent = error.message; } };
const THEME_KEY = "expense-theme";
const preferredTheme = () => {
  const saved = localStorage.getItem(THEME_KEY);
  if (saved === "dark" || saved === "light") return saved;
  return window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
};
function applyTheme(theme) {
  document.documentElement.setAttribute("data-theme", theme);

  let lightTableStyle = $("#light-table-theme-fix");
  if (!lightTableStyle) {
    lightTableStyle = document.createElement("style");
    lightTableStyle.id = "light-table-theme-fix";
    lightTableStyle.textContent = `
      html[data-theme="light"] .content .panel:has(table),
      html[data-theme="light"] .content .table-container,
      html[data-theme="light"] .content .expenses-panel {
        background: #dbeafe;
        border-color: #93c5fd;
      }
      html[data-theme="light"] .content table,
      html[data-theme="light"] .content table thead th,
      html[data-theme="light"] .content table td,
      html[data-theme="light"] .content table tbody tr:nth-child(even) td,
      html[data-theme="light"] .content table tbody tr:hover td {
        background: #fde68a;
      }

      html[data-theme="dark"] .content .panel:has(table),
      html[data-theme="dark"] .content .table-container,
      html[data-theme="dark"] .content .expenses-panel {
        background: #122b4a;
      }
    `;
    document.head.appendChild(lightTableStyle);
    lightTableStyle.textContent += `
      html[data-theme="light"] {
        --page-bg: #eff6ff;
        --surface: #ffffff;
        --surface-soft: #fef9c3;
        --surface-muted: #fde68a;
        --border: #93c5fd;
        --ink: #0f172a;
        --ink: #000000;
        --muted: #1e3a8a;
        --sap-green: #1d4ed8;
        --sap-green-dark: #1e3a8a;
        --sap-green-light: #bfdbfe;
      }
      html[data-theme="light"] body,
      html[data-theme="light"] .app-shell {
        background: var(--page-bg) !important;
        color: var(--ink) !important;
      }
      html[data-theme="light"] .topbar,
      html[data-theme="light"] .summary-card,
      html[data-theme="light"] .panel,
      html[data-theme="light"] .toolbar,
      html[data-theme="light"] .confirm-box {
        background: var(--surface) !important;
        border-color: var(--border) !important;
        color: var(--ink) !important;
      }
      html[data-theme="light"] .topbar {
        background: #1d4ed8 !important;
      }
      html[data-theme="light"] .brand,
      html[data-theme="light"] h1,
      html[data-theme="light"] h2,
      html[data-theme="light"] h3,
      html[data-theme="light"] label,
      html[data-theme="light"] strong,
      html[data-theme="light"] .summary-card,
      html[data-theme="light"] .panel {
        color: var(--ink) !important;
      }
      html[data-theme="light"] .hero {
        background: linear-gradient(135deg, #1d4ed8, #facc15) !important;
      }
      html[data-theme="light"] input,
      html[data-theme="light"] select,
      html[data-theme="light"] textarea {
        background: #fef9c3 !important;
        color: var(--ink) !important;
        border-color: var(--border) !important;
      }
      html[data-theme="light"] input::placeholder,
      html[data-theme="light"] textarea::placeholder,
      html[data-theme="light"] .empty,
      html[data-theme="light"] .confirm-box p {
        color: var(--muted) !important;
      }
      html[data-theme="light"] .content table,
      html[data-theme="light"] .content table thead th,
      html[data-theme="light"] .content table td {
        background: var(--surface-soft) !important;
        color: var(--ink) !important;
        border-color: var(--border) !important;
      }
      html[data-theme="light"] .content table thead th,
      html[data-theme="light"] .content table tbody tr:nth-child(even) td,
      html[data-theme="light"] .content table tr.details-row td {
        background: var(--surface-muted) !important;
      }
      html[data-theme="light"] .content table tbody tr:hover td {
        background: var(--sap-green-light) !important;
      }
      html[data-theme="light"] button,
      html[data-theme="light"] .button,
      html[data-theme="light"] .add-expense-stable {
        border-color: var(--sap-green-dark) !important;
      }
      html[data-theme="light"] .primary,
      html[data-theme="light"] .add-expense-stable,
      html[data-theme="light"] .confirm-actions .confirm-ok {
        background: var(--sap-green) !important;
        color: #ffffff !important;
      }
      html[data-theme="dark"] body,
      html[data-theme="dark"] .app-shell {
        background: #0b1f3a !important;
      }
      html[data-theme="dark"] .topbar,
      html[data-theme="dark"] .summary-card,
      html[data-theme="dark"] .panel,
      html[data-theme="dark"] .toolbar,
      html[data-theme="dark"] .confirm-box {
        border-color: #2f4f75 !important;
      }
    `;  }
  const toggle = $("#theme-toggle");
  if (toggle) {
    toggle.textContent = theme === "dark" ? "Light mode" : "Dark mode";
    toggle.setAttribute("aria-label", `Switch to ${theme === "dark" ? "light" : "dark"} theme`);
  }
}
function initTheme() {
  const toggle = document.createElement("button");
  toggle.id = "theme-toggle"; toggle.type = "button"; toggle.className = "theme-toggle";
  const topbar = $(".topbar");
  if (topbar) topbar.appendChild(toggle); else { toggle.classList.add("floating"); document.body.appendChild(toggle); }
  toggle.addEventListener("click", () => {
    const next = document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark";
    localStorage.setItem(THEME_KEY, next);
    applyTheme(next);
  });
  applyTheme(preferredTheme());
}

function stabilizeAddExpenseButton() {
  let button = [...document.querySelectorAll("button, a, input[type='button']")].find((el) => {
    if (el.closest("#modal, #expense-form, .confirm-box, .confirm-overlay")) return false;
    return el.id === "add-expense" || el.id === "add-expense-button" || el.id === "add-expense-stable-btn" || el.dataset.action === "add-expense" || el.classList.contains("add-expense") || /add\s+expense/i.test(String(el.textContent || el.value || "").replace(/\s+/g, " "));
  });
  if (button && button.dataset.stablePlaced === "1") return;
  if (!button) {
    button = document.createElement("button");
    button.type = "button";
    button.id = "add-expense-stable-btn";
    button.textContent = "Add expense";
    button.addEventListener("click", () => openCreateModal());
  }
  button.dataset.stablePlaced = "1";
  button.classList.add("add-expense-stable");
  if (button.parentElement !== document.body) document.body.appendChild(button);
}

if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", stabilizeAddExpenseButton);
else stabilizeAddExpenseButton();
window.addEventListener("load", stabilizeAddExpenseButton);document.documentElement.setAttribute("data-theme", preferredTheme());
initTheme();loadData().catch((error) => $("#status").textContent = error.message);
