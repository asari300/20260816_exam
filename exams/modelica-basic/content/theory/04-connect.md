---
title: コネクタと接続（potential・flow・connect の意味、因果つきコネクタ）
order: 4
field: コネクタと接続
desc: connector の potential 変数と flow 変数、connect が作る方程式（等値と和ゼロ）、inside と outside、未接続の flow、コネクタの釣り合い、input／output のコネクタ、stream と expandable の概要
---

# コネクタと接続（potential・flow・connect の意味、因果つきコネクタ）

この章が終わると、次のことができる。

- `connector` に **ポテンシャル変数**（potential）と **流れ変数**（flow）を宣言し、物理の接続点を表せる。
- `connect(a, b)` が**どんな方程式を作るか**（ポテンシャルは等値、流れは和が 0）と、内側・外側のコネクタで符号が変わることを説明できる。
- 部品を `connect` でつないで回路を組み、解析解と照合できる。
- **未接続の流れ変数は 0 になる**ことと、**流れの符号の約束が部品の側にある**ことを知っている。
- コネクタの釣り合い（流れ変数の数 ＝ ポテンシャル変数の自由度）と、`input`／`output` を持つコネクタ（ブロック線図）の規則を知っている。
- `stream` と `expandable` が何のためにあるか、概要を言える。

教材全体での比重は **10%**（教材独自の配分）。仕様 3.7 の 9 章（と 15 章の導入）が中心。例は OpenModelica 1.27.2、標準ライブラリは MSL 4.1.0。

---

## 1. コネクタの変数

部品どうしが接する点を `connector` で表す。コネクタの変数は 3 種類に分かれる（仕様 9 章・15 章）。

| 種類 | 宣言 | 例（電気） | 例（並進） | 例（熱） |
| --- | --- | --- | --- | --- |
| ポテンシャル（across） | 接頭辞なし | 電位 `v` | 位置 `s` | 温度 `T` |
| 流れ（through） | `flow` | 電流 `i` | 力 `f` | 熱流量 `Q_flow` |
| ストリーム | `stream` | （流体の比エンタルピーなど） | | |

MSL 4.1.0 の `Modelica.Electrical.Analog.Interfaces.Pin` は、`SI.ElectricPotential v` と `flow SI.Current i`（「ピンへ流れ込む電流」）。
`Mechanics.Translational.Interfaces.Flange` は `SI.Position s` と `flow SI.Force f`、`Thermal.HeatTransfer.Interfaces.HeatPort` は `SI.Temperature T` と `flow SI.HeatFlowRate Q_flow`（「外から部品へ流れ込む向きが正」）。

- **流れ変数の正の向き**（ほとんどのライブラリで「部品へ流れ込む向きが正」）は、**ライブラリの約束**で、言語の規則ではない。言語が決めるのは、次節の「和が 0」の式である。自作の部品を MSL の部品とつなぐなら、同じ約束に合わせる。
- `flow` は `Real`（または `Integer`）の部分型にだけ付けられる（仕様 4.4.2.2）。
- コネクタ部品は `parameter`・`constant` にできない（仕様 9.3 節）。

---

## 2. connect の意味

`connect(a, b)` は、**関数呼び出しではなく、方程式を作る宣言**である。意味は次の 3 段階（仕様 9.1・9.2 節）。

1. `connect` ごとに、両方のコネクタの**同名の変数**を組にして、**接続集合**（connection set）を作る。同じ変数を含む集合は**合併**する（つなぎ方を重ねても、1 つの集合になる）。
2. **ポテンシャル変数**の集合には、すべてが**等しい**という方程式を作る（`a1 = a2 = ... = an`）。
3. **流れ変数**の集合には、**和が 0** という方程式を作る（`z1 + z2 + ... + zn = 0`）。ただし符号は、**内側**（inside）のコネクタの変数が `+`、**外側**（outside）のコネクタの変数が `-`。

内側と外側は、**その `connect` を書いたクラスから見て**決まる（仕様 9.1.2 節）。そのクラスの**自分のコネクタ**は外側、**部品のコネクタ**（`m.c`）は内側。

- 1 つの接続集合には、流れ変数だけ、またはそうでない変数だけが入る（9.1.1 節）。
- **どこにもつながれていない内側（inside）のコネクタの流れ変数は、それだけの集合を作り、0 になる**（9.2 節）。電流が流れ出る先がない部品の端子は、電流 0 の端子になる。外側のコネクタ（自分のクラスの公開コネクタ）は、この規則の対象ではない（下の `Hub` の `p.i = 0.0` を参照）。
- 両方のコネクタは、**同じ名前・同じ次元の要素**を持ち、同名の要素は**同じ型**で、`flow` は `flow` どうし（9.3 節）。ポテンシャル変数と流れ変数を取り違えるとエラー。

