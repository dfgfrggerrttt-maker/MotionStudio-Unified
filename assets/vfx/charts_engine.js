(function () {
  const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
  const easeOutExpo = (x) => (x >= 1 ? 1 : 1 - Math.pow(2, -10 * x));
  const easeOutCubic = (x) => 1 - Math.pow(1 - x, 3);

  window.__msChartForceSeek = (t) => {
    const now = Math.max(0, Number(t) || 0);

    // 1) Smooth deterministic counters (0 -> target)
    document.querySelectorAll("[data-count-to]").forEach((el) => {
      const target = parseFloat(el.getAttribute("data-count-to") || "0");
      const prefix = el.getAttribute("data-prefix") || "";
      const suffix = el.getAttribute("data-suffix") || "";
      const decimals = parseInt(el.getAttribute("data-decimals") || "0", 10) || 0;
      const delay = parseFloat(el.getAttribute("data-count-delay") || "0.15") || 0.15;
      const dur = parseFloat(el.getAttribute("data-count-dur") || "1.45") || 1.45;
      const p = easeOutExpo(clamp((now - delay) / dur, 0, 1));
      const cur = target * p;
      const txt = decimals > 0 ? cur.toFixed(decimals) : Math.round(cur).toLocaleString("en-US");
      el.textContent = `${prefix}${txt}${suffix}`;
    });

    // 2) Deterministic SVG path drawing (stroke-dashoffset)
    document.querySelectorAll("[data-svg-draw]").forEach((el) => {
      let len = parseFloat(el.getAttribute("data-path-len") || "0");
      if (!len && typeof el.getTotalLength === "function") {
        try {
          len = el.getTotalLength();
          el.setAttribute("data-path-len", String(len));
        } catch (_) { len = 300; }
      }
      if (!len) len = 300;
      const delay = parseFloat(el.getAttribute("data-draw-delay") || "0.2") || 0.2;
      const dur = parseFloat(el.getAttribute("data-draw-dur") || "1.2") || 1.2;
      const p = easeOutCubic(clamp((now - delay) / dur, 0, 1));
      el.style.strokeDasharray = `${len}`;
      el.style.strokeDashoffset = `${(len * (1 - p)).toFixed(2)}`;
    });

    // 3) Deterministic VS comparison bar (50% -> target%)
    document.querySelectorAll("[data-vs-target]").forEach((el) => {
      const target = parseFloat(el.getAttribute("data-vs-target") || "74");
      const delay = parseFloat(el.getAttribute("data-vs-delay") || "0.2") || 0.2;
      const dur = parseFloat(el.getAttribute("data-vs-dur") || "1.1") || 1.1;
      const p = easeOutCubic(clamp((now - delay) / dur, 0, 1));
      const cur = 50 + (target - 50) * p;
      el.style.width = `${cur.toFixed(2)}%`;
    });

    // 4) Deterministic staggered bar chart columns
    document.querySelectorAll("[data-bar-h]").forEach((el) => {
      const targetH = parseFloat(el.getAttribute("data-bar-h") || "100");
      const delay = parseFloat(el.getAttribute("data-bar-delay") || "0.3") || 0.3;
      const dur = parseFloat(el.getAttribute("data-bar-dur") || "0.85") || 0.85;
      const p = easeOutCubic(clamp((now - delay) / dur, 0, 1));
      el.style.height = `${Math.max(4, targetH * p).toFixed(2)}px`;
    });

    // 5) Deterministic staged reveal for visual storytelling elements
    document.querySelectorAll("[data-reveal-at]").forEach((el) => {
      const start = parseFloat(el.getAttribute("data-reveal-at") || "0") || 0;
      const dur = parseFloat(el.getAttribute("data-reveal-dur") || "0.45") || 0.45;
      const p = easeOutCubic(clamp((now - start) / dur, 0, 1));
      el.style.opacity = `${p.toFixed(3)}`;
      el.style.transform = `translateY(${((1 - p) * 28).toFixed(2)}px) scale(${(0.96 + 0.04 * p).toFixed(4)})`;
    });
  };
})();
