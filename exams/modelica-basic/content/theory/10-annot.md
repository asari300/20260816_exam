---
title: 注釈と実験設定（annotation・experiment・Documentation・単位・版）
order: 10
field: 注釈と実験設定
desc: annotation の書式と制約、experiment による実験設定とその継承、Documentation、HideResult・Evaluate・Icon の位置づけ、版と依存（version・uses・conversion）、単位の検査
---

# 注釈と実験設定（annotation・experiment・Documentation・単位・版）

この章が終わると、次のことができる。

- `annotation` が**計算の意味を変えない**付加情報であることと、その書式の規則を説明できる。
- `experiment` で開始時刻・終了時刻・許容誤差・出力間隔をモデルに持たせ、継承と上書きの規則を使える。
- `Documentation`・`HideResult`・`Evaluate`・`Icon` が何のための注釈かを言い分けられる。
- `version`・`uses`・`conversion` でライブラリの版と依存を宣言できる。
- `unit` の不整合を処理系の警告で見つけられる。

教材全体での比重は **6%**（教材独自の配分）。仕様 3.7 の 18 章が中心。例は OpenModelica 1.27.2。

---

## 1. annotation とは

`annotation(...)` は、クラスや要素の末尾に付ける**付加情報**（仕様 18 章）。

- 書式は**修飾**（`a = 値`、`名前(…)`）と同じ。注釈の意味は、同名のコンポーネント宣言（値の修飾）か同名のレコードクラス（レコードの修飾）として解釈される（18.1 節）。
- **方程式の意味を変えない**。実験設定・文書・図・ツールへの指示を運ぶ。
- 空の注釈（`annotation(Dialog())`）は意味が無い。値の無い要素だけの注釈（`annotation(Dialog)`）は**非推奨**（18.2 節）。
- 注釈の中では、**`final`・`each`・`redeclare`・`replaceable`・`constrainedby` を使ってはならない**（18.2 節。`final experiment(StopTime = 2)` で継承先の上書きを防ぐことはできない）。
- **ベンダー固有の注釈**は、識別子が `__ベンダー名` で始まる。他の処理系は解釈しなくてよいが、**ファイルを保存するときは、そのまま残さなければならない**（18.4 節）。

注釈は仕様の側では「ツールが読む」もので、**扱いは処理系ごとに違う**。以下、動作は OpenModelica 1.27.2 のもの。

---

## 2. experiment

```modelica
annotation(experiment(StartTime = 1, StopTime = 3, Interval = 0.5, Tolerance = 1e-8));
```

| 項目 | 意味（仕様 18.7 節） | 既定 |
| --- | --- | --- |
| `StartTime` | 開始時刻 [s] | 0 |
| `StopTime` | 終了時刻 [s] | （無い。処理系が決める） |
| `Interval` | 結果の出力の時間間隔（「適切な時間分解能」） [s] | 処理系が決める |
| `Tolerance` | 積分の相対許容誤差 | 処理系が決める |

- `Interval`・`Tolerance` を省略したときは、**ツールが適切な既定値を使う**。
- **継承される**: 派生クラスは、項目ごとに上書きできる（仕様 18.7 節）。部分モデルにも書ける。
- **`StopTime` を持つ非 partial モデルは、シミュレーションできるモデルでなければならない**（仕様 18.7 節）。
- ツールは、モデルを書き換えずに、これらの設定を上書きしてよい。

```modelica
model Decay "x' = -x。実験設定を annotation で持つ"
  Real x(start = 1, fixed = true);
equation
  der(x) = -x;
  annotation(experiment(StartTime = 1, StopTime = 3, Interval = 0.5, Tolerance = 1e-8));
end Decay;

model DecayChild "継承した実験設定のうち StopTime だけを上書きする"
  extends Decay;
  annotation(experiment(StopTime = 2));
end DecayChild;

model DecayNone "experiment なし"
  Real x(start = 1, fixed = true);
equation
  der(x) = -x;
end DecayNone;
```

