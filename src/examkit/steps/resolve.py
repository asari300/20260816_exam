"""手順4(b) 再解答検証。「解答を伏せた状態」で解き直し、正典と突合する。

    --pack   解答を伏せた再解答パックを .cache/<slug>/resolve/ に出力する
    （なし）  verify/ の再解答結果と突合してレポートを出す

**パックには正答も解説も入れない。** これがこの検証の要で、
「答えを見ながら確認する」形になっては意味がない。

対象は exam.yaml の `format.unit` で決まる。**試験名では分岐しない。**

  question  自作したカードを解き直す。
            択一・択二（mcq_cards.yaml / mcq2_cards.yaml）は選択肢の番号で突合し、
            択二は «2つとも当てて初めて正解» なので部分一致は不一致とする。
            穴埋め（cloze_cards.yaml）は空欄ごとに文字列で突合する。
            どちらも作らない試験では対象が無いので素通りする。

  blank     過去問そのものを空欄単位で解き直し、公式の標準解答と突合する。
            公式が «どちらでも可» とした空欄（解答が「ア、カ」のように並ぶ）と、
            «順序は不問» と注記された空欄の組は、それに従って正誤を判定する。
            設問文がPDFから取れない試験では、解説を書く根拠が
            «自分でページ画像を読んで解いたこと» しかない。
            そこで再解答を verify/blank_answers.yaml に残し、
            公式正答と機械的に突合して «書いた解説が正典と矛盾していないか» を担保する。
            一致率は問題数ではなく **配点** で見る（空欄ごとに配点が違うため）。
            食い違いは、verify/blank_answers.yaml の `adjudicated:`
            （{問題ID: {"空欄番号": {answer: 公式正答, reason: 理由}}}）で一件ずつ閉じられる。
            answer が今の公式正答と違えば失効して不一致のまま残り、理由が空ならエラー。
            閉じた空欄は一致に数えず «裁定済み» として理由ごとレポートに載せ、
            未解決が無ければ exit 0 になる（解き手の答えそのものは書き換えない）。
"""

from __future__ import annotations

import re

import yaml

from .. import cloze


def load_cards(exam) -> list[dict]:
    """択一・択二の両方を、選ぶ数（npick）付きで返す。"""
    out = []
    for name, npick in (("mcq_cards.yaml", 1), ("mcq2_cards.yaml", 2)):
        path = exam.cards_dir / name
        if not path.exists():
            continue
        for c in (yaml.safe_load(path.read_text(encoding="utf-8")) or {}).get("cards") or []:
            out.append({**c, "npick": npick})
    return out


def make_pack(exam) -> int:
    out_dir = exam.cache_dir / "resolve"
    out_dir.mkdir(parents=True, exist_ok=True)
    cards = load_cards(exam)
    n1 = sum(1 for c in cards if c["npick"] == 1)
    lines = ["# 再解答パック（正答・解説は伏せてある）", "",
             f"対象: {exam.title}", "",
             f"全 {len(cards)} 問（四肢択一 {n1} 問 / 四肢択二 {len(cards) - n1} 問）。",
             "各問の設問文に従い、指定された数だけ選べ。", ""]
    for c in cards:
        pick = "二つ選べ" if c["npick"] == 2 else "一つ選べ"
        lines.append(f"## {c['id']}　［{c['field']}］（{pick}）")
        lines.append(c["question"].replace(cloze.SELECT_BLANK, "［____］"))
        for i, t in enumerate(c["choices"], 1):
            lines.append(f"  ({i}) {t}")
        lines.append("")
    path = out_dir / "mcq_pack.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    print(f"  {len(cards)} 問 -> {exam.rel(path)}")
    return 0


def ruled(judged: dict, cid: str, stored: list) -> str | None:
    """裁定で閉じられるならその理由。原稿の答えが変わっていたら失効、理由が空でも無効。"""
    j = (judged or {}).get(cid) or {}
    ans = j.get("answer")
    ans = ans if isinstance(ans, list) else [ans]
    reason = str(j.get("reason") or "").strip()
    return reason if reason and sorted(ans) == sorted(stored) else None


