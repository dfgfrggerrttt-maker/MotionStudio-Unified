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
    background: #0f172a;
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
    padding: 0 4vw 2.6vh 4vw;
  }
  section.scene[data-m-off="1"] { display: none !important; }
  .caption-stack {
    position: relative;
    width: 90vw; height: 11.5vh;
    display: flex; align-items: center; justify-content: center;
  }
  .beat-line {
    position: absolute;
    left: 50%; top: 50%;
    transform: translate(-50%, -50%);
    max-width: 84vw;
    padding: 1.5vh 2.8vw;
    border-radius: 1.5vh;
    background: rgba(15, 23, 42, 0.92);
    border: 2px solid rgba(56, 189, 248, 0.35);
    box-shadow: 0 12px 32px rgba(0, 0, 0, 0.55);
    font-size: 3.2vh;
    font-weight: 800;
    line-height: 1.25;
    text-align: center;
    color: #f8fafc;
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
  const canvas = document.getElementById('simCanvas');
  const ctx = canvas.getContext('2d');
  const W = 1920, H = 1080;

  function resize() {
    const w = window.innerWidth || 1280;
    const h = window.innerHeight || 720;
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
  const rng = mulberry32(CFG.seed || 42026);

  // Arena bounds for crowd scenes
  const AX = 60, AY = 114, AW = 1230, AH = 770;
  const N = CFG.agentCount || 60;
  const START_CASH = CFG.startCash || 100;
  const BET = CFG.betAmount || 20;
  const TOTAL = N * START_CASH;

  const agents = [];
  for (let i = 0; i < N; i++) {
    const cols = 10, rows = Math.ceil(N / cols);
    const c = i % cols, r = Math.floor(i / cols);
    const gx = AX + 100 + c * ((AW - 200) / (cols - 1));
    const gy = AY + 85 + r * ((AH - 170) / Math.max(1, rows - 1));
    const ang = rng() * Math.PI * 2;
    const spd = 3.2 + rng() * 2.4;
    agents.push({ id: i, x: gx, y: gy, vx: Math.cos(ang) * spd, vy: Math.sin(ang) * spd, cash: START_CASH });
  }

  // Pre-simulate 280 ticks: 0..139 = fair 50/50, 140..279 = +3% compounding
  const FAIR_TICKS = 140;
  const MAX_TICKS = 280;
  const snaps = [];

  function saveSnap(trades, sparks) {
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
      if (a.cash <= 0.5) broke++;
      if (a.cash > maxCash) maxCash = a.cash;
      sorted.push({ id: i, c: a.cash });
    }
    sorted.sort((a, b) => b.c - a.c);
    const topK = Math.max(1, Math.round(N * 0.1));
    let topSum = 0;
    for (let i = 0; i < topK; i++) topSum += sorted[i].c;
    snaps.push({
      trades, broke, maxCash,
      top10Pct: (topSum / TOTAL) * 100,
      topIds: [sorted[0].id, sorted[1].id, sorted[2].id],
      cash, pos, vel, sparks
    });
  }

  let totalTrades = 0;
  saveSnap(0, []);

  for (let tick = 1; tick <= MAX_TICKS; tick++) {
    const comp = tick > FAIR_TICKS;
    const spdMul = comp ? 1.5 : 1.7;

    for (let i = 0; i < N; i++) {
      const a = agents[i];
      const rad = 14 + Math.sqrt(Math.max(a.cash, 0)) * 1.15;
      const slow = a.cash <= 0.5 ? 0.22 : 1.0;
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
    const perTick = comp ? 8 : 7;

    for (let k = 0; k < perTick && active.length >= 2; k++) {
      const i1 = active[Math.floor(rng() * active.length)];
      const i2 = active[Math.floor(rng() * active.length)];
      if (i1 === i2) continue;
      const a = agents[i1], b = agents[i2];
      if (a.cash < BET || b.cash < BET) continue;
      let winA = rng() < 0.5;
      let amt = BET;
      if (comp) {
        const pA = 0.5 + ((a.cash - b.cash) / Math.max(a.cash + b.cash, 1)) * 0.22;
        winA = rng() < Math.max(0.2, Math.min(0.8, pA));
        amt = Math.min(a.cash, b.cash, Math.max(BET, Math.round(Math.min(a.cash, b.cash) * 0.30)));
      }
      if (winA) { a.cash += amt; b.cash -= amt; }
      else { b.cash += amt; a.cash -= amt; }
      totalTrades++;
      if (sparks.length < 3) {
        sparks.push({ x1: winA ? b.x : a.x, y1: winA ? b.y : a.y, x2: winA ? a.x : b.x, y2: winA ? a.y : b.y });
      }
    }

    if (comp) {
      let pool = 0;
      for (let i = 0; i < N; i++) {
        if (agents[i].cash > 4) {
          const fee = agents[i].cash * 0.015;
          agents[i].cash -= fee;
          pool += fee;
        }
      }
      let wsum = 0;
      const ws = new Float32Array(N);
      for (let i = 0; i < N; i++) { ws[i] = Math.pow(Math.max(agents[i].cash, 0), 1.55); wsum += ws[i]; }
      if (wsum > 0) for (let i = 0; i < N; i++) agents[i].cash += pool * (ws[i] / wsum);
    }
    saveSnap(totalTrades, sparks);
  }

  function rrect(x, y, w, h, r) {
    ctx.beginPath();
    ctx.moveTo(x + r, y); ctx.lineTo(x + w - r, y);
    ctx.quadraticCurveTo(x + w, y, x + w, y + r);
    ctx.lineTo(x + w, y + h - r);
    ctx.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
    ctx.lineTo(x + r, y + h);
    ctx.quadraticCurveTo(x, y + h, x, y + h - r);
    ctx.lineTo(x, y + r);
    ctx.quadraticCurveTo(x, y, x + r, y);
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

  function drawBlob(x, y, r, cash, opts = {}) {
    if (r < 2) return;
    const broke = cash <= 0.5;
    const isTop = !!opts.isTop;
    const fill = opts.fill || (broke ? '#334155' : (isTop ? '#facc15' : (cash >= 180 ? '#f59e0b' : (cash < 70 ? '#fb7185' : '#22c55e'))));
    const stroke = opts.stroke || (broke ? '#64748b' : (isTop ? '#fef08a' : (cash >= 180 ? '#fde68a' : (cash < 70 ? '#fda4af' : '#86efac'))));

    if (isTop || opts.glow) {
      ctx.beginPath();
      ctx.arc(x, y, r + 12, 0, Math.PI * 2);
      ctx.fillStyle = opts.glow || 'rgba(250, 204, 21, 0.22)';
      ctx.fill();
    }

    // Soft shadow
    ctx.beginPath();
    ctx.ellipse(x, y + r * 0.96, r * 0.72, r * 0.16, 0, 0, Math.PI * 2);
    ctx.fillStyle = 'rgba(0,0,0,0.32)';
    ctx.fill();

    // Body
    ctx.beginPath();
    ctx.arc(x, y, r, 0, Math.PI * 2);
    ctx.fillStyle = fill; ctx.fill();
    ctx.lineWidth = Math.max(2.5, r * 0.055);
    ctx.strokeStyle = stroke; ctx.stroke();

    // Eyes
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
      const er = Math.max(2.6, r * 0.14);
      [-ex, ex].forEach(ox => {
        ctx.beginPath();
        ctx.arc(x + ox + lx, ey, er, 0, Math.PI * 2);
        ctx.fillStyle = '#0f172a'; ctx.fill();
        ctx.beginPath();
        ctx.arc(x + ox + lx - er * 0.3, ey - er * 0.3, er * 0.35, 0, Math.PI * 2);
        ctx.fillStyle = '#ffffff'; ctx.fill();
      });
      // Mouth for large demo blobs
      if (r >= 55) {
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

    if (isTop && cash > 130) {
      drawCrown(x, y - r - 6, Math.min(24, r * 0.52));
      ctx.font = '900 22px sans-serif';
      ctx.fillStyle = '#fef08a'; ctx.textAlign = 'center';
      ctx.fillText('$' + Math.round(cash), x, y + r + 26);
    }

    if (opts.priceTag) {
      const tw = 170, th = 58;
      rrect(x - tw / 2, y - r - th - 22, tw, th, 16);
      ctx.fillStyle = '#1e293b'; ctx.fill();
      ctx.strokeStyle = opts.tagColor || '#4ade80'; ctx.lineWidth = 3; ctx.stroke();
      ctx.font = '900 34px sans-serif';
      ctx.fillStyle = opts.tagColor || '#4ade80'; ctx.textAlign = 'center';
      ctx.fillText(opts.priceTag, x, y - r - th + 19);
    }
  }

  function drawBackground(badge, accent) {
    ctx.fillStyle = '#0f172a';
    ctx.fillRect(0, 0, W, H);
    ctx.fillStyle = 'rgba(148, 163, 184, 0.10)';
    for (let x = 36; x < W; x += 52) {
      for (let y = 36; y < H; y += 52) ctx.fillRect(x, y, 2.5, 2.5);
    }
    // Top clean step pill
    rrect(60, 26, 560, 62, 16);
    ctx.fillStyle = 'rgba(15, 23, 42, 0.94)'; ctx.fill();
    ctx.strokeStyle = accent; ctx.lineWidth = 2.5; ctx.stroke();
    ctx.beginPath(); ctx.arc(96, 57, 9, 0, Math.PI * 2); ctx.fillStyle = accent; ctx.fill();
    ctx.font = '800 24px sans-serif'; ctx.fillStyle = '#f8fafc'; ctx.textAlign = 'left';
    ctx.fillText(badge, 120, 65);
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
      el.style.transform = on ? 'translate(-50%, -50%) scale(1)' : 'translate(-50%, -42%) scale(0.96)';
    });
  }

  window.__simSeek = (t, scIdx, dur, beatTimes) => {
    resize();
    syncCaptions(t, beatTimes || []);
    const sc = CFG.scenes[scIdx] || CFG.scenes[0];
    const p = Math.max(0, Math.min(1, t / Math.max(dur, 0.1)));

    ctx.save();
    ctx.scale(canvas.width / W, canvas.height / H);
    drawBackground(sc.badge, sc.accent);

    // ===== MODE 1: SOLO CHARACTER (ZERO CLUTTER) =====
    if (sc.mode === 'solo') {
      const pop = Math.min(1, p * 4.0);
      const ease = 1 - Math.pow(1 - pop, 3);
      const bob = Math.sin(t * 3.5) * 10;
      const cx = p > 0.45 ? 960 - Math.min(1, (p - 0.45) * 4) * 260 : 960;

      drawBlob(cx, 500 + bob, 125 * ease, 100, {
        mood: 'happy', glow: 'rgba(74, 222, 128, 0.20)',
        priceTag: '$100', tagColor: '#4ade80'
      });

      ctx.font = '800 36px sans-serif';
      ctx.fillStyle = '#e2e8f0'; ctx.textAlign = 'center';
      ctx.fillText('PLAYER #1', cx, 685 + bob);

      // Clean 3-rule checklist pops on beat 2
      if (p > 0.48) {
        const cp = Math.min(1, (p - 0.48) * 3.5);
        const items = ['✓  Same Starting Cash ($100)', '✓  Same Skill & Odds', '✓  Zero Cheating'];
        items.forEach((txt, idx) => {
          const ip = Math.max(0, Math.min(1, cp * 3 - idx * 0.6));
          if (ip <= 0) return;
          ctx.save();
          ctx.globalAlpha = ip;
          const bx = 980 + (1 - ip) * 40, by = 345 + idx * 108;
          rrect(bx, by, 580, 84, 18);
          ctx.fillStyle = '#1e293b'; ctx.fill();
          ctx.strokeStyle = 'rgba(56, 189, 248, 0.45)'; ctx.lineWidth = 2.5; ctx.stroke();
          ctx.font = '800 30px sans-serif'; ctx.fillStyle = '#f8fafc'; ctx.textAlign = 'left';
          ctx.fillText(txt, bx + 34, by + 53);
          ctx.restore();
        });
      }
    }

    // ===== MODE 2: 1-ON-1 VISUAL COIN FLIP DEMO =====
    else if (sc.mode === 'duel') {
      const resolved = p >= 0.50;
      const flyP = resolved ? Math.min(1, (p - 0.50) / 0.25) : 0;
      const settled = p >= 0.72;

      const leftCash = settled ? 120 : 100;
      const rightCash = settled ? 80 : 100;
      const leftR = settled ? 116 : 102;
      const rightR = settled ? 88 : 102;

      // Left player (Winner)
      drawBlob(500, 520, leftR, leftCash, {
        lookX: 1, mood: settled ? 'happy' : 'neutral',
        fill: '#22c55e', stroke: '#86efac',
        glow: settled ? 'rgba(74, 222, 128, 0.30)' : null,
        priceTag: '$' + leftCash, tagColor: '#4ade80'
      });
      if (settled) drawCrown(500, 520 - leftR - 86, 26);

      // Right player (Loser)
      drawBlob(1420, 520, rightR, rightCash, {
        lookX: -1, mood: settled ? 'sad' : 'neutral',
        fill: settled ? '#fb7185' : '#38bdf8', stroke: settled ? '#fda4af' : '#bae6fd',
        priceTag: '$' + rightCash, tagColor: settled ? '#fb7185' : '#38bdf8'
      });

      // Center Coin Flip (p < 0.55)
      const coinY = resolved ? 290 : 350 - Math.abs(Math.sin(p * Math.PI * 5)) * 120;
      const spinScale = resolved ? 1 : Math.max(0.12, Math.abs(Math.cos(p * Math.PI * 10)));
      ctx.save();
      ctx.translate(960, coinY);
      ctx.scale(spinScale, 1);
      ctx.beginPath(); ctx.arc(0, 0, 74, 0, Math.PI * 2);
      ctx.fillStyle = '#facc15'; ctx.fill();
      ctx.lineWidth = 6; ctx.strokeStyle = '#fef08a'; ctx.stroke();
      ctx.font = '900 32px sans-serif'; ctx.fillStyle = '#713f12'; ctx.textAlign = 'center';
      ctx.fillText(resolved ? 'HEADS' : '50/50', 0, 11);
      ctx.restore();

      // Flying +$20 cash bill from Right -> Left
      if (resolved) {
        const bx = 1320 + (600 - 1320) * flyP;
        const by = 500 - Math.sin(flyP * Math.PI) * 180;
        ctx.save();
        ctx.translate(bx, by);
        ctx.rotate((1 - flyP) * 0.25);
        rrect(-76, -38, 152, 76, 14);
        ctx.fillStyle = '#16a34a'; ctx.fill();
        ctx.strokeStyle = '#bbf7d0'; ctx.lineWidth = 4; ctx.stroke();
        ctx.font = '900 38px sans-serif'; ctx.fillStyle = '#ffffff'; ctx.textAlign = 'center';
        ctx.fillText('+$20', 0, 14);
        ctx.restore();
      }
    }

    // ===== MODE 3 & 4: CROWD SIMULATION + CLEAN 2-GAUGE PANEL =====
    else {
      const isComp = sc.mode === 'crowd_compound';
      const tickF = isComp ? (FAIR_TICKS + p * (MAX_TICKS - FAIR_TICKS)) : (p * FAIR_TICKS);
      const i0 = Math.min(MAX_TICKS, Math.floor(tickF));
      const i1 = Math.min(MAX_TICKS, i0 + 1);
      const fr = tickF - i0;
      const s0 = snaps[i0], s1 = snaps[i1];

      // Arena Box
      rrect(AX, AY, AW, AH, 26);
      ctx.fillStyle = '#111827'; ctx.fill();
      ctx.strokeStyle = isComp ? 'rgba(250, 204, 21, 0.70)' : 'rgba(56, 189, 248, 0.35)';
      ctx.lineWidth = 3.5; ctx.stroke();

      // Sparks
      if (s1.sparks) {
        s1.sparks.forEach(sp => {
          ctx.strokeStyle = isComp ? 'rgba(250,204,21,0.55)' : 'rgba(56,189,248,0.55)';
          ctx.lineWidth = 3;
          ctx.beginPath(); ctx.moveTo(sp.x1, sp.y1); ctx.lineTo(sp.x2, sp.y2); ctx.stroke();
          const cx = sp.x1 + (sp.x2 - sp.x1) * fr;
          const cy = sp.y1 + (sp.y2 - sp.y1) * fr;
          ctx.beginPath(); ctx.arc(cx, cy, 8, 0, Math.PI * 2); ctx.fillStyle = '#facc15'; ctx.fill();
        });
      }

      // Draw 60 blobs sorted by wealth
      const order = [];
      for (let i = 0; i < N; i++) order.push({ i, c: s0.cash[i] + (s1.cash[i] - s0.cash[i]) * fr });
      order.sort((a, b) => a.c - b.c);
      const topSet = new Set(s1.topIds);

      for (const it of order) {
        const i = it.i;
        const x = s0.pos[i * 2] + (s1.pos[i * 2] - s0.pos[i * 2]) * fr;
        const y = s0.pos[i * 2 + 1] + (s1.pos[i * 2 + 1] - s0.pos[i * 2 + 1]) * fr;
        const r = 14 + Math.sqrt(Math.max(it.c, 0)) * 1.15;
        drawBlob(x, y, r, it.c, { isTop: topSet.has(i) && it.c > 150 });
      }

      // Right Clean Panel (ONLY Toggle + 1 Giant Bar + 2 Big Numbers)
      const RX = 1326, RW = 534;

      // Toggle Switch Card
      rrect(RX, AY, RW, 128, 22);
      ctx.fillStyle = '#111827'; ctx.fill();
      ctx.strokeStyle = isComp ? '#facc15' : 'rgba(148,163,184,0.28)';
      ctx.lineWidth = 3; ctx.stroke();

      ctx.font = '800 26px sans-serif'; ctx.fillStyle = isComp ? '#facc15' : '#94a3b8';
      ctx.textAlign = 'left';
      ctx.fillText(CFG.ruleLabel || '+3% INTEREST', RX + 30, AY + 74);

      // Animated switch knob
      const swP = isComp ? Math.min(1, p * 5.0) : 0;
      const sx = RX + RW - 150, sy = AY + 38;
      rrect(sx, sy, 120, 54, 27);
      ctx.fillStyle = swP > 0.5 ? '#eab308' : '#334155'; ctx.fill();
      ctx.beginPath();
      ctx.arc(sx + 27 + swP * 66, sy + 27, 21, 0, Math.PI * 2);
      ctx.fillStyle = '#ffffff'; ctx.fill();

      // Big Gauge #1: TOP 10% WEALTH SHARE
      const top10 = s0.top10Pct + (s1.top10Pct - s0.top10Pct) * fr;
      const GY = AY + 156;
      rrect(RX, GY, RW, 330, 22);
      ctx.fillStyle = '#111827'; ctx.fill();
      ctx.strokeStyle = 'rgba(148,163,184,0.25)'; ctx.lineWidth = 2.5; ctx.stroke();

      ctx.font = '800 24px sans-serif'; ctx.fillStyle = '#94a3b8'; ctx.textAlign = 'left';
      ctx.fillText('TOP 10% OWN', RX + 32, GY + 52);

      ctx.font = '900 104px sans-serif'; ctx.fillStyle = '#facc15'; ctx.textAlign = 'left';
      ctx.fillText(Math.round(top10) + '%', RX + 32, GY + 180);

      // Progress bar
      rrect(RX + 32, GY + 225, RW - 64, 46, 14);
      ctx.fillStyle = '#1e293b'; ctx.fill();
      const fw = Math.max(20, ((RW - 64) * Math.min(100, top10)) / 100);
      rrect(RX + 32, GY + 225, fw, 46, 14);
      ctx.fillStyle = isComp ? '#facc15' : '#38bdf8'; ctx.fill();

      // Big Gauge #2: BROKE vs RICHEST
      const BY = GY + 358;
      const broke = Math.round(s0.broke + (s1.broke - s0.broke) * fr);
      const maxC = Math.round(s0.maxCash + (s1.maxCash - s0.maxCash) * fr);

      rrect(RX, BY, 255, 256, 22);
      ctx.fillStyle = '#111827'; ctx.fill();
      ctx.strokeStyle = 'rgba(251,113,133,0.40)'; ctx.lineWidth = 2.5; ctx.stroke();
      ctx.font = '800 22px sans-serif'; ctx.fillStyle = '#fb7185'; ctx.textAlign = 'center';
      ctx.fillText('LOCKED OUT ($0)', RX + 127, BY + 56);
      ctx.font = '900 84px sans-serif'; ctx.fillStyle = '#f8fafc';
      ctx.fillText(String(broke), RX + 127, BY + 174);
      ctx.font = '700 20px sans-serif'; ctx.fillStyle = '#94a3b8';
      ctx.fillText('of ' + N + ' players', RX + 127, BY + 222);

      rrect(RX + 279, BY, 255, 256, 22);
      ctx.fillStyle = '#111827'; ctx.fill();
      ctx.strokeStyle = 'rgba(74,222,128,0.40)'; ctx.lineWidth = 2.5; ctx.stroke();
      ctx.font = '800 22px sans-serif'; ctx.fillStyle = '#4ade80'; ctx.textAlign = 'center';
      ctx.fillText('RICHEST PLAYER', RX + 279 + 127, BY + 56);
      ctx.font = '900 66px sans-serif'; ctx.fillStyle = '#facc15';
      ctx.fillText('$' + maxC, RX + 279 + 127, BY + 170);
      ctx.font = '700 20px sans-serif'; ctx.fillStyle = '#94a3b8';
      ctx.fillText('started at $' + START_CASH, RX + 279 + 127, BY + 222);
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
        .replace("__TITLE__", cfg.get("title", "Simulation Explainer"))
        .replace("__SCENES_HTML__", "\n".join(parts))
        .replace("__DATA_JSON__", json.dumps(cfg, ensure_ascii=False))
    )
    html_out.write_text(html, encoding="utf-8")
    print(f"BUILT HTML FROM JSON -> {html_out}")

if __name__ == "__main__":
    build(Path(sys.argv[1]), Path(sys.argv[2]))
