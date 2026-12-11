---
title: アルゴリズム節と関数（algorithm・文・function・external）
order: 7
field: アルゴリズム節と関数
desc: algorithm 節の意味（文は順に実行、左辺は初期化される）、equation との違い、for・while・if・break・return、function の制約と呼び出し（既定値・名前つき引数・複数の出力）、external の概要
---

# アルゴリズム節と関数（algorithm・文・function・external）

この章が終わると、次のことができる。

- `algorithm` 節の**文が上から順に実行される**ことと、`equation` 節との違い（代入と等式、記憶を持てないこと）を説明できる。
- `if`・`for`・`while`・`break`・`return` を `algorithm` 節と関数の中で使える。
- `function` を書き、既定値・名前つき引数・複数の出力を使って呼び出せる。
- 関数に課される制約（入力は読み取り専用・方程式を持てない など）を言える。
- `external` 関数の概要を言える。

教材全体での比重は **8%**（教材独自の配分）。仕様 3.7 の 11 章と 12 章が中心。`when` 文は 8 章。例は OpenModelica 1.27.2。

---

## 1. algorithm 節

`algorithm` 節は、**手続き型の文**（`:=`）を上から順に書く節。`equation` 節との違いは次のとおり（仕様 11.1 節）。

| | `equation` 節 | `algorithm` 節 |
| --- | --- | --- |
| 書くもの | 方程式（`=`） | 文（`:=`・`if`・`for`・`while` など） |
| 順序 | 意味が無い | **上から順に実行される** |
| 入出力 | 区別しない | 入力（右辺）と出力（左辺）を区別する |
| `=` | 等号 | **書けない**（等式 `=` や `connect` などの方程式は書けない） |

- 左辺に現れる変数（出力）は、**節が実行されるたびに初期化**される（仕様 11.1.2 節）。連続時間の変数は `start` の値で、離散時間の変数は `pre(v)` で初期化される。**したがって `algorithm` 節は「前の値」を覚えて累積できない**（累積は離散時間の変数が `when` の中で行う。8 章）。
- 1 つの `algorithm` 節は、左辺の**異なる変数の数 N** の「N 本の方程式」として数える。節の中の文は**バラバラにせず**、1 まとまりでソートされる（仕様 1.2・11.1.2 節）。
- 同じ変数を `equation` と `algorithm` の両方で決めると、**方程式が余る**。

```modelica
model AlgSeq "algorithm 節：文は上から順に実行される"
  Real y;
  Real s;
algorithm
  y := 1;
  y := y + 2;
  s := 0;
  for i in 1:4 loop
    s := s + i ^ 2;
  end for;
end AlgSeq;

model AlgNoMemory "algorithm は前の値を覚えない"
  Real z(start = 10);
algorithm
  z := z + 1;
end AlgNoMemory;

model EqSame "同じ計算を equation で書くと矛盾する"
  Real y;
equation
  y = 1;
  y = y + 2;
end EqSame;

model Both "同じ変数を equation と algorithm の両方で決める"
  Real y;
equation
  y = 1;
algorithm
  y := 2;
end Both;
```

```modelica
echo(false);
loadFile("c7_alg.mo");
print(checkModel(AlgSeq) + "\n");
simulate(AlgSeq, stopTime = 1, numberOfIntervals = 1);
print("y = " + String(val(y, 1.0)) + ", s = " + String(val(s, 1.0)) + "  (1+4+9+16 = 30)\n");
print(checkModel(AlgNoMemory) + "\n");
simulate(AlgNoMemory, stopTime = 1, numberOfIntervals = 1);
print("z = " + String(val(z, 1.0)) + "  (start 10 に 1 を足した値)\n");
```

```text
Check of AlgSeq completed successfully.
Class AlgSeq has 2 equation(s) and 2 variable(s).
0 of these are trivial equation(s).
y = 3, s = 30  (1+4+9+16 = 30)
Check of AlgNoMemory completed successfully.
Class AlgNoMemory has 1 equation(s) and 1 variable(s).
0 of these are trivial equation(s).
z = 11  (start 10 に 1 を足した値)
```

