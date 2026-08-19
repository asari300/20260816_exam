"""手順1: 過去問PDFを取得して `exams/<slug>/sources/pdf/` に置く。

取得先・ファイル名・年度は exam.yaml の `sources` にある。
冪等: 既に正しいサイズで存在するファイルは再取得しない。
"""

from __future__ import annotations

import sys
import urllib.error
import urllib.request
from pathlib import Path

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0 Safari/537.36"
)


def targets(exam) -> list[tuple[str, str]]:
    """(ファイル名, URL) を列挙する。"""
    return [(exam.pdf_name(year, key), exam.pdf_url(year, key))
            for year in exam.years for key in exam.sources["kinds"]]


def remote_size(url: str) -> int | None:
    req = urllib.request.Request(url, headers={"User-Agent": UA}, method="HEAD")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return int(r.headers.get("Content-Length", 0)) or None
    except urllib.error.URLError:
        return None


def download(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=180) as r:
        return r.read()


def write_sources(exam, rows: list[tuple[str, str, int]]) -> None:
    """取得結果から SOURCES.md を作る。本文は exam.yaml が持つ。"""
    lines = ["# 出典 (SOURCES)", "",
             exam.sources.get("provenance", "").rstrip(), "",
             "| ファイル | サイズ | URL |", "| --- | ---: | --- |"]
    lines += [f"| `{name}` | {size:,} | {url} |" for name, url, size in rows]
    notes = exam.sources.get("notes", "").rstrip()
    if notes:
        lines += ["", "## 注記", "", notes, ""]
    (exam.sources_dir / "SOURCES.md").write_text("\n".join(lines), encoding="utf-8")


def main(exam) -> int:
    exam.pdf_dir.mkdir(parents=True, exist_ok=True)
    failures: list[str] = []
    rows: list[tuple[str, str, int]] = []
    want = targets(exam)

    for name, url in want:
        path: Path = exam.pdf_dir / name
        expected = remote_size(url)

        if path.exists() and expected and path.stat().st_size == expected:
            print(f"  skip  {name}  ({expected:,} bytes, 既存)")
            rows.append((name, url, expected))
            continue

        try:
            data = download(url)
        except urllib.error.URLError as e:
            print(f"  FAIL  {name}: {e}", file=sys.stderr)
            failures.append(name)
            continue

        # PDF であることを必ず確認してから書く
        if not data.startswith(b"%PDF-"):
            print(f"  FAIL  {name}: PDF ではない (先頭 {data[:8]!r})", file=sys.stderr)
            failures.append(name)
            continue
        if expected and len(data) != expected:
            print(f"  FAIL  {name}: サイズ不一致 期待 {expected:,} / 実際 {len(data):,}",
                  file=sys.stderr)
            failures.append(name)
            continue

        path.write_bytes(data)
        print(f"  get   {name}  ({len(data):,} bytes)")
        rows.append((name, url, len(data)))

    write_sources(exam, rows)

    total = sum(r[2] for r in rows)
    print(f"  {len(rows)}/{len(want)} ファイル, 合計 {total / 1024 / 1024:.1f} MB"
          f" -> {exam.rel(exam.pdf_dir)}")
    if failures:
        print(f"失敗: {', '.join(failures)}", file=sys.stderr)
        return 1
    return 0
