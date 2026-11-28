#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import html as html_lib, re

def _attr(attrs: str, name: str, default: str = "") -> str:
    m = re.search(rf'\b{re.escape(name)}=(["\'])(.*?)\1', attrs, flags=re.I)
    return m.group(2) if m else default

def _phone(a):
    return f'<div class="card ms-widget-phone" style="width:440px;margin:18px auto;border-radius:42px;border:6px solid var(--ms-text,#0F172A);padding:26px;background:var(--ms-surface,#FFF);"><div style="width:110px;height:14px;border-radius:999px;background:var(--ms-text,#0F172A);margin:0 auto 20px;"></div><span style="padding:6px 14px;border-radius:999px;background:var(--ms-accent,#FF5A36);color:#FFF;font-size:18px;font-weight:800;">{html_lib.escape(_attr(a,"badge","LIVE"))}</span><h3 class="card-title" style="margin:14px 0 8px;font-size:34px;">{html_lib.escape(_attr(a,"title","AI Studio"))}</h3><p class="card-desc" style="margin:0;font-size:26px;">{html_lib.escape(_attr(a,"message","Automated"))}</p></div>'

def _chat(a):
    out = []
    for i, p in enumerate(_attr(a, "items", "User:Hi|AI:Ready").split("|")):
        s, t = p.split(":", 1) if ":" in p else (("AI" if i % 2 else "User"), p)
        ai = s.strip().lower() in ("ai", "bot", "assistant")
        out.append(f'<div style="align-self:{"flex-end" if ai else "flex-start"};max-width:82%;padding:18px 24px;border-radius:24px;background:{"var(--ms-accent,#FF5A36)" if ai else "var(--ms-surface,#FFF)"};color:{"#FFF" if ai else "var(--ms-text,#0F172A)"};font-size:26px;font-weight:700;">{html_lib.escape(t.strip())}</div>')
    return '<div class="ms-widget-chat" style="display:flex;flex-direction:column;gap:14px;margin:16px 0;">' + "".join(out) + '</div>'

def _vs(a):
    l, r = html_lib.escape(_attr(a, "left", "A")), html_lib.escape(_attr(a, "right", "B"))
    pct = max(5, min(95, int(float(_attr(a, "left-pct", "65")))))
    return f'<div class="card ms-widget-vs" style="padding:26px;margin:16px 0;"><div style="display:flex;justify-content:space-between;font-size:28px;font-weight:900;margin-bottom:12px;"><span>{l} ({pct}%)</span><span>{r} ({100-pct}%)</span></div><div style="height:28px;border-radius:999px;overflow:hidden;display:flex;background:rgba(15,23,42,0.1);"><div style="width:{pct}%;background:var(--ms-accent,#FF5A36);"></div><div style="width:{100-pct}%;background:var(--ms-accent2,#2563EB);"></div></div></div>'

def _poll(a):
    q = html_lib.escape(_attr(a, "question", "Vote"))
    rows = []
    for it in _attr(a, "options", "Yes:70|No:30").split("|"):
        lbl, val = (it.split(":", 1) + ["50"])[:2]
        pct = max(0, min(100, int(float(val.strip() or "50"))))
        rows.append(f'<div style="margin-top:12px;"><div style="display:flex;justify-content:space-between;font-size:24px;font-weight:800;"><span>{html_lib.escape(lbl.strip())}</span><span>{pct}%</span></div><div style="height:18px;border-radius:999px;background:rgba(15,23,42,0.08);margin-top:6px;"><div style="width:{pct}%;height:100%;border-radius:999px;background:var(--ms-accent,#FF5A36);"></div></div></div>')
    return f'<div class="card ms-widget-poll" style="padding:26px;margin:16px 0;"><h3 class="card-title" style="margin:0;font-size:30px;">{q}</h3>{"".join(rows)}</div>'

