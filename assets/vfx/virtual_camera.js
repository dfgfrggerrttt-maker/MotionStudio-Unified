(() => {
  if (!window.MSVFX) return;
  function springEval(t, stiffness = 140, damping = 20) {
    if (t <= 0) return 0;
    const w0 = Math.sqrt(stiffness), zeta = damping / (2 * w0);
    if (zeta < 1) {
      const wd = w0 * Math.sqrt(1 - zeta * zeta);
      return 1 - Math.exp(-zeta * w0 * t) * (Math.cos(wd * t) + (zeta * w0 / wd) * Math.sin(wd * t));
    }
    return 1 - Math.exp(-w0 * t) * (1 + w0 * t);
  }
  window.MSVFX.register("camera", (scene, info) => {
    let rig = null, bgSvg = null, cards = [];
    const tier = (info && info.tier) || "lite";
    return {
      init() {
        if (tier === "off") return;
        bgSvg = scene.querySelector(".ms30-bg-svg");
        cards = Array.from(scene.querySelectorAll(".card"));
        if (!scene.querySelector(".ms-camera-rig")) {
          rig = document.createElement("div");
          rig.className = "ms-camera-rig";
          rig.style.cssText = "width:100%;height:100%;display:flex;flex-direction:column;justify-content:center;gap:36px;transform-origin:50% 45%;will-change:transform;";
          Array.from(scene.children).filter((ch) =>
            !ch.classList.contains("ms30-bg-svg") && !ch.classList.contains("ms-volumetric-rays") &&
            !ch.classList.contains("ms-live-spotlight") && !ch.classList.contains("ms-vfx-particles") &&
            !ch.classList.contains("ms-vfx-trails") && !ch.classList.contains("ms-trans-lightleak")
          ).forEach((el) => rig.appendChild(el));
          scene.appendChild(rig);
        } else rig = scene.querySelector(".ms-camera-rig");
      },
      seek(t) {
        if (!rig) return;
        if (t <= 0.01) {
          rig.style.transform = "translate3d(0px, 0px, 0px) scale(1)";
          if (bgSvg) bgSvg.style.transform = "translate3d(0px, 0px, 0px) scale(1)";
          return;
        }
        const sp = springEval(Math.min(t, 2.5));
        const zoom = 1 + 0.038 * sp + Math.sin(t * 0.55) * 0.008;
        const panX = Math.sin(t * 0.45) * 10, panY = Math.cos(t * 0.38) * 8 - 6 * sp;
        rig.style.transform = `translate3d(${panX.toFixed(2)}px, ${panY.toFixed(2)}px, 0px) scale(${zoom.toFixed(4)})`;
        if (bgSvg) bgSvg.style.transform = `translate3d(${(-panX * 0.45).toFixed(2)}px, ${(-panY * 0.45).toFixed(2)}px, 0px) scale(1.04)`;
        if (tier === "full" && cards.length > 1) {
          cards.forEach((c) => { c.style.filter = c.classList.contains("is-dimmed") ? "blur(1.2px) saturate(0.85)" : ""; });
        }
      },
      dispose() { if (rig) rig.style.transform = ""; if (bgSvg) bgSvg.style.transform = ""; },
    };
  });
})();
