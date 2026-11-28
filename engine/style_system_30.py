#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
engine/style_system_30.py
=========================
30-Style Bright Motion Graphics System (v4.0):
  * 30 distinct bright & colorful visual identities (zero default black/dark navy).
  * 10 animated card systems (floating, layered, expanding, carousel, modular,
    split, timeline, staggered, morphing, magazine).
  * 10 non-repetitive scene compositions.
  * 70-80% primary + 20-30% secondary compatible style blending.
  * 100% programmatic CSS/SVG backgrounds (zero external PNG/JPG/WebP dependencies).
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STYLES_30 = json.loads(r"""[
  {
    "id": "pastel-premium",
    "num": 1,
    "name": "Pastel Premium",
    "group": "Bright & Premium",
    "bg": "#FFFDF8",
    "bg_grad": "linear-gradient(155deg, #FFFDF8 0%, #F9EFE6 55%, #F2E6F5 100%)",
    "surface": "#FFFFFF",
    "surface2": "#FDF6EE",
    "text": "#1F2430",
    "muted": "#5A6275",
    "accent": "#E07A5F",
    "accent2": "#81B29A",
    "border": "rgba(224, 122, 95, 0.28)",
    "card_system": "floating",
    "composition": "editorial-asym",
    "entrance": "float-up",
    "exit": "glide-left",
    "bg_pattern": "soft-orbs",
    "shadow": "0 18px 40px rgba(31, 36, 48, 0.08)",
    "radius": "28px",
    "blend_with": [
      "floating-cards",
      "editorial-magazine"
    ],
    "best_for": [
      "general",
      "tips",
      "lifestyle"
    ]
  },
  {
    "id": "vibrant-pop",
    "num": 2,
    "name": "Vibrant Pop",
    "group": "Bright & Premium",
    "bg": "#FFF8E7",
    "bg_grad": "linear-gradient(145deg, #FFF8E7 0%, #FFE8D6 50%, #FFD6E0 100%)",
    "surface": "#FFFFFF",
    "surface2": "#FFF1D0",
    "text": "#161925",
    "muted": "#475569",
    "accent": "#FF5A36",
    "accent2": "#FACC15",
    "border": "#161925",
    "card_system": "expanding",
    "composition": "bento-mix",
    "entrance": "pop-spring",
    "exit": "shrink-out",
    "bg_pattern": "sunburst-dots",
    "shadow": "8px 8px 0px #161925",
    "radius": "22px",
    "blend_with": [
      "memphis-motion",
      "kinetic-typography"
    ],
    "best_for": [
      "hooks",
      "highlights",
      "social"
    ]
  },
  {
    "id": "gradient-glass",
    "num": 3,
    "name": "Gradient Glass",
    "group": "Bright & Premium",
    "bg": "#EBF4FF",
    "bg_grad": "linear-gradient(135deg, #E0F2FE 0%, #EDE9FE 48%, #FCE7F3 100%)",
    "surface": "rgba(255, 255, 255, 0.78)",
    "surface2": "rgba(255, 255, 255, 0.92)",
    "text": "#0F172A",
    "muted": "#334155",
    "accent": "#2563EB",
    "accent2": "#9333EA",
    "border": "rgba(255, 255, 255, 0.85)",
    "card_system": "layered",
    "composition": "center-orbit",
    "entrance": "scale-blur",
    "exit": "slide-right",
    "bg_pattern": "prism-mesh",
    "shadow": "0 20px 48px rgba(37, 99, 235, 0.14)",
    "radius": "30px",
    "blend_with": [
      "modular-grid",
      "floating-cards"
    ],
    "best_for": [
      "ai",
      "tech",
      "future"
    ]
  },
  {
    "id": "editorial-color",
    "num": 4,
    "name": "Editorial Color",
    "group": "Bright & Premium",
    "bg": "#F7F3EB",
    "bg_grad": "linear-gradient(180deg, #F7F3EB 0%, #EFE8DA 100%)",
    "surface": "#FFFDF9",
    "surface2": "#F2ECE1",
    "text": "#18181B",
    "muted": "#52525B",
    "accent": "#C2410C",
    "accent2": "#0F766E",
    "border": "rgba(24, 24, 27, 0.18)",
    "card_system": "magazine",
    "composition": "editorial-asym",
    "entrance": "curtain-rise",
    "exit": "fade-up",
    "bg_pattern": "editorial-rules",
    "shadow": "0 12px 28px rgba(24, 24, 27, 0.07)",
    "radius": "12px",
    "blend_with": [
      "swiss-editorial",
      "paper-cut"
    ],
    "best_for": [
      "analysis",
      "stories",
      "finance"
    ]
  },
  {
    "id": "earthy-modern",
    "num": 5,
    "name": "Earthy Modern",
    "group": "Bright & Premium",
    "bg": "#F5EFE6",
    "bg_grad": "linear-gradient(160deg, #F5EFE6 0%, #E8DFD1 55%, #DCE5DC 100%)",
    "surface": "#FCF9F4",
    "surface2": "#EFE7DA",
    "text": "#232923",
    "muted": "#525E52",
    "accent": "#C86D51",
    "accent2": "#5F7A61",
    "border": "rgba(95, 122, 97, 0.30)",
    "card_system": "layered",
    "composition": "stacked-depth",
    "entrance": "soft-settle",
    "exit": "glide-left",
    "bg_pattern": "organic-arches",
    "shadow": "0 16px 34px rgba(35, 41, 35, 0.09)",
    "radius": "26px",
    "blend_with": [
      "layered-stack",
      "paper-cut"
    ],
    "best_for": [
      "wellness",
      "gold",
      "wealth"
    ]
  },
  {
    "id": "sunshine-geometry",
    "num": 6,
    "name": "Sunshine Geometry",
    "group": "Bright & Premium",
    "bg": "#FFFBEB",
    "bg_grad": "linear-gradient(140deg, #FFFBEB 0%, #FEF3C7 55%, #E0F2FE 100%)",
    "surface": "#FFFFFF",
    "surface2": "#FEF9C3",
    "text": "#1E293B",
    "muted": "#475569",
    "accent": "#F59E0B",
    "accent2": "#0284C7",
    "border": "rgba(245, 158, 11, 0.42)",
    "card_system": "modular",
    "composition": "geo-blocks",
    "entrance": "diagonal-snap",
    "exit": "slide-right",
    "bg_pattern": "bauhaus-shapes",
    "shadow": "0 16px 32px rgba(245, 158, 11, 0.14)",
    "radius": "20px",
    "blend_with": [
      "modular-grid",
      "colorful-infographic"
    ],
    "best_for": [
      "education",
      "tips",
      "productivity"
    ]
  },
  {
    "id": "floating-cards",
    "num": 7,
    "name": "Floating Cards",
    "group": "Animated Card Systems",
    "bg": "#F0F9FF",
    "bg_grad": "linear-gradient(150deg, #F0F9FF 0%, #E0F2FE 50%, #F5F3FF 100%)",
    "surface": "#FFFFFF",
    "surface2": "#F8FAFC",
    "text": "#0F172A",
    "muted": "#475569",
    "accent": "#0EA5E9",
    "accent2": "#6366F1",
    "border": "rgba(14, 165, 233, 0.26)",
    "card_system": "floating",
    "composition": "multi-directional",
    "entrance": "multi-vector",
    "exit": "float-away",
    "bg_pattern": "sky-contours",
    "shadow": "0 24px 48px rgba(14, 165, 233, 0.14)",
    "radius": "26px",
    "blend_with": [
      "pastel-premium",
      "gradient-glass"
    ],
    "best_for": [
      "multi-item",
      "features",
      "lists"
    ]
  },
  {
    "id": "layered-stack",
    "num": 8,
    "name": "Layered Stack",
    "group": "Animated Card Systems",
    "bg": "#FDF2F8",
    "bg_grad": "linear-gradient(165deg, #FDF2F8 0%, #FCE7F3 48%, #FFF7ED 100%)",
    "surface": "#FFFFFF",
    "surface2": "#FFF1F2",
    "text": "#1F172A",
    "muted": "#57534E",
    "accent": "#E11D48",
    "accent2": "#FB923C",
    "border": "rgba(225, 29, 72, 0.25)",
    "card_system": "layered",
    "composition": "stacked-depth",
    "entrance": "deck-deal",
    "exit": "peel-left",
    "bg_pattern": "layered-waves",
    "shadow": "0 22px 44px rgba(225, 29, 72, 0.12)",
    "radius": "24px",
    "blend_with": [
      "earthy-modern",
      "paper-cut"
    ],
    "best_for": [
      "multi-item",
      "ranking",
      "reasons"
    ]
  },
  {
    "id": "horizontal-carousel",
    "num": 9,
    "name": "Horizontal Carousel",
    "group": "Animated Card Systems",
    "bg": "#ECFDF5",
    "bg_grad": "linear-gradient(145deg, #ECFDF5 0%, #D1FAE5 52%, #E0F2FE 100%)",
    "surface": "#FFFFFF",
    "surface2": "#F0FDF4",
    "text": "#064E3B",
    "muted": "#374151",
    "accent": "#059669",
    "accent2": "#0284C7",
    "border": "rgba(5, 150, 105, 0.30)",
    "card_system": "carousel",
    "composition": "horizontal-rail",
    "entrance": "carousel-slide",
    "exit": "carousel-out",
    "bg_pattern": "track-lines",
    "shadow": "0 18px 36px rgba(5, 150, 105, 0.13)",
    "radius": "24px",
    "blend_with": [
      "modular-grid",
      "colorful-infographic"
    ],
    "best_for": [
      "showcase",
      "products",
      "tools"
    ]
  },
  {
    "id": "modular-grid",
    "num": 10,
    "name": "Modular Grid",
    "group": "Animated Card Systems",
    "bg": "#F8FAFC",
    "bg_grad": "linear-gradient(155deg, #F8FAFC 0%, #EEF2FF 55%, #F1F5F9 100%)",
    "surface": "#FFFFFF",
    "surface2": "#EEF2FF",
    "text": "#0F172A",
    "muted": "#475569",
    "accent": "#4F46E5",
    "accent2": "#06B6D4",
    "border": "rgba(79, 70, 229, 0.25)",
    "card_system": "modular",
    "composition": "bento-mix",
    "entrance": "tile-flip",
    "exit": "shrink-out",
    "bg_pattern": "micro-grid",
    "shadow": "0 14px 32px rgba(79, 70, 229, 0.10)",
    "radius": "20px",
    "blend_with": [
      "gradient-glass",
      "data-dashboard"
    ],
    "best_for": [
      "comparison",
      "overview",
      "specs"
    ]
  },
  {
    "id": "timeline-cards",
    "num": 11,
    "name": "Timeline Cards",
    "group": "Animated Card Systems",
    "bg": "#FFF7ED",
    "bg_grad": "linear-gradient(160deg, #FFF7ED 0%, #FFEDD5 50%, #FEF3C7 100%)",
    "surface": "#FFFFFF",
    "surface2": "#FFFBEB",
    "text": "#1C1917",
    "muted": "#57534E",
    "accent": "#EA580C",
    "accent2": "#0D9488",
    "border": "rgba(234, 88, 12, 0.32)",
    "card_system": "timeline",
    "composition": "vertical-rail",
    "entrance": "node-pulse",
    "exit": "glide-left",
    "bg_pattern": "milestone-dots",
    "shadow": "0 16px 34px rgba(234, 88, 12, 0.12)",
    "radius": "22px",
    "blend_with": [
      "process-flow",
      "colorful-infographic"
    ],
    "best_for": [
      "sequence",
      "history",
      "steps"
    ]
  },
  {
    "id": "split-cards",
    "num": 12,
    "name": "Split Cards",
    "group": "Animated Card Systems",
    "bg": "#F5F3FF",
    "bg_grad": "linear-gradient(90deg, #EDE9FE 0%, #F8FAFC 50%, #FFE4E6 100%)",
    "surface": "#FFFFFF",
    "surface2": "#F3E8FF",
    "text": "#1E1B4B",
    "muted": "#4B5563",
    "accent": "#7C3AED",
    "accent2": "#E11D48",
    "border": "rgba(124, 58, 237, 0.28)",
    "card_system": "split",
    "composition": "dual-split",
    "entrance": "split-converge",
    "exit": "split-part",
    "bg_pattern": "dual-halves",
    "shadow": "0 18px 38px rgba(124, 58, 237, 0.12)",
    "radius": "20px",
    "blend_with": [
      "swiss-editorial",
      "bold-brutalist"
    ],
    "best_for": [
      "comparison",
      "vs",
      "myth-fact"
    ]
  },
  {
    "id": "bold-brutalist",
    "num": 13,
    "name": "Bold Brutalist",
    "group": "Bold & Dynamic",
    "bg": "#FDE047",
    "bg_grad": "linear-gradient(150deg, #FDE047 0%, #FEF08A 65%, #FED7AA 100%)",
    "surface": "#FFFFFF",
    "surface2": "#FFEDD5",
    "text": "#09090B",
    "muted": "#27272A",
    "accent": "#EF4444",
    "accent2": "#2563EB",
    "border": "#09090B",
    "card_system": "staggered",
    "composition": "offset-blocks",
    "entrance": "hard-slam",
    "exit": "hard-cut",
    "bg_pattern": "brutal-stripes",
    "shadow": "10px 10px 0px #09090B",
    "radius": "8px",
    "blend_with": [
      "kinetic-typography",
      "pop-art-panels"
    ],
    "best_for": [
      "warnings",
      "hooks",
      "bold-claims"
    ]
  },
  {
    "id": "memphis-motion",
    "num": 14,
    "name": "Memphis Motion",
    "group": "Bold & Dynamic",
    "bg": "#E0F2FE",
    "bg_grad": "linear-gradient(145deg, #E0F2FE 0%, #FCE7F3 52%, #FEF9C3 100%)",
    "surface": "#FFFFFF",
    "surface2": "#FDF4FF",
    "text": "#18181B",
    "muted": "#3F3F46",
    "accent": "#EC4899",
    "accent2": "#14B8A6",
    "border": "#18181B",
    "card_system": "floating",
    "composition": "playful-scatter",
    "entrance": "bounce-twist",
    "exit": "pop-away",
    "bg_pattern": "memphis-confetti",
    "shadow": "7px 7px 0px #14B8A6",
    "radius": "24px",
    "blend_with": [
      "vibrant-pop",
      "pop-art-panels"
    ],
    "best_for": [
      "creative",
      "social",
      "fun"
    ]
  },
  {
    "id": "kinetic-typography",
    "num": 15,
    "name": "Kinetic Typography",
    "group": "Bold & Dynamic",
    "bg": "#FFF1F2",
    "bg_grad": "linear-gradient(160deg, #FFF1F2 0%, #FFE4E6 50%, #FEF3C7 100%)",
    "surface": "#FFFFFF",
    "surface2": "#FFF5F5",
    "text": "#111827",
    "muted": "#4B5563",
    "accent": "#E11D48",
    "accent2": "#D97706",
    "border": "rgba(225, 29, 72, 0.32)",
    "card_system": "expanding",
    "composition": "giant-type",
    "entrance": "type-punch",
    "exit": "fade-up",
    "bg_pattern": "diagonal-beams",
    "shadow": "0 16px 36px rgba(225, 29, 72, 0.14)",
    "radius": "16px",
    "blend_with": [
      "cinematic-color",
      "bold-brutalist"
    ],
    "best_for": [
      "headlines",
      "quotes",
      "hooks"
    ]
  },
  {
    "id": "pop-art-panels",
    "num": 16,
    "name": "Pop Art Panels",
    "group": "Bold & Dynamic",
    "bg": "#FFEDD5",
    "bg_grad": "linear-gradient(140deg, #FFEDD5 0%, #FED7AA 48%, #BAE6FD 100%)",
    "surface": "#FFFFFF",
    "surface2": "#FEF08A",
    "text": "#0F172A",
    "muted": "#334155",
    "accent": "#F97316",
    "accent2": "#0284C7",
    "border": "#0F172A",
    "card_system": "modular",
    "composition": "comic-panels",
    "entrance": "panel-snap",
    "exit": "slide-right",
    "bg_pattern": "halftone-dots",
    "shadow": "9px 9px 0px #0284C7",
    "radius": "14px",
    "blend_with": [
      "bold-brutalist",
      "memphis-motion"
    ],
    "best_for": [
      "story",
      "comparison",
      "viral"
    ]
  },
  {
    "id": "retro-future",
    "num": 17,
    "name": "Retro Future",
    "group": "Bold & Dynamic",
    "bg": "#FDF4FF",
    "bg_grad": "linear-gradient(155deg, #FDF4FF 0%, #FAE8FF 48%, #E0E7FF 100%)",
    "surface": "#FFFFFF",
    "surface2": "#F5D0FE",
    "text": "#1E1B4B",
    "muted": "#4338CA",
    "accent": "#C026D3",
    "accent2": "#0891B2",
    "border": "rgba(192, 38, 211, 0.36)",
    "card_system": "morphing",
    "composition": "horizon-grid",
    "entrance": "synth-rise",
    "exit": "glide-left",
    "bg_pattern": "retro-sun-grid",
    "shadow": "0 18px 40px rgba(192, 38, 211, 0.16)",
    "radius": "22px",
    "blend_with": [
      "gradient-glass",
      "liquid-flow"
    ],
    "best_for": [
      "ai",
      "future",
      "gaming"
    ]
  },
  {
    "id": "liquid-flow",
    "num": 18,
    "name": "Liquid Flow",
    "group": "Bold & Dynamic",
    "bg": "#ECFEFF",
    "bg_grad": "linear-gradient(145deg, #ECFEFF 0%, #CFFAFE 50%, #DDD6FE 100%)",
    "surface": "rgba(255, 255, 255, 0.88)",
    "surface2": "#F0FDFA",
    "text": "#0F172A",
    "muted": "#334155",
    "accent": "#06B6D4",
    "accent2": "#8B5CF6",
    "border": "rgba(6, 182, 212, 0.34)",
    "card_system": "morphing",
    "composition": "organic-wave",
    "entrance": "liquid-swell",
    "exit": "float-away",
    "bg_pattern": "liquid-blobs",
    "shadow": "0 20px 44px rgba(6, 182, 212, 0.15)",
    "radius": "34px",
    "blend_with": [
      "gradient-glass",
      "pastel-premium"
    ],
    "best_for": [
      "transitions",
      "creative",
      "apps"
    ]
  },
  {
    "id": "colorful-infographic",
    "num": 19,
    "name": "Colorful Infographic",
    "group": "Infographic & Information",
    "bg": "#F8FAFC",
    "bg_grad": "linear-gradient(160deg, #F8FAFC 0%, #EFF6FF 52%, #FEFCE8 100%)",
    "surface": "#FFFFFF",
    "surface2": "#F1F5F9",
    "text": "#0F172A",
    "muted": "#475569",
    "accent": "#2563EB",
    "accent2": "#F59E0B",
    "border": "rgba(37, 99, 235, 0.25)",
    "card_system": "staggered",
    "composition": "multi-zone-chart",
    "entrance": "bar-grow",
    "exit": "fade-up",
    "bg_pattern": "blueprint-dots",
    "shadow": "0 14px 30px rgba(15, 23, 42, 0.08)",
    "radius": "20px",
    "blend_with": [
      "timeline-cards",
      "data-dashboard"
    ],
    "best_for": [
      "stats",
      "explainer",
      "facts"
    ]
  },
  {
    "id": "swiss-editorial",
    "num": 20,
    "name": "Swiss Editorial",
    "group": "Infographic & Information",
    "bg": "#F4F4F5",
    "bg_grad": "linear-gradient(180deg, #FAFAFA 0%, #F4F4F5 100%)",
    "surface": "#FFFFFF",
    "surface2": "#E4E4E7",
    "text": "#09090B",
    "muted": "#3F3F46",
    "accent": "#DC2626",
    "accent2": "#18181B",
    "border": "#18181B",
    "card_system": "modular",
    "composition": "swiss-grid",
    "entrance": "crisp-slide",
    "exit": "hard-cut",
    "bg_pattern": "swiss-crosshairs",
    "shadow": "0 10px 24px rgba(0, 0, 0, 0.06)",
    "radius": "4px",
    "blend_with": [
      "scientific-cards",
      "editorial-color"
    ],
    "best_for": [
      "rules",
      "principles",
      "architecture"
    ]
  },
  {
    "id": "isometric-world",
    "num": 21,
    "name": "Isometric World",
    "group": "Infographic & Information",
    "bg": "#EEF2F6",
    "bg_grad": "linear-gradient(150deg, #F8FAFC 0%, #E2E8F0 55%, #DBEAFE 100%)",
    "surface": "#FFFFFF",
    "surface2": "#F1F5F9",
    "text": "#0F172A",
    "muted": "#334155",
    "accent": "#FF6B00",
    "accent2": "#2563EB",
    "border": "rgba(255, 107, 0, 0.34)",
    "card_system": "layered",
    "composition": "iso-nodes",
    "entrance": "iso-drop",
    "exit": "slide-right",
    "bg_pattern": "isometric-mesh",
    "shadow": "0 20px 42px rgba(15, 23, 42, 0.12)",
    "radius": "22px",
    "blend_with": [
      "process-flow",
      "data-dashboard"
    ],
    "best_for": [
      "systems",
      "workflow",
      "automation"
    ]
  },
  {
    "id": "scientific-cards",
    "num": 22,
    "name": "Scientific Cards",
    "group": "Infographic & Information",
    "bg": "#F0FDFA",
    "bg_grad": "linear-gradient(155deg, #F0FDFA 0%, #CCFBF1 48%, #E0F2FE 100%)",
    "surface": "#FFFFFF",
    "surface2": "#F0F9FF",
    "text": "#042F2E",
    "muted": "#334155",
    "accent": "#0D9488",
    "accent2": "#0284C7",
    "border": "rgba(13, 148, 136, 0.32)",
    "card_system": "expanding",
    "composition": "diagram-focus",
    "entrance": "lab-reveal",
    "exit": "fade-up",
    "bg_pattern": "atomic-rings",
    "shadow": "0 16px 34px rgba(13, 148, 136, 0.12)",
    "radius": "18px",
    "blend_with": [
      "swiss-editorial",
      "colorful-infographic"
    ],
    "best_for": [
      "science",
      "physics",
      "education"
    ]
  },
  {
    "id": "data-dashboard",
    "num": 23,
    "name": "Data Dashboard",
    "group": "Infographic & Information",
    "bg": "#EFF6FF",
    "bg_grad": "linear-gradient(150deg, #EFF6FF 0%, #DBEAFE 50%, #F0FDF4 100%)",
    "surface": "#FFFFFF",
    "surface2": "#F8FAFC",
    "text": "#0F172A",
    "muted": "#475569",
    "accent": "#1D4ED8",
    "accent2": "#16A34A",
    "border": "rgba(29, 78, 216, 0.25)",
    "card_system": "modular",
    "composition": "kpi-cockpit",
    "entrance": "metric-pop",
    "exit": "shrink-out",
    "bg_pattern": "chart-grid",
    "shadow": "0 16px 36px rgba(29, 78, 216, 0.10)",
    "radius": "22px",
    "blend_with": [
      "modular-grid",
      "colorful-infographic"
    ],
    "best_for": [
      "numbers",
      "finance",
      "growth"
    ]
  },
  {
    "id": "process-flow",
    "num": 24,
    "name": "Process Flow",
    "group": "Infographic & Information",
    "bg": "#F5F3FF",
    "bg_grad": "linear-gradient(155deg, #F5F3FF 0%, #EDE9FE 52%, #E0F2FE 100%)",
    "surface": "#FFFFFF",
    "surface2": "#FAF5FF",
    "text": "#1E1B4B",
    "muted": "#475569",
    "accent": "#6D28D9",
    "accent2": "#0EA5E9",
    "border": "rgba(109, 40, 217, 0.28)",
    "card_system": "timeline",
    "composition": "step-cascade",
    "entrance": "step-lock",
    "exit": "glide-left",
    "bg_pattern": "chevron-flow",
    "shadow": "0 16px 34px rgba(109, 40, 217, 0.11)",
    "radius": "20px",
    "blend_with": [
      "timeline-cards",
      "isometric-world"
    ],
    "best_for": [
      "how-to",
      "tutorials",
      "workflow"
    ]
  },
  {
    "id": "paper-cut",
    "num": 25,
    "name": "Paper Cut",
    "group": "Artistic & Creative",
    "bg": "#FAF5EE",
    "bg_grad": "linear-gradient(160deg, #FAF5EE 0%, #F3E5D8 52%, #E6EFEA 100%)",
    "surface": "#FFFDF9",
    "surface2": "#F6ECE0",
    "text": "#292524",
    "muted": "#57534E",
    "accent": "#D97706",
    "accent2": "#2A9D8F",
    "border": "rgba(255, 255, 255, 0.90)",
    "card_system": "layered",
    "composition": "paper-strata",
    "entrance": "paper-slide",
    "exit": "peel-left",
    "bg_pattern": "cutout-hills",
    "shadow": "0 14px 26px rgba(41, 37, 36, 0.14), 0 3px 0 rgba(255,255,255,0.9) inset",
    "radius": "24px",
    "blend_with": [
      "editorial-magazine",
      "earthy-modern"
    ],
    "best_for": [
      "story",
      "culture",
      "history"
    ]
  },
  {
    "id": "kinetic-collage",
    "num": 26,
    "name": "Kinetic Collage",
    "group": "Artistic & Creative",
    "bg": "#FEF2F2",
    "bg_grad": "linear-gradient(145deg, #FEF2F2 0%, #FEF3C7 50%, #E0E7FF 100%)",
    "surface": "#FFFFFF",
    "surface2": "#FFFBEB",
    "text": "#18181B",
    "muted": "#3F3F46",
    "accent": "#DC2626",
    "accent2": "#4F46E5",
    "border": "rgba(24, 24, 27, 0.22)",
    "card_system": "magazine",
    "composition": "collage-overlap",
    "entrance": "tilt-paste",
    "exit": "pop-away",
    "bg_pattern": "scrap-shapes",
    "shadow": "0 18px 34px rgba(24, 24, 27, 0.13)",
    "radius": "14px",
    "blend_with": [
      "editorial-magazine",
      "pop-art-panels"
    ],
    "best_for": [
      "creative",
      "recap",
      "culture"
    ]
  },
  {
    "id": "color-line-art",
    "num": 27,
    "name": "Color Line Art",
    "group": "Artistic & Creative",
    "bg": "#FFFDF7",
    "bg_grad": "linear-gradient(155deg, #FFFDF7 0%, #F0FDF4 52%, #EFF6FF 100%)",
    "surface": "#FFFFFF",
    "surface2": "#F8FAFC",
    "text": "#0F172A",
    "muted": "#475569",
    "accent": "#0284C7",
    "accent2": "#10B981",
    "border": "#0F172A",
    "card_system": "staggered",
    "composition": "sketch-frame",
    "entrance": "stroke-draw",
    "exit": "fade-up",
    "bg_pattern": "line-contours",
    "shadow": "6px 6px 0px #BAE6FD",
    "radius": "18px",
    "blend_with": [
      "scientific-cards",
      "pastel-premium"
    ],
    "best_for": [
      "explainer",
      "concepts",
      "tips"
    ]
  },
  {
    "id": "soft-3d-clay",
    "num": 28,
    "name": "Soft 3D Clay",
    "group": "Artistic & Creative",
    "bg": "#F3E8FF",
    "bg_grad": "linear-gradient(145deg, #F3E8FF 0%, #FCE7F3 48%, #E0F2FE 100%)",
    "surface": "#FFFFFF",
    "surface2": "#FAF5FF",
    "text": "#1E1B4B",
    "muted": "#4C1D95",
    "accent": "#8B5CF6",
    "accent2": "#F43F5E",
    "border": "rgba(255, 255, 255, 0.95)",
    "card_system": "expanding",
    "composition": "center-orbit",
    "entrance": "clay-squish",
    "exit": "shrink-out",
    "bg_pattern": "clay-spheres",
    "shadow": "0 22px 44px rgba(139, 92, 246, 0.16), 0 -4px 12px rgba(139, 92, 246, 0.08) inset",
    "radius": "36px",
    "blend_with": [
      "pastel-premium",
      "liquid-flow"
    ],
    "best_for": [
      "apps",
      "friendly",
      "ai"
    ]
  },
  {
    "id": "editorial-magazine",
    "num": 29,
    "name": "Editorial Magazine",
    "group": "Artistic & Creative",
    "bg": "#FAF7F2",
    "bg_grad": "linear-gradient(180deg, #FAF7F2 0%, #F1EBE1 100%)",
    "surface": "#FFFFFF",
    "surface2": "#F7F2EA",
    "text": "#141413",
    "muted": "#57534E",
    "accent": "#B91C1C",
    "accent2": "#B45309",
    "border": "rgba(20, 20, 19, 0.16)",
    "card_system": "magazine",
    "composition": "editorial-asym",
    "entrance": "curtain-rise",
    "exit": "fade-up",
    "bg_pattern": "magazine-columns",
    "shadow": "0 16px 36px rgba(20, 20, 19, 0.08)",
    "radius": "10px",
    "blend_with": [
      "paper-cut",
      "editorial-color"
    ],
    "best_for": [
      "luxury",
      "deep-dive",
      "profiles"
    ]
  },
  {
    "id": "cinematic-color",
    "num": 30,
    "name": "Cinematic Color",
    "group": "Artistic & Creative",
    "bg": "#FFF3E0",
    "bg_grad": "linear-gradient(140deg, #FFE0B2 0%, #FFCCBC 45%, #B2EBF2 100%)",
    "surface": "rgba(255, 255, 255, 0.90)",
    "surface2": "#FFF8E1",
    "text": "#1A1C20",
    "muted": "#374151",
    "accent": "#E65100",
    "accent2": "#00838F",
    "border": "rgba(230, 81, 0, 0.30)",
    "card_system": "floating",
    "composition": "widescreen-bands",
    "entrance": "cinema-pan",
    "exit": "glide-left",
    "bg_pattern": "sunlit-rays",
    "shadow": "0 24px 50px rgba(230, 81, 0, 0.16)",
    "radius": "24px",
    "blend_with": [
      "kinetic-typography",
      "pastel-premium"
    ],
    "best_for": [
      "story",
      "transitions",
      "opening"
    ]
  }
]""")
STYLES_BY_ID = {s["id"]: s for s in STYLES_30}

