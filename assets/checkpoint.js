const choices = document.querySelectorAll("[data-late]");
for (const button of choices) {
  button.addEventListener("click", () => {
    const late = button.dataset.late === "1";
    document.querySelector("#amount").textContent = late ? "$80.00" : "$117.50";
    document.querySelector("#refund").style.opacity = late ? ".15" : "1";
    document.querySelector("#detail").textContent = late ? "One $37.50 refund. One paid order remains." : "Two paid orders. One duplicate delivery ignored.";
    for (const choice of choices) choice.setAttribute("aria-pressed", String(choice === button));
  });
}
