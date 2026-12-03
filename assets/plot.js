// Each cell represents one event in the repository's May 30 SQLite snapshot.
const plot = document.querySelector(".dotplot");
for (const [kind, count] of [["push", 80], ["create", 7], ["delete", 3]]) {
  for (let index = 0; index < count; index++) {
    const cell = document.createElement("i");
    cell.className = kind;
    plot.append(cell);
  }
}
