---
title: 継承・修正・再宣言（extends、修飾、replaceable・redeclare、partial と final）
order: 5
field: 継承・修正・再宣言
desc: extends による継承と partial、修飾（パラメータ・属性・階層）、final、replaceable と redeclare と constrainedby、同名要素の継承、仕様と OpenModelica の違い
---

# 継承・修正・再宣言（extends、修飾、replaceable・redeclare、partial と final）

この章が終わると、次のことができる。

- `extends` で共通部分を基底クラスにまとめ、派生クラスで方程式や変数を足せる。
- **修飾**（modifier）で、部品のパラメータ・属性・入れ子の要素を設定でき、`final` の意味を説明できる。
- `replaceable`・`redeclare`・`constrainedby` で、部品の型を後から差し替えるモデルを書ける。
- `partial` クラスの役割と、再宣言が許される条件を言える。
- 同名要素の継承・二重修飾などの典型的なエラーを読める。

教材全体での比重は **9%**（教材独自の配分）。仕様 3.7 の 7 章が中心（4.2・5.6 も参照）。例は OpenModelica 1.27.2。

---

## 1. extends と partial

`extends A;` は、クラス `A` の**要素をすべて取り込む**（仕様 7.1 節）。継承した要素のうち `final` でないものは、修飾（次節）で変えられる。

- 基底クラスを `partial` と宣言すると、**完成していないクラス**になる（方程式が足りない、など）。そのままでは**インスタンス化できず**、部品としても使えない（仕様 4.4 節：シミュレーションモデルで `partial` なクラスをインスタンス化するのはエラー）。継承して完成させる。
- 複数の `extends` を並べて**多重継承**できる（7.1.1 節）。
- `protected extends A;` と書くと、`A` の要素が**すべて `protected`** になる。`public` な `extends` は、各要素が元の公開範囲のまま（7.1.2 節）。
- 継承できる専用クラスの組み合わせには制限がある（7.1.3 節の表）。継承の結果は**派生側の種類**になり（`block` が `record` を継承すれば `block`）、どの専用クラスも `class` からは継承できる（結果がその種類の制約を満たすなら）。

質量・位置・速度の運動の共通部分を基底にして、力の違いを派生クラスで与える。

```modelica
partial model BasicMotion "一次元運動の共通部分（力 F は決めない）"
  parameter Real m = 1 "質量 [kg]";
  Real x(start = 0, fixed = true) "位置 [m]";
  Real v(start = 0, fixed = true) "速度 [m/s]";
  Real F "力 [N]";
equation
  der(x) = v;
  m * der(v) = F;
end BasicMotion;

model Gravity "重力だけ"
  extends BasicMotion;
equation
  F = -m * 9.81;
end Gravity;

model Drag "重力と粘性抵抗"
  extends BasicMotion(m = 2);
  parameter Real c = 0.5 "抵抗係数 [N s/m]";
equation
  F = -c * v - m * 9.81;
end Drag;

model Twin "Drag の部品を 2 つ、別のパラメータで使う"
  Drag light(m = 1);
  Drag heavy(m = 4, c = 0.5);
end Twin;
```

```modelica
echo(false);
loadFile("c5_extends.mo");
print(checkModel(BasicMotion) + "\n");
print(checkModel(Gravity) + "\n");
simulate(Drag, stopTime = 2, numberOfIntervals = 20, tolerance = 1e-8);
tau := 2 / 0.5;  vt := 2 * 9.81 / 0.5;
print("Drag: m = " + String(val(m, 0.0)) + ", v(2) = " + String(val(v, 2.0)) + "  analytic " + String(-vt * (1 - exp(-2 / tau))) + "\n");
print("Drag: x(2) = " + String(val(x, 2.0)) + "  analytic " + String(-vt * (2 - tau * (1 - exp(-2 / tau)))) + "\n");
simulate(Twin, stopTime = 2, numberOfIntervals = 20, tolerance = 1e-8);
print("Twin: light.m = " + String(val(light.m, 0.0)) + ", heavy.m = " + String(val(heavy.m, 0.0)) + ", heavy.v(2) = " + String(val(heavy.v, 2.0)) + "\n");
```

