---
title: 配列（宣言・内包表記・for 方程式・配列関数・配列の部品）
order: 6
field: 配列
desc: 配列の宣言と添字（下限 1）、リテラルと内包表記、配列演算と配列関数、for 方程式と暗黙の範囲、配列の部品と each、配列を使ったモデル（ベクトル ODE・熱伝導・直列回路）
---

# 配列（宣言・内包表記・for 方程式・配列関数・配列の部品）

この章が終わると、次のことができる。

- `Real a[n]`・`Real M[m, n]` を宣言し、リテラル・内包表記・スライスで値を与えられる。
- 配列の演算（`*` と `.*`）と主な配列関数（`size`・`sum`・`fill`・`zeros`・`ones`・`identity`・`linspace`・`cat`・`transpose`）を使える。
- `for` 方程式で、同じ形の方程式を並べて書ける（暗黙の範囲 `for i loop` を含む）。
- 部品の配列を宣言し、`each` を使って修飾し、`connect` を `for` で並べられる。
- 配列の添字・寸法・修飾でよくあるエラーを読める。

教材全体での比重は **8%**（教材独自の配分）。仕様 3.7 の 10 章（と 8.3.2・7.2.5）が中心。例は OpenModelica 1.27.2。

---

## 1. 宣言と添字

配列は 2 つの書き方で宣言する。`Real a[3];` と `Real[3] a;` は同じ意味（仕様 10.1 節の表）。

- **添字は 1 から**始まり、上限は寸法の大きさ。範囲外の添字（`a[0]`・`a[4]`）はエラー。`Boolean` や列挙型で添字を付ける配列もある（仕様 10.1.1 節）。
- 寸法には `parameter Integer` を使える（`Real sq[n]`）。
- `Real x[:]` は寸法が未定の宣言で、**束縛方程式**（`= {1, 2, 3}`）か属性の配列から決まる。**ほかの方程式やアルゴリズムからは決められない**（10.1 節）。
- ベクトルに「行ベクトル」と「列ベクトル」の区別は無い（10.1 節）。

```modelica
model ArrayBasics
  parameter Integer n = 4;
  Real a[3] = {1, 2, 3} "ベクトル（添字は 1 から）";
  Real M[2, 2] = [1, 2; 3, 4] "行列";
  Real sq[n] = {i ^ 2 for i in 1:n} "内包表記";
  Real dot = a * a "内積（ベクトルどうしの * はスカラー）";
  Real had[3] = a .* a "要素ごとの積";
  Real Mv[2] = M * {1, 1} "行列とベクトルの積";
  Real total = sum(sq) "総和";
  Real part[2] = a[2:3] "スライス";
  Real last = a[end] "最後の要素";
  Real z[3] = zeros(3);
  Real lin[5] = linspace(0, 1, 5);
  Integer nn = size(M, 1) "行数";
end ArrayBasics;
```

```modelica
echo(false);
loadFile("c6_basic.mo");
print(checkModel(ArrayBasics) + "\n");
simulate(ArrayBasics, stopTime = 1, numberOfIntervals = 1);
print("sq    = {" + String(val(sq[1], 1.0)) + ", " + String(val(sq[2], 1.0)) + ", " + String(val(sq[3], 1.0)) + ", " + String(val(sq[4], 1.0)) + "}\n");
print("dot   = " + String(val(dot, 1.0)) + "\n");
print("had   = {" + String(val(had[1], 1.0)) + ", " + String(val(had[2], 1.0)) + ", " + String(val(had[3], 1.0)) + "}\n");
print("Mv    = {" + String(val(Mv[1], 1.0)) + ", " + String(val(Mv[2], 1.0)) + "}\n");
print("total = " + String(val(total, 1.0)) + "\n");
print("part  = {" + String(val(part[1], 1.0)) + ", " + String(val(part[2], 1.0)) + "}\n");
print("last  = " + String(val(last, 1.0)) + "\n");
print("lin   = {" + String(val(lin[1], 1.0)) + ", " + String(val(lin[2], 1.0)) + ", " + String(val(lin[3], 1.0)) + ", " + String(val(lin[4], 1.0)) + ", " + String(val(lin[5], 1.0)) + "}\n");
```

```text
Check of ArrayBasics completed successfully.
Class ArrayBasics has 30 equation(s) and 30 variable(s).
14 of these are trivial equation(s).
sq    = {1, 4, 9, 16}
dot   = 14
had   = {1, 4, 9}
Mv    = {3, 7}
total = 30
part  = {2, 3}
last  = 3
lin   = {0, 0.25, 0.5, 0.75, 1}
```

