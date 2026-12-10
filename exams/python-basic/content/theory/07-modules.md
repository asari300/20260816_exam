---
title: モジュール・パッケージ・仮想環境
order: 7
field: モジュール・パッケージ・仮想環境
desc: import の形と名前空間・dir と検索パス（sys.path）・自作モジュールと __name__・__pycache__・名前の衝突と循環インポート・パッケージと __init__.py・相対インポート・仮想環境（venv）と pip・requirements.txt
---

# モジュール・パッケージ・仮想環境

この章を終えると、次のことができる。

- `import` の各形の違いと、読み込んだ名前がどの名前空間に入るかを説明できる
- Python がモジュールをどこから探すか（`sys.path`）を説明し、名前の衝突が起きる原因を突き止められる
- 自作のモジュールとパッケージを作って使え、`if __name__ == "__main__":` の意味を言える
- 仮想環境を作り、`pip` と `requirements.txt` でパッケージを管理する流れを説明できる

この章の例は、実行のたびに作る**一時ディレクトリ**の中にファイルを書いてから読み込んでいる（ファイルの置き場所そのものは出力しない）。

---

## 1. import の形

**モジュール**は、Python のコードを書いた1つのファイル（`.py`）。`import` で、別のファイルのコードを使う。

```python
import math
import math as m
from math import sqrt, pi
from math import floor as fl
print(math.sqrt(16), m.sqrt(16), sqrt(16), fl(2.7), round(pi, 2))
print(type(math).__name__, math.__name__, "sqrt" in dir(math))
```

```text
4.0 4.0 4.0 2 3.14
module math True
```

| 書き方 | 読み込まれる名前 |
| --- | --- |
| `import math` | `math`（モジュールそのもの）。使うときは `math.sqrt` |
| `import math as m` | `m`（別名） |
| `from math import sqrt` | `sqrt`（モジュール内の名前だけ。`math` は束縛されない） |
| `from math import sqrt as s` | `s` |
| `from math import *` | モジュールの**公開名**すべて（下記） |

- `import` した名前は、**その `import` を書いた側の名前空間**に入る。モジュールもオブジェクトで、`dir(モジュール)` でその中の名前の一覧、`help(モジュール)` で説明が見られる。
- **モジュールの読み込みと実行は一度だけ**。2回目の `import` は、`sys.modules`（読み込み済みの辞書）から取り出すだけで、コードを再実行しない。

```python
import sys, importlib
print("math" in sys.modules, "json" in sys.modules)
import json
print("json" in sys.modules, sys.modules["json"] is json)
```

```text
False False
True True
```

### ワイルドカード `from m import *` の危険

`from モジュール import *` は、**どの名前が入るか読み手に分からず**、既存の名前を黙って上書きする。ふつうは使わない。`__all__`（文字列のリスト）があるモジュールでは、その名前だけが入る。なければ、**`_` で始まらない名前**すべて。

```python
import sys, tempfile, pathlib, textwrap
root = pathlib.Path(tempfile.mkdtemp())
(root / "tools.py").write_text(textwrap.dedent("""
    __all__ = ["public"]
    def public(): return "public"
    def other(): return "other"
    def _private(): return "_private"
"""))
(root / "plain.py").write_text("def a(): return 1\ndef _b(): return 2\n")
sys.path.insert(0, str(root))
ns = {}
exec("from tools import *", ns)
print(sorted(k for k in ns if k != "__builtins__"))
ns = {}
exec("from plain import *", ns)
print(sorted(k for k in ns if k != "__builtins__"))
```

```text
['public']
['a']
```

---

## 2. モジュールの探し方

`import 名前` のとき、Python は次の順で探す。

1. **`sys.modules`**（すでに読み込んだものの辞書）
2. 組み込みモジュール
3. **`sys.path`** のリストの各ディレクトリを、**先頭から順に**

`sys.path` の先頭は、**実行したスクリプトのあるディレクトリ**（`python -c` や対話モードでは空文字列 `''` = カレントディレクトリ）で、続いて環境変数 `PYTHONPATH` の内容、標準ライブラリ、インストール先（`site-packages`）になる。

```python
import sys, os
print(sys.path[0] == os.getcwd(), isinstance(sys.path, list))
print(any(p.endswith("site-packages") for p in sys.path))
```

```text
True True
True
```

```sh
python -c "import sys; print(repr(sys.path[0]))"
```

