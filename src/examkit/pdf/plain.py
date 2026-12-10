"""テキスト層が素直な問題PDFから 設問文と選択肢 を取り出す。

`pdf/extract.py` が読む版面（【No.n】＋⑴⑵⑶⑷、壊れフォントとルビつき）と違い、
この版面は「問n」＋「ア イ ウ …」で、フォントの字形も壊れていない。
それでも素直に `page.get_text()` すると落とし穴がいくつかある。

1. **ルビが行構造を壊す**
   ルビが入ると span が1文字ごとに分断されるので、extract.py と同じく
   **ベースラインの y でまとめ直して** 視覚上の行を復元する。
   ただしルビが確認されているのは1箇所（5.0pt の「ぜい」）だけで、
   同じ小サイズでも上付き・下付き（7.0pt の `n` `n ＋ 1` 等）は本文の一部なので、
   ひらがなだけの小さい span だけを捨て、それ以外は残す。

2. **空欄の箱が本文と別のテキストとして版面に置かれる**
   `stack[ a ]` の `a` のような空欄記号が、本文とは別の描画命令（別の span）として
   同じ行に置かれることがある。これも y でまとめ直せば同じ行に収まるので、
   1で行うベースライン揃えがそのまま解決してくれる。

3. **選択肢マーカーが行の先頭セルに来るとは限った位置に無い**
   選択肢が短いと、ア〜エが同じ横並びの行に2つ以上並ぶ（`ア 0.12　イ 0.55`
   のように）。ベースラインだけで行をまとめると、この横並びがまとめて
   1行になってしまうので、行の途中でも «マーカーらしい span» が現れるたびに
   そこで改めて行を割る。実際に選択肢の開始として採用するかどうかは
   `split_questions` が «次に来るべき記号» で決める（本文中の1文字を誤って
   選択肢と扱わないため）。

4. **柱・白紙ページ**
   ページ番号の柱（全角ハイフンマイナス）や〔メモ用紙〕だけの白紙ページは
   設問ではないので落とす。落とした行はどのページの y 範囲にも数えない
   （白紙ページが問題の `pages` に混じらないように）。

5. **全角/半角の混在**
   「問１」「問1」のように年度で表記が揺れるので、見出し判定の前に
   NFKC 正規化しておく（行の連結自体は `extract.py::_join` を再利用する）。

6. **奥付**
   冊子の最終ページは商標・著作権表示だけの奥付で、設問ではない。
   `is_running_head` に判定を足して落とす（詳細はそこのコメント）。

7. **科目Bの「a と b」型の解答群（2列の表）**
   記号｜a列｜b列 の表で、片方の列のセルが短ければマーカーと同じ行に
   そのまま同居し、もう片方が長ければ2行に折り返してマーカー行の上下に
   分かれる（セルが上下中央揃えのため）。前者の「マーカーと同居している方」
   はどちらの列にもなり得るので、行の左端（x0）だけでなく «同じ行の中の
   最後のセルの x0»（`tail_x0`）も持たせておく。マーカーの座標ではなく
   実際にくっついている値の座標で選択肢を並べ直したいときに
   `split_questions` がこれを使う。

字形復元（glyphfix）はこの版面では不要。フォントは壊れていないので使わない。
"""

from __future__ import annotations

import re
import unicodedata

import pymupdf

from .extract import _join

KANA = "アイウエオカキクケコサシスセソタチツテトナニヌネノ"

RUBY_SIZE = 8.0                       # 本文 9.9pt に対してルビはこれ未満
HIRAGANA_ONLY_RE = re.compile(r"^[ぁ-ゟ]+$")
HEAD_RE = re.compile(r"^問\s*(\d{1,2})")


def _rows(page: pymupdf.Page) -> list[tuple[float, list[tuple[float, str]]]]:
    """ページの span をベースラインでまとめ、視覚上の行にする。

    各行は (y, [(x, text), ...])。ルビ（小さくてひらがなだけの span）だけを
    ここで捨てる。上付き・下付きなど本文として必要な小さい span は残す。
    """
    rows: dict[float, list[tuple[float, str]]] = {}
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            for span in line["spans"]:
                text = span["text"]
                if span["size"] < RUBY_SIZE and HIRAGANA_ONLY_RE.match(text.strip()):
                    continue
                key = round(span["origin"][1] / 3.0) * 3.0
                rows.setdefault(key, []).append((span["bbox"][0], text))
    return [(y, sorted(rows[y], key=lambda c: c[0])) for y in sorted(rows)]