- `AlgSeq`: `y := 1; y := y + 2;` で `y = 3`。文が**順に**実行されるので、2 つ目の文は 1 つ目の結果を使う。`for` で `s = 1 + 4 + 9 + 16 = 30`。
- `AlgNoMemory`: `z := z + 1` の `z` は、節に入るたびに `start = 10` に初期化されるので、結果は `11`。**時間が進んでも 12、13 と増えない**。
- 同じ内容を `equation` に書くと（`EqSame`: `y = 1; y = y + 2`）、2 本の方程式が矛盾し、過決定になる。`Both` も、同じ `y` を決める方程式が 2 本（algorithm 1 本 ＋ equation 1 本）で、過決定。

```modelica
loadFile("c7_alg.mo");
simulate(EqSame);
getErrorString();
simulate(Both);
getErrorString();
```

```text
true
record SimulationResult
    resultFile = "",
    messages = "Failed to build model: EqSame"
end SimulationResult;
"Error: Too many equations, over-determined system. The model has 2 equation(s) and 1 variable(s).
[c7_alg.mo:23:3-23:12:writable] Warning: Equation 2 (size: 1) y = 2.0 + y is not big enough to solve for enough variables.
  Remaining unsolved variables are:
  Already solved: y
  Equations used to solve those variables:
    Equation 1 (size: 1): y = 1.0
"
record SimulationResult
    resultFile = "",
    messages = "Failed to build model: Both"
end SimulationResult;
"Error: Too many equations, over-determined system. The model has 2 equation(s) and 1 variable(s).
[c7_alg.mo:29:3-29:8:writable] Warning: Equation 2 (size: 1) y = 1.0 is not big enough to solve for enough variables.
  Remaining unsolved variables are:
  Already solved: y
  Equations used to solve those variables:
    Equation 1 (size: 1): algorithm
  y := 2.0;
"
```

---

## 2. 文

| 文 | 書き方 | 備考 |
| --- | --- | --- |
| 代入 | `x := expr;`、`(a, b) := f(x);` | 左辺は `type`・`record`・`connector` の部品（仕様 11.2.1.2 節）。入力変数には代入できない |
| `if` | `if c then … elseif … else … end if;` | 条件は `Boolean` |
| `for` | `for i in range loop … end for;` | 範囲は評価できる式でなくてもよい（`algorithm` 内。仕様 11.2.2 節）。`for i in n-1:-1:1 loop` のように逆順もできる |
| `while` | `while c loop … end while;` | |
| `break`・`return` | `break;`・`return;` | ループを抜ける・関数から戻る（11.2.4・11.2.5 節） |
| `when` | 8 章 | 離散的な更新 |
| `assert`・`terminate` | | `assert` は 3 章 |

- **`if` 方程式と違い、`if` 文の分岐ごとに代入する数は揃えなくてよい**。ただし左辺の変数は条件によらず初期化される（1 節の規則）ので、**代入しない分岐では `start` の値のまま**になる。

```modelica
model IfStmt "代入しない分岐では start の値のまま"
  Real y(start = 5);
  Real n "n:1 の範囲は空";
algorithm
  if time > 100 then
    y := 1;
  end if;
  n := 0;
  for i in 3:1 loop
    n := n + 1;
  end for;
end IfStmt;
```

```modelica
echo(false);
loadFile("c7_if.mo");
simulate(IfStmt, stopTime = 1, numberOfIntervals = 1);
print("y = " + String(val(y, 1.0)) + ", n = " + String(val(n, 1.0)) + "\n");
```

```text
y = 5, n = 0
```

- 条件が偽なので `y` は `start = 5` のまま。`for i in 3:1 loop` は**空の範囲**で、1 回も実行されず `n = 0`（範囲は増加方向のみ。逆順は `3:-1:1`）。

---

## 3. 関数

関数は**専用クラス**（`function`）。宣言は `input`（引数）と `output`（結果）を並べ、本体は 1 つの `algorithm` 節（または `external`）。