```text
''
```

`sys.path` は普通のリストなので、実行中に `append` / `insert` で足せる。ただし、プログラムの中でパスをいじるより、プロジェクトの構成や環境変数で解決するのが望ましい。

### 名前の衝突

**先頭にあるディレクトリが優先される**。自分のファイルに標準ライブラリと同じ名前（`random.py`、`json.py`、`test.py` など）を付けると、標準ライブラリのほうが隠れる。ただし、**すでに読み込み済み**（`sys.modules` にある）の名前は、そちらが優先される。また、**組み込みモジュール**（`sys.builtin_module_names` の名前。`sys` など。`itertools` や `time` も、公式イメージの CPython では組み込み）は `sys.path` より先に探されるので、同名のファイルを置いても隠れない。`math` `json` `random` `string` などは隠れる。

```python
import sys, tempfile, pathlib
root = pathlib.Path(tempfile.mkdtemp())
(root / "colorsys.py").write_text("def rgb_to_hsv(r, g, b): return 'my colorsys'\n")
sys.path.insert(0, str(root))
import colorsys
print(colorsys.rgb_to_hsv(1, 0, 0), hasattr(colorsys, "hsv_to_rgb"))
```

```text
my colorsys False
```

自作の `colorsys.py` が先に見つかり、標準の `colorsys` ではなくなっている（`hsv_to_rgb` も無い）。自分のファイル名は、標準ライブラリやインストール済みのパッケージと重ならないようにする。

### 循環インポート

モジュール A が B を、B が A を `import` すると、片方の**途中までしか実行されていない**モジュールを見ることになる。

```python
import sys, tempfile, pathlib
root = pathlib.Path(tempfile.mkdtemp())
(root / "mod_a.py").write_text("import mod_b\nVALUE = 1\n")
(root / "mod_b.py").write_text("from mod_a import VALUE\n")
sys.path.insert(0, str(root))
try:
    import mod_a
except ImportError as e:
    print(type(e).__name__, "-", str(e).split(" (")[0])
```

```text
ImportError - cannot import name 'VALUE' from partially initialized module 'mod_a'
```

`mod_a` の実行中に `mod_b` が読み込まれ、`mod_b` は `mod_a` の `VALUE` を欲しがるが、`mod_a` は `import mod_b` で止まっていて `VALUE` がまだ無い。直し方は、共通部分を第3のモジュールに出す、`import` を関数の中に移す、`from ... import 名前` をやめて `import モジュール` にして使う時点で名前を引く、など。

---

## 3. 自作モジュールと `__name__`

ファイルがモジュールなので、`greeting.py` を作ればそのまま `import greeting` できる。モジュールには自動で `__name__` が入り、**インポートされたときはモジュール名、スクリプトとして直接実行されたときは `"__main__"`** になる。

```python
import subprocess, sys, tempfile, pathlib, textwrap
root = pathlib.Path(tempfile.mkdtemp())
(root / "greeting.py").write_text(textwrap.dedent("""
    print("読み込み時の __name__ =", __name__)

    def hello(name):
        return "hello, " + name

    if __name__ == "__main__":
        print("直接実行された:", hello("script"))
"""))
(root / "use.py").write_text("import greeting\nprint(greeting.hello('importer'))\n")
for args in (["greeting.py"], ["use.py"], ["-m", "greeting"]):
    r = subprocess.run([sys.executable, *args], cwd=root, capture_output=True, text=True)
    print(args, "->", r.stdout.strip().replace("\n", " / "))
```

```text
['greeting.py'] -> 読み込み時の __name__ = __main__ / 直接実行された: hello, script
['use.py'] -> 読み込み時の __name__ = greeting / hello, importer
['-m', 'greeting'] -> 読み込み時の __name__ = __main__ / 直接実行された: hello, script
```

- 直接 `python greeting.py` で実行すると `__name__` は `"__main__"` になり、`if __name__ == "__main__":` の中が動く。**他のファイルから `import` したときは、その中身は動かない**。「ライブラリとしても、スクリプトとしても使えるファイル」を作る定番の書き方だ。
- `python -m greeting` も、モジュールをスクリプトとして実行する（`__name__` は `"__main__"`）。

### `__pycache__` とバイトコード

`import` すると、CPython は読み込んだモジュールを**バイトコードにしたものを `__pycache__` ディレクトリに保存**する（`.pyc` ファイル）。次回からは、ソースが変わっていなければ、コンパイルを省いて読み込みが速くなる。

