---
title: クラスと宣言（model・block・connector・record・type・package、変数の種類と型）
order: 2
field: クラスと宣言
desc: 専用クラス（model・block・connector・record・type・package・function）の制約、変数の種類（parameter・constant・discrete・連続）、組み込みの型と属性、列挙、単位 SI の型、public と protected、宣言の順序
---

# クラスと宣言（model・block・connector・record・type・package、変数の種類と型）

この章が終わると、次のことができる。

- クラスの種類（`model`・`block`・`connector`・`record`・`type`・`package`）を、**何を書いてよいか**で使い分けられる。
- `parameter`・`constant`・連続変数・離散変数を区別し、どれにどんな式を書けるかを説明できる。
- `Real`・`Integer`・`Boolean`・`String`・列挙型と、その属性（`start`・`fixed`・`min`・`max`・`unit`・`nominal`）を使える。
- 標準ライブラリの単位つきの型（`Modelica.Units.SI.*`）を使い、単位の不一致を見つけられる。
- `public`／`protected` と、宣言の順序の規則を知っている。

教材全体での比重は **10%**（教材独自の配分）。仕様 3.7 の 4 章が中心。例は OpenModelica 1.27.2、標準ライブラリは MSL 4.1.0。

---

## 1. 専用クラス

`model` は「普通のモデルを書くクラス」で、方程式・部品・パラメータを何でも書ける。それ以外のクラスは、`class`（制約なし）に**制約**と**機能**を足したもの、と仕様は説明する（4.7 節）。

| 種類 | 書いてよいもの | 主な制約・特徴（仕様 4.7 節） |
| --- | --- | --- |
| `model` | 何でも | 普通のモデリング用 |
| `block` | `model` と同じ | 公開の `connector` 部品の変数（`parameter`・`constant` を除く）には `input` か `output` が要る。ブロック線図の因果を表す |
| `connector` | 変数・`connector`・`record`・`type` の部品 | `equation`・`algorithm`・`protected` 節は書けない。`connect` の引数にできる。`inner`／`outer` は付けられない |
| `record` | 公開の変数（`record`・`type` の部品）だけ | 方程式・アルゴリズム・`protected` は書けない。`input`・`output`・`flow` などの接頭辞は付けられない。**構成関数**が暗黙に使える |
| `type` | 組み込みの型・列挙・それらの配列・`type` の拡張だけ | 値の型に別名や属性を付ける |
| `package` | クラスの宣言と**定数**だけ | `import` が使える（9 章） |
| `function` | 7 章 | 入力・出力があり、`external` を書ける |

使ってみる。

```modelica
record Point "データだけを持つクラス"
  Real x;
  Real y;
end Point;

block Integrator "block: 入出力の向きが決まった部品"
  input Real u;
  output Real y(start = 0, fixed = true);
equation
  der(y) = u;
end Integrator;

package Const "package: クラスと定数だけを入れる"
  constant Real g = 9.81;
end Const;

model Demo
  Point p(x = 1, y = 2);
  Point q = Point(3, 4) "record 構成関数で作る";
  Integrator integ;
  Real w = Const.g * p.x;
equation
  integ.u = q.x + q.y;
end Demo;
```

```modelica
echo(false);
loadFile("c2_special.mo");
print(instantiateModel(Demo));
print(checkModel(Demo) + "\n");
simulate(Demo, stopTime = 2, numberOfIntervals = 4);
print("integ.y(2) = " + String(val(integ.y, 2.0)) + "  (u = 7 なので 14)\n");
print("w = " + String(val(w, 2.0)) + "\n");
```

```text
class Demo
  Real p.x = 1.0;
  Real p.y = 2.0;
  Real q.x = 3.0;
  Real q.y = 4.0;
  Real integ.u;
  Real integ.y(start = 0.0, fixed = true);
  Real w = 9.81 * p.x;
equation
  der(integ.y) = integ.u;
  integ.u = q.x + q.y;
end Demo;
Check of Demo completed successfully.
Class Demo has 7 equation(s) and 7 variable(s).
5 of these are trivial equation(s).
integ.y(2) = 14  (u = 7 なので 14)
w = 9.81
```

- `Point` は `record`。`Point(3, 4)` のように、フィールドの順に値を渡して作る（record 構成関数）。
- フラット化すると、`record` の部品も `p.x` のように 1 つずつの変数になる。
- `Integrator` は `block`。`u` が `input`、`y` が `output`。`y` の `start = 0, fixed = true` が初期値（3 章）。
- `Const` は `package`。クラスの外から `Const.g` のように定数を参照できる。
- `integ.u` は方程式で与えた。**部品の `input` の値は、使う側が決める**（修飾 `Integrator integ(u = 7)` の形でも与えられる。仕様 4.4.2.2 節の例）。

