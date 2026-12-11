---
title: 方程式と初期化（equation 節、der、initial equation、start と fixed、方程式と未知数の釣り合い）
order: 3
field: 方程式と初期化
desc: equation 節に書けるもの、der と状態変数、方程式と未知数の数の釣り合い、初期化問題（start・fixed・initial equation・fixed=false のパラメータ）、if 方程式、assert
---

# 方程式と初期化（equation 節、der、initial equation、start と fixed、方程式と未知数の釣り合い）

この章が終わると、次のことができる。

- `equation` 節に書けるものと、書けないもの（文・代入）を言える。
- `der(x)` を使って、1 階の微分方程式を書き、質量ばね減衰器のような 2 階の系を 1 階 2 本で書ける。
- **方程式の数と未知数の数が合っているか**を数えて、足りない・多いを見つけられる。
- 初期値を `start`・`fixed`・`initial equation` のどれで与えるか選び、**初期化問題**が過不足なく決まるかを判断できる。
- `if` 方程式と `assert` を使える。

教材全体での比重は **11%**（教材独自の配分）。仕様 3.7 の 4.8（釣り合い）・8 章（方程式）・8.6（初期化）が中心。例は OpenModelica 1.27.2。

---

## 1. equation 節

`equation` 節は**方程式の並び**で、順序に意味は無い（1 章）。書けるものは次のとおり（仕様 8.3 節）。

| 形 | 例 | 章 |
| --- | --- | --- |
| 等式 | `m * der(v) = F - c * v;` | 3 |
| 複数出力の関数呼び出し | `(a, b) = f(x);` | 7 |
| `for` 方程式 | `for i in 1:n loop ... end for;` | 6 |
| `if` 方程式 | `if cond then ... else ... end if;` | 3 |
| `when` 方程式 | `when cond then ... end when;` | 8 |
| `connect` | `connect(a.p, b.n);` | 4 |
| `assert`・`terminate` | `assert(x < 1, "...");` | 3・8 |

- **`equation` 節に文（`:=` の代入）は書けない**（仕様 8.3 節）。代入は `algorithm` 節（7 章）。
- 宣言に付ける**束縛方程式**（`Real x = 3;`）も方程式 1 本と数える（仕様 8.1 節）。

---

## 2. der と状態変数

`der(x)` は `x` の時間微分。`der(x)` が現れる変数 `x` を**状態変数**と呼ぶ。質量ばね減衰器 `m x'' + c x' + k x = 0` は、位置 `x` と速度 `v` を状態にして 1 階の方程式 2 本で書く。

```modelica
model MassSpringDamper "m x'' + c x' + k x = 0（外力なし）"
  parameter Real m = 1 "質量 [kg]";
  parameter Real c = 0.5 "減衰係数 [N s/m]";
  parameter Real k = 4 "ばね定数 [N/m]";
  Real x(start = 1, fixed = true) "位置 [m]";
  Real v(start = 0, fixed = true) "速度 [m/s]";
equation
  der(x) = v;
  m * der(v) = -c * v - k * x;
end MassSpringDamper;
```

```modelica
echo(false);
loadFile("c3_msd.mo");
print(checkModel(MassSpringDamper) + "\n");
simulate(MassSpringDamper, stopTime = 10, numberOfIntervals = 100, tolerance = 1e-8);
a := 0.5 / (2 * 1);                  // c / (2 m)
wd := sqrt(4 / 1 - a ^ 2);           // 減衰固有角振動数
for t in {2.0, 5.0, 10.0} loop
  print("t=" + String(t) + "  x simulated " + String(val(x, t))
        + "  analytic " + String(exp(-a * t) * (cos(wd * t) + a / wd * sin(wd * t))) + "\n");
end for;
```

```text
Check of MassSpringDamper completed successfully.
Class MassSpringDamper has 2 equation(s) and 2 variable(s).
1 of these are trivial equation(s).
t=2  x simulated -0.466895  analytic -0.466895
t=5  x simulated -0.269075  analytic -0.269075
t=10  x simulated 0.0534595  analytic 0.0534595
```

解析解（劣減衰）は `x(t) = exp(-a t) (cos(wd t) + (a / wd) sin(wd t))`（`a = c / (2 m)`、`wd = sqrt(k / m - a^2)`）。許容誤差 `1e-8` で、`t = 2, 5, 10` の 6 桁が一致した。
`checkModel` は、**方程式 2 本・変数 2 個**（`x` と `v`。`der(x)`・`der(v)` は変数の数に別に数えない）と報告した。

