---
title: 方程式ベースのモデリングと Modelica の考え方
order: 1
field: 方程式ベースのモデリングと Modelica の考え方
desc: 因果のない方程式、代入との違い、DAE、フラット化、OpenModelica（omc と .mos スクリプト）の使い方、言語の規則と処理系の挙動の区別
---

# 方程式ベースのモデリングと Modelica の考え方

この章が終わると、次のことができる。

- Modelica の `=` が**代入ではなく方程式**であること、方程式を書く順序に意味が無いことを説明できる。
- 微分方程式（ODE）と、代数方程式を含む **DAE**（微分代数方程式）を Modelica で書ける。
- モデルが**フラット化**されて「変数と方程式の集まり」になる、という見方で、他の章のコードを読める。
- `omc` と `.mos` スクリプトで、モデルの検査（`checkModel`）・シミュレーション（`simulate`）・値の読み出し（`val`）ができる。
- ある挙動が **Modelica 言語の規則**なのか、**OpenModelica の実装**なのかを区別して書ける。

教材全体での比重は **8%**（教材独自の配分）。基準は Modelica 言語仕様 3.7（以下「仕様」）。処理系は **OpenModelica 1.27.2**（`omc`）、標準ライブラリは Modelica Standard Library 4.1.0。
読者は、何らかの言語でプログラムが書け、常微分方程式と基本的な物理を知っている人を想定する。

---

## 1. 因果のない記述

普通の言語では、`y = f(x)` は「右辺を計算して左辺に入れる」命令で、入力と出力が決まっている（**因果がある**）。
Modelica のモデルは、**成り立つべき関係式を並べたもの**で、どの変数を既知にしてどの変数を求めるかは書かない（**因果が無い**、acausal）。求める順序と解き方は、翻訳する処理系が決める。

仕様は、Modelica を「因果のない接続と、数式で決まる部品」を扱う言語と位置づけている（1.1 節）。
また、言語のほぼすべての要素は、最終的に**微分方程式・代数方程式・離散方程式**に写される（序文）。したがって、モデルを書くとは、方程式を書くことだと考えてよい。

### 1-1. 方程式を書く順序には意味が無い

次の 2 つのモデルは、方程式の順序だけが違う。`a = b + 1` は「`a` に `b + 1` を代入する」のではなく、`a` と `b + 1` が等しい、という関係である。

```modelica
model OrderA
  Real a;
  Real b;
equation
  a = b + 1;
  2 * b = 6;
end OrderA;

model OrderB
  Real a;
  Real b;
equation
  2 * b = 6;
  a = b + 1;
end OrderB;
```

```modelica
echo(false);
loadFile("c1_order.mo");
simulate(OrderA, stopTime = 1, numberOfIntervals = 2);
print("OrderA: a = " + String(val(a, 1.0)) + ", b = " + String(val(b, 1.0)) + "\n");
simulate(OrderB, stopTime = 1, numberOfIntervals = 2);
print("OrderB: a = " + String(val(a, 1.0)) + ", b = " + String(val(b, 1.0)) + "\n");
```

```text
OrderA: a = 4, b = 3
OrderB: a = 4, b = 3
```

どちらも `a = 4, b = 3` になった。処理系が方程式を並べ替えて（先に `2 * b = 6` から `b` を求め、次に `a` を求める）解いている。
手続き型の言語で `a = b + 1;` を `b` の確定より前に書くと未初期化の値を読むが、Modelica では起きない。

> 〔言語の規則〕 `equation` 節は方程式の集まりで、順序に意味は無い。`:=`（代入）は `algorithm` 節だけで使う（7 章）。`equation` 節に `:=` を書くと、構文エラーになる。

```modelica
model Bad
  Real x;
equation
  x := 2;
end Bad;
```

```modelica
echo(false);
print(String(loadFile("c1_assign.mo")) + "\n");
print(getErrorString());
```

```text
false
[c1_assign.mo:4:5-4:6:writable] Error: Parse error: Equations can not contain assignments (':='), use equality ('=') instead
```

メッセージは「`equation` に代入は書けない。`=` を使え」という意味である（OpenModelica の文言）。

### 1-2. 最初のモデル: RC 回路

抵抗 R・コンデンサ C・電圧源 V の直列回路で、コンデンサの電圧 `vc` は、キルヒホッフの電圧則と素子の式から `R*C*der(vc) = V - vc` を満たす。`der(vc)` は `vc` の時間微分である。

