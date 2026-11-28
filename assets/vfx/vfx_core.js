(() => {
  if (window.MSVFX) return;

  const registry = new Map();
  let activeInstances = [];

  function parseTier() {
    const meta = document.querySelector('meta[name="motion:vfx_tier"]');
    const bodyTier = document.body ? document.body.getAttribute("data-vfx-tier") : "";
    return (bodyTier || (meta && meta.content) || "lite").toLowerCase();
  }

  const MSVFX = {
    tier: "lite",
    register(name, factory) {
      registry.set(name, factory);
    },
    initAll() {
      this.tier = parseTier();
      if (this.tier === "off") return;
      this.disposeAll();
      document.querySelectorAll("section.scene").forEach((scene, sIdx) => {
        const raw = (scene.getAttribute("data-vfx") || "depth").trim();
        if (raw === "off" || raw === "none") return;
        const names = raw.split(/[,\s+]+/).map((s) => s.trim()).filter(Boolean);
        names.forEach((name) => {
          const factory = registry.get(name);
          if (!factory) return;
          try {
            const inst = factory(scene, { tier: this.tier, sceneIndex: sIdx });
            if (inst) {
              if (typeof inst.init === "function") inst.init();
              activeInstances.push({ scene, name, inst });
            }
          } catch (e) {
            console.warn("[MSVFX] init skipped:", name, e);
          }
        });
      });
    },
    seek(t, dur) {
      if (this.tier === "off") return;
      const safeT = Number.isFinite(t) ? t : 0;
      const safeDur = Number.isFinite(dur) && dur > 0 ? dur : 1;
      for (const item of activeInstances) {
        const st = window.getComputedStyle(item.scene);
        if (st.display === "none" || st.visibility === "hidden" || Number(st.opacity) === 0) continue;
        if (typeof item.inst.seek === "function") {
          item.inst.seek(safeT, safeDur);
        }
      }
      // Also update Brand Progress Bar if present
      const bar = document.getElementById("ms-brand-progress-fill");
      if (bar) {
        const pct = Math.max(0, Math.min(100, (safeT / safeDur) * 100));
        bar.style.width = pct.toFixed(2) + "%";
      }
    },
    disposeAll() {
      for (const item of activeInstances) {
        try {
          if (typeof item.inst.dispose === "function") item.inst.dispose();
        } catch (_) {}
      }
      activeInstances = [];
    },
  };

  window.MSVFX = MSVFX;

  // Non-destructive wrapper around window.__mSeek / window.setRenderTime / window.motionSeek
  function wrapSeekFn(fnName) {
    const orig = window[fnName];
    if (typeof orig !== "function" || orig.__msvfxWrapped) return;
    const wrapped = function (t, dur) {
      const res = orig.apply(this, arguments);
      MSVFX.seek(t, dur || window.__mDuration || 60);
      return res;
    };
    wrapped.__msvfxWrapped = true;
    window[fnName] = wrapped;
  }

  function boot() {
    MSVFX.initAll();
    wrapSeekFn("__mSeek");
    wrapSeekFn("setRenderTime");
    wrapSeekFn("motionSeek");
    MSVFX.seek(0, window.__mDuration || 60);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();
