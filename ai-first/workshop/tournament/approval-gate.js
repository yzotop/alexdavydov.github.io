"use strict";
// Reading navigation only. No models or experiment runners are invoked here.
(() => {
  const root = document.querySelector(".tournament");
  const toc = document.getElementById("reader-toc");
  if (!root || !toc) return;
  let ticket = 0;
  let restoring = false;
  let scrollTimer;
  let departure = null;
  const stateKey = "tournamentReader";
  // Stored in this history entry only; a new visit has no inherited disclosures.
  history.scrollRestoration = "manual";
  function detailKey(element) {
    const parts = [];
    for (let node = element; node && node !== root; node = node.parentElement) {
      if (node.id) return `#${CSS.escape(node.id)}${parts.length ? " > " + parts.join(" > ") : ""}`;
      parts.unshift(`${node.tagName.toLowerCase()}:nth-child(${Array.from(node.parentElement.children).indexOf(node) + 1})`);
    }
    return `#${CSS.escape(root.id)} > ${parts.join(" > ")}`;
  }
  function seasonView() {
    const detail = {};
    document.dispatchEvent(new CustomEvent("trn:capture-view", { detail }));
    return detail.view;
  }
  function save() {
    if (restoring) return;
    history.replaceState({ ...history.state, [stateKey]: {
      url: location.href,
      open: Array.from(root.querySelectorAll("details[open]"), detailKey),
      view: seasonView(), y: scrollY, departure,
    } }, "");
  }
  function afterLayout(callback) {
    Promise.resolve(document.fonts?.ready).then(() => requestAnimationFrame(() => requestAnimationFrame(callback)));
  }
  function restoreEntry() {
    const saved = history.state?.[stateKey];
    if (!saved || saved.url !== location.href) { follow(location.hash, true); return; }
    const current = ++ticket;
    restoring = true;
    clearTimeout(scrollTimer);
    if (saved.view && JSON.stringify(saved.view) !== JSON.stringify(seasonView())) {
      document.dispatchEvent(new CustomEvent("trn:restore-view", { detail: { view: saved.view } }));
    }
    const open = new Set(saved.open);
    root.querySelectorAll("details").forEach(element => { element.open = open.has(detailKey(element)); });
    afterLayout(() => {
      if (current !== ticket) return;
      measure();
      const anchor = saved.departure && root.querySelector(saved.departure.key);
      const y = anchor && (anchor.tagName !== "DETAILS" || anchor.open)
        ? anchor.getBoundingClientRect().top + scrollY - saved.departure.top
        : saved.y;
      window.scrollTo({ top: Math.max(0, y), behavior: "instant" });
      departure = null;
      restoring = false;
      save();
    });
  }
  function chapterNavHeight() {
    const stage = document.getElementById("stage-one-details");
    return stage && !stage.open ? 0 : toc.getBoundingClientRect().height;
  }
  function measure() {
    const header = document.querySelector(".nav");
    root.style.setProperty("--trn-nav-height", `${header?.getBoundingClientRect().height || 76}px`);
    root.style.setProperty("--trn-toc-height", `${chapterNavHeight()}px`);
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
    restoring = true;
    clearTimeout(scrollTimer);
    if (!hash) {
      if (restoreTop) window.scrollTo({ top: 0, behavior: "instant" });
      restoring = false;
      save();
      return;
    }
    let target = targetFor(hash);
    if (!target) { restoring = false; save(); return; }
    // Stage two is a separate reading route; retain inner disclosures for Back.
    if (target.id === "stage-2" || target.id === "follow-up-cases") {
      const stageOne = document.getElementById("stage-one-details");
      if (stageOne) stageOne.open = false;
    }
    reveal(target);
    if (target.closest("#round-results")?.hidden) {
      document.dispatchEvent(new Event("trn:show-saved-answers"));
      target = targetFor(hash) || target;
    }
    if (target.id === "desktop-score" && !target.getClientRects().length) target = document.getElementById("mobile-score");
    if (target.id === "mobile-score" && !target.getClientRects().length) target = document.getElementById("desktop-score");
    reveal(target);
    afterLayout(() => {
      if (current !== ticket) return;
      measure();
      const header = document.querySelector(".nav")?.getBoundingClientRect().height || 76;
      const inset = header + chapterNavHeight() + 16;
      window.scrollTo({ top: Math.max(0, target.getBoundingClientRect().top + window.scrollY - inset), behavior: "instant" });
      restoring = false;
      save();
    });
  }
  document.addEventListener("click", event => {
    const link = event.target.closest("a[href]");
    if (!link || event.defaultPrevented || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button !== 0) return;
    const url = new URL(link.href, location.href);
    if (link.target && link.target !== "_self" || link.hasAttribute("download")) return;
    if (url.origin !== location.origin || url.pathname !== location.pathname || url.search !== location.search || !url.hash || !targetFor(url.hash)) {
      const step = link.closest(".trn-step, .trn-match");
      const detail = step?.querySelector("details[open]") || step || link.closest("details");
      departure = detail && root.contains(detail) ? { key: detailKey(detail), top: detail.getBoundingClientRect().top } : null;
      save();
      return;
    }
    event.preventDefault();
    departure = null;
    save();
    if (link.hasAttribute("data-reader-close")) {
      const protocol = link.closest("details[data-trn-protocol]");
      if (protocol) protocol.open = false;
    }
    if (location.hash !== url.hash) {
      const next = { ...history.state };
      delete next[stateKey];
      history.pushState(next, "", url.hash);
    }
    follow(url.hash);
  });
  root.addEventListener("toggle", save, true);
  // Round/team handlers run on document; save their completed view afterward.
  root.addEventListener("change", () => setTimeout(save, 0));
  root.addEventListener("submit", () => setTimeout(save, 0));
  root.addEventListener("click", event => {
    if (event.target.closest("button")) setTimeout(save, 0);
  });
  window.addEventListener("scroll", () => {
    clearTimeout(scrollTimer);
    scrollTimer = setTimeout(save, 120);
  }, { passive: true });
  window.addEventListener("pagehide", save);
  window.addEventListener("hashchange", restoreEntry);
  window.addEventListener("popstate", restoreEntry);
  window.addEventListener("pageshow", restoreEntry);
  window.addEventListener("resize", measure);
  if (window.ResizeObserver) {
    const observer = new ResizeObserver(measure);
    observer.observe(toc);
    const header = document.querySelector(".nav");
    if (header) observer.observe(header);
  }
  measure();
  restoreEntry();
})();