小さい例で、どんな方程式になるか確かめる。

```modelica
connector Pin
  Real v;
  flow Real i;
end Pin;

model Dummy "端子を 1 つだけ持つ部品"
  Pin p;
end Dummy;

model Inside3 "3 つの部品の端子を 1 点につなぐ（すべて内側のコネクタ）"
  Dummy a, b, c;
equation
  connect(a.p, b.p);
  connect(b.p, c.p);
end Inside3;

model Hub "自分の外側のコネクタ p を、内側の 2 つにつなぐ"
  Pin p;
  Dummy d1, d2;
equation
  connect(p, d1.p);
  connect(d1.p, d2.p);
end Hub;

model Open "端子 d.p をどこにもつながない"
  Dummy d;
end Open;
```

```modelica
echo(false);
loadFile("c4_sets.mo");
print(instantiateModel(Inside3));
print(instantiateModel(Hub));
print(instantiateModel(Open));
```

```text
class Inside3 "3 つの部品の端子を 1 点につなぐ（すべて内側のコネクタ）"
  Real a.p.v;
  Real a.p.i;
  Real b.p.v;
  Real b.p.i;
  Real c.p.v;
  Real c.p.i;
equation
  b.p.v = c.p.v;
  b.p.v = a.p.v;
  c.p.i + b.p.i + a.p.i = 0.0;
end Inside3;
class Hub "自分の外側のコネクタ p を、内側の 2 つにつなぐ"
  Real p.v;
  Real p.i;
  Real d1.p.v;
  Real d1.p.i;
  Real d2.p.v;
  Real d2.p.i;
equation
  d1.p.v = d2.p.v;
  d1.p.v = p.v;
  d2.p.i + d1.p.i - p.i = 0.0;
  p.i = 0.0;
end Hub;
class Open "端子 d.p をどこにもつながない"
  Real d.p.v;
  Real d.p.i;
equation
  d.p.i = 0.0;
end Open;
```

- `Inside3`: 3 つの部品の端子を 1 点に集めた。電位はすべて等しく、電流は `c.p.i + b.p.i + a.p.i = 0`（キルヒホッフの電流則そのもの）。
- `Hub`: 自分のコネクタ `p`（外側）と部品 2 個（内側）をつないだ。`d2.p.i + d1.p.i - p.i = 0` と、**外側の `p.i` だけ符号が `-`**。
  `p.i = 0.0` は、`Hub` を単独でシミュレーションすると外に何もつながっていない `p` の流れが 0 になる、という OpenModelica の出力である〔補足〕: この式の仕様上の根拠は確かめていない。
- `Open`: どこにもつながない `d.p` は、`d.p.i = 0.0` になる。電位 `d.p.v` には方程式がつかない。

---

## 3. 部品をつないで回路を作る

電気の 2 端子部品の基底 `OnePort` を作り、`extends` で抵抗・コンデンサ・電圧源を作る（`extends` は 5 章）。`connect` で RC 回路を組む。

```modelica
connector Pin "電気の端子"
  Real v "電位 [V]（ポテンシャル変数）";
  flow Real i "端子へ流れ込む電流 [A]（流れ変数）";
end Pin;

partial model OnePort "2 端子の部品の共通部分"
  Pin p;
  Pin n;
  Real v "p から n への電圧降下";
  Real i "p から n へ流れる電流";
equation
  v = p.v - n.v;
  p.i + n.i = 0;
  i = p.i;
end OnePort;

model Resistor
  extends OnePort;
  parameter Real R = 1000;
equation
  v = R * i;
end Resistor;

model Capacitor
  extends OnePort;
  parameter Real C = 1e-3;
  Real vc(start = 0, fixed = true);
equation
  vc = v;
  C * der(vc) = i;
end Capacitor;

model ConstantVoltage
  extends OnePort;
  parameter Real V = 5;
equation
  v = V;
end ConstantVoltage;

model Ground
  Pin p;
equation
  p.v = 0;
end Ground;

model Circuit "電圧源 - 抵抗 - コンデンサ の閉回路"
  ConstantVoltage source(V = 5);
  Resistor r(R = 1000);
  Capacitor c(C = 1e-3);
  Ground gnd;
equation
  connect(source.p, r.p);
  connect(r.n, c.p);
  connect(c.n, source.n);
  connect(source.n, gnd.p);
end Circuit;
```