# 冊子の最終ページ（奥付）に必ず現れる文言。ページ全体がこの4行だけなので、
# 完全一致ではなく「この部分文字列を含むか」で見分ける
# （年度によって©の年号や「なお，試験問題では，及びを明記していません。」の
# 空欄の中身が変わるため、完全一致では拾い漏れる）。
RUNNING_HEAD_SUBSTRINGS = (
    "商標又は登録商標",       # 商標表示の断り書き
    "独立行政法人情報処理推進機構",  # 発行元（©の版元名）
    "明記していません",       # TM/®の断り書きの結び
)


def is_running_head(text: str) -> bool:
    """柱・ページ番号・白紙ページの見出し・奥付など、設問本文でない行か。"""
    stripped = re.sub(r"\s", "", unicodedata.normalize("NFKC", text))
    if stripped == "":
        return True
    if re.fullmatch(r"-\d{1,3}-", stripped):
        return True
    if stripped == "〔メモ用紙〕":
        return True
    if stripped == "TM®":   # 奥付の商標記号だけの行
        return True
    return any(s in stripped for s in RUNNING_HEAD_SUBSTRINGS)


def _marker_of(cells: list[tuple[float, str]]) -> str | None:
    """行の先頭セルから選択肢マーカーの «候補» を拾う。採用の可否は決めない。"""
    if not cells:
        return None
    head = unicodedata.normalize("NFKC", cells[0][1])
    if not head or head[0] not in KANA:
        return None
    if len(head) == 1 or head[1] in " 　":
        return head[0]
    return None


def _split_by_marker(cells: list[tuple[float, str]]) -> list[list[tuple[float, str]]]:
    """1行分の cells を、選択肢マーカーの«候補»が現れるたびに区切る。

    選択肢の本文が短い問題では、ア〜エが2つ以上同じ横並びの行に置かれる
    （版面の落とし穴3を参照）。マーカーらしい span が現れた位置を新しい
    セグメントの先頭とみなせば、その横並びを choices ごとに割り戻せる。
    """
    segs: list[list[tuple[float, str]]] = []
    cur: list[tuple[float, str]] = []
    for cell in cells:
        if cur and _marker_of([cell]) is not None:
            segs.append(cur)
            cur = []
        cur.append(cell)
    if cur:
        segs.append(cur)
    return segs


def doc_lines(path) -> list[dict]:
    """PDF全体を行の並びにする。

    各要素は {"page", "y", "x0", "tail_x0", "text", "marker", "rest"}。

    x0 はその行の左端（先頭セルの x 座標）。2列の解答群で、マーカーを
    持たない行がどの列（＝どの選択肢）に属するかを座標で見分けるのに使う
    （`split_questions` を参照）。

    tail_x0 はその行の «最後のセル» の x 座標（1セルしか無い行では x0 と同じ）。
    マーカー行自身が「マーカー＋別の列の値」を1セルの中に取り込んでしまう
    ことがあり（版面の落とし穴7）、その場合 rest の中身は実際には別の列の
    ものなので、マーカー自身の位置（x0）ではなく実際にくっついている
    値の位置（tail_x0）で選択肢を並べ直したい。そのための情報を残しておく。
    """
    doc = pymupdf.open(path)
    out: list[dict] = []
    try:
        for pno, page in enumerate(doc):
            for y, cells in _rows(page):
                for seg in _split_by_marker(cells):
                    text = _join([t for _x, t in seg])
                    if not text:
                        continue
                    marker = _marker_of(seg)
                    rest = text[1:].strip() if marker and text[:1] == marker else text
                    if marker is None and is_running_head(text):
                        continue
                    out.append({"page": pno, "y": y, "x0": seg[0][0], "tail_x0": seg[-1][0],
                               "cells": list(seg),
                               "text": text, "marker": marker, "rest": rest})
    finally:
        doc.close()
    return out


RANGE_TILDE = "~〜～"   # 表紙の「問1~問20」は出題範囲の表記であって見出しではない