```modelica
echo(false);
loadFile("c10_exp.mo");
(a, b, c, d, e) := getSimulationOptions(Decay);
print("Decay      start / stop / tolerance / numberOfIntervals / interval = " + String(a) + " / " + String(b) + " / " + String(c) + " / " + String(d) + " / " + String(e) + "\n");
(a, b, c, d, e) := getSimulationOptions(DecayChild);
print("DecayChild start / stop / tolerance / numberOfIntervals / interval = " + String(a) + " / " + String(b) + " / " + String(c) + " / " + String(d) + " / " + String(e) + "\n");
(a, b, c, d, e) := getSimulationOptions(DecayNone);
print("DecayNone  start / stop / tolerance / numberOfIntervals / interval = " + String(a) + " / " + String(b) + " / " + String(c) + " / " + String(d) + " / " + String(e) + "\n");
simulate(Decay);
print("Decay: x(1) = " + String(val(x, 1.0)) + ", x(3) = " + String(val(x, 3.0)) + "  analytic exp(-2) = " + String(exp(-2.0)) + ", result points = " + String(readSimulationResultSize("Decay_res.mat")) + "\n");
simulate(Decay, stopTime = 2);
print("Decay(stopTime = 2): x(2) = " + String(val(x, 2.0)) + "  analytic exp(-1) = " + String(exp(-1.0)) + "\n");
simulate(DecayChild);
print("DecayChild: x(2) = " + String(val(x, 2.0)) + ", result points = " + String(readSimulationResultSize("DecayChild_res.mat")) + "\n");
```

```text
Decay      start / stop / tolerance / numberOfIntervals / interval = 1 / 3 / 1e-08 / 4 / 0.5
DecayChild start / stop / tolerance / numberOfIntervals / interval = 1 / 2 / 1e-08 / 2 / 0.5
DecayNone  start / stop / tolerance / numberOfIntervals / interval = 0 / 1 / 1e-06 / 500 / 0.002
Decay: x(1) = 1, x(3) = 0.135335  analytic exp(-2) = 0.135335, result points = 6
Decay(stopTime = 2): x(2) = 0.367879  analytic exp(-1) = 0.367879
DecayChild: x(2) = 0.367879, result points = 4
```

- `Decay`: `experiment` どおり、1〜3 秒、許容誤差 1e-8、間隔 0.5（4 区間・結果 6 点）。`x(3) = exp(-2)` と一致（`x' = -x` を `t = 1` から `x = 1` で始めたので `x(t) = exp(-(t - 1))`）。
- `DecayChild`: 継承した `StartTime`・`Tolerance`・`Interval` はそのまま、`StopTime` だけ 2 に上書きされた（結果 4 点）。
- `DecayNone`: `experiment` が無いと OpenModelica の既定値（0〜1 秒、許容誤差 1e-6、500 区間）。**この既定値は処理系のもの**で、仕様にはない。
- `simulate(Decay, stopTime = 2)` のように、**呼び出しの引数が注釈より優先**された（OpenModelica の挙動）。

---

## 3. Documentation・HideResult・Evaluate・Icon

### Documentation

`Documentation(info = "...", revisions = "...")` は、クラスの説明と改訂履歴（仕様 18.5 節）。

- 文字列が `<html>` で始まれば HTML、そうでなければ**そのまま**表示される。リンクには `modelica:/…` の URI で、別のクラスを参照できる。
- `revisions` は `info` と同じ解釈で、印刷では省略してよい。
- ツールが `Documentation` をどう扱うかは、**仕様では定めない**。

### HideResult

`HideResult = true` は、**この変数の結果を表示しないことをモデル作者が提案する**（仕様 18.7 節）。OpenModelica 1.27.2 では、結果ファイルに**その変数が入らない**（`z not found in …_res.mat`。下の `c10_misc`）。

### Evaluate

