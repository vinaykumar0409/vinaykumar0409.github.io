/* Run each query on a fresh, read-only copy of the selected checkpoint. */
importScripts("./vendor/sql-wasm.js");

const sqlite = initSqlJs({locateFile: file => "./vendor/" + file});
const files = new Map();
const stages = new Set(["base", "late", "bad"]);
const rowLimit = 100;

async function loadCheckpoint(stage) {
  if (!stages.has(stage)) throw new Error("Unknown checkpoint.");
  if (!files.has(stage)) {
    const response = await fetch("./data/" + stage + ".sqlite");
    if (!response.ok) throw new Error("Could not load the SQLite checkpoint.");
    files.set(stage, new Uint8Array(await response.arrayBuffer()));
  }
  return files.get(stage);
}

function runQuery(db, sql) {
  if (typeof sql !== "string" || !/^\s*(SELECT|WITH)\b/i.test(sql)) {
    throw new Error("Start with SELECT or WITH to read this checkpoint.");
  }
  if (sql.length > 6000) throw new Error("Keep the query under 6,000 characters.");
  const statements = db.iterateStatements(sql);
  const statement = statements.next().value;
  const columns = statement.getColumnNames();
  if (!columns.length) throw new Error("Use a SELECT statement that returns columns.");
  const rows = [];
  while (rows.length < rowLimit && statement.step()) {
    rows.push(statement.get().map(value => {
      if (value instanceof Uint8Array) return "[" + value.length + " bytes]";
      if (typeof value === "string" && value.length > 2000) return value.slice(0, 2000) + "…";
      return value;
    }));
  }
  const truncated = rows.length === rowLimit && statement.step();
  if (!statements.next().done) throw new Error("Run one query at a time.");
  return {columns, rows, truncated};

}

self.onmessage = async ({data}) => {
  let db;
  try {
    const [SQL, bytes] = await Promise.all([sqlite, loadCheckpoint(data.stage)]);
    db = new SQL.Database(bytes);
    db.run("PRAGMA query_only=ON");
    const stats = db.exec(`
      SELECT (SELECT count(*) FROM current_orders),
             (SELECT coalesce(sum(amount_cents),0) FROM current_orders WHERE state='paid'),
             (SELECT count(*) FROM events),
             (SELECT count(*) FROM quarantine)
    `)[0].values[0];
    self.postMessage({type:"started", stats});
    self.postMessage({type:"result", ...runQuery(db, data.sql)});
  } catch (error) {
    self.postMessage({type:"failure", message:error.message || String(error)});
  } finally {
    if (db) db.close();
  }
};
