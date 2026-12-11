---
title: 離散・ハイブリッド（when・pre・edge・reinit・noEvent・sample、イベントとゼロ交差）
order: 8
field: 離散・ハイブリッド
desc: 連続と離散が混ざるモデル。イベントの起き方、when 方程式と if 式の違い、pre・edge・change、reinit、sample、noEvent、terminate、単一代入の規則、よくある誤り
---

# 離散・ハイブリッド（when・pre・edge・reinit・noEvent・sample、イベントとゼロ交差）

この章が終わると、次のことができる。

- **イベント**がどんなときに起きるか（条件式の値が変わる、時間が来る）と、その間の変数の振る舞いを説明できる。
- `when` 方程式と `if` 式の違いを使い分けられる。
- `pre`・`edge`・`change` で、イベントの直前の値・立ち上がりを扱える。
- `reinit` で状態を不連続に書き換えるモデル（跳ね返るボール）を書き、解析解と照合できる。
- `sample` で周期的なイベントを作れ、`noEvent` でイベントを抑えられる。
- `when` の単一代入の規則と、典型的な誤りを読める。

教材全体での比重は **10%**（教材独自の配分）。仕様 3.7 の 8.3.5・8.5・3.7.2・3.7.5 が中心。例は OpenModelica 1.27.2。チャタリング（Zeno）は 11 章。

---

## 1. イベントとハイブリッドモデル

連続時間の微分方程式に、**瞬間的に起こる事象**（イベント）が混ざったモデルを**ハイブリッド**という。仕様はイベントを、条件が成り立つ瞬間・時刻が来る瞬間などの**瞬間的な出来事**と定める（8.5 節）。

- `when` の条件・`if` の条件・`if` 式の条件など、**イベントを起こす式**（`x > 2`、`floor(x)` など）の値が変わると、積分が止まってイベントが起きる（8.5 節）。
- イベントを起こす式は内部に**値の記憶**を持ち、**連続な積分の間は、直前のイベントでの値のまま**。値はイベントの瞬間にだけ変わる。したがって積分の間、`if` 式はいつも同じ分岐を評価し、微分方程式は連続になる。
- 値が変わる瞬間を探す仕組み（ゼロ交差の検出）が処理系に要る。仕様は「条件が変わる小さな区間を探し、イベントはその区間の右端で起こす」と書く。
- 連続時間変数は、イベントで**不連続に変わりうる**（4.5.4 節）。`Integer`・`Boolean` などの**離散時間変数**は、イベントのときだけ変わる。
- イベントを起こす主な関数: `div`・`mod`・`rem`・`ceil`・`floor`・`integer`（仕様 3.7.2 節。`noEvent` で抑えられる）。

---

## 2. when 方程式

```modelica
when 条件 then
  方程式…
end when;
```

- **条件が false から true に変わる瞬間にだけ**、中の方程式が有効になる（仕様 8.3.5 節）。条件は**離散時間の Boolean 式**（またはそのベクトル）。ベクトルなら、どれかの要素が true になる瞬間。
- 中の方程式の**順序に意味は無い**（8.3.5 節）。
- 代入される変数は、**次のイベントまで値を保つ**。`when` が有効でない間の値は、`pre`（直前の値）に等しい。
- **`when` は入れ子にできない**。`if`・`for` の中に置けるのは、条件が**評価できる式**のときだけ（8.3.5.2 節）。`initial equation` の中には置けない。
- `elsewhen` を続けると、前の条件が有効なときは後ろは無効（優先順）。

### 2-1. when と if の違い

```modelica
model WhenVsIf "if 式と when 方程式の違い"
  parameter Real pi = Modelica.Constants.pi;
  Real u = sin(2 * pi * time) "信号";
  Real a "if 式: 常に u の状態を反映する";
  Integer count(start = 0, fixed = true) "when: u が 0.5 を上向きに横切った回数";
equation
  a = if u > 0.5 then 1 else 0;
  when u > 0.5 then
    count = pre(count) + 1;
  end when;
end WhenVsIf;

model Edge "edge は b が false から true になる瞬間だけ true"
  Boolean b = time > 1 and time < 2;
  Integer n(start = 0, fixed = true);
  Integer m(start = 0, fixed = true);
equation
  when edge(b) then
    n = pre(n) + 1;
  end when;
  when change(b) then
    m = pre(m) + 1;
  end when;
end Edge;

model Sample "sample による周期的なイベント"
  Integer n(start = 0, fixed = true);
  Real tl(start = 0, fixed = true) "最後のイベントの時刻";
equation
  when sample(0.5, 0.5) then
    n = pre(n) + 1;
    tl = time;
  end when;
end Sample;

model ElseWhen "when ... elsewhen"
  Integer state(start = 0, fixed = true);
equation
  when time > 1 then
    state = 1;
  elsewhen time > 2 then
    state = 2;
  end when;
end ElseWhen;

model AlgWhen "algorithm の中の when 文：離散変数は前の値で初期化される"
  Integer n(start = 0, fixed = true);
algorithm
  when sample(1, 1) then
    n := n + 1;
  end when;
end AlgWhen;
```