```text
Check of BasicMotion completed successfully.
Class BasicMotion has 2 equation(s) and 3 variable(s).
1 of these are trivial equation(s).
Check of Gravity completed successfully.
Class Gravity has 3 equation(s) and 3 variable(s).
2 of these are trivial equation(s).
Drag: m = 2, v(2) = -15.4397  analytic -15.4397
Drag: x(2) = -16.7211  analytic -16.7211
Twin: light.m = 1, heavy.m = 4, heavy.v(2) = -17.3597
```

- `BasicMotion` は力 `F` を決めない `partial`。`checkModel` は個数だけ出して通した（方程式 2・未知数 3 で、不足が見える）。
- `Gravity` は方程式を 1 本足して完成した（3・3）。
- `Drag` は `extends BasicMotion(m = 2)` で、**基底の `parameter m` の値を継承時に変えた**。数値は終端速度の式（解析解）と一致した（`v(2) = -15.4397`、`x(2) = -16.7211`）。
- `Twin` は、同じ `Drag` を別のパラメータで 2 つ使う（次節の修飾）。

### 1-1. partial の扱い

```modelica
partial model P "partial: 完成していないクラス"
  Real x(start = 0, fixed = true);
equation
  der(x) = 1;
end P;

model UseP "partial のクラスをそのまま部品にする"
  P p;
end UseP;

model Q "partial を継承して完成させる"
  extends P;
end Q;
```

```modelica
loadFile("c5_partial.mo");
simulate(P);
getErrorString();
checkModel(UseP);
simulate(UseP, stopTime = 1);
getErrorString();
simulate(Q, stopTime = 1);
```

```text
true
record SimulationResult
    resultFile = "",
    messages = "Failed to build model: P"
end SimulationResult;
"[c5_partial.mo:1:1-5:6:writable] Error: Illegal to instantiate partial class P.
"
"Check of UseP completed successfully.
Class UseP has 1 equation(s) and 1 variable(s).
1 of these are trivial equation(s)."
record SimulationResult
    resultFile = "",
    messages = "Failed to build model: UseP"
end SimulationResult;
"[c5_partial.mo:1:1-5:6:writable] Notification: From here:
[c5_partial.mo:8:3-8:6:writable] Error: Component 'p' has partial type 'P'.
"
record SimulationResult
    resultFile = "Q_res.mat",
    messages = "LOG_SUCCESS       | info    | The initialization finished successfully without homotopy method.
LOG_SUCCESS       | info    | The simulation finished successfully.
"
end SimulationResult;
```

- `simulate(P)` は「`partial` のクラスはインスタンスにできない」と拒否した。`UseP`（`P` を部品に使う）は、`checkModel` は通ったが、`simulate` が「部品 `p` の型が `partial`」と拒否した。**OpenModelica は検査より翻訳で検出する**ことがある。
- `Q`（`P` を継承しただけの完成したクラス）は動く。

### 1-2. 同名の要素の継承

```modelica
model A
  Real x = 1;
end A;

model B
  Real x = 1;
end B;

model D
  Integer x = 1;
end D;

model SameName "同じ宣言を 2 つの基底から継承"
  extends A;
  extends B;
end SameName;

model DiffName "型の違う同名の要素を 2 つの基底から継承"
  extends A;
  extends D;
end DiffName;

model Local "継承した名前を、自分でも宣言する"
  extends A;
  Real x = 2;
end Local;

model Prot "protected extends"
  protected extends A;
end Prot;

model UseProt
  Prot p;
  Real y = p.x;
end UseProt;
```

```modelica
loadFile("c5_multi.mo");
checkModel(SameName);
getErrorString();
checkModel(DiffName);
getErrorString();
checkModel(Local);
getErrorString();
checkModel(UseProt);
getErrorString();
```