### 1-1. 制約は、処理系が必ず守らせるわけではない

仕様が禁止していても、OpenModelica 1.27.2 の `checkModel` が拒否しないものがあった。

```modelica
record RecEq
  Real a;
equation
  a = 1;
end RecEq;

connector ConEq
  Real v;
equation
  v = 0;
end ConEq;

package PkgVar
  Real x = 1;
end PkgVar;

connector Pin
  Real v;
  flow Real i;
end Pin;

block BlockBad
  Pin p;
end BlockBad;

model UseRec
  RecEq r;
end UseRec;

model UseCon
  ConEq c;
end UseCon;

model UsePkg
  Real y = PkgVar.x;
end UsePkg;

model UseBlock
  BlockBad b;
end UseBlock;
```

```modelica
echo(false);
loadFile("c2_restrict.mo");
print(getErrorString());
print("--- UseRec\n");   print(checkModel(UseRec) + "\n");   print(getErrorString());
print("--- UsePkg\n");   print(checkModel(UsePkg) + "\n");  print(getErrorString());
print("--- UseBlock\n"); print(checkModel(UseBlock) + "\n"); print(getErrorString());
```

```text
--- UseRec
Check of UseRec completed successfully.
Class UseRec has 1 equation(s) and 1 variable(s).
1 of these are trivial equation(s).
--- UsePkg
Check of UsePkg completed successfully.
Class UsePkg has 1 equation(s) and 1 variable(s).
1 of these are trivial equation(s).
--- UseBlock
Check of UseBlock completed successfully.
Class UseBlock has 1 equation(s) and 2 variable(s).
1 of these are trivial equation(s).
```

- `RecEq`（`record` に `equation`）・`PkgVar`（`package` に変数）・`BlockBad`（`block` に `input`／`output` のない `connector`）は、仕様では**許されない**が、この環境では**検査を通った**。
- 一方、`connector` に `flow` が無いこと（`ConEq`）は 4 章の「ポテンシャル変数と流れ変数の数の一致」の警告になった（実行結果は 4 章）。
- 教訓: 「通った」＝「仕様で正しい」ではない。専用クラスの制約は、**仕様のとおりに覚えておく**。また、処理系の指定（`--std`・`--strict`）は処理系固有である。〔補足〕この環境の `omc --help` は `--std` に 3.6 までしか並べておらず、3.7 を指定する手段は確かめていない。

---

## 2. 変数の種類（variability）

宣言の前に付く `parameter`・`constant`・`discrete` を**可変性の接頭辞**と呼ぶ（仕様 4.4.3 節）。時間とともにどう変わるかを決める。

| 種類 | 宣言 | 値の変わり方 | 値の決め方 |
| --- | --- | --- | --- |
| 定数 | `constant` | シミュレーション中も、初期化でも変わらない（翻訳時に決まる） | 宣言の式か修飾で与える（**必須**。4.5.1） |
| パラメータ | `parameter` | シミュレーション中は変わらない | 宣言の式・修飾・`initial equation` |
| 離散時間 | `discrete`、または `Integer`・`Boolean`・`String`・列挙の変数 | **イベントの時刻にだけ**変わる | `when` の中での代入・方程式（8 章） |
| 連続時間 | 接頭辞なしの `Real` | 連続に変わり、不連続に飛ぶこともある | 方程式 |

- `Integer`・`Boolean`・`String`・列挙の変数は、**連続時間にできない**。何も付けなくても離散時間（仕様 4.5.3 節）。
- 離散時間の変数には `der` を使えない（4.5.3 節）。
- `discrete Real` は、`when` の中で代入（または方程式）で値を決めなければならない（4.5.3 節）。
- パラメータの式は、定数・パラメータ（と評価できる式）から成る**パラメータ式**でなければならず、連続変数に依存できない（仕様 3.8.4 節。下の実行）。

```modelica
model Kinds "変数の種類"
  constant Real g = 9.81 "重力加速度 [m/s2]";
  parameter Real m = 2 "質量 [kg]";
  parameter Real W = m * g "重さ [N]（パラメータ同士の式）";
  Real x(start = 0, fixed = true) "連続時間の変数";
  Integer n "整数（離散時間）";
  Boolean big "真偽（離散時間）";
equation
  der(x) = W;
  n = integer(floor(x));
  big = x > 30;
end Kinds;
```

