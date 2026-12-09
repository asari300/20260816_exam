"""カードの `calc:` の検算。`ast` で式を読み、許した形以外は評価しない。

使えるのは数値・四則・`**`・単項マイナス・括弧・定数 pi と、
ln log10 sqrt exp sin cos tan。式は原稿に書かれた文字列なので `eval` は使わない。
"""

from __future__ import annotations

import ast
import math
import operator

_BIN = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
        ast.Div: operator.truediv, ast.Pow: operator.pow}
_FUNC = {"ln": math.log, "log10": math.log10, "sqrt": math.sqrt, "exp": math.exp,
         "sin": math.sin, "cos": math.cos, "tan": math.tan}


def evaluate(expr: str) -> float:
    def ev(n):
        if isinstance(n, ast.Expression):
            return ev(n.body)
        if isinstance(n, ast.Constant) and type(n.value) in (int, float):
            return float(n.value)
        if isinstance(n, ast.Name) and n.id == "pi":
            return math.pi
        if isinstance(n, ast.BinOp) and type(n.op) in _BIN:
            return _BIN[type(n.op)](ev(n.left), ev(n.right))
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.USub, ast.UAdd)):
            return -ev(n.operand) if isinstance(n.op, ast.USub) else ev(n.operand)
        if (isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
                and n.func.id in _FUNC and len(n.args) == 1 and not n.keywords):
            return _FUNC[n.func.id](ev(n.args[0]))
        raise ValueError(f"使えない式: {ast.dump(n)[:40]}")

    return ev(ast.parse(str(expr).strip(), mode="eval"))


def check(item: dict) -> str | None:
    """食い違い・評価失敗ならその説明、一致なら None。"""
    try:
        expr, value = item["expr"], float(item["value"])
        tol = float(item.get("tol", 0.01))
        got = evaluate(expr)
    except Exception as e:  # 式の誤りは何でも ERROR にしたいので広く受ける
        return f"{item.get('expr')!r}: {type(e).__name__}: {e}"
    gap = abs(got - value)
    if gap > (tol * abs(value) if value else tol):
        return f"{expr!r} = {got:.6g} だが value = {value:g}（tol {tol:g}）"
    return None
