---
title: よくある誤りとデバッグ（方程式の数・特異・初期化・高指数・Zeno）
order: 11
field: よくある誤りとデバッグ
desc: 翻訳時エラーと実行時エラーの切り分け、方程式と未知数の数、構造的・数値的な特異、初期化の失敗、高指数 DAE と状態選択、Zeno（チャタリング）、調べ方の手順
---

# よくある誤りとデバッグ（方程式の数・特異・初期化・高指数・Zeno）

この章が終わると、次のことができる。

- エラーが**翻訳時**のものか**実行時（初期化・積分）**のものか、メッセージから切り分けられる。
- 方程式の数が合っていても失敗する理由（過剰・不足の組、特異、解なし、初期条件の矛盾）を説明できる。
- **高指数の DAE**と、その自動処理（指数低減・状態選択）を説明できる。
- **Zeno**（有限時間に無限回のイベント）が起きる条件を見抜き、止める書き方を知っている。
- 原因を絞る手順（最小化・数え上げ・平坦化・ログ）を使える。

教材全体での比重は **11%**（教材独自の配分。教材全体の締めとして、1〜10 章の判断を実際のエラーで確かめる）。メッセージは OpenModelica 1.27.2 のもので、**文言は処理系ごとに違う**。仕様が定めるのは「何が誤りか」であり、メッセージの形ではない。

---

## 1. 誤りの種類とメッセージ

| 段階 | 例 | OpenModelica 1.27.2 のメッセージ（要旨） |
| --- | --- | --- |
| 構文・名前 | 変数名の打ち間違い | `Variable xx not found in scope Typo.` |
| 型 | `Integer n = 1.5` | `Type mismatch in binding n = 1.5, expected subtype of Integer, got type Real.` |
| 数・バランス（3 章） | 方程式が多い／少ない | 過決定・劣決定（3 章 `c3_balance`） |
| 宣言（2 章） | 値の無いパラメータ | `Parameter p has neither value nor start value, and is fixed during initialization` |
| 初期化（実行時） | 解が無い・矛盾する | 実行は始まるが初期化で停止 |
| 積分（実行時） | 途中で解けない | 実行中に停止 |

```modelica
model Typo "変数名の打ち間違い"
  Real x(start = 1, fixed = true);
equation
  der(x) = -xx;
end Typo;

model TypeMis "Integer に Real を代入"
  Integer n = 1.5;
end TypeMis;

model ParamEq "parameter を方程式で決めようとする"
  parameter Real p;
  Real x(start = 0, fixed = true);
equation
  p = time;
  der(x) = p;
end ParamEq;

model SingularStruct "式の数は合うが、同じ変数の組を 2 回使う"
  Real a;
  Real b;
  Real c;
equation
  a + b = 1;
  a + b = 2;
  c = a;
end SingularStruct;

model SingularNum "構造上は解けるが、数値として特異"
  Real a;
  Real b;
equation
  a + b = 1;
  2 * a + 2 * b = 2;
end SingularNum;

model NoRoot "実数解の無い非線形方程式"
  Real x;
equation
  x = x ^ 2 + 1;
end NoRoot;
```

```modelica
loadFile("c11_err.mo");
checkModel(Typo);
getErrorString();
checkModel(TypeMis);
getErrorString();
simulate(ParamEq, stopTime = 1);
getErrorString();
```

```text
true
""
"[c11_err.mo:4:3-4:15:writable] Error: Variable xx not found in scope Typo.
"
""
"[c11_err.mo:8:3-8:18:writable] Error: Type mismatch in binding n = 1.5, expected subtype of Integer, got type Real.
"
record SimulationResult
    resultFile = "",
    messages = "Failed to build model: ParamEq"
end SimulationResult;
"[c11_err.mo:12:3-12:19:writable] Error: Parameter p has neither value nor start value, and is fixed during initialization (fixed=true).
"
```

- 翻訳時（`checkModel`・`simulate` の翻訳段階）に分かる誤りは、**どの行か**まで示される（`c11_err.mo:4:3-4:15`）。
- `ParamEq`（`parameter` の値を方程式 `p = time` で決めようとした）は、`checkModel` は通り（数が合うように見える）、`simulate` の翻訳で止まった。**`checkModel` を通っても、翻訳が通るとは限らない**。
- どのメッセージも OpenModelica 1.27.2 のもので、表現は処理系による。