```text
true
"Check of SameName completed successfully.
Class SameName has 1 equation(s) and 1 variable(s).
1 of these are trivial equation(s)."
""
""
"[c5_multi.mo:2:3-2:13:writable] Notification: From here:
[c5_multi.mo:10:3-10:16:writable] Error: Duplicate elements (due to inherited elements) not identical:
  first element is:  Real x = 1
  second element is: Integer x = 1
"
""
"[c5_multi.mo:2:3-2:13:writable] Notification: From here:
[c5_multi.mo:25:3-25:13:writable] Error: Duplicate elements (due to inherited elements) not identical:
  first element is:  Real x = 1
  second element is: Real x = 2
"
""
"[c5_multi.mo:2:3-2:13:writable] Error: Illegal access of protected element x.
[c5_multi.mo:34:3-34:15:writable] Error: Variable p.x not found in scope UseProt.
"
```

- 同じ宣言（`Real x = 1`）を 2 つの基底から継承すると、**1 つにまとめられる**。仕様は、同名の子が**同一**なら最初の 1 つだけを残し、同一でなければエラーとする（5.6.1.4 節）。`DiffName`（`Real` と `Integer`）と `Local`（`x = 1` と `x = 2`）は、「同一でない」エラー。
- `protected extends` した `Prot` の `x` は、外から `p.x` で読めない（`Illegal access of protected element`）。

---

## 2. 修飾

部品の宣言に `(...)` を付けて、**中の要素の値・属性を設定**する。これが**修飾**で、`extends` にも付けられる（上の `extends BasicMotion(m = 2)`）。

- `Drag light(m = 1)`: 部品の `parameter` の値を設定する。
- `Real x(start = 1, fixed = true)`: 型の**属性**の設定（2 章）。
- `Base b(x.start = 5)`: ドット付きの名前で、部品の中の変数の属性を直接設定できる。
- 同じ要素を **2 回修飾するのはエラー**（仕様 7.2.4 節）。名前が違う修飾は 1 つにまとめられる。
- `final` を付けた修飾は、**後から他の修飾や再宣言で変えられない**（7.2.6 節）。要素そのものを `final` で宣言しても同じ。`final` な要素の中の要素も `final`。
- 修飾は、**使う側の値が優先**される（外側の修飾が内側の宣言に勝つ。仕様 7.2.2・7.2.3 節の合成規則）。

```modelica
model Base
  final parameter Real g = 9.81 "変更不可";
  parameter Real k = 1;
  constant Real c = 3;
  Real x(start = 0) "起点";
equation
  der(x) = k;
end Base;

model ModFinal "final の要素を修飾で変える"
  Base b(g = 1);
end ModFinal;

model ModConst "constant を修飾で変える（final でなければ許される）"
  Base b(c = 4);
end ModConst;

model ModTwice "同じ要素を 2 回修飾する"
  Base b(k = 1, k = 2);
end ModTwice;

model ModUnknown "存在しない要素を修飾する"
  Base b(kk = 1);
end ModUnknown;

model ModDeep "ドット付きの名前で、深い要素の属性を修飾する"
  Base b(x.start = 5, k = 2);
end ModDeep;
```

```modelica
loadFile("c5_modify.mo");
checkModel(ModFinal);
getErrorString();
checkModel(ModConst);
getErrorString();
checkModel(ModTwice);
getErrorString();
checkModel(ModUnknown);
getErrorString();
checkModel(ModDeep);
getErrorString();
```

```text
true
""
"[c5_modify.mo:11:10-11:15:writable] Notification: From here:
[c5_modify.mo:2:3-2:47:writable] Error: Trying to override final element g with modifier '= 1'.
"
"Check of ModConst completed successfully.
Class ModConst has 1 equation(s) and 1 variable(s).
1 of these are trivial equation(s)."
""
""
"[c5_modify.mo:19:17-19:22:writable] Notification: From here:
[c5_modify.mo:19:10-19:15:writable] Error: Duplicate modification of element k on component b.
"
""
"[c5_modify.mo:23:10-23:16:writable] Error: Modified element kk not found in class Base.
"
"Check of ModDeep completed successfully.
Class ModDeep has 1 equation(s) and 1 variable(s).
1 of these are trivial equation(s)."
""
```