```modelica
echo(false);
loadFile("c4_circuit.mo");
print(checkModel(Circuit) + "\n");
simulate(Circuit, stopTime = 3, numberOfIntervals = 30, tolerance = 1e-8);
for t in {1.0, 3.0} loop
  print("t=" + String(t) + "  c.vc simulated " + String(val(c.vc, t))
        + "  analytic " + String(5 * (1 - exp(-t))) + "\n");
end for;
print("t=1  i(source) simulated " + String(val(source.i, 1.0)) + "  analytic (V/R) exp(-1) = " + String(5 / 1000 * exp(-1.0)) + "\n");
```

```text
Check of Circuit completed successfully.
Class Circuit has 21 equation(s) and 21 variable(s).
15 of these are trivial equation(s).
t=1  c.vc simulated 3.1606  analytic 3.1606
t=3  c.vc simulated 4.75106  analytic 4.75106
t=1  i(source) simulated -0.0018394  analytic (V/R) exp(-1) = 0.0018394
```

- 数値は、1 章の RC 回路の解析解（`5 (1 - exp(-t))`）と一致した。電流は `-V/R exp(-t)` で、**電源の電流 `source.i` は負**になる。`source.i = source.p.i` は `p` へ**流れ込む**電流で、電源は `p` から電流を送り出すので負になる。**符号は約束どおり**。
- `Ground` が電位 0 を与える。**電位は差しか決まらないので、基準を 1 か所与える**（無いと電位が決まらず、OpenModelica 1.27.2 は翻訳で失敗する。11 章 2 節）。
- 方程式 21 本・未知数 21 個で釣り合う。`connect` が作る方程式（電位の等値 4 本・電流の和 3 本）も数に入っている。

### 3-1. 符号を間違えると何が起きるか

流れ変数の向きの約束を破ると、**エラーにならず、物理的に誤った結果**になる。

```modelica
model WrongSign "抵抗の電流式の符号を取り違えた部品（p.i + n.i = 0 の代わりに p.i = n.i）"
  Pin p;
  Pin n;
  parameter Real R = 1000;
  Real v;
  Real i;
equation
  v = p.v - n.v;
  p.i = n.i;           // 本来は p.i + n.i = 0
  i = p.i;
  v = R * i;
end WrongSign;

model CircuitWrong
  ConstantVoltage source(V = 5);
  WrongSign r;
  Capacitor c;
  Ground gnd;
equation
  connect(source.p, r.p);
  connect(r.n, c.p);
  connect(c.n, source.n);
  connect(source.n, gnd.p);
end CircuitWrong;

model CircuitOpen "コンデンサの n 端子をどこにもつながない"
  ConstantVoltage source(V = 5);
  Resistor r;
  Capacitor c;
  Ground gnd;
equation
  connect(source.p, r.p);
  connect(r.n, c.p);
  connect(source.n, gnd.p);
end CircuitOpen;
```

```modelica
echo(false);
loadFile("c4_circuit.mo");
loadFile("c4_sign.mo");
simulate(Circuit, stopTime = 1, numberOfIntervals = 10);
print("正しい回路  : c.vc(1) = " + String(val(c.vc, 1.0)) + ", source.i(1) = " + String(val(source.i, 1.0)) + "\n");
simulate(CircuitWrong, stopTime = 1, numberOfIntervals = 10);
print("符号の誤り  : c.vc(1) = " + String(val(c.vc, 1.0)) + ", source.i(1) = " + String(val(source.i, 1.0)) + ", r.i(1) = " + String(val(r.i, 1.0)) + "\n");
simulate(CircuitOpen, stopTime = 1, numberOfIntervals = 10);
print("端子を開放  : c.vc(1) = " + String(val(c.vc, 1.0)) + ", r.i(1) = " + String(val(r.i, 1.0)) + ", c.n.v(1) = " + String(val(c.n.v, 1.0)) + "\n");
```

```text
正しい回路  : c.vc(1) = 3.16061, source.i(1) = -0.00183939
符号の誤り  : c.vc(1) = -8.59143, source.i(1) = -0.0135914, r.i(1) = 0.0135914
端子を開放  : c.vc(1) = 0, r.i(1) = 0, c.n.v(1) = 5
```