```modelica
function Poly "多項式 a0 + a1 x + a2 x^2 を Horner 法で計算"
  input Real[:] a "係数（a[1] が定数項）";
  input Real x;
  output Real y;
protected
  Integer n = size(a, 1);
algorithm
  y := a[n];
  for i in n - 1:-1:1 loop
    y := y * x + a[i];
  end for;
end Poly;

function MinMax "最小値と最大値を返す（複数の出力）"
  input Real[:] v;
  output Real lo = v[1];
  output Real hi = v[1];
algorithm
  for i in 2:size(v, 1) loop
    if v[i] < lo then
      lo := v[i];
    end if;
    if v[i] > hi then
      hi := v[i];
    end if;
  end for;
end MinMax;

function Scale "既定値つきの入力"
  input Real x;
  input Real k = 2;
  output Real y;
algorithm
  y := k * x;
end Scale;

function CountDown "while と break と return"
  input Integer n;
  output Integer steps = 0;
protected
  Integer m = n;
algorithm
  while true loop
    if m <= 0 then
      break;
    end if;
    m := m - 3;
    steps := steps + 1;
  end while;
end CountDown;

function Sine "C の関数を呼ぶ external 関数"
  input Real x;
  output Real y;
external "C" y = sin(x);
end Sine;

model UseFunc
  Real p = Poly({1, 2, 3}, 2) "1 + 2*2 + 3*4 = 17";
  Real lo;
  Real hi;
  Real a = Scale(5) "既定値 k = 2 を使う";
  Real b = Scale(k = 3, x = 5) "名前つき引数";
  Integer c = CountDown(10);
  Real s = Sine(1.0);
equation
  (lo, hi) = MinMax({3, -1, 7, 2});
end UseFunc;
```

```modelica
echo(false);
loadFile("c7_func.mo");
print(checkModel(UseFunc) + "\n");
simulate(UseFunc, stopTime = 1, numberOfIntervals = 1);
print("p = " + String(val(p, 1.0)) + ", lo = " + String(val(lo, 1.0)) + ", hi = " + String(val(hi, 1.0)) + "\n");
print("a = " + String(val(a, 1.0)) + ", b = " + String(val(b, 1.0)) + ", c = " + String(val(c, 1.0)) + ", s = " + String(val(s, 1.0)) + "  sin(1) = " + String(sin(1.0)) + "\n");
```

```text
Check of UseFunc completed successfully.
Class UseFunc has 7 equation(s) and 7 variable(s).
7 of these are trivial equation(s).
p = 17, lo = -1, hi = 7
a = 10, b = 15, c = 4, s = 0.841471  sin(1) = 0.841471
```

- `Poly`: Horner 法の多項式。`p = 1 + 2·2 + 3·4 = 17`。配列の入力 `Real[:] a` の寸法は呼び出しから決まる（`size(a, 1)`）。ループは `n - 1:-1:1` と**逆順**。
- `MinMax`: **複数の出力**。`(lo, hi) = MinMax(...)` と書く（これは**方程式** 2 本として数える。3 章）。出力にも既定値（`= v[1]`）を付けられる。
- `Scale`: **既定値つきの入力**（`k = 2`）。`Scale(5)` は既定値を使い 10、`Scale(k = 3, x = 5)` は**名前つき引数**で 15。位置引数の順序が意味を持つのは、位置で渡すときだけ（仕様 12.1.1・12.4.1 節）。
- `CountDown`: `while true` と `break`。10 から 3 ずつ引いて 0 以下になるまでの回数は 4。
- `Sine`: `external "C" y = sin(x);` で、C 言語の関数を呼ぶ。結果は `sin(1) = 0.841471` と一致。

### 3-1. 関数の制約

仕様 12.2 節の主な制約。

- 公開の要素には `input` か `output` が必要。**入力は読み取り専用**（代入できない）。
- **方程式（`equation`）を持てない**。`initial algorithm` も、`connect` も、`when` 文も持てない。
- `algorithm` 節か `external` のどちらか **1 つだけ**。
- 部品にできるのは `type`・`record`・`function` などだけ（`model`・`block`・`connector` は不可）。

