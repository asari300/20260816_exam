#!/usr/bin/env python3
"""すべてを順に再生成して検証する。

    uv run scripts/build_all.py

`doc/data/` は «手で直した内容を含む正典» なので、この
コマンドでは作り直さない（PDFの再取得と抽出は --extract を付けたときだけ）。
検証で ERROR が出たら終了コード1で止まる。
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# (スクリプト, 引数, 説明, 抽出フェーズか)
STEPS = [
    ("fetch_pdfs.py", [], "手順1: 過去問PDFの取得", True),
    ("extract_answers.py", [], "正答肢と出題構成の抽出", True),
    ("extract_questions.py", [], "問題文の抽出と正典の生成", True),
    ("render_questions.py", [], "問題画像の切り出し", True),
    ("build_theory.py", [], "手順2: 理論書（md → html）", False),
    ("build_explanations.py", [], "手順5: 解説365ページ", False),
    ("build_cards.py", [], "手順3: Ankiカード（TSV + apkg）", False),
    ("validate_cards.py", [], "手順4a: 機械検証", False),
    ("resolve_check.py", ["--report"], "手順4b: 再解答の突合", False),
]


def run(script: str, args: list[str]) -> int:
    return subprocess.run([sys.executable, str(ROOT / "scripts" / script), *args],
                          cwd=ROOT).returncode


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--extract", action="store_true",
                    help="PDFの再取得と再抽出も行う（時間がかかる）")
    a = ap.parse_args()

    failed = []
    for script, args, label, is_extract in STEPS:
        if is_extract and not a.extract:
            print(f"— スキップ  {label}（--extract で実行）")
            continue
        print(f"\n▶ {label}  [{script}]")
        t = time.time()
        code = run(script, args)
        print(f"  ({time.time() - t:.1f}s)" + ("" if code == 0 else f"  ← 失敗 (exit {code})"))
        if code != 0:
            failed.append(label)

    print("\n" + "=" * 60)
    if failed:
        print("失敗:", " / ".join(failed))
        return 1
    print("すべて成功。成果物は doc/ 、レポートは reports/ 。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