- `WrongSign` は、`p.i + n.i = 0`（流れ込む電流の和が 0）を `p.i = n.i` と書いた抵抗。検査も翻訳も通り、コンデンサ電圧が `-8.59` V と**電源 5 V を超えた誤った値**になった。**この種の誤りは数値が妥当か自分で確かめるしかない**。
- `CircuitOpen`（コンデンサの `n` を開放）: 未接続の `c.n.i` が 0 になり、回路に電流が流れず、`c.vc` は 0 のまま、`c.n.v = 5` と決まった。**未接続の端子はエラーにならず、黙って電流 0 になる**。つなぎ忘れに気づきにくい。

---

## 4. コネクタの釣り合い

仕様は、`connector` クラスに**釣り合い**を求める（9.3.1 節）。**流れ変数の数 ＝ ポテンシャル変数の自由度の和**。電気の `Pin`（`v` 1 個・`i` 1 個）は釣り合う。
理由は 3 章の数え方につながる。部品を使う側からは、その部品の公開コネクタの `flow`（と `input`）の数だけ方程式（`connect` が作る和ゼロの式）が与えられると数える（仕様 4.8 節の定義 4.4）。ポテンシャル変数は部品の中で決まるので、**個数が合わないと部品を使うときに方程式が過不足になる**。

- 例外: `partial`・`expandable` のコネクタと、`input`・`output`・`stream`・`flow` を持たない**単純コネクタ**（時間で変わる変数を持つもの）。単純コネクタの部品は `input`・`output` か `protected` で宣言する（9.3.1 節）。因果つきのコネクタ（`input`・`output` だけを持つ。下の 5 節）は、流れ変数もポテンシャル変数も無いので 0 ＝ 0 で釣り合う。
- `Pin` の配列版 `Pin p[m]` を入れた階層コネクタも、全体で数が合っていればよい。

```modelica
connector Pin
  Real v;
  flow Real i;
end Pin;

connector BadPin "流れ変数が無い"
  Real v;
end BadPin;

connector BadPin2 "ポテンシャル 2 つに対して流れ 1 つ"
  Real v1;
  Real v2;
  flow Real i;
end BadPin2;

model UseBad
  BadPin a;
  BadPin2 b;
end UseBad;

connector RealOut = output Real;
connector RealIn = input Real;

block Source "定数を出力する"
  RealOut y;
equation
  y = 1;
end Source;

block Sink "入力を受ける"
  RealIn u;
  Real z = u;
end Sink;

model TwoSources "出力どうしをつなぐ"
  Source s1;
  Source s2;
  Sink k;
equation
  connect(s1.y, s2.y);
  connect(s1.y, k.u);
end TwoSources;

model PinFlowToPot "流れ変数とポテンシャル変数を取り違える"
  connector P1
    Real v;
    flow Real i;
  end P1;
  connector P2
    flow Real v;
    Real i;
  end P2;
  P1 a;
  P2 b;
equation
  connect(a, b);
end PinFlowToPot;
```

```modelica
loadFile("c4_bad.mo");
checkModel(UseBad);
getErrorString();
checkModel(PinFlowToPot);
getErrorString();
checkModel(TwoSources);
simulate(TwoSources);
getErrorString();
```

```text
true
"Check of UseBad completed successfully.
Class UseBad has 1 equation(s) and 4 variable(s).
1 of these are trivial equation(s)."
"[c4_bad.mo:17:3-17:11:writable] Warning: Connector a is not balanced: The number of potential variables (1) is not equal to the number of flow variables (0).
[c4_bad.mo:18:3-18:12:writable] Warning: Connector b is not balanced: The number of potential variables (2) is not equal to the number of flow variables (1).
"
""
"[c4_bad.mo:56:3-56:16:writable] Error: The connectors in connect(a, b) are not type compatible.
"
"Check of TwoSources completed successfully.
Class TwoSources has 5 equation(s) and 4 variable(s).
5 of these are trivial equation(s)."
record SimulationResult
    resultFile = "",
    messages = "Failed to build model: TwoSources"
end SimulationResult;
"Error: Too many equations, over-determined system. The model has 5 equation(s) and 4 variable(s).
[c4_bad.mo:41:3-41:21:writable] Warning: Equation 2 (size: 1) s1.y = s2.y is not big enough to solve for enough variables.
  Remaining unsolved variables are:
  Already solved: s1.y, s2.y
  Equations used to solve those variables:
    Equation 3 (size: 1): s1.y = 1.0
    Equation 4 (size: 1): s2.y = 1.0
"
```

