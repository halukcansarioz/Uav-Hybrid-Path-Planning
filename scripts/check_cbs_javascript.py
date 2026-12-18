#!/usr/bin/env python3
"""Syntax-check every inline JavaScript block embedded in the CBS demo HTML."""

from __future__ import annotations

import subprocess
import tempfile
from html.parser import HTMLParser
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
HTML_PATH = ROOT / "CBS/iha_turkiye_harita_rota_planlama.html"


class InlineScriptCollector(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=False)
        self.scripts: list[str] = []
        self._active = False
        self._external = False
        self._parts: list[str] = []

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag.lower() != "script":
            return
        self._active = True
        self._external = any(name.lower() == "src" and value for name, value in attrs)
        self._parts = []

    def handle_data(self, data: str) -> None:
        if self._active and not self._external:
            self._parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() != "script" or not self._active:
            return
        source = "".join(self._parts).strip()
        if source and not self._external:
            self.scripts.append(source)
        self._active = False
        self._external = False
        self._parts = []


def main() -> int:
    if not HTML_PATH.is_file():
        raise FileNotFoundError(f"CBS demo HTML not found: {HTML_PATH}")

    collector = InlineScriptCollector()
    collector.feed(HTML_PATH.read_text(encoding="utf-8"))
    collector.close()
    if not collector.scripts:
        raise RuntimeError("No inline JavaScript blocks were found in the CBS demo.")

    with tempfile.TemporaryDirectory(prefix="cbs-js-check-") as temp_dir:
        for index, source in enumerate(collector.scripts, start=1):
            js_path = Path(temp_dir) / f"inline-{index}.js"
            js_path.write_text(source, encoding="utf-8")
            try:
                result = subprocess.run(
                    ["node", "--check", str(js_path)],
                    capture_output=True,
                    text=True,
                    check=False,
                )
            except FileNotFoundError as exc:
                raise RuntimeError(
                    "Node.js is required for CBS JavaScript syntax validation."
                ) from exc
            if result.returncode != 0:
                raise RuntimeError(
                    f"Inline JavaScript block {index} has a syntax error:\n"
                    f"{result.stdout}\n{result.stderr}"
                )

    print(f"OK: {len(collector.scripts)} inline CBS JavaScript block(s) passed node --check.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