```modelica
echo(false);
loadModel(Modelica);
loadFile("c8_when.mo");
simulate(WhenVsIf, stopTime = 3, numberOfIntervals = 600, tolerance = 1e-8);
print("WhenVsIf: count(3) = " + String(val(count, 3.0)) + "  (上向きの横切りは t = 1/12, 13/12, 25/12 の 3 回)\n");
print("WhenVsIf: a(0.1) = " + String(val(a, 0.1)) + ", a(0.5) = " + String(val(a, 0.5)) + ", a(0.1+1) = " + String(val(a, 1.1)) + "\n");
simulate(Edge, stopTime = 3, numberOfIntervals = 300);
print("Edge: n(3) = " + String(val(n, 3.0)) + ", m(3) = " + String(val(m, 3.0)) + "\n");
simulate(Sample, stopTime = 2.2, numberOfIntervals = 220);
print("Sample: n(2.2) = " + String(val(n, 2.2)) + ", tl(2.2) = " + String(val(tl, 2.2)) + "\n");
simulate(ElseWhen, stopTime = 3, numberOfIntervals = 300);
print("ElseWhen: state(0.5) = " + String(val(state, 0.5)) + ", state(1.5) = " + String(val(state, 1.5)) + ", state(2.5) = " + String(val(state, 2.5)) + "\n");
simulate(AlgWhen, stopTime = 3.5, numberOfIntervals = 350);
print("AlgWhen: n(3.5) = " + String(val(n, 3.5)) + "\n");
```

```text
WhenVsIf: count(3) = 3  (上向きの横切りは t = 1/12, 13/12, 25/12 の 3 回)
WhenVsIf: a(0.1) = 1, a(0.5) = 0, a(0.1+1) = 1
Edge: n(3) = 1, m(3) = 2
Sample: n(2.2) = 4, tl(2.2) = 2
ElseWhen: state(0.5) = 0, state(1.5) = 1, state(2.5) = 2
AlgWhen: n(3.5) = 3
```

- `WhenVsIf`: `a = if u > 0.5 then 1 else 0` は、**いつでも**条件の真偽を反映する（`a` は `u` が 0.5 を超えている間 1）。`when u > 0.5` は、**上向きに横切った瞬間だけ**有効で、`count` は 1 秒周期の信号で 3 秒間に 3 を数えた。**「条件を満たしている間」なら `if`、「満たし始めた瞬間」なら `when`**。
- `ElseWhen`: `state` は 1 秒で 1、2 秒で 2。`elsewhen` は前の条件が有効な瞬間には働かない。
- `Sample` は下の `sample`。`AlgWhen` は 5 節。

---

## 3. pre・edge・change

| 式 | 意味（仕様 3.7.5 節） |
| --- | --- |
| `pre(y)` | `y` の**左極限**。イベントの瞬間の、そのイベントで `y` が変わる直前の値 |
| `edge(b)` | `b and not pre(b)`。`b` が false から true になる瞬間だけ true |
| `change(v)` | `v <> pre(v)`。`v` が変わった瞬間 true |

- **`pre` は離散時間の式にしか使えない**（連続変数には `when` の中でだけ使える）。関数の中では使えない。
- `pre(y)` の初期値は、初期化で決まる。離散変数に `start` と `fixed = true` を付けて与える（上の `count`・`n`）。
- **「前の値を使って更新する」ときは `pre` を付ける**。`n = n + 1` は、同じ瞬間の `n` を `n` で決める**自己参照**で、解けない（7 節）。

