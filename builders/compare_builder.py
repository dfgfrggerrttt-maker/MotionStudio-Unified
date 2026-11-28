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
    padding: 0 4vw 2.6vh 4vw;
  }
  section.scene[data-m-off="1"] { display: none !important; }
  .caption-stack {
    position: relative;
    width: 90vw; height: 12vh;
    display: flex; align-items: center; justify-content: center;
  }
  .beat-line {
    position: absolute;
    left: 50%; top: 50%;
    transform: translate(-50%, -50%);
    max-width: 84vw;
    padding: 1.6vh 3vw;
    border-radius: 1.6vh;
    background: rgba(11, 17, 32, 0.94);
    border: 2px solid rgba(148, 163, 184, 0.35);
    box-shadow: 0 14px 36px rgba(0, 0, 0, 0.60);
    font-size: 3.1vh;
    font-weight: 800;
    line-height: 1.3;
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
  const ITEMS = CFG.items || [];
  const FINALE = CFG.finale || { badge: 'FINAL SCALE', accent: '#facc15', beats: [] };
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

  function easeOutCubic(x) {
    const c = Math.max(0, Math.min(1, x));
    return 1 - Math.pow(1 - c, 3);
  }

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

  function drawIcon(type, cx, cy, s, t, accent) {
    ctx.save();
    ctx.translate(cx, cy);
    const bob = Math.sin(t * 3.5) * (s * 0.04);
    ctx.translate(0, bob);

    if (type === 'pizza') {
      // Pizza slice
      ctx.beginPath();
      ctx.moveTo(0, -s * 0.85);
      ctx.lineTo(s * 0.72, s * 0.65);
      ctx.quadraticCurveTo(0, s * 0.92, -s * 0.72, s * 0.65);
      ctx.closePath();
      ctx.fillStyle = '#facc15'; ctx.fill();
      ctx.lineWidth = 6; ctx.strokeStyle = '#d97706'; ctx.stroke();
      // Crust
      ctx.beginPath();
      ctx.moveTo(-s * 0.74, s * 0.60);
      ctx.quadraticCurveTo(0, s * 0.90, s * 0.74, s * 0.60);
      ctx.lineWidth = 18; ctx.lineCap = 'round'; ctx.strokeStyle = '#b45309'; ctx.stroke();
      // Pepperoni dots
      [[-0.18, 0.15], [0.22, 0.25], [0, -0.25], [-0.04, 0.45]].forEach(([px, py]) => {
        ctx.beginPath(); ctx.arc(px * s, py * s, s * 0.12, 0, Math.PI * 2);
        ctx.fillStyle = '#ef4444'; ctx.fill();
      });
    } else if (type === 'rocket') {
      // Mars orbiter / rocket
      ctx.rotate(-0.35 + Math.sin(t * 5) * 0.05);
      // Flame
      const fl = s * (0.45 + Math.sin(t * 18) * 0.12);
      ctx.beginPath();
      ctx.moveTo(-s * 0.18, s * 0.48);
      ctx.lineTo(0, s * 0.48 + fl);
      ctx.lineTo(s * 0.18, s * 0.48);
      ctx.closePath();
      ctx.fillStyle = '#fb7185'; ctx.fill();
      // Fins
      ctx.fillStyle = '#ef4444';
      ctx.beginPath(); ctx.moveTo(-s * 0.28, s * 0.2); ctx.lineTo(-s * 0.56, s * 0.58); ctx.lineTo(-s * 0.22, s * 0.48); ctx.closePath(); ctx.fill();
      ctx.beginPath(); ctx.moveTo(s * 0.28, s * 0.2); ctx.lineTo(s * 0.56, s * 0.58); ctx.lineTo(s * 0.22, s * 0.48); ctx.closePath(); ctx.fill();
      // Body
      ctx.beginPath();
      ctx.moveTo(0, -s * 0.85);
      ctx.quadraticCurveTo(s * 0.36, -s * 0.25, s * 0.28, s * 0.50);
      ctx.lineTo(-s * 0.28, s * 0.50);
      ctx.quadraticCurveTo(-s * 0.36, -s * 0.25, 0, -s * 0.85);
      ctx.closePath();
      ctx.fillStyle = '#e2e8f0'; ctx.fill();
      ctx.lineWidth = 4; ctx.strokeStyle = '#38bdf8'; ctx.stroke();
      // Window
      ctx.beginPath(); ctx.arc(0, -s * 0.15, s * 0.16, 0, Math.PI * 2);
      ctx.fillStyle = '#38bdf8'; ctx.fill();
    } else if (type === 'jet') {
      // B-2 Stealth flying wing silhouette + raindrops
      ctx.fillStyle = '#334155';
      ctx.strokeStyle = '#fb7185';
      ctx.lineWidth = 5;
      ctx.beginPath();
      ctx.moveTo(0, -s * 0.52);
      ctx.lineTo(s * 0.92, s * 0.32);
      ctx.lineTo(s * 0.55, s * 0.48);
      ctx.lineTo(s * 0.25, s * 0.24);
      ctx.lineTo(0, s * 0.44);
      ctx.lineTo(-s * 0.25, s * 0.24);
      ctx.lineTo(-s * 0.55, s * 0.48);
      ctx.lineTo(-s * 0.92, s * 0.32);
      ctx.closePath();
      ctx.fill(); ctx.stroke();
      // Animated raindrops
      for (let d = 0; d < 3; d++) {
        const dy = ((t * 140 + d * 45) % 120) - 85;
        const dx = (d - 1) * 44;
        ctx.beginPath();
        ctx.arc(dx, dy - s * 0.2, 7, 0, Math.PI * 2);
        ctx.fillStyle = '#38bdf8'; ctx.fill();
      }
    } else if (type === 'crown') {
      // Empire crown + rising arrow
      ctx.fillStyle = '#facc15'; ctx.strokeStyle = '#854d0e'; ctx.lineWidth = 5;
      ctx.beginPath();
      ctx.moveTo(-s * 0.72, s * 0.45);
      ctx.lineTo(-s * 0.82, -s * 0.35);
      ctx.lineTo(-s * 0.32, s * 0.05);
      ctx.lineTo(0, -s * 0.62);
      ctx.lineTo(s * 0.32, s * 0.05);
      ctx.lineTo(s * 0.82, -s * 0.35);
      ctx.lineTo(s * 0.72, s * 0.45);
      ctx.closePath();
      ctx.fill(); ctx.stroke();
      // Gems
      [-0.36, 0, 0.36].forEach(gx => {
        ctx.beginPath(); ctx.arc(gx * s, s * 0.22, s * 0.08, 0, Math.PI * 2);
        ctx.fillStyle = '#ef4444'; ctx.fill();
      });
    } else {
      // Clean generic emblem fallback
      ctx.beginPath(); ctx.arc(0, 0, s * 0.65, 0, Math.PI * 2);
      ctx.fillStyle = accent; ctx.fill();
    }
    ctx.restore();
  }

  function drawTopHUD(badge, accent, stepIdx, totalSteps) {
    // Background + subtle diagonal grid
    ctx.fillStyle = '#0b1120';
    ctx.fillRect(0, 0, W, H);
    ctx.strokeStyle = 'rgba(148, 163, 184, 0.06)';
    ctx.lineWidth = 1.5;
    for (let x = 0; x < W; x += 80) {
      ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, H); ctx.stroke();
    }
    for (let y = 0; y < H; y += 80) {
      ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke();
    }

    // Left badge pill
    rrect(60, 26, 520, 62, 16);
    ctx.fillStyle = 'rgba(15, 23, 42, 0.94)'; ctx.fill();
    ctx.strokeStyle = accent; ctx.lineWidth = 2.5; ctx.stroke();
    ctx.beginPath(); ctx.arc(96, 57, 9, 0, Math.PI * 2); ctx.fillStyle = accent; ctx.fill();
    ctx.font = '800 24px sans-serif'; ctx.fillStyle = '#f8fafc'; ctx.textAlign = 'left';
    ctx.fillText(badge, 120, 65);

    // Right Escalation Meter (Progress dots + bar)
    const mx = 1280, my = 26, mw = 580, mh = 62;
    rrect(mx, my, mw, mh, 16);
    ctx.fillStyle = 'rgba(15, 23, 42, 0.94)'; ctx.fill();
    ctx.strokeStyle = 'rgba(148, 163, 184, 0.25)'; ctx.lineWidth = 2; ctx.stroke();

    ctx.font = '800 18px sans-serif'; ctx.fillStyle = '#94a3b8'; ctx.textAlign = 'left';
    ctx.fillText('COST LADDER', mx + 24, my + 38);

    const bx = mx + 178, bw = mw - 208;
    rrect(bx, my + 22, bw, 18, 9);
    ctx.fillStyle = '#1e293b'; ctx.fill();
    const fillFrac = Math.min(1, (stepIdx + 1) / totalSteps);
    rrect(bx, my + 22, Math.max(24, bw * fillFrac), 18, 9);
    ctx.fillStyle = accent; ctx.fill();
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

  function drawMiniCard(item, x, y, w, h, alpha) {
    ctx.save();
    ctx.globalAlpha = alpha;
    rrect(x, y, w, h, 22);
    ctx.fillStyle = '#111827'; ctx.fill();
    ctx.strokeStyle = item.accent; ctx.lineWidth = 2.5; ctx.stroke();

    ctx.font = '800 20px sans-serif'; ctx.fillStyle = '#94a3b8'; ctx.textAlign = 'center';
    ctx.fillText(item.year, x + w / 2, y + 42);

    drawIcon(item.icon, x + w / 2, y + h * 0.42, Math.min(w, h) * 0.24, 0, item.accent);

    ctx.font = '900 40px sans-serif'; ctx.fillStyle = item.accent; ctx.textAlign = 'center';
    ctx.fillText(item.displayVal, x + w / 2, y + h - 72);

    ctx.font = '700 20px sans-serif'; ctx.fillStyle = '#cbd5e1';
    ctx.fillText(item.label, x + w / 2, y + h - 32);
    ctx.restore();
  }

  window.__simSeek = (t, scIdx, dur, beatTimes) => {
    resize();
    syncCaptions(t, beatTimes || []);
    const p = Math.max(0, Math.min(1, t / Math.max(dur, 0.1)));
    const isFinale = scIdx >= ITEMS.length;

    ctx.save();
    ctx.scale(canvas.width / W, canvas.height / H);

    if (!isFinale) {
      const item = ITEMS[scIdx];
      drawTopHUD(item.badge, item.accent, scIdx, ITEMS.length + 1);

      const enter = easeOutCubic(Math.min(1, p * 3.2));

      // Previous items stacked cleanly on the left (showing escalation memory)
      if (scIdx > 0) {
        const prev = ITEMS[scIdx - 1];
        const px = 60 + (1 - enter) * 280;
        drawMiniCard(prev, px, 230, 320, 440, 0.48 + (1 - enter) * 0.35);

        // Multiplier arrow from previous to current
        ctx.save();
        ctx.globalAlpha = enter;
        const mult = Math.max(2, Math.round(item.scaleVal / Math.max(1, prev.scaleVal)));
        const multTxt = mult >= 1000000 ? (mult / 1000000).toFixed(0) + 'M×' :
                        (mult >= 1000 ? (mult / 1000).toFixed(0) + 'K×' : mult + '×');
        rrect(408, 412, 168, 68, 18);
        ctx.fillStyle = 'rgba(250, 204, 21, 0.16)'; ctx.fill();
        ctx.strokeStyle = '#facc15'; ctx.lineWidth = 2.5; ctx.stroke();
        ctx.font = '900 32px sans-serif'; ctx.fillStyle = '#facc15'; ctx.textAlign = 'center';
        ctx.fillText(multTxt + ' →', 492, 458);
        ctx.restore();
      }

      // Hero Active Card (Slides in from right, grows huge and crisp)
      const cx = (scIdx > 0 ? 604 : 360) + (1 - enter) * 520;
      const cw = scIdx > 0 ? 1246 : 1200;
      const cy = 148, ch = 720;

      // Soft glow behind active card
      ctx.save();
      ctx.shadowColor = item.accent;
      ctx.shadowBlur = 35;
      rrect(cx, cy, cw, ch, 30);
      ctx.fillStyle = '#111827'; ctx.fill();
      ctx.restore();

      rrect(cx, cy, cw, ch, 30);
      ctx.fillStyle = '#111827'; ctx.fill();
      ctx.strokeStyle = item.accent; ctx.lineWidth = 4; ctx.stroke();

      // Left visual stage inside card
      rrect(cx + 42, cy + 46, 440, ch - 92, 24);
      ctx.fillStyle = '#0f172a'; ctx.fill();
      ctx.strokeStyle = 'rgba(148, 163, 184, 0.18)'; ctx.lineWidth = 2; ctx.stroke();
      drawIcon(item.icon, cx + 262, cy + ch / 2, 145, t, item.accent);

      // Right typography stage inside card
      const tx = cx + 530;
      // Year pill
      rrect(tx, cy + 74, 150, 52, 14);
      ctx.fillStyle = 'rgba(148, 163, 184, 0.14)'; ctx.fill();
      ctx.font = '900 28px sans-serif'; ctx.fillStyle = '#cbd5e1'; ctx.textAlign = 'center';
      ctx.fillText(item.year, tx + 75, cy + 110);

      // Title
      ctx.font = '900 58px sans-serif'; ctx.fillStyle = '#f8fafc'; ctx.textAlign = 'left';
      ctx.fillText(item.label, tx, cy + 225);

      // Subtitle
      ctx.font = '700 30px sans-serif'; ctx.fillStyle = '#94a3b8';
      ctx.fillText(item.sub, tx, cy + 282);

      // Giant Animated Cost Value
      const popVal = easeOutCubic(Math.min(1, Math.max(0, (p - 0.12) * 3.0)));
      ctx.save();
      ctx.translate(tx, cy + 460);
      ctx.scale(0.88 + 0.12 * popVal, 0.88 + 0.12 * popVal);
      ctx.font = '900 132px sans-serif';
      ctx.fillStyle = item.accent;
      ctx.textAlign = 'left';
      ctx.fillText(item.displayVal, 0, 0);
      ctx.restore();

      // Log-scale danger bar at bottom of card
      const barW = cw - 575;
      const logFrac = Math.log10(Math.max(10, item.scaleVal)) / 11.2;
      rrect(tx, cy + 540, barW, 44, 14);
      ctx.fillStyle = '#1e293b'; ctx.fill();
      rrect(tx, cy + 540, Math.max(24, barW * Math.min(1, logFrac) * enter), 44, 14);
      ctx.fillStyle = item.accent; ctx.fill();

      ctx.font = '700 22px sans-serif'; ctx.fillStyle = '#64748b'; ctx.textAlign = 'left';
      ctx.fillText('IMPACT SCALE (LOGARITHMIC)', tx, cy + 622);
    } else {
      // ===== FINALE: SIDE-BY-SIDE SCALE TOWERS =====
      drawTopHUD(FINALE.badge, FINALE.accent, ITEMS.length, ITEMS.length + 1);

      const grow = easeOutCubic(Math.min(1, p * 2.2));
      const baseLine = 815;
      const maxH = 540;
      const colW = 360, gap = 75;
      const startX = (W - (ITEMS.length * colW + (ITEMS.length - 1) * gap)) / 2;

      // Baseline
      ctx.strokeStyle = 'rgba(148, 163, 184, 0.35)';
      ctx.lineWidth = 3;
      ctx.beginPath(); ctx.moveTo(100, baseLine); ctx.lineTo(W - 100, baseLine); ctx.stroke();

      // Visual tower heights (dramatic escalating comparison)
      const visualFracs = [0.025, 0.24, 0.54, 1.0];

      ITEMS.forEach((it, idx) => {
        const bx = startX + idx * (colW + gap);
        const hFrac = visualFracs[idx] || 0.5;
        const bh = Math.max(12, maxH * hFrac * grow);
        const by = baseLine - bh;

        rrect(bx, by, colW, bh, 18);
        ctx.fillStyle = it.accent; ctx.fill();

        // Value above bar
        ctx.font = '900 48px sans-serif'; ctx.fillStyle = it.accent; ctx.textAlign = 'center';
        ctx.fillText(it.displayVal, bx + colW / 2, by - 26);

        // Mini icon above value
        drawIcon(it.icon, bx + colW / 2, by - 118, 44, t + idx, it.accent);

        // Label below baseline
        ctx.font = '800 26px sans-serif'; ctx.fillStyle = '#f8fafc'; ctx.textAlign = 'center';
        ctx.fillText(it.label, bx + colW / 2, baseLine + 44);
      });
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
    idx = 0
    for item in cfg["items"]:
        beats_html = []
        for b in item["beats"]:
            say = b["say"].replace('"', '&quot;')
            beats_html.append(f'    <div class="beat-line" data-say="{say}">{b["caption"]}</div>')
        parts.append(
            f'<section class="scene" data-scene="{idx}">\n'
            f'  <div class="caption-stack">\n' + "\n".join(beats_html) + '\n  </div>\n</section>'
        )
        idx += 1
    fin = cfg.get("finale")
    if fin:
        beats_html = []
        for b in fin["beats"]:
            say = b["say"].replace('"', '&quot;')
            beats_html.append(f'    <div class="beat-line" data-say="{say}">{b["caption"]}</div>')
        parts.append(
            f'<section class="scene" data-scene="{idx}">\n'
            f'  <div class="caption-stack">\n' + "\n".join(beats_html) + '\n  </div>\n</section>'
        )
    html = (
        TEMPLATE
        .replace("__TITLE__", cfg.get("title", "Comparison Explainer"))
        .replace("__SCENES_HTML__", "\n".join(parts))
        .replace("__DATA_JSON__", json.dumps(cfg, ensure_ascii=False))
    )
    html_out.write_text(html, encoding="utf-8")
    print(f"BUILT COMPARE HTML -> {html_out}")

if __name__ == "__main__":
    build(Path(sys.argv[1]), Path(sys.argv[2]))