---

## 2. 方程式の数が合っていても失敗する

3 章の規則は「方程式の数 ＝ 未知数の数」。**これは必要条件で、十分ではない**。

```modelica
loadFile("c11_err.mo");
simulate(SingularStruct, stopTime = 1);
getErrorString();
simulate(NoRoot, stopTime = 1);
getErrorString();
simulate(SingularNum, stopTime = 1);
getErrorString();
val(a, 1.0);
val(b, 1.0);
```

```text
true
record SimulationResult
    resultFile = "",
    messages = "Simulation execution failed for model: SingularStruct
LOG_ASSERT        | debug   | Solving non-linear system 2 failed at time=0.
|                 | |       | For more information please use -lv LOG_NLS.
LOG_ASSERT        | info    | simulation terminated by an assertion at initialization
"
end SimulationResult;
""
record SimulationResult
    resultFile = "",
    messages = "Simulation execution failed for model: NoRoot
LOG_ASSERT        | warning | The following assertion has been violated during initialization at time 0.000000
LOG_ASSERT        | debug   | Model error: Argument of sqrt(-3.0) was -3 should be >= 0
LOG_ASSERT        | info    | simulation terminated by an assertion at initialization
"
end SimulationResult;
"Error: Model error: Argument of sqrt(Expression.toReal(e)) was -3 should be >= 0
"
record SimulationResult
    resultFile = "SingularNum_res.mat",
    messages = "LOG_SUCCESS       | info    | The initialization finished successfully without homotopy method.
LOG_SUCCESS       | info    | The simulation finished successfully.
"
end SimulationResult;
""
0.0
1.0
```

- `SingularStruct`（`a + b = 1` と `a + b = 2` と `c = a`）: 数は合うが、`a + b` を 2 回使うので、**矛盾している**。OpenModelica 1.27.2 は翻訳を通し、**初期化で非線形系が解けず停止**した（メッセージは `Solving non-linear system 2 failed at time=0`）。
- `NoRoot`（`x = x ^ 2 + 1`）: **実数解が無い**。解の公式を使うと `sqrt(-3)`、というエラー（実数の範囲で解けない）。
- `SingularNum`（`a + b = 1` と `2 a + 2 b = 2`）: 2 つの式が同じ内容。**解が一意でない**のに、OpenModelica 1.27.2 は成功し、`a = 0`・`b = 1` を返した。**成功は、解が正しい・一意であることの証明ではない**。

つまり、方程式の数が合うことは、**構造上の条件**にすぎず、**数値的な解けるかどうか**は別（仕様 4.8 節は「バランスしたモデル」の定義であり、解の存在は別問題）。

### 2-1. 基準電位の無い回路

電気回路で `Ground` を付け忘れると、電位は差しか決まらないので、解が一意でなくなる。次の回路は、電圧源と抵抗を閉路でつないだだけで、基準が無い。

```modelica
connector Pin
  Real v;
  flow Real i;
end Pin;

model Res
  Pin p;
  Pin n;
  parameter Real R = 1;
equation
  p.i + n.i = 0;
  p.v - n.v = R * p.i;
end Res;

model Src
  Pin p;
  Pin n;
  parameter Real V = 5;
equation
  p.i + n.i = 0;
  p.v - n.v = V;
end Src;

model NoGround "基準電位が無い"
  Src s;
  Res r;
equation
  connect(s.p, r.p);
  connect(r.n, s.n);
end NoGround;
```

```modelica
loadFile("c11_ground.mo");
simulate(NoGround, stopTime = 1);
getErrorString();
```

```text
true
record SimulationResult
    resultFile = "",
    messages = "Failed to build model: NoGround"
end SimulationResult;
"Error: Internal error Circular Equalities Detected for Variables:
----------------------------------
Error: Internal error IndexReduction.pantelidesIndexReduction failed! Found empty set of continuous equations. Use -d=bltdump to get more information.
Error: Internal error Transformation Module PFPlusExt index Reduction Method Pantelides failed!
"
```

