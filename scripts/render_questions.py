#!/usr/bin/env python3
"""各問題の該当箇所を PDF から画像として切り出す。

解説ページには本文（抽出テキスト）と一緒にこの画像を載せる。理由は3つ。

1. 図表を含む問題が51問あり、本文だけでは意味が通らない。
2. ルビ・上付き・分数など、テキスト抽出では落ちる情報が原本には残っている。
3. 字形復元をすり抜けた文字が残る問題（4問）でも、画像なら正しく読める。

問題の y 範囲は doc/data/exams/*.json の `regions` にある（抽出時に記録済み）。
次の問題の開始位置まで、または本文の下端までを切り出す。
"""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parent.parent
PDF_DIR = ROOT / "doc" / "pdf" / "pipes"
EXAMS = ROOT / "doc" / "data" / "exams"
OUT = ROOT / "doc" / "html" / "assets" / "figs"

DPI = 140
MARGIN_TOP = 14.0      # 見出し【No.n】の上の余白
MARGIN_BOTTOM = 12.0
SIDE = 34.0            # 左右の余白
MAX_BYTES = 220_000    # これを超えたら解像度を落として再出力


def crop(page: pymupdf.Page, y0: float, y1: float, dpi: int) -> pymupdf.Pixmap:
    rect = pymupdf.Rect(
        max(page.rect.x0, SIDE - 12),
        max(page.rect.y0, y0 - MARGIN_TOP),
        min(page.rect.x1, page.rect.x1 - SIDE + 46),
        min(page.rect.y1, y1 + MARGIN_BOTTOM),
    )
    return page.get_pixmap(clip=rect, dpi=dpi)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    written = 0

    for path in sorted(EXAMS.glob("R*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        qs = data["questions"]

        # 同じPDFの同じページ内で「次の問題の開始 y」を求めるための索引
        starts: dict[tuple[str, int], list[float]] = defaultdict(list)
        for q in qs:
            for r in q.get("regions", []):
                starts[(q["source_pdf"], r["page"])].append(r["y0"])
        for key in starts:
            starts[key].sort()

        docs: dict[str, pymupdf.Document] = {}
        for q in qs:
            pdf_name = q["source_pdf"]
            doc = docs.get(pdf_name) or docs.setdefault(
                pdf_name, pymupdf.open(PDF_DIR / pdf_name))

            files = []
            for i, r in enumerate(q.get("regions", [])):
                page = doc[r["page"]]
                # 最終行の少し下で切る。ただし同じページに次の問題があるなら
                # その見出しの手前で必ず止める（隣の問題が写り込まないように）。
                y1 = r["y1"] + MARGIN_BOTTOM + 10
                later = [s for s in starts[(pdf_name, r["page"])] if s > r["y1"] + 1]
                if later:
                    y1 = min(y1, later[0] - MARGIN_TOP - 2)
                y1 = min(y1, page.rect.y1 - 20)

                name = f"{q['id']}{'' if len(q['regions']) == 1 else f'-{i+1}'}.png"
                dpi = DPI
                for _ in range(3):
                    pix = crop(page, r["y0"], max(y1, r["y0"] + 24), dpi)
                    data_png = pix.tobytes("png")
                    if len(data_png) <= MAX_BYTES or dpi <= 80:
                        break
                    dpi = int(dpi * 0.8)
                (OUT / name).write_bytes(data_png)
                files.append(name)
                written += 1

            q["images"] = files

        for d in docs.values():
            d.close()
        path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"  {data['year']}: {len(qs)}問 -> 画像 {sum(len(q['images']) for q in qs)}枚")

    size = sum(f.stat().st_size for f in OUT.glob("*.png"))
    print(f"\n画像 {written} 枚 / {size/1024/1024:.1f} MB -> {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