```modelica
model RC "R と C の直列回路を電圧源 V で駆動する"
  parameter Real R = 1000 "抵抗 [Ω]";
  parameter Real C = 1e-3 "容量 [F]";
  parameter Real V = 5 "電源電圧 [V]";
  Real vc(start = 0, fixed = true) "コンデンサ電圧 [V]";
equation
  R * C * der(vc) = V - vc;
end RC;
```

- `parameter` は、シミュレーション中に変わらない量（2 章）。
- `Real vc(start = 0, fixed = true)` は、初期値を 0 に**固定**する宣言（`fixed = true` の意味は 3 章）。
- `"..."` は説明文字列（コメントではなく、言語の一部。ツールがラベルとして使う）。
- `equation` 節の 1 本の方程式が、未知数 `vc` を決める。

解析解は `vc(t) = V (1 - exp(-t / (R C)))` である（`R*C = 1` 秒）。OpenModelica で検査して、シミュレーションし、解析解と比べた。

```modelica
echo(false);
loadFile("c1_rc.mo");
print(checkModel(RC) + "\n");
simulate(RC, stopTime = 3, numberOfIntervals = 30, tolerance = 1e-8);
for t in {1.0, 3.0} loop
  print("t=" + String(t) + "  simulated " + String(val(vc, t))
        + "  analytic " + String(5 * (1 - exp(-t))) + "\n");
end for;
```

```text
Check of RC completed successfully.
Class RC has 1 equation(s) and 1 variable(s).
1 of these are trivial equation(s).
t=1  simulated 3.1606  analytic 3.1606
t=3  simulated 4.75106  analytic 4.75106
```

- `checkModel` の 2 行目は、**方程式 1 本・未知数 1 個**（`vc`）で、釣り合っていることを示す。釣り合いは 3 章で詳しく扱う。
- 3 行目の「trivial」は OpenModelica が数えた値で、仕様の用語ではない〔補足〕: 数え方の定義は確かめていない。
- 数値は、`t = 1` で 3.1606、`t = 3` で 4.75106 と、解析解に 6 桁まで一致した（許容誤差 `1e-8` を指定した）。
- `simulate` の引数（`stopTime`・`numberOfIntervals`・`tolerance`）は OpenModelica の関数のもの。モデルの側に書く方法は 10 章。

### 1-3. 代数方程式を含むモデル（DAE）

ODE は `der(x) = f(x)` の形で、導関数を左辺に孤立させる。Modelica では、**微分を含まない方程式**（代数方程式）を同じ場所に混ぜて書ける。このような系を DAE という。

```modelica
model DaeEx "代数変数 y を持つ最小の DAE"
  Real x(start = 1, fixed = true);
  Real y;
equation
  der(x) = -x + y;
  y = 0.5 * x;
end DaeEx;
```

`y` は微分が出てこない**代数変数**。方程式が 2 本、未知数が `x`（と `der(x)`）・`y` の 2 個で釣り合う。手で代入すると `der(x) = -x + 0.5 x = -0.5 x` で、`x(t) = exp(-0.5 t)`、`y = 0.5 x` になる。

```modelica
echo(false);
loadFile("c1_dae.mo");
print(checkModel(DaeEx) + "\n");
simulate(DaeEx, stopTime = 2, numberOfIntervals = 20, tolerance = 1e-8);
print("x(2) simulated " + String(val(x, 2.0)) + "  analytic exp(-0.5*2) = " + String(exp(-1.0)) + "\n");
print("y(2) simulated " + String(val(y, 2.0)) + "  analytic 0.5*x    = " + String(0.5 * exp(-1.0)) + "\n");
```

```text
Check of DaeEx completed successfully.
Class DaeEx has 2 equation(s) and 2 variable(s).
0 of these are trivial equation(s).
x(2) simulated 0.367879  analytic exp(-0.5*2) = 0.367879
y(2) simulated 0.18394  analytic 0.5*x    = 0.18394
```

`x(2) = exp(-1) = 0.367879` と一致した。`y` を手で消去する作業を、処理系が肩代わりしている。

### 1-4. 落下

物理の定番を 1 つ。位置 `h` と速度 `v` の 2 つの状態を持つ（1 階の方程式を 2 本書く）。

```modelica
model Fall "空気抵抗なしの落下"
  parameter Real g = 9.81;
  Real h(start = 10, fixed = true) "高さ [m]";
  Real v(start = 0, fixed = true) "速度 [m/s]（上向き正）";
equation
  der(h) = v;
  der(v) = -g;
end Fall;
```

