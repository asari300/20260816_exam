"""カードの数式に出る記号（変数）を拾い、意味と単位を裏面に添える。

記号の意味の出どころは2つ。

  1. カード自身の `symbols: [{sym, desc, unit?}]`（カードの文脈で意味が違うとき）
  2. 試験の公式集 `formulas.yaml` の vars（**意味と単位が全箇所で一致する記号だけ**。
     場所によって意味が違う記号は曖昧なので載せない）

数式 `$...$` `$$...$$` の中の記号がどちらでも解決できなければ validate が V120 で落とす。
トークンの切り方はここ1か所に閉じてある（validate と描画で別々に作らない）。
"""

from __future__ import annotations

import re

import yaml

_MATH = re.compile(r"\$\$(.+?)\$\$|\$(.+?)\$", re.S)
# 中身が記号ではないもの（単位・演算子の名前など）は丸ごと捨てる。
_TEXTY = re.compile(r"\\(?:text|mathrm|operatorname|hspace)\s*\{[^{}]*\}")
# 下付きの中の \text{OA} は記号の一部なので、捨てる前に中身を残す。
_SUB_TEXT = re.compile(r"_\{\s*\\(?:text|mathrm)\{([^{}]*)\}\s*\}")
_GREEK = ("alpha|beta|gamma|delta|epsilon|varepsilon|zeta|eta|theta|vartheta|iota|kappa|"
          "lambda|mu|nu|xi|pi|rho|varrho|sigma|tau|upsilon|phi|varphi|chi|psi|omega|"
          "Gamma|Theta|Lambda|Xi|Pi|Sigma|Phi|Psi|Omega")
_TOKEN = re.compile(
    rf"(?P<tok>(?:\\Delta\s*)?(?:\\(?:{_GREEK})(?![A-Za-z])|[A-Za-z]+)"
    r"(?:_\{[^{}]*\}|_[A-Za-z0-9])?)"
    r"|\\[A-Za-z]+")          # それ以外のコマンド（\frac \times \ln …）は読み飛ばす


def key(sym: str) -> str:
    """突合用。空白と波括弧を除く（`Q_{OA}` == `Q_OA`）。"""
    return re.sub(r"[\s{}]", "", sym)


def tokens(*texts: str) -> list[str]:
    """数式の中の記号を、最初に現れた順・重複なしで返す。"""
    seen: dict[str, str] = {}
    for t in texts:
        for m in _MATH.finditer(str(t or "")):
            body = _TEXTY.sub(" ", _SUB_TEXT.sub(r"_{\1}", m.group(1) or m.group(2)))
            for g in _TOKEN.finditer(body):
                if g.group("tok"):
                    seen.setdefault(key(g.group("tok")), g.group("tok"))
    return list(seen.values())


def glossary(exam) -> dict[str, dict]:
    """公式集の vars から key -> {sym, desc, unit}。定義が食い違う記号は入れない。"""
    path = exam.formulas
    data = yaml.safe_load(path.read_text(encoding="utf-8")) if path.exists() else {}
    defs: dict[str, list[dict]] = {}
    for f in (data or {}).get("formulas") or []:
        for v in f.get("vars") or []:
            defs.setdefault(key(v["sym"]), []).append(v)
    return {k: vs[0] for k, vs in defs.items()
            if len({(v["desc"], v.get("unit") or "") for v in vs}) == 1}


def texts(kind: str, c: dict) -> list[str]:
    """カードが利用者に見せる文字列（数式を探す対象）。"""
    fields = {"mcq": ("question", "explanation", "column"),
              "mcq2": ("question", "explanation", "column"),
              "cloze": ("text", "note", "column"),
              "theory": ("front", "back", "note")}[kind]
    out = [str(c.get(f) or "") for f in fields]
    if kind in ("mcq", "mcq2"):
        out += [str(x) for x in c.get("choices") or []]
    return out


def resolve(kind: str, c: dict, gloss: dict) -> tuple[list[dict], list[str]]:
    """(解決できた記号の定義, 解決できなかったトークン)。順序は初出順。"""
    own = {key(s["sym"]): s for s in c.get("symbols") or [] if s.get("sym") and s.get("desc")}
    found, missing = [], []
    for t in tokens(*texts(kind, c)):
        d = own.get(key(t)) or gloss.get(key(t))
        (found if d else missing).append({**d, "sym": t} if d else t)
    return found, missing


def line(found: list[dict]) -> str:
    """裏面に添える1行。記号なしなら空。"""
    if not found:
        return ""
    return "記号: " + "／".join(
        f"${d['sym']}$ {d['desc']}" + (f"〔{d['unit']}〕" if d.get("unit") else "")
        for d in found)