```python
import sys, tempfile, pathlib, importlib.util
root = pathlib.Path(tempfile.mkdtemp())
(root / "m1.py").write_text("X = 1\n")
sys.path.insert(0, str(root))
import m1
print(sorted(p.name for p in (root / "__pycache__").iterdir()) == ["m1." + sys.implementation.cache_tag + ".pyc"])
print(importlib.util.cache_from_source("pkg/m1.py").replace(sys.implementation.cache_tag, "TAG"))
```

```text
True
pkg/__pycache__/m1.TAG.pyc
```

- `.pyc` の名前は `モジュール名.cpython-312.pyc` のように、**版ごとのタグ**が付く（上の `TAG` が、3.12 なら `cpython-312`）。複数の版が同じソースを共有できる。
- **実行速度が上がるわけではない**。速くなるのは読み込み（import）のときだけ。**直接実行したスクリプト自身は保存されない**。
- 削除しても自動で作り直される。バージョン管理には含めない（`.gitignore`）。実装の都合（CPython）の仕組みである。

---

## 4. パッケージ

**パッケージ**は、**モジュールをまとめたディレクトリ**。`import パッケージ.モジュール` のようにドット区切りで指定する。目印の **`__init__.py`**（空でもよい）があるディレクトリが、通常のパッケージ。

```python
import sys, tempfile, pathlib, textwrap
root = pathlib.Path(tempfile.mkdtemp())
pkg = root / "shop"
(pkg / "util").mkdir(parents=True)
(pkg / "__init__.py").write_text('print("shop を初期化")\nfrom .prices import tax\n')
(pkg / "prices.py").write_text("RATE = 0.1\ndef tax(x): return round(x * RATE)\n")
(pkg / "util" / "__init__.py").write_text("")
(pkg / "util" / "fmt.py").write_text("from ..prices import tax\ndef label(x): return f'{x}円 (税 {tax(x)})'\n")
sys.path.insert(0, str(root))

import shop.util.fmt
print(shop.tax(100), shop.prices.RATE, shop.util.fmt.label(200))
from shop.util import fmt
from shop import prices as p
print(fmt.label(50), p.RATE, shop.__name__, shop.util.fmt.__name__)
print(shop.__path__ == [str(pkg)], type(shop).__name__)
```

```text
shop を初期化
10 0.1 200円 (税 20)
50円 (税 5) 0.1 shop shop.util.fmt
True module
```

- `import shop.util.fmt` は、`shop` → `shop.util` → `shop.util.fmt` の順に読み込み、**名前としては先頭の `shop` だけ**を束縛する。以後は `shop.util.fmt.label(...)` のように**完全な名前（修飾名）**でたどる。
- **`__init__.py` の役割**: そのパッケージが `import` されたとき最初に実行される。初期化処理を書いたり、`from .prices import tax` のように**下位モジュールの名前をパッケージ直下に出して**使いやすくしたりする。`__all__` でワイルドカードの対象も決められる。
- **相対インポート**: パッケージの中では、`from . import x`（同じ階層）や `from ..prices import tax`（1つ上の階層）のように、ドットで位置を表せる。**パッケージの外**（スクリプトとして直接実行したファイル）では使えない。
- 関連するモジュールをパッケージにまとめる理由は、名前を整理し、衝突を避け、まとまりを1つの単位として配布できるため。

`__init__.py` が**無い**ディレクトリでも、3.3 以降は**名前空間パッケージ**（PEP 420）として `import` できる。複数の場所に分かれた同名のディレクトリを、1つのパッケージとして扱うための仕組みだ。

```python
import sys, tempfile, pathlib
root = pathlib.Path(tempfile.mkdtemp())
(root / "nspkg").mkdir()
(root / "nspkg" / "one.py").write_text("V = 1\n")
sys.path.insert(0, str(root))
import nspkg.one
print(nspkg.one.V, nspkg.__file__, list(nspkg.__path__) == [str(root / "nspkg")])
```

```text
1 None True
```

---

## 5. 仮想環境と pip

プロジェクトごとにライブラリの種類や版が違うと、1つの Python に全部入れたときに**衝突**する。そこで、プロジェクトごとに独立した Python 環境（**仮想環境**）を作る。標準ライブラリの `venv` が使える。

```sh
python -m venv .venv
.venv/bin/python -c "import sys; print(sys.prefix != sys.base_prefix)"
```