```modelica
echo(false);
loadFile("c1_fall.mo");
print(checkModel(Fall) + "\n");
simulate(Fall, stopTime = 1.4, numberOfIntervals = 14, tolerance = 1e-8);
print("t=1.0: h = " + String(val(h, 1.0)) + "  analytic " + String(10 - 9.81 * 1.0 ^ 2 / 2) + "\n");
print("t=1.0: v = " + String(val(v, 1.0)) + "  analytic " + String(-9.81 * 1.0) + "\n");
print("t=1.4: h = " + String(val(h, 1.4)) + "  analytic " + String(10 - 9.81 * 1.4 ^ 2 / 2) + "\n");
```

```text
Check of Fall completed successfully.
Class Fall has 2 equation(s) and 2 variable(s).
2 of these are trivial equation(s).
t=1.0: h = 5.095  analytic 5.095
t=1.0: v = -9.81  analytic -9.81
t=1.4: h = 0.3862  analytic 0.3862
```

`h(t) = 10 - g t^2 / 2`、`v(t) = -g t` の解析解と一致した（`t = 1.4` で `h` はほぼ 0、地面に近づく）。
このモデルは地面で止まらない。止めるには 8 章の `when` が要る。

---

## 2. フラット化: モデルは「変数と方程式の集まり」になる

仕様は、モデルの意味を「どんなクラスも**フラットな構造**（変数の宣言と方程式の集まり）に変換する規則」で定めている（1.2 節）。主な作業は次の 3 つ。

1. 継承した基底クラスの展開（5 章）。
2. 基底クラス・局所クラス・部品への**パラメータ化**（修飾。5 章）。
3. `connect` 方程式から、接続の方程式を作る（4 章）。

`instantiateModel` は、OpenModelica がフラット化した結果を Modelica のテキストで出す。

```modelica
block Gain "入力に定数をかける"
  parameter Real k = 2 "ゲイン";
  input Real u;
  output Real y;
equation
  y = k * u;
end Gain;

model Flat
  Gain g(k = 3);
  Real x;
equation
  g.u = time;
  x = g.y;
end Flat;
```

```modelica
echo(false);
loadFile("c1_flat.mo");
print(instantiateModel(Flat));
```

```text
class Flat
  parameter Real g.k = 3.0 "ゲイン";
  Real g.u;
  Real g.y;
  Real x;
equation
  g.y = g.k * g.u;
  g.u = time;
  x = g.y;
end Flat;
```

部品 `g` の中の変数が `g.k`・`g.u`・`g.y` と**ドット付きの名前**の変数になり、部品の `equation` が `g.y = g.k * g.u` として、親の方程式と並ぶ。
`k = 3` の修飾が `g.k` の値になっている。**階層はフラット化すれば消え、方程式の集まりだけが残る**。

仕様の付録 B は、フラット化された系を、微分方程式・代数方程式・離散方程式の連立としてまとめる（連続の方程式、イベントでだけ解かれる離散変数、条件式など）。
**仕様はシミュレーションの方法（ソルバ）を定めない。** 定めているのは、シミュレーション結果が「できるだけ満たすべき方程式」である（1.2 節）。

---

## 3. 仕様と処理系の境目

| 事項 | 決めるのは | 内容 |
| --- | --- | --- |
| `=` は方程式、`:=` は代入（`algorithm` 内） | **仕様** | 順序に意味が無い |
| 方程式と未知数の数が合うこと | **仕様**（釣り合ったモデルの規則。3・11 章） | 合わなければ処理系は拒否してよい |
| どの数値解法を使うか | **処理系** | OpenModelica の既定は `dassl`（この環境で確認） |
| 許容誤差・出力間隔の既定値 | **処理系** | OpenModelica: 開始 0・終了 1・許容誤差 `1e-6`・500 区間・結果は `.mat`（この環境で確認） |
| `checkModel` の文言・「trivial」の数 | **処理系** | OpenModelica 1.27.2 のもの |
| `simulate`・`val`・`loadFile` | **処理系**（スクリプト用の API） | 言語の一部ではない |
| どの版の仕様に従うか | **処理系** | OpenModelica 1.27.2 の `--std` の選択肢は `1.x`〜`3.6`・`latest`・`experimental` で、**3.7 は無い**（`omc --help=omc` で確認）。この教材の基準は仕様 3.7 なので、3.7 で新しい点は処理系が未対応のことがある |

この環境で `simulate` を引数なしで呼ぶと、結果のレコードに既定の設定が出る（所要時間の行は省いた）。

```modelica
loadFile("c1_rc.mo");
simulate(RC);
```