CONTENT_STYLE_MAP = {
    "comparison": ("split-cards", "modular-grid"),
    "stats": ("data-dashboard", "colorful-infographic"),
    "sequence": ("timeline-cards", "process-flow"),
    "headline": ("kinetic-typography", "bold-brutalist"),
    "science": ("scientific-cards", "swiss-editorial"),
    "story": ("cinematic-color", "paper-cut"),
    "multi": ("floating-cards", "layered-stack"),
    "luxury": ("editorial-magazine", "pastel-premium"),
    "ai": ("gradient-glass", "isometric-world"),
}


def get_style(style_id: str) -> dict:
    sid = (style_id or "").strip().lower()
    return STYLES_BY_ID.get(sid, STYLES_BY_ID["pastel-premium"])


def resolve_blended_style(primary_id: str, secondary_id: str = "") -> dict:
    """Blend 75% primary identity with 25% compatible secondary card/motion traits."""
    p = dict(get_style(primary_id))
    sec_id = (secondary_id or "").strip().lower()
    if not sec_id or sec_id not in STYLES_BY_ID or sec_id == p["id"]:
        p["blend_label"] = p["id"]
        return p

    s = STYLES_BY_ID[sec_id]
    # Primary keeps 75% (background, text, primary accent, radius, shadow)
    # Secondary contributes 25% (card_system or entrance motion + secondary accent)
    p["accent2"] = s["accent"]
    p["card_system"] = s["card_system"]
    p["entrance"] = s["entrance"]
    p["blend_label"] = f"{p['id']}+{s['id']}"
    return p


