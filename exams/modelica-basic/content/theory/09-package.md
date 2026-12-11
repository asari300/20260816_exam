---
title: パッケージと標準ライブラリ（package・import・within・Modelica Standard Library）
order: 9
field: パッケージと標準ライブラリ
desc: package による名前の整理、import の形、encapsulated、within とファイルの対応、MODELICAPATH とライブラリの版、MSL 4.1.0 の主なパッケージ（Electrical.Analog、Mechanics、Blocks、Thermal.HeatTransfer）を使ったモデル
---

# パッケージと標準ライブラリ（package・import・within・Modelica Standard Library）

この章が終わると、次のことができる。

- `package` にクラス・関数・定数をまとめ、`import` の各形（`import A.B;`・`import A.B.c;`・`import D = A.B;`・`import A.B.*;`・`import A.B.{c, d};`）を使い分けられる。
- `encapsulated` が名前の見え方をどう変えるか説明できる。
- `within` とディレクトリ・ファイルの対応（`package.mo`・`package.order`）を知り、パッケージを自分で保存できる。
- MODELICAPATH とライブラリの版の選び方を知っている（OpenModelica の実際の動作を含む）。
- MSL 4.1.0 の主なパッケージ（`Electrical.Analog`・`Mechanics.Translational`・`Mechanics.Rotational`・`Blocks`・`Thermal.HeatTransfer`）の部品で、モデルを組み立てられる。

教材全体での比重は **9%**（教材独自の配分）。仕様 3.7 の 13 章（と 5 章・20 章）が中心。例は OpenModelica 1.27.2、標準ライブラリは MSL 4.1.0（BSD 3 条項）。

---

## 1. package と import

`package` は**クラスと定数だけ**を持つ専用クラス（2 章）。入れ子にできる。外から `MyLib.Util.twice` のように**ドットで**参照する（完全修飾名）。
長い名前を短くするために `import` を使う（仕様 13.2 節）。`import` は**クラスの中**（`model`・`package` など）に書く。

| 形 | 使い方 |
| --- | --- |
| `import MyLib.Util;` | `Util.twice` |
| `import MyLib.Util.half;` | `half` |
| `import U = MyLib.Util;` | `U.twice`（別名） |
| `import MyLib.Util.*;` | `twice`、`half`（全部） |
| `import MyLib.Util.{twice, half};` | `twice`、`half`（複数） |

```modelica
package MyLib "自作のパッケージ"
  constant Real g = 9.81;

  package Util
    function twice
      input Real x;
      output Real y = 2 * x;
    end twice;

    function half
      input Real x;
      output Real y = x / 2;
    end half;
  end Util;

  model Body
    parameter Real m = 2;
    Real w = m * g "重さ";
  end Body;
end MyLib;

model ImportForms
  import MyLib.Util;                   // Util.twice
  import MyLib.Util.half;              // half
  import U = MyLib.Util;               // U.twice
  Real a = Util.twice(3);
  Real b = half(8);
  Real c = U.twice(5);
  Real d = MyLib.Util.twice(1) "完全修飾名でも書ける";
end ImportForms;

model ImportAll
  import MyLib.Util.*;                 // twice, half
  Real a = twice(3) + half(4);
end ImportAll;

model ImportMulti
  import MyLib.Util.{twice, half};
  Real a = twice(1) + half(2);
end ImportMulti;

model UseBody
  MyLib.Body b(m = 3);
end UseBody;
```

```modelica
echo(false);
loadFile("c9_import.mo");
simulate(ImportForms, stopTime = 1, numberOfIntervals = 1);
print("ImportForms: a = " + String(val(a, 1.0)) + ", b = " + String(val(b, 1.0)) + ", c = " + String(val(c, 1.0)) + ", d = " + String(val(d, 1.0)) + "\n");
simulate(ImportAll, stopTime = 1, numberOfIntervals = 1);
print("ImportAll  : a = " + String(val(a, 1.0)) + "\n");
simulate(ImportMulti, stopTime = 1, numberOfIntervals = 1);
print("ImportMulti: a = " + String(val(a, 1.0)) + "\n");
simulate(UseBody, stopTime = 1, numberOfIntervals = 1);
print("UseBody    : b.w = " + String(val(b.w, 1.0)) + "  (3 * 9.81 = " + String(3 * 9.81) + ")\n");
```

```text
ImportForms: a = 6, b = 4, c = 10, d = 2
ImportAll  : a = 8
ImportMulti: a = 3
UseBody    : b.w = 29.43  (3 * 9.81 = 29.43)
```