- `{1, 2, 3}` が配列のリテラル、`[1, 2; 3, 4]` が行列（`;` が行の区切り）。
- `{i ^ 2 for i in 1:n}` は**内包表記**（配列構築子の反復子つき形。10.4.1 節）。`sum(i ^ 2 for i in 1:n)` のような**縮約式**も書ける（10.3.4.1 節）。
- **ベクトルどうしの `*` は内積（スカラー）**。要素ごとの積は `.*`（10.6 節）。行列とベクトルの `*` は行列積。
- `a[2:3]` は**スライス**、`a[end]` は最後の要素（10.5.2 節）。

### 1-1. 主な配列関数

| 関数 | 働き |
| --- | --- |
| `size(A, k)`・`size(A)` | `k` 番目の寸法の大きさ・全寸法 |
| `ndims(A)` | 寸法の数 |
| `zeros(n…)`・`ones(n…)`・`fill(s, n…)` | 全要素が 0・1・`s` の配列 |
| `identity(n)`・`diagonal(v)` | 単位行列・対角行列 |
| `linspace(x1, x2, n)` | `x1` から `x2` まで `n` 点の等間隔 |
| `cat(k, A, B, …)` | `k` 番目の寸法に沿って連結 |
| `transpose(A)` | 転置 |
| `sum`・`product`・`min`・`max` | 縮約 |

実行して確かめたもの。

```modelica
model Funcs
  Real f[2, 3] = fill(7, 2, 3);
  Real o[2] = ones(2);
  Real I[2, 2] = identity(2);
  Real Mt[3, 2] = transpose(f);
  Real c[5] = cat(1, {1, 2}, {3, 4, 5});
  Real p = product({1, 2, 3, 4});
  Real mn = min({4, 2, 9});
  Real mx = max({4, 2, 9});
  Integer nd = ndims(f);
  Integer sz = size(f, 2);
  Real x[3](each start = 1, each fixed = true);
equation
  for i loop
    der(x[i]) = -i * x[i];
  end for;
end Funcs;
```

```modelica
echo(false);
loadFile("c6_funcs.mo");
print(checkModel(Funcs) + "\n");
simulate(Funcs, stopTime = 1, numberOfIntervals = 1, tolerance = 1e-8);
print("fill: f[2,3] = " + String(val(f[2,3], 1.0)) + ", identity: I[1,1], I[1,2] = " + String(val(I[1,1], 1.0)) + ", " + String(val(I[1,2], 1.0)) + "\n");
print("transpose: Mt[3,2] = " + String(val(Mt[3,2], 1.0)) + ", cat: c[3] = " + String(val(c[3], 1.0)) + ", c[5] = " + String(val(c[5], 1.0)) + "\n");
print("product = " + String(val(p, 1.0)) + ", min = " + String(val(mn, 1.0)) + ", max = " + String(val(mx, 1.0)) + ", ndims = " + String(val(nd, 1.0)) + ", size(f,2) = " + String(val(sz, 1.0)) + "\n");
print("x[3](1) = " + String(val(x[3], 1.0)) + "  analytic exp(-3) = " + String(exp(-3.0)) + "\n");
```

```text
Check of Funcs completed successfully.
Class Funcs has 31 equation(s) and 31 variable(s).
25 of these are trivial equation(s).
fill: f[2,3] = 7, identity: I[1,1], I[1,2] = 1, 0
transpose: Mt[3,2] = 7, cat: c[3] = 3, c[5] = 5
product = 24, min = 2, max = 9, ndims = 2, size(f,2) = 3
x[3](1) = 0.0497871  analytic exp(-3) = 0.0497871
```

### 1-2. 配列のエラー

```modelica
model SizeMismatch "要素数の違う代入"
  Real a[3] = {1, 2};
end SizeMismatch;

model IndexZero "添字 0（下限は 1）"
  Real a[3] = {1, 2, 3};
  Real b = a[0];
end IndexZero;

model IndexOver "添字が上限を超える"
  Real a[3] = {1, 2, 3};
  Real b = a[4];
end IndexOver;

model FromBinding "寸法を束縛から決める"
  parameter Real k[:] = {1, 2, 3};
  Real y = sum(k);
end FromBinding;
```

