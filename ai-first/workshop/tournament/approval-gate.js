"use strict";
// Reading navigation only. No models or experiment runners are invoked here.
(() => {
  const root = document.querySelector(".tournament");
  const toc = document.getElementById("reader-toc");
  if (!root || !toc) return;
  let ticket = 0;
  function measure() {
    const header = document.querySelector(".nav");
    root.style.setProperty("--trn-nav-height", `${header?.getBoundingClientRect().height || 76}px`);
    root.style.setProperty("--trn-toc-height", `${toc.getBoundingClientRect().height}px`);
  }
  function targetFor(hash) {
    try { return document.getElementById(decodeURIComponent(hash.replace(/^#/, ""))); }
    catch { return null; }
  }
  function reveal(target) {
    for (let node = target; node; node = node.parentElement) {
      if (node.tagName === "DETAILS") node.open = true;
    }
  }
  function follow(hash, restoreTop = false) {
    const current = ++ticket;
    if (!hash) {
      if (restoreTop) window.scrollTo({ top: 0, behavior: "instant" });
      return;
    }
    let target = targetFor(hash);
    if (!target) return;
    reveal(target);
    if (target.closest("#round-results")?.hidden) {
      document.dispatchEvent(new Event("trn:show-saved-answers"));
      target = targetFor(hash) || target;
    }
    if (target.id === "desktop-score" && !target.getClientRects().length) target = document.getElementById("mobile-score");
    if (target.id === "mobile-score" && !target.getClientRects().length) target = document.getElementById("desktop-score");
    reveal(target);
    Promise.resolve(document.fonts?.ready).then(() => requestAnimationFrame(() => requestAnimationFrame(() => {
      if (current !== ticket) return;
      measure();
      const header = document.querySelector(".nav")?.getBoundingClientRect().height || 76;
      const inset = header + toc.getBoundingClientRect().height + 16;
      window.scrollTo({ top: Math.max(0, target.getBoundingClientRect().top + window.scrollY - inset), behavior: "instant" });
    })));
  }
  document.addEventListener("click", event => {
    const link = event.target.closest("a[href]");
    if (!link || event.defaultPrevented || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button !== 0) return;
    const url = new URL(link.href, location.href);
    if (url.origin !== location.origin || url.pathname !== location.pathname || !url.hash || !targetFor(url.hash)) return;
    event.preventDefault();
    if (link.hasAttribute("data-reader-close")) {
      const protocol = link.closest("details[data-trn-protocol]");
      if (protocol) protocol.open = false;
    }
    if (location.hash !== url.hash) history.pushState(history.state, "", url.hash);
    follow(url.hash);
  });
  window.addEventListener("hashchange", () => follow(location.hash, true));
  window.addEventListener("popstate", () => follow(location.hash, true));
  window.addEventListener("pageshow", () => follow(location.hash));
  window.addEventListener("resize", measure);
  if (window.ResizeObserver) {
    const observer = new ResizeObserver(measure);
    observer.observe(toc);
    const header = document.querySelector(".nav");
    if (header) observer.observe(header);
  }
  measure();
  follow(location.hash);
})();