- 方程式と変数の数は合っている（`checkModel` は個数を出す）のに、OpenModelica 1.27.2 は翻訳で止まった。メッセージは「指数低減に失敗」と**原因とは別の言い方**をする（OpenModelica の文言）。電位を `Ground`（`p.v = 0`）で与えると解ける（4 章）。
- メッセージの言葉から原因を決めつけず、「電位の基準が無い」ような物理の抜けを先に疑う。

---

## 3. 初期化の失敗

シミュレーションは、**初期化**（8.6 節）で、開始時刻の `x`・`der(x)`・代数変数の値を決めてから始まる。初期条件が**足りない・多すぎる・矛盾する**と失敗する。

```modelica
model NoStart "状態の初期値を与え忘れた"
  Real x;
equation
  der(x) = -x + 1;
end NoStart;

model NoStartFixed "fixed = true なのに start が無い"
  Real x(fixed = true);
equation
  der(x) = -x + 1;
end NoStartFixed;
```

```modelica
loadFile("c11_init.mo");
simulate(NoStart, stopTime = 1, numberOfIntervals = 2);
getErrorString();
val(x, 0.0);
simulate(NoStartFixed, stopTime = 1, numberOfIntervals = 2);
getErrorString();
val(x, 0.0);
```

```text
true
record SimulationResult
    resultFile = "NoStart_res.mat",
    messages = "LOG_SUCCESS       | info    | The initialization finished successfully without homotopy method.
LOG_SUCCESS       | info    | The simulation finished successfully.
"
end SimulationResult;
"Warning: The initial conditions are not fully specified. For more information set -d=initialization. In OMEdit Tools->Options->Simulation->Show additional information from the initialization process, in OMNotebook call setCommandLineOptions(\"-d=initialization\").
"
0.0
record SimulationResult
    resultFile = "NoStartFixed_res.mat",
    messages = "LOG_SUCCESS       | info    | The initialization finished successfully without homotopy method.
LOG_SUCCESS       | info    | The simulation finished successfully.
"
end SimulationResult;
""
0.0
```

- `NoStart`: 状態 `x` に初期値を与えなかった。OpenModelica 1.27.2 は**警告**を出し、`start` の既定値 0 で続けた（`x(0) = 0`）。**仕様の規則を処理系が補っている**（8.6 節: 処理系が初期方程式を足し引きしてよい。ただし診断を出す）。
- 初期値を意図して与えたいなら、`start` と `fixed = true`（3 章）か `initial equation`。

初期条件が**矛盾**する例は、次の振り子で示す。

---

## 4. 高指数 DAE と状態選択

**拘束**（物体が棒につながれている、など）を、座標のまま方程式で書くと、方程式を微分しないと状態が決まらない **高指数 DAE** になる。仕様は、Modelica のモデル（特に標準ライブラリ）の多くが高指数で、**記号的な指数低減**（式を微分して状態を選び直す）をしないとまともに解けない、と説明する（仕様 1.2 節）。

デカルト座標の振り子（糸の長さ `L`、拘束 `x^2 + y^2 = L^2`）:

```modelica
model Pendulum "デカルト座標の振り子（拘束 x^2 + y^2 = L^2 を持つ高指数 DAE）"
  parameter Real L = 1;
  parameter Real g = 9.81;
  parameter Real th0 = 0.1 "初期角度 [rad]";
  Real x(start = L * sin(th0), fixed = true);
  Real y(start = -L * cos(th0), fixed = true);
  Real vx(start = 0, fixed = true);
  Real vy(start = 0, fixed = true);
  Real lam "拘束力に相当する未定乗数";
equation
  der(x) = vx;
  der(y) = vy;
  der(vx) = -lam * x;
  der(vy) = -lam * y - g;
  x ^ 2 + y ^ 2 = L ^ 2;
end Pendulum;

model PendulumBadInit "初期位置が拘束を満たさない"
  extends Pendulum(x(start = 0.5), y(start = -0.5));
end PendulumBadInit;
```

```modelica
echo(false);
loadFile("c11_idx.mo");
print(checkModel(Pendulum) + "\n");
simulate(Pendulum, stopTime = 4, numberOfIntervals = 4000, tolerance = 1e-10);
print("t = 4: 糸の長さ sqrt(x^2 + y^2) = " + String(sqrt(val(x, 4.0) ^ 2 + val(y, 4.0) ^ 2)) + "\n");
w := sqrt(9.81);
print("t = 1: x simulated " + String(val(x, 1.0)) + "  small-angle " + String(sin(0.1) * cos(w * 1.0)) + "\n");
print("t = 4: x simulated " + String(val(x, 4.0)) + "  small-angle " + String(sin(0.1) * cos(w * 4.0)) + "\n");
```