```modelica
echo(false);
loadFile("c2_kinds.mo");
print(instantiateModel(Kinds));
print(checkModel(Kinds) + "\n");
simulate(Kinds, stopTime = 2, numberOfIntervals = 4);
print("x(2) = " + String(val(x, 2.0)) + "  n(2) = " + String(val(n, 2.0)) + "  W*2 = " + String(2 * 9.81 * 2) + "\n");
```

```text
class Kinds "変数の種類"
  constant Real g = 9.81 "重力加速度 [m/s2]";
  parameter Real m = 2.0 "質量 [kg]";
  parameter Real W = m * 9.81 "重さ [N]（パラメータ同士の式）";
  Real x(start = 0.0, fixed = true) "連続時間の変数";
  Integer n "整数（離散時間）";
  Boolean big "真偽（離散時間）";
equation
  der(x) = W;
  n = integer(floor(x));
  big = x > 30.0;
end Kinds;
Check of Kinds completed successfully.
Class Kinds has 3 equation(s) and 3 variable(s).
1 of these are trivial equation(s).
x(2) = 39.24  n(2) = 39  W*2 = 39.24
```

- `W = m * g` は、パラメータ同士の式で、**フラット化のときに `constant` の `g` が値に置き換わった**（`m * 9.81`）。定数は翻訳時の値で、変数として残らない。
- `x` は `der(x) = W` を満たして `W * t = 39.24`（t = 2）に一致した。
- `n`・`big` は離散時間の変数（接頭辞なし）。方程式の右辺が連続の `x` でも、値が変わるのはイベントのときだけである。

### 2-1. 種類の取り違え

```modelica
model ParamBad
  Real x(start = 1, fixed = true);
  parameter Real p = x * 2 "パラメータを連続変数で定義している";
equation
  der(x) = -x;
end ParamBad;

model ConstBad
  constant Real c "値を与えていない定数";
  Real y = c;
end ConstBad;

model ParamNoValue
  parameter Real q "値を与えていないパラメータ";
  Real x(start = 0, fixed = true);
equation
  der(x) = q;
end ParamNoValue;
```

```modelica
echo(false);
loadFile("c2_param.mo");
print("--- ParamBad\n");
simulate(ParamBad, stopTime = 1, numberOfIntervals = 2);
print(getErrorString());
print("--- ConstBad\n");
simulate(ConstBad, stopTime = 1, numberOfIntervals = 2);
print(getErrorString());
print("--- ParamNoValue\n");
simulate(ParamNoValue, stopTime = 1, numberOfIntervals = 2);
print(getErrorString());
```

```text
--- ParamBad
[c2_param.mo:3:3-3:81:writable] Error: Component p of variability parameter has binding 'x * 2' of higher variability continuous.
--- ConstBad
[c2_param.mo:9:3-9:51:writable] Error: Constant 'c' has no value.
--- ParamNoValue
[c2_param.mo:14:3-14:61:writable] Error: Parameter q has neither value nor start value, and is fixed during initialization (fixed=true).
```

- `ParamBad`: `parameter` の式に連続変数 `x` を使うと、**可変性が高い式への束縛**でエラー（仕様の可変性の規則。OpenModelica のメッセージ）。
- `ConstBad`: `constant` に値が無いと、使うときにエラー。
- `ParamNoValue`: `parameter` に値も `start` も無いと、`fixed = true`（パラメータの既定）なので値が決まらず、**`simulate` の段階で**エラー。`checkModel` は通った（この環境）。

パラメータに値を与える方法は 3 つある。宣言の式（`parameter Real p = 2;`）、使う側の修飾（5 章）、`initial equation`（3 章。`fixed = false` にして初期化で決める）。

---

## 3. 組み込みの型と属性

組み込みの型は `Real`・`Integer`・`Boolean`・`String`・列挙型（仕様 4.9 節）。型には**属性**があり、`Real x(start = 1, unit = "m")` のように宣言のすぐ後ろの括弧で与える（これも**修飾**。5 章）。