- どの形でも結果は同じで、完全修飾名（`MyLib.Util.twice(1)`）も常に使える。
- `Body` は `MyLib` の**中**で `g` を `g` と書いて使えた（`UseBody` の `b.w = 3 * 9.81`）。クラスは**自分を囲むクラス**の名前を、通常の字句的な探索（外側へ順に探す）で見つける。ただし、囲むクラスの**変数を参照できるのは `constant` だけ**（仕様 5.3.1 節）。入れ子のクラスから、外側のモデルの `parameter` や連続変数を `p` と書いて使うのは仕様違反だが、OpenModelica 1.27.2 の `checkModel` は通した（OpenModelica の寛容さ）。
- `import` の規則（仕様 13.2.2 節）: 継承されない・名前を持たない（修飾や再宣言で変えられない）・順序は無関係・**パッケージからだけ**取り込める・同じ名前の修飾 `import` を 2 つ書けない。
- `import A.B.*;` は、`A.B` が `package` でなければならない（13.2.1 節）。`package` でないクラスから `import A.k;` と取り込む誤りを、OpenModelica 1.27.2 は `checkModel` で拒否しなかった（OpenModelica の寛容さ）。

### 1-1. encapsulated

`encapsulated` を付けたクラスの中では、**外側のクラスの名前が見えない**。外の名前（最上位の `Modelica` なども）は `import` で明示的に取り込む。ただし、**仕様が定める組み込みの型・関数・演算子**（`Real`・`sin`・`max` など）は見え続ける。再利用できるライブラリの部品が、環境に依存しないことを保証する（仕様 5.3.1 節）。

```modelica
package Outer
  constant Real k = 3;

  package Open "通常のパッケージ（外側の定数 k が見える）"
    model M
      Real y = k;
    end M;
  end Open;

  encapsulated package Closed "encapsulated（外側の名前は見えない）"
    model M
      Real y = k;
    end M;
  end Closed;

  encapsulated package ClosedImport "import すれば使える"
    import Outer.k;
    model M
      Real y = k;
    end M;
  end ClosedImport;
end Outer;
```

```modelica
loadFile("c9_encap.mo");
checkModel(Outer.Open.M);
getErrorString();
checkModel(Outer.Closed.M);
getErrorString();
checkModel(Outer.ClosedImport.M);
getErrorString();
```

```text
true
"Check of Outer.Open.M completed successfully.
Class Outer.Open.M has 1 equation(s) and 1 variable(s).
1 of these are trivial equation(s)."
""
""
"[c9_encap.mo:12:7-12:17:writable] Error: Variable k not found in scope M.
"
"Check of Outer.ClosedImport.M completed successfully.
Class Outer.ClosedImport.M has 1 equation(s) and 1 variable(s).
1 of these are trivial equation(s)."
""
```

- `Outer.Open.M` は、外側の `Outer.k` を `k` と書いて使えた。
- `Outer.Closed.M` は `encapsulated` なので、`k` は**見つからない**エラー。同じく `encapsulated` の中で `Modelica.Constants.pi` と書くと、`import` が無ければ「`Modelica.Constants.pi` が見つからない」エラーになり、`import Modelica.Constants.pi;` を足すと通った。一方 `sin(1.0)`・`max(2, 3)` のような組み込み関数は `import` なしで使えた。
- `import Outer.k;` を足した `ClosedImport` は使える。

---

## 2. within とファイルの対応

パッケージは、**ファイルやディレクトリ**に保存できる（仕様 13.4 節）。

- **単一ファイル**: 1 つの `.mo` に 1 つのクラス。ファイル名はクラス名。
- **ディレクトリ**: ディレクトリ名がパッケージ名で、中に **`package.mo`**（そのパッケージ自身の定義）を置く。**中のクラスはそれぞれ `名前.mo` のファイル**（または入れ子のディレクトリ）にする。
- **`package.order`**: 要素の並び順を書くファイル（1 行 1 要素）。無くても読み込めるが、順序は処理系しだい。
- 中のファイルは、先頭に**`within 親のパッケージ名;`** を書いて、どのクラスの下に置くかを示す。最上位は `within ;`（名前なし）。

```modelica
within ;
package Demo "ディレクトリで保存したパッケージ"
  annotation(version = "0.1");
end Demo;
```

```modelica
within Demo;
model Gain2 "Demo パッケージの中のモデル"
  parameter Real k = 2;
  Real y = k * time;
end Gain2;
```

