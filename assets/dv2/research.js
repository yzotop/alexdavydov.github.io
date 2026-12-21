for (const section of document.querySelectorAll("[data-research]")) {
  const filters = section.querySelector(".dv-filters");
  const rows = section.querySelectorAll("[data-topic]");

  filters.addEventListener("click", (event) => {
    const button = event.target.closest("button[data-filter]");
    if (!button) return;
    const topic = button.dataset.filter;
    filters.querySelectorAll("button").forEach((item) => {
      item.setAttribute("aria-pressed", String(item === button));
    });
    rows.forEach((row) => {
      row.hidden = topic !== "all" && row.dataset.topic !== topic;
    });
  });
  filters.hidden = false;
}
