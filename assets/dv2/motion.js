// Touch preview during scroll. A single tap still opens the destination.
(() => {
  if (!window.IntersectionObserver || !matchMedia('(pointer: coarse)').matches) return;
  const observer = new IntersectionObserver(entries => {
    for (const {target, isIntersecting} of entries) {
      if (!isIntersecting) continue;
      observer.unobserve(target);
      if (matchMedia('(prefers-reduced-motion: reduce)').matches) continue;
      target.classList.add('dv-play');
      setTimeout(() => target.classList.remove('dv-play'), 1200);
    }
  }, {threshold: 0.6});
  document.querySelectorAll('.dv .dv-interact').forEach(el => observer.observe(el));
})();