def report(exam) -> tuple[list[str], int]:
    """択一・択二の突合。レポートの行と «落とすべきか» を返す。

    書き出しを呼び出し側に任せているのは、穴埋めの節と1つのレポートに
    まとめるため。カードの種類ごとに別ファイルを出すと、
    「この試験の再解答はどうなっているのか」を1か所で読めなくなる。
    """
    cards = {c["id"]: c for c in load_cards(exam)}
    src = exam.verify_dir / "mcq_answers.yaml"
    if not src.exists():
        print(f"  {exam.rel(src)} が無い。--pack で作った問題を解いて置くこと。")
        return ([f"{exam.rel(src)} が無い（--pack で作った問題を解いて置くこと）。"], 1)
    data = yaml.safe_load(src.read_text(encoding="utf-8")) or {}
    got = data.get("answers") or {}
    judged = data.get("adjudicated") or {}

    rows, closed, agree, miss = [], [], 0, []
    per = {1: [0, 0], 2: [0, 0]}          # npick -> [一致, 対象]
    for cid, c in cards.items():
        stored = c["answer"] if isinstance(c["answer"], list) else [c["answer"]]
        if cid not in got:
            miss.append(cid)
            continue
        re_ans = got[cid]
        re_list = re_ans if isinstance(re_ans, list) else [re_ans]
        # 択二は2つとも一致して初めて正解。部分点はない。
        ok = sorted(re_list) == sorted(stored)
        agree += ok
        per[c["npick"]][0] += ok
        per[c["npick"]][1] += 1
        if not ok:
            why = ruled(judged, cid, stored)
            if why:
                closed.append((cid, stored, re_list, why))
            else:
                rows.append((cid, c["field"], stored, re_list))

    n = len(cards) - len(miss)
    rate = agree / n * 100 if n else 0.0
    lines = ["# 再解答検証レポート（手順4-b）", "",
             f"- 対象: {exam.title}",
             f"- 対象 {len(cards)} 問 / 再解答済 {n} 問",
             f"- **一致 {agree} 問（{rate:.1f}%）／不一致 {len(rows)} 問**",
             f"- 内訳: 四肢択一 {per[1][0]}/{per[1][1]}／"
             f"四肢択二 {per[2][0]}/{per[2][1]}", ""]
    if miss:
        lines += [f"- 未解答 {len(miss)} 問: {', '.join(miss[:10])}", ""]
    if closed:
        lines += [f"## 裁定済み（{len(closed)} 問）", "",
                  "| ID | 原稿の正答 | 再解答 | 理由 |", "| --- | --- | --- | --- |"]
        lines += [f"| {c} | {s} | {r} | {w} |" for c, s, r, w in closed] + [""]
    if rows:
        lines += ["## 不一致一覧（要対応）", "",
                  "| ID | 分野 | 原稿の正答 | 再解答 |", "| --- | --- | --- | --- |"]
        lines += [f"| {c} | {f} | {s} | {r} |" for c, f, s, r in rows]
    else:
        lines.append("不一致なし。作成した問題と再解答が全問で一致した。")

    print(f"  一致 {agree}/{n}（{rate:.1f}%）／裁定済み {len(closed)}／不一致 {len(rows)}／未解答 {len(miss)}")
    for c, f, s, r in rows[:15]:
        print(f"    ! {c} [{f}] 原稿={s} 再解答={r}")
    return (lines, 1 if rows or miss else 0)


# --------------------------------------------------------------------------- cloze
# 穴埋めカード。択一が «与えられた4つから選ぶ» のに対して、こちらは
# «白紙から思い出して書く»。だから突合も選択肢の番号ではなく文字列で行う。
# 吸収するのは表記の揺れ（全角半角・空白）だけで、それ以外の違いは不一致にする
# —— «だいたい合っている» を通し始めると、この検証は何も担保しなくなる。

def load_cloze(exam) -> list[dict]:
    path = exam.cards_dir / "cloze_cards.yaml"
    if not path.exists():
        return []
    return (yaml.safe_load(path.read_text(encoding="utf-8")) or {}).get("cards") or []


