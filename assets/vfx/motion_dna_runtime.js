(() => {
  if (!window.MSVFX) return;

  const clamp01 = (v) => Math.max(0, Math.min(1, v));

  window.MSVFX.register("motiondna", (scene) => {
    let cards = [];
    let entranceMode = "float-up";

    return {
      init() {
        cards = Array.from(scene.querySelectorAll(".card"));
        entranceMode = (scene.getAttribute("data-entrance") || "float-up").toLowerCase();
      },
      seek(t) {
        if (!cards.length) return;
        // Identify currently visible cards and apply Dynamic Focus Spotlight
        const visible = [];
        cards.forEach((c) => {
          const cs = getComputedStyle(c);
          const op = parseFloat(cs.opacity || "1");
          if (cs.display !== "none" && cs.visibility !== "hidden" && op > 0.15) {
            visible.push(c);
          }
        });

        const activeCard = visible.length ? visible[visible.length - 1] : null;
        cards.forEach((c) => {
          if (!activeCard || visible.length <= 1) {
            c.classList.remove("is-dimmed");
            c.classList.toggle("is-active-focus", c === activeCard);
          } else if (c === activeCard) {
            c.classList.remove("is-dimmed");
            c.classList.add("is-active-focus");
          } else if (visible.includes(c)) {
            c.classList.add("is-dimmed");
            c.classList.remove("is-active-focus");
          } else {
            c.classList.remove("is-dimmed", "is-active-focus");
          }
        });

        // Subtle deterministic Motion DNA accent settle without overriding main transform
        if (window.__ms30MotionDNA && activeCard) {
          const pulse = window.__ms30MotionDNA.entranceCurve(entranceMode, clamp01((t % 1.2) / 1.2));
          activeCard.style.setProperty("--dna-settle", pulse.toFixed(4));
        }
      },
      dispose() {
        cards.forEach((c) => c.classList.remove("is-dimmed", "is-active-focus"));
      },
    };
  });
})();