ディレクトリ `Demo/` に `package.mo`・`Gain2.mo`・`package.order` を置いて、`package.mo` だけを読み込む。

```modelica
loadFile("Demo/package.mo");
getClassNames(Demo);
checkModel(Demo.Gain2);
```

```text
true
{Gain2}
"Check of Demo.Gain2 completed successfully.
Class Demo.Gain2 has 1 equation(s) and 1 variable(s).
1 of these are trivial equation(s)."
```

- `loadFile("Demo/package.mo")` で、同じディレクトリの `Gain2.mo` も読み込まれ、`Demo.Gain2` が使える（`getClassNames(Demo)` は `{Gain2}`。この動作は OpenModelica の読み込み機能）。
- MSL も同じ構造で、`Modelica/Electrical/Analog/Interfaces/Pin.mo` の先頭が `within Modelica.Electrical.Analog.Interfaces;`、`connector Pin` と続く（4 章）。

---

## 3. MODELICAPATH とライブラリの版

最上位に見つからない名前（`Modelica` など）は、**MODELICAPATH**（ライブラリの置き場所の順序つきの一覧）から探される（仕様 13.3 節）。最初の部分（`Modelica`）がどこかのルートで見つかれば、残りの部分はその中で探し、**失敗しても別のルートは探さない**。
MODELICAPATH の持ち方は**処理系の仕事**で、仕様は決めない。ライブラリの版の情報で、特定の版を探すこともできる（`uses` 注釈。10 章）。

この環境の OpenModelica 1.27.2（**OpenModelica の事実**）:

- `getModelicaPath()` はホームの `.openmodelica/libraries/` を返す。`loadModel(Modelica)` は、ここの `Modelica 4.1.0+maint.om` を読む（`getVersion(Modelica)` は `4.1.0`）。
- 同じ場所に MSL の `3.2.2`・`3.2.3`・`4.0.0`・`4.1.0` がある。版は `loadModel` の第 2 引数で選ぶ。

```modelica
loadModel(Modelica, {"4.0.0"});
getVersion(Modelica);
```

```text
true
"4.1.0"
```

```modelica
loadModel(Modelica, {"3.2.3"});
getVersion(Modelica);
```

```text
true
"3.2.3"
```

- `{"4.0.0"}` を要求すると、ディスクに 4.0.0 があるのに **4.1.0 が読まれた**（OpenModelica の挙動）。MSL 4.1.0 の `package.mo` には `conversion(noneFromVersion="4.0.0", …)`（4.0.0 からは変換不要）とあるが、これが理由かどうかは〔補足〕確かめていない。版を厳密に固定したいときは、実行して `getVersion` で確かめる。
- `{"3.2.3"}` なら 3.2.3 が読まれた。

---

## 4. MSL の主なパッケージ

MSL は `Modelica` という 1 つのパッケージで、直下のパッケージは次のとおり（`getClassNames(Modelica)` の結果）。

```modelica
loadModel(Modelica);
getVersion(Modelica);
getClassNames(Modelica);
getClassNames(Modelica.Electrical);
getClassNames(Modelica.Mechanics);
getClassNames(Modelica.Thermal);
```

```text
true
"4.1.0"
{UsersGuide, Blocks, ComplexBlocks, Clocked, StateGraph, Electrical, Magnetic, Mechanics, Fluid, Media, Thermal, Math, ComplexMath, Utilities, Constants, Icons, Units}
{Analog, Digital, Batteries, Machines, Polyphase, PowerConverters, QuasiStatic, Spice3}
{MultiBody, Rotational, Translational}
{FluidHeatFlow, HeatTransfer}
```

| パッケージ | 内容 | 主な部品の例（この教材で使ったもの） |
| --- | --- | --- |
| `Modelica.Electrical.Analog` | 電気回路 | `Basic.Resistor`・`Basic.Capacitor`・`Basic.Inductor`・`Basic.Ground`、`Sources.ConstantVoltage` |
| `Modelica.Mechanics.Translational` | 並進運動 | `Components.Mass`・`Spring`・`Damper`・`Fixed` |
| `Modelica.Mechanics.Rotational` | 回転運動 | `Components.Inertia`、`Sources.ConstantTorque` |
| `Modelica.Blocks` | ブロック線図（信号） | `Sources.Step`・`Sine`・`Constant`、`Continuous.FirstOrder`・`PI`・`Integrator`、`Math.Gain`・`Add` |
| `Modelica.Thermal.HeatTransfer` | 熱伝達 | `Components.HeatCapacitor`・`ThermalConductor`、`Sources.FixedTemperature` |
| `Modelica.Units.SI` | 単位つきの型（2 章） | `Length`・`Time`・`Velocity` など |
| `Modelica.Constants`・`Modelica.Math` | 定数（`pi` など）・数学関数 | |
| `Modelica.Icons` | アイコンの共通定義（10 章） | |