def make_pack_cloze(exam) -> int:
    """解答を伏せた穴埋めの再解答パック。

    カードでは箱の幅を答えに合わせてあるが、パックでは幅を見せない
    （幅が «何文字か» の手がかりになると、伏せて解き直す意味が薄れる）。
    """
    out_dir = exam.cache_dir / "resolve"
    out_dir.mkdir(parents=True, exist_ok=True)
    cards = load_cloze(exam)
    total = sum(len(cloze.answers(c["text"])) for c in cards)
    lines = ["# 再解答パック・穴埋め（答えは伏せてある）", "",
             f"対象: {exam.title}", "",
             f"全 {len(cards)} 問 / 空欄 {total} か所。",
             "各問の ［1：____］ ［2：____］ に入る語句を、番号の順に答えよ。", ""]
    for c in cards:
        n = len(cloze.answers(c["text"]))
        lines.append(f"## {c['id']}\u3000［{c['field']}］（空欄 {n} か所）")
        lines.append(" ".join(cloze.masked(c["text"]).split()))
        lines.append("")
    path = out_dir / "cloze_pack.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    print(f"  穴埋め {len(cards)} 問 / 空欄 {total} か所 -> {exam.rel(path)}")
    return 0


def report_cloze(exam) -> tuple[list[str], int]:
    """穴埋めの突合。レポートの節と «落とすべきか» を返す。"""
    cards = {c["id"]: c for c in load_cloze(exam)}
    src = exam.verify_dir / "cloze_answers.yaml"
    head = ["", "## 穴埋め", ""]
    if not src.exists():
        print(f"  {exam.rel(src)} が無い。--pack で作った穴埋めを解いて置くこと。")
        return (head + [f"`{exam.rel(src)}` が無い（--pack で作った穴埋めを解いて置くこと）。"], 1)
    data = yaml.safe_load(src.read_text(encoding="utf-8")) or {}
    got = data.get("answers") or {}
    # 再解答の側が誤っていた空欄。«なぜ原稿の方が正しいのか» を書いて閉じる。
    # 自由記述の突合では、解き手の言い回しが揺れて «中身は分かっているのに
    # 文字列が一致しない» ことが必ず残る。そこを黙って通すと検証が形骸化し、
    # 逆に完全一致を求め続けると «解き手の癖に合わせて設問を書き換える» ことになる。
    # だから «一件ずつ理由を書いて閉じる» 形にして、レポートに残す。
    judged = data.get("adjudicated") or {}

    rows: list[tuple] = []
    notes: list[tuple] = []
    agree = total = 0
    miss: list[str] = []
    for cid, c in cards.items():
        ok_forms = cloze.accepted(c["text"])
        mine = got.get(cid)
        if mine is None:
            miss.append(cid)
            continue
        mine = mine if isinstance(mine, list) else [mine]
        if len(mine) != len(ok_forms):
            rows.append((cid, c["field"], "空欄数", f"{len(ok_forms)} か所", f"{len(mine)} 件"))
            continue
        for i, (forms, b) in enumerate(zip(ok_forms, mine), 1):
            total += 1
            # 原稿が «認める書き方» として宣言したもののどれかに当たれば一致。
            # 宣言していない書き方は不一致にする（そこを緩めると検証が成立しない）。
            if cloze.normalize(b) in {cloze.normalize(f) for f in forms}:
                agree += 1
            else:
                j = (judged.get(cid) or {}).get(i)
                # 裁定は «どの正式名に対して下したか» を持つ。原稿の答えが変われば失効する。
                # 旧形式（理由だけの文字列）は閉じない。
                if isinstance(j, dict) and j.get("reason") and \
                        cloze.normalize(str(j.get("answer", ""))) == cloze.normalize(forms[0]):
                    notes.append((cid, c["field"], f"空欄{i}", forms[0], str(b), str(j["reason"])))
                else:
                    stale = " ⚠裁定が古い" if j else ""
                    rows.append((cid, c["field"], f"空欄{i}", "／".join(forms), str(b) + stale))

    unknown = [k for k in got if k not in cards]
    rate = agree / total * 100 if total else 0.0
    lines = head + [
        f"- 対象 {len(cards)} 問 / 再解答済 {len(cards) - len(miss)} 問",
        f"- **一致 {agree}/{total} か所（{rate:.1f}%）／未解決の不一致 {len(rows)} か所"
        f"／裁定済み {len(notes)} か所**", ""]
    if miss:
        lines += [f"- 未解答 {len(miss)} 問: {', '.join(sorted(miss)[:10])}", ""]
    if unknown:
        lines += [f"- ⚠ 原稿に無いカードIDの再解答 {len(unknown)} 件: "
                  f"{', '.join(sorted(unknown)[:10])}", ""]
    if rows:
        lines += ["### 不一致一覧（要対応）", "",
                  "| ID | 分野 | 箇所 | 原稿の答え | 再解答 |",
                  "| --- | --- | --- | --- | --- |"]
        lines += [f"| {a} | {b} | {c2} | {d} | {e} |" for a, b, c2, d, e in rows]
    else:
        lines.append("未解決の不一致なし。")
    if notes:
        lines += ["", "### 裁定済み（再解答の側が誤っていた空欄）", "",
                  "| ID | 分野 | 箇所 | 原稿の答え | 再解答 | 裁定の理由 |",
                  "| --- | --- | --- | --- | --- | --- |"]
        lines += [f"| {a} | {b} | {c2} | {d} | {e} | {w} |" for a, b, c2, d, e, w in notes]

    print(f"  穴埋め 一致 {agree}/{total} か所（{rate:.1f}%）／未解決 {len(rows)}／"
          f"裁定済み {len(notes)}／未解答 {len(miss)} 問")
    for a, b, c2, d, e in rows[:15]:
        print(f"    ! {a} [{b}] {c2} 原稿={d} 再解答={e}")
    return (lines, 1 if rows or miss or unknown else 0)


