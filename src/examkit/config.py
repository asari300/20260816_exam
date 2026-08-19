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
    def years(self) -> list[str]: return list(self.cfg["years"])

    @property
    def years_label(self) -> str: return self.cfg.get("years_label", "")

    def year_label(self, year: str) -> str:
        return self.cfg.get("year_labels", {}).get(year, year)

    @property
    def sections(self) -> dict[str, dict]: return self.cfg["sections"]

    def section_label(self, sec: str) -> str:
        return self.sections[sec].get("label", sec)

    def section_count(self, sec: str) -> int:
        return int(self.sections[sec]["count"])

    @property
    def answers_total(self) -> int: return int(self.cfg["scoring"]["answers_total"])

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

    def field_for(self, section: str, no: int, structure: dict) -> str:
        """問題番号から分野を決める。

        番号で決められる区分 (by_range) と、年度で番号がずれるため
        structure のブロック順で決めるしかない区分 (by_block) の両方を扱う。
        """
        rule = self.cfg.get("field_rules", {}).get(section, {})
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

    def pdf_name(self, year: str, key: str) -> str:
        return self.sources["filename"].format(year=year, kind=self.pdf_kind(key))

    def pdf_path(self, year: str, key: str) -> Path:
        return self.pdf_dir / self.pdf_name(year, key)

    def pdf_url(self, year: str, key: str) -> str:
        kind = self.pdf_kind(key)
        sub = self.sources["paths"][year][kind]
        return f"{self.sources['base']}/{sub}/{self.pdf_name(year, key)}"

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
