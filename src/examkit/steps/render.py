"""各問題の該当箇所を PDF から画像として切り出す。

解説ページには本文（抽出テキスト）と一緒にこの画像を載せる。理由は3つ。

1. 図表を含む問題は本文だけでは意味が通らない。
2. ルビ・上付き・分数など、テキスト抽出では落ちる情報が原本には残っている。
3. 字形復元をすり抜けた文字が残る問題でも、画像なら正しく読める。

切り出し方は exam.yaml の `format.questions` で選ぶ。**試験名では分岐しない。**

    text   問題の y 範囲が正典の `regions` にあるので、その範囲だけを切り出す
    image  PDF自体がスキャン画像で、設問文もページの区切りも持っていない。
           正典の `pages` に挙がったページを «1ページ1枚» で書き出す。
           目次でまとめられている問題どうしは同じページを共有するので、
           ファイル名をページ単位にして重複して書き出さないようにする。
"""

from __future__ import annotations

import json
from collections import defaultdict

import pymupdf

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


PAGE_DPI = 110         # スキャン原本がこの程度の解像度しか持たない
# 原本が白黒のスキャンなのでグレースケールで書き出す。RGBの半分の大きさで劣化しない。


def render_pages(exam, out) -> tuple[int, set[str]]:
    """`pages` に挙がったページを1ページ1枚で書き出す（image 形式）。"""
    written = 0
    produced: set[str] = set()

    for path in sorted(exam.questions_dir.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        docs: dict[str, pymupdf.Document] = {}
        for q in data["questions"]:
            doc = docs.get(q["source_pdf"]) or docs.setdefault(
                q["source_pdf"], pymupdf.open(exam.pdf_dir / q["source_pdf"]))
            files = []
            for pno in q["pages"]:
                # 名前をページ単位にする。同じ目次項目の問題どうしで共有される。
                name = f'{q["year"]}-{q["section"]}-p{pno:02d}.png'
                files.append(name)
                if name in produced:
                    continue
                dpi = PAGE_DPI
                for _ in range(3):
                    png = doc[pno].get_pixmap(
                        dpi=dpi, colorspace=pymupdf.csGRAY).tobytes("png")
                    if len(png) <= MAX_BYTES or dpi <= 70:
                        break
                    dpi = int(dpi * 0.8)
                (out / name).write_bytes(png)
                produced.add(name)
                written += 1
            q["images"] = files
        for d in docs.values():
            d.close()
        path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        pages = len({f for q in data["questions"] for f in q["images"]})
        print(f'  {data["year"]}: {len(data["questions"])}問 -> ページ画像 {pages}枚')
    return written, produced


def main(exam) -> int:
    out = exam.figs_dir
    out.mkdir(parents=True, exist_ok=True)
    written = 0
    produced: set[str] = set()

    if exam.questions_mode == "image":
        written, produced = render_pages(exam, out)
        return finish(exam, out, written, produced)

    for path in sorted(exam.questions_dir.glob("*.json")):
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
                pdf_name, pymupdf.open(exam.pdf_dir / pdf_name))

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

                # image_id: 小問 (a)(b) は問の範囲を共有するので、画像は問単位で1組だけ作る
                base = q.get("image_id", q["id"])
                name = f"{base}{'' if len(q['regions']) == 1 else f'-{i+1}'}.png"
                if name in produced:
                    files.append(name)
                    continue
                dpi = DPI
                for _ in range(3):
                    pix = crop(page, r["y0"], max(y1, r["y0"] + 24), dpi)
                    data_png = pix.tobytes("png")
                    if len(data_png) <= MAX_BYTES or dpi <= 80:
                        break
                    dpi = int(dpi * 0.8)
                (out / name).write_bytes(data_png)
                files.append(name)
                produced.add(name)
                written += 1

            q["images"] = files

        for d in docs.values():
            d.close()
        path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"  {data['year']}: {len(qs)}問 -> 画像 {sum(len(q['images']) for q in qs)}枚")

    return finish(exam, out, written, produced)


def finish(exam, out, written: int, produced: set[str]) -> int:
    # 前の抽出で作られて今は参照されていない画像を落とす。
    # site/ はコミットする生成物なので、放っておくと孤児が溜まり続ける
    # （問題が2ページにまたがるかどうかが変わると -1/-2 の名前が消える）。
    stale = sorted(p for p in out.glob("*.png") if p.name not in produced)
    for p in stale:
        p.unlink()
    if stale:
        print(f"  参照されなくなった画像 {len(stale)} 枚を削除")

    size = sum(f.stat().st_size for f in out.glob("*.png"))
    print(f"  画像 {written} 枚 / {size / 1024 / 1024:.1f} MB -> {exam.rel(out)}")
    return 0