| 属性 | 型 | 意味 |
| --- | --- | --- |
| `start` | すべて | 初期値（`fixed` によって「必須の値」か「初期推定値」） |
| `fixed` | すべて | `true` なら `start` を満たすよう初期化を強制する。**既定は `parameter`・`constant` で `true`、それ以外は `false`**（仕様 4.9.1 節） |
| `min`・`max` | `Real`・`Integer`・列挙 | 値の範囲。範囲を外れると表明（`assert`）に当たるとされる |
| `unit`・`displayUnit` | `Real` | 方程式の中で使う単位と、表示に使う既定の単位（文字列） |
| `quantity` | `Real`・`Integer` ほか | 物理量の名前。接続の整合に使う（4 章） |
| `nominal` | `Real` | 値の代表的な大きさ。許容誤差のスケールに使う。**既定値は無い**（4.9.6 節） |
| `stateSelect` | `Real` | 状態変数の選択の指定（11 章） |

- `Integer` の範囲の目安は 32 ビットの符号つき整数（仕様 4.9.2 節の推奨）。
- 列挙型は `type Mode = enumeration(idle, run, fault);` と宣言し、`Mode.run` のように参照する。リテラルの**順序**に意味があり、`Integer` への変換に使われる（仕様 4.9.5 節）。

```modelica
type Mass = Real(unit = "kg", min = 0) "質量";
type Mode = enumeration(idle "停止", run "運転", fault "異常");

model Decl
  parameter Mass m = 2;
  Mode mode = Mode.run;
  String label = "unit-1";
  Real a = b + 1 "b は後ろで宣言されている";
  Real b = 4;
protected
  Real hidden = 7;
end Decl;

model Outside
  Decl d;
  Real y = d.hidden;
end Outside;
```

```modelica
echo(false);
loadFile("c2_types.mo");
print(getErrorString());
print(instantiateModel(Decl));
simulate(Decl, stopTime = 1, numberOfIntervals = 2);
print("a = " + String(val(a, 1.0)) + ", b = " + String(val(b, 1.0)) + ", mode = " + String(val(mode, 1.0)) + "\n");
print("--- Outside\n");
print(checkModel(Outside) + "\n");
print(getErrorString());
```

```text
class Decl
  parameter Real m(unit = "kg", min = 0.0) = 2.0;
  enumeration(idle, run, fault) mode = Mode.run;
  String label = "unit-1";
  Real a = b + 1.0 "b は後ろで宣言されている";
  Real b = 4.0;
  protected Real hidden = 7.0;
end Decl;
a = 5, b = 4, mode = 2
--- Outside

[c2_types.mo:11:3-11:18:writable] Error: Illegal access of protected element hidden.
[c2_types.mo:16:3-16:20:writable] Error: Variable d.hidden not found in scope Outside.
```

- `type Mass = Real(unit = "kg", min = 0)` は、`Real` に属性を付けた**短いクラス宣言**。使う側の `parameter Mass m` には、その属性がそのまま付く（フラット化の結果の 1 行目）。
- `Real a = b + 1` は、`b` の宣言より**前**に書いてよい。`a = 5, b = 4` になった。仕様は、変数もクラスも**宣言の前に使える**と定める（4.3 節）。順序が意味を持つのは、引数の位置・複数出力の位置・外部関数に渡す `record`・列挙のリテラルの順だけ。
- `mode = 2` は、`Mode.run` が 2 番目のリテラルであること（`val` は列挙を番号で返す。OpenModelica）。
- `protected` の要素 `hidden` は、**ドット付きでは外から読めない**（`d.hidden` は仕様が禁止。OpenModelica は「Illegal access of protected element」）。

### 3-1. `min`・`max` と単位

`min` に反したとき、仕様は「値が範囲外」という `assert` が成り立たなければならない、という形で書く（4.9.1 節）。OpenModelica では次のようになった。

```modelica
model MinMax
  parameter Real m(min = 0) = -1 "質量（負にはできない）";
  Real x(min = 0) "最小値付きの変数";
equation
  der(x) = -1;
initial equation
  x = 0.5;
end MinMax;
```

```modelica
loadFile("c2_min.mo");
simulate(MinMax, stopTime = 1, numberOfIntervals = 10);
```

```text
true
record SimulationResult
    resultFile = "MinMax_res.mat",
    simulationOptions = "startTime = 0.0, stopTime = 1.0, numberOfIntervals = 10, tolerance = 1e-6, method = 'dassl', fileNamePrefix = 'MinMax', options = '', outputFormat = 'mat', variableFilter = '.*', cflags = '', simflags = ''",
    messages = "LOG_ASSERT        | warning | [c2_min.mo:2:3-2:69:writable]
|                 | |       | The following assertion has been violated at time 0.000000
|                 | |       | ((m >= 0.0)) --> \"Variable violating min constraint: 0.0 <= m, has value: -1\"
LOG_SUCCESS       | info    | The initialization finished successfully without homotopy method.
LOG_ASSERT        | info    | [c2_min.mo:3:3-3:45:writable]
|                 | |       | The following assertion has been violated at time 0.600000
|                 | |       | ((x >= 0.0)) --> \"Variable violating min constraint: 0.0 <= x, has value: -0.1\"
LOG_SUCCESS       | info    | The simulation finished successfully.
"
end SimulationResult;
```