### 2-1. 2 階の導関数 `der(der(x))`

`m x'' = ...` を `der(der(x))` と書きたくなるが、OpenModelica 1.27.2 では次のようになった。

```modelica
model SecondOrder "2 階の導関数を直接書く"
  Real x(start = 1, fixed = true);
  Real v(start = 0, fixed = true);
equation
  der(der(x)) = -4 * x;
  v = der(x);
end SecondOrder;

model SecondOrderOk "v = der(x) を使う形"
  Real x(start = 1, fixed = true);
  Real v(start = 0, fixed = true);
equation
  v = der(x);
  der(v) = -4 * x;
end SecondOrderOk;
```

```modelica
loadFile("c3_der2.mo");
simulate(SecondOrder, stopTime = 1);
getErrorString();
```

```text
true
record SimulationResult
    resultFile = "",
    messages = "Failed to build model: SecondOrder"
end SimulationResult;
"Error: Internal error The model includes derivatives of order > 1 for: x. That is not supported. Adding 'Real dx = der(x);' *might* result in a solvable model
Error: Internal error BackendDAEUtil.replaceDerCall failed for: der(x, 2)
Notification: It was not possible to check the given initialization system for consistency symbolically, because the relevant equations are part of an algebraic loop. This is not supported yet.
（以下略）
```

- OpenModelica は「1 階より高い導関数は未対応。`Real dx = der(x);` を足せば解けるかもしれない」と報告して、モデルを作れなかった（OpenModelica の挙動）。
- `der(der(x))` が仕様で適法かどうかは〔補足〕確かめていない。
- 確実な書き方は、**`v = der(x)` と `der(v) = ...` に分けること**（`SecondOrderOk`）。

```modelica
echo(false);
loadFile("c3_der2.mo");
simulate(SecondOrderOk, stopTime = 1, numberOfIntervals = 10, tolerance = 1e-8);
print("x(1) = " + String(val(x, 1.0)) + "  analytic cos(2) = " + String(cos(2.0)) + "\n");
```

```text
x(1) = -0.416147  analytic cos(2) = -0.416147
```

`x(1) = -0.416147` は `cos(2)` に一致した（`x'' = -4x`、`x(0) = 1`、`x'(0) = 0`）。

---

## 3. 方程式と未知数の釣り合い

シミュレーションできるモデルは、**方程式の数と未知数の数が等しい**。仕様は `model`・`block` に対して次のように数える（4.8 節）。

- **未知数**: `parameter`・`constant` ではない変数のスカラー要素（配列・`record` は要素に展開する）。`x` の宣言 1 個が 1 つの未知数で、`der(x)` は別に数えない（上の `x` と `v` で 2 個）。部品（`model`・`block`）は、その公開コネクタの `input` と `flow` の数だけ未知数に数える（部品の中の変数は部品の側で数える）。
- **方程式**: 局所の方程式（束縛方程式・`connect` 由来を含む）に、**公開の `connector` 部品の `input` と `flow` の数**などを足す。部品の中の方程式は部品の側で数える。
- **局所的に釣り合っている**とは、部品ごとに未知数と方程式の数が同じこと。全部足したものが**大域的に釣り合っている**。仕様は、処理系にこの検査（定数・パラメータの実際の値のもとで）を求める。
- 関数呼び出し・`algorithm`・`when` は、**代入される変数の数**だけ方程式に数える（1 章）。

OpenModelica の `checkModel` は個数を報告するが、**釣り合っていなくても「成功」と言う**。実際に不足・過剰を拒否するのは `simulate`（翻訳）の段階だった。

```modelica
model Under "方程式が足りない"
  Real x;
  Real y;
equation
  x = 2 * y;
end Under;

model Over "方程式が多い"
  Real x;
equation
  x = 1;
  x = 2;
end Over;

model Ok
  Real x;
  Real y;
equation
  x = 2 * y;
  y = 3;
end Ok;
```

```modelica
loadFile("c3_balance.mo");
checkModel(Under);
simulate(Under);
getErrorString();
checkModel(Over);
simulate(Over);
getErrorString();
```