```text
true
record SimulationResult
    resultFile = "RC_res.mat",
    simulationOptions = "startTime = 0.0, stopTime = 1.0, numberOfIntervals = 500, tolerance = 1e-6, method = 'dassl', fileNamePrefix = 'RC', options = '', outputFormat = 'mat', variableFilter = '.*', cflags = '', simflags = ''",
    messages = "LOG_SUCCESS       | info    | The initialization finished successfully without homotopy method.
LOG_SUCCESS       | info    | The simulation finished successfully.
"
end SimulationResult;
```

`startTime = 0.0`・`stopTime = 1.0`・`numberOfIntervals = 500`・`tolerance = 1e-6`・`method = 'dassl'`・`outputFormat = 'mat'` が既定。これらは OpenModelica の値で、言語の規則ではない。
`messages` は、初期化とシミュレーションが成功したことを示す。

- 仕様が定める言語の規則は、どの処理系でも同じはずの部分。メッセージ・既定値・API は処理系ごとに違うので、別の処理系へ移るときは書き換えが要る。
- 仕様は、検査を通ることが「初期化できてシミュレーションできる」ことを保証しない、とも書く（1.2 節）。実際に、検査が通ったのに動かないモデルを作れる。

```modelica
model SelfRef
  Real x;
equation
  x = x + 1;
end SelfRef;
```

```modelica
loadFile("c1_x.mo");
checkModel(SelfRef);
simulate(SelfRef);
```

```text
true
"Check of SelfRef completed successfully.
Class SelfRef has 1 equation(s) and 1 variable(s).
1 of these are trivial equation(s)."
record SimulationResult
    resultFile = "",
    messages = "Simulation execution failed for model: SelfRef
LOG_ASSERT        | debug   | Solving non-linear system 2 failed at time=0.
|                 | |       | For more information please use -lv LOG_NLS.
LOG_ASSERT        | info    | simulation terminated by an assertion at initialization
"
end SimulationResult;
```

`x = x + 1` は、どんな `x` でも成り立たない方程式である。それでも `checkModel` は「方程式 1・未知数 1」で成功を返した（個数が合うことしか見ていない）。
`simulate` では**初期化の段階で非線形方程式が解けず**（`Solving non-linear system 2 failed at time=0`）、実行が失敗して結果ファイル名は空になった。11 章で、このような失敗の読み方を扱う。

---

## 4. omc と .mos スクリプトの使い方

OpenModelica のコンパイラ `omc` は、`.mos` というスクリプトを渡せる。1 行ずつ実行される文の並びで、Modelica の文に似た構文である。

```text
omc c1_rc.mos
```

この章で使った主な関数は次のとおり（OpenModelica のスクリプト用 API。言語の一部ではない）。

| 関数 | 働き |
| --- | --- |
| `loadFile("x.mo")` | ファイルを読み込む。成功なら `true`、構文エラーなら `false` |
| `loadModel(Modelica)` | 標準ライブラリを読み込む。9 章 |
| `checkModel(M)` | モデルを検査し、結果のメッセージ（方程式と未知数の数）を文字列で返す |
| `instantiateModel(M)` | フラット化の結果をテキストで返す |
| `simulate(M, stopTime = ..., ...)` | 翻訳して実行ファイルを作り、シミュレーションする。結果ファイル `M_res.mat` を作る |
| `val(x, t)` | 直近のシミュレーション結果から、変数 `x` の時刻 `t` の値を読む |
| `getErrorString()` | 直近のエラー・警告のメッセージ |
| `print(s)` | 文字列を出力する |
| `echo(false)` | 以降、各文の値の自動表示を止める（`print` の出力だけが残る） |

- `simulate` は、作業ディレクトリに C のソース・実行ファイル・結果（`RC_res.mat` など）を**たくさん作る**。作業用のディレクトリで実行し、不要になったら消す。
- `echo(false)` を付けないと、`simulate` の戻り値（結果ファイルの場所・メッセージ・所要時間のレコード）がそのまま出る。
  以降の例で戻り値を表示するときは、長いので**所要時間の行と `simulationOptions` の行を省き**、結果ファイルは名前だけにした。
- `echo(false)` のもとでは、`simulate` の**翻訳の段階のエラーが `getErrorString()` に残らない**ことがあった（この環境）。エラーを読みたい例は `echo(false)` を使わない。
- `loadFile` は、構文エラーでも例外にならず戻り値が `false` になるだけで、理由は `getErrorString()` に溜まる。`false` のときはそれを表示する習慣をつける（1-1 の例）。
- この教材のスクリプトは、`print` で結果を数字だけにして比べている。`val` は `mat` 形式の結果から読む。

---

## 判断の型

