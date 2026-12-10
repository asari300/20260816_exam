"""試験の定義 (`exams/<slug>/exam.yaml`) を読み、パスと規則を1か所で解決する。

このリポジトリは複数の資格試験を扱う。**エンジン (examkit) は試験固有の値を
一切持たない** — 分野名も、問題数も、合格基準も、取得先URLも exam.yaml にある。
新しい試験を足すときは `exams/<slug>/` を作って exam.yaml を書けばよく、
コードに分岐を足してはいけない。

ディレクトリの約束
------------------
入力は `exams/<slug>/` に閉じ、出力は種類ごとに分ける。
「手で書くもの」と「再生成されるもの」を混ぜないための線引き。

    exams/<slug>/sources/    一次資料 (PDF・出典)              ← 取得物
    exams/<slug>/canon/      PDFから抽出した正典                ← 生成物 (コミットする)
    exams/<slug>/manual/     テキスト層が無く目視転記した箇所     ← 手入力
    exams/<slug>/content/    理論・カード・解説の原稿            ← 手で書くのはここだけ
    exams/<slug>/verify/     再解答の記録                       ← 手入力
    site/<slug>/             生成HTML (読む・解く)
    dist/<slug>/             生成デッキ (潰す)
    reports/<slug>/          検証レポート
    .cache/<slug>/           中間物 (コミットしない)
"""

from __future__ import annotations

import argparse
import re
from dataclasses import dataclass
from pathlib import Path

import yaml

EXAMS = "exams"
SITE = "site"
DIST = "dist"
REPORTS = "reports"
CACHE = ".cache"


def repo_root() -> Path:
    """リポジトリのルート。`src/examkit/config.py` から2つ上。"""
    return Path(__file__).resolve().parents[2]


def answer_key(no, sub: str = "") -> str:
    """正答表・抽出結果の辞書キー。`3` / `15a`（0埋めしない）。"""
    return f"{int(no)}{sub}"


def item_key(q: dict) -> str:
    """問題の識別子の末尾。`03` / `15a`。小問 (a)(b) を持つ試験は問番号に小問の記号が付く。
    ファイル名・ID・ソート順で «問番号＋小問» を組み立てる。正答表のキーは answer_key
    （同じ no/sub から作るので、2つは0埋めの有無だけが違う）。"""
    return f"{int(q['no']):02d}{q.get('sub', '')}"


def list_slugs() -> list[str]:
    root = repo_root() / EXAMS
    return sorted(p.name for p in root.iterdir()
                  if p.is_dir() and (p / "exam.yaml").exists()) if root.exists() else []