```modelica
function AssignInput
  input Real x;
  output Real y;
algorithm
  x := 2;
  y := x;
end AssignInput;

function WithEquation
  input Real x;
  output Real y;
equation
  y = x;
end WithEquation;

function Unassigned "出力に値を代入しない"
  input Real x;
  output Real y;
algorithm
  // y に代入していない
end Unassigned;

model T1
  Real r = AssignInput(1);
end T1;

model T2
  Real r = WithEquation(1);
end T2;

model T3
  Real r = Unassigned(1);
end T3;

model T4 "引数の数が違う"
  Real r = Scale(1, 2, 3);
end T4;

function Scale
  input Real x;
  input Real k = 2;
  output Real y;
algorithm
  y := k * x;
end Scale;
```

```modelica
loadFile("c7_bad.mo");
checkModel(T1);
getErrorString();
checkModel(T2);
getErrorString();
simulate(T3, stopTime = 1, numberOfIntervals = 1);
getErrorString();
checkModel(T4);
getErrorString();
```

```text
true
""
"[c7_bad.mo:5:3-5:9:writable] Error: Trying to assign to input component x.
"
""
"[c7_bad.mo:9:1-14:17:writable] Error: Function WithEquation has more than one algorithm section or external declaration.
"
record SimulationResult
    resultFile = "T3_res.mat",
    messages = "LOG_SUCCESS       | info    | The initialization finished successfully without homotopy method.
LOG_SUCCESS       | info    | The simulation finished successfully.
"
end SimulationResult;
"[c7_bad.mo:18:3-18:16:writable] Warning: Output parameter y was not assigned a value
"
""
"[c7_bad.mo:36:3-36:26:writable] Error: No matching function found for Scale(/*Integer*/ 1, /*Integer*/ 2, /*Integer*/ 3).
Candidates are:
  Scale(Real x, Real k = 2) => Real
"
```

- `AssignInput`: 入力 `x` への代入は、「入力に代入しようとした」とエラー。
- `WithEquation`: `equation` を書いた関数は拒否された。OpenModelica のメッセージは「アルゴリズム節が複数、または外部宣言」と、原因とは別の文言である（OpenModelica の挙動。メッセージを鵜呑みにせず、関数の本体は `algorithm` だけと確かめる）。
- `Unassigned`: **出力に代入しない**関数は、翻訳は通り、**警告**だけ（`Output parameter y was not assigned a value`）。出力の値は決まらない。
- 引数の数が違う呼び出しは「一致する関数が無い」と、候補を示してエラー。

関数は、方程式の中で呼び出すと**式**として扱われる。関数の中では `der`・`pre`・`edge`・`change`・`reinit`・`sample`・`initial` などの組み込み演算子を使えない（仕様 12.2 節）。

### 3-2. external の概要

`external "C" y = sin(x);` のように、関数の本体を**外部の関数**（C 言語や Fortran など）にできる（仕様 12.9 節）。言語の指定を省くと C。引数と出力の対応を `=` の形で書く。
MSL の多くの関数（`Modelica.Math.sin` など）がこの形で実装されている。この教材では、ライブラリの作り方（ヘッダ・リンク）は扱わない。

> 〔補足〕`pure`／`impure`（12.3 節）、関数の導関数の指定（12.7 節）、関数のインライン化（12.8 節）は、実行していない。カードにしない。

---

## 判断の型

1. **関係式は `equation`、手順は `algorithm`**: 物理の関係は方程式で。反復計算・場合分けの手順（多項式の評価・探索）は関数の `algorithm` で書き、方程式から呼ぶ。
2. **`algorithm` 節に累積を期待しない**: 状態を持つ処理は、状態変数（`der`）か `when` と `pre` で。
3. **複数の値を返すなら、複数の `output`**。位置で受けるか、名前つき引数で入力の順序を気にしない。
4. **既定値は入力に付ける**: 呼び出しが短くなる。変えたいものは名前で渡す。
5. **関数の中で状態を持たない**: 関数は引数だけで結果が決まる（副作用なし）ように書く。

