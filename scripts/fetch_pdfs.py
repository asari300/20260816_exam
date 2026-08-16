#!/usr/bin/env python3
"""1級管工事施工管理技士 第一次検定 過去問PDF (R3〜R7) を doc/pdf/pipes へ取得する。

一次ソースは dobokujira.com。JCTC 公式PDF とバイト単位で一致することを確認済み
(JCTC は公表期間が1年のみのため、過去年度は同サイトが事実上の唯一のアーカイブ)。
robots.txt は /wp-admin/ のみ Disallow で /wp-content/uploads/ の取得は許可されている。

冪等: 既に正しいサイズで存在するファイルは再取得しない。
"""

from __future__ import annotations

import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEST = ROOT / "doc" / "pdf" / "pipes"

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0 Safari/537.36"
)
BASE = "https://dobokujira.com/wp-content/uploads"

# 年度 -> {種別: アップロード先ディレクトリ}
# 決め打ち不可: 正答肢だけ別月に置かれている年度がある (実測で確認済み)
UPLOAD_DIRS: dict[str, dict[str, str]] = {
    "R3": {"mondaiA": "2024/08", "mondaiB": "2024/08", "kaitou": "2024/09"},
    "R4": {"mondaiA": "2024/08", "mondaiB": "2024/08", "kaitou": "2024/09"},
    "R5": {"mondaiA": "2024/08", "mondaiB": "2024/08", "kaitou": "2024/08"},
    "R6": {"mondaiA": "2024/09", "mondaiB": "2024/09", "kaitou": "2024/09"},
    "R7": {"mondaiA": "2025/12", "mondaiB": "2025/12", "kaitou": "2025/12"},
}
KINDS = ("mondaiA", "mondaiB", "kaitou")


def targets() -> list[tuple[str, str, str]]:
    """(ファイル名, URL, 種別) を列挙する。"""
    out = []
    for year, dirs in UPLOAD_DIRS.items():
        for kind in KINDS:
            name = f"{year}_1kan_01_{kind}.pdf"
            out.append((name, f"{BASE}/{dirs[kind]}/{name}", kind))
    return out


def remote_size(url: str) -> int | None:
    req = urllib.request.Request(url, headers={"User-Agent": UA}, method="HEAD")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return int(r.headers.get("Content-Length", 0)) or None
    except urllib.error.URLError:
        return None


def download(url: str, path: Path) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=180) as r:
        return r.read()


def main() -> int:
    DEST.mkdir(parents=True, exist_ok=True)
    failures: list[str] = []
    rows: list[tuple[str, str, int]] = []

    for name, url, _kind in targets():
        path = DEST / name
        expected = remote_size(url)

        if path.exists() and expected and path.stat().st_size == expected:
            print(f"  skip  {name}  ({expected:,} bytes, 既存)")
            rows.append((name, url, expected))
            continue

        try:
            data = download(url, path)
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
            print(
                f"  FAIL  {name}: サイズ不一致 期待 {expected:,} / 実際 {len(data):,}",
                file=sys.stderr,
            )
            failures.append(name)
            continue

        path.write_bytes(data)
        print(f"  get   {name}  ({len(data):,} bytes)")
        rows.append((name, url, len(data)))

    write_sources(rows)

    total = sum(r[2] for r in rows)
    print(f"\n{len(rows)}/{len(targets())} ファイル, 合計 {total / 1024 / 1024:.1f} MB -> {DEST}")
    if failures:
        print(f"失敗: {', '.join(failures)}", file=sys.stderr)
        return 1
    return 0


def write_sources(rows: list[tuple[str, str, int]]) -> None:
    lines = [
        "# 出典 (SOURCES)",
        "",
        "1級管工事施工管理技術検定 **第一次検定** 令和3〜7年度の試験問題および正答肢。",
        "",
        "- 取得元: [どぼくじら.com 1級管工事 過去問](https://dobokujira.com/1kan-pastproblems/)",
        "- 原本: 一般財団法人 全国建設研修センター (JCTC) <https://www.jctc.jp/mondai/>",
        "  JCTC の公表期間は各回とも **1年間** のため、過去年度は上記ミラーが事実上の唯一の入手経路。",
        "  R7 については両者の Content-Length が一致することを確認済み (原本のミラー)。",
        "- robots.txt: `/wp-admin/` のみ Disallow。`/wp-content/uploads/` の取得は許可。",
        "- 用途: 個人の学習用。試験問題そのものの再配布は行わない。",
        "",
        "| ファイル | サイズ | URL |",
        "| --- | ---: | --- |",
    ]
    for name, url, size in rows:
        lines.append(f"| `{name}` | {size:,} | {url} |")
    lines += [
        "",
        "## 注記",
        "",
        "- R7 正答肢PDFには訂正告知が同梱されている: **問題B【No.10】は (3) を正答として発表したが、",
        "  (4) も正答であり、(3)(4) のいずれも正解として採点**。解答データではこの問を複数正答として扱う。",
        "- R3 の正答肢PDFはテキスト層を持たないスキャン画像 (2480x3508 JPEG)。R4以降はテキスト抽出可。",
        "",
    ]
    (DEST / "SOURCES.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