- 各パッケージには `Examples`（動く例）と `UsersGuide`（解説）が入っている。使い方を知りたいときは、**まず `Examples` を読む**。
- 部品の**パラメータ名はライブラリごとに違う**（`Resistor` は `R`、`Capacitor` は `C`、`Spring` は `c`、`Damper` は `d`、`Mass` は `m`、`HeatCapacitor` は `C`、`ThermalConductor` は `G`）。ソースか `Documentation` で確かめる。

### 4-1. MSL の部品で組む例（解析解と照合）

4 章の RC 回路を MSL の部品で書き換え、さらに並進・回転・熱・ブロック線図の例を動かした。

```modelica
model MslRC "MSL の部品で作った RC 回路"
  import Modelica.Electrical.Analog.Basic.{Resistor, Capacitor, Ground};
  import Modelica.Electrical.Analog.Sources.ConstantVoltage;
  ConstantVoltage source(V = 5);
  Resistor r(R = 1000);
  Capacitor c(C = 1e-3, v(start = 0, fixed = true));
  Ground gnd;
equation
  connect(source.p, r.p);
  connect(r.n, c.p);
  connect(c.n, source.n);
  connect(source.n, gnd.p);
end MslRC;
```

```modelica
echo(false);
loadModel(Modelica);
loadFile("c9_mslrc.mo");
print(getErrorString());
print(checkModel(MslRC) + "\n");
simulate(MslRC, stopTime = 3, numberOfIntervals = 30, tolerance = 1e-8);
print("t=1  c.v simulated " + String(val(c.v, 1.0)) + "  analytic " + String(5 * (1 - exp(-1.0))) + "\n");
print("t=3  c.v simulated " + String(val(c.v, 3.0)) + "  analytic " + String(5 * (1 - exp(-3.0))) + "\n");
```

```text
Check of MslRC completed successfully.
Class MslRC has 23 equation(s) and 23 variable(s).
15 of these are trivial equation(s).
t=1  c.v simulated 3.1606  analytic 3.1606
t=3  c.v simulated 4.75106  analytic 4.75106
```

```modelica
model MslMech "MSL の並進部品で作った質量ばね減衰器（3 章と同じ系）"
  import Modelica.Mechanics.Translational.Components.{Mass, Spring, Damper, Fixed};
  Fixed wall;
  Spring spring(c = 4);
  Damper damper(d = 0.5);
  Mass mass(m = 1, s(start = 1, fixed = true), v(start = 0, fixed = true));
equation
  connect(wall.flange, spring.flange_a);
  connect(wall.flange, damper.flange_a);
  connect(spring.flange_b, mass.flange_a);
  connect(damper.flange_b, mass.flange_a);
end MslMech;

model MslThermal "熱容量 C が、熱伝導 G を通して一定温度 Tb の環境につながる"
  import Modelica.Thermal.HeatTransfer.Components.{HeatCapacitor, ThermalConductor};
  import Modelica.Thermal.HeatTransfer.Sources.FixedTemperature;
  HeatCapacitor body(C = 100, T(start = 300, fixed = true));
  ThermalConductor wall(G = 5);
  FixedTemperature env(T = 350);
equation
  connect(body.port, wall.port_a);
  connect(wall.port_b, env.port);
end MslThermal;

model MslBlocks "ステップ入力を一次遅れ系に通す"
  import Modelica.Blocks.Sources.Step;
  import Modelica.Blocks.Continuous.FirstOrder;
  Step step(height = 2, startTime = 1);
  FirstOrder lag(k = 3, T = 0.5, initType = Modelica.Blocks.Types.Init.InitialOutput, y_start = 0);
equation
  connect(step.y, lag.u);
end MslBlocks;

model MslRot "回転: 慣性に一定トルクを加える"
  import Modelica.Mechanics.Rotational.Components.Inertia;
  import Modelica.Mechanics.Rotational.Sources.ConstantTorque;
  Inertia inertia(J = 2, phi(start = 0, fixed = true), w(start = 0, fixed = true));
  ConstantTorque torque(tau_constant = 4);
equation
  connect(torque.flange, inertia.flange_a);
end MslRot;
```