- `BadPin2`（ポテンシャル 2・流れ 1）は、仕様が求める釣り合い（流れ変数の数 ＝ ポテンシャルの自由度の和）に反する。OpenModelica は**警告**を出し、`checkModel` は成功した。
- `BadPin`（ポテンシャル 1・流れ 0）は、仕様の言う**単純コネクタ**（時間で変わる変数を持ち、`input`・`output`・`stream`・`flow` を持たない）なので、釣り合いの規則の対象外である。ただし単純コネクタの部品は `input`・`output` か `protected` で宣言しなければならず（9.3.1 節）、この例の `BadPin a;` はその点で仕様違反になる。OpenModelica はこれも「釣り合っていない」という警告で報告した（理由の書き方が仕様と違う。OpenModelica の挙動）。
- `--strict`（「言語の規則をより厳しく守らせる」オプション。OpenModelica）を指定すると、同じ違反がエラーになった。

```modelica
loadFile("c4_bad.mo");
setCommandLineOptions("--strict");
checkModel(UseBad);
getErrorString();
```

```text
true
true
""
"[c4_bad.mo:17:3-17:11:writable] Error: Connector a is not balanced: The number of potential variables (1) is not equal to the number of flow variables (0).
"
```
- `PinFlowToPot`: 流れ変数 `i` とポテンシャル変数 `v` を入れ替えた 2 つのコネクタを `connect` すると、**型が互換でない**エラー（仕様 9.3 節）。

---

## 5. 因果つきのコネクタ（ブロック線図）

`input`／`output` を付けた変数だけのコネクタは、**信号**を表す。`connector RealOutput = output Real;` のように短く宣言する。MSL では `Modelica.Blocks.Interfaces.RealInput`・`RealOutput`。

- 信号の接続には**向き**がある。`output` は `input` につなぐ（仕様 9.3 節：流れ・ストリーム・因果の変数は同種どうし）。
- 1 つの接続集合に**信号の源は 1 つ**まで（内側の `output` か、公開の外側の `input` が 1 つ）。源が 1 つも無い集合は、`partial` でなければ許されない。
- 因果つきのコネクタ（`input`・`output` の変数だけ）には**流れ変数もポテンシャル変数も無い**（`input`・`output` はポテンシャルに数えない）ので、4 節の釣り合いは 0 ＝ 0 で成り立つ（9.3.1 節）。

`TwoSources`（出力 `s1.y` と `s2.y` を直接つなぐ）は、仕様の規則（信号の源は 1 つまで）に反する。OpenModelica の `checkModel` は通ったが、翻訳で**過決定**として失敗した（`c4_bad` の後半。方程式 5 本・未知数 4 個）。**因果つきのコネクタの向きの違反は、釣り合いの崩れとして現れる**ことがある。

---

## 6. stream と expandable（概要だけ）

- **stream コネクタ**: ポテンシャルと流れの 2 種類では、流体の**対流で運ばれる量**（比エンタルピーなど）を数値的に安定に書けない。そこで 3 つ目の `stream` 変数を足す（仕様 15 章の導入）。
  `stream` 変数の値は、「流体がその端子から**出ていく**と仮定したときの量」。1 つのコネクタに `flow` 変数がちょうど 1 つ必要。向きに応じた値を取り出す `inStream`・`actualStream` が使える。この教材では `stream` の方程式を扱わない（仕様 15 章・付録 C）。
- **expandable コネクタ**: 接続するときに要素を**後から足せる**コネクタで、制御信号をまとめる「バス」に使う（仕様 9.1.3 節）。釣り合いの規則の対象外。この教材では扱わない。

---

## 判断の型

1. **物理の接続点か、信号か**: 物理量が両方向にやり取りされるなら potential と flow のペア。一方向の信号なら `input`／`output`。
2. **コネクタの変数の選び方**: 各領域で「保存される量」が flow、「差が駆動力になる量」が potential。電気は電流（保存）と電位、並進は力と位置、熱は熱流量と温度。
3. **流れの向きはライブラリの約束に合わせる**: MSL は「部品へ流れ込む向きが正」。自作の部品も揃える。
4. **基準を 1 つ与える**: 電位の `Ground`、機械の固定端など、potential の基準になる部品が要る。
5. **`connect` は部品の外側（上位のモデル）に書く**: 部品の中の方程式は、自分のコネクタの変数だけで書く。
6. **未接続の端子は電流 0**: 意図して開放するなら良い。つなぎ忘れに注意し、検査の個数で気づく。

## 落としやすい点