```text
true
"Check of Under completed successfully.
Class Under has 1 equation(s) and 2 variable(s).
0 of these are trivial equation(s)."
record SimulationResult
    resultFile = "",
    messages = "Failed to build model: Under"
end SimulationResult;
"Error: Too few equations, under-determined system. The model has 1 equation(s) and 2 variable(s).
[c3_balance.mo:2:3-2:9:writable] Warning: Variable x does not have any remaining equation to be solved in.
  The original equations were:
  Equation 1: x = 2.0 * y, which needs to solve for y
"
"Check of Over completed successfully.
Class Over has 2 equation(s) and 1 variable(s).
2 of these are trivial equation(s)."
record SimulationResult
    resultFile = "",
    messages = "Failed to build model: Over"
end SimulationResult;
"Error: Too many equations, over-determined system. The model has 2 equation(s) and 1 variable(s).
[c3_balance.mo:12:3-12:8:writable] Warning: Equation 2 (size: 1) x = 2.0 is not big enough to solve for enough variables.
  Remaining unsolved variables are:
  Already solved: x
  Equations used to solve those variables:
    Equation 1 (size: 1): x = 1.0
"
```

- `Under`（方程式 1・未知数 2）は「方程式が足りない（劣決定）」、`Over`（方程式 2・未知数 1）は「方程式が多すぎる（過決定）」。どちらも `checkModel` が個数を出したが `Error` は出ず、**`simulate` がエラーにした**。
- 補足の警告は、方程式が残っていない変数（`Under`）、余る方程式（`Over`）を示す。**メッセージが示す変数は「疑わしい場所」で、書き忘れた場所とは限らない**（`Under` は「`x` に方程式が無い」と言うが、`y` の式の書き忘れとも読める）。個数の差から、**足すか削るか**を自分で決める。

釣り合っているのに解けないモデル（特異・高指数）は 11 章で扱う。

---

## 4. 初期化

シミュレーションの前に、**初期化問題**を解いて、すべての変数の初期値を決める（仕様 8.6 節）。このとき、`der(x)` と `pre(z)` も未知の代数変数として扱う。
たとえば `der(x) = f(x)` が状態 `n` 個と出力 `m` 個なら、通常の解析では `n + m` 個の未知数だが、初期化では導関数が増えて `2n + m` 個になる（仕様 8.6.1 節）。足りない `n` 本を、次のどれかで与える。

1. **`initial equation` 節**（または `initial algorithm`）の方程式。初期時刻だけで成り立つ関係式で、`when` は書けない。
2. **`start` 属性と `fixed = true`**。`x = start` という方程式が初期化に加わる。

`fixed` の既定値は、`parameter`・`constant` で `true`、それ以外の変数で `false`（2 章）。
`fixed = false` の `start` は、**初期推定値**（ソルバが解を探すときの出発点）にすぎず、値を強制しない。

```modelica
model InitStart "start だけ（fixed = false）"
  Real x(start = 1);
equation
  der(x) = -x;
end InitStart;

model InitFixed "start に fixed = true"
  Real x(start = 1, fixed = true);
equation
  der(x) = -x;
end InitFixed;

model InitEq "initial equation で決める"
  Real x;
equation
  der(x) = -x;
initial equation
  x = 2;
end InitEq;

model InitSteady "定常状態から始める"
  parameter Real V = 5;
  Real x;
equation
  der(x) = V - x;
initial equation
  der(x) = 0;
end InitSteady;
```

まず `start` だけの場合（`InitStart`）。

```modelica
loadFile("c3_init.mo");
simulate(InitStart, stopTime = 1, numberOfIntervals = 2);
getErrorString();
```

```text
true
record SimulationResult
    resultFile = "InitStart_res.mat",
    messages = "LOG_SUCCESS       | info    | The initialization finished successfully without homotopy method.
LOG_SUCCESS       | info    | The simulation finished successfully.
"
end SimulationResult;
"Warning: The initial conditions are not fully specified. For more information set -d=initialization. In OMEdit Tools->Options->Simulation->Show additional information from the initialization process, in OMNotebook call setCommandLineOptions(\"-d=initialization\").
"
```

- OpenModelica は **警告**「初期条件が完全には与えられていない」を出したが、`start = 1` を初期値にして続行し、成功した。仕様は、足りない初期方程式を処理系が補ってよい（適切な診断を出す条件つき）と定める（8.6 節。8.6.1 節の注記も同じ）。**警告を放置しない**。補い方は処理系しだい。

4 つの与え方の結果を比べる。

