(() => {
  if (!window.MSVFX) return;
  const NUM_RE = /^[\$\€\£\¥]?\d[\d,\.%]*[\+\%kKmMbB]?$/;
  function wrapWords(el) {
    if (!el || el.dataset.msWordsReady === "1") return Array.from(el.querySelectorAll(".ms-word"));
    const parts = String(el.textContent || "").split(/(\s+)/);
    const spans = [];
    el.innerHTML = "";
    parts.forEach((part) => {
      if (!part) return;
      if (/^\s+$/.test(part)) el.appendChild(document.createTextNode(part));
      else {
        const sp = document.createElement("span");
        sp.className = "ms-word" + (NUM_RE.test(part.trim()) ? " is-num-highlight" : "");
        sp.textContent = part;
        el.appendChild(sp);
        spans.push(sp);
      }
    });
    el.dataset.msWordsReady = "1";
    return spans;
  }
  window.MSVFX.register("wordsync", (scene) => {
    let groups = [], sceneStart = null;
    return {
      init() {
        groups = Array.from(scene.querySelectorAll("[data-say], .card-title, .card-desc"))
          .filter((el) => !el.querySelector(".card-title, .card-desc"))
          .map((el, idx) => {
            const words = wrapWords(el);
            return words.length ? {
              words,
              startHint: parseFloat(el.getAttribute("data-start") || String(idx * 1.4)),
              durHint: parseFloat(el.getAttribute("data-dur") || String(Math.max(1.2, words.length * 0.28))),
            } : null;
          }).filter(Boolean);
      },
      seek(t) {
        if (!groups.length) return;
        if (sceneStart === null || t < sceneStart) sceneStart = t;
        const localT = Math.max(0, t - sceneStart);
        groups.forEach((g) => {
          const n = g.words.length;
          if (localT <= 0.02) {
            g.words.forEach((w, i) => { w.classList.toggle("is-active-word", i === 0); w.classList.add("is-spoken"); });
            return;
          }
          const rel = localT - g.startHint;
          if (rel < 0) {
            g.words.forEach((w) => { w.classList.remove("is-active-word"); w.classList.add("is-spoken"); });
            return;
          }
          const activeIdx = Math.min(n - 1, Math.floor(Math.min(0.999, rel / Math.max(0.25, g.durHint)) * n));
          g.words.forEach((w, i) => { w.classList.toggle("is-active-word", i === activeIdx); w.classList.toggle("is-spoken", i <= activeIdx); });
        });
      },
      dispose() { groups = []; },
    };
  });
})();