- `ModFinal`: `final parameter` を修飾しようとして**エラー**。
- `ModConst`: `constant` は `final` でなければ**修飾で値を変えられる**（仕様 4.5.1 節）。`checkModel` は成功した。
- `ModTwice`: 同じ要素の二重修飾でエラー。
- `ModUnknown`: 基底に無い要素 `kk` の修飾でエラー（綴り間違いの検出に役立つ）。
- `ModDeep`: `x.start = 5` と `k = 2` の同時の修飾は、問題なく通った。

配列の要素への修飾の `each` は 6 章。

---

## 3. replaceable・redeclare・constrainedby

部品の**型そのもの**を、使う側が後から差し替えたいことがある（ばねを別の力の発生源に、など）。それには 3 つの道具を使う（仕様 7.3 節）。

| 道具 | 働き |
| --- | --- |
| `replaceable` | その要素（部品またはクラス）を**差し替えてよい**と宣言する |
| `redeclare` | 修飾の中で、`replaceable` な要素を**別の宣言に置き換える** |
| `constrainedby T` | 差し替え後の型が満たすべき**拘束型**（`T` と互換でなければならない）を指定する。省略すると、**宣言した型自身が拘束型** |

力の発生源を差し替えられる振動子（質量 1）を作る。

```modelica
partial model Force "力の発生源（位置と速度を受けて力を返す）"
  input Real x;
  input Real v;
  Real f;
end Force;

model Spring
  extends Force;
  parameter Real k = 10;
equation
  f = -k * x;
end Spring;

model Damper
  extends Force;
  parameter Real c = 2;
equation
  f = -c * v;
end Damper;

model Oscillator "力の発生源を差し替えられる振動子（質量 1）"
  replaceable Spring force constrainedby Force;
  Real x(start = 1, fixed = true);
  Real v(start = 1, fixed = true);
equation
  der(x) = v;
  der(v) = force.f;
  force.x = x;
  force.v = v;
end Oscillator;

model WithSpring = Oscillator;
model WithDamper = Oscillator(redeclare Damper force);
model WithStiff  = Oscillator(force(k = 40));

model Plain "replaceable でない部品"
  Spring force;
end Plain;

model BadRedeclare1 "replaceable でない部品を再宣言する"
  Plain p(redeclare Damper force);
end BadRedeclare1;

model NotSubtype "Force と互換でない型"
  Real f;
end NotSubtype;

model BadRedeclare2 "拘束型に合わない型で再宣言する"
  Oscillator o(redeclare NotSubtype force);
end BadRedeclare2;
```

```modelica
echo(false);
loadFile("c5_redecl.mo");
print(instantiateModel(WithDamper));
simulate(WithSpring, stopTime = 1, numberOfIntervals = 10, tolerance = 1e-8);
w := sqrt(10.0);
print("WithSpring: x(1) = " + String(val(x, 1.0)) + "  analytic " + String(cos(w) + sin(w) / w) + "\n");
simulate(WithDamper, stopTime = 1, numberOfIntervals = 10, tolerance = 1e-8);
print("WithDamper: x(1) = " + String(val(x, 1.0)) + "  analytic " + String(1 + (1 - exp(-2.0)) / 2) + "\n");
simulate(WithStiff, stopTime = 1, numberOfIntervals = 10, tolerance = 1e-8);
w := sqrt(40.0);
print("WithStiff : x(1) = " + String(val(x, 1.0)) + "  analytic " + String(cos(w) + sin(w) / w) + "\n");
```

```text
class WithDamper
  Real force.x;
  Real force.v;
  Real force.f;
  parameter Real force.c = 2.0;
  Real x(start = 1.0, fixed = true);
  Real v(start = 1.0, fixed = true);
equation
  force.f = -force.c * force.v;
  der(x) = v;
  der(v) = force.f;
  force.x = x;
  force.v = v;
end WithDamper;
WithSpring: x(1) = -1.00633  analytic -1.00633
WithDamper: x(1) = 1.43233  analytic 1.43233
WithStiff : x(1) = 1.00568  analytic 1.00568
```

