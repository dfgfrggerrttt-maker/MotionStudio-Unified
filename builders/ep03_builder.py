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
<title>SimLogic Ep03 - Debt & Interest</title>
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
// DETERMINISTIC 60-PLAYER DEBT & INTEREST SIMULATION ENGINE
// ============================================================
const N_PLAYERS = 60;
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

function runDebtRoom(mode, seed = 42) {
  const rng = makeRng(seed);
  const bal = new Float64Array(N_PLAYERS).fill(100.0);

  const floorLim = (mode === 'zero_wall') ? 0.0 : ((mode === 'debt_0') ? -200.0 : -1500.0);
  const rate = (mode === 'zero_wall' || mode === 'debt_0') ? 0.0 : ((mode === 'debt_20') ? 0.14 : 0.085);
  const bankruptcyOn = (mode === 'bankruptcy');
  const tradesPerRound = (mode === 'zero_wall' || mode === 'debt_0') ? 20 : 24;
  const stakeBase = (mode === 'zero_wall' || mode === 'debt_0') ? 10.0 : 14.0;

  const rounds = [];
  let cumInterest = 0;
  let bankruptcies = 0;

  for (let r = 0; r <= TOTAL_ROUNDS; r++) {
    let cashPool = 0;
    let debtPool = 0;
    let solvent = 0;
    let inDebt = 0;
    const copySorted = [];

    for (let i = 0; i < N_PLAYERS; i++) {
      const b = bal[i];
      if (b >= 0) {
        cashPool += b;
        solvent++;
      } else {
        debtPool += (-b);
        inDebt++;
      }
      copySorted.push(b);
    }
    copySorted.sort((a, b) => a - b);
    let top6Sum = 0;
    for (let k = N_PLAYERS - 6; k < N_PLAYERS; k++) {
      top6Sum += Math.max(0, copySorted[k]);
    }
    const top10Share = (top6Sum / Math.max(1, cashPool)) * 100;

    rounds.push({
      round: r,
      balances: Array.from(bal),
      cashPool: Math.round(cashPool),
      debtPool: Math.round(debtPool),
      solvent,
      inDebt,
      top10Share: Number(top10Share.toFixed(1)),
      cumInterest: Math.round(cumInterest),
      bankruptcies
    });

    if (r === TOTAL_ROUNDS) break;

    if (rate > 0 && r >= 12) {
      for (let i = 0; i < N_PLAYERS; i++) {
        if (bal[i] < 0) {
          const chg = Math.min(60.0, (-bal[i]) * rate);
          bal[i] = Math.max(floorLim, bal[i] - chg);
          cumInterest += chg;
        }
      }
    }

    if (bankruptcyOn) {
      for (let i = 0; i < N_PLAYERS; i++) {
        if (bal[i] <= -160.0) {
          bal[i] = 0.0;
          bankruptcies++;
        }
      }
    }

    for (let tr = 0; tr < tradesPerRound; tr++) {
      const a = Math.floor(rng() * N_PLAYERS);
      let b = Math.floor(rng() * N_PLAYERS);
      if (a === b) b = (b + 1) % N_PLAYERS;
      if (bal[a] <= floorLim + 2.0) continue;

      let pAWins = 0.50;
      if (mode === 'debt_20') {
        pAWins = bal[a] > bal[b] ? 0.55 : 0.45;
      } else if (mode === 'debt_10') {
        pAWins = bal[a] > bal[b] ? 0.52 : 0.48;
      }

      const winner = (rng() < pAWins) ? a : b;
      const loser = (winner === a) ? b : a;
      const maxLoss = Math.max(0.0, bal[loser] - floorLim);
      const transfer = Math.min(stakeBase, maxLoss);
      if (transfer > 0.0) {
        bal[loser] -= transfer;
        bal[winner] += transfer;
      }
    }
  }
  return rounds;
}

const SIM_ZERO = runDebtRoom('zero_wall', 42);
const SIM_DEBT0 = runDebtRoom('debt_0', 42);
const SIM_DEBT10 = runDebtRoom('debt_10', 42);
const SIM_DEBT20 = runDebtRoom('debt_20', 42);
const SIM_BANKRUPTCY = runDebtRoom('bankruptcy', 42);

