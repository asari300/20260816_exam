"""手順1: 過去問PDFを取得して `exams/<slug>/sources/pdf/` に置く。

取得先・ファイル名・年度は exam.yaml の `sources` にある。
冪等: 既に正しいサイズで存在するファイルは再取得しない。

年度に紐づく問題・正答肢のPDFのほかに、シラバスや試験要綱のような
**年度によらない一次資料**（`sources.extra`）も同じ場所・同じ冪等の規則で取れる。
取得と検証の仕組みは両者で変わらないので `fetch_all` に共通化してある。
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
    # 1冊子に複数区分が載る試験は kinds が同じファイルを指す。二重に取らない。
    return list(dict.fromkeys((exam.pdf_name(year, key), exam.pdf_url(year, key))
                              for year in exam.years for key in exam.sources["kinds"]))


def remote_size(url: str) -> int | None:
    req = urllib.request.Request(url, headers={"User-Agent": UA}, method="HEAD")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return int(r.headers.get("Content-Length", 0)) or None
    except OSError:  # URLError も TimeoutError もここに入る
        return None


def download(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=180) as r:
        return r.read()


def fetch_all(exam, want: list[tuple[str, str]]) -> tuple[list[tuple[str, str, int]], list[str]]:
    """(ファイル名, URL) の並びを取得する。

    年度ぶんのPDFも年度によらない一次資料も、取得・検証・冪等の仕組みは同じなので
    ここに1本化してある。呼び出し側は対象の列挙だけを変える。
    """
    rows: list[tuple[str, str, int]] = []
    failures: list[str] = []

    for name, url in want:
        path: Path = exam.pdf_dir / name
        expected = remote_size(url)

        if path.exists() and expected and path.stat().st_size == expected:
            print(f"  skip  {name}  ({expected:,} bytes, 既存)")
            rows.append((name, url, expected))
            continue

        try:
            data = download(url)
        except OSError as e:  # 読み取りタイムアウト(TimeoutError)も拾う
            print(f"  FAIL  {name}: {e}", file=sys.stderr)
            failures.append(name)
            continue

        # PDF であることを必ず確認してから書く（シラバスにはHTMLもあるので拡張子が .pdf のものだけ）
        if name.endswith(".pdf") and not data.startswith(b"%PDF-"):
            print(f"  FAIL  {name}: PDF ではない (先頭 {data[:8]!r})", file=sys.stderr)
            failures.append(name)
            continue
        # 動的に生成されるHTMLは HEAD と GET で Content-Length が変わるので、サイズの突合は PDF だけ
        if name.endswith(".pdf") and expected and len(data) != expected:
            print(f"  FAIL  {name}: サイズ不一致 期待 {expected:,} / 実際 {len(data):,}",
                  file=sys.stderr)
            failures.append(name)
            continue

        path.write_bytes(data)
        print(f"  get   {name}  ({len(data):,} bytes)")
        rows.append((name, url, len(data)))

    return rows, failures


def write_sources(exam, rows: list[tuple[str, str, int]],
                  extra_cfg: list[dict], extra_rows: list[tuple[str, str, int]]) -> None:
    """取得結果から SOURCES.md を作る。本文は exam.yaml が持つ。"""
    lines = ["# 出典 (SOURCES)", "",
             exam.sources.get("provenance", "").rstrip(), "",
             "| ファイル | サイズ | URL |", "| --- | ---: | --- |"]
    lines += [f"| `{name}` | {size:,} | {url} |" for name, url, size in rows]

    # 年度によらない一次資料は「内容」が要る（ファイル名だけでは何のPDFか分からない）。
    # extra を持たない試験ではこの節ごと出さない（既存試験のSOURCES.mdを変えないため）。
    if extra_cfg:
        notes = {e["name"]: e.get("note", "") for e in extra_cfg}
        lines += ["", "## 年度によらない一次資料", "",
                 "| ファイル | サイズ | 内容 | URL |", "| --- | ---: | --- | --- |"]
        lines += [f"| `{name}` | {size:,} | {notes.get(name, '')} | {url} |"
                 for name, url, size in extra_rows]

    notes_text = exam.sources.get("notes", "").rstrip()
    if notes_text:
        lines += ["", "## 注記", "", notes_text, ""]
    (exam.sources_dir / "SOURCES.md").write_text("\n".join(lines), encoding="utf-8")


def write_sources_syllabus(exam, rows: list[tuple[str, str, int]]) -> None:
    """過去問を持たない試験の SOURCES.md。取得日（exam.yaml の `retrieved`）を必ず載せる。"""
    meta = {d["name"]: d for d in exam.syllabus_docs}
    lines = ["# 出典 (SOURCES)", "",
             exam.sources.get("provenance", "").rstrip(), "",
             "| ファイル | サイズ | 取得日 | 内容 | URL |", "| --- | ---: | --- | --- | --- |"]
    lines += [f"| `{name}` | {size:,} | {meta[name].get('retrieved', '')} | "
              f"{meta[name].get('note', '')} | {url} |" for name, url, size in rows]
    notes_text = exam.sources.get("notes", "").rstrip()
    if notes_text:
        lines += ["", "## 注記", "", notes_text, ""]
    (exam.sources_dir / "SOURCES.md").write_text("\n".join(lines), encoding="utf-8")


def main_syllabus(exam) -> int:
    """過去問を持たない試験: シラバス／試験ガイドだけを取得する。"""
    exam.pdf_dir.mkdir(parents=True, exist_ok=True)
    docs = exam.syllabus_docs
    if not docs:
        print("  sources.syllabus が空（kind: syllabus の試験には取得先が要る）", file=sys.stderr)
        return 1
    rows, failures = fetch_all(exam, [(d["name"], d["url"]) for d in docs])
    if failures:
        print("  SOURCES.md は変更しませんでした（失敗あり）", file=sys.stderr)
        print(f"失敗: {', '.join(failures)}", file=sys.stderr)
        return 1
    write_sources_syllabus(exam, rows)
    print(f"  {len(rows)}/{len(docs)} ファイル -> {exam.rel(exam.pdf_dir)}")
    return 0


def main(exam) -> int:
    if not exam.has_questions:
        return main_syllabus(exam)
    exam.pdf_dir.mkdir(parents=True, exist_ok=True)

    want = targets(exam)
    rows, failures = fetch_all(exam, want)

    extra_cfg = exam.sources.get("extra") or []
    extra_want = [(e["name"], e["url"]) for e in extra_cfg]
    extra_rows, extra_failures = fetch_all(exam, extra_want)
    failures += extra_failures

    # 失敗があると行が欠けるので、SOURCES.md は書き換えない
    if failures:
        print("  SOURCES.md は変更しませんでした（失敗あり）", file=sys.stderr)
    else:
        write_sources(exam, rows, extra_cfg, extra_rows)

    all_rows = rows + extra_rows
    total = sum(r[2] for r in all_rows)
    print(f"  {len(all_rows)}/{len(want) + len(extra_want)} ファイル, "
          f"合計 {total / 1024 / 1024:.1f} MB -> {exam.rel(exam.pdf_dir)}")
    if failures:
        print(f"失敗: {', '.join(failures)}", file=sys.stderr)
        return 1
    return 0