```modelica
model NoPre "pre を忘れる"
  Integer n(start = 0, fixed = true);
equation
  when sample(0.5, 0.5) then
    n = n + 1;
  end when;
end NoPre;

model TwoWhens "同じ変数を 2 つの when で決める"
  Boolean close(start = false, fixed = true);
equation
  when time > 1 then
    close = true;
  end when;
  when time > 2 then
    close = false;
  end when;
end TwoWhens;

model WhenAndEq "when の変数を when の外の方程式でも決める"
  Real y;
equation
  y = 1;
  when time > 1 then
    y = 2;
  end when;
end WhenAndEq;

model ReinitNonState "状態でない変数に reinit"
  Real x;
equation
  x = time;
  when time > 1 then
    reinit(x, 0);
  end when;
end ReinitNonState;
```

```modelica
loadFile("c8_bad.mo");
simulate(NoPre, stopTime = 2);
getErrorString();
simulate(TwoWhens, stopTime = 3);
getErrorString();
simulate(WhenAndEq, stopTime = 3);
getErrorString();
simulate(ReinitNonState, stopTime = 3);
getErrorString();
```

```text
true
record SimulationResult
    resultFile = "",
    messages = "Failed to build model: NoPre"
end SimulationResult;
"Error: Failed to solve equation
  n = n + 1;
[c8_bad.mo:4:3-6:11:writable] Error: Internal error BackendDAECreate.lowerWhenEqn: equation not handled:
equation
  when sample(1, 0.5, 0.5) then
  n = n + 1;
  end when;
"
record SimulationResult
    resultFile = "",
    messages = "Failed to build model: TwoWhens"
end SimulationResult;
"Error: Too many equations, over-determined system. The model has 2 equation(s) and 1 variable(s).
[c8_bad.mo:13:5-13:17:writable] Warning: Equation 2 (size: 1) when time > 1.0 then
  close := true;
end when; is not big enough to solve for enough variables.
  Remaining unsolved variables are:
  Already solved: close
  Equations used to solve those variables:
    Equation 1 (size: 1): when time > 2.0 then
  close := false;
end when;
"
record SimulationResult
    resultFile = "",
    messages = "Failed to build model: WhenAndEq"
end SimulationResult;
"Error: Too many equations, over-determined system. The model has 2 equation(s) and 1 variable(s).
[c8_bad.mo:25:5-25:10:writable] Warning: Equation 2 (size: 1) when time > 1.0 then
  y := 2.0;
end when; is not big enough to solve for enough variables.
  Remaining unsolved variables are:
  Already solved: y
  Equations used to solve those variables:
    Equation 1 (size: 1): y = 1.0
"
record SimulationResult
    resultFile = "ReinitNonState_res.mat",
    messages = "LOG_SUCCESS       | info    | The initialization finished successfully without homotopy method.
LOG_SUCCESS       | info    | The simulation finished successfully.
"
end SimulationResult;
"[c8_bad.mo:30:3-30:9:writable] Warning: Variable x has attribute stateSelect=StateSelect.always, but can't be selected as a state.
"
```

---

## 4. reinit — 状態を書き換える

`reinit(x, expr)` は、`when` の中で、状態変数 `x` を `expr` に**書き換える**（仕様 3.7.5 節・8.3.6 節）。

- `x` は `Real`（またはその配列）で、**状態として選ばれる**必要がある（`StateSelect.always` と同じ扱い）。
- 同じ変数に `reinit` できるのは**1 つの `when` 方程式だけ**（その `when`・`elsewhen` の各節に書くのはよい。同じ節で複数書くなら `if` の別の分岐にする。8.3.6 節）。OpenModelica 1.27.2 は、別々の `when` 2 つで同じ変数に `reinit` したモデルを `checkModel` で通した（仕様違反を処理系が検査しないことがある）。
- **`equation` 節の `when` の中**だけ（`algorithm` の `when` の中では不可。仕様）。OpenModelica 1.27.2 も `algorithm` 内の `reinit` はエラーにした。
- 連続時間の状態を不連続に飛ばせる唯一の標準的な方法。

跳ね返るボール（反発係数 `e`）。地面に当たる（`h < 0`）瞬間に、速度の符号を反転して `e` 倍する。`pre(v)` は衝突直前の速度。

```modelica
model Ball "跳ね返るボール（反発係数 e）"
  parameter Real g = 9.81;
  parameter Real e = 0.8 "反発係数";
  Real h(start = 10, fixed = true) "高さ [m]";
  Real v(start = 0, fixed = true) "速度 [m/s]";
equation
  der(h) = v;
  der(v) = -g;
  when h < 0 then
    reinit(v, -e * pre(v));
  end when;
end Ball;
```