def choose_style_for_scene(scene_kind: str, used_recent: list | None = None) -> dict:
    """Content-aware scene style selector avoiding immediate repetition."""
    used = set(used_recent or [])
    kind = (scene_kind or "multi").strip().lower()
    candidates = list(CONTENT_STYLE_MAP.get(kind, ("pastel-premium", "floating-cards")))
    for s in STYLES_30:
        if kind in s.get("best_for", []) and s["id"] not in candidates:
            candidates.append(s["id"])
    for cid in candidates:
        if cid not in used and cid in STYLES_BY_ID:
            return STYLES_BY_ID[cid]
    return STYLES_BY_ID[candidates[0]]


def svg_background_for(style: dict) -> str:
    """Generate clean, deterministic inline SVG background geometry (zero external images)."""
    pat = style.get("bg_pattern", "soft-orbs")
    a1 = style["accent"]
    a2 = style["accent2"]
    if pat in ("soft-orbs", "clay-spheres", "prism-mesh"):
        shapes = (
            f'<circle cx="880" cy="260" r="270" fill="{a1}" fill-opacity="0.13"/>'
            f'<circle cx="180" cy="1480" r="320" fill="{a2}" fill-opacity="0.14"/>'
            f'<circle cx="540" cy="960" r="210" fill="{a1}" fill-opacity="0.06"/>'
        )
    elif pat in ("bauhaus-shapes", "memphis-confetti", "scrap-shapes"):
        shapes = (
            f'<rect x="760" y="130" width="220" height="220" rx="28" transform="rotate(14 870 240)" fill="{a1}" fill-opacity="0.15"/>'
            f'<polygon points="140,1420 310,1640 60,1680" fill="{a2}" fill-opacity="0.18"/>'
            f'<circle cx="890" cy="1520" r="110" stroke="{a1}" stroke-width="10" stroke-opacity="0.22" fill="none"/>'
        )
    elif pat in ("isometric-mesh", "micro-grid", "swiss-crosshairs", "chart-grid", "blueprint-dots"):
        shapes = (
            f'<defs><pattern id="g_{style["id"]}" width="72" height="72" patternUnits="userSpaceOnUse">'
            f'<path d="M 72 0 L 0 0 0 72" fill="none" stroke="{a1}" stroke-opacity="0.14" stroke-width="1.5"/>'
            f'</pattern></defs>'
            f'<rect width="1080" height="1920" fill="url(#g_{style["id"]})"/>'
            f'<circle cx="860" cy="300" r="230" fill="{a2}" fill-opacity="0.10"/>'
        )
    elif pat in ("cutout-hills", "layered-waves", "liquid-blobs", "organic-arches"):
        shapes = (
            f'<path d="M0 1440 Q 340 1310 680 1430 T 1080 1390 L 1080 1920 L 0 1920 Z" fill="{a1}" fill-opacity="0.13"/>'
            f'<path d="M0 1580 Q 420 1470 780 1590 T 1080 1550 L 1080 1920 L 0 1920 Z" fill="{a2}" fill-opacity="0.15"/>'
        )
    else:
        shapes = (
            f'<line x1="64" y1="210" x2="1016" y2="210" stroke="{a1}" stroke-opacity="0.24" stroke-width="3"/>'
            f'<line x1="64" y1="1680" x2="1016" y2="1680" stroke="{a2}" stroke-opacity="0.24" stroke-width="3"/>'
            f'<circle cx="910" cy="210" r="14" fill="{a1}" fill-opacity="0.45"/>'
        )
    return f'<svg class="ms30-bg-svg" viewBox="0 0 1080 1920" width="1080" height="1920" preserveAspectRatio="xMidYMid slice">{shapes}</svg>'


