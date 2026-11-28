#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Programmatic-only visual hydrator (zero external PNG/JPG/WebP downloads)."""
from pathlib import Path
from engine.style_system_30 import inject_style_system_into_html

ROOT = Path(__file__).resolve().parent.parent

def hydrate_html(html_path: Path) -> Path:
    raw = html_path.read_text(encoding="utf-8")
    out_html = inject_style_system_into_html(raw, html_path=html_path)
    out_path = ROOT / "work" / f"{html_path.stem}_styled30.html"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(out_html, encoding="utf-8")
    return out_path