```modelica
echo(false);
loadFile("c8_ball.mo");
print(checkModel(Ball) + "\n");
simulate(Ball, stopTime = 4, numberOfIntervals = 1000, tolerance = 1e-8);
t1 := sqrt(2 * 10 / 9.81);              // 最初の衝突の時刻
v1 := -9.81 * t1;                       // 衝突直前の速度
ta := t1 + 0.8 * (-v1) / 9.81;          // 1 回目の跳ね返りの頂点の時刻
hmax := (0.8 * v1) ^ 2 / (2 * 9.81);    // その高さ
t2 := t1 + 2 * 0.8 * (-v1) / 9.81;      // 2 回目の衝突の時刻
print("t1 = " + String(t1) + ": h = " + String(val(h, t1)) + "\n");
print("頂点 t = " + String(ta) + ": h simulated " + String(val(h, ta)) + "  analytic " + String(hmax) + "\n");
print("t2 = " + String(t2) + ": h = " + String(val(h, t2)) + "\n");
v3 := 0.8 ^ 2 * (-v1);                  // 2 回目の衝突の直後の速度
print("t = 4: h simulated " + String(val(h, 4.0)) + "  analytic " + String(v3 * (4 - t2) - 9.81 / 2 * (4 - t2) ^ 2) + "\n");
print("t = 4: v simulated " + String(val(v, 4.0)) + "  analytic " + String(v3 - 9.81 * (4 - t2)) + "\n");
```

```text
Check of Ball completed successfully.
Class Ball has 2 equation(s) and 2 variable(s).
2 of these are trivial equation(s).
t1 = 1.42784: h = 1.11693e-16
頂点 t = 2.57012: h simulated 6.39998  analytic 6.4
t2 = 3.71239: h = 1.21865e-12
t = 4: h simulated 2.17255  analytic 2.17255
t = 4: v simulated 6.14314  analytic 6.14314
```

- 最初の衝突は `t1 = sqrt(2 h0 / g) = 1.42784`（`h` はほぼ 0）。
- 1 回目の跳ね返りの頂点の高さは `(e v1)^2 / (2 g) = 6.4`（シミュレーション 6.39998）。
- 2 回目の衝突は `t1 + 2 e |v1| / g = 3.71239`、その後の `t = 4` の `h = 2.17255`・`v = 6.14314` も解析解と一致した。
- **`reinit` を使わず `v = -e * v` とは書けない**（方程式として矛盾する）。
- `reinit(x, expr)` は x に `stateSelect = StateSelect.always` を含意し、x が状態として選ばれることが前提である。状態に選べない（`x = time` のように時間から直接決まる）変数に使うと、仕様 8.3.6 節は、状態に選べないときはエラーとする。OpenModelica 1.27.2 は**警告**（「状態として選べない」）だけで翻訳を通した（`c8_bad` の `ReinitNonState`。OpenModelica の挙動）。

---

## 5. sample・terminate・algorithm の when

**`sample(start, interval)`** は、時刻 `start + i * interval`（`i = 0, 1, …`）に**時刻イベント**を起こし、その瞬間だけ true（仕様 3.7.5 節）。`start`・`interval` は**パラメータ式**。`interval` は正。

- `Sample`: `sample(0.5, 0.5)` で、0.5・1.0・1.5・2.0 秒にイベント。`t = 2.2` で `n = 4`、最後のイベントの時刻 `tl = 2`。
- `sample` はコンピュータ制御（離散制御）のモデルに使う。

**`terminate("メッセージ")`** は、**シミュレーションを正常に終える**（`when` の中で使う）。上の `c8_term` の実行：

```modelica
model Stop "x が 1 に達したらシミュレーションを終える"
  Real x(start = 0, fixed = true);
equation
  der(x) = 1;
  when x >= 1 then
    terminate("x reached 1");
  end when;
end Stop;
```

```modelica
loadFile("c8_term.mo");
simulate(Stop, stopTime = 5, numberOfIntervals = 50);
```

```text
true
record SimulationResult
    resultFile = "Stop_res.mat",
    messages = "LOG_SUCCESS       | info    | The initialization finished successfully without homotopy method.
[c8_term.mo:6:5-6:29:writable]
LOG_STDOUT        | info    | Simulation call terminate() at time 1.000000
|                 | |       | Message : x reached 1
LOG_SUCCESS       | info    | The simulation finished successfully.
"
end SimulationResult;
```