def inject_style_system_into_html(html: str, html_path=None, channel_id: str | None = None) -> str:
    """Injects Style System 30 CSS/JS and resolves data-style / data-style-blend attributes."""
    css_path = ROOT / "assets" / "motion_styles_30.css"
    js_path = ROOT / "assets" / "motion_styles_30.js"
    css_txt = css_path.read_text(encoding="utf-8") if css_path.is_file() else ""
    js_txt = js_path.read_text(encoding="utf-8") if js_path.is_file() else ""

    # Replace data-style / data-style-blend on <section ...> with inline CSS variables + SVG background
    def _decorate_scene(m):
        tag = m.group(0)
        m_blend = re.search(r'\bdata-style-blend=(["\'])(.*?)\1', tag, flags=re.I)
        m_style = re.search(r'\bdata-style=(["\'])(.*?)\1', tag, flags=re.I)
        if not m_blend and not m_style:
            return tag

        if m_blend:
            parts = [x.strip() for x in m_blend.group(2).split("+") if x.strip()]
            st = resolve_blended_style(parts[0], parts[1] if len(parts) > 1 else "")
        else:
            st = get_style(m_style.group(2))

        vars_css = (
            f"--ms-bg:{st['bg']};--ms-bg-grad:{st['bg_grad']};--ms-surface:{st['surface']};"
            f"--ms-surface2:{st['surface2']};--ms-text:{st['text']};--ms-muted:{st['muted']};"
            f"--ms-accent:{st['accent']};--ms-accent2:{st['accent2']};--ms-border:{st['border']};"
            f"--ms-shadow:{st['shadow']};--ms-radius:{st['radius']};"
        )
        # Ensure data-card-system & data-composition attributes exist on section
        extra_attrs = ""
        if "data-card-system=" not in tag:
            extra_attrs += f' data-card-system="{st["card_system"]}"'
        if "data-composition=" not in tag:
            extra_attrs += f' data-composition="{st["composition"]}"'
        if "data-entrance=" not in tag:
            extra_attrs += f' data-entrance="{st["entrance"]}"'
        if "data-exit-style=" not in tag:
            extra_attrs += f' data-exit-style="{st["exit"]}"'

        if re.search(r'\bstyle=(["\'])(.*?)\1', tag, flags=re.I):
            tag = re.sub(
                r'\bstyle=(["\'])(.*?)\1',
                lambda sm: f'style="{vars_css}{sm.group(2)}"',
                tag,
                count=1,
                flags=re.I,
            )
        else:
            extra_attrs += f' style="{vars_css}"'

        tag = tag[:-1] + extra_attrs + ">"
        return tag + svg_background_for(st)

    html = auto_assign_styles_for_html(html)
    out = re.sub(r"<section\b[^>]*>", _decorate_scene, html, flags=re.I)

    if css_txt and "id=\"ms30-core-css\"" not in out:
        block = f'<style id="ms30-core-css">\n{css_txt}\n</style>\n'
        out = out.replace("</head>", block + "</head>", 1) if "</head>" in out else block + out

    if js_txt and "id=\"ms30-core-js\"" not in out:
        jblock = f'<script id="ms30-core-js">\n{js_txt}\n</script>\n'
        out = out.replace("</body>", jblock + "</body>", 1) if "</body>" in out else out + jblock

    try:
        import os
        from engine.vfx_director import inject_vfx_into_html, load_episode_overrides
        _cid = channel_id or os.environ.get('CHANNEL_ID', '').strip()
        _tier, _brand = 'lite', None
        if _cid:
            _cf = ROOT / 'channels' / f'{_cid}.json'
            if _cf.is_file():
                _cdata = json.loads(_cf.read_text(encoding='utf-8'))
                _tier = _cdata.get('vfx_tier', 'lite')
                _brand = _cdata.get('brand_dna')
        _ov = load_episode_overrides(Path(html_path)) if html_path else {}
        out = inject_vfx_into_html(out, tier=_tier, brand_dna=_brand, overrides=_ov)
    except Exception:
        pass
    return out