```modelica
loadFile("c6_errors.mo");
checkModel(SizeMismatch);
getErrorString();
checkModel(IndexZero);
getErrorString();
checkModel(IndexOver);
getErrorString();
checkModel(FromBinding);
getErrorString();
```

```text
true
""
"[c6_errors.mo:2:3-2:21:writable] Error: Type mismatch in binding 'a = {1.0, 2.0}', expected array dimensions [3], got [2].
"
""
"[c6_errors.mo:7:3-7:16:writable] Error: Subscript '0' for dimension 1 (size = 3) of a is out of bounds.
"
""
"[c6_errors.mo:12:3-12:16:writable] Error: Subscript '4' for dimension 1 (size = 3) of a is out of bounds.
"
"Check of FromBinding completed successfully.
Class FromBinding has 1 equation(s) and 1 variable(s).
1 of these are trivial equation(s)."
""
```

- `SizeMismatch`: 寸法 3 の配列に要素 2 個を代入すると「寸法が違う」エラー。
- `IndexZero`・`IndexOver`: 定数の添字が範囲外なら**翻訳時**にエラー。
- `FromBinding`: `parameter Real k[:] = {1, 2, 3}` は、束縛から寸法が決まる。

---

## 2. for 方程式

`for` 方程式は、**同じ形の方程式を、添字を変えて並べる**。

- `for i in 1:n loop … end for;` の範囲は、`1:n`・`{1, 3, 6}`・`1.0:1.5:5.5`・列挙型など、**評価できる配列の式**（仕様 8.3.2.1 節）。ループ変数に代入はできない。
- 範囲を省いた `for i loop` は、`i` を**添字に使った配列の寸法**から決まる（8.3.2.2 節）。`for i loop x[i] = 2 * y[i]; end for;` は `for i in 1:size(x, 1) loop …` と同じ。
- ループ変数が同名の変数を隠す書き方は、仕様が「やめた方がよい」とする。
- `for` の中には、等式・`connect`・入れ子の `for` を書ける（この章の例）。

### 2-1. ベクトルの ODE と熱伝導

`der(x) = A * x` のように、**配列に対する方程式 1 本**で、要素ごとの方程式を書ける（配列方程式。仕様 10.6.1 節）。

```modelica
model VectorOde "x' = A x（A = [0, 1; -4, 0] は x'' = -4x）"
  parameter Real A[2, 2] = [0, 1; -4, 0];
  Real x[2](start = {1, 0}, each fixed = true) "each: 配列の全要素に同じ値";
equation
  der(x) = A * x;
end VectorOde;

model Rod "1 次元の熱伝導（差分化）：両端の温度を固定"
  parameter Integer N = 5 "節点数";
  parameter Real a = 1 "拡散係数に相当（格子間隔 1）";
  parameter Real TL = 100 "左端の温度";
  parameter Real TR = 0 "右端の温度";
  Real T[N] "温度";
equation
  T[1] = TL;
  T[N] = TR;
  for i in 2:N - 1 loop
    der(T[i]) = a * (T[i - 1] - 2 * T[i] + T[i + 1]);
  end for;
initial equation
  for i in 2:N - 1 loop
    T[i] = 0;
  end for;
end Rod;
```

```modelica
echo(false);
loadFile("c6_loops.mo");
print(checkModel(VectorOde) + "\n");
simulate(VectorOde, stopTime = 1, numberOfIntervals = 10, tolerance = 1e-8);
print("x[1](1) = " + String(val(x[1], 1.0)) + "  analytic cos(2) = " + String(cos(2.0)) + "\n");
print("x[2](1) = " + String(val(x[2], 1.0)) + "  analytic -2 sin(2) = " + String(-2 * sin(2.0)) + "\n");
print(checkModel(Rod) + "\n");
simulate(Rod, stopTime = 40, numberOfIntervals = 10, tolerance = 1e-8);
print("T(40) = {" + String(val(T[1], 40.0)) + ", " + String(val(T[2], 40.0)) + ", " + String(val(T[3], 40.0)) + ", " + String(val(T[4], 40.0)) + ", " + String(val(T[5], 40.0)) + "}\n");
print("定常解 = {100, 75, 50, 25, 0}\n");
```

```text
Check of VectorOde completed successfully.
Class VectorOde has 2 equation(s) and 2 variable(s).
0 of these are trivial equation(s).
x[1](1) = -0.416147  analytic cos(2) = -0.416147
x[2](1) = -1.81859  analytic -2 sin(2) = -1.81859
Check of Rod completed successfully.
Class Rod has 5 equation(s) and 5 variable(s).
2 of these are trivial equation(s).
T(40) = {100, 75, 50, 25, 0}
定常解 = {100, 75, 50, 25, 0}
```