`stopTime = 5` を指定しても、`x` が 1 に達した時刻 1.0 で終了した。`terminate` の文言は OpenModelica のもの。

**`algorithm` の `when` 文**は、**離散変数が `pre` で初期化される**（仕様 11.1.2 節）ので、`n := n + 1` が累積する。7 章の「`algorithm` は記憶しない」の例外。`AlgWhen` は `sample(1, 1)` で 3.5 秒に 3。

---

## 6. noEvent と smooth

- `noEvent(expr)`: `expr` の中の関係式を**文字どおり評価**し、**イベントもゼロ交差の監視も起こさない**（仕様 3.7.5 節）。条件が変わるたびに積分を止めたくないとき（滑らかな関数の場合分けなど）に使う。
- `smooth(p, expr)`: `expr` が `p` 階連続微分可能だと**宣言**する。処理系はイベントを作らなくてよい（作ってもよい）。**`noEvent` よりイベント回避に向く**（仕様の推奨）。
- 仕様 8.5 節は、数値積分が連続な方程式を要求するので、条件の変化はイベントで扱う、と説明する。`noEvent` はその仕組みを使わないので、不連続な式をそのまま積分に渡すことになる（仕様の例は、`sqrt(x)` を含む場合分けに `noEvent` と `smooth` を併用する）。

条件が状態で決まる `if` 式に `noEvent` を付けた実験（イベント数は OpenModelica の実行ファイルが出す統計）。

```modelica
model WithEvent "if 式の条件が状態から決まる（状態イベントが起きる）"
  Real x(start = 0, fixed = true);
  Real y;
equation
  der(x) = 1;
  y = if x > 1 then 2 * x else x;
end WithEvent;

model NoEventVer "noEvent で囲む（イベントを起こさない）"
  Real x(start = 0, fixed = true);
  Real y;
equation
  der(x) = 1;
  y = if noEvent(x > 1) then 2 * x else x;
end NoEventVer;
```

```modelica
echo(false);
loadFile("c8_event.mo");
buildModel(WithEvent, stopTime = 2, numberOfIntervals = 4);
buildModel(NoEventVer, stopTime = 2, numberOfIntervals = 4);
print("--- WithEvent\n");
system("./WithEvent -lv=LOG_STATS 2>&1 | grep -E 'state events|time events'");
print("--- NoEventVer\n");
system("./NoEventVer -lv=LOG_STATS 2>&1 | grep -E 'state events|time events'");
```

```text
--- WithEvent
|                 | |       | | |     1 state events
|                 | |       | | |     0 time events
--- NoEventVer
|                 | |       | | |     0 state events
|                 | |       | | |     0 time events
```

- `WithEvent`: `x` が 1 を超える瞬間に**状態イベント 1 回**。
- `NoEventVer`: `noEvent` で囲むと**イベント 0 回**。`y` は `x = 1` で不連続だが、積分は止まらない。

---

## 判断の型

1. **「間」か「瞬間」か**: 条件が成り立つ間の振る舞いは `if` 式。成り立ち始めた瞬間の動作は `when`。
2. **状態を覚える**: 前の値を使うなら `pre`。初期値は `start` + `fixed = true`。
3. **連続状態の不連続な書き換え**: `when` ＋ `reinit`。ボールの跳ね返り・クラッチの接続・リセット。
4. **周期の処理**: `when sample(start, interval)`。
5. **イベントを減らしたい**: 不連続を滑らかにする（`smooth`）か、`noEvent`。ただし精度に注意。
6. **同じ変数を 2 つの `when` で決めない**。複数の条件で決めるなら 1 つの `when` に `elsewhen`。
7. **終了条件は `terminate`**。

## 落としやすい点

1. **`pre` を忘れる**（`n = n + 1`。解けない）。
2. **`when` を「条件の間ずっと」と思う**（成り立った瞬間だけ）。
3. **同じ変数を 2 つの `when`、または `when` と `when` の外の方程式で決める**（過決定。仕様の単一代入の規則）。
4. **`when` の入れ子**。
5. **`reinit` を状態に選べない変数に使う／同じ変数に 2 回使う／`algorithm` の `when` で使う**。
6. **`when` の条件は離散時間の Boolean 式**でなければならない（`x > 2` のような関係式は、仕様の例のとおり書ける）。
7. **`if` 式の条件が状態で決まる**と、状態イベントが起きる。積分が止まる回数が多いと遅くなる。
8. **`sample` の間隔が 0 以下**、または `start`・`interval` が変数。
9. **`algorithm` の連続変数（累積しない）と、`when` の中の離散変数（累積する）を混同する**（7 章）。