```text
Check of Pendulum completed successfully.
Class Pendulum has 5 equation(s) and 5 variable(s).
2 of these are trivial equation(s).
t = 4: 糸の長さ sqrt(x^2 + y^2) = 1
t = 1: x simulated -0.0998269  small-angle -0.0998289
t = 4: x simulated 0.099729  small-angle 0.0997613
```

- `checkModel` は「5 式・5 変数」で**バランスして見える**が、これは**指数の高さを示さない**。
- 糸の長さは `t = 4` でも `1`（拘束が保たれている）。位置 `x` は小角度近似 `L sin(θ0) cos(√(g/L) t)` とほぼ一致する（`t = 4` の差は 3e-5。近似の誤差）。
- OpenModelica は**自動で指数低減**し、`vx`・`vy` を「ダミー状態」として選んだ（`-d=bltdump` のログ。**OpenModelica の内部の動作**）。ユーザーは拘束を書くだけでよい。
- **拘束を満たさない初期値**（`PendulumBadInit`: `x = 0.5`・`y = -0.5` で `x^2 + y^2 ≠ 1`）は、初期化が矛盾して止まる:

```modelica
loadFile("c11_idx.mo");
simulate(PendulumBadInit, stopTime = 1);
getErrorString();
```

```text
true
record SimulationResult
    resultFile = "",
    messages = "Simulation execution failed for model: PendulumBadInit
LOG_INIT          | error   | The initialization problem is inconsistent due to the following equation: 0 != 0.366025 = $START.y - y
LOG_STDOUT        | warning | Error in initialization. Storing results and exiting.
|                 | |       | Use -lv=LOG_INIT -w for more information.
"
end SimulationResult;
"Notification: It was not possible to check the given initialization system for consistency symbolically, because the relevant equations are part of an algebraic loop. This is not supported yet.
Warning: The initial conditions are over specified. For more information set -d=initialization. In OMEdit Tools->Options->Simulation->Show additional information from the initialization process, in OMNotebook call setCommandLineOptions(\"-d=initialization\").
"
```

`$START.y - y` が 0 にならない、という整合性の違反。初期値は**拘束と整合**させる。

---

## 5. Zeno（有限時間に無限回のイベント）

跳ね返るボール（8 章）は、反発係数 `e < 1` なら、衝突の間隔が等比数列で縮み、**有限の時刻 `t1 (1 + e) / (1 - e)` までに無限回**衝突する。これが **Zeno 現象**。

```modelica
model Zeno "跳ね返りを無限に続けるボール（反発係数 0.8）"
  parameter Real e = 0.8;
  Real h(start = 10, fixed = true);
  Real v(start = 0, fixed = true);
equation
  der(h) = v;
  der(v) = -9.81;
  when h < 0 then
    reinit(v, -e * pre(v));
  end when;
end Zeno;

model ZenoFixed "衝突直前の速さが十分小さければ静止させる（Zeno 現象を止める）"
  parameter Real e = 0.8;
  parameter Real vmin = 0.1 "これ未満の衝突速度で静止";
  Real h(start = 10, fixed = true);
  Real v(start = 0, fixed = true);
  Boolean rest(start = false, fixed = true);
equation
  der(h) = if rest then 0 else v;
  der(v) = if rest then 0 else -9.81;
  when h < 0 then
    rest = abs(pre(v)) < vmin;
    reinit(v, if abs(pre(v)) < vmin then 0 else -e * pre(v));
  end when;
end ZenoFixed;
```

