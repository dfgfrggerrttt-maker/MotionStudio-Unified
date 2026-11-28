#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Ubuntu environment doctor for the HTML Motion Engine and Auto Editor.

Read-only by default. Use --fix to install the supported system/Python
requirements, and --deep to launch Chromium and verify a real browser session.
"""
from __future__ import annotations

import argparse
import asyncio
import importlib.metadata
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REQUIRED_PYTHON = (3, 9)
REQUIRED_PACKAGES = {"playwright": "playwright", "edge-tts": "edge_tts"}
OPTIONAL_PACKAGES = {"faster-whisper": "faster_whisper", "opencv-python-headless": "cv2"}


def run_version(command: list[str]) -> dict:
    try:
        p = subprocess.run(command, capture_output=True, text=True, timeout=10)
        output = (p.stdout or p.stderr).strip().splitlines()
        return {"ok": p.returncode == 0, "version": output[0] if output else "no version output"}
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"ok": False, "version": str(exc)}


def executable(candidates: tuple[str, ...]) -> str | None:
    for candidate in candidates:
        found = shutil.which(candidate)
        if found:
            return found
    return None


def package_version(dist: str, module: str) -> dict:
    try:
        version = importlib.metadata.version(dist)
        return {"ok": True, "version": version}
    except importlib.metadata.PackageNotFoundError:
        try:
            __import__(module)
            return {"ok": True, "version": "installed (metadata unavailable)"}
        except Exception:
            return {"ok": False, "version": "not installed"}


def browser_candidates() -> list[str]:
    found = executable(("chromium", "chromium-browser", "google-chrome", "google-chrome-stable", "chrome"))
    candidates = [os.environ.get("CHROMIUM_PATH"), found]
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            candidates.append(p.chromium.executable_path)
    except Exception:
        pass
    return [str(Path(x).expanduser()) for x in candidates if x and Path(x).is_file() and os.access(x, os.X_OK)]


def writable_location(path: Path) -> dict:
    probe = path
    while not probe.exists() and probe != probe.parent:
        probe = probe.parent
    ok = probe.is_dir() and os.access(probe, os.W_OK)
    return {"ok": ok, "path": str(path), "nearest_existing_parent": str(probe),
            "detail": "writable" if ok else "not writable or parent is not a directory"}


def collect_report(deep: bool = False) -> dict:
    py_ok = sys.version_info >= REQUIRED_PYTHON
    report = {
        "platform": {"system": platform.system(), "release": platform.release(),
                     "machine": platform.machine()},
        "python": {"ok": py_ok, "version": platform.python_version(),
                   "required": ">=3.9"},
        "tools": {},
        "python_packages": {},
        "paths": {},
        "browser": {"ok": False, "executable": None, "deep_test": "not requested"},
        "notes": [],
    }

    for name, candidates in {
        "ffmpeg": ("ffmpeg",), "ffprobe": ("ffprobe",),
    }.items():
        path = executable(candidates)
        item = run_version([path, "-version"]) if path else {
            "ok": False, "version": "not found in PATH"}
        item["path"] = path
        item["required"] = True
        report["tools"][name] = item

    for dist, module in REQUIRED_PACKAGES.items():
        report["python_packages"][dist] = {**package_version(dist, module), "required": True}
    for dist, module in OPTIONAL_PACKAGES.items():
        report["python_packages"][dist] = {**package_version(dist, module), "required": False}

    browsers = browser_candidates()
    if browsers:
        report["browser"].update({"ok": True, "executable": browsers[0]})
    else:
        report["notes"].append("Chromium was not found. Ubuntu uses Playwright-managed Chromium.")

    report["paths"]["output"] = writable_location(ROOT / "output")
    report["paths"]["work"] = writable_location(ROOT / "work")

    if deep and report["browser"]["ok"]:
        report["browser"]["deep_test"] = deep_browser_test(report["browser"]["executable"])
        report["browser"]["ok"] = report["browser"]["deep_test"]["ok"]
    elif deep:
        report["browser"]["deep_test"] = {"ok": False, "error": "No executable Chromium was discovered."}

    return report


def deep_browser_test(executable_path: str) -> dict:
    async def check() -> dict:
        from playwright.async_api import async_playwright
        async with async_playwright() as p:
            browser = await p.chromium.launch(
                headless=True, executable_path=executable_path,
                args=["--no-sandbox", "--disable-dev-shm-usage"])
            page = await browser.new_page(viewport={"width": 320, "height": 568})
            await page.set_content("<html><body><main>environment-doctor-ok</main></body></html>")
            text = await page.locator("main").inner_text()
            await browser.close()
            return {"ok": text == "environment-doctor-ok", "detail": "Chromium launched and rendered a test page."}
    try:
        return asyncio.run(check())
    except Exception as exc:
        return {"ok": False, "error": f"{type(exc).__name__}: {exc}"}


def install_dependencies() -> list[str]:
    """Install Ubuntu/Debian system and isolated Python requirements on explicit --fix."""
    if not shutil.which("apt-get"):
        raise RuntimeError("Automatic installation is supported only on Ubuntu/Debian systems with apt-get.")
    actions: list[str] = []
    sudo = [] if os.geteuid() == 0 else (["sudo"] if shutil.which("sudo") else [])
    if os.geteuid() != 0 and not sudo:
        raise RuntimeError("Ubuntu dependency installation needs root or sudo.")

    commands = [
        sudo + ["apt-get", "update"],
        sudo + ["apt-get", "install", "-y", "python3-venv", "python3-pip", "ffmpeg",
                "fontconfig", "fonts-dejavu-core", "fonts-noto-core", "fonts-noto-extra",
                "fonts-noto-cjk", "libass9", "ca-certificates"],
    ]
    for cmd in commands:
        result = subprocess.run(cmd, cwd=ROOT)
        actions.append(f"{'OK' if result.returncode == 0 else 'FAILED'}: {' '.join(cmd)}")
        if result.returncode:
            raise RuntimeError(f"System dependency command failed: {' '.join(cmd)}")

    venv_python = ROOT / ".venv" / "bin" / "python"
    if not venv_python.exists():
        subprocess.run([sys.executable, "-m", "venv", str(ROOT / ".venv")], check=True)
    subprocess.run([str(venv_python), "-m", "pip", "install", "-r", str(ROOT / "requirements.txt")],
                   check=True, cwd=ROOT)
    actions.append("OK: Python requirements installed in telegram-video-bot/.venv")
    subprocess.run([str(venv_python), "-m", "playwright", "install", "--with-deps", "chromium"], check=True, cwd=ROOT)
    actions.append("OK: Playwright Chromium installed")
    return actions

def summarize(report: dict) -> tuple[list[str], list[str]]:
    failures, warnings = [], []
    if not report["python"]["ok"]:
        failures.append("Python version is below 3.9.")
    for name, item in report["tools"].items():
        if item.get("required") and not item["ok"]:
            failures.append(f"Required tool missing: {name}.")
        elif not item["ok"]:
            warnings.append(f"Optional tool missing: {name}.")
    for name, item in report["python_packages"].items():
        if item["required"] and not item["ok"]:
            failures.append(f"Required Python package missing: {name}.")
        elif not item["ok"]:
            warnings.append(f"Optional Python package missing: {name}.")
    if not report["browser"]["ok"]:
        failures.append("Chromium is missing or failed the browser launch test.")
    for name, item in report["paths"].items():
        if not item["ok"]:
            failures.append(f"{name} directory is not writable.")
    return failures, warnings


def main() -> int:
    parser = argparse.ArgumentParser(description="Check and repair the video-engine runtime environment.")
    parser.add_argument("--check", action="store_true", help="Run the read-only environment check (default).")
    parser.add_argument("--deep", action="store_true", help="Launch Chromium and render a test page.")
    parser.add_argument("--fix", action="store_true", help="Install supported system and Python dependencies.")
    parser.add_argument("--json", action="store_true", help="Print machine-readable JSON.")
    parser.add_argument("--strict", action="store_true", help="Return non-zero when required checks fail.")
    args = parser.parse_args()

    actions = []
    if args.fix:
        try:
            actions = install_dependencies()
        except Exception as exc:
            print(f"Dependency installation failed: {type(exc).__name__}: {exc}", file=sys.stderr)
            return 2

    directory_errors = []
    # A normal check must remain genuinely read-only. Directory creation is
    # reserved for the explicit repair/setup path.
    if args.fix:
        for directory in (ROOT / "output", ROOT / "work"):
            try:
                directory.mkdir(parents=True, exist_ok=True)
            except OSError as exc:
                directory_errors.append("Cannot prepare " + str(directory) + ": " + str(exc))
    report = collect_report(deep=args.deep)
    report["notes"].extend(directory_errors)
    failures, warnings = summarize(report)
    report["failures"], report["warnings"], report["install_actions"] = failures, warnings, actions

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print("ENVIRONMENT DOCTOR — " + report["platform"]["system"].upper())
        print(f"Python: {report['python']['version']} ({'OK' if report['python']['ok'] else 'UNSUPPORTED'})")
        for group, items in (("Tools", report["tools"]), ("Python packages", report["python_packages"])):
            print(f"\n{group}:")
            for name, item in items.items():
                status = "OK" if item["ok"] else ("OPTIONAL/MISSING" if not item.get("required") else "MISSING")
                print(f"  [{status}] {name}: {item.get('version', '')} {item.get('path', '')}".rstrip())
        print(f"\nChromium: {'OK' if report['browser']['ok'] else 'MISSING/FAILED'} — {report['browser'].get('executable') or ''}")
        if args.deep:
            print("Browser launch:", report["browser"]["deep_test"])
        print("\nPaths:")
        for name, item in report["paths"].items():
            print("  [" + ("OK" if item["ok"] else "FAILED") + "] " + name + ": " + item["path"])
        print("\nFailures:")
        for item in failures:
            print("  - " + item)
        print("Warnings:")
        for item in warnings:
            print("  - " + item)
        for note in report["notes"]:
            print("Note:", note)
        for action in actions:
            print("Install:", action)
        print("\nRESULT: " + ("READY" if not failures else "NOT READY"))

    return 1 if args.strict and failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