1. **関係式を書き下してから、変数を決める**: 「どの量が何と等しいか」を方程式にする。入力と出力の区別は後回しでよい。
2. **解析解があるなら、数値と比べる**: RC・ばね・落下のように手で解ける小さなモデルで、書き方が合っているかを確かめてから大きくする。
3. **未知数と方程式の数を数える**: `checkModel` の 2 行目で、方程式と未知数が同じ数か見る。違えば 3・11 章へ。
4. **「言語の規則」か「処理系の挙動」かを分けて覚える**: 既定のソルバや許容誤差を言語の規則と思わない。
5. **微分は `der(x)`、時間は `time`**: `time` は組み込みの変数（`input Real time(final unit = "s")` と同等。仕様 3.6.7）で、宣言なしにどのモデルでも使える。

## 落としやすい点

1. **`=` を代入だと思う**。`equation` 内の `=` は等号。`x = x + 1` は、どんな `x` でも成り立たない方程式で、検査は通るがシミュレーションの初期化で失敗する（3 節の `c1_x`）。
2. **`equation` 節に `:=` を書く**。構文エラー（1-1）。
3. **方程式の順序を気にする／実行順だと思う**。順序は結果に影響しない（1-1）。
4. **`checkModel` が通ればシミュレーションできると思う**。仕様も保証しない（3 節）。
5. **`simulate` の既定値が言語の既定値だと思う**。区間数 500 や許容誤差 `1e-6` は OpenModelica のもの。
6. **`loadFile` の `false` を見逃す**。後続の `simulate` が「クラスが無い」と別の形で失敗する。`getErrorString()` を見る。
7. **フラット化後の名前を忘れる**。部品の変数は `g.u` のように、結果の変数名として `.` 付きで現れる（`val(g.y, t)` のように読む）。
8. **作業ディレクトリを散らかす**。`simulate` は多数のファイルを作る。

---

## 事実 → 根拠（仕様の節・URL・実行）

仕様 = Modelica Language Specification 3.7（<https://specification.modelica.org/maint/3.7/>）。OM = OpenModelica 1.27.2 で実行。

| 事実 | 根拠 |
| --- | --- |
| Modelica は因果のない接続と数式を扱う言語で、言語要素は微分・代数・離散の方程式に写される | 仕様 1.1 節（introduction）・序文（preface） |
| 意味はフラットな構造への変換規則で定められる。継承の展開・修飾・connect からの方程式生成が主な作業 | 仕様 1.2 節 |
| 仕様はシミュレーション方法を定めず、結果が満たすべき方程式を定める。検査を通っても初期化・シミュレーションできる保証は無い | 仕様 1.2 節 |
| 関数呼び出し・`algorithm`・`when` もフラットな系の中で方程式（の集まり）として数える | 仕様 1.2 節 |
| `equation` 節に文（`:=`）は書けない | 仕様 8.3 節。実行：1-1 の `c1_assign`（OM のメッセージ） |
| 方程式の並べ替えは処理系の仕事（順序は結果に影響しない） | 実行：1-1 の `c1_order`（`a = 4, b = 3` が両方で一致） |
| `time` は組み込みの入力変数（単位は秒） | 仕様 3.6.7 節。実行：`g.u = time`（1-フラット化の例） |
| フラット化で部品の変数は `g.k` のようなドット付きの名前になり、修飾が値になる | 実行：`c1_flat`（`instantiateModel`） |
| フラット化した系の一般形（微分・代数・離散の連立） | 仕様 付録 B |
| RC 回路の数値は解析解に一致する | 実行：`c1_rc`（`t = 1` で 3.1606、`t = 3` で 4.75106） |
| DAE（代数変数 `y`）の数値は解析解に一致する | 実行：`c1_dae`（`x(2) = 0.367879`） |
| 落下の `h`・`v` は解析解に一致する | 実行：`c1_fall`（`h(1) = 5.095`、`v(1) = -9.81`） |
| 既定は `dassl`・許容誤差 `1e-6`・500 区間・出力 `mat`（**OM の事実**） | 実行：`c1_defaults`（`simulate(RC)` の結果レコード） |
| `x = x + 1` は `checkModel` を通るが、初期化で失敗する（**OM の挙動**） | 実行：`c1_x` |
| OM 1.27.2 の `--std` の選択肢に 3.7 は無い（**OM の事実**） | 実行：`omc --help=omc`（`Valid options: 1.x, 2.x, 3.1 … 3.6, latest, experimental`） |
| 「trivial」の数え方 | 〔補足〕定義は確かめていない。カードにしない |