- パラメータ `m = -1` は `min = 0` に反するが、**警告**（`LOG_ASSERT | warning`）が出ただけで、シミュレーションは成功した。
- `x` は 0.6 秒で `-0.1` になり `min` を割ったが、これも `info` 扱いの報告だけで続行した。
- つまり OpenModelica の `min`・`max` は、**この環境の既定では実行を止めない**（OpenModelica の挙動）。範囲を保証したい場合は、方程式側（`max`・`if`・`assert`）で守る必要がある。

単位は、MSL の `Modelica.Units.SI`（4.1.0 では、以前の `Modelica.SIunits` の代わり）の型で与える。

```modelica
model Units
  import SI = Modelica.Units.SI;
  SI.Length l = 2 "長さ";
  SI.Time t0 = 4 "時間";
  SI.Velocity v = l / t0;
  Real bad = l + t0 "単位の違う量を足している";
end Units;
```

```modelica
echo(false);
loadModel(Modelica);
loadFile("c2_units.mo");
print(getErrorString());
print(instantiateModel(Units));
print(checkModel(Units) + "\n");
print(getErrorString());
```

```text
class Units
  Real l(quantity = "Length", unit = "m") = 2.0 "長さ";
  Real t0(quantity = "Time", unit = "s") = 4.0 "時間";
  Real v(quantity = "Velocity", unit = "m/s") = l / t0;
  Real bad = l + t0 "単位の違う量を足している";
end Units;
Check of Units completed successfully.
Class Units has 4 equation(s) and 4 variable(s).
2 of these are trivial equation(s).
[c2_units.mo:6:3-6:59:writable] Warning: The following equation is INCONSISTENT due to specified unit information: bad = l + t0
Warning: The units of following sub-expressions need to be equal:
- sub-expression "l" has unit "m"
- sub-expression "t0" has unit "s"
```

- `SI.Length` は `Real(quantity = "Length", unit = "m")` で、`SI.Velocity` は `unit = "m/s"` と**フラット化で単位が付く**。`import SI = ...` は `model` の**中**に書く（`import` はクラスの中の要素。ファイルの先頭に書くと構文エラーになった）。
- `l + t0`（m と s の和）に対して OpenModelica は **単位の不整合の警告**を出し、検査は成功した。**仕様の 19 章は単位式の書式を定めるもの**で、不整合を拒否する規則を言語の側で定めるものではない〔補足〕: 検査の義務の有無は確かめていない。単位の不整合の警告は OpenModelica の機能とだけ覚える。

---

## 4. `public`・`protected` と `final`

- 既定は `public`。`protected` の節に宣言した要素は、**ドット付きで外から読めず、修飾もできない**（仕様 4.1 節。上の `d.hidden`）。クラスの中では `hidden` と書けば使える。
- `final` を付けた要素は、後から修飾で変えられない（5 章）。

---

## 判断の型

1. **データの束か**: 方程式が要らず、値の組だけなら `record`。
2. **物理的な接続点か**: 接続の相手と共有する変数なら `connector`（4 章）。ブロック線図の信号なら `input`／`output` つきの `connector`（`RealInput` など）。
3. **入出力が決まった計算か**: 因果の決まったブロックなら `block`。向きを決めたくない物理モデルなら `model`。
4. **変わらない量か**: コンパイル時に決まれば `constant`、使う人が変えたければ `parameter`。
5. **イベントでだけ変わるか**: `Integer`・`Boolean` などと、`discrete Real`。連続に変わるなら接頭辞なしの `Real`。
6. **型に単位を持たせる**: 物理量は `Real` ではなく `SI.*` の型で宣言し、方程式の次元を見やすくする。
7. **属性の書き分け**: 初期値は `start`（強制するなら `fixed = true`）、範囲は `min`／`max`（ただし実行は止まらないことがある）。

## 落としやすい点

