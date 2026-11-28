/* === MOTIONSTUDIO PRO KIT JS v1.0 (Deterministic Counters) === */
(function () {
  function runCounters(scope) {
    const els = (scope || document).querySelectorAll('[data-count]');
    els.forEach((el) => {
      const target = parseFloat(el.getAttribute('data-count'));
      const prefix = el.getAttribute('data-prefix') || '';
      const suffix = el.getAttribute('data-suffix') || '';
      const decimals = (el.getAttribute('data-count').split('.')[1] || '').length;
      const dur = parseInt(el.getAttribute('data-dur') || '900', 10);
      if (isNaN(target)) return;
      const start = performance.now();
      function step(now) {
        const p = Math.min(1, (now - start) / dur);
        const eased = 1 - Math.pow(1 - p, 3);
        const val = (target * eased).toFixed(decimals);
        el.textContent = prefix + Number(val).toLocaleString('en-US', {
          minimumFractionDigits: decimals,
          maximumFractionDigits: decimals
        }) + suffix;
        if (p < 1) requestAnimationFrame(step);
      }
      requestAnimationFrame(step);
    });
  }
  window.addEventListener('DOMContentLoaded', () => runCounters(document));
  window.MotionKit = { runCounters };
})();