```text
True
```

- `python -m venv ディレクトリ` で環境ができる。中の `bin/python`（Windows では `Scripts\python.exe`）は、**その環境専用**のインタープリタ。`activate` スクリプトで、シェルの `python` と `pip` をそこへ向けられる。
- 環境の内側では **`sys.prefix` と `sys.base_prefix` が違う**（外側では同じ）。これで仮想環境の中かどうかが分かる。
- **パッケージはその環境の `site-packages` にだけ**入る。環境を消せば、跡形なく片付く。

`pip` は、パッケージのインストーラ（標準で付属する）。**`python -m pip`** と書くと、**今使っている Python に対応した pip** を確実に呼べる（`pip` だけだと、別の Python の pip を呼ぶことがある）。

| コマンド | 意味 |
| --- | --- |
| `python -m pip install パッケージ` | インストール（`パッケージ==1.2.3` で版を指定、`-U` で更新） |
| `python -m pip list` | インストール済みの一覧 |
| `python -m pip freeze` | `名前==版` の形で一覧（`requirements.txt` の素） |
| `python -m pip uninstall パッケージ` | 削除 |
| `python -m pip install -r requirements.txt` | 一覧ファイルからまとめて入れる |

この環境にはネットワークが無いので、PyPI からのインストールは実行していない。代わりに、**手で作った最小のホイール**（`.whl`）を、`--no-index` でインストール・一覧・削除してみる。

```python
import os, subprocess, sys, tempfile, zipfile, pathlib
root = pathlib.Path(tempfile.mkdtemp())
whl = root / "demo_pkg-1.0-py3-none-any.whl"
meta = "Metadata-Version: 2.1\nName: demo-pkg\nVersion: 1.0\n"
wheel = "Wheel-Version: 1.0\nGenerator: hand\nRoot-Is-Purelib: true\nTag: py3-none-any\n"
with zipfile.ZipFile(whl, "w") as z:
    z.writestr("demo_pkg.py", "def hi(): return 'hi from demo_pkg'\n")
    z.writestr("demo_pkg-1.0.dist-info/METADATA", meta)
    z.writestr("demo_pkg-1.0.dist-info/WHEEL", wheel)
    z.writestr("demo_pkg-1.0.dist-info/RECORD", "")

def run(*args):
    r = subprocess.run(args, cwd=root, capture_output=True, text=True)
    lines = [l for l in r.stdout.strip().splitlines() if not l.startswith(("pip==", "setuptools=="))]
    return r.returncode, "\n".join(lines)

env_dir = root / "venv"
print(run(sys.executable, "-m", "venv", str(env_dir))[0])
py = str(env_dir / "bin" / "python")
print(run(py, "-c", "import sys; print(sys.prefix != sys.base_prefix)"))
print(run(py, "-m", "pip", "install", "--no-index", "--no-deps", "-q", str(whl))[0])
print(run(py, "-m", "pip", "list", "--format=freeze"))
print(run(py, "-c", "import demo_pkg; print(demo_pkg.hi())"))
print(run(py, "-m", "pip", "uninstall", "-y", "-q", "demo-pkg")[0])
print(run(py, "-m", "pip", "list", "--format=freeze"))
print(run(sys.executable, "-c", "import demo_pkg")[0] != 0)
```

```text
0
(0, 'True')
0
(0, 'demo-pkg==1.0')
(0, 'hi from demo_pkg')
0
(0, '')
True
```

- インストール後の一覧（`pip freeze` と同じ `名前==版` の形）が `demo-pkg==1.0` を出し（`pip` 自身と `setuptools` の行は、版で変わるので除いている）、仮想環境の中の Python だけが `import demo_pkg` できる。外側の Python からは `import` できない（最後の行）。
- 版の指定には、`==1.2.3`（完全一致）、`>=1.2`、`~=1.2`（互換のある範囲）などの書き方がある。

**`requirements.txt`** は、**依存パッケージと版**を1行に1つずつ書いたテキストで、`python -m pip install -r requirements.txt` で同じ環境を再現できる。`pip freeze > requirements.txt` で現在の環境から作れる。

```text
requests==2.32.3
numpy>=1.26
```

〔補足〕 上は書き方の例で、実行して確かめたものではない（ここの版は例）。プロジェクトの設定を `pyproject.toml` に書く方法もあるが、この教材では扱わない。

