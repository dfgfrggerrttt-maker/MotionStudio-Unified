(() => {
  if (window.__msLayoutGuardInstalled) return;
  window.__msLayoutGuardInstalled = true;

  function autoFitCard(card) {
    let tries = 0;
    while (tries < 6 && card.scrollHeight > card.clientHeight + 2 && card.clientHeight > 40) {
      tries++;
      const scale = 1 - tries * 0.06;
      card.querySelectorAll(".card-title, .card-desc, p, h2, h3").forEach((el) => {
        const cs = parseFloat(getComputedStyle(el).fontSize || "32");
        if (cs > 18) el.style.fontSize = Math.max(18, cs * 0.93).toFixed(1) + "px";
      });
      const padT = parseFloat(getComputedStyle(card).paddingTop || "20");
      if (padT > 10) {
        card.style.paddingTop = Math.max(10, padT * scale).toFixed(1) + "px";
        card.style.paddingBottom = Math.max(10, padT * scale).toFixed(1) + "px";
      }
    }
  }

  function enforceSafeZones() {
    const w = window.innerWidth || 1080;
    const h = window.innerHeight || 1920;
    const isPortrait = h > w;
    const minBottom = isPortrait ? 220 : 80;
    const minRight = isPortrait ? 120 : 64;

    document.querySelectorAll("section.scene").forEach((scene) => {
      const cs = getComputedStyle(scene);
      if (parseFloat(cs.paddingBottom || "0") < minBottom) {
        scene.style.paddingBottom = minBottom + "px";
      }
      if (parseFloat(cs.paddingRight || "0") < minRight) {
        scene.style.paddingRight = minRight + "px";
      }
      scene.querySelectorAll(".card").forEach(autoFitCard);
    });
  }

  window.runMotionLayoutGuard = enforceSafeZones;
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", enforceSafeZones);
  } else {
    enforceSafeZones();
  }
})();
