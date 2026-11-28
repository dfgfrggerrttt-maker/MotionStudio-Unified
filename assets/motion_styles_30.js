(() => {
  if (window.__ms30Installed) return;
  window.__ms30Installed = true;

  const clamp01 = (v) => Math.max(0, Math.min(1, v));
  const easeOutBack = (t) => {
    const c1 = 1.45, c3 = c1 + 1;
    return 1 + c3 * Math.pow(t - 1, 3) + c1 * Math.pow(t - 1, 2);
  };
  const easeCubic = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);

  function computeEntranceTransform(mode, p, idx) {
    const k = easeOutBack(clamp01(p));
    const inv = 1 - k;
    switch (mode) {
      case "pop-spring":
      case "metric-pop":
      case "clay-squish":
        return `scale(${(0.72 + 0.28 * k).toFixed(4)})`;
      case "multi-vector": {
        const dirs = [[-90, 0], [90, 0], [0, 75], [-75, 45]];
        const [dx, dy] = dirs[idx % dirs.length];
        return `translate3d(${(dx * inv).toFixed(1)}px, ${(dy * inv).toFixed(1)}px, 0)`;
      }
      case "deck-deal":
      case "tilt-paste":
        return `translate3d(${(60 * inv).toFixed(1)}px, ${(40 * inv).toFixed(1)}px, 0) rotate(${(-5 * inv).toFixed(2)}deg)`;
      case "carousel-slide":
        return `translate3d(${(140 * inv).toFixed(1)}px, 0, 0)`;
      case "tile-flip":
        return `perspective(900px) rotateY(${(28 * inv).toFixed(1)}deg) scale(${(0.9 + 0.1 * k).toFixed(4)})`;
      case "split-converge": {
        const sign = idx % 2 === 0 ? -1 : 1;
        return `translate3d(${(sign * 110 * inv).toFixed(1)}px, 0, 0)`;
      }
      case "hard-slam":
      case "type-punch":
        return `scale(${(1.18 - 0.18 * easeCubic(clamp01(p))).toFixed(4)})`;
      case "liquid-swell":
        return `translate3d(0, ${(55 * inv).toFixed(1)}px, 0) scale(${(0.88 + 0.12 * k).toFixed(4)})`;
      default:
        return `translate3d(0, ${(48 * inv).toFixed(1)}px, 0)`;
    }
  }

  // Deterministic preview helper for gallery & setRenderTime(time)
  window.applyStyle30PreviewFrame = function (sceneEl, localTime) {
    if (!sceneEl) return;
    const mode = sceneEl.getAttribute("data-entrance") || "float-up";
    const cards = Array.from(sceneEl.querySelectorAll(".card"));
    cards.forEach((card, idx) => {
      const start = 0.25 + idx * 0.35;
      const dur = 0.55;
      if (localTime < start) {
        card.style.opacity = "0";
        card.style.transform = computeEntranceTransform(mode, 0, idx);
      } else {
        const p = clamp01((localTime - start) / dur);
        card.style.opacity = String(clamp01(p * 1.4).toFixed(3));
        card.style.transform = computeEntranceTransform(mode, p, idx);
      }
    });
  };
})();

(() => {
  if (window.__ms30MotionDNA) return;
  const clamp01 = (v) => Math.max(0, Math.min(1, v));
  const easeOutQuint = (t) => 1 - Math.pow(1 - t, 5);
  const easeOutBack = (t) => {
    const c1 = 1.55, c3 = c1 + 1;
    return 1 + c3 * Math.pow(t - 1, 3) + c1 * Math.pow(t - 1, 2);
  };

  window.__ms30MotionDNA = {
    exitTransform(exitMode, progress) {
      const p = easeOutQuint(clamp01(progress));
      switch (exitMode) {
        case "slide-right":
        case "carousel-out":
          return `translate3d(${(140 * p).toFixed(1)}px, 0, 0)`;
        case "shrink-out":
          return `scale(${(1 - 0.28 * p).toFixed(4)})`;
        case "peel-left":
          return `translate3d(${(-120 * p).toFixed(1)}px, ${(20 * p).toFixed(1)}px, 0) rotate(${(-4 * p).toFixed(2)}deg)`;
        case "fade-up":
          return `translate3d(0, ${(-64 * p).toFixed(1)}px, 0)`;
        case "hard-cut":
          return p > 0.5 ? "scale(0.92)" : "none";
        case "glide-left":
        default:
          return `translate3d(${(-140 * p).toFixed(1)}px, 0, 0)`;
      }
    },
    entranceCurve(mode, rawP) {
      const p = clamp01(rawP);
      if (mode === "hard-slam" || mode === "crisp-slide") return easeOutQuint(p);
      if (mode === "pop-spring" || mode === "clay-squish" || mode === "bounce-twist") return easeOutBack(p);
      return p < 0.5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2;
    },
  };
})();
