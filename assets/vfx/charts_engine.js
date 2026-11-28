(() => {
  if (!window.MSVFX) return;

  const clamp01 = (v) => Math.max(0, Math.min(1, v));
  const easeOutCubic = (x) => 1 - Math.pow(1 - x, 3);
  const SVG_NS = "http://www.w3.org/2000/svg";

  function elSvg(tag, attrs) {
    const el = document.createElementNS(SVG_NS, tag);
    for (const [k, v] of Object.entries(attrs || {})) el.setAttribute(k, String(v));
    return el;
  }

  function parseNums(raw) {
    return String(raw || "")
      .split(",")
      .map((s) => parseFloat(s.trim()))
      .filter((n) => Number.isFinite(n));
  }

  function buildBarChart(host, vals, labels, accent, accent2, ink) {
    const w = 640, h = 260, pad = 34;
    const maxV = Math.max(...vals, 1);
    const svg = elSvg("svg", { viewBox: `0 0 ${w} ${h}`, width: "100%", height: "100%", class: "ms-chart-svg" });
    const bars = [];
    const bw = Math.min(72, (w - pad * 2) / Math.max(vals.length, 1) - 18);
    const step = (w - pad * 2) / Math.max(vals.length, 1);

    vals.forEach((v, i) => {
      const targetH = ((v / maxV) * (h - pad * 2 - 26));
      const x = pad + i * step + (step - bw) / 2;
      const baseY = h - pad;
      const rect = elSvg("rect", {
        x: x.toFixed(1),
        y: baseY.toFixed(1),
        width: bw.toFixed(1),
        height: "0",
        rx: "10",
        fill: i === vals.length - 1 ? accent : accent2,
      });
      svg.appendChild(rect);
      if (labels[i]) {
        const tx = elSvg("text", {
          x: (x + bw / 2).toFixed(1),
          y: (h - 8).toFixed(1),
          "text-anchor": "middle",
          fill: ink,
          "font-size": "20",
          "font-weight": "700",
        });
        tx.textContent = labels[i];
        svg.appendChild(tx);
      }
      bars.push({ rect, baseY, targetH });
    });

    host.innerHTML = "";
    host.appendChild(svg);
    return (p) => {
      const k = easeOutCubic(clamp01(p));
      bars.forEach((b, idx) => {
        const localK = easeOutCubic(clamp01((k * 1.25) - idx * 0.08));
        const curH = Math.max(4, b.targetH * localK);
        b.rect.setAttribute("height", curH.toFixed(1));
        b.rect.setAttribute("y", (b.baseY - curH).toFixed(1));
      });
    };
  }

  function buildLineChart(host, vals, accent) {
    const w = 640, h = 240, pad = 28;
    const minV = Math.min(...vals), maxV = Math.max(...vals);
    const span = Math.max(maxV - minV, 1);
    const pts = vals.map((v, i) => {
      const x = pad + (i / Math.max(vals.length - 1, 1)) * (w - pad * 2);
      const y = h - pad - ((v - minV) / span) * (h - pad * 2);
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    });

    const svg = elSvg("svg", { viewBox: `0 0 ${w} ${h}`, width: "100%", height: "100%", class: "ms-chart-svg" });
    const poly = elSvg("polyline", {
      points: pts.join(" "),
      fill: "none",
      stroke: accent,
      "stroke-width": "8",
      "stroke-linecap": "round",
      "stroke-linejoin": "round",
    });
    svg.appendChild(poly);
    host.innerHTML = "";
    host.appendChild(svg);
    const totalLen = 1400;
    poly.setAttribute("stroke-dasharray", String(totalLen));
    return (p) => {
      const k = easeOutCubic(clamp01(p));
      poly.setAttribute("stroke-dashoffset", (totalLen * (1 - k)).toFixed(1));
    };
  }

  function buildDonutChart(host, vals, accent, accent2, ink) {
    const pct = Math.max(0, Math.min(100, vals[0] || 75));
    const r = 82, circ = 2 * Math.PI * r;
    const svg = elSvg("svg", { viewBox: "0 0 220 220", width: "100%", height: "100%", class: "ms-chart-svg" });
    svg.appendChild(elSvg("circle", { cx: "110", cy: "110", r: String(r), fill: "none", stroke: accent2, "stroke-opacity": "0.22", "stroke-width": "22" }));
    const fg = elSvg("circle", {
      cx: "110", cy: "110", r: String(r), fill: "none", stroke: accent, "stroke-width": "22",
      "stroke-linecap": "round", transform: "rotate(-90 110 110)",
      "stroke-dasharray": circ.toFixed(1), "stroke-dashoffset": circ.toFixed(1),
    });
    const label = elSvg("text", { x: "110", y: "120", "text-anchor": "middle", fill: ink, "font-size": "38", "font-weight": "900" });
    label.textContent = "0%";
    svg.appendChild(fg);
    svg.appendChild(label);
    host.innerHTML = "";
    host.appendChild(svg);
    return (p) => {
      const k = easeOutCubic(clamp01(p));
      const cur = pct * k;
      fg.setAttribute("stroke-dashoffset", (circ * (1 - cur / 100)).toFixed(1));
      label.textContent = Math.round(cur) + "%";
    };
  }

  window.MSVFX.register("charts", (scene) => {
    let chartUpdaters = [];
    let counters = [];

    return {
      init() {
        const cs = getComputedStyle(scene);
        const accent = cs.getPropertyValue("--ms-accent").trim() || "#FF5A36";
        const accent2 = cs.getPropertyValue("--ms-accent2").trim() || "#2563EB";
        const ink = cs.getPropertyValue("--ms-text").trim() || "#0F172A";

        chartUpdaters = [];
        scene.querySelectorAll("[data-chart]").forEach((host) => {
          const kind = (host.getAttribute("data-chart") || "bar").toLowerCase();
          const vals = parseNums(host.getAttribute("data-values"));
          const labels = String(host.getAttribute("data-labels") || "").split(",").map((s) => s.trim());
          const dur = parseFloat(host.getAttribute("data-chart-dur") || "1.4");
          if (!vals.length) return;
          let fn = null;
          if (kind === "line") fn = buildLineChart(host, vals, accent);
          else if (kind === "donut") fn = buildDonutChart(host, vals, accent, accent2, ink);
          else fn = buildBarChart(host, vals, labels, accent, accent2, ink);
          chartUpdaters.push({ fn, dur });
        });

        counters = Array.from(scene.querySelectorAll("[data-count-to]")).map((el) => ({
          el,
          target: parseFloat(el.getAttribute("data-count-to") || "0"),
          prefix: el.getAttribute("data-prefix") || "",
          suffix: el.getAttribute("data-suffix") || "",
          decimals: parseInt(el.getAttribute("data-decimals") || "0", 10) || 0,
          dur: parseFloat(el.getAttribute("data-count-dur") || "1.2"),
        }));
      },
      seek(t) {
        chartUpdaters.forEach((u) => {
          // Ensure Frame 0 shows subtle initial bar/curve rather than blank emptiness
          const p = t <= 0.01 ? 0.18 : clamp01(t / Math.max(0.2, u.dur));
          u.fn(p);
        });
        counters.forEach((c) => {
          const p = easeOutCubic(clamp01(t / Math.max(0.2, c.dur)));
          const val = c.target * p;
          const formatted = c.decimals > 0
            ? val.toFixed(c.decimals)
            : Math.round(val).toLocaleString("en-US");
          c.el.textContent = `${c.prefix}${formatted}${c.suffix}`;
        });
      },
      dispose() {
        chartUpdaters = [];
        counters = [];
      },
    };
  });
})();

window.__msChartForceSeek = (t) => {
  const val = Math.max(0, Number(t) || 0);
  document.querySelectorAll("[data-count-to]").forEach((el) => {
    const target = parseFloat(el.getAttribute("data-count-to") || "0");
    const prefix = el.getAttribute("data-prefix") || "";
    const suffix = el.getAttribute("data-suffix") || "";
    const decimals = parseInt(el.getAttribute("data-decimals") || "0", 10) || 0;
    const dur = parseFloat(el.getAttribute("data-count-dur") || "1.2") || 1.2;
    const p = val <= 0.02 ? 0.25 : Math.min(1, val / dur);
    const eased = 1 - Math.pow(1 - p, 3);
    const cur = target * eased;
    const txt = decimals > 0 ? cur.toFixed(decimals) : Math.round(cur).toLocaleString("en-US");
    el.textContent = `${prefix}${txt}${suffix}`;
  });
};