def _iso(a):
    vals = [float(x) for x in _attr(a, "values", "35,65,95").split(",") if x.strip()]
    lbls = [x.strip() for x in _attr(a, "labels", "A,B,C").split(",")]
    mv = max(vals or [1.0])
    parts = ['<svg class="ms-widget-iso" viewBox="0 0 600 320" width="100%" height="280">']
    for i, v in enumerate(vals[:6]):
        h, cx, by = max(24, (v / mv) * 180), 110 + i * 88, 265
        ty = by - h
        parts.append(f'<polygon points="{cx},{ty} {cx+34},{ty-18} {cx+68},{ty} {cx+34},{ty+18}" fill="var(--ms-accent,#FF5A36)"/>')
        parts.append(f'<polygon points="{cx},{ty} {cx+34},{ty+18} {cx+34},{by+18} {cx},{by}" fill="var(--ms-accent2,#2563EB)" fill-opacity="0.82"/>')
        parts.append(f'<polygon points="{cx+34},{ty+18} {cx+68},{ty} {cx+68},{by} {cx+34},{by+18}" fill="var(--ms-text,#0F172A)" fill-opacity="0.72"/>')
        if i < len(lbls) and lbls[i]:
            parts.append(f'<text x="{cx+34}" y="308" text-anchor="middle" font-size="20" font-weight="800" fill="var(--ms-text,#0F172A)">{html_lib.escape(lbls[i])}</text>')
    return '<div class="card" style="padding:20px;margin:14px 0;">' + "".join(parts) + '</svg></div>'

def _exploded(a):
    layers = [x.strip() for x in _attr(a, "layers", "Layer 1|Layer 2|Layer 3").split("|") if x.strip()]
    items = [f'<div style="padding:18px 24px;border-radius:20px;background:var(--ms-surface,#FFF);border:2px solid var(--ms-accent,#FF5A36);transform:perspective(800px) rotateX(18deg);font-size:26px;font-weight:800;"><span style="color:var(--ms-accent,#FF5A36);margin-inline-end:12px;">0{i+1}</span>{html_lib.escape(l)}</div>' for i, l in enumerate(layers[:5])]
    return '<div class="ms-widget-exploded" style="display:flex;flex-direction:column;gap:14px;margin:18px 0;">' + "".join(items) + '</div>'

def _globe(a):
    lbl = html_lib.escape(_attr(a, "label", "Global Markets"))
    return f'<div class="card" style="padding:22px;text-align:center;margin:14px 0;"><svg class="ms-widget-globe" viewBox="0 0 260 260" width="220" height="220" style="display:block;margin:0 auto;"><circle cx="130" cy="130" r="102" fill="var(--ms-accent2,#2563EB)" fill-opacity="0.16" stroke="var(--ms-accent2,#2563EB)" stroke-width="5"/><ellipse cx="130" cy="130" rx="54" ry="102" fill="none" stroke="var(--ms-accent,#FF5A36)" stroke-width="4"/><ellipse cx="130" cy="130" rx="102" ry="42" fill="none" stroke="var(--ms-accent,#FF5A36)" stroke-width="4"/><path d="M 55 95 Q 130 35 205 115" fill="none" stroke="var(--ms-accent,#FF5A36)" stroke-width="6" stroke-linecap="round"/></svg><div style="font-size:26px;font-weight:800;margin-top:8px;">{lbl}</div></div>'

BUILDERS = {"ms-phone": _phone, "ms-chat": _chat, "ms-vs-meter": _vs, "ms-poll": _poll, "ms-iso-bars": _iso, "ms-exploded": _exploded, "ms-globe": _globe}

def expand_motion_widgets(html: str) -> str:
    out = html
    for tag, fn in BUILDERS.items():
        pat = re.compile(rf"<{tag}\b([^>]*)>([\s\S]*?)</{tag}>|<{tag}\b([^>]*)/?>", flags=re.I)
        out = pat.sub(lambda m, f=fn: f(m.group(1) if m.group(1) is not None else (m.group(3) or "")), out)
    return out