```modelica
echo(false);
loadFile("c11_zeno.mo");
simulate(Zeno, stopTime = 15, numberOfIntervals = 1500, simflags = "-lv=LOG_STATS");
tz := 1.42784 * (1 + 0.8) / (1 - 0.8);
print("Zeno: 理論上の収束時刻 t1 (1 + e)/(1 - e) = " + String(tz) + "\n");
print("Zeno: t = 12: h = " + String(val(h, 12.0)) + ", v = " + String(val(v, 12.0)) + "\n");
print("Zeno: t = 14: h = " + String(val(h, 14.0)) + ", v = " + String(val(v, 14.0)) + "\n");
print("Zeno: t = 15: h = " + String(val(h, 15.0)) + ", v = " + String(val(v, 15.0)) + "\n");
simulate(ZenoFixed, stopTime = 15, numberOfIntervals = 1500, simflags = "-lv=LOG_STATS");
print("ZenoFixed: t = 14: h = " + String(val(h, 14.0)) + ", v = " + String(val(v, 14.0)) + "\n");
print("ZenoFixed: t = 15: h = " + String(val(h, 15.0)) + ", v = " + String(val(v, 15.0)) + ", rest = " + String(val(rest, 15.0)) + "\n");
```

```text
Zeno: 理論上の収束時刻 t1 (1 + e)/(1 - e) = 12.8506
Zeno: t = 12: h = 0.0420435, v = -0.318801
Zeno: t = 14: h = -6.48091, v = -11.2763
Zeno: t = 15: h = -22.6622, v = -21.0863
ZenoFixed: t = 14: h = -1.00012e-10, v = 0
ZenoFixed: t = 15: h = -1.00012e-10, v = 0, rest = 1
```

- 理論上は `12.8506` 秒でボールは静止するはずだが、`Zeno` は 12 秒で `h = 0.04` と跳ね続け、**14 秒で `h = -6.5`・15 秒で `h = -22.7`（床を突き抜けて落下）** になった。原因は、衝突の間隔が極めて短くなって衝突の検出が破綻したためと考えられる〔補足〕（確かめていない）。結果は OpenModelica 1.27.2 のもので、**処理系・設定で変わる**。仕様は Zeno の扱いを定めない。
- `ZenoFixed`: 衝突直前の速さが `vmin` 未満なら、`rest = true` にして速度を 0 にし、**運動方程式を止める**。`h ≈ 0`・`v = 0` で静止した（`rest = 1` は true）。
- 直し方は一般に、**物理の近似を足す**（十分遅ければ静止とみなす）。イベント検出の許容を変えても、根本の解決にならない。

---

## 6. 原因を絞る手順

1. **最小化する**: モデルを削って、エラーが残る最小の形にする。部品を 1 つずつ外し、子モデルを単体で調べる。
2. **数える**: `checkModel` の「方程式 N・変数 N」を見る（3 章）。**単体で、部品ごとに**数える。部分モデルに `partial` を付け忘れていないか。
3. **平坦化して読む**: `instantiateModel(M)` でフラットなモデルを出し、**実際の方程式**を読む（1 章）。接続（`connect`）が方程式になった形を確かめる。
4. **メッセージの行番号を使う**: 翻訳エラーは行と範囲を示す。
5. **初期化を疑う**: 実行時エラーが `time = 0` なら、初期条件・初期値・非線形系の初期推定（`start`）を見る。`-lv=LOG_INIT`・`-lv=LOG_NLS`（OpenModelica の実行時オプション。`simulate(…, simflags = "…")`）が情報を出す。
6. **`assert`** で、変数の範囲や前提を明示する（3 章）。
7. **解析解・単純な場合と比べる**: 全体が合っているかは、解析解（この教材の各章）や既知の値と比べて確かめる。**成功は正しさの証明ではない**。

## 判断の型

1. **まず数える**（3 章）。数が合わなければ原因は明らか。
2. **数が合うのに失敗**なら、特異・解なし・初期化の矛盾を疑う（このモデルは解けるか）。
3. **翻訳時と実行時を分ける**: 翻訳時エラーはモデルの形の誤り。実行時エラーは数値の問題（初期値・パラメータ・解の存在）。
4. **接続は `instantiateModel` で確認**: 基準（`Ground`・`Fixed`）の欠落、`flow` の向き。
5. **拘束が入ったら高指数を疑う**: 初期値は拘束と整合させる。
6. **イベントが増えるなら Zeno を疑う**: 閾値を設けて「静止」を導入する。

## 落としやすい点