# --------------------------------------------------------------------------- blank
# 空欄ごとに配点がある試験。過去問そのものを解き直して公式正答と突合する。

def canon_questions(exam) -> list[dict]:
    import json
    out = []
    for path in sorted(exam.questions_dir.glob("*.json")):
        out += json.loads(path.read_text(encoding="utf-8"))["questions"]
    return out


def make_pack_blanks(exam) -> int:
    """解答を伏せた再解答パック。設問はページ画像でしか読めないのでその場所を示す。"""
    out_dir = exam.cache_dir / "resolve"
    out_dir.mkdir(parents=True, exist_ok=True)
    qs = canon_questions(exam)
    figs = exam.figs_dir

    lines = ["# 再解答パック（正答・配点の内訳は伏せてある）", "",
             f"対象: {exam.title}", "",
             f"全 {len(qs)} 問 / 空欄 {sum(q['n_blanks'] for q in qs)} か所。", "",
             "設問文はPDFから取り出せない。下に挙げたページ画像を読んで解くこと。",
             "解答は `verify/blank_answers.yaml` に "
             "`answers: {問題ID: {空欄番号: 解答}}` の形で書く。", ""]
    for q in qs:
        lines.append(f"## {q['id']}　［{q['field']}］{q['mode']}・{q['points']}点")
        lines.append(f"- ページ画像: " + ", ".join(
            f"`{exam.rel(figs / name)}`" for name in q.get("images") or []))
        lines.append(f"- 空欄: " + ", ".join(b["no"] for b in q["blanks"]))
        lines.append("")
    path = out_dir / "blank_pack.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    print(f"  {len(qs)} 問 -> {exam.rel(path)}")
    return 0


ORDER_FREE = re.compile(r"([0-9,\s]+)\s*の順序は不問")


def accepted_set(answer: str) -> set[str]:
    """公式正答。「ア、カ」のように並ぶときは «どちらでも可» の意味。"""
    return {a.strip() for a in answer.split("、") if a.strip()}


def order_free_groups(blanks: list[dict]) -> list[set[str]]:
    """備考「1,2の順序は不問」から、入れ替えを認める空欄番号の組を作る。"""
    groups: list[set[str]] = []
    for b in blanks:
        m = ORDER_FREE.search(b.get("remark") or "")
        if not m:
            continue
        nos = {n.strip() for n in m.group(1).split(",") if n.strip()}
        if nos and nos not in groups:
            groups.append(nos)
    return groups


