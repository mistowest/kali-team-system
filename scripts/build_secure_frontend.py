#!/usr/bin/env python3
"""Build hardened frontend assets into web/dist.

Important boundary: browser-delivered HTML/JS can always be inspected or
reconstructed by a sufficiently capable attacker. This build removes clean source
from the Nginx image, strips comments/sourcemaps, minifies assets, and, when the
optional `javascript-obfuscator` binary is available, applies aggressive
JavaScript obfuscation to the dist bundle.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
DIST = WEB / "dist"
OBFUSCATE = os.environ.get("FRONTEND_STRONG_OBFUSCATION", "true").lower() == "true"


def minify_html(text: str) -> str:
    text = re.sub(r"<!--(?!\[if).*?-->", "", text, flags=re.S)
    text = re.sub(r"\s+integrity=\"[^\"]*\"", "", text)
    text = re.sub(r">\s+<", "><", text)
    text = re.sub(r"\s{2,}", " ", text)
    return text.strip() + "\n"


def _strip_line_comment(line: str) -> str:
    out = []
    quote = ""
    escaped = False
    i = 0
    while i < len(line):
        ch = line[i]
        nxt = line[i + 1] if i + 1 < len(line) else ""
        if quote:
            out.append(ch)
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == quote:
                quote = ""
            i += 1
            continue
        if ch in {'"', "'", "`"}:
            quote = ch
            out.append(ch)
            i += 1
            continue
        if ch == "/" and nxt == "/":
            break
        out.append(ch)
        i += 1
    return "".join(out)


def minify_js(text: str) -> str:
    # Conservative minification preserving ES module import/export semantics.
    lines: list[str] = []
    in_block = False
    for raw in text.splitlines():
        stripped = raw.strip()
        if not stripped:
            continue
        if in_block:
            if "*/" in stripped:
                in_block = False
                stripped = stripped.split("*/", 1)[1].strip()
            else:
                continue
        while stripped.startswith("/*"):
            if "*/" not in stripped:
                in_block = True
                stripped = ""
                break
            stripped = stripped.split("*/", 1)[1].strip()
        if not stripped:
            continue
        stripped = _strip_line_comment(stripped).strip()
        if stripped:
            lines.append(stripped)
    return "\n".join(lines) + "\n"


def minify_css(text: str) -> str:
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"\s*([{}:;,>])\s*", r"\1", text)
    return text.strip() + "\n"


def copy_file(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    if src.suffix.lower() in {".map", ".ts", ".tsx", ".jsx"}:
        return
    text_suffixes = {".html", ".js", ".mjs", ".css", ".json", ".svg", ".txt"}
    if src.suffix.lower() not in text_suffixes:
        shutil.copy2(src, dst)
        return
    text = src.read_text(encoding="utf-8")
    if src.suffix.lower() == ".html":
        text = minify_html(text)
    elif src.suffix.lower() in {".js", ".mjs"}:
        text = minify_js(text)
    elif src.suffix.lower() == ".css":
        text = minify_css(text)
    dst.write_text(text, encoding="utf-8")


def obfuscate_with_javascript_obfuscator() -> None:
    binary = shutil.which("javascript-obfuscator")
    if not OBFUSCATE:
        print("Strong JS obfuscation disabled by FRONTEND_STRONG_OBFUSCATION=false")
        return
    if not binary:
        print("javascript-obfuscator not found; dist uses conservative minification only. Install npm package for stronger JS obfuscation.")
        return
    for path in sorted((DIST / "static" / "js").rglob("*.js")):
        cmd = [
            binary,
            str(path),
            "--output", str(path),
            "--compact", "true",
            "--self-defending", "true",
            "--string-array", "true",
            "--string-array-rotate", "true",
            "--string-array-shuffle", "true",
            "--string-array-encoding", "base64",
            "--split-strings", "true",
            "--split-strings-chunk-length", "5",
            "--dead-code-injection", "true",
            "--dead-code-injection-threshold", "0.25",
            "--disable-console-output", "true",
            "--source-map", "false",
        ]
        subprocess.run(cmd, check=True)


def main() -> None:
    if DIST.exists():
        shutil.rmtree(DIST)
    for src_root in (WEB / "public", WEB / "static"):
        for src in src_root.rglob("*"):
            if src.is_file():
                rel = src.relative_to(src_root) if src_root.name == "public" else Path("static") / src.relative_to(src_root)
                copy_file(src, DIST / rel)
    obfuscate_with_javascript_obfuscator()
    print(f"Built hardened frontend assets at {DIST}")


if __name__ == "__main__":
    main()
