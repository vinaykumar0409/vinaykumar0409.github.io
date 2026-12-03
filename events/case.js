// Counts grouped by UTC minute and event type from the pinned source database.
const samples = { all: [80, 7, 3], "17:35": [26, 3, 1], "18:56": [26, 3, 1], "19:00": [28, 1, 1] };
const picker = document.querySelector("#minute");
function showSample() {
  const minute = picker.value;
  const counts = samples[minute];
  const total = counts.reduce((sum, count) => sum + count, 0);
  document.querySelectorAll("tbody tr").forEach((row, index) => {
    row.querySelector(".n").textContent = counts[index];
    row.querySelector(".bar i").style.width = (100 * counts[index] / total) + "%";
  });
  document.querySelector(".result").textContent = total + " captured events";
  const filter = minute === "all" ? "" : "\nWHERE strftime('%H:%M', created_at) = '" + minute + "'";
  document.querySelector("#sql").textContent = "SELECT type, COUNT(*) AS events\nFROM github_events" + filter + "\nGROUP BY type\nORDER BY events DESC;";
}
picker.addEventListener("change", showSample);
showSample();