def _heading(text: str, expected: int) -> int | None:
    """行頭の「問n」を «直前の見出し + 1» との一致で読む。合えば見出しの末尾位置を返す。

    「問53次元グラフィックス…」（本当は問5＋「3次元…」）のように、見出し番号の
    直後に本文の数字が続くと、2桁を貪欲に取る素直な正規表現では番号を読み違える。
    ここでは1桁・2桁の両方の切り方を試し、期待する番号に合う方を採る。

    表紙の「問題番号 問1~問20」も «直前の見出し+1» にちょうど一致してしまう
    （表紙は最初の本物の見出しより前に出てくるので expected はまだ1のまま）。
    これは番号の直後が範囲の波ダッシュで続くことで見分けられる —
    実際の設問の直後がいきなり波ダッシュになることは無い。
    """
    m = HEAD_RE.match(text)
    if not m:
        return None
    digits = m.group(1)
    for cand in ([digits, digits[:1]] if len(digits) == 2 else [digits]):
        if int(cand) != expected:
            continue
        end = m.start(1) + len(cand)
        tail = text[end:].lstrip()[:1]
        if tail and tail in RANGE_TILDE:   # 行末（見出しだけの行）の '' は範囲表記ではない
            continue
        return end
    return None


# 科目Bの「a と b」型の解答群は 記号｜a列｜b列 の表で組まれていて、b列のセルが
# 2行に折り返すと（セルが上下中央揃えのため）その2行がマーカー行の上下に
# 分かれて置かれる。行を上から順に「開いている選択肢に足す」だけでは、
# マーカー行より上に来るb列の1行目が直前の選択肢（や設問文）に吸われてしまうので、
# そういう行だけ座標で本来の選択肢に付け替える。
TABLE_Y_PITCH = 15.0     # 同じ表の行とみなす y の許容差（1行ピッチ未満）
# これ以上マーカー行よりx0が右なら別の列（字下げの折り返しではない）。
# 実測（kihon-joho科目Bの全PDF）では、通常の折り返しの字下げは10pt前後
# なのに対し、表の別列は最も近いものでも22.4pt離れている
# （`2023r05_fe_kamoku_b_qs.pdf` 問5の a 列。他は 110pt・161pt とさらに離れる）。
# 中間の20.0を境にすれば両者を安全に見分けられる。
TABLE_X_COLUMN_GAP = 20.0

# 選択肢が真理値表やタイミングチャートのような図・表で、ア・イ（ウ・エ）が
# 2列×2段のグリッドに横並びに置かれる版面がある（`R08-A-06`・`R06-A-01`）。
# この場合マーカー行そのものは同じベースラインに乗るので、y の差がこの値
# 未満のマーカーを1つの「段」にまとめる。マーカーを持たない後続の行（表の
# 中身）がどの列に属するかを、段の中のマーカーの x0 から決めるための下準備。
MARKER_RANK_Y_TOLERANCE = 3.0
# 段に2つ以上マーカーが並ぶとき、マーカーを持たない行が «自分の入る列» を
# 「行の x0 より右にどこまでのマーカーを同じ列とみなすか」で決める。表の
# 罫線・セルの起点とテキストの起点は数pt前後ずれることがあるため、ぴったり
# 一致は求めずこの余裕を持たせる。
MARKER_RANK_X0_SLACK = 10.0


def _rank_column(rank: list[dict], x: float) -> str:
    """横並びの段で、x にあるセルがどの列（＝どの選択肢）に属するかを返す。

    段のマーカーの x0 が列の左端なので、«x 以下にあるマーカーのうち最も右» が
    そのセルの列になる。どのマーカーよりも左にはみ出しているセル（表の罫線と
    テキストの起点のずれ）は段の先頭の列に寄せる。
    """
    left = [m for m in rank if m["x0"] <= x + MARKER_RANK_X0_SLACK]
    return (max(left, key=lambda m: m["x0"]) if left else rank[0])["letter"]