1. **`parameter` の式に連続変数を使う**（エラー）。
2. **`constant` に値を与えない**（エラー）。`parameter` に値も `start` も無いと `simulate` で失敗する。
3. **`record` や `connector` に `equation` を書く**（仕様違反。この環境の `checkModel` は通ってしまうことがある）。
4. **`package` の中に変数を置く**（仕様では定数だけ）。
5. **`block` の `connector` に `input`／`output` を付け忘れる**（仕様違反）。
6. **`min`／`max` が実行を止めると思う**（OpenModelica では報告だけ）。
7. **`Integer`・`Boolean` を連続変数のつもりで使う**（離散時間で、`der` は使えない）。
8. **`fixed` の既定を取り違える**: `parameter` は `true`、連続変数は `false`（3 章）。
9. **`import` をファイルの先頭に書く**（クラスの中に書く。9 章）。
10. **`protected` の要素を `a.x` で読む**（仕様が禁止）。

---

## 事実 → 根拠（仕様の節・URL・実行）

仕様 = Modelica Language Specification 3.7（<https://specification.modelica.org/maint/3.7/>）。OM = OpenModelica 1.27.2。

| 事実 | 根拠 |
| --- | --- |
| 専用クラス（`record`・`type`・`model`・`block`・`function`・`connector`・`package`）は、一般クラスに制約と機能を足したもの | 仕様 4.7 節 |
| `record` と `connector` は公開の節だけ。`equation`・`algorithm`・`protected` は書けない。`record` に `input`・`output`・`flow` は付けられない | 仕様 4.7 節 |
| `block` の公開の `connector` 部品の変数（`parameter`・`constant` 以外）には `input` か `output` が要る | 仕様 4.7 節 |
| `package` にはクラスと定数だけ置ける。`import` は `package` で使える | 仕様 4.7 節 |
| `type` には組み込みの型・列挙・その配列・`type` の拡張だけ書ける | 仕様 4.7 節 |
| OM の `checkModel` は、`record` の方程式・`package` の変数・`block` の非因果 `connector` を拒否しなかった（**OM の挙動**） | 実行：`c2_restrict` |
| `record` は構成関数で作れ、フラット化で `p.x` の変数になる | 仕様 4.7 節（構成関数）。実行：`c2_special` |
| `constant` は値が必要で、翻訳時に決まる。`final` でなければ修飾で変えられる | 仕様 4.5.1 節 |
| `parameter` の式は連続変数を含められない（OM のエラー） | 仕様 3.8.4 節・4.5.2 節。実行：`c2_param`（`ParamBad`） |
| `parameter` に値も `start` も無いとき、`fixed` の既定は `true`。OM は `simulate` で失敗 | 仕様 4.9.1 節（`fixed` の既定）。実行：`c2_param`（`ParamNoValue`） |
| `Integer`・`Boolean`・`String`・列挙の変数は離散時間で、連続にはできない。離散時間変数に `der` は使えない | 仕様 4.5.3 節 |
| `discrete Real` は `when` で代入する | 仕様 4.5.3 節 |
| `Real` の属性（`quantity`・`unit`・`displayUnit`・`min`・`max`・`start`・`fixed`・`nominal`・`unbounded`・`stateSelect`）と `fixed` の既定 | 仕様 4.9.1 節 |
| `nominal` に既定値は無い | 仕様 4.9.6 節 |
| `Integer` の範囲の推奨は 32 ビットの符号つき整数 | 仕様 4.9.2 節 |
| 列挙は `enumeration(...)` で宣言し、リテラルの順序に意味がある | 仕様 4.9.5 節。実行：`c2_types`（`mode = 2`） |
| 変数とクラスは宣言の前に使える | 仕様 4.3 節。実行：`c2_types`（`a = 5, b = 4`） |
| `protected` の要素はドット付きで外から読めない | 仕様 4.1 節。実行：`c2_types`（`Illegal access of protected element`） |
| `type` の属性はそれを使う変数に付く | 実行：`c2_types`（`instantiateModel`） |
| `min` 違反は OM では実行を止めない（**OM の挙動**） | 実行：`c2_min2`（`LOG_ASSERT`、シミュレーションは成功） |
| `SI.Length`・`SI.Velocity` の単位がフラット化で付く。単位の不整合は OM が警告する（**OM の挙動**） | 実行：`c2_units`。MSL 4.1.0 の `Modelica.Units.SI` |
| `import` は `package` やクラスの中に書く（宣言の形は 9 章） | 仕様 13.2 節。実行：`c2_units`（ファイル先頭の `import` は構文エラー） |
| `--std` の選択肢は 3.6 まで（**OM の事実**） | 実行：`omc --help=omc` |
