import json
import sys
from pathlib import Path

TEMPLATE = r"""<!DOCTYPE html>
<html lang="en" dir="ltr">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>__TITLE__</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    width: 100vw; height: 100vh; overflow: hidden;
    background: #0b1120;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
    color: #f8fafc;
  }
  #simCanvas {
    position: fixed; inset: 0;
    width: 100vw; height: 100vh;
    z-index: 1; display: block;
  }
  section.scene {
    position: fixed; inset: 0;
    width: 100vw; height: 100vh;
    z-index: 10; pointer-events: none;
    background: transparent !important;
    display: flex; flex-direction: column;
    justify-content: flex-end; align-items: center;
    padding: 0 4vw 2.2vh 4vw;
  }
  section.scene[data-m-off="1"] { display: none !important; }
  .caption-stack {
    position: relative;
    width: 90vw; height: 12.2vh;
    display: flex; align-items: center; justify-content: center;
  }
  .beat-line {
    position: absolute;
    left: 50%; top: 50%;
    transform: translate(-50%, -50%);
    max-width: 82vw;
    padding: 1.45vh 2.6vw;
    border-radius: 1.5vh;
    background: rgba(11, 17, 32, 0.94);
    border: 2px solid rgba(56, 189, 248, 0.35);
    box-shadow: 0 12px 32px rgba(0, 0, 0, 0.58);
    font-size: 2.95vh;
    font-weight: 800;
    line-height: 1.28;
    text-align: center;
    color: #f8fafc;
    white-space: normal;
    word-wrap: break-word;
    opacity: 0;
    visibility: hidden;
  }
  .beat-line .hi { color: #38bdf8; }
  .beat-line .gold { color: #facc15; }
  .beat-line .red { color: #fb7185; }
  .beat-line .green { color: #4ade80; }
</style>
</head>
<body>
<canvas id="simCanvas"></canvas>
__SCENES_HTML__
<script>
(() => {
  const CFG = __DATA_JSON__;
  const SCENES = CFG.scenes || [];
  const canvas = document.getElementById('simCanvas');
  const ctx = canvas.getContext('2d');
  const W = 1920, H = 1080;

  function resize() {
    const w = window.innerWidth || 1920;
    const h = window.innerHeight || 1080;
    if (canvas.width !== w || canvas.height !== h) {
      canvas.width = w; canvas.height = h;
    }
  }
  resize();

  function mulberry32(seed) {
    let a = seed >>> 0;
    return () => {
      a |= 0; a = (a + 0x6D2B79F5) | 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  function easeOutCubic(x) {
    const c = Math.max(0, Math.min(1, x));
    return 1 - Math.pow(1 - c, 3);
  }

  const AX = 60, AY = 114, AW = 1230, AH = 770;
  const N = CFG.agentCount || 60;
  const START_CASH = CFG.startCash || 100;
  const BET = CFG.betAmount || 20;
  const TOTAL = N * START_CASH;

  function makeInitialAgents(rng) {
    const arr = [];
    const cols = 10, rows = Math.ceil(N / cols);
    for (let i = 0; i < N; i++) {
      const c = i % cols, r = Math.floor(i / cols);
      const gx = AX + 96 + c * ((AW - 192) / (cols - 1));
      const gy = AY + 82 + r * ((AH - 164) / Math.max(1, rows - 1));
      const ang = rng() * Math.PI * 2;
      const spd = 3.0 + rng() * 2.2;
      arr.push({
        id: i, x: gx, y: gy,
        vx: Math.cos(ang) * spd, vy: Math.sin(ang) * spd,
        cash: START_CASH
      });
    }
    return arr;
  }

  function takeSnap(agents, trades, sparks, taxPool) {
    const cash = new Float32Array(N);
    const pos = new Float32Array(N * 2);
    const vel = new Float32Array(N * 2);
    let broke = 0, maxCash = 0;
    const sorted = [];
    for (let i = 0; i < N; i++) {
      const a = agents[i];
      cash[i] = a.cash;
      pos[i * 2] = a.x; pos[i * 2 + 1] = a.y;
      vel[i * 2] = a.vx; vel[i * 2 + 1] = a.vy;
      if (a.cash < 1.0) broke++;
      if (a.cash > maxCash) maxCash = a.cash;
      sorted.push({ id: i, c: a.cash });
    }
    sorted.sort((a, b) => b.c - a.c);
    const topK = Math.max(1, Math.round(N * 0.1));
    let topSum = 0;
    for (let i = 0; i < topK; i++) topSum += sorted[i].c;
    return {
      trades, broke, maxCash, taxPool: taxPool || 0,
      top10Pct: (topSum / TOTAL) * 100,
      topIds: [sorted[0].id, sorted[1].id, sorted[2].id],
      cash, pos, vel, sparks
    };
  }

  function runSim(opts) {
    const rng = mulberry32(opts.seed);
    const agents = makeInitialAgents(rng);
    const snaps = [takeSnap(agents, 0, [], 0)];
    let totalTrades = 0;
    const ticks = opts.ticks || 200;

    for (let tick = 1; tick <= ticks; tick++) {
      const compOn = opts.compAfter != null ? (tick > opts.compAfter) : !!opts.compound;
      const spdMul = compOn ? 1.45 : (tick <= 60 ? 1.15 : 1.65);

      for (let i = 0; i < N; i++) {
        const a = agents[i];
        const rad = 13 + Math.sqrt(Math.max(a.cash, 0)) * 1.08;
        const slow = a.cash < 1.0 ? 0.18 : 1.0;
        a.x += a.vx * spdMul * slow;
        a.y += a.vy * spdMul * slow;
        if (a.x < AX + rad + 12) { a.x = AX + rad + 12; a.vx = Math.abs(a.vx); }
        if (a.x > AX + AW - rad - 12) { a.x = AX + AW - rad - 12; a.vx = -Math.abs(a.vx); }
        if (a.y < AY + rad + 12) { a.y = AY + rad + 12; a.vy = Math.abs(a.vy); }
        if (a.y > AY + AH - rad - 12) { a.y = AY + AH - rad - 12; a.vy = -Math.abs(a.vy); }
      }

      const active = [];
      for (let i = 0; i < N; i++) if (agents[i].cash >= BET) active.push(i);
      const sparks = [];
      const perTick = opts.tradesPerTick
        ? opts.tradesPerTick(tick)
        : (compOn ? 8 : (tick <= 60 ? 3 : 10));

      for (let k = 0; k < perTick && active.length >= 2; k++) {
        const i1 = active[Math.floor(rng() * active.length)];
        const i2 = active[Math.floor(rng() * active.length)];
        if (i1 === i2) continue;
        const a = agents[i1], b = agents[i2];
        if (a.cash < BET || b.cash < BET) continue;
        let winA = rng() < 0.5;
        let amt = BET;
        if (compOn) {
          const edge = opts.compEdge != null ? opts.compEdge : 0.21;
          const pA = 0.5 + ((a.cash - b.cash) / Math.max(a.cash + b.cash, 1)) * edge;
          winA = rng() < Math.max(0.22, Math.min(0.78, pA));
          amt = Math.min(a.cash, b.cash, Math.max(BET, Math.round(Math.min(a.cash, b.cash) * 0.28)));
        }
        if (winA) { a.cash += amt; b.cash -= amt; }
        else { b.cash += amt; a.cash -= amt; }
        totalTrades++;
        if (sparks.length < 3) {
          sparks.push({ x1: winA ? b.x : a.x, y1: winA ? b.y : a.y, x2: winA ? a.x : b.x, y2: winA ? a.y : b.y });
        }
      }

      // Compounding Matthew effect (strictly zero-sum)
      if (compOn) {
        const feeRate = opts.compFee != null ? opts.compFee : 0.016;
        const expPow = opts.compExp != null ? opts.compExp : 1.58;
        let pool = 0;
        for (let i = 0; i < N; i++) {
          if (agents[i].cash > 2) {
            const fee = agents[i].cash * feeRate;
            agents[i].cash -= fee;
            pool += fee;
          }
        }
        let wsum = 0;
        const ws = new Float32Array(N);
        for (let i = 0; i < N; i++) {
          ws[i] = Math.pow(Math.max(agents[i].cash, 0), expPow);
          wsum += ws[i];
        }
        if (wsum > 0) {
          for (let i = 0; i < N; i++) agents[i].cash += pool * (ws[i] / wsum);
        }
      }

      // Tax Policies
      let taxCollected = 0;
      if (opts.tax === 'flat' && tick % 5 === 0) {
        for (let i = 0; i < N; i++) {
          const t = agents[i].cash * 0.15;
          agents[i].cash -= t;
          taxCollected += t;
        }
        const ubi = taxCollected / N;
        for (let i = 0; i < N; i++) agents[i].cash += ubi;
      } else if ((opts.tax === 'progressive' || opts.tax === 'loophole') && tick % 4 === 0) {
        const ranked = agents.map((a, idx) => ({ idx, c: a.cash })).sort((a, b) => b.c - a.c);
        const shielded = new Set(opts.tax === 'loophole' ? [ranked[0].idx, ranked[1].idx, ranked[2].idx] : []);
        for (let i = 0; i < N; i++) {
          const c = agents[i].cash;
          let t = 0;
          if (c > 100 && c <= 165) {
            t = (c - 100) * 0.05;
          } else if (c > 165) {
            t = 65 * 0.05 + (c - 165) * 0.35;
          }
          if (shielded.has(i)) t *= 0.30; // 70% shielded offshore
          agents[i].cash -= t;
          taxCollected += t;
        }
        const ubi = taxCollected / N;
        for (let i = 0; i < N; i++) agents[i].cash += ubi;
      }

      snaps.push(takeSnap(agents, totalTrades, sparks, taxCollected));
    }
    return snaps;
  }

  // Pre-compute all 4 deterministic experiments
  // 1) Main story: 0..60 fair_early | 60..210 fair_wall | 210..360 compound_on + boom
  const SIM_MAIN = runSim({
    seed: CFG.seed || 20261101,
    ticks: 360,
    compAfter: 210,
    compFee: 0.0065,
    compExp: 1.42,
    compEdge: 0.13,
    tradesPerTick: (tk) => tk <= 60 ? 3 : (tk <= 210 ? 11 : 9)
  });

  // 2) Experiment 1: 15% Flat Tax + Compounding
  const SIM_FLAT = runSim({
    seed: (CFG.seed || 20261101) + 101,
    ticks: 220,
    compound: true,
    compFee: 0.044,
    compExp: 1.72,
    compEdge: 0.25,
    tax: 'flat'
  });

  // 3) Experiment 2: Clean Progressive Tax (0% / 5% / 35%) + UBI
  const SIM_PROG = runSim({
    seed: (CFG.seed || 20261101) + 202,
    ticks: 220,
    compound: true,
    compFee: 0.020,
    compExp: 1.48,
    compEdge: 0.16,
    tax: 'progressive'
  });

  // 4) Experiment 3: Progressive Tax + Top-3 Offshore Loopholes (70% shielded)
  const SIM_LOOP = runSim({
    seed: (CFG.seed || 20261101) + 303,
    ticks: 240,
    compound: true,
    compFee: 0.046,
    compExp: 1.80,
    compEdge: 0.24,
    tax: 'loophole'
  });

  // Expose summary stats for automated audit verification
  window.__EP01_STATS = {
    fair_wall: {
      top10: +SIM_MAIN[210].top10Pct.toFixed(1),
      broke: SIM_MAIN[210].broke,
      max: Math.round(SIM_MAIN[210].maxCash),
      trades: SIM_MAIN[210].trades
    },
    compound_mid: { top10: +SIM_MAIN[275].top10Pct.toFixed(1) },
    compound: {
      top10: +SIM_MAIN[360].top10Pct.toFixed(1),
      broke: SIM_MAIN[360].broke,
      max: Math.round(SIM_MAIN[360].maxCash)
    },
    flat: {
      top10: +SIM_FLAT[220].top10Pct.toFixed(1),
      broke: SIM_FLAT[220].broke,
      max: Math.round(SIM_FLAT[220].maxCash)
    },
    progressive: {
      top10: +SIM_PROG[220].top10Pct.toFixed(1),
      broke: SIM_PROG[220].broke,
      max: Math.round(SIM_PROG[220].maxCash)
    },
    loophole: {
      top10: +SIM_LOOP[240].top10Pct.toFixed(1),
      broke: SIM_LOOP[240].broke,
      max: Math.round(SIM_LOOP[240].maxCash)
    }
  };

  function rrect(x, y, w, h, r) {
    const rad = Math.min(r, w / 2, h / 2);
    ctx.beginPath();
    ctx.moveTo(x + rad, y); ctx.lineTo(x + w - rad, y);
    ctx.quadraticCurveTo(x + w, y, x + w, y + rad);
    ctx.lineTo(x + w, y + h - rad);
    ctx.quadraticCurveTo(x + w, y + h, x + w - rad, y + h);
    ctx.lineTo(x + rad, y + h);
    ctx.quadraticCurveTo(x, y + h, x, y + h - rad);
    ctx.lineTo(x, y + rad);
    ctx.quadraticCurveTo(x, y, x + rad, y);
    ctx.closePath();
  }

  function drawCrown(cx, cy, s) {
    ctx.save();
    ctx.translate(cx, cy);
    ctx.fillStyle = '#facc15'; ctx.strokeStyle = '#713f12'; ctx.lineWidth = 2.5;
    ctx.beginPath();
    ctx.moveTo(-s, 0); ctx.lineTo(-s * 0.85, -s * 0.95); ctx.lineTo(-s * 0.3, -s * 0.4);
    ctx.lineTo(0, -s * 1.18); ctx.lineTo(s * 0.3, -s * 0.4); ctx.lineTo(s * 0.85, -s * 0.95);
    ctx.lineTo(s, 0); ctx.closePath();
    ctx.fill(); ctx.stroke();
    ctx.restore();
  }

  function drawBlobBody(x, y, r, cash, opts = {}) {
    if (r < 2) return;
    const broke = cash < 1.0;
    const isTop = !!opts.isTop;
    const fill = opts.fill || (broke ? '#334155' : (isTop ? '#facc15' : (cash >= 180 ? '#f59e0b' : (cash < 65 ? '#fb7185' : '#22c55e'))));
    const stroke = opts.stroke || (broke ? '#64748b' : (isTop ? '#fef08a' : (cash >= 180 ? '#fde68a' : (cash < 65 ? '#fda4af' : '#86efac'))));

    if (opts.shield) {
      ctx.save();
      ctx.strokeStyle = '#fb7185';
      ctx.lineWidth = 4;
      ctx.setLineDash([10, 6]);
      ctx.beginPath();
      ctx.arc(x, y, r + 13 + Math.sin((opts.time || 0) * 6) * 3, 0, Math.PI * 2);
      ctx.stroke();
      ctx.fillStyle = 'rgba(251, 113, 133, 0.14)';
      ctx.fill();
      ctx.restore();
    } else if (isTop || opts.glow) {
      ctx.beginPath();
      ctx.arc(x, y, r + 11, 0, Math.PI * 2);
      ctx.fillStyle = opts.glow || 'rgba(250, 204, 21, 0.22)';
      ctx.fill();
    }

    ctx.beginPath();
    ctx.ellipse(x, y + r * 0.96, r * 0.70, r * 0.16, 0, 0, Math.PI * 2);
    ctx.fillStyle = 'rgba(0,0,0,0.32)';
    ctx.fill();

    ctx.beginPath();
    ctx.arc(x, y, r, 0, Math.PI * 2);
    ctx.fillStyle = fill; ctx.fill();
    ctx.lineWidth = Math.max(2.2, r * 0.055);
    ctx.strokeStyle = stroke; ctx.stroke();

    const ex = r * 0.30, ey = y - r * 0.10;
    const lx = (opts.lookX || 0) * r * 0.10;
    if (broke) {
      ctx.strokeStyle = '#94a3b8'; ctx.lineWidth = Math.max(2.2, r * 0.09);
      const sz = r * 0.16;
      [-ex, ex].forEach(ox => {
        ctx.beginPath();
        ctx.moveTo(x + ox - sz, ey - sz); ctx.lineTo(x + ox + sz, ey + sz);
        ctx.moveTo(x + ox + sz, ey - sz); ctx.lineTo(x + ox - sz, ey + sz);
        ctx.stroke();
      });
    } else {
      const er = Math.max(2.5, r * 0.14);
      [-ex, ex].forEach(ox => {
        ctx.beginPath();
        ctx.arc(x + ox + lx, ey, er, 0, Math.PI * 2);
        ctx.fillStyle = '#0f172a'; ctx.fill();
        ctx.beginPath();
        ctx.arc(x + ox + lx - er * 0.3, ey - er * 0.3, er * 0.35, 0, Math.PI * 2);
        ctx.fillStyle = '#ffffff'; ctx.fill();
      });
      if (r >= 52) {
        ctx.strokeStyle = '#0f172a'; ctx.lineWidth = 4.5; ctx.lineCap = 'round';
        ctx.beginPath();
        if (opts.mood === 'sad') {
          ctx.arc(x + lx, y + r * 0.36, r * 0.18, Math.PI * 1.15, Math.PI * 1.85);
        } else if (opts.mood === 'happy') {
          ctx.arc(x + lx, y + r * 0.14, r * 0.22, Math.PI * 0.12, Math.PI * 0.88);
        } else {
          ctx.arc(x + lx, y + r * 0.16, r * 0.16, Math.PI * 0.18, Math.PI * 0.82);
        }
        ctx.stroke();
      }
    }

    if (opts.priceTag) {
      const tw = 176, th = 58;
      rrect(x - tw / 2, y - r - th - 22, tw, th, 16);
      ctx.fillStyle = '#1e293b'; ctx.fill();
      ctx.strokeStyle = opts.tagColor || '#4ade80'; ctx.lineWidth = 3; ctx.stroke();
      ctx.font = '900 34px sans-serif';
      ctx.fillStyle = opts.tagColor || '#4ade80'; ctx.textAlign = 'center';
      ctx.fillText(opts.priceTag, x, y - r - th + 19);
    }
  }

  // Dedicated top-layer pass so crowns & dollar badges NEVER get covered by other dots
  function drawTopBadgeOverlay(x, y, r, cash, hasShield) {
    drawCrown(x, y - r - 6, Math.min(24, r * 0.50));
    const txt = '$' + Math.round(cash).toLocaleString('en-US');
    ctx.font = '900 20px sans-serif';
    const tw = Math.max(76, ctx.measureText(txt).width + 22);
    const bx = Math.max(AX + 8, Math.min(AX + AW - tw - 8, x - tw / 2));
    const by = Math.min(AY + AH - 36, y + r + 8);
    rrect(bx, by, tw, 30, 8);
    ctx.fillStyle = 'rgba(11, 17, 32, 0.92)'; ctx.fill();
    ctx.strokeStyle = hasShield ? '#fb7185' : '#facc15'; ctx.lineWidth = 2; ctx.stroke();
    ctx.fillStyle = hasShield ? '#fda4af' : '#fef08a';
    ctx.textAlign = 'center';
    ctx.fillText(txt, bx + tw / 2, by + 22);
  }

  function drawHeader(sc, scIdx, p) {
    ctx.fillStyle = '#0b1120';
    ctx.fillRect(0, 0, W, H);
    ctx.fillStyle = 'rgba(148, 163, 184, 0.09)';
    for (let x = 36; x < W; x += 52) {
      for (let y = 36; y < H; y += 52) ctx.fillRect(x, y, 2.2, 2.2);
    }

    // Subtle global episode progress bar at top edge
    const globalP = (scIdx + p) / Math.max(1, SCENES.length);
    ctx.fillStyle = 'rgba(30, 41, 59, 0.8)';
    ctx.fillRect(0, 0, W, 6);
    ctx.fillStyle = sc.accent || '#38bdf8';
    ctx.fillRect(0, 0, W * globalP, 6);

    // Left Chapter Pill
    ctx.font = '800 23px sans-serif';
    const bw = Math.max(460, ctx.measureText(sc.badge).width + 92);
    rrect(60, 26, bw, 60, 16);
    ctx.fillStyle = 'rgba(15, 23, 42, 0.94)'; ctx.fill();
    ctx.strokeStyle = sc.accent; ctx.lineWidth = 2.5; ctx.stroke();
    ctx.beginPath(); ctx.arc(94, 56, 8.5, 0, Math.PI * 2); ctx.fillStyle = sc.accent; ctx.fill();
    ctx.fillStyle = '#f8fafc'; ctx.textAlign = 'left';
    ctx.fillText(sc.badge, 116, 64);

    // Right Brand Watermark Pill
    rrect(1640, 26, 220, 60, 16);
    ctx.fillStyle = 'rgba(15, 23, 42, 0.88)'; ctx.fill();
    ctx.strokeStyle = 'rgba(148, 163, 184, 0.22)'; ctx.lineWidth = 2; ctx.stroke();
    ctx.font = '900 24px sans-serif'; ctx.fillStyle = '#facc15'; ctx.textAlign = 'center';
    ctx.fillText('SIMLOGIC', 1750, 64);
  }

  function drawArenaAndPanel(sim, tStart, tEnd, p, t, opts) {
    const tickF = tStart + p * (tEnd - tStart);
    const maxIdx = sim.length - 1;
    const i0 = Math.max(0, Math.min(maxIdx, Math.floor(tickF)));
    const i1 = Math.max(0, Math.min(maxIdx, i0 + 1));
    const fr = tickF - i0;
    const s0 = sim[i0], s1 = sim[i1];

    // Arena Box
    rrect(AX, AY, AW, AH, 26);
    ctx.fillStyle = '#111827'; ctx.fill();
    ctx.strokeStyle = opts.arenaBorder || 'rgba(56, 189, 248, 0.35)';
    ctx.lineWidth = 3.5; ctx.stroke();

    // Arena top label + trade counter
    const curTrades = Math.round(s0.trades + (s1.trades - s0.trades) * fr);
    ctx.font = '800 18px sans-serif'; ctx.fillStyle = 'rgba(148,163,184,0.65)'; ctx.textAlign = 'left';
    ctx.fillText(opts.arenaTitle || 'SIMULATION ARENA • 60 PLAYERS • $6,000 FIXED', AX + 26, AY + 34);
    ctx.textAlign = 'right'; ctx.fillStyle = '#38bdf8';
    ctx.fillText('TRADES: ' + curTrades.toLocaleString('en-US'), AX + AW - 26, AY + 34);

    // Sparks
    if (opts.showSparks !== false && s1.sparks) {
      s1.sparks.forEach(sp => {
        ctx.strokeStyle = opts.sparkColor || 'rgba(56,189,248,0.52)';
        ctx.lineWidth = 3;
        ctx.beginPath(); ctx.moveTo(sp.x1, sp.y1); ctx.lineTo(sp.x2, sp.y2); ctx.stroke();
        const cx = sp.x1 + (sp.x2 - sp.x1) * fr;
        const cy = sp.y1 + (sp.y2 - sp.y1) * fr;
        ctx.beginPath(); ctx.arc(cx, cy, 7.5, 0, Math.PI * 2); ctx.fillStyle = '#facc15'; ctx.fill();
      });
    }

    // Draw agents sorted by wealth
    const order = [];
    for (let i = 0; i < N; i++) {
      order.push({ i, c: s0.cash[i] + (s1.cash[i] - s0.cash[i]) * fr });
    }
    order.sort((a, b) => a.c - b.c);
    const topSet = new Set(opts.showCrowns ? s1.topIds : []);
    const topRenderList = [];

    for (const it of order) {
      const i = it.i;
      const x = s0.pos[i * 2] + (s1.pos[i * 2] - s0.pos[i * 2]) * fr;
      const y = s0.pos[i * 2 + 1] + (s1.pos[i * 2 + 1] - s0.pos[i * 2 + 1]) * fr;
      const r = 13 + Math.sqrt(Math.max(it.c, 0)) * 1.08;
      const isTop = topSet.has(i) && it.c > 135;
      const hasShield = !!opts.showShield && topSet.has(i);
      drawBlobBody(x, y, r, it.c, { isTop, shield: hasShield, time: t });
      if (isTop) topRenderList.push({ x, y, r, c: it.c, shield: hasShield });
    }

    // Second pass: crowns & dollar pills on top of ALL dots
    for (const tr of topRenderList) {
      drawTopBadgeOverlay(tr.x, tr.y, tr.r, tr.c, tr.shield);
    }

    // Optional policy overlay banner inside arena for setup scenes
    if (opts.setupOverlay) {
      const ov = opts.setupOverlay;
      const enter = easeOutCubic(Math.min(1, p * 3.0));
      ctx.save();
      ctx.globalAlpha = enter * 0.96;
      const ow = 760, oh = 360;
      const ox = AX + (AW - ow) / 2, oy = AY + (AH - oh) / 2;
      rrect(ox, oy, ow, oh, 28);
      ctx.fillStyle = 'rgba(11, 17, 32, 0.95)'; ctx.fill();
      ctx.strokeStyle = ov.color; ctx.lineWidth = 4; ctx.stroke();

      ctx.font = '900 22px sans-serif'; ctx.fillStyle = ov.color; ctx.textAlign = 'center';
      ctx.fillText(ov.kicker, ox + ow / 2, oy + 56);

      ctx.font = '900 44px sans-serif'; ctx.fillStyle = '#f8fafc';
      ctx.fillText(ov.title, ox + ow / 2, oy + 116);

      ov.lines.forEach((ln, li) => {
        const ly = oy + 166 + li * 58;
        rrect(ox + 44, ly - 32, ow - 88, 46, 12);
        ctx.fillStyle = '#1e293b'; ctx.fill();
        ctx.font = '800 25px sans-serif'; ctx.fillStyle = '#e2e8f0'; ctx.textAlign = 'center';
        ctx.fillText(ln, ox + ow / 2, ly);
      });
      ctx.restore();
    }

    // Right Telemetry Panel
    const RX = 1326, RW = 534;

    // 1. Policy Switch Card
    rrect(RX, AY, RW, 134, 22);
    ctx.fillStyle = '#111827'; ctx.fill();
    ctx.strokeStyle = opts.switchOn ? opts.switchColor : 'rgba(148,163,184,0.28)';
    ctx.lineWidth = 3; ctx.stroke();

    ctx.font = '800 25px sans-serif'; ctx.fillStyle = opts.switchOn ? opts.switchColor : '#94a3b8';
    ctx.textAlign = 'left';
    ctx.fillText(opts.switchLabel || '+3% COMPOUNDING', RX + 28, AY + 58);

    ctx.font = '700 18px sans-serif'; ctx.fillStyle = '#94a3b8';
    ctx.fillText(opts.switchSub || 'REAL-WORLD RULE', RX + 28, AY + 94);

    const swP = opts.switchAnim ? easeOutCubic(Math.min(1, p * 4.0)) : (opts.switchOn ? 1 : 0);
    const sx = RX + RW - 144, sy = AY + 40;
    rrect(sx, sy, 116, 52, 26);
    ctx.fillStyle = swP > 0.5 ? opts.switchColor : '#334155'; ctx.fill();
    ctx.beginPath();
    ctx.arc(sx + 26 + swP * 64, sy + 26, 20, 0, Math.PI * 2);
    ctx.fillStyle = '#ffffff'; ctx.fill();

    // 2. Giant Top 10% Gauge + Live Trend Sparkline
    const top10 = s0.top10Pct + (s1.top10Pct - s0.top10Pct) * fr;
    const GY = AY + 158;
    rrect(RX, GY, RW, 342, 22);
    ctx.fillStyle = '#111827'; ctx.fill();
    ctx.strokeStyle = 'rgba(148,163,184,0.25)'; ctx.lineWidth = 2.5; ctx.stroke();

    ctx.font = '800 22px sans-serif'; ctx.fillStyle = '#94a3b8'; ctx.textAlign = 'left';
    ctx.fillText('TOP 10% OWN', RX + 28, GY + 46);

    const barCol = top10 >= 65 ? '#fb7185' : (top10 >= 40 ? '#facc15' : '#4ade80');
    ctx.font = '900 94px sans-serif'; ctx.fillStyle = barCol; ctx.textAlign = 'left';
    ctx.fillText(Math.round(top10) + '%', RX + 28, GY + 150);

    // Progress bar
    rrect(RX + 28, GY + 178, RW - 56, 34, 12);
    ctx.fillStyle = '#1e293b'; ctx.fill();
    rrect(RX + 28, GY + 178, Math.max(20, ((RW - 56) * Math.min(100, top10)) / 100), 34, 12);
    ctx.fillStyle = barCol; ctx.fill();

    // Mini Live Trend Sparkline (0..i1)
    const spX = RX + 28, spY = GY + 232, spW = RW - 56, spH = 88;
    rrect(spX, spY, spW, spH, 12);
    ctx.fillStyle = '#0f172a'; ctx.fill();
    ctx.beginPath();
    const plotEnd = Math.max(1, i1);
    const plotSpan = Math.max(1, opts.sparkMaxTick || maxIdx);
    for (let k = 0; k <= plotEnd; k += 2) {
      const px = spX + 10 + (k / plotSpan) * (spW - 20);
      const py = spY + spH - 10 - (Math.min(100, sim[k].top10Pct) / 100) * (spH - 20);
      if (k === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
    }
    const lx = spX + 10 + (tickF / plotSpan) * (spW - 20);
    const ly = spY + spH - 10 - (Math.min(100, top10) / 100) * (spH - 20);
    ctx.lineTo(lx, ly);
    ctx.strokeStyle = barCol; ctx.lineWidth = 3.5; ctx.stroke();
    ctx.beginPath(); ctx.arc(lx, ly, 5.5, 0, Math.PI * 2); ctx.fillStyle = '#ffffff'; ctx.fill();

    // 3. Bottom Two Metric Cards
    const BY = GY + 366;
    const broke = Math.round(s0.broke + (s1.broke - s0.broke) * fr);
    const maxC = Math.round(s0.maxCash + (s1.maxCash - s0.maxCash) * fr);

    rrect(RX, BY, 255, 246, 22);
    ctx.fillStyle = '#111827'; ctx.fill();
    ctx.strokeStyle = broke > 5 ? 'rgba(251,113,133,0.45)' : 'rgba(74,222,128,0.40)';
    ctx.lineWidth = 2.5; ctx.stroke();
    ctx.font = '800 20px sans-serif'; ctx.fillStyle = broke > 5 ? '#fb7185' : '#4ade80';
    ctx.textAlign = 'center';
    ctx.fillText('LOCKED OUT ($0)', RX + 127, BY + 50);
    ctx.font = '900 80px sans-serif'; ctx.fillStyle = '#f8fafc';
    ctx.fillText(String(broke), RX + 127, BY + 162);
    ctx.font = '700 19px sans-serif'; ctx.fillStyle = '#94a3b8';
    ctx.fillText('of ' + N + ' players', RX + 127, BY + 210);

    rrect(RX + 279, BY, 255, 246, 22);
    ctx.fillStyle = '#111827'; ctx.fill();
    ctx.strokeStyle = 'rgba(250,204,21,0.40)'; ctx.lineWidth = 2.5; ctx.stroke();
    ctx.font = '800 20px sans-serif'; ctx.fillStyle = '#facc15'; ctx.textAlign = 'center';
    ctx.fillText('RICHEST PLAYER', RX + 279 + 127, BY + 50);
    ctx.font = '900 60px sans-serif'; ctx.fillStyle = '#facc15';
    ctx.fillText('$' + maxC.toLocaleString('en-US'), RX + 279 + 127, BY + 158);
    ctx.font = '700 19px sans-serif'; ctx.fillStyle = '#94a3b8';
    ctx.fillText('started at $' + START_CASH, RX + 279 + 127, BY + 210);
  }

  function syncCaptions(t, beatTimes) {
    const activeEl = window.__mActiveEl;
    if (!activeEl) return;
    const beats = [...activeEl.querySelectorAll('.beat-line[data-say]')];
    if (!beats.length || beatTimes.length !== beats.length) return;
    let cur = 0;
    for (let i = 0; i < beatTimes.length; i++) {
      if (t >= beatTimes[i] - 0.05) cur = i;
    }
    beats.forEach((el, idx) => {
      const on = idx === cur;
      el.style.opacity = on ? '1' : '0';
      el.style.visibility = on ? 'visible' : 'hidden';
      el.style.transform = on ? 'translate(-50%, -50%) scale(1)' : 'translate(-50%, -44%) scale(0.97)';
    });
  }

  window.__simSeek = (t, scIdx, dur, beatTimes) => {
    resize();
    syncCaptions(t, beatTimes || []);
    const sc = SCENES[scIdx] || SCENES[0];
    const p = Math.max(0, Math.min(1, t / Math.max(dur, 0.1)));

    ctx.save();
    ctx.scale(canvas.width / W, canvas.height / H);
    drawHeader(sc, scIdx, p);

    if (sc.mode === 'solo') {
      const pop = easeOutCubic(Math.min(1, p * 4.5));
      const shift = p > 0.28 ? easeOutCubic(Math.min(1, (p - 0.28) * 3.5)) : 0;
      const cx = 960 - shift * 310;
      const bob = Math.sin(t * 3.2) * 9;

      drawBlobBody(cx, 505 + bob, 128 * pop, 100, {
        mood: 'happy', glow: 'rgba(74, 222, 128, 0.22)',
        priceTag: '$100', tagColor: '#4ade80'
      });
      ctx.font = '900 34px sans-serif'; ctx.fillStyle = '#e2e8f0'; ctx.textAlign = 'center';
      ctx.fillText('PLAYER #1 (OF 60)', cx, 692 + bob);

      if (p > 0.30) {
        const cp = Math.min(1, (p - 0.30) * 2.5);
        const cards = [
          { txt: '✓  Same Starting Cash ($100)', col: '#4ade80' },
          { txt: '✓  Same Skill & Equal Odds', col: '#38bdf8' },
          { txt: '✓  Zero Cheating Allowed', col: '#38bdf8' },
          { txt: p > 0.74 ? '✗  Intuition: Everyone Stays Equal' : '?  Prediction: Everyone Stays Equal', col: p > 0.74 ? '#fb7185' : '#facc15' }
        ];
        cards.forEach((c, idx) => {
          const ip = easeOutCubic(Math.max(0, Math.min(1, cp * 3.2 - idx * 0.55)));
          if (ip <= 0) return;
          ctx.save();
          ctx.globalAlpha = ip;
          const bx = 940 + (1 - ip) * 45, by = 235 + idx * 118;
          rrect(bx, by, 720, 92, 20);
          ctx.fillStyle = '#111827'; ctx.fill();
          ctx.strokeStyle = c.col; ctx.lineWidth = 3; ctx.stroke();
          ctx.font = '800 30px sans-serif'; ctx.fillStyle = '#f8fafc'; ctx.textAlign = 'left';
          ctx.fillText(c.txt, bx + 36, by + 56);
          ctx.restore();
        });
      }
    }

    else if (sc.mode === 'duel') {
      const resolved = p >= 0.48;
      const flyP = resolved ? Math.min(1, (p - 0.48) / 0.22) : 0;
      const settled = p >= 0.68;

      const leftCash = settled ? 120 : 100;
      const rightCash = settled ? 80 : 100;
      const leftR = settled ? 118 : 104;
      const rightR = settled ? 90 : 104;

      drawBlobBody(470, 520, leftR, leftCash, {
        lookX: 1, mood: settled ? 'happy' : 'neutral',
        fill: '#22c55e', stroke: '#86efac',
        glow: settled ? 'rgba(74, 222, 128, 0.30)' : null,
        priceTag: '$' + leftCash, tagColor: '#4ade80'
      });
      if (settled) drawCrown(470, 520 - leftR - 92, 28);

      drawBlobBody(1450, 520, rightR, rightCash, {
        lookX: -1, mood: settled ? 'sad' : 'neutral',
        fill: settled ? '#fb7185' : '#38bdf8', stroke: settled ? '#fda4af' : '#bae6fd',
        priceTag: '$' + rightCash, tagColor: settled ? '#fb7185' : '#38bdf8'
      });

      // Center spinning coin
      const coinY = resolved ? 285 : 350 - Math.abs(Math.sin(p * Math.PI * 6)) * 120;
      const spinScale = resolved ? 1 : Math.max(0.12, Math.abs(Math.cos(p * Math.PI * 12)));
      ctx.save();
      ctx.translate(960, coinY);
      ctx.scale(spinScale, 1);
      ctx.beginPath(); ctx.arc(0, 0, 76, 0, Math.PI * 2);
      ctx.fillStyle = '#facc15'; ctx.fill();
      ctx.lineWidth = 6; ctx.strokeStyle = '#fef08a'; ctx.stroke();
      ctx.font = '900 32px sans-serif'; ctx.fillStyle = '#713f12'; ctx.textAlign = 'center';
      ctx.fillText(resolved ? 'HEADS' : '50/50', 0, 12);
      ctx.restore();

      // Flying +$20 cash bill that cleanly vanishes upon arrival (BUG FIXED)
      if (resolved && flyP < 0.98) {
        const bx = 1330 + (590 - 1330) * easeOutCubic(flyP);
        const by = 510 - Math.sin(flyP * Math.PI) * 190;
        const alpha = flyP > 0.80 ? Math.max(0, 1 - (flyP - 0.80) / 0.18) : 1;
        const scBill = flyP > 0.80 ? 1 - (flyP - 0.80) * 1.4 : 1;
        ctx.save();
        ctx.globalAlpha = alpha;
        ctx.translate(bx, by);
        ctx.scale(Math.max(0.2, scBill), Math.max(0.2, scBill));
        ctx.rotate((1 - flyP) * 0.22);
        rrect(-76, -38, 152, 76, 14);
        ctx.fillStyle = '#16a34a'; ctx.fill();
        ctx.strokeStyle = '#bbf7d0'; ctx.lineWidth = 4; ctx.stroke();
        ctx.font = '900 38px sans-serif'; ctx.fillStyle = '#ffffff'; ctx.textAlign = 'center';
        ctx.fillText('+$20', 0, 14);
        ctx.restore();
      }

      // Clean Symmetry Broken card in center after arrival
      if (settled) {
        const sp = easeOutCubic(Math.min(1, (p - 0.68) * 4));
        ctx.save();
        ctx.globalAlpha = sp;
        rrect(755, 470, 410, 118, 22);
        ctx.fillStyle = '#111827'; ctx.fill();
        ctx.strokeStyle = '#38bdf8'; ctx.lineWidth = 3; ctx.stroke();
        ctx.font = '800 22px sans-serif'; ctx.fillStyle = '#94a3b8'; ctx.textAlign = 'center';
        ctx.fillText('AFTER 1 FAIR FLIP', 960, 514);
        ctx.font = '900 38px sans-serif'; ctx.fillStyle = '#f8fafc';
        ctx.fillText('$120   vs   $80', 960, 562);
        ctx.restore();
      }
    }

    else if (sc.mode === 'fair_early') {
      drawArenaAndPanel(SIM_MAIN, 0, 60, p, t, {
        arenaTitle: 'PHASE 1 • FAIR 50/50 COIN FLIPS ($20 BET)',
        switchLabel: '+3% COMPOUNDING', switchSub: 'TURNED OFF (PURE 50/50)',
        switchOn: false, switchColor: '#facc15', showCrowns: false, sparkMaxTick: 360
      });
    }

    else if (sc.mode === 'fair_wall') {
      drawArenaAndPanel(SIM_MAIN, 60, 210, p, t, {
        arenaTitle: 'PHASE 2 • THE ZERO-DOLLAR WALL (HARD $0 FLOOR)',
        arenaBorder: 'rgba(251,113,133,0.55)',
        switchLabel: '+3% COMPOUNDING', switchSub: 'STILL OFF (PURE CHANCE)',
        switchOn: false, switchColor: '#facc15', showCrowns: true, sparkMaxTick: 360
      });
    }

    else if (sc.mode === 'compound_on') {
      drawArenaAndPanel(SIM_MAIN, 210, 275, p, t, {
        arenaTitle: 'PHASE 3 • +3% COMPOUNDING ACTIVATED',
        arenaBorder: 'rgba(250,204,21,0.75)',
        sparkColor: 'rgba(250,204,21,0.60)',
        switchLabel: '+3% COMPOUNDING', switchSub: 'SURPLUS CASH EARNS RETURN',
        switchOn: true, switchAnim: true, switchColor: '#facc15', showCrowns: true, sparkMaxTick: 360
      });
    }

    else if (sc.mode === 'compound_boom') {
      drawArenaAndPanel(SIM_MAIN, 275, 360, p, t, {
        arenaTitle: 'PHASE 3 • EXPONENTIAL MATTHEW EFFECT',
        arenaBorder: 'rgba(250,204,21,0.85)',
        sparkColor: 'rgba(250,204,21,0.65)',
        switchLabel: '+3% COMPOUNDING', switchSub: 'ACTIVE (ZERO TAXES)',
        switchOn: true, switchColor: '#facc15', showCrowns: true, sparkMaxTick: 360
      });
    }

    else if (sc.mode === 'flat_setup') {
      drawArenaAndPanel(SIM_FLAT, 0, 15, p, t, {
        arenaTitle: 'EXPERIMENT 1 • RESET TO 60 × $100',
        arenaBorder: 'rgba(56,189,248,0.65)',
        switchLabel: '15% FLAT TAX', switchSub: 'EQUAL RATE + EQUAL SPLIT',
        switchOn: true, switchAnim: true, switchColor: '#38bdf8', showCrowns: false, sparkMaxTick: 220,
        setupOverlay: p > 0.22 ? {
          color: '#38bdf8', kicker: 'POLICY EXPERIMENT #1', title: '15% FLAT TAX + UBI',
          lines: [
            '1. Reset all 60 players back to $100',
            '2. Keep +3% Compounding turned ON',
            '3. Everyone pays 15% → split equally to all 60'
          ]
        } : null
      });
    }

    else if (sc.mode === 'flat_run') {
      drawArenaAndPanel(SIM_FLAT, 15, 220, p, t, {
        arenaTitle: 'EXPERIMENT 1 • 15% FLAT TAX RUNNING',
        arenaBorder: 'rgba(56,189,248,0.65)',
        sparkColor: 'rgba(56,189,248,0.55)',
        switchLabel: '15% FLAT TAX', switchSub: 'ON • SHARED UBI ACTIVE',
        switchOn: true, switchColor: '#38bdf8', showCrowns: true, sparkMaxTick: 220
      });
    }

    else if (sc.mode === 'prog_setup') {
      drawArenaAndPanel(SIM_PROG, 0, 15, p, t, {
        arenaTitle: 'EXPERIMENT 2 • RESET TO 60 × $100',
        arenaBorder: 'rgba(74,222,128,0.65)',
        switchLabel: 'PROGRESSIVE TAX', switchSub: '0% / 5% / 35% + UBI',
        switchOn: true, switchAnim: true, switchColor: '#4ade80', showCrowns: false, sparkMaxTick: 220,
        setupOverlay: p > 0.22 ? {
          color: '#4ade80', kicker: 'POLICY EXPERIMENT #2', title: 'PROGRESSIVE TAX + UBI',
          lines: [
            'Under $100: 0% Tax (Zero penalty on poor)',
            'Middle ($100–$165): Light 5% Tax',
            'Top Bracket ($165+): 35% Tax → Equal UBI'
          ]
        } : null
      });
    }

    else if (sc.mode === 'prog_run') {
      drawArenaAndPanel(SIM_PROG, 15, 220, p, t, {
        arenaTitle: 'EXPERIMENT 2 • PROGRESSIVE TAX + UBI RUNNING',
        arenaBorder: 'rgba(74,222,128,0.75)',
        sparkColor: 'rgba(74,222,128,0.55)',
        switchLabel: 'PROGRESSIVE TAX', switchSub: 'ON • STRONG TOP BRAKE',
        switchOn: true, switchColor: '#4ade80', showCrowns: true, sparkMaxTick: 220
      });
    }

    else if (sc.mode === 'loop_setup') {
      drawArenaAndPanel(SIM_LOOP, 0, 20, p, t, {
        arenaTitle: 'EXPERIMENT 3 • PROGRESSIVE TAX + LOOPHOLES',
        arenaBorder: 'rgba(251,113,133,0.75)',
        switchLabel: 'OFFSHORE VAULT', switchSub: 'TOP 3 SHIELD 70% OF WEALTH',
        switchOn: true, switchAnim: true, switchColor: '#fb7185', showCrowns: true, showShield: true, sparkMaxTick: 240,
        setupOverlay: p > 0.22 ? {
          color: '#fb7185', kicker: 'REAL-WORLD TWIST', title: 'THE OFFSHORE LOOPHOLE',
          lines: [
            'Exact same 35% Progressive Tax stays ON paper',
            'Top 3 richest dots unlock a Red Shield',
            '70% of their wealth hides offshore from tax'
          ]
        } : null
      });
    }

    else if (sc.mode === 'loop_run') {
      drawArenaAndPanel(SIM_LOOP, 20, 240, p, t, {
        arenaTitle: 'EXPERIMENT 3 • RED SHIELDS BREAK THE BRAKE',
        arenaBorder: 'rgba(251,113,133,0.85)',
        sparkColor: 'rgba(251,113,133,0.60)',
        switchLabel: 'OFFSHORE VAULT', switchSub: 'ACTIVE ON TOP 3 PLAYERS',
        switchOn: true, switchColor: '#fb7185', showCrowns: true, showShield: true, sparkMaxTick: 240
      });
    }

    else if (sc.mode === 'scoreboard') {
      const st = window.__EP01_STATS;
      const cols = [
        { title: '1. NO TAX', sub: '+3% Compounding', data: st.compound, col: '#fb7185', verdict: 'EXTREME MONOPOLY' },
        { title: '2. FLAT TAX', sub: '15% On Everyone', data: st.flat, col: '#38bdf8', verdict: 'PARTIAL FIX' },
        { title: '3. PROGRESSIVE', sub: '0% / 5% / 35% + UBI', data: st.progressive, col: '#4ade80', verdict: 'BALANCED ROOM' },
        { title: '4. LOOPHOLES', sub: 'Top 3 Shield 70%', data: st.loophole, col: '#facc15', verdict: 'SYSTEM COLLAPSED' }
      ];
      const cw = 420, gap = 36;
      const sx = (W - (cols.length * cw + (cols.length - 1) * gap)) / 2;
      const cy = 136, ch = 748;

      cols.forEach((c, idx) => {
        const ip = easeOutCubic(Math.max(0, Math.min(1, p * 3.0 - idx * 0.25)));
        const x = sx + idx * (cw + gap);
        ctx.save();
        ctx.globalAlpha = ip;
        ctx.translate(0, (1 - ip) * 35);

        rrect(x, cy, cw, ch, 26);
        ctx.fillStyle = '#111827'; ctx.fill();
        ctx.strokeStyle = c.col; ctx.lineWidth = 3.5; ctx.stroke();

        ctx.font = '900 32px sans-serif'; ctx.fillStyle = '#f8fafc'; ctx.textAlign = 'center';
        ctx.fillText(c.title, x + cw / 2, cy + 58);
        ctx.font = '700 21px sans-serif'; ctx.fillStyle = '#94a3b8';
        ctx.fillText(c.sub, x + cw / 2, cy + 92);

        // Bar visual for Top 10%
        const barMaxH = 260, barBaseY = cy + 410;
        const bh = Math.max(18, (Math.min(100, c.data.top10) / 100) * barMaxH * ip);
        rrect(x + 120, cy + 150, 180, barMaxH, 16);
        ctx.fillStyle = '#1e293b'; ctx.fill();
        rrect(x + 120, barBaseY - bh, 180, bh, 16);
        ctx.fillStyle = c.col; ctx.fill();

        ctx.font = '900 46px sans-serif'; ctx.fillStyle = '#f8fafc';
        ctx.fillText(Math.round(c.data.top10) + '%', x + cw / 2, barBaseY - bh - 18);
        ctx.font = '800 18px sans-serif'; ctx.fillStyle = '#94a3b8';
        ctx.fillText('TOP 10% SHARE', x + cw / 2, barBaseY + 34);

        // Stats box
        rrect(x + 28, cy + 474, cw - 56, 152, 18);
        ctx.fillStyle = '#0f172a'; ctx.fill();
        ctx.font = '800 22px sans-serif'; ctx.fillStyle = '#cbd5e1'; ctx.textAlign = 'left';
        ctx.fillText('Locked Out ($0):', x + 50, cy + 530);
        ctx.fillText('Richest Dot:', x + 50, cy + 588);
        ctx.textAlign = 'right'; ctx.fillStyle = c.col; ctx.font = '900 28px sans-serif';
        ctx.fillText(c.data.broke + ' / 60', x + cw - 50, cy + 532);
        ctx.fillText('$' + c.data.max.toLocaleString('en-US'), x + cw - 50, cy + 590);

        // Verdict pill
        rrect(x + 28, cy + 654, cw - 56, 62, 16);
        ctx.fillStyle = c.col; ctx.fill();
        ctx.font = '900 23px sans-serif'; ctx.fillStyle = '#0f172a'; ctx.textAlign = 'center';
        ctx.fillText(c.verdict, x + cw / 2, cy + 694);

        ctx.restore();
      });
    }

    else if (sc.mode === 'outro') {
      // Top section: 3 Hidden Formula Pillars
      ctx.font = '900 44px sans-serif'; ctx.fillStyle = '#f8fafc'; ctx.textAlign = 'center';
      ctx.fillText('IT IS NOT JUST THE PLAYERS — IT IS THE RULES', W / 2, 190);

      const pillars = [
        { k: '$0 FLOOR', desc: 'Bad luck locks you out permanently', col: '#fb7185' },
        { k: '+3% COMPOUND', desc: 'Wealth multiplies faster than chance', col: '#facc15' },
        { k: 'LOOPHOLES', desc: 'Shielding the top breaks the brake', col: '#38bdf8' }
      ];
      pillars.forEach((pl, idx) => {
        const ip = easeOutCubic(Math.max(0, Math.min(1, p * 3.5 - idx * 0.2)));
        const px = 150 + idx * 555;
        ctx.save(); ctx.globalAlpha = ip;
        rrect(px, 240, 510, 210, 24);
        ctx.fillStyle = '#111827'; ctx.fill();
        ctx.strokeStyle = pl.col; ctx.lineWidth = 3.5; ctx.stroke();
        ctx.font = '900 40px sans-serif'; ctx.fillStyle = pl.col; ctx.textAlign = 'center';
        ctx.fillText(pl.k, px + 255, 326);
        ctx.font = '700 24px sans-serif'; ctx.fillStyle = '#cbd5e1';
        ctx.fillText(pl.desc, px + 255, 386);
        ctx.restore();
      });

      // Bottom section: Next Episode Vote Cards (revealed in second half)
      if (p > 0.42) {
        const np = easeOutCubic(Math.min(1, (p - 0.42) * 3.0));
        ctx.save(); ctx.globalAlpha = np;
        ctx.font = '900 32px sans-serif'; ctx.fillStyle = '#4ade80'; ctx.textAlign = 'center';
        ctx.fillText('VOTE IN THE COMMENTS • NEXT SIMLOGIC EXPERIMENT', W / 2, 540);

        const nexts = [
          { num: 'A', title: 'WEALTH CAP', sub: 'Hard ceiling on max cash', col: '#4ade80' },
          { num: 'B', title: 'DEBT & INTEREST', sub: 'Allowing negative balances', col: '#fb7185' },
          { num: 'C', title: 'PHANTOM TRAFFIC', sub: '40 cars on a loop, zero crashes', col: '#facc15' }
        ];
        nexts.forEach((nx, idx) => {
          const x = 150 + idx * 555;
          rrect(x, 580, 510, 245, 24);
          ctx.fillStyle = '#111827'; ctx.fill();
          ctx.strokeStyle = nx.col; ctx.lineWidth = 3; ctx.stroke();
          rrect(x + 215, 608, 80, 56, 14);
          ctx.fillStyle = nx.col; ctx.fill();
          ctx.font = '900 32px sans-serif'; ctx.fillStyle = '#0f172a'; ctx.textAlign = 'center';
          ctx.fillText(nx.num, x + 255, 648);
          ctx.font = '900 34px sans-serif'; ctx.fillStyle = '#f8fafc';
          ctx.fillText(nx.title, x + 255, 728);
          ctx.font = '700 23px sans-serif'; ctx.fillStyle = '#94a3b8';
          ctx.fillText(nx.sub, x + 255, 776);
        });
        ctx.restore();
      }
    }

    ctx.restore();
    return true;
  };
})();
</script>
</body>
</html>
"""

def build(json_path: Path, html_out: Path):
    cfg = json.loads(json_path.read_text(encoding="utf-8"))
    parts = []
    for idx, sc in enumerate(cfg["scenes"]):
        beats_html = []
        for b in sc["beats"]:
            say = b["say"].replace('"', '&quot;')
            beats_html.append(f'    <div class="beat-line" data-say="{say}">{b["caption"]}</div>')
        parts.append(
            f'<section class="scene" data-scene="{idx}">\n'
            f'  <div class="caption-stack">\n' + "\n".join(beats_html) + '\n  </div>\n</section>'
        )
    html = (
        TEMPLATE
        .replace("__TITLE__", cfg.get("title", "SimLogic Episode 1"))
        .replace("__SCENES_HTML__", "\n".join(parts))
        .replace("__DATA_JSON__", json.dumps(cfg, ensure_ascii=False))
    )
    html_out.write_text(html, encoding="utf-8")
    print(f"BUILT EPISODE HTML -> {html_out} ({len(html):,} bytes)")

if __name__ == "__main__":
    build(Path(sys.argv[1]), Path(sys.argv[2]))
