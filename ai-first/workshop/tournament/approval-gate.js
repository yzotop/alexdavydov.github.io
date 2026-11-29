"use strict";
// Only opens saved case records; this page never runs a model or a live decision gate.
function openSavedGateCase(id) {
  const node = document.getElementById(id);
  if (node?.matches("details.trn-gate-case")) node.open = true;
}
document.addEventListener("click", event => {
  const link = event.target.closest("a[data-gate-case]");
  if (link) openSavedGateCase(link.dataset.gateCase);
});
window.addEventListener("hashchange", () => openSavedGateCase(location.hash.slice(1)));
openSavedGateCase(location.hash.slice(1));
