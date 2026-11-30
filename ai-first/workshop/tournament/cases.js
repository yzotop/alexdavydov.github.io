"use strict";
// Preserve this reading entry when returning from an untouched original file.
(() => {
  const root = document.querySelector(".tcase");
  if (!root) return;
  const key = "tournamentCase";
  history.scrollRestoration = "manual";
  let restoring = false;
  let timer;
  function save() {
    if (restoring) return;
    history.replaceState({...history.state, [key]: {
      url: location.href, y: scrollY,
      open: Array.from(root.querySelectorAll("details[open]"), e => e.id),
    }}, "");
  }
  function restore() {
    const state = history.state?.[key];
    if (!state || state.url !== location.href) return;
    restoring = true;
    root.querySelectorAll("details").forEach(e => {e.open = state.open.includes(e.id);});
    Promise.resolve(document.fonts?.ready).then(() => requestAnimationFrame(() => {
      scrollTo({top: state.y, behavior: "instant"});
      restoring = false;
    }));
  }
  root.addEventListener("click", e => {if (e.target.closest("a")) save();});
  root.addEventListener("toggle", save, true);
  window.addEventListener("scroll", () => {clearTimeout(timer);timer = setTimeout(save, 120);}, {passive:true});
  window.addEventListener("pagehide", save);
  window.addEventListener("pageshow", restore);
  window.addEventListener("popstate", restore);
})();
