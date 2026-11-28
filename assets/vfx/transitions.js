(() => {
  if (!window.MSVFX) return;

  const clamp01 = (v) => Math.max(0, Math.min(1, v));
  const easeOutCubic = (x) => 1 - Math.pow(1 - x, 3);

  window.MSVFX.register("transition", (scene, info) => {
    const mode = (scene.getAttribute("data-transition") || "none").toLowerCase();
    const transDur = parseFloat(scene.getAttribute("data-transition-dur") || "0.45");
    const sceneIdx = (info && info.sceneIndex) || 0;
    let leakEl = null;
    let sceneStart = null;

    return {
      init() {
        if (mode === "light-leak" && !scene.querySelector(".ms-trans-lightleak")) {
          leakEl = document.createElement("div");
          leakEl.className = "ms-trans-lightleak";
          scene.appendChild(leakEl);
        }
      },
      seek(t) {
        if (mode === "none" || mode === "off") return;
        // Protect Frame 0 of the opening scene (never blank or black)
        if (sceneIdx === 0 && t <= 0.02) {
          scene.style.clipPath = "none";
          scene.style.transform = "";
          if (leakEl) leakEl.style.opacity = "0";
          return;
        }
        if (sceneStart === null || t < sceneStart) sceneStart = t;
        const localT = Math.max(0, t - sceneStart);
        const p = easeOutCubic(clamp01(localT / Math.max(0.1, transDur)));

        if (p >= 0.999) {
          scene.style.clipPath = "none";
          scene.style.transform = "";
          if (leakEl) leakEl.style.opacity = "0";
          return;
        }

        switch (mode) {
          case "iris-reveal":
            scene.style.clipPath = `circle(${(p * 125).toFixed(1)}% at 50% 50%)`;
            break;
          case "split-curtain": {
            const inset = ((1 - p) * 50).toFixed(1);
            scene.style.clipPath = `inset(0 ${inset}% 0 ${inset}%)`;
            break;
          }
          case "liquid-wipe": {
            const topEdge = ((1 - p) * 100).toFixed(1);
            scene.style.clipPath = `inset(${topEdge}% 0 0 0 round ${((1 - p) * 90).toFixed(0)}px)`;
            break;
          }
          case "diagonal-slice": {
            const x1 = (p * 140).toFixed(1);
            const x2 = Math.max(0, p * 140 - 40).toFixed(1);
            scene.style.clipPath = `polygon(0 0, ${x1}% 0, ${x2}% 100%, 0 100%)`;
            break;
          }
          case "whip-pan":
            scene.style.transform = `translate3d(${((1 - p) * 180).toFixed(1)}px, 0, 0)`;
            break;
          case "zoom-through":
            scene.style.transform = `scale(${(1.14 - 0.14 * p).toFixed(4)})`;
            break;
          case "card-morph":
            scene.style.clipPath = `inset(${((1 - p) * 18).toFixed(1)}% ${((1 - p) * 12).toFixed(1)}% round ${((1 - p) * 48).toFixed(0)}px)`;
            break;
          case "light-leak":
            if (leakEl) leakEl.style.opacity = String((Math.sin(p * Math.PI) * 0.85).toFixed(3));
            break;
          default:
            scene.style.clipPath = "none";
        }
      },
      dispose() {
        scene.style.clipPath = "none";
        scene.style.transform = "";
        if (leakEl && leakEl.parentNode) leakEl.parentNode.removeChild(leakEl);
      },
    };
  });
})();