```modelica
echo(false);
loadFile("c3_init.mo");
simulate(InitStart, stopTime = 1, numberOfIntervals = 2);
print("InitStart : x(0) = " + String(val(x, 0.0)) + "\n");
simulate(InitFixed, stopTime = 1, numberOfIntervals = 2);
print("InitFixed : x(0) = " + String(val(x, 0.0)) + ", x(1) = " + String(val(x, 1.0)) + "  analytic " + String(exp(-1.0)) + "\n");
simulate(InitEq, stopTime = 1, numberOfIntervals = 2);
print("InitEq    : x(0) = " + String(val(x, 0.0)) + ", x(1) = " + String(val(x, 1.0)) + "  analytic " + String(2 * exp(-1.0)) + "\n");
simulate(InitSteady, stopTime = 1, numberOfIntervals = 2);
print("InitSteady: x(0) = " + String(val(x, 0.0)) + ", x(1) = " + String(val(x, 1.0)) + "\n");
```

```text
InitStart : x(0) = 1
InitFixed : x(0) = 1, x(1) = 0.367879  analytic 0.367879
InitEq    : x(0) = 2, x(1) = 0.735756  analytic 0.735759
InitSteady: x(0) = 5, x(1) = 5
```

- `InitFixed`: `x(1)` は解析解 `exp(-1)` と一致。
- `InitEq`: `initial equation x = 2` で `x(0) = 2`。`x(1)` は解析解 0.735759 に対して 0.735756（許容誤差 `1e-6` による差）。
- `InitSteady`: `der(x) = 0` を初期方程式にすると、**定常状態から始まる**（`x(0) = V = 5`）。`start` では書けない条件で、物理モデルでよく使う。

### 4-1. 初期条件が多すぎる・矛盾する

```modelica
model InitOver "初期条件が多すぎる"
  Real x(start = 1, fixed = true);
equation
  der(x) = -x;
initial equation
  x = 2;
end InitOver;

model InitConflict "初期条件の矛盾（der(x) = 0 と x = 1）"
  Real x(start = 1, fixed = true);
equation
  der(x) = 5 - x;
initial equation
  der(x) = 0;
end InitConflict;
```

```modelica
loadFile("c3_overinit.mo");
simulate(InitOver);
getErrorString();
simulate(InitConflict);
getErrorString();
```

```text
true
record SimulationResult
    resultFile = "",
    messages = "Simulation execution failed for model: InitOver
LOG_INIT          | error   | The initialization problem is inconsistent due to the following equation: 0 != 1 = 2.0 - x
LOG_STDOUT        | warning | Error in initialization. Storing results and exiting.
|                 | |       | Use -lv=LOG_INIT -w for more information.
"
end SimulationResult;
"Warning: It was not possible to determine if the initialization problem is consistent, because of not evaluable parameters/start values during compile time: x = 2.0 ($START.x = 2.0)
Warning: The initial conditions are over specified. For more information set -d=initialization. In OMEdit Tools->Options->Simulation->Show additional information from the initialization process, in OMNotebook call setCommandLineOptions(\"-d=initialization\").
"
record SimulationResult
    resultFile = "",
    messages = "Simulation execution failed for model: InitConflict
LOG_INIT          | error   | The initialization problem is inconsistent due to the following equation: 0 != -4 = $START.x - x
LOG_STDOUT        | warning | Error in initialization. Storing results and exiting.
|                 | |       | Use -lv=LOG_INIT -w for more information.
"
end SimulationResult;
"Warning: It was not possible to determine if the initialization problem is consistent, because of not evaluable parameters/start values during compile time: x = $START.x (5.0 = $START.x)
Warning: The initial conditions are over specified. For more information set -d=initialization. In OMEdit Tools->Options->Simulation->Show additional information from the initialization process, in OMNotebook call setCommandLineOptions(\"-d=initialization\").
"
```

- `InitOver`: 同じ `x` に `start = 1`（固定）と `x = 2` の 2 本で**過決定**・矛盾。`InitConflict`: `x = 1` に固定しつつ `der(x) = 0`（つまり `x = 5`）を要求。
- どちらも、翻訳時の**警告**（初期条件が過剰）と、実行時の**エラー**（`LOG_INIT`: 初期化問題が矛盾）の両方が出て、実行が止まった。

### 4-2. 初期化で決まるパラメータ

`parameter` に `fixed = false` を付けると、値が**初期化で決まる**パラメータになる。`initial equation` で与える。

```modelica
model FixedFalse "初期化で決まるパラメータ"
  Real x(start = 1, fixed = true);
  parameter Real y0(fixed = false) "初期化の方程式で決まる";
equation
  der(x) = -x;
initial equation
  y0 = 3 * x;
end FixedFalse;
```