## 落としやすい点

1. **`algorithm` 節で `=` を使う／`equation` 節で `:=` を使う**。
2. **`algorithm` 内の `z := z + 1` が累積すると思う**（毎回 `start` から）。
3. **同じ変数を `equation` と `algorithm` の両方で決める**（過決定）。
4. **関数の入力に代入する**（エラー）。
5. **関数に `equation` を書く**（エラー）。
6. **出力に代入し忘れる**（警告だけで通る）。
7. **位置引数の順序を取り違える**: 名前つき引数なら取り違えない。
8. **`for` の逆順の範囲**（`n - 1:-1:1`。`n:1` は空）。
9. **`if` 文で代入しない分岐を作る**（`start` のまま）。

---

## 事実 → 根拠（仕様の節・URL・実行）

仕様 = Modelica Language Specification 3.7（<https://specification.modelica.org/maint/3.7/>）。OM = OpenModelica 1.27.2。

| 事実 | 根拠 |
| --- | --- |
| `algorithm` 節は文の並びで、入力から出力を計算する。`=` などの方程式は書けない | 仕様 11.1 節 |
| 文は書かれた順に実行され、左辺の変数は実行のたびに初期化される（連続は `start`、離散は `pre`） | 仕様 11.1.2 節。実行：`c7_alg`（`AlgNoMemory`：`z = 11`） |
| N 個の左辺変数を持つ `algorithm` 節は N 本の方程式として数える | 仕様 11.1.2 節・1.2 節 |
| 同じ変数を `equation` と `algorithm` で決めると過決定（OM） | 実行：`c7_alg2`（`Both`・`EqSame`） |
| 文の順序実行（`y := 1; y := y + 2` で 3） | 実行：`c7_alg`（`AlgSeq`） |
| `for`・`while`・`break`・`return`・`if` 文 | 仕様 11.2 節。実行：`c7_func`（`Poly`・`MinMax`・`CountDown`）・`c7_if`（代入しない分岐は `start` のまま、`3:1` は空） |
| 代入の左辺にできるのは `type`・`record`・`operator record`・`connector` の部品 | 仕様 11.2.1.2 節 |
| `function` は専用クラス。`input`・`output`・`algorithm`（または `external`）で書く | 仕様 12.1 節 |
| 入力・出力の宣言の順序が位置引数と複数出力の対応を決める | 仕様 12.1.1 節 |
| 関数の制約（公開要素は `input`/`output`、入力は読み取り専用、方程式・`initial algorithm`・`when` 文を持てない、本体は 1 つ） | 仕様 12.2 節。実行：`c7_bad`（`AssignInput`・`WithEquation`） |
| 既定値つきの入力、名前つき引数、複数の出力の呼び出し | 仕様 12.4・12.4.1・12.4.3 節。実行：`c7_func`（`Scale(5) = 10`、`Scale(k = 3, x = 5) = 15`、`(lo, hi) = ...`） |
| `(lo, hi) = f(...)` は方程式の数に出力の数だけ数える | 仕様 4.8 節（定義 4.4）。実行：`c7_func`（`7 equation(s)`） |
| 出力に代入しない関数は OM で警告 | 実行：`c7_bad`（`Unassigned`） |
| 引数の数が違う呼び出しは OM が候補を示してエラー | 実行：`c7_bad`（`T4`） |
| 関数の中では `der`・`pre`・`edge`・`change`・`reinit`・`sample`・`initial` などは使えない（OM は `der is not allowed in a function` と拒否） | 仕様 12.2 節。実行：`pa7`（関数内の `der`） |
| `external "C"` で C の関数を呼べる | 仕様 12.9 節。実行：`c7_func`（`Sine`：0.841471） |
| `pure`／`impure`・導関数の指定・インライン化 | 〔補足〕実行していない。カードにしない |