1. **方程式の数が合っていれば解けると思う**（特異・矛盾・解なし）。
2. **`checkModel` が通れば `simulate` も通ると思う**（初期化・翻訳の後半・実行時がある）。
3. **成功すれば正しいと思う**（`SingularNum` は解が一意でない）。
4. **エラーメッセージを読まずに式をいじる**（行番号が出ている）。
5. **拘束と整合しない初期値**を与える。
6. **`start` を与えていないのに、初期値を与えたつもりになる**（警告で 0 が使われる）。
7. **Zeno の結果（床を突き抜ける）を物理だと思う**。
8. **メッセージの文言を、仕様の規則と取り違える**（文言は処理系のもの）。
9. **`fixed = true` の変数が多すぎる**（初期条件の過剰。8.6 節）。

---

## 事実 → 根拠（仕様の節・URL・実行）

仕様 = Modelica Language Specification 3.7（<https://specification.modelica.org/maint/3.7/>）。OM = OpenModelica 1.27.2。

| 事実 | 根拠 |
| --- | --- |
| 打ち間違いの名前・型の不一致は翻訳時に行番号つきで報告される（**OM のメッセージ**） | 実行：`c11_err`（`Typo`・`TypeMis`） |
| `parameter` を方程式で決めようとすると、`checkModel` は通るが `simulate` の翻訳で止まる（**OM の挙動**） | 実行：`c11_err`（`ParamEq`）。仕様の条文は確かめていない。カードには OM の挙動として書く |
| 方程式の数と変数の数が同じなだけでは、解の存在・一意性は保証されない。バランスしたモデルの定義 | 仕様 4.8 節。仕様 1.2 節（意味上の制約を満たしても、初期化できるとは限らない）。実行：`c11_run` |
| 矛盾した式の組は、OM では実行時（初期化）に失敗する（**OM の挙動**） | 実行：`c11_run`（`SingularStruct`） |
| 実数解の無い方程式は、OM では実行時に失敗する（**OM の挙動**） | 実行：`c11_run`（`NoRoot`：`sqrt(-3)`） |
| 同じ内容の式の組は、OM では成功し、解を 1 つ返す（**OM の挙動**）。成功は正しさの証明ではない | 実行：`c11_run`（`SingularNum`：`a = 0`・`b = 1`） |
| 基準電位（`Ground`）の無い閉回路は、個数が合っていても OM は翻訳で失敗する（**OM の挙動**。メッセージは指数低減の失敗） | 実行：`c11_ground` |
| 初期化では `2n + m` 個の未知数を解く。処理系は、診断を出して初期方程式を足し引きしてよい | 仕様 8.6・8.6.1 節 |
| `start` を与えない状態は、OM は警告を出し、既定値 0 を使う（**OM の挙動**） | 実行：`c11_init`（`NoStart`：`x(0) = 0`） |
| 高指数のモデルは、記号的な指数低減が前提。式を微分して状態を選び直す | 仕様 1.2 節・8.6 節 |
| 拘束を持つ振り子は、OM が指数低減して解く（ログに `Index Reduction neccessary!`・ダミー状態の選択）。糸の長さが保たれる。小角度近似と一致 | 実行：`c11_idx`（長さ 1、`x(4)` の差 3e-5）。`-d=bltdump` のログ（全文は載せない） |
| 拘束と整合しない初期値は、初期化の矛盾で止まる（**OM の挙動**） | 実行：`c11_bad`（`$START.y - y`） |
| `e < 1` のボールは有限時間 `t1 (1 + e)/(1 - e)` までに無限回衝突する（Zeno）。理論値 12.8506 | 8 章の解析解。実行：`c11_zeno` |
| Zeno を放置した OM の結果は、床を突き抜ける。静止の閾値を入れると静止する（**OM の挙動**） | 実行：`c11_zeno`（`Zeno`：`h(14) = -6.48`／`ZenoFixed`：`h = 0`・`v = 0`） |
| `-lv=LOG_INIT`・`LOG_NLS`・`-d=bltdump` などのログ指定 | 〔補足〕この教材の実行では `-lv=LOG_NLS`・`LOG_STATS`・`-d=bltdump` だけ使った。他は確かめていない。カードにしない |
| 構文エラー・`instantiateModel` の読み方・シミュレーションの収束の調整 | 1・3 章。収束のオプション（`tolerance`・`solver`）は〔補足〕扱っていない |