```modelica
echo(false);
loadFile("c3_fixedpar.mo");
print(checkModel(FixedFalse) + "\n");
simulate(FixedFalse, stopTime = 1, numberOfIntervals = 2);
print("y0 = " + String(val(y0, 0.0)) + ", x(0) = " + String(val(x, 0.0)) + "\n");
```

```text
Check of FixedFalse completed successfully.
Class FixedFalse has 1 equation(s) and 1 variable(s).
1 of these are trivial equation(s).
y0 = 3, x(0) = 1
```

---

## 5. if 方程式と assert

**`if` 方程式**は、分岐ごとに方程式を持つ。条件が**評価できる式**（パラメータなど。2 章）なら、翻訳時に 1 つの分岐が選ばれ、分岐ごとの方程式の数が違ってもよい。条件が時間で変わる場合は、**どの分岐も同じ数の方程式**を持たなければならない（仕様 8.3.4 節）。`else` を省略した場合は 0 本の分岐とみなす。

```modelica
model IfEq "パラメータの条件の if 方程式"
  parameter Boolean useFriction = true;
  parameter Real mu = 0.3;
  Real v(start = 2, fixed = true);
equation
  if useFriction then
    der(v) = -mu * v;
  else
    der(v) = 0;
  end if;
end IfEq;

model IfBad "条件が時間で変わるのに、分岐ごとの方程式数が違う"
  Real v(start = 2, fixed = true);
  Real w;
equation
  if time > 0.5 then
    der(v) = -v;
    w = 1;
  else
    der(v) = -v;
  end if;
end IfBad;
```

```modelica
loadFile("c3_if.mo");
simulate(IfEq, stopTime = 1, numberOfIntervals = 10, tolerance = 1e-8);
val(v, 1.0);
2 * exp(-0.3);
simulate(IfBad, stopTime = 1);
getErrorString();
```

```text
true
record SimulationResult
    resultFile = "IfEq_res.mat",
    messages = "LOG_SUCCESS       | info    | The initialization finished successfully without homotopy method.
LOG_SUCCESS       | info    | The simulation finished successfully.
"
end SimulationResult;
1.4816364089029264
1.4816364413634358
record SimulationResult
    resultFile = "",
    messages = "Failed to build model: IfBad"
end SimulationResult;
"Error: Too few equations, under-determined system. The model has 1 equation(s) and 2 variable(s).
[c3_if.mo:14:3-14:34:writable] Warning: Variable v does not have any remaining equation to be solved in.
  The original equations were:
  Equation 1: if time > 0.5 then
  w = 1.0
  der(v) = -v
else
  der(v) = -v
end if, which needs to solve for w
"
```

- `IfEq` は `useFriction` が `parameter`。`v(1) = 2 exp(-0.3)` と一致。
- `IfBad` は条件が `time > 0.5` で、分岐の方程式数が 2 と 1。仕様が禁じる形で、`simulate` は劣決定と報告した。
- 条件が時間で変わる `if` 方程式は**イベント**を起こす（8 章）。

**`assert(条件, メッセージ)`** は、条件が偽になったら実行を止める（既定のレベルは `AssertionLevel.error`。仕様 8.3.7 節）。方程式の数には数えない（仕様 4.8 節の定義 4.4）。

```modelica
model Guard "x が 0.5 に達したら assert で止める"
  Real x(start = 0, fixed = true);
equation
  der(x) = 1;
  assert(x < 0.5, "x が 0.5 に達した");
end Guard;
```

```modelica
loadFile("c3_assert.mo");
simulate(Guard, stopTime = 1, numberOfIntervals = 10);
```

```text
true
record SimulationResult
    resultFile = "",
    messages = "Simulation execution failed for model: Guard
LOG_SUCCESS       | info    | The initialization finished successfully without homotopy method.
LOG_ASSERT        | info    | [c3_assert.mo:5:3-5:44:writable]
|                 | |       | The following assertion has been violated at time 0.500000
|                 | |       | ((x < 0.5)) --> \"x が 0.5 に達した\"
LOG_ASSERT        | error   | No event found, but assert was triggered. Throwing now!
"
end SimulationResult;
```

`x` が 0.5 になった時刻に条件が偽になり、実行は止まった。

---

## 判断の型