- `WithDamper` の `instantiateModel` の結果で、`force` が `Spring` から `Damper` に変わっている（`force.c = 2.0`）。
- 解析解との比較（x(0) = 1、v(0) = 1）。`WithSpring`: `cos(w) + sin(w)/w`（`w = sqrt(10)`）、`WithDamper`: `v = exp(-2t)` から `1 + (1 - exp(-2))/2`、`WithStiff`（`force(k = 40)` の修飾）。いずれも一致した。
- `redeclare` で型を差し替えたとき、元の宣言に付いた修飾がどうなるかは、**拘束型を書いたかどうか**で変わる（仕様 7.3.2 節）。拘束型を**省略**した宣言では、宣言の型が拘束型になり、元の宣言の修飾も拘束型の修飾になって、再宣言に**合成されて引き継がれる**（同じ要素の修飾は再宣言側が優先。仕様の例: `replaceable A a(x = 1)` を `redeclare B a(y = 2)` で再宣言すると `B a(x = 1, y = 2)`）。そのため新しい型に無い要素（`Damper` に `k`）への修飾は誤りになり、OpenModelica 1.27.2 も「Modified element k not found in class Damper」とエラーにした。`constrainedby Force` を**書いた**宣言（`replaceable Spring force(k = 7) constrainedby Force`）では、宣言に付けた `k = 7` は引き継がれず、引き継がれるのは拘束型に付けた修飾（`constrainedby Force(...)`）だけである。OpenModelica 1.27.2 も、この場合は `k = 7` を出さず（`force.c` だけが残る）成功した。`constrainedby Force(k = 7)` と書けば `Force` に `k` が無いのでエラーになる。
- 再宣言の規則（仕様 7.3.3 節）:
  - `replaceable` な要素だけが新しい型に再宣言できる。
  - 新しい型は、拘束型と**互換**（拘束型の要素をすべて持つ）でなければならない。
  - `constant` な要素は再宣言できない。`final` な要素も。
  - `protected` を `public` に、またはその逆に変えられない。
  - 再宣言で、`public`／`protected`・`inner`／`outer`・`flow`・`parameter` などの接頭辞は、**新しい宣言に書かなければ元のものが引き継がれる**（7.3 節）。

エラーになる例。

```modelica
loadFile("c5_redecl.mo");
checkModel(BadRedeclare1);
getErrorString();
checkModel(BadRedeclare2);
getErrorString();
```

```text
true
""
"[c5_redecl.mo:41:11-41:33:writable] Error: Redeclaration with a new type requires 'force' to be replaceable.
"
""
"[c5_redecl.mo:28:3-28:14:writable] Error: Variable force.x not found in scope Oscillator.
"
```

- `BadRedeclare1`: `replaceable` でない `force` を `redeclare` しようとして、「`replaceable` が必要」とエラー。
- `BadRedeclare2`: `Force` と互換でない `NotSubtype`（`x`・`v` が無い）で再宣言すると、`Oscillator` の中の `force.x` が見つからず、エラー。互換性の違反は、**使う側の式が壊れる形で**報告された（OpenModelica のメッセージ）。

> 〔補足〕`class extends`（7.3.1 節）、`inner`／`outer`（5.4 節）、`break`（7.2.7 節）は、この教材では実行していない。

---

## 判断の型

1. **共通部分があるなら基底クラスに**: 変数・方程式を `partial` な基底にまとめ、違いだけを派生クラスに書く。
2. **値の違いは修飾、構造の違いは再宣言**: パラメータを変えるだけなら `(m = 2)`。部品の種類そのものを変えるなら `replaceable` と `redeclare`。
3. **差し替え点は少なく、拘束型を付ける**: `replaceable ... constrainedby Base` で、差し替え先が満たすべき最小の形を明示する。
4. **変えてほしくない値は `final`**: `final parameter` や `final` な修飾で守る。
5. **修飾の名前の綴りに注意**: 存在しない名前はエラーになる（`kk`）。

## 落としやすい点