window.__EP03_STATS = {
  zeroWall: SIM_ZERO[TOTAL_ROUNDS],
  debt0: SIM_DEBT0[TOTAL_ROUNDS],
  debt10: SIM_DEBT10[TOTAL_ROUNDS],
  debt20: SIM_DEBT20[TOTAL_ROUNDS],
  bankruptcy: SIM_BANKRUPTCY[TOTAL_ROUNDS]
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

function fmtMoney(v) {
  const n = Math.round(v);
  if (n < 0) return '-$' + Math.abs(n).toLocaleString('en-US');
  return '$' + n.toLocaleString('en-US');
}

function tileColor(b) {
  if (b < -120) return '#fb7185';
  if (b < 0) return '#f97316';
  if (b < 60) return '#facc15';
  if (b < 180) return '#4ade80';
  return '#38bdf8';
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

function drawRoomGridAndPools(ctx, snap, opts) {
  // 10 columns x 6 rows = 60 players inside left arena
  const cols = 10, rows = 6;
  const gx = 28, gy = 74, gw = 1178, gh = 456;
  const gapX = 12, gapY = 12;
  const cw = (gw - gapX * (cols - 1)) / cols;
  const ch = (gh - gapY * (rows - 1)) / rows;

  ctx.save();
  for (let i = 0; i < N_PLAYERS; i++) {
    const r = Math.floor(i / cols);
    const c = i % cols;
    const x = gx + c * (cw + gapX);
    const y = gy + r * (ch + gapY);
    const b = snap.balances[i];
    const col = tileColor(b);

    ctx.fillStyle = 'rgba(11, 17, 32, 0.88)';
    ctx.strokeStyle = col + 'aa';
    ctx.lineWidth = 2;
    rrect(ctx, x, y, cw, ch, 10);
    ctx.fill(); ctx.stroke();

    ctx.fillStyle = '#64748b';
    ctx.font = '700 12px Inter, system-ui, sans-serif';
    ctx.textAlign = 'left';
    ctx.fillText('P' + String(i + 1).padStart(2, '0'), x + 8, y + 18);

    ctx.fillStyle = col;
    ctx.font = '900 19px Inter, system-ui, sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText(fmtMoney(b), x + cw / 2, y + ch / 2 + 9);
  }

  // Bottom bar comparison inside arena: Cash Pool vs Total Debt Pool (y=552..736)
  const bx = 28, by = 552, bw = 1178, bh = 184;
  ctx.fillStyle = 'rgba(11, 17, 32, 0.88)';
  ctx.strokeStyle = 'rgba(148, 163, 184, 0.22)';
  ctx.lineWidth = 2;
  rrect(ctx, bx, by, bw, bh, 18);
  ctx.fill(); ctx.stroke();

  const scaleMax = Math.max(8000, snap.cashPool * 1.15, snap.debtPool * 1.12);

  // Cash bar
  ctx.fillStyle = '#cbd5e1';
  ctx.font = '800 18px Inter, system-ui, sans-serif';
  ctx.textAlign = 'left';
  ctx.fillText('CASH IN ROOM', bx + 24, by + 44);
  ctx.fillStyle = '#4ade80';
  ctx.font = '900 24px Inter, system-ui, sans-serif';
  ctx.textAlign = 'right';
  ctx.fillText(fmtMoney(snap.cashPool), bx + 360, by + 44);

  ctx.fillStyle = '#1e293b';
  rrect(ctx, bx + 384, by + 22, 766, 30, 10);
  ctx.fill();
  const cashW = Math.max(12, Math.min(766, (snap.cashPool / scaleMax) * 766));
  ctx.fillStyle = '#4ade80';
  rrect(ctx, bx + 384, by + 22, cashW, 30, 10);
  ctx.fill();

  // Debt bar
  ctx.fillStyle = '#cbd5e1';
  ctx.font = '800 18px Inter, system-ui, sans-serif';
  ctx.textAlign = 'left';
  ctx.fillText('TOTAL DEBT OWED', bx + 24, by + 104);
  ctx.fillStyle = snap.debtPool > snap.cashPool ? '#fb7185' : '#facc15';
  ctx.font = '900 24px Inter, system-ui, sans-serif';
  ctx.textAlign = 'right';
  ctx.fillText(fmtMoney(snap.debtPool), bx + 360, by + 104);

  ctx.fillStyle = '#1e293b';
  rrect(ctx, bx + 384, by + 82, 766, 30, 10);
  ctx.fill();
  const debtW = snap.debtPool > 0 ? Math.max(14, Math.min(766, (snap.debtPool / scaleMax) * 766)) : 0;
  if (debtW > 0) {
    ctx.fillStyle = snap.debtPool > snap.cashPool ? '#fb7185' : '#f97316';
    rrect(ctx, bx + 384, by + 82, debtW, 30, 10);
    ctx.fill();
  }

  // Ratio note line inside bar box
  ctx.fillStyle = '#94a3b8';
  ctx.font = '700 17px Inter, system-ui, sans-serif';
  ctx.textAlign = 'left';
  const ratioTxt = snap.debtPool > snap.cashPool
    ? 'WARNING: Total debt (' + fmtMoney(snap.debtPool) + ') exceeds room cash (' + fmtMoney(snap.cashPool) + ')'
    : 'Debt stays below cash pool • Resets triggered: ' + snap.bankruptcies;
  ctx.fillText(ratioTxt, bx + 24, by + 158);

  // Legend row at bottom-left y=778
  const legs = [
    ['#38bdf8', 'High Cash'],
    ['#4ade80', 'Healthy'],
    ['#facc15', 'Low Cash'],
    ['#f97316', 'In Debt'],
    ['#fb7185', 'Deep Debt']
  ];
  let curX = 26;
  const ly = 778;
  ctx.font = '700 16px Inter, system-ui, sans-serif';
  for (const [c, txt] of legs) {
    ctx.fillStyle = c;
    ctx.beginPath(); ctx.arc(curX + 7, ly - 5, 6, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = '#cbd5e1';
    ctx.fillText(txt, curX + 20, ly);
    curX += ctx.measureText(txt).width + 40;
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
  ctx.fillStyle = cfg.toggleOn ? cfg.accent : '#334155';
  rrect(ctx, tx, ty, 74, 38, 19);
  ctx.fill();
  ctx.fillStyle = '#0b1120';
  ctx.beginPath();
  ctx.arc(cfg.toggleOn ? tx + 55 : tx + 19, ty + 19, 13, 0, Math.PI * 2);
  ctx.fill();

  // 2) Main KPI card: TOTAL ROOM DEBT + Trajectory sparkline (y=134, h=376)
  ctx.fillStyle = 'rgba(15,23,42,0.92)';
  ctx.strokeStyle = 'rgba(148,163,184,0.22)';
  rrect(ctx, sx, 134, sw, 376, 22);
  ctx.fill(); ctx.stroke();

  ctx.fillStyle = '#94a3b8';
  ctx.font = '800 19px Inter, system-ui, sans-serif';
  ctx.fillText('TOTAL DEBT IN ROOM', sx + 28, 178);

  const debtCol = snap.debtPool > 6000 ? '#fb7185' : (snap.debtPool > 0 ? '#facc15' : '#4ade80');
  ctx.fillStyle = debtCol;
  ctx.font = '900 76px Inter, system-ui, sans-serif';
  ctx.fillText(fmtMoney(snap.debtPool), sx + 28, 272);

  // Progress bar against $24,000 scale
  ctx.fillStyle = '#1e293b';
  rrect(ctx, sx + 28, 298, sw - 56, 20, 10);
  ctx.fill();
  const barW = Math.max(10, Math.min(sw - 56, (snap.debtPool / 24000) * (sw - 56)));
  ctx.fillStyle = debtCol;
  rrect(ctx, sx + 28, 298, barW, 20, 10);
  ctx.fill();

  // Sparkline of debt over rounds
  const gx = sx + 28, gy = 344, gw = sw - 56, gh = 136;
  ctx.fillStyle = 'rgba(11,17,32,0.75)';
  rrect(ctx, gx, gy, gw, gh, 12);
  ctx.fill();

  ctx.strokeStyle = debtCol;
  ctx.lineWidth = 3.5;
  ctx.beginPath();
  for (let k = 0; k <= rIdx; k++) {
    const px = gx + 10 + (k / Math.max(1, rounds.length - 1)) * (gw - 20);
    const py = gy + gh - 8 - (Math.min(24000, rounds[k].debtPool) / 24000) * (gh - 18);
    if (k === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
  }
  ctx.stroke();

  // 3) Bottom two KPI cards (y=532, h=268)
  const bw = (sw - 22) / 2;
  ctx.fillStyle = 'rgba(15,23,42,0.92)';
  ctx.strokeStyle = snap.solvent >= 50 ? 'rgba(74,222,128,0.35)' : 'rgba(251,113,133,0.45)';
  rrect(ctx, sx, 532, bw, 268, 22);
  ctx.fill(); ctx.stroke();

  ctx.fillStyle = '#94a3b8';
  ctx.font = '800 18px Inter, system-ui, sans-serif';
  ctx.fillText('SOLVENT (>= $0)', sx + 24, 578);

  ctx.fillStyle = snap.solvent >= 50 ? '#4ade80' : '#facc15';
  ctx.font = '900 84px Inter, system-ui, sans-serif';
  ctx.fillText(String(snap.solvent), sx + 24, 688);

  ctx.fillStyle = '#64748b';
  ctx.font = '700 18px Inter, system-ui, sans-serif';
  ctx.fillText('of 60 players', sx + 24, 756);

  const rx = sx + bw + 22;
  ctx.fillStyle = 'rgba(15,23,42,0.92)';
  ctx.strokeStyle = 'rgba(250,204,21,0.35)';
  rrect(ctx, rx, 532, bw, 268, 22);
  ctx.fill(); ctx.stroke();

  ctx.fillStyle = '#94a3b8';
  ctx.font = '800 18px Inter, system-ui, sans-serif';
  ctx.fillText('IN DEBT (< $0)', rx + 24, 578);

  ctx.fillStyle = snap.inDebt > 10 ? '#fb7185' : '#facc15';
  ctx.font = '900 84px Inter, system-ui, sans-serif';
  ctx.fillText(String(snap.inDebt), rx + 24, 688);

  ctx.fillStyle = '#64748b';
  ctx.font = '700 18px Inter, system-ui, sans-serif';
  ctx.fillText('borrowers', rx + 24, 756);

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

  // Left summary card
  ctx.fillStyle = 'rgba(11,17,32,0.92)';
  ctx.strokeStyle = 'rgba(74,222,128,0.45)';
  rrect(ctx, 70, 120, 660, 560, 24);
  ctx.fill(); ctx.stroke();

  ctx.textAlign = 'center';
  ctx.fillStyle = '#4ade80';
  ctx.font = '900 72px Inter, system-ui, sans-serif';
  ctx.fillText('$6,000', 400, 260);

  ctx.fillStyle = '#94a3b8';
  ctx.font = '800 24px Inter, system-ui, sans-serif';
  ctx.fillText('60 PLAYERS × $100 STARTING CASH', 400, 315);

  ctx.fillStyle = '#38bdf8';
  ctx.font = '900 44px Inter, system-ui, sans-serif';
  ctx.fillText('ZERO WALL -> DEBT', 400, 430);

  ctx.fillStyle = '#facc15';
  ctx.font = '800 26px Inter, system-ui, sans-serif';
  ctx.fillText('What happens when borrowing is allowed?', 400, 505);

  // Right 4 points
  const pts = [
    ['1', '#4ade80', 'Episode 1 Baseline: Hard $0 Floor'],
    ['2', '#38bdf8', 'Experiment 1: Borrow to -$200 at 0% Interest'],
    ['3', '#fb7185', 'Experiments 2 & 3: Compounding Debt Load'],
    ['4', '#facc15', 'Experiment 4: Bankruptcy Reset at -$160']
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
    ctx.font = '800 28px Inter, system-ui, sans-serif';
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
      x: 70, col: '#4ade80', tag: 'CASH IN CIRCULATION',
      big: '$6,000', sub: 'Starting cash pool in the room',
      b1: 'Moves between players when trades occur',
      b2: 'Does not automatically multiply from interest'
    },
    {
      x: 655, col: '#fb7185', tag: 'DEBT BALANCE',
      big: '-$100 -> -$500', sub: 'Negative balance owed by borrower',
      b1: 'Created when spending past zero',
      b2: 'Compounds every cycle when interest > 0%'
    },
    {
      x: 1240, col: '#facc15', tag: 'THE OVERHANG RISK',
      big: 'DEBT > CASH', sub: 'Aggregate debt vs. available cash',
      b1: 'Interest adds new debt obligations',
      b2: 'Can exceed total cash in the room'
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
    ctx.font = '900 46px Inter, system-ui, sans-serif';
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
  ctx.font = '900 46px Inter, system-ui, sans-serif';
  ctx.fillText('WHY COMPOUNDING DEBT TIGHTENS THE ROOM', 920, 110);

  const items = [
    ['1. ASYMMETRIC PRESSURE', 'Debtors face recurring interest charges while cash balances stay limited.', '#fb7185'],
    ['2. DEBT OUTGROWS CASH', 'Unchecked compounding pushes total debt above the original $6,000 pool.', '#f97316'],
    ['3. RESETS CLEAR LOCKUP', 'A clean-slate reset at -$160 keeps debt small and activity moving.', '#4ade80']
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
  const S = window.__EP03_STATS;
  const cols = [
    {
      title: '1. 0% CREDIT', sub: 'Floor -$200 • 0% Rate',
      debt: S.debt0.debtPool, solv: S.debt0.solvent, extra: 'In Debt: ' + S.debt0.inDebt,
      col: '#4ade80', badge: 'CONTAINED'
    },
    {
      title: '2. DEBT TRAP (8.5%)', sub: 'Compounding Interest',
      debt: S.debt10.debtPool, solv: S.debt10.solvent, extra: 'In Debt: ' + S.debt10.inDebt,
      col: '#fb7185', badge: 'DEBT > CASH'
    },
    {
      title: '3. HIGH RATE (14%)', sub: 'Steeper Compounding',
      debt: S.debt20.debtPool, solv: S.debt20.solvent, extra: 'Top 6: ' + S.debt20.top10Share + '%',
      col: '#f97316', badge: 'HEAVY SQUEEZE'
    },
    {
      title: '4. RESET AT -$160', sub: 'Bankruptcy Slate Reset',
      debt: S.bankruptcy.debtPool, solv: S.bankruptcy.solvent, extra: 'Resets: ' + S.bankruptcy.bankruptcies,
      col: '#38bdf8', badge: 'RESET ACTIVE'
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

    // Bar representing debt load up to $24,000
    const maxH = 250;
    const bh = Math.max(24, Math.min(maxH, (c.debt / 24000) * maxH * anim));
    const by = 425 - bh;
    ctx.fillStyle = 'rgba(11,17,32,0.75)';
    rrect(ctx, x + 138, 165, 160, 260, 16);
    ctx.fill();

    ctx.fillStyle = c.col;
    rrect(ctx, x + 138, by, 160, bh, 16);
    ctx.fill();

    ctx.fillStyle = '#f8fafc';
    ctx.font = '900 38px Inter, system-ui, sans-serif';
    ctx.fillText(fmtMoney(c.debt), x + cw / 2, 484);
    ctx.fillStyle = '#94a3b8';
    ctx.font = '700 17px Inter, system-ui, sans-serif';
    ctx.fillText('TOTAL DEBT (ROUND 80)', x + cw / 2, 514);

    ctx.fillStyle = '#cbd5e1';
    ctx.font = '800 22px Inter, system-ui, sans-serif';
    ctx.fillText('Solvent: ' + c.solv + ' / 60', x + cw / 2, 578);
    ctx.fillText(c.extra, x + cw / 2, 620);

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

function drawFinaleOrOutro(ctx, p, isOutro) {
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
  ctx.fillText(isOutro ? 'SIMLOGIC • VISUALIZING RULES & SYSTEMS' : 'DEBT & INTEREST: KEY TAKEAWAYS', 920, 96);

  const cards = [
    ['0% CREDIT', 'Small -$200 limit at 0% keeps debt at $120 & 56/60 solvent', '#4ade80'],
    ['COMPOUNDING DEBT', 'Interest pushes total debt to $14,093+ past room cash', '#fb7185'],
    ['BANKRUPTCY RESET', 'Resetting at -$160 caps debt at $635 with 13 resets', '#38bdf8']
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
  ctx.fillText('VOTE IN THE COMMENTS FOR EPISODE 4', 920, 412);

  const votes = [
    ['A', 'HARD WEALTH CAP', 'Capping individual cash above $500 in the room', '#4ade80'],
    ['B', "PRISONER'S DILEMMA", 'Cooperators, cheaters & tit-for-tat in repeated rounds', '#38bdf8'],
    ['C', 'BUBBLE & CRASH', 'Momentum buyers, FOMO & sudden market panic sell-off', '#facc15']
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
  if (mode === 'finale') { drawFinaleOrOutro(ctx, p, false); return; }
  if (mode === 'outro') { drawFinaleOrOutro(ctx, p, true); return; }

  let rounds = SIM_DEBT0, rStart = 0, rEnd = 80;
  let sbCfg = {
    ruleTitle: '0% CREDIT LIMIT', ruleSub: 'Floor -$200 • Zero Interest',
    accent: '#4ade80', toggleOn: true
  };
  let overlay = null;

  if (mode === 'zero_int_intro') {
    rounds = SIM_DEBT0; rStart = 0; rEnd = 20;
    sbCfg = { ruleTitle: '0% CREDIT LIMIT', ruleSub: 'Floor -$200 • Zero Interest', accent: '#4ade80', toggleOn: true };
    overlay = {
      badge: 'EXPERIMENT #1',
      title: '0% INTEREST CREDIT',
      bullets: [
        '60 players start with $100 each',
        'Balances can dip down to -$200',
        '0% interest — no compounding penalty'
      ],
      accent: '#4ade80'
    };
  } else if (mode === 'zero_int_run') {
    rounds = SIM_DEBT0; rStart = 20; rEnd = 80;
    sbCfg = { ruleTitle: '0% CREDIT LIMIT', ruleSub: 'Debt $120 • 56/60 Solvent', accent: '#4ade80', toggleOn: true };
  } else if (mode === 'debt10_intro') {
    rounds = SIM_DEBT10; rStart = 0; rEnd = 20;
    sbCfg = { ruleTitle: '8.5% DEBT INTEREST', ruleSub: 'Compounding After Round 12', accent: '#fb7185', toggleOn: true };
    overlay = {
      badge: 'EXPERIMENT #2',
      title: 'COMPOUNDING DEBT TRAP',
      bullets: [
        'Negative balances accrue interest each cycle',
        'Room starts with $6,000 total cash',
        'Watch if total debt overtakes the cash pool'
      ],
      accent: '#fb7185'
    };
  } else if (mode === 'debt10_run') {
    rounds = SIM_DEBT10; rStart = 20; rEnd = 80;
    sbCfg = { ruleTitle: '8.5% DEBT INTEREST', ruleSub: 'Debt Hits $14,093 at Round 80', accent: '#fb7185', toggleOn: true };
  } else if (mode === 'debt20_intro') {
    rounds = SIM_DEBT20; rStart = 0; rEnd = 20;
    sbCfg = { ruleTitle: '14% STEEP INTEREST', ruleSub: 'Higher Rate + Balance Skew', accent: '#f97316', toggleOn: true };
    overlay = {
      badge: 'EXPERIMENT #3',
      title: 'STEEP RATE & SKEW',
      bullets: [
        'Higher interest rate (14%) on negative balances',
        'Larger balances press a slight trade edge',
        'Measure final debt & top-6 concentration'
      ],
      accent: '#f97316'
    };
  } else if (mode === 'debt20_run') {
    rounds = SIM_DEBT20; rStart = 20; rEnd = 80;
    sbCfg = { ruleTitle: '14% STEEP INTEREST', ruleSub: 'Debt Hits $22,233 at Round 80', accent: '#f97316', toggleOn: true };
  } else if (mode === 'bankruptcy_intro') {
    rounds = SIM_BANKRUPTCY; rStart = 0; rEnd = 20;
    sbCfg = { ruleTitle: 'BANKRUPTCY RESET', ruleSub: 'Reset to $0 at -$160', accent: '#38bdf8', toggleOn: true };
    overlay = {
      badge: 'EXPERIMENT #4',
      title: 'BANKRUPTCY RESET RULE',
      bullets: [
        'Compounding interest stays active on debt',
        'Any balance hitting -$160 resets to $0',
        'Tests whether resets prevent debt lockup'
      ],
      accent: '#38bdf8'
    };
  } else if (mode === 'bankruptcy_run') {
    rounds = SIM_BANKRUPTCY; rStart = 20; rEnd = 80;
    sbCfg = { ruleTitle: 'BANKRUPTCY RESET', ruleSub: '13 Resets • Debt Capped at $635', accent: '#38bdf8', toggleOn: true };
  }

  const rIdx = Math.min(rounds.length - 1, Math.max(0, Math.round(rStart + (rEnd - rStart) * p)));
  const snap = rounds[rIdx];

  drawArenaFrame(ctx, sc.arena_label, 'ROUND: ' + snap.round + ' / ' + TOTAL_ROUNDS);
  drawRoomGridAndPools(ctx, snap, {});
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
