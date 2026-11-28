(() => {
  if (!window.MSVFX) return;

  function mulberry32(seed) {
    let a = seed >>> 0;
    return function () {
      a |= 0;
      a = (a + 0x6D2B79F5) | 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  function createCanvasLayer(scene, cls) {
    const cv = document.createElement("canvas");
    cv.className = cls;
    cv.width = scene.clientWidth || 1080;
    cv.height = scene.clientHeight || 1920;
    cv.style.cssText = "position:absolute;inset:0;width:100%;height:100%;z-index:1;pointer-events:none;";
    scene.insertBefore(cv, scene.firstChild);
    return cv;
  }

  window.MSVFX.register("particles", (scene, ctxInfo) => {
    let cv = null, ctx = null, pts = [];
    return {
      init() {
        cv = createCanvasLayer(scene, "ms-vfx-particles");
        ctx = cv.getContext("2d");
        const rng = mulberry32(1337 + (ctxInfo.sceneIndex || 0) * 97);
        const count = ctxInfo.tier === "full" ? 42 : 24;
        const accent = getComputedStyle(scene).getPropertyValue("--ms-accent").trim() || "#FF6B35";
        const accent2 = getComputedStyle(scene).getPropertyValue("--ms-accent2").trim() || "#2563EB";
        pts = Array.from({ length: count }, (_, i) => ({
          x0: rng() * cv.width,
          y0: rng() * cv.height,
          vx: (rng() - 0.5) * 26,
          vy: -14 - rng() * 28,
          r: 3 + rng() * 7,
          phase: rng() * Math.PI * 2,
          color: i % 2 === 0 ? accent : accent2,
        }));
      },
      seek(t) {
        if (!ctx) return;
        ctx.clearRect(0, 0, cv.width, cv.height);
        for (const p of pts) {
          const x = ((p.x0 + p.vx * t + Math.sin(t + p.phase) * 18) % cv.width + cv.width) % cv.width;
          const y = ((p.y0 + p.vy * t) % cv.height + cv.height) % cv.height;
          const alpha = 0.16 + 0.14 * (0.5 + 0.5 * Math.sin(t * 2 + p.phase));
          ctx.globalAlpha = alpha;
          ctx.fillStyle = p.color;
          ctx.beginPath();
          ctx.arc(x, y, p.r, 0, Math.PI * 2);
          ctx.fill();
        }
        ctx.globalAlpha = 1;
      },
      dispose() {
        if (cv && cv.parentNode) cv.parentNode.removeChild(cv);
      },
    };
  });

  window.MSVFX.register("trails", (scene, ctxInfo) => {
    let cv = null, ctx = null, accent = "#FF6B35";
    return {
      init() {
        cv = createCanvasLayer(scene, "ms-vfx-trails");
        ctx = cv.getContext("2d");
        accent = getComputedStyle(scene).getPropertyValue("--ms-accent").trim() || "#FF6B35";
      },
      seek(t) {
        if (!ctx) return;
        ctx.clearRect(0, 0, cv.width, cv.height);
        const w = cv.width, h = cv.height;
        const steps = 16;
        for (let k = 0; k < steps; k++) {
          const tk = Math.max(0, t - k * 0.04);
          const x = w * (0.15 + 0.7 * (0.5 + 0.5 * Math.sin(tk * 0.9 + (ctxInfo.sceneIndex || 0))));
          const y = h * (0.18 + 0.62 * (0.5 + 0.5 * Math.cos(tk * 0.65)));
          const alpha = (1 - k / steps) * 0.28;
          ctx.globalAlpha = alpha;
          ctx.fillStyle = accent;
          ctx.beginPath();
          ctx.arc(x, y, Math.max(2, 10 - k * 0.45), 0, Math.PI * 2);
          ctx.fill();
        }
        ctx.globalAlpha = 1;
      },
      dispose() {
        if (cv && cv.parentNode) cv.parentNode.removeChild(cv);
      },
    };
  });
})();