`Evaluate = true` は、評価できるパラメータを**翻訳時に値が決まるもの（評価済みのパラメータ）にしなければならない**ことを意味し、`false` は、そのパラメータを**評価できないパラメータ**にする（評価できる式が要る場所、たとえば配列の寸法には使えなくなる）。値を記号処理に使うかどうかは、どちらも「作者の提案」（仕様 18.6 節）。計算の結果は変わらず、**計算の効率・変更のしやすさ**に関わる。注釈が無いときの扱いは**ツール依存**。`parameter` と `constant` にだけ付けられる。OpenModelica 1.27.2 は、`Evaluate = false` のパラメータを配列の寸法に使ったモデルを `checkModel` で通した（仕様違反を検査しない例）。

### Icon・Diagram

`Icon`・`Diagram` は、アイコンと図の**図形**の注釈（仕様 18.9 節）。計算には影響しない。MSL のすべての部品が持つ。この教材では**図形の注釈の詳細は扱わない**。

```modelica
model Misc "さまざまな注釈（計算結果には影響しない）"
  parameter Real k = 2 annotation(Evaluate = true, Dialog(group = "係数"));
  Real y(start = 0, fixed = true);
  Real z annotation(HideResult = true);
equation
  der(y) = k;
  z = 3 * y;
  annotation(
    Icon(coordinateSystem(extent = {{-100, -100}, {100, 100}}),
      graphics = {Rectangle(extent = {{-80, 80}, {80, -80}}), Text(extent = {{-60, 20}, {60, -20}}, textString = "%name")}),
    Diagram(coordinateSystem(extent = {{-100, -100}, {100, 100}})),
    __MyVendor(anything = 1),
    experiment(StopTime = 2));
end Misc;

model BadAnn "仕様が禁止する final experiment"
  Real x(start = 0, fixed = true);
equation
  der(x) = 1;
  annotation(final experiment(StopTime = 2));
end BadAnn;
```

```modelica
loadFile("c10_misc.mo");
print(String(checkModel(Misc)) + "\n");
simulate(Misc);
print("y(2) = " + String(val(y, 2.0)) + "  (k t = 4)\n");
print("z(2) = " + String(val(z, 2.0)) + "\n");
getErrorString();
checkModel(BadAnn);
getErrorString();
```

```text
true

record SimulationResult
    resultFile = "Misc_res.mat",
    messages = "LOG_SUCCESS       | info    | The initialization finished successfully without homotopy method.
LOG_SUCCESS       | info    | The simulation finished successfully.
"
end SimulationResult;
y(2) = 4  (k t = 4)

z(2) = nan

"Error: z not found in Misc_res.mat
"
"Check of BadAnn completed successfully.
Class BadAnn has 1 equation(s) and 1 variable(s).
1 of these are trivial equation(s)."
""
```

- `Evaluate`・`Dialog`・`Icon`・`Diagram`・ベンダー固有の `__MyVendor(…)` が付いていても、**計算結果は変わらない**（`y(2) = k t = 4`）。
- `HideResult = true` の `z` は結果ファイルに無い。
- `BadAnn`: 仕様が禁止する `final experiment(…)` を、OpenModelica 1.27.2 の `checkModel` は**通した**（**OM の寛容さ**。仕様の規則を、処理系が検査するとは限らない）。

---

## 4. 版と依存（version・uses・conversion）

最上位のクラス（パッケージ）に、版と依存を注釈で書く（仕様 18.11 節）。

| 注釈 | 意味 |
| --- | --- |
| `version = "0.2.0"` | このクラスの版。**中のすべてのクラスが同じ版**を持つ |
| `uses(Modelica(version = "4.1.0"))` | このクラスが使うライブラリとその版 |
| `conversion(noneFromVersion = "4.0.0")` | 指定した版を使ったモデルは、**変更なしで**この版に上げられる |
| `conversion(from(version = {…}, script = "…"))` | 指定した版から、変換スクリプトで上げられる |

```modelica
package MyPkg "版と依存を宣言したパッケージ"
  model A
    Real x = 1;
  end A;
  annotation(version = "0.2.0", uses(Modelica(version = "4.1.0")));
end MyPkg;
```

```modelica
loadFile("c10_ver.mo");
getVersion(MyPkg);
getUses(MyPkg);
```

```text
true
"0.2.0"
{{"Modelica", "4.1.0"}}
```