SEMANTIC_STYLE_KEYWORDS = [
    (r"(?:\bvs\b|versus|مقارنة|ضد|الفرق بين|myth|خرافة)", "comparison"),
    (r"(?:%|\$|million|billion|tons|ألف|مليون|مليار|نسبة|إحصائ|رقم)", "stats"),
    (r"(?:step|first|second|third|timeline|خطوة|أولاً|ثانياً|مراحل|تاريخ)", "sequence"),
    (r"(?:atom|quantum|physics|planet|brain|علم|فيزياء|ذرة|فضاء|تجربة)", "science"),
    (r"(?:ai|app|tool|workflow|code|ذكاء اصطناعي|أداة|تطبيق|أتمتة)", "ai"),
    (r"(?:story|once|imagine|secret|قصة|تخيل|سر|حكاية)", "story"),
]


def detect_scene_kind(text: str) -> str:
    low = (text or "").lower()
    for pat, kind in SEMANTIC_STYLE_KEYWORDS:
        if re.search(pat, low, flags=re.I):
            return kind
    return "multi"


def auto_assign_styles_for_html(html: str) -> str:
    """Deterministic Style Director: assigns data-style automatically when missing or 'auto'."""
    used_recent = []

    def _assign(m):
        open_tag, inner, close_tag = m.group(1), m.group(2), m.group(3)
        has_blend = bool(re.search(r'\bdata-style-blend=(["\']).+?\1', open_tag, flags=re.I))
        m_st = re.search(r'\bdata-style=(["\'])(.*?)\1', open_tag, flags=re.I)
        if has_blend:
            return m.group(0)
        if m_st and m_st.group(2).strip().lower() not in ("", "auto"):
            used_recent.append(m_st.group(2).strip().lower())
            return m.group(0)

        kind = detect_scene_kind(inner)
        picked = choose_style_for_scene(kind, used_recent=used_recent[-3:])
        used_recent.append(picked["id"])
        if m_st:
            open_tag = re.sub(r'\bdata-style=(["\']).*?\1', f'data-style="{picked["id"]}"', open_tag, count=1)
        else:
            open_tag = open_tag[:-1] + f' data-style="{picked["id"]}">'
        return open_tag + inner + close_tag

    return re.sub(r"(<section\b[^>]*>)([\s\S]*?)(</section>)", _assign, html, flags=re.I)
