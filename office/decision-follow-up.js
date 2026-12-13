for (const card of document.querySelectorAll(".decision-card")) {
    const tabs = Array.from(card.querySelectorAll('[role="tab"]'));
    function activate(selected) {
      for (const tab of tabs) {
        const active = tab === selected;
        tab.setAttribute("aria-selected", String(active));
        tab.tabIndex = active ? 0 : -1;
        document.getElementById(tab.getAttribute("aria-controls")).hidden = !active;
      }
    }
    for (const [index, tab] of tabs.entries()) {
      tab.addEventListener("click", () => activate(tab));
      tab.addEventListener("keydown", event => {
        const targets = {ArrowLeft: (index + tabs.length - 1) % tabs.length,
          ArrowRight: (index + 1) % tabs.length, Home: 0, End: tabs.length - 1};
        if (!Object.hasOwn(targets, event.key)) return;
        event.preventDefault();
        const next = tabs[targets[event.key]];
        activate(next);
        next.focus();
      });
    }
  }

// Keep the previously published receipt-context fragment usable.
function openDecisionContext() {
  const target = document.getElementById(window.location.hash.slice(1));
  const details = target?.closest('details');
  if (details) details.open = true;
}
openDecisionContext();
window.addEventListener('hashchange', openDecisionContext);