- `getVersion`・`getUses` は OpenModelica の問い合わせ関数。
- MSL 4.1.0 の `package.mo` は、`uses(Complex(version = "4.1.0"), ModelicaServices(version = "4.1.0"))` と `conversion(noneFromVersion = "4.0.0", from(version = {"3.0", …, "3.2.3"}, script = "…ConvertModelica_from_3.2.3_to_4.0.0.mos"))` を持つ。**3.2.3 以前からは変換スクリプトで、4.0.0 からは変更なしで**上げられる、という宣言（9 章）。

---

## 5. 単位の検査

`Real` の `unit` 属性（2 章）を付けておくと、処理系が**式の単位の整合**を検査できる（検査するかどうかは処理系しだい）。

```modelica
model Documented "Documentation と単位つき変数"
  parameter Real m(unit = "kg", min = 0) = 2 "質量";
  Real F(unit = "N") = 3 "力";
  Real a(unit = "m/s2") "加速度";
equation
  a = F / m;
  annotation(
    Documentation(info = "<html><p>F = m a を解くだけのモデル。</p></html>"),
    experiment(StopTime = 1));
end Documented;

model UnitBad "単位が合わない式（a の単位は m/s2 のはず）"
  parameter Real m(unit = "kg") = 2;
  Real F(unit = "N") = 3;
  Real a(unit = "m") "単位を取り違えた";
equation
  a = F / m;
end UnitBad;
```

```modelica
loadFile("c10_doc.mo");
getDocumentationAnnotation(Documented);
simulate(Documented);
val(a, 1.0);
```

```text
true
{"<html><p>F = m a を解くだけのモデル。</p></html>", "", ""}
record SimulationResult
    resultFile = "Documented_res.mat",
    messages = "LOG_SUCCESS       | info    | The initialization finished successfully without homotopy method.
LOG_SUCCESS       | info    | The simulation finished successfully.
"
end SimulationResult;
1.5
```

単位を取り違えたモデル（`a` の単位が `m`）:

```modelica
loadFile("c10_doc.mo");
checkModel(UnitBad);
getErrorString();
```

```text
true
"Check of UnitBad completed successfully.
Class UnitBad has 2 equation(s) and 2 variable(s).
1 of these are trivial equation(s)."
"[c10_doc.mo:17:3-17:12:writable] Warning: The following equation is INCONSISTENT due to specified unit information: a = F / m
Warning: The units of following sub-expressions need to be equal:
- sub-expression \"F / m\" has unit \"m.s-2\"
- sub-expression \"a\" has unit \"m\"
"
```

- OpenModelica 1.27.2 の `checkModel` は、`F / m`（`N / kg`）が `m.s-2` になるのに `a` が `m` なので、**不整合の警告**を出した。翻訳は成功する（警告であって、エラーではない）。
- 単位を付けておくと、**式の写し間違い・単位換算の漏れ**を機械が見つけてくれる。`unit` は SI の単位式（仕様 19 章）で書く。
- 検査は**警告**。出力が正しいことの証明ではない。

---

## 判断の型

1. **実験設定はモデルに持たせる**: `experiment(StopTime = …, Tolerance = …)` を書き、誰が実行しても同じ条件にする。
2. **注釈は意味を変えない**: 計算に必要なことは、方程式・属性に書く。注釈に頼らない。
3. **ライブラリには版と依存を書く**: `version`・`uses`。互換性のある版は `conversion` で宣言する。
4. **変数・パラメータには `unit` を付ける**: 単位の不整合を警告で拾う。
5. **説明は `"文字列"` と `Documentation`**: 文字列コメントは短い説明、`Documentation` は長い説明。
6. **処理系依存の注釈は `__ベンダー名` で**。

## 落としやすい点

