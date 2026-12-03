const queries = {
  orders: "SELECT order_id, revision, state, amount_cents\nFROM current_orders\nORDER BY order_id;",
  history: "SELECT event_id, order_id, revision, state, amount_cents\nFROM events\nORDER BY order_id, revision;",
  quarantine: "SELECT reason, payload\nFROM quarantine\nORDER BY reason;"
};
const notes = {
  base: "Six deliveries produce five unique events. One exact retry is ignored, and two paid orders total $117.50.",
  late: "An older $76 snapshot stays in history. A newer $37.50 refund removes one order from the paid balance, leaving $80.00.",
  bad: "A negative amount and a reused event ID with a different payload enter quarantine. The paid balance stays at $80.00."
};
const byId = id => document.getElementById(id);
const editor = byId("sql");
const statusLine = byId("status");
const results = byId("results");
const money = new Intl.NumberFormat("en-US", {style:"currency", currency:"USD"});
let stage = "base";
let preset = "orders";
let worker = null;
let timer;
let running = false;

function stopWorker() {
  clearTimeout(timer);
  if (worker) worker.terminate();
  worker = null;
  running = false;
}

function showError(message) {
  stopWorker();
  results.replaceChildren();
  const note = document.createElement("p");
  note.className = "empty error";
  note.textContent = message;
  results.append(note);
  statusLine.textContent = "Query failed";
}

function render({columns, rows, truncated}) {
  const table = document.createElement("table");
  const header = table.createTHead().insertRow();
  for (const name of columns) {
    const cell = document.createElement("th");
    cell.scope = "col";
    cell.textContent = name;
    header.append(cell);
  }
  const body = table.createTBody();
  for (const values of rows) {
    const row = body.insertRow();
    for (const value of values) {
      const cell = row.insertCell();
      cell.textContent = value === null ? "NULL" : String(value);
      if (cell.textContent.length > 55) cell.className = "long";
    }
  }
  results.replaceChildren(table);
  if (!rows.length) {
    const note = document.createElement("p");
    note.className = "empty";
    note.textContent = "No records match this query in the selected checkpoint.";
    results.append(note);
  }
  statusLine.textContent = truncated ? "Showing first 100 rows" : rows.length + (rows.length === 1 ? " row" : " rows");
}

function run() {
  if (running) stopWorker();
  statusLine.textContent = "Running…";
  results.replaceChildren();
  try {
    if (!worker) worker = new Worker("./sql-worker.js");
    running = true;
    timer = setTimeout(() => showError("The checkpoint took too long to load. Try Run SQL again."), 30000);
    worker.onerror = () => showError("The browser could not start SQLite. Reload the lab and try again.");
    worker.onmessage = ({data}) => {
      clearTimeout(timer);
      if (data.type === "started") {
        const [orders, balance, events, rejected] = data.stats;
        byId("orders").textContent = orders;
        byId("balance").textContent = money.format(balance / 100);
        byId("events").textContent = events;
        byId("rejected").textContent = rejected;
        timer = setTimeout(() => showError("The query exceeded three seconds. Narrow its scope and run it again."), 3000);
        return;
      }
      running = false;
      if (data.type === "failure") showError(data.message);
      else render(data);
    };
    worker.postMessage({stage, sql:editor.value});
  } catch {
    showError("SQLite could not start in this browser.");
  }
}

function mark(group, key, selected) {
  document.querySelectorAll(group).forEach(button => {
    button.setAttribute("aria-pressed", String(button.dataset[key] === selected));
  });
}

function selectQuery(view) {
  preset = view;
  editor.value = queries[preset];
  mark("[data-view]", "view", view);
  run();
}

document.querySelectorAll("[data-stage]").forEach(button => {
  button.addEventListener("click", () => {
    stage = button.dataset.stage;
    mark("[data-stage]", "stage", stage);
    byId("explanation").textContent = notes[stage];
    for (const id of ["orders","balance","events","rejected"]) byId(id).textContent = "…";
    run();
  });
});
document.querySelectorAll("[data-view]").forEach(button => {
  button.addEventListener("click", () => selectQuery(button.dataset.view));
});
editor.addEventListener("input", () => mark("[data-view]", "view", editor.value === queries[preset] ? preset : null));
editor.addEventListener("keydown", event => {
  if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) {
    event.preventDefault();
    run();
  }
});
byId("reset").addEventListener("click", () => selectQuery(preset));
byId("run").addEventListener("click", run);
run();
