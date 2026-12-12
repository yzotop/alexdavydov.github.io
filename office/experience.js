function openOfficeFragment() {
  const target = document.getElementById(window.location.hash.slice(1));
  if (target instanceof HTMLDetailsElement) {
    target.open = true;
  }
}

openOfficeFragment();
window.addEventListener("hashchange", openOfficeFragment);

const draftChoice = document.getElementById("draft-choice");
if (draftChoice) {
  const results = document.querySelectorAll("[data-guard-result]");
  function showGuardResult() {
    for (const result of results) {
      result.hidden = result.dataset.guardResult !== draftChoice.value;
    }
  }

  draftChoice.addEventListener("change", showGuardResult);
  showGuardResult();
}