```modelica
echo(false);
loadModel(Modelica);
loadFile("c9_mech.mo");
print(getErrorString());
print(checkModel(MslMech) + "\n");
simulate(MslMech, stopTime = 10, numberOfIntervals = 100, tolerance = 1e-8);
a := 0.5 / 2;  wd := sqrt(4 - a ^ 2);
print("MslMech   t=5 : mass.s simulated " + String(val(mass.s, 5.0)) + "  analytic " + String(exp(-a * 5) * (cos(wd * 5) + a / wd * sin(wd * 5))) + "\n");
print(checkModel(MslThermal) + "\n");
simulate(MslThermal, stopTime = 40, numberOfIntervals = 40, tolerance = 1e-8);
print("MslThermal t=20: T simulated " + String(val(body.T, 20.0)) + "  analytic " + String(350 - 50 * exp(-5 * 20 / 100)) + "\n");
print(checkModel(MslBlocks) + "\n");
simulate(MslBlocks, stopTime = 3, numberOfIntervals = 300, tolerance = 1e-8);
print("MslBlocks t=2 : lag.y simulated " + String(val(lag.y, 2.0)) + "  analytic " + String(3 * 2 * (1 - exp(-(2 - 1) / 0.5))) + "\n");
print(checkModel(MslRot) + "\n");
simulate(MslRot, stopTime = 2, numberOfIntervals = 20, tolerance = 1e-8);
print("MslRot t=2 : inertia.w simulated " + String(val(inertia.w, 2.0)) + "  analytic tau/J t = " + String(4 / 2 * 2.0) + ", phi simulated " + String(val(inertia.phi, 2.0)) + "  analytic " + String(0.5 * 2 * 4.0) + "\n");
```

```text
Check of MslMech completed successfully.
Class MslMech has 23 equation(s) and 23 variable(s).
13 of these are trivial equation(s).
MslMech   t=5 : mass.s simulated -0.269075  analytic -0.269075
Check of MslThermal completed successfully.
Class MslThermal has 12 equation(s) and 12 variable(s).
9 of these are trivial equation(s).
MslThermal t=20: T simulated 331.606  analytic 331.606
Check of MslBlocks completed successfully.
Class MslBlocks has 3 equation(s) and 3 variable(s).
2 of these are trivial equation(s).
MslBlocks t=2 : lag.y simulated 5.18799  analytic 5.18799
Check of MslRot completed successfully.
Class MslRot has 13 equation(s) and 13 variable(s).
11 of these are trivial equation(s).
MslRot t=2 : inertia.w simulated 4  analytic tau/J t = 4, phi simulated 4  analytic 4
```

- `MslRC`: `Resistor`・`Capacitor`・`Ground`・`ConstantVoltage` で 4 章と同じ回路。`v` の `start` は `Capacitor` の変数を修飾した。解析解と一致。
- `MslMech`: 3 章の質量ばね減衰器と同じ系（`m = 1`・`c = 4`・`d = 0.5`）。`t = 5` の位置は 3 章と同じ `-0.269075`。**部品を使っても、フラット化後は同じ方程式**。
- `MslThermal`: 熱容量 `C = 100`・熱伝導 `G = 5`・環境 350 K。`T(t) = 350 - 50 exp(-G t / C)`。解析解と一致。
- `MslRot`: 慣性 `J = 2` に一定トルク 4。`w = (tau / J) t = 4`・`phi = tau t^2 / (2 J) = 4`。一致。
- `MslBlocks`: ステップ（高さ 2、時刻 1）を一次遅れ（`k = 3`、`T = 0.5`）に通す。`y = 3 · 2 (1 - exp(-(t - 1) / T))`。一致。
- **接続は 4 章の約束に従う**: 力・トルク・熱流量・電流は、部品へ流れ込む向きが正。`connect` で、ばねとダンパーを同じ点に集めると、力の和が 0 になる。

---

## 判断の型

1. **まず MSL にあるか探す**: `UsersGuide` と `Examples` を読む。自作の前に使える部品が無いか確かめる。
2. **自作の部品は `package` にまとめる**: 関連するモデル・関数・定数を 1 つのパッケージに入れ、名前の衝突を避ける。
3. **`import` は短く、衝突しない形で**: 全部を取り込む `*` は、同名のクラスがあると曖昧になる。別名（`import D = …`）が安全。
4. **再利用するライブラリは `encapsulated`**: 外の名前に依存しない。
5. **保存はディレクトリ ＋ `package.mo`**: 大きくなったら 1 クラス 1 ファイル。`within` を付け、`package.order` で順序を決める。
6. **ライブラリの版を固定する**: `uses` 注釈で版を指定する（10 章）。

