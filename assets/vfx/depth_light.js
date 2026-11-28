(() => {
  if (!window.MSVFX) return;

  window.MSVFX.register("depth", (scene) => {
    let cards = [];
    let rayEl = null;
    return {
      init() {
        cards = Array.from(scene.querySelectorAll(".card"));
        // Cap glass specular rim to at most 3 cards per scene (CPU budget rule)
        cards.slice(0, 3).forEach((c) => c.classList.add("ms-glass-3d"));
        if (!scene.querySelector(".ms-volumetric-rays")) {
          rayEl = document.createElement("div");
          rayEl.className = "ms-volumetric-rays";
          scene.insertBefore(rayEl, scene.firstChild);
        }
      },
      seek(t) {
        // Gentle deterministic light drift & specular sweep (zero RAF)
        const lx = 50 + Math.sin(t * 0.65) * 24;
        const ly = 20 + Math.cos(t * 0.45) * 10;
        scene.style.setProperty("--lx", lx.toFixed(1) + "%");
        scene.style.setProperty("--ly", ly.toFixed(1) + "%");

        const glint = -120 + ((t * 55) % 260);
        cards.forEach((c, idx) => {
          c.style.setProperty("--glint-x", (glint - idx * 25).toFixed(1) + "%");
        });
      },
      dispose() {
        if (rayEl && rayEl.parentNode) rayEl.parentNode.removeChild(rayEl);
      },
    };
  });

  window.MSVFX.register("light", (scene) => {
    let spot = null;
    return {
      init() {
        spot = document.createElement("div");
        spot.className = "ms-live-spotlight";
        scene.insertBefore(spot, scene.firstChild);
      },
      seek(t) {
        const lx = 50 + Math.cos(t * 0.7) * 26;
        const ly = 24 + Math.sin(t * 0.5) * 12;
        scene.style.setProperty("--lx", lx.toFixed(1) + "%");
        scene.style.setProperty("--ly", ly.toFixed(1) + "%");
      },
      dispose() {
        if (spot && spot.parentNode) spot.parentNode.removeChild(spot);
      },
    };
  });
})();