def judge(blanks: list[dict], mine: dict) -> dict[str, bool]:
    """空欄番号 -> 正解か。複数正答と順序不問を織り込む。"""
    got = {}
    for b in blanks:
        answer = mine.get(b["no"], mine.get(int(b["no"]) if b["no"].isdigit() else b["no"]))
        got[b["no"]] = None if answer is None else str(answer).strip()

    ok = {no: (v is not None and v in accepted_set(
               next(b["answer"] for b in blanks if b["no"] == no)))
          for no, v in got.items() if v is not None}

    # 順序不問の組は、組全体として集合が一致していれば全問正解とする
    for group in order_free_groups(blanks):
        if not group <= set(got) or any(got.get(n) is None for n in group):
            continue
        official = {b["answer"] for b in blanks if b["no"] in group}
        if {got[n] for n in group} == official:
            for n in group:
                ok[n] = True
    return ok


def blank_ruling(judged: dict, qid: str, no: str, official: str) -> tuple[str, bool] | None:
    """空欄の裁定。無ければ None、あれば (理由, answer が今の公式正答と同じか)。
    同じでなければ失効。理由が空のときの扱い（エラー）は呼び出し側。"""
    j = ((judged or {}).get(qid) or {}).get(no)
    if not isinstance(j, dict):
        return None
    return str(j.get("reason") or "").strip(), str(j.get("answer", "")).strip() == official


def report_blanks(exam) -> tuple[list[str] | None, int]:
    qs = {q["id"]: q for q in canon_questions(exam)}
    src = exam.verify_dir / "blank_answers.yaml"
    if not src.exists():
        print(f"  {exam.rel(src)} が無い。--pack で作ったパックを解いて置くこと。")
        return None, 1
    data = yaml.safe_load(src.read_text(encoding="utf-8")) or {}
    got = data.get("answers") or {}
    judged = {str(q): {str(n): j for n, j in (v or {}).items()}
              for q, v in (data.get("adjudicated") or {}).items()}

    unknown = [qid for qid in got if qid not in qs]
    rows: list[tuple] = []
    closed: list[tuple] = []
    no_reason: list[str] = []
    agree_pts = total_pts = 0
    agree_n = total_n = 0
    done_q: list[str] = []

    for qid, mine in got.items():
        q = qs.get(qid)
        if q is None:
            continue
        done_q.append(qid)
        ok = judge(q["blanks"], mine)
        for b in q["blanks"]:
            if b["no"] not in ok:
                continue
            answer = mine.get(b["no"], mine.get(int(b["no"]) if b["no"].isdigit() else b["no"]))
            total_n += 1
            total_pts += b["points"] or 0
            if ok[b["no"]]:
                agree_n += 1
                agree_pts += b["points"] or 0
            else:
                mine_ans = str(answer).strip()
                r = blank_ruling(judged, qid, b["no"], b["answer"])
                if r and r[1] and r[0]:
                    closed.append((qid, b["no"], b["points"], b["answer"], mine_ans, r[0]))
                    continue
                if r and r[1]:
                    no_reason.append(f"{qid} 空欄{b['no']}")
                rows.append((qid, b["no"], b["points"], b["answer"],
                             mine_ans + (" ⚠裁定が古い" if r and not r[1] else "")))

    rate_n = agree_n / total_n * 100 if total_n else 0.0
    rate_p = agree_pts / total_pts * 100 if total_pts else 0.0
    lines = ["# 再解答検証レポート（手順4-b）", "",
             f"- 対象: {exam.title}",
             f"- 正典 {len(qs)} 問 / 再解答した問題 {len(done_q)} 問",
             f"- 空欄 **一致 {agree_n}/{total_n}（{rate_n:.1f}%）**",
             f"- 配点 **一致 {agree_pts}/{total_pts} 点（{rate_p:.1f}%）**", ""]
    if closed:
        lines += [f"- 裁定済み **{len(closed)} か所（{sum(c[2] or 0 for c in closed)} 点）**"
                  "（一致には数えない）", ""]
    if no_reason:
        lines += [f"- ⚠ 裁定に理由が無い（エラー）: {', '.join(no_reason)}", ""]
    if unknown:
        lines += [f"- ⚠ 正典に無い問題IDの再解答 {len(unknown)} 件: "
                  f"{', '.join(unknown[:10])}", ""]
    未 = [qid for qid in qs if qid not in got]
    if 未:
        lines += [f"- 未着手 {len(未)} 問: {', '.join(sorted(未)[:12])}"
                  + ("…" if len(未) > 12 else ""), ""]
    if rows:
        lines += ["## 不一致（要調査）", "",
                  "公式正答と自分の解答が食い違った空欄。**解説を書く前に必ず潰すこと。**",
                  "自分の誤りなら理解が足りていない箇所、抽出の誤りなら読み取りの不具合。", "",
                  "| 問題 | 空欄 | 配点 | 公式正答 | 再解答 |",
                  "| --- | ---: | ---: | --- | --- |"]
        lines += [f"| {a} | {b} | {c} | {d} | {e} |" for a, b, c, d, e in rows]
    elif total_n and not closed:
        lines.append("不一致なし。再解答した空欄はすべて公式の標準解答と一致した。")
    elif total_n:
        lines.append("未解決の不一致なし（食い違いはすべて裁定で閉じた）。")
    else:
        lines.append("再解答がまだ1件も無い。")

    if closed:
        lines += ["", "## 裁定済み（再解答の側が誤っていた空欄）", "",
                  "| 問題 | 空欄 | 配点 | 公式正答 | 再解答 | 裁定の理由 |",
                  "| --- | ---: | ---: | --- | --- | --- |"]
        lines += [f"| {a} | {b} | {c} | {d} | {e} | {w} |" for a, b, c, d, e, w in closed]

    print(f"  再解答 {len(done_q)}/{len(qs)} 問　空欄 {agree_n}/{total_n}"
          f"（{rate_n:.1f}%）　配点 {agree_pts}/{total_pts}点（{rate_p:.1f}%）"
          + (f"　裁定済み {len(closed)}" if closed else ""))
    for x in no_reason:
        print(f"    ! 裁定に理由が無い: {x}")
    for a, b, c, d, e in rows[:15]:
        print(f"    ! {a} 空欄{b}({c}点) 公式={d} 再解答={e}")
    if unknown:
        print(f"    ! 正典に無い問題ID: {unknown[:5]}")
    return lines, 1 if rows or unknown or no_reason else 0