@dataclass(frozen=True)
class Exam:
    slug: str
    cfg: dict
    root: Path

    # ----------------------------------------------------------------- 入力
    @property
    def dir(self) -> Path: return self.root / EXAMS / self.slug

    @property
    def sources_dir(self) -> Path: return self.dir / "sources"

    @property
    def pdf_dir(self) -> Path: return self.sources_dir / "pdf"

    @property
    def answers_dir(self) -> Path: return self.dir / "canon" / "answers"

    @property
    def structure_dir(self) -> Path: return self.dir / "canon" / "structure"

    @property
    def questions_dir(self) -> Path:
        """正典。抽出以降のすべての生成物はこれだけを読む。"""
        return self.dir / "canon" / "questions"

    @property
    def manual_dir(self) -> Path: return self.dir / "manual"

    @property
    def content_dir(self) -> Path: return self.dir / "content"

    @property
    def theory_dir(self) -> Path: return self.content_dir / "theory"

    @property
    def formulas(self) -> Path: return self.theory_dir / "formulas.yaml"

    @property
    def cards_dir(self) -> Path: return self.content_dir / "cards"

    @property
    def expl_dir(self) -> Path: return self.content_dir / "explanations"

    @property
    def verify_dir(self) -> Path: return self.dir / "verify"

    # ----------------------------------------------------------------- 出力
    @property
    def site_dir(self) -> Path: return self.root / SITE / self.slug

    @property
    def assets_dir(self) -> Path: return self.site_dir / "assets"

    @property
    def figs_dir(self) -> Path: return self.assets_dir / "figs"

    @property
    def theory_html(self) -> Path: return self.site_dir / "theory"

    @property
    def expl_html(self) -> Path: return self.site_dir / "explanations"

    @property
    def dist_dir(self) -> Path: return self.root / DIST / self.slug

    @property
    def reports_dir(self) -> Path: return self.root / REPORTS / self.slug

    @property
    def cache_dir(self) -> Path: return self.root / CACHE / self.slug

    def rel(self, path: Path) -> str:
        """リポジトリルートからの相対パス。ログとレポートの表示用。"""
        return path.relative_to(self.root).as_posix()

    # ----------------------------------------------------------------- 定義
    @property
    def name(self) -> str: return self.cfg["name"]

    @property
    def stage(self) -> str: return self.cfg.get("stage", "")

    @property
    def title(self) -> str:
        """「1級管工事施工管理技士 第一次検定」。HTML の <title> と見出しに使う。"""
        return f"{self.name} {self.stage}".strip()

    @property
    def subtitle(self) -> str: return self.cfg.get("subtitle", "")

    @property
    def years(self) -> list[str]: return list(self.cfg.get("years") or [])

    @property
    def years_label(self) -> str: return self.cfg.get("years_label", "")

    # 過去問を持たない試験（`kind: syllabus`）。公式のシラバス／試験ガイドだけが一次資料で、
    # 問題は原稿のオリジナル問題のみ。過去問が前提の手順（抽出・画像・解説）は走らせない。
    @property
    def kind(self) -> str: return self.cfg.get("kind", "pastpapers")

    @property
    def has_questions(self) -> bool: return self.kind != "syllabus"

    # `scope: own` — 範囲も比率も自分で決めた学習セット（公式のシラバスに準拠していない）。
    # 固定の説明文と «出題分野と比率» の見出しの言い方だけが変わる。既定（書かない）は公式シラバス準拠。
    @property
    def own_scope(self) -> bool: return self.cfg.get("scope") == "own"

    @property
    def catalog_label(self) -> str:
        """試験一覧に出す «何を元にした教材か»。"""
        if self.has_questions:
            return self.years_label
        return "過去問なし（範囲を自分で決めたオリジナル問題）" if self.own_scope else "過去問なし（シラバス準拠のオリジナル問題）"

    @property
    def syllabus_docs(self) -> list[dict]:
        """`sources.syllabus`: {name, url, retrieved, note}。fetch が取得して SOURCES.md に載せる。"""
        return list(self.sources.get("syllabus") or [])

    def field_weight(self, name: str) -> str:
        """分野の出題比率（シラバスが公表するときだけ）。例 `30%`。無ければ空文字。"""
        for f in self.fields:
            if f["name"] == name and f.get("weight") is not None:
                return f"{f['weight']}%"
        return ""

    def year_label(self, year: str) -> str:
        return self.cfg.get("year_labels", {}).get(year, year)

    # ----------------------------------------------------------------- 形式
    # 試験ごとに «出題と解答の形式» が違う。エンジンは slug ではなくこの値で
    # 処理を選ぶ。同じ形式の試験が増えたら、その処理をそのまま使い回せる。
    @property
    def format(self) -> dict: return self.cfg.get("format", {})

    @property
    def answers_mode(self) -> str:
        """正答肢の公表形式。`choices`=選択肢番号の一覧 / `table`=番号・解答の表。"""
        return self.format.get("answers", "choices")

    @property
    def questions_mode(self) -> str:
        """設問文の入手方法。`text`=PDFから抽出 / `image`=テキスト層が無く画像で扱う。"""
        return self.format.get("questions", "text")

    @property
    def unit(self) -> str:
        """採点の単位。`question`=1問単位 / `blank`=空欄（小問）ごとに配点。"""
        return self.format.get("unit", "question")

    @property
    def question_word(self) -> str:
        """問題の呼び方。`No.16` の試験と `問題16` の試験がある。"""
        return self.format.get("question_word", "No.")

    @property
    def question_layout(self) -> str:
        """設問の版面の作り。
        circle = 【No.n】＋⑴⑵⑶⑷（壊れフォント・ルビあり。1級管工事）
        kana   = 問n＋ア イ ウ …（テキスト層が素直。基本情報）
        """
        return self.format.get("question_layout", "circle")

    @property
    def choice_style(self) -> str:
        """選択肢の記号。number = 1..4 / kana = ア..ン"""
        return self.format.get("choices", "number")

    def choice_label(self, key) -> str:
        """正答の表示。番号の試験は (3)、記号の試験は ウ。"""
        return str(key) if self.choice_style == "kana" else f"({key})"

    def section_choices(self, sec: str) -> int | None:
        """その区分の選択肢数。`variable` なら None（問ごとに違う）。"""
        v = self.sections[sec].get("choices", 4)
        return None if v == "variable" else int(v)

    def section_exam_count(self, sec: str) -> int:
        """実際の試験の出題数（公開問題はその一部）。無ければ 0。"""
        return int(self.sections[sec].get("exam_count", 0))

    def question_label(self, q: dict) -> str:
        """「課目IV 問題15」のような見出し。一覧・パンくず・前後ナビで共通に使う。"""
        sub = f"({q['sub']})" if q.get("sub") else ""
        return f"{self.section_label(q['section'])} {self.question_word}{q['no']}{sub}"

    @property
    def qid_re(self) -> str:
        """問題ID（`R7-A-16` / `R07A-RIRON-15a`）の正規表現。解説本文の相互参照の検出に使う。"""
        # 区分記号は長いものから並べる。`I|II|III` の順だと III の先頭の I に食いつく。
        secs = sorted(self.sections, key=len, reverse=True)
        return (f"(?:{'|'.join(map(re.escape, self.years))})"
                f"-(?:{'|'.join(map(re.escape, secs))})-\\d{{2}}[a-z]?")

    @property
    def answer_kinds(self) -> list[dict]:
        """解答として認める書き方。検証はこれに当てはまらない解答を弾く。"""
        return self.format.get("answer_kinds", [])

    @property
    def sections(self) -> dict[str, dict]: return self.cfg.get("sections") or {}

    def section_label(self, sec: str) -> str:
        return self.sections[sec].get("label", sec)

    def section_count(self, sec: str) -> int:
        return int(self.sections[sec]["count"])

    def section_points(self, sec: str) -> int:
        """その課目の満点。課目ごとに違う試験があるので決め打ちしない。"""
        return int(self.sections[sec].get("points", 0))

    def section_choose(self, sec: str) -> dict:
        """選択問題の指定 `{range: [15, 18], count: 2}`。無ければ空。"""
        return self.sections[sec].get("choose") or {}

    def answers_kind(self, sec: str) -> str:
        """その課目の正答肢PDFの種別。課目ごとに冊子が分かれる試験がある。"""
        return self.sections[sec].get("answers_kind", "answers")

    @property
    def answers_total(self) -> int:
        """解答する問題の数。空欄ごとに採点する試験には無い概念なので任意。"""
        return int(self.cfg.get("scoring", {}).get("answers_total", 0))

    @property
    def pass_ratio(self) -> float:
        return float(self.cfg.get("scoring", {}).get("pass_ratio", 0.6))

    @property
    def questions_total(self) -> int:
        return sum(self.section_count(s) for s in self.sections) * len(self.years)

    @property
    def fields(self) -> list[dict]: return self.cfg["fields"]

    @property
    def field_names(self) -> list[str]: return [f["name"] for f in self.fields]

    def field_page(self, name: str) -> str:
        """分野名 → 理論ページの slug。未定義なら空文字。"""
        for f in self.fields:
            if f["name"] == name:
                return f.get("page", "")
        return ""

    def field_for(self, section: str, no: int, structure: dict, manual: dict | None = None) -> str:
        """問題番号から分野を決める。

        番号で決められる区分 (by_range)、年度で番号がずれるため structure の
        ブロック順で決めるしかない区分 (by_block)、そして分野そのものが
        公表されず人が1問ずつ割り当てるしかない区分 (by_manual) を扱う。
        """
        rule = self.cfg.get("field_rules", {}).get(section, {})
        if rule.get("by_manual"):
            # 番号と分野の対応が公表されず、年度ごとに動く試験。
            # manual/fields.yaml の割り当てだけが根拠。未割り当ては黙って埋めない
            # （「その他」で埋めると誤りに気づけなくなる）。
            return (manual or {}).get(int(no), "")
        for r in rule.get("by_range", []):
            lo, hi = r["range"]
            if lo <= no <= hi:
                return r["field"]
        by_block = rule.get("by_block")
        if by_block:
            for i, blk in enumerate(structure.get(section, [])):
                lo, hi = blk["range"]
                if lo <= no <= hi:
                    return by_block[i] if i < len(by_block) else "その他"
        return "その他"

    # ----------------------------------------------------------------- Anki
    @property
    def anki(self) -> dict: return self.cfg["anki"]

    def deck(self, kind: str, sub: str = "") -> str:
        """`1級管工事施工管理技士::公式::原論` のようなデッキ名。"""
        label = self.anki["decks"][kind]["label"]
        return "::".join(p for p in (self.anki["deck_root"], label, sub) if p)

    def notetype(self, kind: str) -> str:
        return self.anki["notetype_prefix"] + self.anki["decks"][kind]["label"]

    def tsv_name(self, kind: str) -> str:
        return f"{self.anki['file_prefix']}_{kind}.tsv"

    # ----------------------------------------------------------------- 一次資料
    @property
    def sources(self) -> dict: return self.cfg["sources"]

    def pdf_kind(self, key: str) -> str:
        """論理名 (A / B / answers) → PDF のファイル名に入る種別文字列。"""
        return self.sources["kinds"][key]

    def year_token(self, year: str) -> str:
        """PDFのファイル名・置き場所に使う年度の表記。表示やIDとは別に持てる。"""
        return self.sources.get("year_token", {}).get(year, year)

    def pdf_name(self, year: str, key: str) -> str:
        return self.sources["filename"].format(
            year=self.year_token(year), kind=self.pdf_kind(key))

    def pdf_path(self, year: str, key: str) -> Path:
        return self.pdf_dir / self.pdf_name(year, key)

    def pdf_url(self, year: str, key: str) -> str:
        # paths[年度] は «種別ごとの置き場所» でも «年度で1つの置き場所» でもよい。
        # 正答肢だけ別月に置かれる試験と、年度ごとに1ディレクトリの試験がある。
        sub = self.sources["paths"][year]
        if isinstance(sub, dict):
            sub = sub[self.pdf_kind(key)]
        # url_overrides: {年度: {論理名: ファイル名}}。公表側のファイル名が規則から外れる
        # 回だけ、取得先のファイル名を差し替える（手元の名前は規則のまま）。
        name = (self.sources.get("url_overrides", {}).get(year, {}).get(key)
                or self.pdf_name(year, key))
        return f"{self.sources['base']}/{sub}/{name}"

    @property
    def scanned_answer_years(self) -> list[str]:
        return list(self.sources.get("scanned_answer_years", []))


def load_exam(slug: str) -> Exam:
    root = repo_root()
    path = root / EXAMS / slug / "exam.yaml"
    if not path.exists():
        raise SystemExit(f"exam.yaml が無い: {path}\n"
                         f"利用できる試験: {', '.join(list_slugs()) or '(なし)'}")
    return Exam(slug=slug, cfg=yaml.safe_load(path.read_text(encoding="utf-8")), root=root)


def add_exam_arg(ap: argparse.ArgumentParser) -> None:
    ap.add_argument("--exam", action="append", metavar="SLUG",
                    help="対象の試験 (既定: exams/ のすべて)。複数指定可。")


def selected_exams(args: argparse.Namespace) -> list[Exam]:
    slugs = args.exam or list_slugs()
    if not slugs:
        raise SystemExit("exams/ に試験がない。exams/<slug>/exam.yaml を作ること。")
    return [load_exam(s) for s in slugs]