def split_questions(lines: list[dict]) -> list[dict]:
    """[{"no", "pages", "regions", "stem", "choices"}] を返す。

    choices のキーは記号（"ア" 等）、値は選択肢の本文。
    """
    anchors: list[tuple[int, int, int]] = []   # (行index, 問番号, 見出し末尾位置)
    expected = 1
    for i, row in enumerate(lines):
        end = _heading(row["text"], expected)
        if end is not None:
            anchors.append((i, expected, end))
            expected += 1

    questions = []
    for k, (idx, no, head_end) in enumerate(anchors):
        end = anchors[k + 1][0] if k + 1 < len(anchors) else len(lines)
        body = [dict(r) for r in lines[idx:end]]
        body[0]["text"] = body[0]["text"][head_end:].strip()

        def is_group_label(row: dict) -> bool:
            return re.fullmatch(r"解答群", unicodedata.normalize("NFKC", row["text"]).strip()) is not None

        # パス1: マーカー行（«次に来るべき記号»と一致する行）を確定し、
        # 各選択肢の y と x0（マーカー行の左端）、ページを覚える。
        markers: list[dict] = []   # [{"letter", "index", "y", "x0", "page"}]
        want_count = 0
        for i, row in enumerate(body):
            if is_group_label(row):
                continue
            want = KANA[want_count] if want_count < len(KANA) else None
            if row["marker"] is not None and row["marker"] == want:
                markers.append({"letter": row["marker"], "index": i, "y": row["y"],
                                 "x0": row["x0"], "page": row["page"]})
                want_count += 1
        marker_index = {m["index"] for m in markers}

        # マーカーは現れた順（＝ y がおおむね昇順）に並んでいるので、隣どうし
        # の y の差だけ見れば段は途切れずにまとまる。段が1つしか無い（＝
        # 選択肢が縦に並ぶ普通の版面）ときはここで作る ranks も要素1個の
        # リストがマーカーの数だけ並ぶだけで、下のパス2の分岐は常に
        # 「段のマーカーは1つ」を通るので既存の挙動と変わらない。
        ranks: list[list[dict]] = []
        for m in markers:
            if ranks and abs(m["y"] - ranks[-1][-1]["y"]) < MARKER_RANK_Y_TOLERANCE:
                ranks[-1].append(m)
            else:
                ranks.append([m])
        rank_of_index = {m["index"]: rank for rank in ranks for m in rank}

        def table_owner(row: dict) -> str | None:
            """マーカーを持たない行が、表の別の列として属するマーカー行の記号。

            « 同じページにあり、y がマーカー行の1行ピッチ未満に近い（ただし
            0は除く。同じ行ならそもそも同じ y に丸められてマーカー自身の行に
            入っているはずで、y がぴったり同じなのに別行として出てくるのは、
            英単語の途中で改行がかかりそこがたまたまマーカーらしい1文字に
            見えて `_split_by_marker` に割られた、という事故でしかないため）»
            かつ « x0 がマーカー行より20pt以上右（＝別の列）» を両方満たす
            行だけを対象にする。y の条件だけだとマーカーの直前にある設問文の
            最終行まで巻き込み、x0 の条件だけだと通常の折り返し（字下げ）を
            誤って別の選択肢に付け替えてしまうので、両方要る（ページを
            合わせないと、離れたページの行がy座標の値だけたまたま近いことが
            あり、無関係な行を巻き込む）。該当するマーカー行が複数あれば
            y が最も近いものを選ぶ。
            """
            best_letter, best_dy = None, None
            for m in markers:
                if row["page"] != m["page"]:
                    continue
                dy = abs(row["y"] - m["y"])
                if 0 < dy < TABLE_Y_PITCH and row["x0"] - m["x0"] >= TABLE_X_COLUMN_GAP:
                    if best_dy is None or dy < best_dy:
                        best_letter, best_dy = m["letter"], dy
            return best_letter

        # マーカーを持たない各行について、表の別列として付け替わるかを
        # 先に全部調べておく。1つでも該当すれば、この設問は2列の解答群だと
        # 分かる（そういう行を先読みしないと分からない）。
        owners: dict[int, str] = {}
        for i, row in enumerate(body):
            if i in marker_index or is_group_label(row):
                continue
            owner = table_owner(row)
            if owner is not None:
                owners[i] = owner
        is_table = bool(owners)
        # 実際に座標で付け替わった選択肢だけ、最後に (x0, y) 昇順で
        # 並べ替える。それ以外の（＝2列の解答群と無関係な）選択肢は、
        # 行の出現順のまま連結する —— 真理値表を選択肢ごとに横2つ並べた
        # ような版面では、片方の選択肢の値の行がもう片方の選択肢の
        # マーカーより小さい x0 から始まることがあり、全選択肢を一律に
        # x0 で並べ替えると、そういう普通の（表とは無関係な）選択肢の
        # 行の順序まで壊してしまうため。
        affected: set[str] = set(owners.values())

        # パス2: マーカー行以外の行を割り当てる。表の別列に属す行は座標で、
        # それ以外は今までどおり「開いている選択肢（current）に足す／
        # 無ければ設問文に足す」。
        stem_parts: list[str] = []
        # (x0, y, text) を集めておく。affected な選択肢だけ、最後に
        # (x0, y) 昇順で並べ替えてから連結する（a列→b列の順で読めるように
        # するため。マーカー行の x0 は選択肢内で必ず最小になるので、
        # 通常の折り返しだけの選択肢ではこの並べ替えは行の出現順を変えない）。
        choices: dict[str, list[tuple[float, float, str]]] = {m["letter"]: [] for m in markers}
        current: str | None = None
        current_rank: list[dict] = []
        for i, row in enumerate(body):
            if is_group_label(row):
                continue
            if i in marker_index:
                current = row["marker"]
                current_rank = rank_of_index[i]
                # マーカー行自身が「マーカー＋別の列の値」を1セルに
                # 取り込んでいる（版面の落とし穴7）と、rest の中身は実は
                # 別の列のものなので、マーカー自身の x0 ではなく実際に
                # くっついている値の x0（tail_x0）で並べ替える。
                # 2列の解答群だと確認できた設問（is_table）でだけ行う——
                # そうでない設問では、英数字混じりでセルが割れただけの
                # 普通の1行を誤って並べ替えてしまうため。
                sort_x0 = row["x0"]
                if is_table and row["tail_x0"] - row["x0"] >= TABLE_X_COLUMN_GAP:
                    sort_x0 = row["tail_x0"]
                    affected.add(current)
                choices[current].append((sort_x0, row["y"], row["rest"]))
                continue
            # マーカーを持たない行の割り当ては次の優先順で決める。
            #  1. owners（table_ownerによる、表の別列への付け替え）があればそれ。
            #  2. 段（current_rank）に2つ以上マーカーが並んでいれば、«その行が
            #     入る列» を x0 で決める。真理値表やタイミングチャートのように
            #     選択肢が2列×2段のグリッドで横並びになる版面では、マーカー行
            #     そのものが同じベースラインに乗ってしまうので、«直前に現れた
            #     マーカー»（current）だけで決めると、左列の中身の行がすべて
            #     右側の（後から現れた）マーカーに吸われてしまう
            #     （例：ア・イが横並びの段で、アの中身の行が来た時点では
            #     直前のマーカーはすでにイになっている）。そこで段の中で、
            #     行の x0 以下（x0 + MARKER_RANK_X0_SLACK までは許容）にある
            #     マーカーのうち最も右（x0が最大）のものを«自分の列»とみなす。
            #     どのマーカーの x0 も行の x0 より右（行がその段のどの
            #     マーカーより左にはみ出している）なら該当が無いので、
            #     段の先頭マーカーにフォールバックする。
            #  3. 段のマーカーが1つだけなら、これまでどおり current
            #     （直前に現れたマーカー）に足す。
            owner = owners.get(i)
            if owner is None and len(current_rank) >= 2:
                # 横並びの段では、1つの視覚行に «両方の列» のセルが載っている。
                # 行ごとにまとめて1つの選択肢へ入れると片方の列が丸ごと消えるので、
                # セル単位で列に振り分ける。
                for cx, ctext in row["cells"]:
                    letter = _rank_column(current_rank, cx)
                    choices[letter].append((cx, row["y"], ctext))
                continue
            if owner is None:
                owner = current
            if owner is not None:
                choices[owner].append((row["x0"], row["y"], row["text"]))
            else:
                stem_parts.append(row["text"])

        # ページごとの y 範囲。render がPDFの該当箇所を切り出すのに使う。
        spans: dict[int, list[float]] = {}
        for r in body:
            lo_hi = spans.setdefault(r["page"], [r["y"], r["y"]])
            lo_hi[0] = min(lo_hi[0], r["y"])
            lo_hi[1] = max(lo_hi[1], r["y"])

        questions.append({
            "no": no,
            "pages": sorted(spans),
            "regions": [{"page": p, "y0": v[0], "y1": v[1]} for p, v in sorted(spans.items())],
            "stem": _join(stem_parts),
            "choices": {k2: _join([t for _x0, _y, t in (sorted(v) if k2 in affected else v)])
                        for k2, v in choices.items()},
        })
    return questions