1. **注釈の中で `final`・`each`・`redeclare` を使う**（仕様は禁止）。
2. **`experiment` を継承しないと思う**（項目ごとに継承される）。
3. **`StopTime` を書いたモデルがシミュレーションできない**（部分モデルでない限り不可）。
4. **注釈の意味を処理系が検査する・守ると思う**（`HideResult`・`Evaluate` は提案）。
5. **`Evaluate = true` が結果を変えると思う**（変えない。効率と変更可否の問題）。`Evaluate = false` のパラメータを、評価できる式が要る場所（配列の寸法など）に使う（仕様違反）。
6. **`Interval` を積分の刻みだと思う**（結果の出力の間隔。積分の刻みは解法が決める）。
7. **`Tolerance` が絶対誤差だと思う**（相対許容誤差）。
8. **他のベンダーの `__` 注釈を、保存時に消してよいと思う**（仕様は、そのまま残すことを要求する）。
9. **単位の警告を無視する**（式の誤りのことが多い）。

---

## 事実 → 根拠（仕様の節・URL・実行）

仕様 = Modelica Language Specification 3.7（<https://specification.modelica.org/maint/3.7/>）。OM = OpenModelica 1.27.2。

| 事実 | 根拠 |
| --- | --- |
| 注釈は修飾の形で書く。意味は同名の宣言・レコードとして解釈される。空の注釈は意味が無く、値の無い要素だけの注釈は非推奨 | 仕様 18.1・18.2 節 |
| 注釈の中で `final`・`each`・`redeclare`・`replaceable`・`constrainedby` は使えない | 仕様 18.2 節 |
| OM の `checkModel` は `final experiment` を通す（**OM の寛容さ**） | 実行：`c10_misc`（`BadAnn`） |
| ベンダー固有の注釈は `__` で始まる。保存時にそのまま残す | 仕様 18.4 節。実行：`c10_misc`（`__MyVendor`） |
| `experiment` の項目は `StartTime`・`StopTime`・`Interval`・`Tolerance`。省略時はツールの既定値 | 仕様 18.7 節 |
| `experiment` は継承され、項目ごとに上書きできる | 仕様 18.7 節。実行：`c10_exp`（`DecayChild`） |
| `StopTime` を持つ非 partial モデルはシミュレーションできるモデルでなければならない | 仕様 18.7 節 |
| `experiment` どおりに実行され、結果が解析解に一致する | 実行：`c10_exp`（`Decay`：`x(3) = 0.135335 = exp(-2)`） |
| `experiment` が無いと、OM は 0〜1 秒・1e-6・500 区間（**OM の既定値**） | 実行：`c10_exp`（`DecayNone`） |
| 呼び出しの引数が注釈に優先する（**OM の挙動**） | 実行：`c10_exp`（`stopTime = 2`） |
| `Documentation.info` は `<html>` で始まれば HTML。リンクに `modelica:/` の URI。扱いは未規定 | 仕様 18.5 節。実行：`c10_doc`（`getDocumentationAnnotation`） |
| `HideResult = true` は結果を表示しない提案。OM は結果ファイルに入れない（**OM の挙動**） | 仕様 18.7 節。実行：`c10_misc`（`z not found`） |
| `Evaluate = true` は評価できるパラメータを評価済みにする（記号処理に使うのは提案）。`false` は評価できないパラメータにする。`parameter`・`constant` にだけ。結果は変えない。OM は `false` のパラメータの寸法使用を通した（**OM の寛容さ**） | 仕様 18.6 節。実行：`c10_misc`（`y(2) = 4`）・`pa9`（`Evaluate = false` と寸法） |
| `Icon`・`Diagram` は図形の注釈で、計算に影響しない | 仕様 18.9 節。実行：`c10_misc` |
| `version`・`uses`・`conversion(noneFromVersion/from)` の意味 | 仕様 18.11.2 節。実行：`c10_ver`。MSL 4.1.0 の `package.mo` |
| `unit` の不整合を OM の `checkModel` が警告する（**OM の機能**。仕様は検査を義務付けない〔補足〕） | 実行：`c10_unit`（`m.s-2` と `m`） |
| `Documentation` の `figures`・`styleSheets`、`obsolete`、`Dialog` の詳細、`choices`、`TestCase` | 〔補足〕この教材では扱わない。カードにしない |