- `VectorOde`: `x'' = -4x`（`x(0) = 1`、`x'(0) = 0`）を状態ベクトルで書いた。`x[1](1) = cos 2`・`x[2](1) = -2 sin 2` の解析解に一致。
- `Rod`: 両端の温度を固定した棒（節点 5 個）。`for` 方程式で内部の節点の方程式を並べ、`initial equation` の `for` で初期値を与える。長時間後に**定常解**（`100, 75, 50, 25, 0` の線形分布）に一致。**境界の `T[1]`・`T[N]` は代数変数**なので、`fixed = true` の `start` を付けると初期化が矛盾する（3 章）。
- `each start = 0` のように、**配列の全要素に同じ値**を与えるときは `each` を付ける（次節）。

---

## 3. 部品の配列と each

`Resistor r[N]` のように、部品も配列にできる。`connect` を `for` の中に並べれば、直列・並列のつなぎ方を `N` に依らず書ける。

```modelica
model Ladder "抵抗を N 個直列につなぐ（配列と for の connect）"
  parameter Integer N = 4;
  ConstantVoltage source(V = 8);
  Resistor r[N](R = {100, 100, 100, 100});
  Ground gnd;
equation
  connect(source.p, r[1].p);
  for i in 1:N - 1 loop
    connect(r[i].n, r[i + 1].p);
  end for;
  connect(r[N].n, source.n);
  connect(source.n, gnd.p);
end Ladder;

model LadderEach "each で全要素に同じ値"
  parameter Integer N = 4;
  ConstantVoltage source(V = 8);
  Resistor r[N](each R = 200);
  Ground gnd;
equation
  connect(source.p, r[1].p);
  for i in 1:N - 1 loop
    connect(r[i].n, r[i + 1].p);
  end for;
  connect(r[N].n, source.n);
  connect(source.n, gnd.p);
end LadderEach;

model NoEach "each を忘れる（スカラーを配列に修飾）"
  Resistor r[3](R = 200);
end NoEach;
```

```modelica
echo(false);
loadFile("c4_circuit.mo");
loadFile("c6_comp.mo");
simulate(Ladder, stopTime = 1, numberOfIntervals = 1);
print("Ladder    : r[1].i = " + String(val(r[1].i, 1.0)) + "  analytic 8/400 = " + String(8 / 400) + "\n");
print("Ladder    : r[2].p.v = " + String(val(r[2].p.v, 1.0)) + "  analytic 8 - 2 = " + String(8 - 2) + "\n");
simulate(LadderEach, stopTime = 1, numberOfIntervals = 1);
print("LadderEach: r[4].i = " + String(val(r[4].i, 1.0)) + "  analytic 8/800 = " + String(8 / 800) + "\n");
print(String(loadFile("c6_comp.mo")) + "\n");
print(checkModel(NoEach) + "\n");
print(getErrorString());
```

```text
Ladder    : r[1].i = 0.02  analytic 8/400 = 0.02
Ladder    : r[2].p.v = 6  analytic 8 - 2 = 6
LadderEach: r[4].i = 0.01  analytic 8/800 = 0.01
true

[c6_comp.mo:30:17-30:24:writable] Notification: From here:
[c4_circuit.mo:19:3-19:26:writable] Error: Non-array modification '200' for array component 'R', possibly due to missing 'each'.
```

- `Ladder`: `R = {100, 100, 100, 100}`（要素ごとの値）。`N = 4` で電流は `8 / 400 = 0.02` A、`r[2].p.v` は 2 つ目の抵抗の入口で `8 - 2 = 6` V。解析解と一致。
- `LadderEach`: `each R = 200` は、**配列の全要素にスカラーの値**を与える。`r[4].i = 8 / 800 = 0.01` A。
- `NoEach`: 配列の部品にスカラーの値を `each` なしで与えると、「`each` が抜けているのでは」とエラー。
- **規則**（仕様 7.2.5 節）: 修飾の値が配列なら、要素数が部品の数と同じでなければならず、**先頭から 1 つずつ割り当てられる**。`each` を付けると、**配列の各要素に同じ値**が入る。
- 配列の部品のコネクタを `connect` すると、`connect(a, b)` は**要素ごと**の接続になる（9.1 節）。寸法は一致していなければならない。

---

