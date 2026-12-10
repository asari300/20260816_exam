"""`examkit` のコマンドライン。

    uv run examkit build                 生成物を作り直して検証まで走らせる
    uv run examkit build --extract       PDF取得と抽出からやり直す（時間がかかる）
    uv run examkit theory --exam <slug>  1手順だけ走らせる
    uv run examkit exams                 扱っている試験の一覧

`--exam` を省略すると `exams/` にあるすべての試験が対象になる。
"""

from __future__ import annotations

import argparse
import sys
import time

from . import site
from .config import add_exam_arg, list_slugs, load_exam, repo_root, selected_exams
from .steps import (cards, explanations, extract_answers, extract_questions,
                    fetch, render, resolve, theory, validate)

# 名前 -> (関数, 説明, 抽出フェーズか)
STEPS: dict[str, tuple] = {
    "fetch":             (fetch.main, "手順1: 過去問PDFの取得", True),
    "extract-answers":   (extract_answers.main, "正答肢と出題構成の抽出", True),
    "extract-questions": (extract_questions.main, "問題文の抽出と正典の生成", True),
    "render":            (render.main, "問題画像の切り出し", True),
    "theory":            (theory.main, "手順2: 理論書（md → html）", False),
    "explanations":      (explanations.main, "手順5: 1問1ページの解説", False),
    "cards":             (cards.main, "手順3: Ankiカード（TSV + apkg）", False),
    "validate":          (validate.main, "手順4a: 機械検証", False),
    "resolve":           (resolve.main, "手順4b: 再解答の突合", False),
}


# 過去問（正典）が前提の手順。kind: syllabus の試験では走らせない。
NEEDS_QUESTIONS = {"extract-answers", "extract-questions", "render", "explanations"}


def run_step(name: str, exams, **kwargs) -> list[str]:
    """1手順を対象の試験すべてに対して走らせ、失敗した試験名を返す。"""
    fn, label, _ = STEPS[name]
    failed = []
    for exam in exams:
        print(f"\n▶ {label}  [{name}] {exam.slug}")
        if name in NEEDS_QUESTIONS and not exam.has_questions:
            print("  スキップ（過去問を持たない試験: kind: syllabus）")
            continue
        t = time.time()
        code = fn(exam, **kwargs)
        print(f"  ({time.time() - t:.1f}s)" + ("" if code == 0 else f"  ← 失敗 (exit {code})"))
        if code != 0:
            failed.append(f"{exam.slug}: {label}")
    return failed


def cmd_build(args) -> int:
    exams = selected_exams(args)
    failed: list[str] = []
    for name, (_fn, label, is_extract) in STEPS.items():
        if is_extract and not args.extract:
            print(f"— スキップ  {label}（--extract で実行）")
            continue
        kwargs = {"pack": False} if name == "resolve" else {}
        failed += run_step(name, exams, **kwargs)

    index = site.write_repo_index(repo_root(), [load_exam(s) for s in list_slugs()])
    print(f"\n試験一覧 -> {index.relative_to(repo_root())}")

    print("\n" + "=" * 60)
    if failed:
        print("失敗:", " / ".join(failed))
        return 1
    print("すべて成功。HTMLは site/、デッキは dist/、レポートは reports/ 。")
    return 0


def cmd_step(args) -> int:
    exams = selected_exams(args)
    kwargs = {}
    if args.command == "resolve":
        kwargs["pack"] = args.pack
    if args.command == "extract-answers" and args.render is not None:
        kwargs["render"] = args.render
    return 1 if run_step(args.command, exams, **kwargs) else 0


def cmd_exams(_args) -> int:
    slugs = list_slugs()
    if not slugs:
        print("exams/ に試験がない。")
        return 1
    for slug in slugs:
        e = load_exam(slug)
        print(f"  {slug:24s} {e.title}  ({e.catalog_label}{f"・{e.questions_total}問" if e.has_questions else ""})")
    return 0


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="examkit", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)

    p = sub.add_parser("build", help="生成と検証を通しで走らせる")
    p.add_argument("--extract", action="store_true",
                   help="PDFの再取得と再抽出も行う（時間がかかる）")
    add_exam_arg(p)
    p.set_defaults(func=cmd_build)

    for name, (_fn, label, _x) in STEPS.items():
        p = sub.add_parser(name, help=label)
        add_exam_arg(p)
        if name == "resolve":
            p.add_argument("--pack", action="store_true",
                           help="解答を伏せた再解答パックを出力する")
        if name == "extract-answers":
            p.add_argument("--render", nargs="*", default=None,
                           help="スキャン年度のページ画像を書き出す（目視転記用）")
        p.set_defaults(func=cmd_step)

    p = sub.add_parser("exams", help="扱っている試験の一覧")
    p.set_defaults(func=cmd_exams)
    return ap


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