1. **`partial` のクラスをそのまま使う**: 部品にもシミュレーションにも使えない。
2. **`final` を修飾しようとする**（エラー）。
3. **同じ要素を二重に修飾する**（エラー。`extends` の修飾と部品の修飾が重なる場合を含む）。
4. **`replaceable` でない要素を `redeclare` する**（エラー）。
5. **拘束型と互換でない型で再宣言する**: 変数が足りないなど。
6. **同名要素の継承**: 同一でなければエラー。自分で宣言した名前と継承した名前が衝突しても同様。
7. **`constant` は `final` でなければ修飾できる**ことを知らない。
8. **`protected extends`**: 基底の要素が外から見えなくなる。
9. **`redeclare` の後で、元の修飾が残る**ことを忘れる（元の宣言・拘束型の修飾が合成されて引き継がれる。同じ要素は再宣言側が優先）。

---

## 事実 → 根拠（仕様の節・URL・実行）

仕様 = Modelica Language Specification 3.7（<https://specification.modelica.org/maint/3.7/>）。OM = OpenModelica 1.27.2。

| 事実 | 根拠 |
| --- | --- |
| 派生クラスは基底クラスの要素をすべて継承し、`final` でないものを修飾できる | 仕様 7.1 節。実行：`c5_extends`（`Drag`） |
| 多重継承ができる | 仕様 7.1.1 節 |
| `protected extends` は基底の要素をすべて `protected` にする。`public extends` は元の公開範囲を保つ | 仕様 7.1.2 節。実行：`c5_multi`（`Prot`） |
| 継承できる専用クラスの組み合わせは制限される | 仕様 7.1.3 節 |
| 同名の要素は、同一なら 1 つにまとめ、同一でなければエラー | 仕様 5.6.1.4 節・4.2 節。実行：`c5_multi` |
| `partial` の型をシミュレーションモデルで使うのはエラー | 仕様 4.4 節。実行：`c5_partial`（OM は `checkModel` を通し、`simulate` で拒否） |
| 同じ要素を 2 回修飾するのはエラー。ドット付き名の修飾は合成される | 仕様 7.2.4 節。実行：`c5_modify`（`ModTwice`・`ModDeep`） |
| `final` な要素は修飾も再宣言もできない。`final` 要素の中の要素も `final` | 仕様 7.2.6 節。実行：`c5_modify`（`ModFinal`） |
| `constant` は `final` でなければ修飾で変えられる | 仕様 4.5.1 節。実行：`c5_modify`（`ModConst`） |
| 存在しない要素の修飾はエラー（OM のメッセージ） | 実行：`c5_modify`（`ModUnknown`） |
| `redeclare` は修飾の中でも要素としても書ける。`replaceable` は自動的に `redeclare` として扱われる | 仕様 7.3 節 |
| 再宣言では、書かなかった接頭辞（`public`／`protected`・`flow`・`parameter` など）が元の宣言から引き継がれる | 仕様 7.3 節 |
| 拘束型を省略すると、宣言した型が拘束型になり、元の宣言の修飾も拘束型の修飾として後続の再宣言に合成されて引き継がれる（再宣言側が優先）。拘束型を書いた宣言では、宣言自身の修飾は引き継がれず、拘束型に付けた修飾だけが引き継がれる。OM も同じ（省略した宣言は `Modified element k not found in class Damper` のエラー、`constrainedby Force` を書いた宣言は `force.k` が出ず成功）（**OM は仕様に沿う**） | 仕様 7.3.2 節。実行：`pa5`（再宣言の検算）・追加の `instantiateModel` |
| `replaceable` な要素だけを、拘束型と互換な新しい型に再宣言できる。`constant`・`final` は再宣言できない。`protected` と `public` は変えられない | 仕様 7.3.3 節。実行：`c5_redecl2`（`BadRedeclare1`） |
| 力の発生源を差し替えた振動子が解析解と一致する | 実行：`c5_redecl`（`x(1) = -1.00633`・`1.43233`・`1.00568`） |
| `class extends`・`inner`／`outer`・`break` | 仕様 7.3.1・5.4・7.2.7 節。〔補足〕実行していない。カードにしない |