## 判断の型

1. **同じ形の方程式は `for`**: 要素の数が `N` で変わるなら、`parameter Integer N` と `for i in 1:N loop`。
2. **配列で書ける式は配列で書く**: `der(x) = A * x`、`y = M * u`（ベクトルと行列の積）。
3. **内積と要素ごとの積を区別する**: `a * b`（ベクトル）はスカラー、`a .* b` は要素ごと。
4. **境界が内部と違うなら、境界の方程式を `for` の外に別に書く**（`T[1] = TL; T[N] = TR`）。
5. **配列の部品に同じ値を渡すなら `each`**、要素ごとに違う値なら配列で渡す。
6. **配列の初期条件は `initial equation` の `for`**（`start` の配列でもよい）。

## 落としやすい点

1. **添字は 1 から**（`a[0]` は誤り）。
2. **`a * b` を要素ごとの積だと思う**（ベクトルどうしは内積）。
3. **`each` を付け忘れる**: スカラーを配列の部品へ渡すとエラー。
4. **要素数が合わない代入**（`Real a[3] = {1, 2}`）。
5. **境界の変数に `fixed = true` を付ける**: 代数変数に初期条件を二重に与える（3 章）。
6. **`for` の範囲が評価できない式**（変数に依存。仕様 8.3.2.1 節）。
7. **`x[:]` の寸法を方程式から決めようとする**: 決められるのは束縛か属性の配列だけ（仕様）。
8. **ベクトルを行ベクトルと列ベクトルに分けて考える**: Modelica にその区別は無い。

---

## 事実 → 根拠（仕様の節・URL・実行）

仕様 = Modelica Language Specification 3.7（<https://specification.modelica.org/maint/3.7/>）。OM = OpenModelica 1.27.2。

| 事実 | 根拠 |
| --- | --- |
| 配列の宣言の 2 形式。ベクトルに行・列の区別は無い | 仕様 10.1 節 |
| `[:]` の寸法は、束縛方程式か属性の配列から決まり、他の方程式・アルゴリズムからは決まらない | 仕様 10.1 節 |
| 添字の下限は 1、上限は寸法の大きさ。`Boolean`・列挙型の添字もある | 仕様 10.1.1 節 |
| 範囲外の定数添字は翻訳時のエラー（OM のメッセージ） | 実行：`c6_errors`（`IndexZero`・`IndexOver`） |
| 寸法の違う代入はエラー（OM のメッセージ） | 実行：`c6_errors`（`SizeMismatch`） |
| 束縛から寸法が決まる | 実行：`c6_errors`（`FromBinding`） |
| 配列関数（`size`・`ndims`・`zeros`・`ones`・`fill`・`identity`・`linspace`・`cat`・`transpose`・`sum`・`product`・`min`・`max`） | 仕様 10.3 節。実行：`c6_basic`・`c6_funcs` |
| 配列構築子の反復子（内包表記）と縮約式 | 仕様 10.4.1・10.3.4.1 節。実行：`c6_basic`（`sq = {1, 4, 9, 16}`、`total = 30`） |
| ベクトルどうしの `*` は内積、`.*` は要素ごと、行列とベクトルの `*` は行列積 | 仕様 10.6 節。実行：`c6_basic`（`dot = 14`、`had = {1, 4, 9}`、`Mv = {3, 7}`） |
| スライス `a[2:3]` と `a[end]` | 仕様 10.5・10.5.2 節。実行：`c6_basic` |
| `for` 方程式の範囲は評価できる式。ループ変数は代入できない | 仕様 8.3.2.1 節 |
| 範囲を省いた `for i loop` は、添字から範囲が決まる | 仕様 8.3.2.2 節。実行：`c6_funcs`（`x[3](1) = exp(-3)`） |
| 配列方程式 `der(x) = A * x` | 仕様 10.6.1 節。実行：`c6_loops`（`VectorOde` が解析解と一致） |
| 熱伝導の差分モデルが定常解に収束する | 実行：`c6_loops`（`Rod`：`{100, 75, 50, 25, 0}`） |
| `each` は配列の全要素に同じ修飾を与える。配列の修飾の値は先頭から割り当てられ、要素数は一致 | 仕様 7.2.5 節。実行：`c6_comp`（`LadderEach`・`NoEach`） |
| 配列のコネクタの `connect` は要素ごと。寸法は一致が必要 | 仕様 9.1 節。実行：`c6_comp`（`Ladder`：電流 0.02） |