---

## 事実 → 根拠（仕様の節・URL・実行）

仕様 = Modelica Language Specification 3.7（<https://specification.modelica.org/maint/3.7/>）。OM = OpenModelica 1.27.2。

| 事実 | 根拠 |
| --- | --- |
| イベントを起こす式の値が変わると積分が止まり、値は直前のイベントの値のまま保たれる | 仕様 8.5 節 |
| 離散時間変数の時間微分はイベントの間 0。`der` は使えない。`Integer`・`Boolean`・`String`・列挙は離散時間 | 仕様 4.5.3 節 |
| 連続変数はイベントで不連続に変わりうる | 仕様 4.5.4 節 |
| `div`・`mod`・`rem`・`ceil`・`floor`・`integer` はイベントを起こす。`noEvent` で抑える | 仕様 3.7.2 節 |
| `when` の条件が true になる瞬間にだけ中の方程式が有効。条件は離散時間の Boolean | 仕様 8.3.5 節。実行：`c8_when`（`WhenVsIf`の `count = 3`） |
| `when` は入れ子にできず、`if`・`for` の中は評価できる条件のときだけ。`initial equation` に置けない | 仕様 8.3.5.2 節 |
| 2 つの `when` で同じ変数を決めてはいけない（単一代入の規則） | 仕様 8.3.5.4 節。実行：`c8_bad`（`TwoWhens`：過決定） |
| `when` の変数を外の方程式でも決めると過決定 | 実行：`c8_bad`（`WhenAndEq`） |
| `pre(y)` は左極限。離散時間の式にだけ使える。関数の中では使えない | 仕様 3.7.5 節（演算子 3.24） |
| `edge(b)` は `b and not pre(b)`、`change(v)` は `v <> pre(v)` | 仕様 3.7.5 節。実行：`c8_when`（`Edge`：`n = 1`・`m = 2`） |
| `pre` を付けない `n = n + 1` は解けない（OM のエラー） | 実行：`c8_bad`（`NoPre`） |
| `reinit` は `equation` 節の `when` の中で状態を書き換える。同じ変数に使えるのは 1 つの `when` 方程式だけ（その各節は可）。OM は `algorithm` 内の `reinit` をエラーにし、別々の `when` 2 つの `reinit` は通した（**OM の挙動**） | 仕様 3.7.5 節（演算子 3.27）・8.3.6 節。実行：`pa8`（`reinit` の検算） |
| 跳ね返るボールの数値が解析解に一致する | 実行：`c8_ball`（頂点 6.39998、`t = 4` の `h`・`v`） |
| `reinit` は x に `stateSelect = always` を含意し、x は状態として選ばれる必要がある。状態に選べない変数への `reinit` は、仕様ではエラー、OM は警告で通す（**OM の挙動**） | 仕様 8.3.6 節。実行：`c8_bad`（`ReinitNonState`） |
| `sample(start, interval)` は `start + i * interval` に時刻イベントを起こす。`start`・`interval` はパラメータ式 | 仕様 3.7.5 節（演算子 3.23）。実行：`c8_when`（`Sample`：`n = 4`） |
| `elsewhen` は前の条件が有効なときは無効 | 仕様 8.3.5 節・8.6 節。実行：`c8_when`（`ElseWhen`） |
| `algorithm` の `when` 文では離散変数が `pre` で初期化される（累積する） | 仕様 11.1.2 節。実行：`c8_when`（`AlgWhen`：3） |
| `terminate` で正常終了する（OM のメッセージ） | 実行：`c8_term`（時刻 1.0 で終了） |
| `noEvent` はイベントとゼロ交差の監視を起こさない。`smooth` は滑らかさの宣言 | 仕様 3.7.5 節（演算子 3.21・3.22） |
| `noEvent` で状態イベントが 1 回から 0 回になる（イベント数の出力は **OM の実行ファイルの機能**） | 実行：`c8_event`（`-lv=LOG_STATS`） |
| `when initial()`・`terminal()`・`previous`・クロック付きの `when` | 〔補足〕実行していない。カードにしない |