仮想環境に最初から入るパッケージは版によって違う。

```python until=3.12
import subprocess, sys, tempfile, pathlib
root = pathlib.Path(tempfile.mkdtemp())
subprocess.run([sys.executable, "-m", "venv", str(root / "v")], check=True)
r = subprocess.run([str(root / "v" / "bin" / "python"), "-m", "pip", "list", "--format=freeze"],
                   capture_output=True, text=True)
print(sorted(line.split("==")[0] for line in r.stdout.split()))
```

```text
['pip', 'setuptools']
```

```python since=3.12
import subprocess, sys, tempfile, pathlib
root = pathlib.Path(tempfile.mkdtemp())
subprocess.run([sys.executable, "-m", "venv", str(root / "v")], check=True)
r = subprocess.run([str(root / "v" / "bin" / "python"), "-m", "pip", "list", "--format=freeze"],
                   capture_output=True, text=True)
print(sorted(line.split("==")[0] for line in r.stdout.split()))
```

```text
['pip']
```

3.12 から、`venv` は `setuptools` を自動で入れなくなった。古い版の `distutils`（3.12 で削除）も同じ流れの変更だ。

---

## 落としやすい点

| 落とし穴 | 正しい理解 |
| --- | --- |
| `import` するたびにコードが動く | **初回だけ**。2回目以降は `sys.modules` から取り出す |
| `from m import x` で `m` も使える | `m` は束縛されない。`m.y` は `NameError`（`import m` も書く） |
| `from m import *` が便利 | どの名前が入るか分からない・上書きの危険。`__all__` が無ければ `_` 始まり以外すべて |
| 自分のファイル名を `random.py` や `json.py` にする | 検索パスの先頭が優先されて標準ライブラリを隠す |
| 循環インポートで `ImportError` | 共通部分を別モジュールへ。または使う時点で `import` する |
| `if __name__ == "__main__":` を書かない | `import` しただけで、テスト用のコードまで動いてしまう |
| `__pycache__` が速度を上げる | 読み込み（import）の時間だけ。直接実行するスクリプトは対象外 |
| `__init__.py` が無いと import できない | 3.3 以降は名前空間パッケージとして動く。ただし通常は置く |
| 相対インポートをスクリプトで使う | パッケージの外（直接実行）では使えない |
| `pip install` をシステムの Python に直接 | 仮想環境を作って、その中で行う |
| `pip` と `python -m pip` は同じ | `pip` が別の Python のものを指すことがある。`python -m pip` なら確実 |
| 仮想環境をプロジェクトにコピーして配る | `requirements.txt` を配り、各自が作る（環境は場所に依存する） |

---

## 事実と出典

| 事実 | 出典 |
| --- | --- |
| `import` 文・モジュールの探し方・`sys.modules`・名前空間パッケージ | <https://docs.python.org/3/reference/import.html> |
| `sys.path` の組み立て・先頭の要素 | <https://docs.python.org/3/library/sys.html#sys.path> |
| `__main__`・`__name__ == "__main__"` | <https://docs.python.org/3/library/__main__.html> |
| モジュールの章（`dir()`・`__pycache__`・パッケージ・相対インポート） | <https://docs.python.org/3/tutorial/modules.html> |
| 名前空間パッケージ（PEP 420） | <https://peps.python.org/pep-0420/> |
| `.pyc` のファイル名のタグ・`__pycache__` | <https://peps.python.org/pep-3147/> |
| `venv` と仮想環境（`sys.prefix` と `sys.base_prefix`） | <https://docs.python.org/3/library/venv.html> |
| 3.12 で `venv` が setuptools を入れなくなった・`distutils` の削除 | <https://docs.python.org/3/whatsnew/3.12.html> |
| 仮想環境とパッケージ（チュートリアル） | <https://docs.python.org/3/tutorial/venv.html> |
| `pip` の使い方（`install` `freeze` `uninstall` `-r`） | <https://pip.pypa.io/en/stable/cli/pip_install/> ・ <https://pip.pypa.io/en/stable/cli/pip_freeze/> ・ <https://pip.pypa.io/en/stable/user_guide/#requirements-files> |
| ホイールの構成（`dist-info`） | <https://packaging.python.org/en/latest/specifications/binary-distribution-format/> |
| 実機の出力 | `python:3.10-slim` 〜 `python:3.15-slim`（3.15.3）の公式イメージで実行 |