1. **流れの向きの取り違え**: `p.i + n.i = 0` を `p.i = n.i` と書くなど。エラーにならず、誤った結果になる（3-1 節）。
2. **釣り合わないコネクタ**: 流れ変数の数がポテンシャルと合わない。OpenModelica は警告にとどまる。
3. **未接続の端子**: 電流 0 として黙って扱われる（3-1 節）。
4. **基準電位の欠落**: `Ground` が無いと電位が決まらない（OpenModelica 1.27.2 は翻訳で失敗する。11 章 2 節）。
5. **ポテンシャルと流れの取り違え**: 型が互換でないエラー。
6. **信号の源が複数**: 出力どうしの接続は過決定になる。
7. **`connect` を `algorithm` 節に書く**: 書けない（`equation` 節だけ。仕様 9.3 節）。
8. **コネクタに `parameter`／`constant` を付ける**: 書けない（9.3 節）。
9. **`connect` を関数呼び出しだと思う**: 方程式を作る宣言で、実行順は無い。
10. **内側・外側の符号**: 上位モデルの自分のコネクタ（外側）は和ゼロの式で `-`。

---

## 事実 → 根拠（仕様の節・URL・実行）

仕様 = Modelica Language Specification 3.7（<https://specification.modelica.org/maint/3.7/>）。OM = OpenModelica 1.27.2。

| 事実 | 根拠 |
| --- | --- |
| `connect` は 2 つのコネクタ参照を取り、配列は要素どうしを組にする | 仕様 9.1 節 |
| 接続集合は流れ変数だけ、またはそうでない変数だけを含む | 仕様 9.1.1 節 |
| 内側・外側のコネクタの定義 | 仕様 9.1.2 節 |
| ポテンシャルは等値、流れは和が 0（内側 `+`、外側 `-`） | 仕様 9.2 節。実行：`c4_sets`（`Inside3`・`Hub`） |
| 未接続の内側コネクタの流れ変数は 0 になる（流れ変数 1 個だけの接続集合が作られる） | 仕様 9.2 節。実行：`c4_sets`（`Open`）・`c4_sign`（`CircuitOpen`） |
| 同名要素の型・次元の一致、`flow` は `flow` どうし、因果つきは因果つきどうし | 仕様 9.3 節。実行：`c4_bad`（`PinFlowToPot`のエラー） |
| コネクタ部品は `parameter`・`constant` にできない | 仕様 9.3 節 |
| 接続集合の同名変数の `quantity` は一致が必要 | 仕様 9.3 節 |
| 信号の源は接続集合に 1 つまで。源が無いのは `partial` でなければ許されない | 仕様 9.3 節 |
| コネクタの釣り合い（流れ変数の数 ＝ ポテンシャルの自由度の和） | 仕様 9.3.1 節 |
| 釣り合わないコネクタ（`BadPin2`）を OM は警告にとどめ、`--strict` でエラーにする。単純コネクタ（`BadPin`）は仕様では釣り合いの対象外だが、OM は同じ警告を出す（**OM の挙動**） | 実行：`c4_bad`（`UseBad`）・`c4_strict` |
| 出力どうしの接続は OM の `checkModel` を通るが、`simulate` が過決定で失敗する（**OM の挙動**） | 実行：`c4_bad`（`TwoSources`） |
| MSL の `Pin`・`Flange`・`HeatPort` の変数と流れの向きの約束 | MSL 4.1.0 のソース（`Electrical/Analog/Interfaces/Pin.mo`・`Mechanics/Translational/Interfaces/Flange.mo`・`Mechanics/Rotational/Interfaces/Flange.mo`・`Thermal/HeatTransfer/Interfaces/HeatPort.mo`） |
| 流れの正の向き（「部品へ流れ込む向き」）は言語の規則ではなく、ライブラリの約束 | 仕様 9.2 節（和ゼロの式の符号しか定めない）・MSL のコメント |
| RC 回路を `connect` で組むと解析解と一致する（`t = 1` で 3.1606） | 実行：`c4_circuit` |
| 符号を取り違えると検査は通るが、誤った結果になる（`c.vc(1) = -8.59`） | 実行：`c4_sign` |
| `stream` 変数の意味と、`flow` 変数が 1 つ必要なこと | 仕様 15 章の導入・15.1 節 |
| `expandable` コネクタの存在 | 仕様 9.1.3 節 |
| `Hub` の `p.i = 0.0` の仕様上の根拠 | 〔補足〕確かめていない。カードにしない |
