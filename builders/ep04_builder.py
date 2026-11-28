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
<title>SimLogic Ep04 - Bubble & Crash</title>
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
  section.scene.theme-gold {
    background: radial-gradient(circle at 30% 42%, #241d0f 0%, #0b1120 68%);
  }
  section.scene.theme-crash {
    background: radial-gradient(circle at 30% 42%, #29111b 0%, #0b1120 68%);
  }
  section.scene.theme-breaker {
    background: radial-gradient(circle at 30% 42%, #0e2438 0%, #0b1120 68%);
  }
  section.scene.theme-profit {
    background: radial-gradient(circle at 30% 42%, #0e2620 0%, #0b1120 68%);
  }
  section.scene.theme-summary {
    background: radial-gradient(circle at 50% 35%, #171d33 0%, #090d18 72%);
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
// DETERMINISTIC 60-TRADER BUBBLE & CRASH ENGINE
// ============================================================
const N_TRADERS = 60;
const TOTAL_ROUNDS = 80;

function makeRng(seed) {
  let s = seed >>> 0;
  return function() {
    s = (s + 0x6D2B79F5) >>> 0;
    let t = s;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function runMarket(mode, seed = 104) {
  const rng = makeRng(seed);
  const cash = new Float64Array(N_TRADERS).fill(1000.0);
  const shares = new Float64Array(N_TRADERS).fill(0.0);
  const avgBuy = new Float64Array(N_TRADERS).fill(0.0);

  let price = 100.0;
  let fairVal = 100.0;
  let prevPrice = 100.0;
  let hype = 0.0;
  let circuitTrips = 0;

  const rounds = [];
  for (let r = 0; r <= TOTAL_ROUNDS; r++) {
    let underwater = 0;
    let totalEq = 0;
    const eqArr = [];

    for (let i = 0; i < N_TRADERS; i++) {
      const eq = cash[i] + shares[i] * price;
      eqArr.push(eq);
      totalEq += eq;
      if (eq < 995.0 || (shares[i] > 0.1 && avgBuy[i] > price + 3.0)) {
        underwater++;
      }
    }
    eqArr.sort((a, b) => a - b);
    let top6 = 0;
    for (let k = N_TRADERS - 6; k < N_TRADERS; k++) top6 += eqArr[k];
    const top10Share = Number(((top6 / Math.max(1, totalEq)) * 100).toFixed(1));

    rounds.push({
      round: r,
      price: Number(price.toFixed(2)),
      fairVal: Number(fairVal.toFixed(2)),
      hypePct: Number((hype * 100).toFixed(1)),
      avgEquity: Math.round(totalEq / N_TRADERS),
      underwater,
      top10Share,
      circuitTrips,
      equities: eqArr
    });

    if (r === TOTAL_ROUNDS) break;

    fairVal = 100.0 + r * 0.10;
    const pctMove = (price - prevPrice) / Math.max(1.0, prevPrice);

    if (r < 42) {
      let hypePush = (mode !== 'profit_rule') ? 0.030 : 0.014;
      if (mode === 'late_buyers' && r > 24) hypePush += 0.011;
      hype = Math.min(1.30, Math.max(0.0, hype + hypePush + (rng() - 0.45) * 0.03));
    } else {
      let dropForce = (mode === 'fomo_panic') ? 0.056 : ((mode === 'late_buyers') ? 0.052 : ((mode === 'circuit_breaker') ? 0.025 : 0.020));
      if (mode === 'circuit_breaker' && pctMove < -0.01) {
        circuitTrips++;
        dropForce *= 0.45;
      }
      hype = Math.max(-0.48, hype - dropForce + (rng() - 0.55) * 0.025);
    }

    let buyPress = 0.0;
    let sellPress = 0.0;

    for (let i = 0; i < N_TRADERS; i++) {
      if (mode === 'profit_rule' && i < 22) {
        if (price > 140.0 && shares[i] >= 1.0) {
          const sellAmt = Math.min(shares[i], 2.0);
          shares[i] -= sellAmt;
          if (shares[i] < 0.05) avgBuy[i] = 0.0;
          cash[i] += sellAmt * price;
          sellPress += sellAmt;
        } else if (price < 95.0 && cash[i] >= price * 1.5 && r >= 45) {
          const buyAmt = 1.5;
          const totSh = shares[i] + buyAmt;
          avgBuy[i] = (shares[i] * avgBuy[i] + buyAmt * price) / totSh;
          shares[i] = totSh;
          cash[i] -= buyAmt * price;
          buyPress += buyAmt;
        }
        continue;
      }

      if (mode === 'late_buyers' && i >= 34) {
        if (r >= 28 && r <= 42 && price > 145.0 && cash[i] >= price) {
          const buyAmt = 2.5;
          const totSh = shares[i] + buyAmt;
          avgBuy[i] = (shares[i] * avgBuy[i] + buyAmt * price) / totSh;
          shares[i] = totSh;
          cash[i] -= buyAmt * price;
          buyPress += buyAmt;
        } else if (r > 45 && price < prevPrice && shares[i] > 0) {
          const sellAmt = Math.min(shares[i], 0.8);
          shares[i] -= sellAmt;
          if (shares[i] < 0.05) avgBuy[i] = 0.0;
          cash[i] += sellAmt * price;
          sellPress += sellAmt;
        }
        continue;
      }

      if (r < 42) {
        if (rng() < 0.44 && cash[i] >= price) {
          let buyAmt = 1.0 + (hype > 0.40 ? 1.0 : 0.0);
          buyAmt = Math.min(buyAmt, cash[i] / price);
          const totSh = shares[i] + buyAmt;
          avgBuy[i] = (shares[i] * avgBuy[i] + buyAmt * price) / Math.max(1e-9, totSh);
          shares[i] = totSh;
          cash[i] -= buyAmt * price;
          buyPress += buyAmt;
        }
      } else {
        const sellProb = (mode === 'fomo_panic') ? 0.35 : 0.22;
        if (shares[i] > 0 && rng() < sellProb) {
          const sellAmt = Math.min(shares[i], 0.9);
          shares[i] -= sellAmt;
          if (shares[i] < 0.05) avgBuy[i] = 0.0;
          cash[i] += sellAmt * price;
          sellPress += sellAmt;
        }
      }
    }

    const netFlow = (buyPress - sellPress) * 0.005;
    prevPrice = price;
    const targetPrice = fairVal * (1.0 + hype) + netFlow * 28.0;
    price = Math.max(36.0, price + (targetPrice - price) * 0.25);
  }
  return rounds;
}

const SIM_FOMO = runMarket('fomo_panic', 104);
const SIM_BREAKER = runMarket('circuit_breaker', 104);
const SIM_PROFIT = runMarket('profit_rule', 104);
const SIM_LATE = runMarket('late_buyers', 104);

window.__EP04_STATS = {
  fomo: SIM_FOMO[TOTAL_ROUNDS],
  fomoPeak: Math.max(...SIM_FOMO.map(x => x.price)),
  breaker: SIM_BREAKER[TOTAL_ROUNDS],
  breakerPeak: Math.max(...SIM_BREAKER.map(x => x.price)),
  profit: SIM_PROFIT[TOTAL_ROUNDS],
  profitPeak: Math.max(...SIM_PROFIT.map(x => x.price)),
  late: SIM_LATE[TOTAL_ROUNDS],
  latePeak: Math.max(...SIM_LATE.map(x => x.price))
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

function fmtUsd(v) {
  return '$' + Number(v).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

function fmtIntUsd(v) {
  return '$' + Math.round(v).toLocaleString('en-US');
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

function drawMarketArena(ctx, rounds, rIdx) {
  const snap = rounds[rIdx];
  ctx.save();

  // Top section (y=72..430): Price vs Fair Value chart
  const cx = 28, cy = 72, cw = 1178, ch = 356;
  ctx.fillStyle = 'rgba(11, 17, 32, 0.90)';
  ctx.strokeStyle = 'rgba(148, 163, 184, 0.22)';
  ctx.lineWidth = 2;
  rrect(ctx, cx, cy, cw, ch, 18);
  ctx.fill(); ctx.stroke();

  ctx.fillStyle = '#94a3b8';
  ctx.font = '800 16px Inter, system-ui, sans-serif';
  ctx.textAlign = 'left';
  ctx.fillText('LIVE ASSET PRICE VS. FAIR VALUE ($0 - $260)', cx + 22, cy + 30);

  // Legend badges on chart header
  ctx.fillStyle = '#facc15';
  ctx.fillText('— MARKET PRICE: ' + fmtUsd(snap.price), cx + 430, cy + 30);
  ctx.fillStyle = '#4ade80';
  ctx.fillText('-- FAIR VALUE: ' + fmtUsd(snap.fairVal), cx + 870, cy + 30);

  const px0 = cx + 36, py0 = cy + 52, pw = cw - 72, ph = ch - 76;
  const maxP = 260;

  // Fair value dashed line
  ctx.save();
  ctx.setLineDash([8, 8]);
  ctx.strokeStyle = '#4ade80';
  ctx.lineWidth = 2.5;
  ctx.beginPath();
  for (let k = 0; k < rounds.length; k++) {
    const x = px0 + (k / (rounds.length - 1)) * pw;
    const y = py0 + ph - (Math.min(maxP, rounds[k].fairVal) / maxP) * ph;
    if (k === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
  }
  ctx.stroke();
  ctx.restore();

  // Market price line up to rIdx
  const pCol = snap.price >= 140 ? '#facc15' : (snap.price < 85 ? '#fb7185' : '#38bdf8');
  ctx.strokeStyle = pCol;
  ctx.lineWidth = 4;
  ctx.beginPath();
  for (let k = 0; k <= rIdx; k++) {
    const x = px0 + (k / (rounds.length - 1)) * pw;
    const y = py0 + ph - (Math.min(maxP, rounds[k].price) / maxP) * ph;
    if (k === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
  }
  ctx.stroke();

  // Bottom section (y=446..742): 60 trader portfolio tiles (12 cols x 5 rows)
  const gx = 28, gy = 446, gw = 1178, gh = 296;
  const cols = 12, rows = 5, gapX = 10, gapY = 10;
  const tw = (gw - gapX * (cols - 1)) / cols;
  const th = (gh - gapY * (rows - 1)) / rows;

  for (let i = 0; i < N_TRADERS; i++) {
    const r = Math.floor(i / cols);
    const c = i % cols;
    const x = gx + c * (tw + gapX);
    const y = gy + r * (th + gapY);
    const eq = snap.equities[i] || 1000;
    const col = eq >= 1060 ? '#4ade80' : (eq >= 985 ? '#38bdf8' : '#fb7185');

    ctx.fillStyle = 'rgba(11, 17, 32, 0.88)';
    ctx.strokeStyle = col + '99';
    ctx.lineWidth = 1.8;
    rrect(ctx, x, y, tw, th, 8);
    ctx.fill(); ctx.stroke();

    ctx.fillStyle = col;
    ctx.font = '900 15px Inter, system-ui, sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText(fmtIntUsd(eq), x + tw / 2, y + th / 2 + 6);
  }

  // Legend row at y=778
  const legs = [
    ['#4ade80', 'Above $1,060'],
    ['#38bdf8', 'Near $1,000'],
    ['#fb7185', 'Underwater'],
    ['#facc15', 'Hype / Price Curve']
  ];
  let curX = 28;
  const ly = 778;
  ctx.font = '700 16px Inter, system-ui, sans-serif';
  ctx.textAlign = 'left';
  for (const [col, txt] of legs) {
    ctx.fillStyle = col;
    ctx.beginPath(); ctx.arc(curX + 7, ly - 5, 6, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = '#cbd5e1';
    ctx.fillText(txt, curX + 20, ly);
    curX += ctx.measureText(txt).width + 44;
  }
  ctx.restore();
}

function drawSidebar(ctx, rounds, rIdx, cfg) {
  const sx = 1265, sw = 575;
  const snap = rounds[rIdx];
  ctx.save();

  // 1) Top rule card (y=0, h=112)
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
  ctx.fillStyle = cfg.accent;
  rrect(ctx, tx, ty, 74, 38, 19);
  ctx.fill();
  ctx.fillStyle = '#0b1120';
  ctx.beginPath(); ctx.arc(tx + 55, ty + 19, 13, 0, Math.PI * 2); ctx.fill();

  // 2) Main KPI card: ASSET PRICE + HYPE GAUGE (y=134, h=376)
  ctx.fillStyle = 'rgba(15,23,42,0.92)';
  ctx.strokeStyle = 'rgba(148,163,184,0.22)';
  rrect(ctx, sx, 134, sw, 376, 22);
  ctx.fill(); ctx.stroke();

  ctx.fillStyle = '#94a3b8';
  ctx.font = '800 19px Inter, system-ui, sans-serif';
  ctx.fillText('MARKET PRICE', sx + 28, 178);

  const pCol = snap.price >= 140 ? '#facc15' : (snap.price < 85 ? '#fb7185' : '#4ade80');
  ctx.fillStyle = pCol;
  ctx.font = '900 72px Inter, system-ui, sans-serif';
  ctx.fillText(fmtUsd(snap.price), sx + 28, 268);

  ctx.fillStyle = '#cbd5e1';
  ctx.font = '800 20px Inter, system-ui, sans-serif';
  ctx.fillText('HYPE SENTIMENT: ' + (snap.hypePct >= 0 ? '+' : '') + snap.hypePct + '%', sx + 28, 322);

  // Hype bar centered at midpoint
  const bx = sx + 28, by = 346, bw = sw - 56, bh = 24;
  ctx.fillStyle = '#1e293b';
  rrect(ctx, bx, by, bw, bh, 10);
  ctx.fill();
  const mid = bx + bw / 2;
  const norm = Math.max(-1, Math.min(1, snap.hypePct / 120));
  if (norm >= 0) {
    ctx.fillStyle = '#facc15';
    rrect(ctx, mid, by, norm * (bw / 2), bh, 8);
    ctx.fill();
  } else {
    ctx.fillStyle = '#fb7185';
    rrect(ctx, mid + norm * (bw / 2), by, Math.abs(norm) * (bw / 2), bh, 8);
    ctx.fill();
  }

  ctx.fillStyle = '#94a3b8';
  ctx.font = '700 18px Inter, system-ui, sans-serif';
  ctx.fillText('AVG TRADER EQUITY: ' + fmtIntUsd(snap.avgEquity), sx + 28, 424);
  ctx.fillText('TOP-6 EQUITY SHARE: ' + snap.top10Share + '%', sx + 28, 464);

  // 3) Bottom two KPI cards (y=532, h=268)
  const cw2 = (sw - 22) / 2;
  ctx.fillStyle = 'rgba(15,23,42,0.92)';
  ctx.strokeStyle = 'rgba(251,113,133,0.40)';
  rrect(ctx, sx, 532, cw2, 268, 22);
  ctx.fill(); ctx.stroke();

  ctx.fillStyle = '#94a3b8';
  ctx.font = '800 18px Inter, system-ui, sans-serif';
  ctx.fillText('UNDERWATER', sx + 24, 578);

  ctx.fillStyle = snap.underwater > 10 ? '#fb7185' : '#facc15';
  ctx.font = '900 84px Inter, system-ui, sans-serif';
  ctx.fillText(String(snap.underwater), sx + 24, 688);

  ctx.fillStyle = '#64748b';
  ctx.font = '700 18px Inter, system-ui, sans-serif';
  ctx.fillText('of 60 traders', sx + 24, 756);

  const rx = sx + cw2 + 22;
  ctx.fillStyle = 'rgba(15,23,42,0.92)';
  ctx.strokeStyle = 'rgba(56,189,248,0.35)';
  rrect(ctx, rx, 532, cw2, 268, 22);
  ctx.fill(); ctx.stroke();

  ctx.fillStyle = '#94a3b8';
  ctx.font = '800 18px Inter, system-ui, sans-serif';
  ctx.fillText('BREAKER TRIPS', rx + 24, 578);

  ctx.fillStyle = '#38bdf8';
  ctx.font = '900 84px Inter, system-ui, sans-serif';
  ctx.fillText(String(snap.circuitTrips), rx + 24, 688);

  ctx.fillStyle = '#64748b';
  ctx.font = '700 18px Inter, system-ui, sans-serif';
  ctx.fillText('dampen events', rx + 24, 756);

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
  ctx.font = '700 22px Inter, system-ui, sans-serif';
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

  ctx.fillStyle = 'rgba(11,17,32,0.92)';
  ctx.strokeStyle = 'rgba(250,204,21,0.45)';
  rrect(ctx, 70, 120, 660, 560, 24);
  ctx.fill(); ctx.stroke();

  ctx.textAlign = 'center';
  ctx.fillStyle = '#facc15';
  ctx.font = '900 68px Inter, system-ui, sans-serif';
  ctx.fillText('$100 -> $234', 400, 255);

  ctx.fillStyle = '#94a3b8';
  ctx.font = '800 23px Inter, system-ui, sans-serif';
  ctx.fillText('60 TRADERS • $1,000 EACH', 400, 312);

  ctx.fillStyle = '#fb7185';
  ctx.font = '900 40px Inter, system-ui, sans-serif';
  ctx.fillText('HYPE & PANIC SELL-OFF', 400, 430);

  ctx.fillStyle = '#38bdf8';
  ctx.font = '800 25px Inter, system-ui, sans-serif';
  ctx.fillText('Who wins, who gets caught, and what helps?', 400, 505);

  const pts = [
    ['1', '#facc15', 'Experiment 1: FOMO Climb & Crash to $58.37'],
    ['2', '#38bdf8', 'Experiment 2: Circuit Breaker ($164.98 Finish)'],
    ['3', '#4ade80', 'Experiment 3: Profit-Taking Rule ($161.17 Peak)'],
    ['4', '#fb7185', 'Experiment 4: Late Buyers After Round 28']
  ];
  pts.forEach(([num, col, txt], idx) => {
    const ry = 120 + idx * 145;
    const vis = Math.min(1, Math.max(0.25, p * 4.0 - idx * 0.25 + 0.35));
    ctx.save();
    ctx.globalAlpha = vis;
    ctx.fillStyle = 'rgba(11,17,32,0.88)';
    ctx.strokeStyle = col + '66';
    ctx.lineWidth = 2;
    rrect(ctx, 780, ry, 990, 115, 18);
    ctx.fill(); ctx.stroke();

    ctx.fillStyle = col;
    ctx.font = '900 40px Inter, system-ui, sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText(num, 835, ry + 70);

    ctx.fillStyle = '#f8fafc';
    ctx.font = '800 27px Inter, system-ui, sans-serif';
    ctx.textAlign = 'left';
    ctx.fillText(txt, 890, ry + 66);
    ctx.restore();
  });
  ctx.restore();
}

function drawMechanicsScene(ctx, p) {
  ctx.save();
  ctx.fillStyle = 'rgba(15,23,42,0.92)';
  ctx.strokeStyle = 'rgba(56,189,248,0.28)';
  ctx.lineWidth = 2;
  rrect(ctx, 0, 0, 1840, 800, 26);
  ctx.fill(); ctx.stroke();

  const cards = [
    {
      x: 70, col: '#4ade80', tag: 'FAIR VALUE BASELINE',
      big: '$100 -> $108', sub: 'Steady fundamental anchor',
      b1: 'Drifts gently upward across 80 rounds',
      b2: 'Represents steady baseline value'
    },
    {
      x: 655, col: '#facc15', tag: 'HYPE & MOMENTUM',
      big: 'FOMO RALLY', sub: 'Buyers chase rising price',
      b1: 'Lifts price well above fair value',
      b2: 'Attracts late buyers near the top'
    },
    {
      x: 1240, col: '#fb7185', tag: 'PANIC REVERSAL',
      big: 'SELL PRESSURE', sub: 'Exits accelerate on drop',
      b1: 'Pushes price sharply downward',
      b2: 'Leaves late entries underwater'
    }
  ];

  cards.forEach((c, idx) => {
    const vis = Math.min(1, Math.max(0.25, p * 4.0 - idx * 0.25 + 0.35));
    ctx.save();
    ctx.globalAlpha = vis;
    ctx.fillStyle = 'rgba(11,17,32,0.92)';
    ctx.strokeStyle = c.col + '88';
    ctx.lineWidth = 2.5;
    rrect(ctx, c.x, 110, 530, 560, 22);
    ctx.fill(); ctx.stroke();

    ctx.textAlign = 'center';
    ctx.fillStyle = c.col;
    ctx.font = '900 22px Inter, system-ui, sans-serif';
    ctx.fillText(c.tag, c.x + 265, 175);

    ctx.fillStyle = '#f8fafc';
    ctx.font = '900 44px Inter, system-ui, sans-serif';
    ctx.fillText(c.big, c.x + 265, 270);

    ctx.fillStyle = '#94a3b8';
    ctx.font = '700 21px Inter, system-ui, sans-serif';
    ctx.fillText(c.sub, c.x + 265, 325);

    ctx.strokeStyle = 'rgba(148,163,184,0.22)';
    ctx.beginPath(); ctx.moveTo(c.x + 45, 370); ctx.lineTo(c.x + 485, 370); ctx.stroke();

    ctx.textAlign = 'left';
    ctx.fillStyle = '#e2e8f0';
    ctx.font = '700 20px Inter, system-ui, sans-serif';
    ctx.fillText('• ' + c.b1, c.x + 36, 440);
    ctx.fillText('• ' + c.b2, c.x + 36, 515);
    ctx.restore();
  });
  ctx.restore();
}

function drawLessonScene(ctx, p) {
  ctx.save();
  ctx.fillStyle = 'rgba(15,23,42,0.92)';
  ctx.strokeStyle = 'rgba(56,189,248,0.28)';
  ctx.lineWidth = 2;
  rrect(ctx, 0, 0, 1840, 800, 26);
  ctx.fill(); ctx.stroke();

  ctx.textAlign = 'center';
  ctx.fillStyle = '#f8fafc';
  ctx.font = '900 44px Inter, system-ui, sans-serif';
  ctx.fillText('WHAT BUBBLES & CRASHES TEACH ABOUT RISK', 920, 110);

  const items = [
    ['1. MOMENTUM STRETCHES PRICE', 'FOMO pushes prices far above fair value — and reversals hit late buyers hardest.', '#fb7185'],
    ['2. RULES RESHAPE THE CURVE', 'Profit-taking caps the peak ($161.17); circuit breakers dampen drops ($164.98).', '#38bdf8'],
    ['3. GROWING SIMLOGIC TOGETHER', 'Subscribing and voting in the comments helps every new simulation reach more viewers.', '#4ade80']
  ];
  items.forEach(([t, d, col], idx) => {
    const y = 175 + idx * 185;
    const vis = Math.min(1, Math.max(0.25, p * 4.0 - idx * 0.25 + 0.35));
    ctx.save();
    ctx.globalAlpha = vis;
    ctx.fillStyle = 'rgba(11,17,32,0.92)';
    ctx.strokeStyle = col + '88';
    ctx.lineWidth = 2.5;
    rrect(ctx, 140, y, 1560, 150, 20);
    ctx.fill(); ctx.stroke();

    ctx.textAlign = 'left';
    ctx.fillStyle = col;
    ctx.font = '900 30px Inter, system-ui, sans-serif';
    ctx.fillText(t, 190, y + 58);

    ctx.fillStyle = '#cbd5e1';
    ctx.font = '700 24px Inter, system-ui, sans-serif';
    ctx.fillText(d, 190, y + 106);
    ctx.restore();
  });
  ctx.restore();
}

function drawCompareScene(ctx, p) {
  const S = window.__EP04_STATS;
  const cols = [
    {
      title: '1. FOMO + PANIC', sub: 'Peak $233.76 • Unbuffered',
      val: S.fomo.price, sub2: 'Underwater: ' + S.fomo.underwater,
      col: '#fb7185', badge: 'SHARP DROP'
    },
    {
      title: '2. BREAKER RULE', sub: '13 Trips • Dampened Slide',
      val: S.breaker.price, sub2: 'Underwater: ' + S.breaker.underwater,
      col: '#38bdf8', badge: '0 UNDERWATER'
    },
    {
      title: '3. PROFIT RULE', sub: 'Peak Capped at $161.17',
      val: S.profit.price, sub2: 'Underwater: ' + S.profit.underwater,
      col: '#4ade80', badge: 'TAMED PEAK'
    },
    {
      title: '4. LATE BUYERS', sub: 'Entered After Round 28',
      val: S.late.price, sub2: 'Top-6: ' + S.late.top10Share + '%',
      col: '#facc15', badge: '22 UNDERWATER'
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

    const maxH = 250;
    const bh = Math.max(24, Math.min(maxH, (c.val / 200) * maxH * anim));
    const by = 425 - bh;
    ctx.fillStyle = 'rgba(11,17,32,0.75)';
    rrect(ctx, x + 138, 165, 160, 260, 16);
    ctx.fill();

    ctx.fillStyle = c.col;
    rrect(ctx, x + 138, by, 160, bh, 16);
    ctx.fill();

    ctx.fillStyle = '#f8fafc';
    ctx.font = '900 38px Inter, system-ui, sans-serif';
    ctx.fillText(fmtUsd(c.val), x + cw / 2, 484);
    ctx.fillStyle = '#94a3b8';
    ctx.font = '700 17px Inter, system-ui, sans-serif';
    ctx.fillText('ROUND 80 PRICE', x + cw / 2, 514);

    ctx.fillStyle = '#cbd5e1';
    ctx.font = '800 22px Inter, system-ui, sans-serif';
    ctx.fillText(c.sub2, x + cw / 2, 592);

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
  ctx.font = '900 46px Inter, system-ui, sans-serif';
  ctx.fillText('BUBBLE & CRASH: KEY TAKEAWAYS', 920, 96);

  const cards = [
    ['FOMO RALLIES', 'Momentum lifts price to $233.76 before selling pressure hits', '#facc15'],
    ['CIRCUIT BREAKER', '13 dampening trips keep price at $164.98 & 0 underwater', '#38bdf8'],
    ['LATE ENTRY RISK', 'Buying after Round 28 ends at $60.49 with 22 underwater', '#fb7185']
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
  ctx.fillText('VOTE IN THE COMMENTS FOR EPISODE 5', 920, 412);

  const votes = [
    ['A', 'HARD WEALTH CAP', 'Capping individual cash above $500 in the room', '#4ade80'],
    ['B', "PRISONER'S DILEMMA", 'Cooperators, cheaters & tit-for-tat in repeated rounds', '#38bdf8'],
    ['C', 'TAX & REDISTRIBUTION', 'Flat vs. progressive tax rules across 80 rounds', '#facc15']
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
  if (mode === 'mechanics') { drawMechanicsScene(ctx, p); return; }
  if (mode === 'lesson') { drawLessonScene(ctx, p); return; }
  if (mode === 'compare') { drawCompareScene(ctx, p); return; }
  if (mode === 'finale') { drawFinaleScene(ctx, p); return; }

  let rounds = SIM_FOMO, rStart = 0, rEnd = 80;
  let sbCfg = { ruleTitle: 'FOMO + PANIC', ruleSub: 'Unbuffered Momentum', accent: '#facc15' };
  let overlay = null;

  if (mode === 'fomo_intro') {
    rounds = SIM_FOMO; rStart = 0; rEnd = 24;
    sbCfg = { ruleTitle: 'FOMO BUYING', ruleSub: 'Momentum Climb (Rounds 0-24)', accent: '#facc15' };
    overlay = {
      badge: 'EXPERIMENT #1',
      title: 'FOMO & PANIC SELL-OFF',
      bullets: [
        '60 traders start with $1,000 each at $100 asset price',
        'Momentum buying inflates the price through Round 42',
        'Reversal triggers selling across the second half'
      ],
      accent: '#facc15'
    };
  } else if (mode === 'fomo_peak') {
    rounds = SIM_FOMO; rStart = 24; rEnd = 42;
    sbCfg = { ruleTitle: 'BUBBLE PEAK', ruleSub: 'Peak $233.76 at Round 42', accent: '#facc15' };
  } else if (mode === 'fomo_crash') {
    rounds = SIM_FOMO; rStart = 42; rEnd = 80;
    sbCfg = { ruleTitle: 'CRASH PHASE', ruleSub: 'Drops to $58.37 by Round 80', accent: '#fb7185' };
  } else if (mode === 'breaker_intro') {
    rounds = SIM_BREAKER; rStart = 0; rEnd = 25;
    sbCfg = { ruleTitle: 'CIRCUIT BREAKER', ruleSub: 'Dampens Downward Moves', accent: '#38bdf8' };
    overlay = {
      badge: 'EXPERIMENT #2',
      title: 'CIRCUIT BREAKER RULE',
      bullets: [
        'Dampens downward price slides across rounds',
        'Tests whether slowing drops keeps price higher',
        'Same 60 traders & $1,000 starting cash'
      ],
      accent: '#38bdf8'
    };
  } else if (mode === 'breaker_run') {
    rounds = SIM_BREAKER; rStart = 25; rEnd = 80;
    sbCfg = { ruleTitle: 'CIRCUIT BREAKER', ruleSub: 'Price $164.98 • 13 Trips', accent: '#38bdf8' };
  } else if (mode === 'profit_intro') {
    rounds = SIM_PROFIT; rStart = 0; rEnd = 25;
    sbCfg = { ruleTitle: 'PROFIT-TAKING RULE', ruleSub: 'Trim >$140 • Buy <$95', accent: '#4ade80' };
    overlay = {
      badge: 'EXPERIMENT #3',
      title: 'PROFIT-TAKING & DIPS',
      bullets: [
        '22 traders trim positions above $140',
        'Buy dips below $95 after Round 45',
        'Tests whether peak overshoot is tamed'
      ],
      accent: '#4ade80'
    };
  } else if (mode === 'profit_run') {
    rounds = SIM_PROFIT; rStart = 25; rEnd = 80;
    sbCfg = { ruleTitle: 'PROFIT-TAKING RULE', ruleSub: 'Peak $161.17 • End $93.47', accent: '#4ade80' };
  } else if (mode === 'late_intro') {
    rounds = SIM_LATE; rStart = 0; rEnd = 28;
    sbCfg = { ruleTitle: 'LATE BUYERS', ruleSub: 'Enter After Round 28', accent: '#fb7185' };
    overlay = {
      badge: 'EXPERIMENT #4',
      title: 'LATE BUYERS AT THE TOP',
      bullets: [
        'Traders jump in during rounds 28-42 above $145',
        'Chasing late rallies after big gains',
        'Measures reversal impact on late entries'
      ],
      accent: '#fb7185'
    };
  } else if (mode === 'late_run') {
    rounds = SIM_LATE; rStart = 28; rEnd = 80;
    sbCfg = { ruleTitle: 'LATE BUYERS', ruleSub: 'Peak $236.80 • End $60.49', accent: '#fb7185' };
  }

  const rIdx = Math.min(rounds.length - 1, Math.max(0, Math.round(rStart + (rEnd - rStart) * p)));
  const snap = rounds[rIdx];

  drawArenaFrame(ctx, sc.arena_label, 'ROUND: ' + snap.round + ' / ' + TOTAL_ROUNDS);
  drawMarketArena(ctx, rounds, rIdx);
  drawSidebar(ctx, rounds, rIdx, sbCfg);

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
        mode_name = sc.get("mode", "")
        theme_cls = ""
        if mode_name in ("fomo_intro", "fomo_peak", "late_intro"):
            theme_cls = " theme-gold"
        elif mode_name in ("fomo_crash", "late_run"):
            theme_cls = " theme-crash"
        elif mode_name in ("breaker_intro", "breaker_run"):
            theme_cls = " theme-breaker"
        elif mode_name in ("profit_intro", "profit_run"):
            theme_cls = " theme-profit"
        elif mode_name in ("compare", "lesson", "finale"):
            theme_cls = " theme-summary"
        parts.append(
            f'<section class="scene{theme_cls}" id="scene-{idx}" data-narration="{nar_attr}" data-hold="0.22">\n'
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