## 落としやすい点

1. **`import` をファイルの先頭（クラスの外）に書く**（構文エラー。2 章）。
2. **`import` が継承されると思う**（継承されない）。
3. **`import A.*;` の `A` が `package` でない**（エラー）。
4. **`encapsulated` の中で外側の名前を使う**（見つからない）。
5. **`package` に変数を置く**（仕様では定数だけ。2 章）。囲むクラスの変数を入れ子のクラスから参照できるのも `constant` だけ（5.3.1 節）。
6. **`within` を忘れる／パッケージ名と違う**: ファイルの位置とクラスの階層が合わない。
7. **ファイル名とクラス名が違う**（単一ファイルの対応）。
8. **MSL の版を意識しない**: `Modelica.SIunits` は 4.x で `Modelica.Units.SI` に変わった（旧い名前は変換の対象）〔補足〕: この変更の仕様上の位置づけは確かめていない。
9. **パラメータ名を推測する**: ライブラリごとに違う（`Spring.c`・`Damper.d`）。
10. **`Ground`（基準電位）や固定端（`Fixed`）を忘れる**（4・11 章）。

---

## 事実 → 根拠（仕様の節・URL・実行）

仕様 = Modelica Language Specification 3.7（<https://specification.modelica.org/maint/3.7/>）。MSL = Modelica Standard Library 4.1.0。OM = OpenModelica 1.27.2。

| 事実 | 根拠 |
| --- | --- |
| `package` は専用クラスで、クラスと定数だけを持つ。`import` を使える | 仕様 4.7 節・13.1 節 |
| `import` の 5 つの形と、完全修飾名で書く規則 | 仕様 13.2 節。実行：`c9_import` |
| `import` は継承されず、名前を持たない。順序は無関係。パッケージからだけ。同名の修飾 `import` は 2 つ書けない | 仕様 13.2.2 節 |
| `import A.B.*;` は `A.B` がパッケージ | 仕様 13.2.1 節 |
| `encapsulated` クラスの中では外側の名前が見えない。`import` で取り込む。組み込みの型・関数・演算子は見え続ける | 仕様 5.3.1 節・13.2 節。実行：`c9_encap`・`pa9`（`Modelica.Constants.pi`・`sin`・`max`） |
| 囲むクラスの名前は字句的に見える（`MyLib` の中で `g`）。囲むクラスの変数を参照できるのは `constant` だけ。OM は `parameter` の参照も `checkModel` で通した（**OM の挙動**） | 仕様 5.3.1 節。実行：`c9_import`（`UseBody`：29.43）・`pa9` |
| ディレクトリには `package.mo` が要る。中のファイルは `within` で位置を示す。`package.order` は順序用 | 仕様 13.4.1・13.4.3 節。実行：`c9_dir` |
| 最上位に見つからない名前は MODELICAPATH から探す。最初の部分が見つかれば他のルートは探さない | 仕様 13.3 節 |
| 版情報で特定の版を探せる | 仕様 13.3 節。実行：`c9_ver2`（`loadModel(Modelica, {"3.2.3"})` → 3.2.3） |
| OM の MODELICAPATH は `~/.openmodelica/libraries/`。MSL は 3.2.2・3.2.3・4.0.0・4.1.0 が入っている（**OM の事実**） | 実行：`getModelicaPath()`。`ls` の結果 |
| `{"4.0.0"}` の要求に 4.1.0 が読まれる（**OM の挙動**）。理由は〔補足〕未確認 | 実行：`c9_ver`。4.1.0 の `package.mo` の `conversion(noneFromVersion="4.0.0")` |
| MSL 4.1.0 の直下のパッケージ一覧 | 実行：`c9_msl`（`getClassNames(Modelica)`） |
| MSL の部品の名前・パラメータ名（`Spring.c`・`Damper.d` など） | MSL 4.1.0 のソース |
| MSL の部品で組んだ RC・ばね・熱・回転・ブロックのモデルが解析解に一致する | 実行：`c9_mslrc`・`c9_mech` |
| MSL のライセンスは 3-Clause BSD。Copyright 1998–2025 Modelica Association and contributors | MSL 4.1.0 の `readme.txt`・`Resources/Licenses/LICENSE_ModelicaStandardLibrary.txt` |
| `Modelica.SIunits` から `Modelica.Units.SI` への変更の位置づけ | 〔補足〕確かめていない。カードにしない |