# --------------------------------------------------------------------------- 実行

def main(exam, pack: bool = False) -> int:
    is_blank = exam.unit == "blank"
    if is_blank and pack:
        code = make_pack_blanks(exam)
        mcq, cz = load_cards(exam), load_cloze(exam)
        code = code or (make_pack(exam) if mcq else 0)
        return code or (make_pack_cloze(exam) if cz else 0)

    # 対象になるのは «自分で作った問題» のうち答え合わせが機械的にできるもの。
    # 択一（番号で突合）と穴埋め（文字列で突合）の両方を、
    # 作ってある種類だけ走らせる。どちらも作らない試験があるのは失敗ではない。
    mcq, cz = load_cards(exam), load_cloze(exam)
    if not mcq and not cz and not is_blank:
        print("  再解答の対象となるカードが無い（この試験では作らない）。")
        return 0

    if pack:
        code = make_pack(exam) if mcq else 0
        return code or (make_pack_cloze(exam) if cz else 0)

    sections: list[str] = []
    code = 0
    if is_blank:
        lines, code = report_blanks(exam)
        sections += lines or []
    if mcq:
        lines, bad = report(exam)
        sections += ([""] if sections else []) + lines
        code |= bad
    if cz:
        lines, bad = report_cloze(exam)
        sections += ([""] if sections else []) + lines
        code |= bad
    if not sections:
        return code
    exam.reports_dir.mkdir(parents=True, exist_ok=True)
    (exam.reports_dir / "resolve_report.md").write_text(
        "\n".join(sections) + "\n", encoding="utf-8")
    return code
