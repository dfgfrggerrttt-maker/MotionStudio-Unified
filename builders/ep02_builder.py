import html
import json
import sys
from pathlib import Path

TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="motion:size" content="1920x1080" />
<meta name="motion:fps" content="24" />
<meta name="motion:voice" content="en-US-GuyNeural" />
<meta name="motion:en-voice" content="en-US-GuyNeural" />
<meta name="motion:rate" content="+6%" />
<meta name="motion:hold" content="0.22" />
<title>SimLogic Ep02 - Phantom Traffic</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    width: 1920px; height: 1080px; overflow: hidden;
    background: #0b1120; color: #f8fafc;
    font-family: 'Inter', 'Segoe UI', system-ui, -apple-system, sans-serif;
  }
  [data-m-off] { display: none !important; }
  section.scene {
    position: absolute; inset: 0; width: 1920px; height: 1080px;
    background: radial-gradient(circle at 32% 45%, #131f38 0%, #0b1120 65%);
    overflow: hidden;
  }
  .grid-bg {
    position: absolute; inset: 0;
    background-image:
      linear-gradient(rgba(56,189,248,0.035) 1px, transparent 1px),
      linear-gradient(90deg, rgba(56,189,248,0.035) 1px, transparent 1px);
    background-size: 48px 48px;
    pointer-events: none;
  }
  .topbar {
    position: absolute; top: 28px; left: 40px; right: 40px; height: 54px;
    display: flex; align-items: center; justify-content: space-between;
    z-index: 20;
  }
  .chap-pill {
    display: inline-flex; align-items: center; gap: 10px;
    padding: 10px 22px; border-radius: 999px;
    background: rgba(15,23,42,0.92); border: 1.5px solid rgba(56,189,248,0.35);
    color: #93c5fd; font-size: 20px; font-weight: 800; letter-spacing: 1.4px;
    text-transform: uppercase;
  }
  .chap-dot { width: 10px; height: 10px; border-radius: 50%; background: #38bdf8; }
  .brand-pill {
    padding: 10px 22px; border-radius: 999px;
    background: rgba(15,23,42,0.92); border: 1.5px solid rgba(250,204,21,0.35);
    color: #facc15; font-size: 20px; font-weight: 900; letter-spacing: 2.5px;
  }
  .stage-wrap {
    position: absolute; top: 102px; left: 40px; right: 40px; height: 800px;
  }
  canvas.stage-canvas {
    width: 1840px; height: 800px; display: block;
  }
  .caption-wrap {
    position: absolute; left: 0; right: 0; bottom: 26px; height: 120px;
    display: flex; align-items: center; justify-content: center;
    padding: 0 90px; z-index: 30;
  }
  .caption-box {
    max-width: 1620px; padding: 18px 38px; border-radius: 20px;
    background: rgba(15,23,42,0.94);
    border: 1.5px solid rgba(148,163,184,0.28);
    box-shadow: 0 14px 36px rgba(0,0,0,0.45);
    font-size: 36px; font-weight: 800; line-height: 1.3;
    text-align: center; color: #f8fafc; letter-spacing: 0.2px;
  }
  .caption-box c { color: #38bdf8; }
  .caption-box g { color: #4ade80; }
  .caption-box y { color: #facc15; }
  .caption-box r { color: #fb7185; }
</style>
</head>
<body>
__SCENES_HTML__
<script>
const SCENES = __SCENES_JSON__;

// ============================================================
// DETERMINISTIC 40-CAR RING ROAD PHYSICS (SUGIYAMA / BANDO OVM)
// ============================================================
const N_CARS = 40;
const RING_LEN = 760.0;   // meters
const CAR_LEN = 4.5;      // meters

function vOpt(gap, vMax, sc, k) {
  const thSc = Math.tanh(k * sc);
  const val = (Math.tanh(k * (gap - sc)) + thSc) / (1.0 + thSc);
  return Math.max(0, vMax * val);
}

function runTrafficSim(cfg) {
  const dt = 0.05;
  const totalSec = 70.0;
  const steps = Math.floor(totalSec / dt);
  const sampleEvery = 2; // 10 Hz frames (0.1s)

  const x = new Float64Array(N_CARS);
  const v = new Float64Array(N_CARS);
  const accArr = new Float64Array(N_CARS);
  const roles = new Int8Array(N_CARS); // 0=human, 1=smart, 2=aggressive

  for (let i = 0; i < N_CARS; i++) {
    x[i] = i * (RING_LEN / N_CARS);
    v[i] = cfg.initV;
    if (cfg.smartIdx && cfg.smartIdx.includes(i)) roles[i] = 1;
    if (cfg.aggIdx && cfg.aggIdx.includes(i)) roles[i] = 2;
  }

  const maxDelay = 24;
  const gapHist = [];
  const vHist = [];
  for (let d = 0; d < maxDelay; d++) {
    const g0 = new Float64Array(N_CARS).fill(RING_LEN / N_CARS - CAR_LEN);
    const v0 = new Float64Array(N_CARS).fill(cfg.initV);
    gapHist.push(g0);
    vHist.push(v0);
  }

  const frames = [];
  let cumHardBrakes = 0;
  const coolDown = new Float64Array(N_CARS);

  for (let step = 0; step <= steps; step++) {
    const t = step * dt;
    const curGap = new Float64Array(N_CARS);
    const curV = new Float64Array(N_CARS);

    for (let i = 0; i < N_CARS; i++) {
      const next = (i + 1) % N_CARS;
      let d = x[next] - x[i];
      if (d < 0) d += RING_LEN;
      curGap[i] = Math.max(0.5, d - CAR_LEN);
      curV[i] = v[i];
    }

    gapHist.push(curGap);
    vHist.push(curV);
    if (gapHist.length > maxDelay) { gapHist.shift(); vHist.shift(); }

    if (step % sampleEvery === 0) {
      let sumKmh = 0;
      let stopped = 0;
      let minKmh = 999;
      const posSnap = new Float32Array(N_CARS);
      const kmhSnap = new Float32Array(N_CARS);
      const brkSnap = new Uint8Array(N_CARS);

      for (let i = 0; i < N_CARS; i++) {
        const kmh = v[i] * 3.6;
        sumKmh += kmh;
        if (kmh < 22.0) stopped++;
        if (kmh < minKmh) minKmh = kmh;
        posSnap[i] = x[i];
        kmhSnap[i] = kmh;
        brkSnap[i] = accArr[i] < -1.8 ? 1 : 0;
      }
      frames.push({
        t,
        pos: posSnap,
        kmh: kmhSnap,
        brk: brkSnap,
        roles,
        avgKmh: sumKmh / N_CARS,
        stopped,
        minKmh,
        hardBrakes: cumHardBrakes
      });
    }

    // Physics update
    const nextAcc = new Float64Array(N_CARS);
    for (let i = 0; i < N_CARS; i++) {
      const next = (i + 1) % N_CARS;
      const next2 = (i + 2) % N_CARS;
      const gap = curGap[i];
      const vLead = curV[next];
      const role = roles[i];
      let a = 0;

      if (role === 1) {
        // SMART BUFFER CAR (FollowerStopper shock absorber)
        const vEq = cfg.smartVeq;
        const vLead2 = curV[next2];
        const vAhead = 0.60 * vLead + 0.40 * vLead2;
        if (gap > 12.5) {
          a = 1.10 * (vEq - v[i]);
        } else if (gap > 4.8) {
          const alpha = (gap - 4.8) / 7.7;
          const vDes = vAhead * (1.0 - alpha) + vEq * alpha;
          a = 1.80 * (vDes - v[i]);
        } else {
          a = Math.min(-2.5, 2.4 * (vLead - v[i]) - 1.8);
        }
        if (gap > 3.2) {
          a = Math.max(-2.2, Math.min(1.8, a));
        } else {
          a = Math.max(-7.5, Math.min(1.8, a));
        }
      } else if (role === 2) {
        // AGGRESSIVE GAP JUMPER / TAILGATER
        const dIdx = Math.max(0, gapHist.length - 1 - 12);
        const gDel = gapHist[dIdx][i];
        const vLeadDel = vHist[dIdx][next];
        const vDes = vOpt(gDel, 28.0, 4.2, 0.30);
        a = 1.90 * (vDes - v[i]) + 0.55 * Math.min(0, vLeadDel - v[i]);
        const pulse = Math.sin(t * 0.95 + i * 1.3);
        if (pulse > 0.60 && gap > 4.5) a += 3.4;
        if (pulse < -0.65 && v[i] > 7.0) a -= 6.2;
        a = Math.max(-9.0, Math.min(4.5, a));
      } else {
        // NORMAL HUMAN DRIVER (delayed over-braking)
        const dIdx = Math.max(0, gapHist.length - 1 - cfg.delaySteps);
        const gDel = gapHist[dIdx][i];
        const vLeadDel = vHist[dIdx][next];
        const vDes = vOpt(gDel, cfg.vMax, cfg.sc, cfg.k);
        a = cfg.sens * (vDes - v[i]) + cfg.relBrake * (vLeadDel - v[i]);
        a = Math.max(-cfg.maxBrake, Math.min(cfg.maxAccel, a));
      }

      // Single 0.5-second brake tap on Car #5 at t = 2.5s..3.15s
      if (i === 5 && t >= 2.5 && t <= 3.15) {
        a = -7.2;
      }

      // Instant collision avoidance floor
      if (gap < 2.6) {
        a = Math.min(a, -7.8 * (2.6 - gap) - 2.2);
      }
      if (gap < 1.3 && v[i] > vLead) {
        a = -9.5;
      }
      nextAcc[i] = a;
    }

    for (let i = 0; i < N_CARS; i++) {
      accArr[i] = nextAcc[i];
      if (coolDown[i] > 0) coolDown[i] -= dt;
      if (nextAcc[i] <= -3.2 && coolDown[i] <= 0 && t > 3.5) {
        cumHardBrakes++;
        coolDown[i] = 2.0;
      }
      const capMax = roles[i] === 2 ? 28.0 : (roles[i] === 1 ? 17.5 : cfg.vMax);
      v[i] = Math.max(0.0, Math.min(capMax, v[i] + nextAcc[i] * dt));
      x[i] = (x[i] + v[i] * dt) % RING_LEN;
    }

    // Hard non-overlap projection
    for (let pass = 0; pass < 2; pass++) {
      for (let i = 0; i < N_CARS; i++) {
        const next = (i + 1) % N_CARS;
        let d = x[next] - x[i];
        if (d < 0) d += RING_LEN;
        const minD = CAR_LEN + 0.9;
        if (d < minD) {
          x[i] = (x[next] - minD + RING_LEN) % RING_LEN;
          v[i] = Math.min(v[i], v[next] * 0.85);
        }
      }
    }
  }
  return frames;
}

const EQ_V = vOpt(RING_LEN / N_CARS - CAR_LEN, 26.0, 10.5, 0.095);

const SIM_HUMAN = runTrafficSim({
  initV: EQ_V, vMax: 26.0, sc: 10.5, k: 0.095, sens: 1.55, relBrake: 0.45,
  delaySteps: 6, maxBrake: 7.5, maxAccel: 2.5, smartVeq: EQ_V, smartIdx: [], aggIdx: []
});

const SIM_SPEED = runTrafficSim({
  initV: EQ_V * 1.15, vMax: 39.0, sc: 11.0, k: 0.095, sens: 1.55, relBrake: 0.45,
  delaySteps: 6, maxBrake: 9.5, maxAccel: 3.8, smartVeq: EQ_V, smartIdx: [], aggIdx: []
});

const SIM_SMART = runTrafficSim({
  initV: EQ_V, vMax: 26.0, sc: 10.5, k: 0.095, sens: 1.55, relBrake: 0.45,
  delaySteps: 6, maxBrake: 7.5, maxAccel: 2.5, smartVeq: EQ_V,
  smartIdx: [0, 10, 20, 30], aggIdx: []
});

const SIM_CUTIN = runTrafficSim({
  initV: EQ_V, vMax: 26.0, sc: 10.5, k: 0.095, sens: 1.55, relBrake: 0.45,
  delaySteps: 6, maxBrake: 7.5, maxAccel: 2.5, smartVeq: EQ_V,
  smartIdx: [0, 10, 20, 30], aggIdx: [1, 11, 21, 31]
});

function summarizeSim(frames, startIdx, endIdx) {
  let sumV = 0, sumStop = 0, maxStop = 0, n = 0;
  for (let k = startIdx; k <= endIdx && k < frames.length; k++) {
    sumV += frames[k].avgKmh;
    sumStop += frames[k].stopped;
    if (frames[k].stopped > maxStop) maxStop = frames[k].stopped;
    n++;
  }
  const last = frames[Math.min(endIdx, frames.length - 1)];
  return {
    avgKmh: Math.round(sumV / Math.max(1, n)),
    avgStopped: Math.round(sumStop / Math.max(1, n)),
    maxStopped: maxStop,
    hardBrakes: last.hardBrakes
  };
}

window.__EP02_STATS = {
  human: summarizeSim(SIM_HUMAN, 460, 680),
  speed: summarizeSim(SIM_SPEED, 460, 680),
  smart: summarizeSim(SIM_SMART, 460, 680),
  cutin: summarizeSim(SIM_CUTIN, 460, 680)
};

// ============================================================
// DRAWING UTILITIES
// ============================================================
function rrect(ctx, x, y, w, h, r) {
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.arcTo(x + w, y, x + w, y + h, r);
  ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r);
  ctx.arcTo(x, y, x + w, y, r);
  ctx.closePath();
}

function speedColor(kmh, role) {
  if (role === 1) return '#38bdf8';
  if (role === 2) return '#f97316';
  if (kmh < 22) return '#fb7185';
  if (kmh < 42) return '#facc15';
  return '#4ade80';
}

function drawCarShape(ctx, x, y, angle, color, isBraking, role, scale = 1.0) {
  ctx.save();
  ctx.translate(x, y);
  ctx.rotate(angle);
  ctx.scale(scale, scale);

  if (role === 1) {
    const grad = ctx.createLinearGradient(12, 0, 52, 0);
    grad.addColorStop(0, 'rgba(56,189,248,0.42)');
    grad.addColorStop(1, 'rgba(56,189,248,0.0)');
    ctx.fillStyle = grad;
    ctx.beginPath();
    ctx.moveTo(10, -5);
    ctx.lineTo(52, -16);
    ctx.lineTo(52, 16);
    ctx.lineTo(10, 5);
    ctx.closePath();
    ctx.fill();
  }

  if (role === 2) {
    ctx.save();
    ctx.strokeStyle = 'rgba(251,113,133,0.9)';
    ctx.lineWidth = 2.4;
    ctx.setLineDash([5, 4]);
    ctx.beginPath();
    ctx.arc(0, 0, 19, 0, Math.PI * 2);
    ctx.stroke();
    ctx.restore();
  }

  if (isBraking) {
    const bg = ctx.createRadialGradient(-14, 0, 2, -14, 0, 18);
    bg.addColorStop(0, 'rgba(251,113,133,0.95)');
    bg.addColorStop(1, 'rgba(251,113,133,0.0)');
    ctx.fillStyle = bg;
    ctx.beginPath();
    ctx.arc(-14, 0, 18, 0, Math.PI * 2);
    ctx.fill();
  }

  ctx.fillStyle = color;
  rrect(ctx, -12, -6.5, 24, 13, 4.5);
  ctx.fill();

  ctx.fillStyle = 'rgba(11,17,32,0.68)';
  rrect(ctx, 1, -4.5, 6.5, 9, 2);
  ctx.fill();

  ctx.fillStyle = isBraking ? '#ff2a55' : 'rgba(255,255,255,0.25)';
  ctx.fillRect(-12.5, -5.2, 2.5, 3.2);
  ctx.fillRect(-12.5, 2.0, 2.5, 3.2);

  ctx.fillStyle = '#fef9c3';
  ctx.fillRect(10.5, -5.0, 2.0, 2.8);
  ctx.fillRect(10.5, 2.2, 2.0, 2.8);

  ctx.restore();
}

function drawArenaFrame(ctx, label, rightBadge) {
  ctx.save();
  ctx.fillStyle = 'rgba(15, 23, 42, 0.90)';
  ctx.strokeStyle = 'rgba(56, 189, 248, 0.25)';
  ctx.lineWidth = 2;
  rrect(ctx, 0, 0, 1235, 800, 24);
  ctx.fill();
  ctx.stroke();

  ctx.save();
  rrect(ctx, 0, 0, 1235, 800, 24);
  ctx.clip();
  ctx.fillStyle = 'rgba(11, 17, 32, 0.95)';
  ctx.fillRect(0, 0, 1235, 52);
  ctx.strokeStyle = 'rgba(148, 163, 184, 0.16)';
  ctx.beginPath();
  ctx.moveTo(0, 52); ctx.lineTo(1235, 52);
  ctx.stroke();
  ctx.restore();

  ctx.fillStyle = '#94a3b8';
  ctx.font = '800 18px Inter, system-ui, sans-serif';
  ctx.textAlign = 'left';
  ctx.fillText(label, 24, 33);

  if (rightBadge) {
    ctx.fillStyle = '#38bdf8';
    ctx.font = '800 18px Inter, system-ui, sans-serif';
    ctx.textAlign = 'right';
    ctx.fillText(rightBadge, 1210, 33);
  }
  ctx.restore();
}

function drawRingHighway(ctx, frame, opts) {
  const cx = 617, cy = 408, R = 264;

  ctx.save();
  ctx.strokeStyle = '#1e293b';
  ctx.lineWidth = 66;
  ctx.beginPath();
  ctx.arc(cx, cy, R, 0, Math.PI * 2);
  ctx.stroke();

  ctx.strokeStyle = 'rgba(148,163,184,0.38)';
  ctx.lineWidth = 2.5;
  ctx.beginPath(); ctx.arc(cx, cy, R + 33, 0, Math.PI * 2); ctx.stroke();
  ctx.beginPath(); ctx.arc(cx, cy, R - 33, 0, Math.PI * 2); ctx.stroke();

  ctx.strokeStyle = 'rgba(250,204,21,0.30)';
  ctx.lineWidth = 2;
  ctx.setLineDash([14, 16]);
  ctx.beginPath(); ctx.arc(cx, cy, R, 0, Math.PI * 2); ctx.stroke();
  ctx.setLineDash([]);

  ctx.fillStyle = 'rgba(148,163,184,0.28)';
  ctx.font = '700 15px Inter, system-ui, sans-serif';
  ctx.textAlign = 'center';
  ctx.fillText('CLOCKWISE TRAFFIC FLOW  →', cx, cy - R - 44);

  if (frame.stopped >= 6) {
    ctx.fillStyle = 'rgba(251,113,133,0.94)';
    ctx.font = '800 17px Inter, system-ui, sans-serif';
    ctx.fillText('←  BACKWARD RED SHOCKWAVE ACTIVE', cx, cy + R + 54);
  } else if (opts.isSmart) {
    ctx.fillStyle = 'rgba(74,222,128,0.94)';
    ctx.font = '800 17px Inter, system-ui, sans-serif';
    ctx.fillText('✓  SHOCKWAVES DAMPED • SMOOTH FREE FLOW', cx, cy + R + 54);
  }

  for (let i = 0; i < N_CARS; i++) {
    const theta = (frame.pos[i] / RING_LEN) * Math.PI * 2 - Math.PI / 2;
    const px = cx + Math.cos(theta) * R;
    const py = cy + Math.sin(theta) * R;
    const tangent = theta + Math.PI / 2;
    const col = speedColor(frame.kmh[i], frame.roles[i]);
    drawCarShape(ctx, px, py, tangent, col, frame.brk[i] === 1, frame.roles[i], 1.05);
  }

  ctx.fillStyle = 'rgba(15,23,42,0.92)';
  ctx.strokeStyle = frame.stopped >= 6 ? 'rgba(251,113,133,0.55)' : 'rgba(56,189,248,0.45)';
  ctx.lineWidth = 3;
  ctx.beginPath(); ctx.arc(cx, cy, 134, 0, Math.PI * 2); ctx.fill(); ctx.stroke();

  const eff = Math.max(0, Math.min(1, frame.avgKmh / 60.0));
  ctx.strokeStyle = eff > 0.78 ? '#4ade80' : (eff > 0.55 ? '#facc15' : '#fb7185');
  ctx.lineWidth = 9;
  ctx.lineCap = 'round';
  ctx.beginPath();
  ctx.arc(cx, cy, 120, -Math.PI / 2, -Math.PI / 2 + eff * Math.PI * 2);
  ctx.stroke();

  ctx.fillStyle = '#94a3b8';
  ctx.font = '800 16px Inter, system-ui, sans-serif';
  ctx.textAlign = 'center';
  ctx.fillText('HIGHWAY FLOW', cx, cy - 38);

  ctx.fillStyle = '#f8fafc';
  ctx.font = '900 54px Inter, system-ui, sans-serif';
  ctx.fillText(Math.round(eff * 100) + '%', cx, cy + 16);

  ctx.fillStyle = frame.stopped >= 6 ? '#fb7185' : '#4ade80';
  ctx.font = '800 17px Inter, system-ui, sans-serif';
  ctx.fillText(frame.stopped >= 6 ? 'JAMMED WAVE' : 'SMOOTH FLOW', cx, cy + 52);

  const lx = 26, ly = 778;
  const legs = [
    ['#4ade80', 'Smooth'],
    ['#facc15', 'Slowing'],
    ['#fb7185', 'Jammed']
  ];
  if (opts.showSmartLegend) legs.push(['#38bdf8', 'Smart AV (10%)']);
  if (opts.showAggLegend) legs.push(['#f97316', 'Gap Jumper (10%)']);
  let curX = lx;
  ctx.font = '700 16px Inter, system-ui, sans-serif';
  ctx.textAlign = 'left';
  for (const [c, txt] of legs) {
    ctx.fillStyle = c;
    ctx.beginPath(); ctx.arc(curX + 7, ly - 5, 6, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = '#cbd5e1';
    ctx.fillText(txt, curX + 20, ly);
    curX += ctx.measureText(txt).width + 44;
  }
  ctx.restore();
}

function drawSidebar(ctx, frames, fIdx, cfg) {
  const sx = 1265, sw = 575;
  const f = frames[fIdx];

  ctx.save();
  ctx.fillStyle = 'rgba(15,23,42,0.92)';
  ctx.strokeStyle = cfg.accent + '66';
  ctx.lineWidth = 2;
  rrect(ctx, sx, 0, sw, 112, 20);
  ctx.fill(); ctx.stroke();

  ctx.fillStyle = cfg.accent;
  ctx.font = '900 22px Inter, system-ui, sans-serif';
  ctx.textAlign = 'left';
  ctx.fillText(cfg.ruleTitle, sx + 26, 44);

  ctx.fillStyle = '#94a3b8';
  ctx.font = '700 18px Inter, system-ui, sans-serif';
  ctx.fillText(cfg.ruleSub, sx + 26, 80);

  const tx = sx + sw - 102, ty = 36;
  ctx.fillStyle = cfg.toggleOn ? cfg.accent : '#334155';
  rrect(ctx, tx, ty, 74, 38, 19);
  ctx.fill();
  ctx.fillStyle = '#0b1120';
  ctx.beginPath();
  ctx.arc(cfg.toggleOn ? tx + 55 : tx + 19, ty + 19, 13, 0, Math.PI * 2);
  ctx.fill();

  ctx.fillStyle = 'rgba(15,23,42,0.92)';
  ctx.strokeStyle = 'rgba(148,163,184,0.22)';
  rrect(ctx, sx, 134, sw, 376, 22);
  ctx.fill(); ctx.stroke();

  ctx.fillStyle = '#94a3b8';
  ctx.font = '800 19px Inter, system-ui, sans-serif';
  ctx.fillText('AVERAGE HIGHWAY SPEED', sx + 28, 178);

  const spdCol = f.avgKmh >= 48 ? '#4ade80' : (f.avgKmh >= 35 ? '#facc15' : '#fb7185');
  ctx.fillStyle = spdCol;
  ctx.font = '900 84px Inter, system-ui, sans-serif';
  ctx.fillText(Math.round(f.avgKmh) + ' km/h', sx + 28, 274);

  ctx.fillStyle = '#1e293b';
  rrect(ctx, sx + 28, 298, sw - 56, 20, 10);
  ctx.fill();
  const barW = Math.max(12, Math.min(1, f.avgKmh / 65.0) * (sw - 56));
  ctx.fillStyle = spdCol;
  rrect(ctx, sx + 28, 298, barW, 20, 10);
  ctx.fill();

  const gx = sx + 28, gy = 344, gw = sw - 56, gh = 136;
  ctx.fillStyle = 'rgba(11,17,32,0.75)';
  rrect(ctx, gx, gy, gw, gh, 12);
  ctx.fill();

  const refY = gy + gh - (60 / 75) * gh;
  ctx.strokeStyle = 'rgba(148,163,184,0.28)';
  ctx.setLineDash([6, 6]);
  ctx.beginPath(); ctx.moveTo(gx + 8, refY); ctx.lineTo(gx + gw - 8, refY); ctx.stroke();
  ctx.setLineDash([]);

  ctx.strokeStyle = spdCol;
  ctx.lineWidth = 3.5;
  ctx.beginPath();
  for (let k = 0; k <= fIdx; k += 2) {
    const px = gx + 10 + (k / Math.max(1, frames.length - 1)) * (gw - 20);
    const py = gy + gh - 8 - (Math.min(75, frames[k].avgKmh) / 75) * (gh - 18);
    if (k === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
  }
  ctx.stroke();

  const bw = (sw - 22) / 2;
  ctx.fillStyle = 'rgba(15,23,42,0.92)';
  ctx.strokeStyle = f.stopped > 4 ? 'rgba(251,113,133,0.45)' : 'rgba(74,222,128,0.35)';
  rrect(ctx, sx, 532, bw, 268, 22);
  ctx.fill(); ctx.stroke();

  ctx.fillStyle = '#94a3b8';
  ctx.font = '800 18px Inter, system-ui, sans-serif';
  ctx.fillText('TRAPPED IN JAM', sx + 24, 578);

  ctx.fillStyle = f.stopped > 4 ? '#fb7185' : '#4ade80';
  ctx.font = '900 84px Inter, system-ui, sans-serif';
  ctx.fillText(String(f.stopped), sx + 24, 688);

  ctx.fillStyle = '#64748b';
  ctx.font = '700 18px Inter, system-ui, sans-serif';
  ctx.fillText('of 40 cars (<22 km/h)', sx + 24, 756);

  const rx = sx + bw + 22;
  ctx.fillStyle = 'rgba(15,23,42,0.92)';
  ctx.strokeStyle = 'rgba(250,204,21,0.35)';
  rrect(ctx, rx, 532, bw, 268, 22);
  ctx.fill(); ctx.stroke();

  ctx.fillStyle = '#94a3b8';
  ctx.font = '800 18px Inter, system-ui, sans-serif';
  ctx.fillText('HARD BRAKES', rx + 24, 578);

  ctx.fillStyle = '#facc15';
  ctx.font = '900 84px Inter, system-ui, sans-serif';
  ctx.fillText(String(f.hardBrakes), rx + 24, 688);

  ctx.fillStyle = '#64748b';
  ctx.font = '700 18px Inter, system-ui, sans-serif';
  ctx.fillText('emergency slams', rx + 24, 756);

  ctx.restore();
}

function drawPolicyOverlay(ctx, badge, title, bullets, accent) {
  const ox = 158, oy = 205, ow = 920, oh = 395;
  ctx.save();
  ctx.fillStyle = 'rgba(11, 17, 32, 0.94)';
  ctx.strokeStyle = accent;
  ctx.lineWidth = 3;
  ctx.shadowColor = 'rgba(0,0,0,0.65)';
  ctx.shadowBlur = 32;
  rrect(ctx, ox, oy, ow, oh, 26);
  ctx.fill();
  ctx.shadowBlur = 0;
  ctx.stroke();

  ctx.fillStyle = accent;
  ctx.font = '900 20px Inter, system-ui, sans-serif';
  ctx.textAlign = 'center';
  ctx.fillText(badge, ox + ow / 2, oy + 58);

  ctx.fillStyle = '#f8fafc';
  ctx.font = '900 42px Inter, system-ui, sans-serif';
  ctx.fillText(title, ox + ow / 2, oy + 118);

  ctx.strokeStyle = 'rgba(148,163,184,0.22)';
  ctx.lineWidth = 1.5;
  ctx.beginPath(); ctx.moveTo(ox + 60, oy + 148); ctx.lineTo(ox + ow - 60, oy + 148); ctx.stroke();

  ctx.textAlign = 'left';
  ctx.font = '700 24px Inter, system-ui, sans-serif';
  bullets.forEach((b, idx) => {
    ctx.fillStyle = accent;
    ctx.beginPath(); ctx.arc(ox + 72, oy + 206 + idx * 62 - 8, 6, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = '#e2e8f0';
    ctx.fillText(b, ox + 96, oy + 206 + idx * 62);
  });
  ctx.restore();
}

function drawIntroScene(ctx, p) {
  ctx.save();
  ctx.fillStyle = 'rgba(15,23,42,0.92)';
  ctx.strokeStyle = 'rgba(56,189,248,0.28)';
  ctx.lineWidth = 2;
  rrect(ctx, 0, 0, 1840, 800, 26);
  ctx.fill(); ctx.stroke();

  const cx = 440, cy = 400, R = 210;
  ctx.strokeStyle = '#1e293b';
  ctx.lineWidth = 44;
  ctx.beginPath(); ctx.arc(cx, cy, R, 0, Math.PI * 2); ctx.stroke();
  ctx.strokeStyle = 'rgba(74,222,128,0.45)';
  ctx.lineWidth = 2;
  ctx.setLineDash([10, 12]);
  ctx.beginPath(); ctx.arc(cx, cy, R, 0, Math.PI * 2); ctx.stroke();
  ctx.setLineDash([]);

  for (let i = 0; i < 20; i++) {
    const a = (i / 20) * Math.PI * 2 + p * 1.8;
    drawCarShape(ctx, cx + Math.cos(a) * R, cy + Math.sin(a) * R, a + Math.PI / 2, '#4ade80', false, 0, 1.0);
  }

  ctx.fillStyle = '#4ade80';
  ctx.font = '900 54px Inter, system-ui, sans-serif';
  ctx.textAlign = 'center';
  ctx.fillText('60 km/h', cx, cy + 8);
  ctx.fillStyle = '#94a3b8';
  ctx.font = '800 20px Inter, system-ui, sans-serif';
  ctx.fillText('40 IDENTICAL CARS', cx, cy + 48);

  const rules = [
    ['✓', '#4ade80', '40 Identical Cars • Evenly Spaced (19m)'],
    ['✓', '#4ade80', 'Exact Same Speed (60 km/h Cruise)'],
    ['✓', '#4ade80', 'Zero Red Lights, Merges, or Crashes'],
    ['✗', '#fb7185', 'Intuition: Smooth Traffic Glides Forever']
  ];
  rules.forEach((r, idx) => {
    const ry = 135 + idx * 140;
    const vis = Math.min(1, Math.max(0, (p * 4.5) - idx * 0.45 + 0.35));
    ctx.save();
    ctx.globalAlpha = vis;
    ctx.fillStyle = 'rgba(11,17,32,0.88)';
    ctx.strokeStyle = r[1] + '55';
    ctx.lineWidth = 2;
    rrect(ctx, 810, ry, 920, 108, 18);
    ctx.fill(); ctx.stroke();

    ctx.fillStyle = r[1];
    ctx.font = '900 38px Inter, system-ui, sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText(r[0], 865, ry + 67);

    ctx.fillStyle = '#f8fafc';
    ctx.font = '800 30px Inter, system-ui, sans-serif';
    ctx.textAlign = 'left';
    ctx.fillText(r[2], 915, ry + 64);
    ctx.restore();
  });
  ctx.restore();
}

function drawDuelScene(ctx, p) {
  ctx.save();
  ctx.fillStyle = 'rgba(15,23,42,0.92)';
  ctx.strokeStyle = 'rgba(56,189,248,0.28)';
  ctx.lineWidth = 2;
  rrect(ctx, 0, 0, 1840, 800, 26);
  ctx.fill(); ctx.stroke();

  const ly = 420;
  ctx.fillStyle = '#1e293b';
  ctx.fillRect(90, ly - 70, 1660, 140);
  ctx.strokeStyle = 'rgba(250,204,21,0.35)';
  ctx.lineWidth = 3;
  ctx.setLineDash([28, 24]);
  ctx.beginPath(); ctx.moveTo(90, ly); ctx.lineTo(1750, ly); ctx.stroke();
  ctx.setLineDash([]);

  const tap = Math.max(0, Math.min(1, (p - 0.12) / 0.16));
  const lag2 = Math.max(0, Math.min(1, (p - 0.30) / 0.18));
  const lag3 = Math.max(0, Math.min(1, (p - 0.50) / 0.20));

  const c1x = 1360 + p * 120 - tap * 55;
  const c2x = 890 + p * 120 - lag2 * 105;
  const c3x = 410 + p * 120 - lag3 * 165;

  const s1 = Math.round(60 - tap * 15);
  const s2 = Math.round(60 - lag2 * 30);
  const s3 = Math.round(60 - lag3 * 52);

  drawCarShape(ctx, c1x, ly, 0, tap > 0.1 ? '#facc15' : '#4ade80', tap > 0.1, 0, 3.2);
  drawCarShape(ctx, c2x, ly, 0, lag2 > 0.1 ? '#f97316' : '#4ade80', lag2 > 0.1, 0, 3.2);
  drawCarShape(ctx, c3x, ly, 0, lag3 > 0.1 ? '#fb7185' : '#4ade80', lag3 > 0.1, 0, 3.2);

  const badges = [
    [c3x, 'CAR #3', s3 + ' km/h', lag3 > 0.1 ? 'HARD STOP (-85%)' : 'CRUISING', lag3 > 0.1 ? '#fb7185' : '#4ade80'],
    [c2x, 'CAR #2', s2 + ' km/h', lag2 > 0.1 ? '0.8s LATE (-50%)' : 'CRUISING', lag2 > 0.1 ? '#f97316' : '#4ade80'],
    [c1x, 'CAR #1', s1 + ' km/h', tap > 0.1 ? '0.5s TAP (-25%)' : 'CRUISING', tap > 0.1 ? '#facc15' : '#4ade80']
  ];
  badges.forEach(([bx, title, spd, tag, col]) => {
    ctx.fillStyle = 'rgba(11,17,32,0.92)';
    ctx.strokeStyle = col;
    ctx.lineWidth = 2.5;
    rrect(ctx, bx - 140, 150, 280, 150, 18);
    ctx.fill(); ctx.stroke();

    ctx.textAlign = 'center';
    ctx.fillStyle = '#94a3b8';
    ctx.font = '800 20px Inter, system-ui, sans-serif';
    ctx.fillText(title, bx, 188);

    ctx.fillStyle = col;
    ctx.font = '900 44px Inter, system-ui, sans-serif';
    ctx.fillText(spd, bx, 242);

    ctx.fillStyle = '#e2e8f0';
    ctx.font = '800 18px Inter, system-ui, sans-serif';
    ctx.fillText(tag, bx, 280);
  });

  ctx.fillStyle = 'rgba(11,17,32,0.92)';
  ctx.strokeStyle = 'rgba(251,113,133,0.45)';
  rrect(ctx, 320, 580, 1200, 118, 20);
  ctx.fill(); ctx.stroke();

  ctx.fillStyle = '#facc15';
  ctx.font = '900 30px Inter, system-ui, sans-serif';
  ctx.textAlign = 'center';
  ctx.fillText('BRAKE AMPLIFICATION:  -25%  →  -50%  →  FULL STOP', 920, 632);
  ctx.fillStyle = '#94a3b8';
  ctx.font = '700 22px Inter, system-ui, sans-serif';
  ctx.fillText('Each 0.8-second delay forces the next driver to brake harder than the car ahead', 920, 672);
  ctx.restore();
}

function drawCompareScene(ctx, p) {
  const S = window.__EP02_STATS;
  const cols = [
    {
      title: '1. HUMAN BASELINE', sub: '0.8s Delay • 60 km/h',
      avg: S.human.avgKmh, stop: S.human.avgStopped, brk: S.human.hardBrakes,
      col: '#fb7185', badge: 'PHANTOM JAM'
    },
    {
      title: '2. SPEED LIMIT +50%', sub: '0.8s Delay • Faster Cap',
      avg: S.speed.avgKmh, stop: S.speed.avgStopped, brk: S.speed.hardBrakes,
      col: '#f97316', badge: 'VIOLENT WAVES'
    },
    {
      title: '3. 10% SMART CARS', sub: '4 Cyan Shock Absorbers',
      avg: S.smart.avgKmh, stop: S.smart.avgStopped, brk: S.smart.hardBrakes,
      col: '#4ade80', badge: 'JAM ELIMINATED'
    },
    {
      title: '4. GAP JUMPERS', sub: '4 Smart + 4 Tailgaters',
      avg: S.cutin.avgKmh, stop: S.cutin.avgStopped, brk: S.cutin.hardBrakes,
      col: '#facc15', badge: 'BUFFER BROKEN'
    }
  ];

  const cw = 436, gap = 32;
  cols.forEach((c, idx) => {
    const x = idx * (cw + gap);
    const anim = Math.min(1, Math.max(0.25, p * 4.0 - idx * 0.25 + 0.3));
    ctx.save();
    ctx.fillStyle = 'rgba(15,23,42,0.94)';
    ctx.strokeStyle = c.col + '88';
    ctx.lineWidth = 2.5;
    rrect(ctx, x, 20, cw, 760, 24);
    ctx.fill(); ctx.stroke();

    ctx.textAlign = 'center';
    ctx.fillStyle = c.col;
    ctx.font = '900 24px Inter, system-ui, sans-serif';
    ctx.fillText(c.title, x + cw / 2, 74);

    ctx.fillStyle = '#94a3b8';
    ctx.font = '700 18px Inter, system-ui, sans-serif';
    ctx.fillText(c.sub, x + cw / 2, 108);

    const maxH = 260;
    const bh = Math.max(30, (c.avg / 65.0) * maxH * anim);
    const by = 430 - bh;
    ctx.fillStyle = 'rgba(11,17,32,0.75)';
    rrect(ctx, x + 138, 160, 160, 270, 16);
    ctx.fill();

    ctx.fillStyle = c.col;
    rrect(ctx, x + 138, by, 160, bh, 16);
    ctx.fill();

    ctx.fillStyle = '#f8fafc';
    ctx.font = '900 42px Inter, system-ui, sans-serif';
    ctx.fillText(c.avg + ' km/h', x + cw / 2, 488);
    ctx.fillStyle = '#94a3b8';
    ctx.font = '700 17px Inter, system-ui, sans-serif';
    ctx.fillText('AVERAGE SPEED', x + cw / 2, 518);

    ctx.fillStyle = '#cbd5e1';
    ctx.font = '800 22px Inter, system-ui, sans-serif';
    ctx.fillText('Stopped Cars: ' + c.stop + ' / 40', x + cw / 2, 580);
    ctx.fillText('Hard Brakes: ' + c.brk, x + cw / 2, 622);

    ctx.fillStyle = c.col + '26';
    ctx.strokeStyle = c.col;
    ctx.lineWidth = 2;
    rrect(ctx, x + 58, 678, cw - 116, 58, 14);
    ctx.fill(); ctx.stroke();
    ctx.fillStyle = c.col;
    ctx.font = '900 21px Inter, system-ui, sans-serif';
    ctx.fillText(c.badge, x + cw / 2, 715);
    ctx.restore();
  });
}

function drawFinaleScene(ctx, p) {
  const a1 = Math.min(1, p * 6.0 + 0.25);
  const a2 = Math.min(1, Math.max(0.2, (p - 0.08) * 6.0 + 0.25));

  ctx.save();
  ctx.fillStyle = 'rgba(15,23,42,0.94)';
  ctx.strokeStyle = 'rgba(56,189,248,0.28)';
  ctx.lineWidth = 2;
  rrect(ctx, 0, 10, 1840, 780, 26);
  ctx.fill(); ctx.stroke();

  ctx.textAlign = 'center';
  ctx.fillStyle = '#f8fafc';
  ctx.font = '900 48px Inter, system-ui, sans-serif';
  ctx.fillText('IT IS NOT JUST THE ROAD — IT IS THE REACTION', 920, 96);

  const cards = [
    ['0.8s HUMAN LAG', 'Late reactions amplify small brake taps into permanent backward waves', '#fb7185'],
    ['10% SHOCK ABSORBERS', 'Just 4 calm buffer cars absorb waves and restore full speed for 40', '#38bdf8'],
    ['GAP JUMPERS', 'Stealing protective buffers forces sudden stops and re-ignites chaos', '#facc15']
  ];
  ctx.save();
  ctx.globalAlpha = a1;
  cards.forEach(([t, d, col], idx) => {
    const cx = 80 + idx * 575;
    ctx.fillStyle = 'rgba(11,17,32,0.90)';
    ctx.strokeStyle = col + '88';
    ctx.lineWidth = 2.5;
    rrect(ctx, cx, 145, 530, 185, 20);
    ctx.fill(); ctx.stroke();

    ctx.fillStyle = col;
    ctx.font = '900 28px Inter, system-ui, sans-serif';
    ctx.fillText(t, cx + 265, 204);

    ctx.fillStyle = '#cbd5e1';
    ctx.font = '700 21px Inter, system-ui, sans-serif';
    const words = d.split(' ');
    const mid = Math.ceil(words.length / 2);
    ctx.fillText(words.slice(0, mid).join(' '), cx + 265, 254);
    ctx.fillText(words.slice(mid).join(' '), cx + 265, 288);
  });
  ctx.restore();

  ctx.save();
  ctx.globalAlpha = a2;
  ctx.fillStyle = '#38bdf8';
  ctx.font = '900 26px Inter, system-ui, sans-serif';
  ctx.fillText('VOTE IN THE COMMENTS • NEXT SIMLOGIC EXPERIMENT', 920, 412);

  const votes = [
    ['A', 'DEBT & INTEREST', 'Allowing negative balances & loans in the $100 room', '#4ade80'],
    ['B', 'HARD WEALTH CAP', 'Putting a strict maximum cash ceiling on every player', '#fb7185'],
    ['C', "PRISONER'S DILEMMA", '60 cooperators, cheaters & grudge-holders evolving', '#38bdf8']
  ];
  votes.forEach(([letter, title, desc, col], idx) => {
    const vx = 80 + idx * 575;
    ctx.fillStyle = 'rgba(11,17,32,0.92)';
    ctx.strokeStyle = col;
    ctx.lineWidth = 2.5;
    rrect(ctx, vx, 452, 530, 265, 22);
    ctx.fill(); ctx.stroke();

    ctx.fillStyle = col;
    rrect(ctx, vx + 225, 480, 80, 62, 14);
    ctx.fill();
    ctx.fillStyle = '#0b1120';
    ctx.font = '900 38px Inter, system-ui, sans-serif';
    ctx.fillText(letter, vx + 265, 524);

    ctx.fillStyle = '#f8fafc';
    ctx.font = '900 28px Inter, system-ui, sans-serif';
    ctx.fillText(title, vx + 265, 595);

    ctx.fillStyle = '#94a3b8';
    ctx.font = '700 20px Inter, system-ui, sans-serif';
    const w = desc.split(' ');
    const m = Math.ceil(w.length / 2);
    ctx.fillText(w.slice(0, m).join(' '), vx + 265, 642);
    ctx.fillText(w.slice(m).join(' '), vx + 265, 674);
  });
  ctx.restore();
  ctx.restore();
}

// ============================================================
// SCENE RENDERER & TIMELINE SYNC
// ============================================================
function estimateBeatStarts(beats, dur) {
  const weights = beats.map(b => {
    const s = b.say || '';
    const punct = (s.match(/[.!?]/g) || []).length * 10 + (s.match(/[,;—]/g) || []).length * 4;
    return Math.max(12, s.length + punct);
  });
  const total = weights.reduce((a, b) => a + b, 0);
  const out = [];
  let acc = 0;
  for (let i = 0; i < weights.length; i++) {
    out.push((acc / total) * dur);
    acc += weights[i];
  }
  return out;
}

function renderScene(sceneIndex, t, dur, beatStarts) {
  const sc = SCENES[sceneIndex];
  if (!sc) return;
  const el = document.getElementById('scene-' + sceneIndex);
  if (!el) return;

  const p = Math.max(0, Math.min(1, dur > 0 ? t / dur : 0));
  const starts = (Array.isArray(beatStarts) && beatStarts.length === sc.beats.length)
    ? beatStarts
    : estimateBeatStarts(sc.beats, dur);

  let bIdx = 0;
  for (let k = 0; k < starts.length; k++) {
    if (t >= starts[k] - 0.04) bIdx = k;
  }
  const capEl = el.querySelector('.caption-box');
  if (capEl && sc.beats[bIdx]) {
    capEl.innerHTML = sc.beats[bIdx].caption;
  }

  const canvas = el.querySelector('canvas.stage-canvas');
  if (!canvas) return;
  const ctx = canvas.getContext('2d');
  ctx.clearRect(0, 0, canvas.width, canvas.height);

  const mode = sc.mode;
  if (mode === 'intro') { drawIntroScene(ctx, p); return; }
  if (mode === 'duel') { drawDuelScene(ctx, p); return; }
  if (mode === 'compare') { drawCompareScene(ctx, p); return; }
  if (mode === 'finale') { drawFinaleScene(ctx, p); return; }

  let frames = SIM_HUMAN, fStart = 0, fEnd = 220;
  let sbCfg = {
    ruleTitle: '0.8s HUMAN REACTION', ruleSub: '40 Human Drivers • 60 km/h',
    accent: '#fb7185', toggleOn: true
  };
  let ringOpts = { isSmart: false, showSmartLegend: false, showAggLegend: false };
  let overlay = null;

  if (mode === 'human_early') {
    frames = SIM_HUMAN; fStart = 0; fEnd = 250;
    sbCfg = { ruleTitle: '40 HUMAN DRIVERS', ruleSub: '0.5s Brake Tap at t=2.5s', accent: '#facc15', toggleOn: true };
  } else if (mode === 'human_late') {
    frames = SIM_HUMAN; fStart = 250; fEnd = 520;
    sbCfg = { ruleTitle: 'STRING INSTABILITY', ruleSub: 'Backward Shockwave Loop', accent: '#fb7185', toggleOn: true };
  } else if (mode === 'human_cost') {
    frames = SIM_HUMAN; fStart = 480; fEnd = 620;
    sbCfg = { ruleTitle: 'PHANTOM JAM ACTIVE', ruleSub: 'Zero Obstacles • Endless Jam', accent: '#fb7185', toggleOn: true };
  } else if (mode === 'human_relay') {
    frames = SIM_HUMAN; fStart = 500; fEnd = 685;
    sbCfg = { ruleTitle: 'ACCORDION EFFECT', ruleSub: 'Constant Brake & Surge', accent: '#fb7185', toggleOn: true };
  } else if (mode === 'speed_intro') {
    frames = SIM_SPEED; fStart = 0; fEnd = 90;
    sbCfg = { ruleTitle: 'SPEED LIMIT +50%', ruleSub: 'Same 40 Humans • Faster Cap', accent: '#f97316', toggleOn: true };
    overlay = {
      badge: 'POLICY EXPERIMENT #1',
      title: '+50% HIGHER SPEED LIMIT',
      bullets: [
        'Reset all 40 human drivers to equal spacing',
        'Keep identical 0.8s reaction delay & 0.5s tap',
        'Raise maximum speed cap by +50%'
      ],
      accent: '#f97316'
    };
  } else if (mode === 'speed_run') {
    frames = SIM_SPEED; fStart = 90; fEnd = 660;
    sbCfg = { ruleTitle: 'SPEED LIMIT +50%', ruleSub: 'Stronger Wave Amplification', accent: '#f97316', toggleOn: true };
  } else if (mode === 'smart_intro') {
    frames = SIM_SMART; fStart = 0; fEnd = 110;
    sbCfg = { ruleTitle: '10% SMART BUFFER CARS', ruleSub: '4 Cyan AVs + 36 Humans', accent: '#38bdf8', toggleOn: true };
    ringOpts = { isSmart: false, showSmartLegend: true, showAggLegend: false };
    overlay = {
      badge: 'POLICY EXPERIMENT #2',
      title: '10% SMART BUFFER CARS',
      bullets: [
        '36 ordinary human drivers stay untouched',
        'Replace just 4 cars (10%) with cyan Smart AVs',
        'Smart cars hold a calm cushion & absorb waves'
      ],
      accent: '#38bdf8'
    };
  } else if (mode === 'smart_run') {
    frames = SIM_SMART; fStart = 110; fEnd = 680;
    sbCfg = { ruleTitle: '10% SMART BUFFER CARS', ruleSub: 'Shock-Absorber Damping ON', accent: '#4ade80', toggleOn: true };
    ringOpts = { isSmart: true, showSmartLegend: true, showAggLegend: false };
  } else if (mode === 'cutin_intro') {
    frames = SIM_CUTIN; fStart = 0; fEnd = 110;
    sbCfg = { ruleTitle: '4 AGGRESSIVE DRIVERS', ruleSub: 'Gap Jumpers vs Smart Cars', accent: '#f97316', toggleOn: true };
    ringOpts = { isSmart: false, showSmartLegend: true, showAggLegend: true };
    overlay = {
      badge: 'THE REAL-WORLD TWIST',
      title: '4 AGGRESSIVE GAP JUMPERS',
      bullets: [
        'Keep the exact same 4 cyan Smart Cars active',
        'Add 4 orange tailgaters (10% of the road)',
        'Aggressive drivers surge into every buffer gap'
      ],
      accent: '#f97316'
    };
  } else if (mode === 'cutin_run') {
    frames = SIM_CUTIN; fStart = 110; fEnd = 680;
    sbCfg = { ruleTitle: 'BUFFERS COLLAPSED', ruleSub: '4 Tailgaters Re-Ignite Jam', accent: '#fb7185', toggleOn: true };
    ringOpts = { isSmart: false, showSmartLegend: true, showAggLegend: true };
  }

  const fIdx = Math.min(frames.length - 1, Math.max(0, Math.round(fStart + (fEnd - fStart) * p)));
  const f = frames[fIdx];

  drawArenaFrame(ctx, sc.arena_label, 'SIM TIME: ' + f.t.toFixed(1) + 's');
  drawRingHighway(ctx, f, ringOpts);
  drawSidebar(ctx, frames, fIdx, sbCfg);

  if (overlay) {
    drawPolicyOverlay(ctx, overlay.badge, overlay.title, overlay.bullets, overlay.accent);
  }
}

window.__simSeek = function(t, sceneIndex, dur, beatStarts) {
  renderScene(sceneIndex, t, dur, beatStarts);
};

window.motionSeek = function(t, sceneIndex, dur, meta) {
  const bs = (meta && Array.isArray(meta.beatStarts)) ? meta.beatStarts : null;
  renderScene(sceneIndex, t, dur, bs);
};

window.addEventListener('DOMContentLoaded', () => {
  SCENES.forEach((_, i) => renderScene(i, 0.5, 36.0, null));
});
</script>
</body>
</html>
"""

def build(script_path: Path, out_path: Path):
    data = json.loads(script_path.read_text(encoding="utf-8"))
    scenes = data["scenes"]
    parts = []
    for idx, sc in enumerate(scenes):
        narration = " ".join(b["say"].strip() for b in sc["beats"])
        chap = html.escape(sc["chapter"])
        first_cap = sc["beats"][0]["caption"]
        nar_attr = html.escape(narration, quote=True)
        parts.append(
            f'<section class="scene" id="scene-{idx}" data-narration="{nar_attr}" data-hold="0.22">\n'
            f'  <div class="grid-bg"></div>\n'
            f'  <div class="topbar">\n'
            f'    <div class="chap-pill"><span class="chap-dot"></span>{chap}</div>\n'
            f'    <div class="brand-pill">SIMLOGIC</div>\n'
            f'  </div>\n'
            f'  <div class="stage-wrap"><canvas class="stage-canvas" width="1840" height="800"></canvas></div>\n'
            f'  <div class="caption-wrap"><div class="caption-box">{first_cap}</div></div>\n'
            f'</section>'
        )
    out_html = (
        TEMPLATE
        .replace("__SCENES_HTML__", "\n".join(parts))
        .replace("__SCENES_JSON__", json.dumps(scenes, ensure_ascii=False))
    )
    out_path.write_text(out_html, encoding="utf-8")
    words = sum(len(b["say"].split()) for s in scenes for b in s["beats"])
    print(f"BUILT EPISODE HTML -> {out_path} ({out_path.stat().st_size:,} bytes, {len(scenes)} scenes, {words} words)")

if __name__ == "__main__":
    build(Path(sys.argv[1]), Path(sys.argv[2]))