1. **まず数える**: 未知数（`parameter`・`constant` 以外の変数、`record` や配列は要素ごと）と、方程式（束縛・`connect` 由来を含む）を数える。`checkModel` が出す個数と自分の数を比べる。
2. **足りない／多いときは「何の方程式が書いていないか」を物理で考える**: 保存則・構成式・境界条件・外力・入力。メッセージの変数は手がかりにとどめる。
3. **初期値の与え方**: 状態を指定する物理量なら `start` + `fixed = true`。定常から始めるなら `initial equation der(x) = 0`。どの値を決めるか迷うなら、**状態の数だけ**初期条件を数える。
4. **`start` だけで済ませない**: `fixed = false` の `start` は推定値。警告を出す処理系もある。
5. **2 階の系は、速度を状態にして 1 階 2 本にする**。

## 落としやすい点

1. **`checkModel` が通れば釣り合っていると思う**（OpenModelica は個数を出すだけ。拒否するのは `simulate`）。
2. **`equation` に `:=` を書く**（構文エラー）。
3. **`start` と `initial equation` の二重指定**: `fixed = true` の `start` と、同じ変数への `initial equation`（過決定）。
4. **状態の数より少ない初期条件**（劣決定）。`start` だけで警告が出るのに放置する。
5. **`fixed` の既定の取り違え**（`parameter` は `true`、連続変数は `false`）。
6. **`if` 方程式の分岐で方程式数が違う**（時間で変わる条件のとき）。
7. **`der(der(x))`**（OpenModelica 1.27.2 では翻訳できない）。`v = der(x)` を使う。

---

## 事実 → 根拠（仕様の節・URL・実行）

仕様 = Modelica Language Specification 3.7（<https://specification.modelica.org/maint/3.7/>）。OM = OpenModelica 1.27.2。

| 事実 | 根拠 |
| --- | --- |
| `equation` 節に文（`:=`）は書けない | 仕様 8.3 節。実行：1 章 `c1_assign` |
| 方程式の種類（等式・宣言・修飾・束縛・初期）と、束縛方程式は方程式として扱う | 仕様 8.1 節 |
| 局所の未知数と方程式の数の定義、局所／大域の釣り合い | 仕様 4.8 節（定義 4.3〜4.6） |
| `assert` などの空の関数呼び出しは方程式の数に 0 | 仕様 4.8 節（定義 4.4） |
| 関数呼び出し・`algorithm`・`when` は代入される変数の数だけ方程式に数える | 仕様 1.2 節 |
| `checkModel` が釣り合いの崩れを拒否しない。`simulate` が劣決定・過決定のエラーを出す（**OM の挙動**） | 実行：`c3_balance` |
| 初期化では `der` と `pre` を未知の代数変数にし、通常の `n + m` ではなく `2n + m` を解く | 仕様 8.6 節・8.6.1 節 |
| 初期条件は `initial equation`／`initial algorithm`、`fixed = true` の `start`、連続変数の `pre(vc) = vc` で与える | 仕様 8.6 節 |
| `fixed` の既定は `parameter`・`constant` で `true`、それ以外で `false`。`fixed = false` は初期推定値 | 仕様 8.6 節・4.9.6 節 |
| 初期方程式が足りないとき、処理系は診断つきで補ってよい（`fixed = false` の `start` を `fixed` として扱う、など） | 仕様 8.6 節（8.6.1 節の注記も）。実行：`c3_init`（OM は警告つきで `start` を使った） |
| `initial equation` に `when` は書けない | 仕様 8.6 節 |
| 初期条件の過剰は実行時の初期化エラーになる（**OM の挙動**） | 実行：`c3_overinit` |
| `fixed = false` のパラメータは `initial equation` で決まる | 実行：`c3_fixedpar`（`y0 = 3`） |
| `initial equation der(x) = 0` で定常から始められる | 実行：`c3_init2`（`x(0) = 5`） |
| 質量ばね減衰器の数値は解析解に一致する | 実行：`c3_msd`（`t = 2` で -0.466895 など 3 点） |
| 条件が評価できる式でない `if` 方程式は、各分岐の方程式数が同じでなければならない。`else` なしは 0 本 | 仕様 8.3.4 節。実行：`c3_if`（`IfBad` が劣決定） |
| `v = der(x)` と `der(v) = ...` の形は解析解に一致する | 実行：`c3_der2ok`（`x(1) = -0.416147 = cos 2`） |
| `der(der(x))` は OM 1.27.2 で翻訳できない（**OM の挙動**） | 実行：`c3_der2`。仕様でこれが適法かは〔補足〕：確かめていない |
| `assert` が偽になると実行が止まる（OM の既定） | 実行：`c3_assert` |
