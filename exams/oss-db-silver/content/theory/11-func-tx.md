---
title: 組み込み関数とトランザクション（文字列・数値・日付時刻・型変換・集約・BEGIN/COMMIT・SAVEPOINT・分離レベル・ロック）
order: 11
field: 組み込み関数とトランザクション
desc: 文字列・数値・日付時刻・書式変換（to_char/to_date）・型変換・条件式・集約の組み込み関数・BEGIN/COMMIT/ROLLBACK・SAVEPOINT・READ COMMITTED/REPEATABLE READ/SERIALIZABLE・SELECT FOR UPDATE・LOCK TABLE・デッドロック
---

# 組み込み関数とトランザクション（文字列・数値・日付時刻・型変換・集約・BEGIN/COMMIT・SAVEPOINT・分離レベル・ロック）

試験範囲 **S3.2「組み込み関数」（重要度 2・4%）** と **S3.3「トランザクション」（重要度 1・2%）**。**関数は引数と結果を問う**（`substr`・`trim`・`round`・`extract`・`to_char` など）。**トランザクションは分離レベルの違いとロックの動き**を問う。

| 試験範囲の項目（番号と用語だけ） | この章の節 |
| --- | --- |
| 文字列関数・演算子 | 1 |
| 数値関数・演算子 | 2 |
| 日付・時刻の関数 | 3 |
| 型変換・書式変換 | 4 |
| 条件式・集約関数・その他 | 5 |
| トランザクション制御（BEGIN・COMMIT・ROLLBACK・SAVEPOINT） | 6 |
| 分離レベル | 7 |
| 明示的なロック・デッドロック | 8 |

実機は PostgreSQL 19.0。接続は `LANG=C.UTF-8` のデータベース。

---

## 1. 文字列関数

```
SELECT length('日本語abc'), char_length('日本語abc'), octet_length('日本語abc'), lower('ABC'), upper('abc'), initcap('hello world foo'), reverse('abc');
 6 | 6 | 12 | abc | ABC | Hello World Foo | cba
```

- **`length`・`char_length` は文字数、`octet_length` はバイト数**（日本語は UTF-8 で 3 バイト）。

**切り出しと位置**：

```
SELECT substring('abcdef' from 2 for 3), substr('abcdef', 3), substr('abcdef', 0, 3), substr('abcdef', -1, 3), left('abcdef', 2), right('abcdef', 2), position('cd' in 'abcdef'), strpos('abcdef', 'zz');
 bcd | cdef | ab | a | ab | ef | 3 | 0
```

| 関数 | 内容 |
| --- | --- |
| **`substr(文字列, 開始, 長さ)`**／`substring(… from … for …)` | **開始は 1 から**。長さを省くと最後まで |
| `left(s, n)`／`right(s, n)` | 先頭／末尾から n 文字 |
| **`position('部分' in 文字列)`**／`strpos(文字列, '部分')` | **見つかった位置（1 から）。無ければ 0** |

- **`substr('abcdef', 0, 3)` は `ab`**（位置 0 と 1 と 2 のうち、存在する 1・2 の2文字）、**`substr('abcdef', -1, 3)` は `a`**（位置 −1・0・1 のうち 1 だけ）。**「開始から長さ分」ではなく、「開始〜開始+長さ−1 の位置にある文字」**。

**空白と文字の除去・詰め**：

```
SELECT 'x' || trim('  ab  ') || 'x', 'x' || ltrim('  ab  ') || 'x', 'x' || rtrim('  ab  ') || 'x', trim(both 'x' from 'xxabxx'), trim(leading 'x' from 'xxabxx'), btrim('xyabyx', 'xy');
 xabx | xab  x | x  abx | ab | abxx | ab
SELECT lpad('7', 3, '0'), rpad('7', 3, '*'), lpad('abcdef', 3, '0'), repeat('ab', 3), replace('a-b-c', '-', '+'), translate('abc', 'ab', 'xy'), overlay('abcdef' placing 'XX' from 2 for 2);
 007 | 7** | abc | ababab | a+b+c | xyc | aXXdef
```

| 関数 | 内容 |
| --- | --- |
| **`trim([both|leading|trailing] [文字] from 文字列)`** | 両端（既定）・先頭・末尾から文字（既定は空白）を除く |
| `ltrim`／`rtrim`／`btrim(s, 文字集合)` | 先頭／末尾／両端から **文字集合に含まれる文字をすべて** |
| **`lpad(s, 長さ, 詰め文字)`**／`rpad` | 左／右を詰める。**長さより長ければ切り詰める**（`lpad('abcdef',3,'0')` は `abc`） |
| `repeat(s, n)`・`replace(s, 旧, 新)` | 繰り返し・置換 |
| **`translate(s, 対象文字, 置換文字)`** | **1文字ずつ対応させて置換** |
| `overlay(s placing 新 from 位置 for 長さ)` | 一部を差し替える |

**分割・正規表現・連結・書式**：

```
SELECT split_part('a,b,c', ',', 2), split_part('a,b,c', ',', 9) = '', string_to_array('a,b,c', ','), array_to_string(ARRAY['a','b'], '-'), regexp_replace('abc123', '[0-9]+', '#'), regexp_match('ab12cd', '[0-9]+');
 b | t | {a,b,c} | a-b | abc# | {12}
SELECT regexp_matches('a1b22', '[0-9]+', 'g');
 {1} / {22}                                              ← 'g' で全一致を行として返す
SELECT concat('a', NULL, 1), concat_ws('-', 'a', NULL, 'c'), format('%s is %s years, %I, %L', 'Bob', 30, 'my col', 'it''s'), ascii('A'), chr(65), md5('abc'), to_hex(255), quote_literal('a''b'), quote_ident('Mixed Case');
 a1 | a-c | Bob is 30 years, "my col", 'it''s' | 65 | A | 900150983cd24fb0d6963f7d28e17f72 | ff | 'a''b' | "Mixed Case"
```

- **`split_part(文字列, 区切り, n)`**：**n 番目（1 から）**。**存在しない位置は空文字列**（エラーにならない）。
- **`||` は NULL が混じると NULL**（08 章）、**`concat` は NULL を無視**、**`concat_ws(区切り, …)` は区切り付きで NULL を飛ばす**。
- **`format()`**：**`%s`＝文字列、`%I`＝識別子としてのクォート、`%L`＝リテラルとしてのクォート**（SQL インジェクション対策に使う `quote_ident`／`quote_literal` と同じ）。
- **`||` は文字列と他の型を連結できる**（`'a' || 1` は `a1`）が、**`1 || 2`（整数どうし）は `operator does not exist: integer || integer`** のエラー。

---

## 2. 数値関数

```
SELECT abs(-5), mod(10, 3), 10 % 3, power(2, 10), 2 ^ 10, sqrt(16), cbrt(27), exp(0), ln(1), log(100), log10(1000), sign(-3), pi(), degrees(pi());
 5 | 1 | 1 | 1024 | 1024 | 4 | 3.0000000000000004 | 1 | 0 | 2 | 3 | -1 | 3.141592653589793 | 180
```

- **`log(x)` は常用対数（底 10）、`ln(x)` が自然対数**（`log(100)` は 2）。**`^` はべき乗**（`2 ^ 10` は 1024。**XOR ではない**）。**`cbrt(27)` は `float8` なので誤差が出る**（`3.0000000000000004`）。

**丸め**：

```
SELECT ceil(1.2), ceiling(-1.2), floor(1.8), round(1.5), round(-1.5), round(0.125, 2), round(0.135, 2), trunc(1.99), trunc(-1.99), trunc(123.456, 1), div(7, 2), gcd(12, 18), factorial(5);
 2 | -1 | 1 | 2 | -2 | 0.13 | 0.14 | 1 | -1 | 123.4 | 3 | 6 | 120
```

| 関数 | 内容 |
| --- | --- |
| **`round(x[, 桁])`** | **四捨五入**（`numeric` は 0 から遠い方向。`round(-1.5)` は `-2`）。桁は負でも可（09 章） |
| **`trunc(x[, 桁])`** | **切り捨て（0 方向）** |
| **`ceil`／`ceiling`** | **切り上げ（大きい方向）**（`ceiling(-1.2)` は `-1`） |
| **`floor`** | **切り下げ（小さい方向）** |
| `div(a, b)` | 整数の商 |
| `mod(a, b)`／`%` | 剰余（**符号は割られる数に従う**：`mod(-7, 2)` は `-1`） |

**最大・最小**：

```
SELECT greatest(1, 5, 3), least(1, 5, 3), greatest(1, NULL, 3), least('b', 'a'), width_bucket(5, 0, 10, 5);
 5 | 1 | 3 | a | 3
```

- **`greatest`／`least` は NULL を無視**する（集約関数 `max`／`min` と同じ性質）。ただし **全部 NULL なら NULL**。
- `width_bucket(値, 下限, 上限, バケット数)`：ヒストグラムの区間番号。
- 乱数：`random()`（0 以上 1 未満）。

---

## 3. 日付・時刻の関数

**現在の日時**：

```
SELECT pg_typeof(current_timestamp), pg_typeof(localtimestamp), pg_typeof(current_time);
 timestamp with time zone | timestamp without time zone | time with time zone
BEGIN; SELECT now() = (SELECT now()), pg_sleep(0.01), now() = clock_timestamp(); COMMIT;
 t |  | f                                ← now() はトランザクションの中では変わらない
```

| 関数 | 内容 |
| --- | --- |
| **`now()`**・`current_timestamp`・`transaction_timestamp()` | **トランザクション開始時刻**（トランザクション内では一定） |
| `statement_timestamp()` | **文の開始時刻** |
| **`clock_timestamp()`** | **呼ぶたびに変わる実時刻** |
| `current_date`・`current_time`・`localtimestamp` | 現在の日付・時刻（`localtimestamp` は `timestamp without time zone`） |

**日付の演算**：

```
SELECT date '2026-12-10' + 1, date '2026-12-10' - 1, date '2026-12-10' + interval '1 month', timestamp '2026-12-10 10:00' + interval '90 minutes', interval '1 day' * 3, interval '2 hours' / 2, date '2026-12-31' - date '2026-12-10';
 2026-12-11 | 2026-12-09 | 2027-01-10 00:00:00 | 2026-12-10 11:30:00 | 3 days | 01:00:00 | 21
```

**取り出しと切り捨て**：

```
SELECT extract(year FROM timestamp '2026-12-10 13:45:30'), extract(month FROM date '2026-12-10'), extract(day FROM date '2026-12-10'), extract(hour FROM timestamp '2026-12-10 13:45:30'), extract(epoch FROM timestamp '1970-01-02'), extract(dow FROM date '2026-12-13'), extract(doy FROM date '2026-12-10'), extract(week FROM date '2026-12-10'), extract(quarter FROM date '2026-12-10'), date_part('year', date '2026-12-10');
 2026 | 12 | 10 | 13 | 86400.000000 | 0 | 344 | 50 | 4 | 2026
SELECT date_trunc('hour', timestamp '2026-12-10 13:45:30'), date_trunc('month', date '2026-12-10'), date_trunc('year', timestamp '2026-12-10 13:45'), date_trunc('week', date '2026-12-10');
 2026-12-10 13:00:00 | 2026-12-01 00:00:00+00 | 2026-01-01 00:00:00 | 2026-12-07 00:00:00+00
```

| 関数 | 内容 |
| --- | --- |
| **`extract(フィールド from 値)`**／`date_part('フィールド', 値)` | 年 `year`・月 `month`・日 `day`・時 `hour`・**`dow`（曜日。日曜 0）**・`doy`（年の通算日）・**`epoch`（1970-01-01 からの秒）**・`week`・`quarter` |
| **`date_trunc('単位', 値)`** | 単位より下を切り捨て（`week` は月曜始まり：12/10(木) → 12/7(月)） |
| **`age(a, b)`**／`age(a)` | **a − b を「年月日」の期間で**（1つなら現在との差） |
| `make_date`・`make_timestamp`・`make_interval` | 部品から作る |
| `justify_days`・`justify_hours` | 30日を1か月などに正規化 |

- **`date_trunc('month', date)` の結果は `timestamptz`**（`date` を `timestamptz` に暗黙変換する。表示にオフセットが付く）。`timestamp` を渡せば `timestamp` で返る。
- **`extract` の結果の型は版で変わった**（14 以降 `numeric`。`date_part` は `double precision`。下の「旧版との違い」）。

```
SELECT age(timestamp '2026-12-10', timestamp '2000-01-15'), age(date '2026-12-10', date '2026-12-01'), make_date(2026, 12, 10), make_interval(days => 3), justify_days(interval '35 days'), 'infinity'::date;
 26 years 10 mons 26 days | 9 days | 2026-12-10 | 3 days | 1 mon 5 days | infinity
```

**不正な日付は入力時にエラー**：

```
SELECT '2026-02-30'::date;
ERROR:  date/time field value out of range: "2026-02-30"
SELECT to_date('2026-13-45', 'YYYY-MM-DD');
ERROR:  date/time field value out of range: "2026-13-45"
```

---

## 4. 型変換と書式変換

### 型変換

```
SELECT CAST('12' AS int), '12'::int, int '12';
 12 | 12 | 12
SELECT '12abc'::int;
ERROR:  invalid input syntax for type integer: "12abc"
SELECT CAST(3.7 AS int), 3.5::int, 2.5::int, (-2.5)::int, 1e3::int, '1e3'::numeric;
 4 | 4 | 3 | -3 | 1000 | 1000
SELECT 10::numeric / 4, 10 / 4, 10 / 4.0, 10::float8 / 4;
 2.5000000000000000 | 2 | 2.5000000000000000 | 2.5
SELECT 'true'::boolean, 1::boolean, 0::boolean, 65::text, 'a'::char(3) || '|';
 t | t | f | 65 | a|                              ← char(n) を text へ連結すると末尾の空白が消える
```

- **`CAST(値 AS 型)`**・**`値::型`**・**`型 値`**（`int '12'`）の3通り。
- **小数 → 整数のキャストは «四捨五入»（切り捨てではない）**：`CAST(3.7 AS int)` は **4**、`2.5::int` は **3**、`(-2.5)::int` は **−3**。**切り捨てなら `trunc()`**。
- **整数どうしの割り算は整数**、**どちらかが `numeric`／`float` なら小数**（`10 / 4 = 2`、`10 / 4.0 = 2.5`）。
- **`NULL`・`'abc'` などの型の決まらないリテラルは、文脈で型が決まる**（`'2' + 3` は 5。09 章）。

### to_char・to_date・to_timestamp・to_number

```
SELECT to_char(timestamp '2026-12-10 13:45:30', 'YYYY-MM-DD HH24:MI:SS'), to_char(timestamp '2026-12-10 13:45:30', 'Dy Mon DD, YYYY HH12:MI AM'), to_char(date '2026-12-10', 'Day'), to_char(date '2026-12-10', 'DDD'), to_char(date '2026-12-10', 'WW'), to_char(date '2026-12-10', 'FMMonth FMDD');
 2026-12-10 13:45:30 | Thu Dec 10, 2026 01:45 PM | Thursday  | 344 | 50 | December 10
```

| 書式（日付） | 意味 |
| --- | --- |
| **`YYYY`／`MM`／`DD`** | 年（4桁）／月／日 |
| **`HH24`／`HH12`／`MI`／`SS`** | 時（24／12時間）／分／秒 |
| `AM`／`PM` | 午前午後 |
| `Dy`／`Day`・`Mon`／`Month` | 曜日・月の略称／名称（**`Day`・`Month` は空白で右詰め**） |
| `DDD`・`WW`・`Q` | 年内通算日・年内の週・四半期 |
| **`FM`** | **先頭の0と空白を消す**（`FMMonth FMDD` → `December 10`） |

```
SELECT to_char(1234567.891, '9,999,999.99'), to_char(1234.5, 'FM9999.00'), to_char(0.5, '0.00'), to_char(-5, '999S'), to_char(12, '00000'), to_char(1234567.891, 'FM999G999G999D00');
  1,234,567.89 | 1234.50 |  0.50  |   5- | 00012 | 1,234,567.89
SELECT to_date('20261210', 'YYYYMMDD'), to_date('10/12/26', 'DD/MM/YY'), to_timestamp('2026-12-10 13:45', 'YYYY-MM-DD HH24:MI') AT TIME ZONE 'UTC', to_number('1,234.5', '9,999.9'), to_number('12', '99') + 1;
 2026-12-10 | 2026-12-10 | 2026-12-10 13:45:00 | 1234.5 | 13
```

| 書式（数値） | 意味 |
| --- | --- |
| **`9`** | 数字（**先頭は空白で埋まる**。符号の分の空きが付く） |
| **`0`** | 数字（**先頭を 0 で埋める**） |
| **`,`**／**`.`** | 桁区切り／小数点 |
| `G`・`D` | ロケールの桁区切り・小数点 |
| `S`・`MI` | 符号（`S` は常に付ける） |
| **`FM`** | 空白を除く |

- **`to_char(数値, '9999')` の結果は符号用の空白が先頭に付く**（`FM` で消す）。**`to_timestamp` の結果は `timestamptz`**。

---

## 5. 条件式・集約関数・その他

### 条件式

```
SELECT COALESCE(NULL, NULL, 3), NULLIF(1, 1), NULLIF(1, 2), CASE 1 WHEN 1 THEN 'one' WHEN 2 THEN 'two' END, CASE WHEN false THEN 1 END, num_nulls(1, NULL, NULL), num_nonnulls(1, NULL);
 3 | (NULL) | 1 | one | (NULL) | 2 | 1
```

- 08 章の `COALESCE`・`NULLIF`・`CASE` のとおり。**`CASE` は一致しないと `ELSE` がなければ NULL**。**`IN`・`BETWEEN` と NULL**：

```
SELECT 5 BETWEEN 1 AND 10, 5 NOT BETWEEN 1 AND 4, 'a' IN ('a','b'), NULL IN (1, NULL), 1 IN (2, NULL), 1 NOT IN (2, NULL), true AND NULL, false AND NULL, true OR NULL;
 t | t | t | (NULL) | (NULL) | (NULL) | (NULL) | f | t
```

### 集約関数

```
SELECT count(*), count(1), sum(x), avg(x), min(x), max(x), count(DISTINCT x), stddev(x), variance(x), bool_and(x > 0), bool_or(x > 2), string_agg(x::text, ','), array_agg(x) FROM (VALUES (1),(2),(NULL),(2)) t(x);
 4 | 4 | 5 | 1.6666666666666667 | 1 | 2 | 2 | 0.57735026918962576451 | 0.33333333333333333333 | t | f | 1,2,2 | {1,2,2,NULL}
SELECT sum(x) FROM (SELECT 1 WHERE false) t(x);
 (NULL)                                        ← 行がないと sum は NULL
SELECT count(*), sum(x), avg(x) FROM (SELECT 1 AS x WHERE false) t;
 0 | (NULL) | (NULL)                           ← count だけ 0
```

| 関数 | NULL の扱い |
| --- | --- |
| `count(*)` | **すべての行を数える** |
| **`count(列)`**・`sum`・`avg`・`min`・`max`・`stddev`・`variance` | **NULL を無視** |
| `array_agg`・`string_agg` | `array_agg` は NULL も含める（上の `{1,2,2,NULL}`）、`string_agg` は NULL を飛ばす |
| `bool_and`／`bool_or` | 真偽の AND／OR |

- **`avg(x)` は NULL を除いた平均**（上は `(1+2+2)/3 = 1.6667`。4 行ではない）。

### 集合を返す関数・その他

```
SELECT generate_series(1, 10, 3), generate_series('2026-01-01'::date, '2026-01-03', '1 day');
 1 | 2026-01-01 00:00:00+00 / 4 | 2026-01-02 ... / 7 | 2026-01-03 ... / 10 | (NULL)       ← 行数が違うときは足りない側が NULL
SELECT current_user, session_user, current_database(), current_schema(), version() LIKE 'PostgreSQL%';
 postgres | postgres | postgres | public | t
```

- **`generate_series(開始, 終了[, 刻み])`**：整数・日付・タイムスタンプの連番を行で返す。
- 情報関数：`current_user`・`session_user`・`current_database()`・`current_schema()`・`version()`・`pg_backend_pid()`・`inet_server_port()`（ソケット接続では NULL）。

**引数の型が合わない関数はエラー**：

```
SELECT abs('x');
ERROR:  invalid input syntax for type double precision: "x"
```

---

## 旧版との違い（PostgreSQL 14 実機）

```
SELECT extract(year FROM date '2026-12-10'), pg_typeof(extract(year FROM date '2026-12-10')), pg_typeof(date_part('year', date '2026-12-10'));
 2026 | numeric | double precision
SELECT CAST(3.7 AS int), 2.5::int, round(2.5), round(2.5::float8), date_trunc('month', date '2026-12-10'), substr('abcdef', 0, 3), to_char(date '2026-12-10', 'FMMonth FMDD');
 4 | 3 | 3 | 2 | 2026-12-01 00:00:00+00 | ab | December 10
SELECT 1 || 2;
ERROR:  operator does not exist: integer || integer
```

- 〔版〕**`extract` の戻り値は 14 から `numeric`**（14 のリリースノート。**`date_part` は `double precision` のまま**）。13 以前は `extract` も `double precision`。
- **`round(2.5)` は `numeric` で 3、`double precision` では 2**（実機 14）。
- 本章の文字列・日付・型変換・集約・トランザクションの基本は 14 でも同じ結果（上の例は 19 と 14 で一致）。

---

## 6. トランザクション制御

**トランザクション＝ «全部成功するか、全部なかったことになる» 処理のまとまり**。**既定では、1つの SQL 文ごとに自動でトランザクションが開始・終了する（自動コミット）**。

```
BEGIN;
UPDATE acc SET bal = bal - 10 WHERE id = 1;
SELECT bal FROM acc WHERE id = 1;   → 90          ← 自分には見える
ROLLBACK;
SELECT bal FROM acc WHERE id = 1;   → 100         ← 取り消された
```

| コマンド | 内容 |
| --- | --- |
| **`BEGIN`**／`START TRANSACTION` | トランザクション開始（オプションで `ISOLATION LEVEL …`・`READ ONLY`） |
| **`COMMIT`**／`END` | 確定 |
| **`ROLLBACK`**／`ABORT` | 取り消し |
| **`SAVEPOINT 名`** | トランザクション内の途中の目印 |
| **`ROLLBACK TO 名`** | 目印まで戻す（トランザクションは続く） |
| **`RELEASE 名`** | 目印を破棄（変更は残る） |

**エラーが起きるとトランザクションは «中断状態»**：

```
BEGIN;
UPDATE acc SET bal = 0 WHERE id = 1;
SELECT 1/0;
ERROR:  division by zero
SELECT 1;
ERROR:  current transaction is aborted, commands ignored until end of transaction block
COMMIT;
ROLLBACK                                           ← COMMIT と書いても ROLLBACK として扱われる
SELECT bal FROM acc WHERE id = 1;   → 100          ← UPDATE も取り消された
```

- **エラーが一度出ると、`ROLLBACK`（または `COMMIT`＝実質 `ROLLBACK`）までほかのコマンドは実行できない**。**他の多くの DBMS と違い、その文だけ失敗して続けられるわけではない**。
- **psql の `\set ON_ERROR_ROLLBACK on`** にすると、**各文を自動で SAVEPOINT で囲み**、エラーになった文だけを取り消して続けられる（実機：1 つ目の `INSERT`、エラー、3 つ目の `INSERT` のあと `COMMIT` で、1 つ目と 3 つ目が残った）。

### SAVEPOINT

```
BEGIN;
INSERT INTO acc VALUES (3, 300);
SAVEPOINT sp1;
INSERT INTO acc VALUES (4, 400);
SAVEPOINT sp2;
INSERT INTO acc VALUES (1, 999);
ERROR:  duplicate key value violates unique constraint "acc_pkey"
ROLLBACK TO sp2;                        -- sp2 の時点へ（エラー状態から回復）
INSERT INTO acc VALUES (5, 500);
ROLLBACK TO sp1;                        -- sp1 へ戻す（4 と 5 の挿入が消える）
RELEASE sp1;
COMMIT;
SELECT id FROM acc ORDER BY 1;
 1 / 2 / 3                              ← 最初の 3 だけが残った
```

- **`ROLLBACK TO` はそのセーブポイントより後の変更を取り消すが、トランザクションは続く**。**エラー状態からも回復できる**。

### DDL もトランザクションに入る

```
BEGIN;
CREATE TABLE ddl_t (a int);
INSERT INTO ddl_t VALUES (1);
ROLLBACK;
SELECT to_regclass('ddl_t');
 (NULL)                                 ← 表の作成も取り消された
```

- **PostgreSQL は `CREATE TABLE`・`ALTER TABLE`・`TRUNCATE` などの DDL もロールバックできる**（`CREATE INDEX CONCURRENTLY`・`VACUUM`・`CREATE DATABASE` などはトランザクション内で実行できない）。

### psql での挙動

```
COMMIT;
WARNING:  there is no transaction in progress          ← トランザクションがなくても警告のみ（エラーではない）
BEGIN; BEGIN; COMMIT;
WARNING:  there is already a transaction in progress   ← 入れ子にはならず警告だけ
\set AUTOCOMMIT off                                    -- psql が自動で BEGIN する（COMMIT を忘れると確定しない）
```

---

## 7. 分離レベル（ISOLATION LEVEL）

**同時に動く複数のトランザクションが、互いの変更をどう見るか**を決める。**PostgreSQL は MVCC なので、読み取りは書き込みを待たず、書き込みは読み取りを待たない**（01 章）。

```
SHOW transaction_isolation;           → read committed
SHOW default_transaction_isolation;   → read committed
BEGIN ISOLATION LEVEL REPEATABLE READ; SHOW transaction_isolation; COMMIT;
BEGIN; SET TRANSACTION ISOLATION LEVEL SERIALIZABLE; SHOW transaction_isolation; COMMIT;
BEGIN; SELECT 1; SET TRANSACTION ISOLATION LEVEL SERIALIZABLE; ROLLBACK;
ERROR:  SET TRANSACTION ISOLATION LEVEL must be called before any query     ← 最初の問い合わせの前でなければならない
BEGIN READ ONLY; INSERT INTO acc VALUES (9, 9); ROLLBACK;
ERROR:  cannot execute INSERT in a read-only transaction
```

| 分離レベル | ダーティリード | 反復不能読み取り | ファントムリード | シリアライゼーション異常 | PostgreSQL での実際 |
| --- | --- | --- | --- | --- | --- |
| **READ UNCOMMITTED** | 起きない（※） | 起きる | 起きる | 起きる | **READ COMMITTED と同じ動作** |
| **READ COMMITTED**（**既定**） | **起きない** | **起きる** | 起きる | 起きる | 文ごとに最新のコミット済みを見る |
| **REPEATABLE READ** | 起きない | **起きない** | **起きない**（標準では許容） | 起きる | **トランザクション開始後の最初の文の時点のスナップショット** |
| **SERIALIZABLE** | 起きない | 起きない | 起きない | **起きない** | 衝突時にエラーで一方を失敗させる |

（※ PostgreSQL では `READ UNCOMMITTED` を指定しても **ダーティリードは起きない**。実機で `BEGIN ISOLATION LEVEL READ UNCOMMITTED; SHOW transaction_isolation;` は `read uncommitted` と表示されるが、動作は `READ COMMITTED`。）

### 実機で確かめた違い（2つのセッション）

**READ COMMITTED：同じトランザクション内でも、2回目の読み取りで他の人のコミットが見える**：

```
セッションA: BEGIN; SELECT bal FROM acc WHERE id=2;  → 200 ; (2秒待つ) ; SELECT bal FROM acc WHERE id=2;  → 201
セッションB: UPDATE acc SET bal = bal + 1 WHERE id=2;     （Aの待ち時間の間にコミット）
```

**REPEATABLE READ：最初の読み取り時点のスナップショットが保たれる**：

```
セッションA: BEGIN ISOLATION LEVEL REPEATABLE READ; SELECT bal … → 201 ; (待つ) ; SELECT bal … → 201 ; SELECT count(*) FROM acc → 5
セッションB: UPDATE acc SET bal = bal + 1 WHERE id=2;  INSERT INTO acc VALUES (20, 20);
                                                       ← 更新も新しい行も A には見えない（ファントムも起きない）
```

**REPEATABLE READ：同じ行を更新しようとすると、後から更新する側がエラー**：

```
セッションA: BEGIN ISOLATION LEVEL REPEATABLE READ; SELECT bal … → 202 ; (待つ) ; UPDATE acc SET bal = bal + 100 WHERE id=2;
セッションB: UPDATE acc SET bal = bal + 1 WHERE id=2;     （先にコミット）
→ A:  ERROR:  could not serialize access due to concurrent update
```

**READ COMMITTED：更新が衝突すると、待ってから最新の行で条件を評価し直す**：

```
セッションA: BEGIN; UPDATE acc SET bal = bal + 1000 WHERE id=1;   (bal は 100 → 1100、まだ未コミット)
セッションB: UPDATE acc SET bal = bal * 2 WHERE id=1 RETURNING bal;   → A のコミットを待ち、1100 × 2 = 2200
```

**SERIALIZABLE：ライトスキュー（各自の読み取りに基づく更新で、全体の条件が壊れる）を検出**：

```
CREATE TABLE doc (id int, oncall boolean);  INSERT INTO doc VALUES (1,true),(2,true);
セッションA: BEGIN ISOLATION LEVEL SERIALIZABLE; SELECT count(*) FROM doc WHERE oncall; → 2 ; (待つ) ; UPDATE doc SET oncall=false WHERE id=1; COMMIT;
セッションB: BEGIN ISOLATION LEVEL SERIALIZABLE; SELECT count(*) FROM doc WHERE oncall; → 2 ; UPDATE doc SET oncall=false WHERE id=2; COMMIT;     （先にコミット）
→ A:  ERROR:  could not serialize access due to read/write dependencies among transactions
      DETAIL:  Reason code: Canceled on identification as a pivot, during write.
      HINT:  The transaction might succeed if retried.
```

- **REPEATABLE READ・SERIALIZABLE では、`could not serialize access ...` のエラーが起こりうるので、アプリケーション側で再試行する**（HINT に書かれている）。
- **READ COMMITTED は衝突でエラーにならず、待って最新の行を使う**（そのため、更新の組み合わせで想定外の結果になることがある）。

---

## 8. ロック

### 行ロック（SELECT … FOR …）

```
セッションA: BEGIN; SELECT id FROM acc WHERE id=1 FOR UPDATE; (3秒間保持)
セッションB:
SELECT id FROM acc WHERE id=1 FOR UPDATE NOWAIT;
ERROR:  could not obtain lock on row in relation "acc"                  ← 待たずに即エラー
SELECT id FROM acc WHERE id IN (1,2) ORDER BY id FOR UPDATE SKIP LOCKED;
 2                                                                      ← ロックされている行を飛ばす
SET lock_timeout='500ms';  UPDATE acc SET bal=bal WHERE id=1;
ERROR:  canceling statement due to lock timeout                        ← 一定時間待って諦める
CONTEXT:  waiting for ShareLock on transaction 1387
SELECT id FROM acc WHERE id=1;
 1                                                                      ← 通常の SELECT は待たされない
SELECT id FROM acc WHERE id=1 FOR SHARE NOWAIT;
ERROR:  could not obtain lock on row in relation "acc"                  ← FOR UPDATE と FOR SHARE は共存できない
```

| 句 | 意味 |
| --- | --- |
| **`FOR UPDATE`** | **更新するつもりで行を排他ロック**（他の `UPDATE`・`DELETE`・`FOR UPDATE`・`FOR SHARE` が待つ） |
| **`FOR SHARE`** | **共有ロック**（他の `FOR SHARE` とは共存。更新は待つ） |
| `FOR NO KEY UPDATE`・`FOR KEY SHARE` | より弱いロック（外部キーの検査で使われる） |
| **`NOWAIT`** | **ロックが取れなければ即エラー** |
| **`SKIP LOCKED`** | **ロックされた行を飛ばして続行**（キューの取り出しに使う） |
| `lock_timeout` | **ロック待ちの上限**（超えるとエラー） |

- **通常の `SELECT` はロックを取らず、他のセッションの行ロックに待たされない**（MVCC）。**ロックの状況は `pg_locks`**（07 章）：

```
SELECT l.mode, l.granted, l.locktype, c.relname FROM pg_locks l LEFT JOIN pg_class c ON c.oid=l.relation WHERE l.pid <> pg_backend_pid() AND l.locktype IN ('relation','transactionid','tuple') ORDER BY 3,1;
 RowShareLock  | t | relation      | acc
 RowShareLock  | t | relation      | acc_pkey
 ExclusiveLock | t | transactionid |
```

- **`FOR UPDATE` を実行したセッションは、表に `RowShareLock`、自分のトランザクション ID に `ExclusiveLock`** を持つ。**行ロック自体はタプルの中（ディスク上）にあり、`pg_locks` には出ない**。待っているセッションはこの **トランザクション ID のロックを待つ**（上のエラーの `waiting for ShareLock on transaction 1387`）。

### テーブルロック（LOCK TABLE）

```
セッションA: BEGIN; LOCK TABLE acc IN ACCESS EXCLUSIVE MODE; (2秒)
セッションB: SET statement_timeout='400ms'; SELECT count(*) FROM acc;
ERROR:  canceling statement due to statement timeout
CONTEXT:  waiting for AccessShareLock on relation 17458 of database 17457          ← SELECT も待たされる
セッションB: BEGIN; LOCK TABLE acc IN ACCESS SHARE MODE NOWAIT;
ERROR:  could not obtain lock on relation "acc"
-- ROW EXCLUSIVE のとき
セッションA: BEGIN; LOCK TABLE acc IN ROW EXCLUSIVE MODE; (1.5秒)
セッションB: SELECT count(*) FROM acc;  → 6                                        ← SELECT は待たない
セッションB: BEGIN; LOCK TABLE acc IN SHARE MODE NOWAIT;
ERROR:  could not obtain lock on relation "acc"                                    ← SHARE は ROW EXCLUSIVE と衝突
```

| モード（弱い → 強い） | 主な取得元 |
| --- | --- |
| `ACCESS SHARE` | **`SELECT`** |
| `ROW SHARE` | `SELECT … FOR UPDATE／SHARE` |
| **`ROW EXCLUSIVE`** | **`INSERT`・`UPDATE`・`DELETE`** |
| `SHARE UPDATE EXCLUSIVE` | **`VACUUM`**（`FULL` なし）・`ANALYZE`・`CREATE INDEX CONCURRENTLY` |
| **`SHARE`** | **`CREATE INDEX`**（通常） |
| `SHARE ROW EXCLUSIVE`・`EXCLUSIVE` | 一部のコマンド |
| **`ACCESS EXCLUSIVE`** | **`DROP TABLE`・`TRUNCATE`・`VACUUM FULL`・多くの `ALTER TABLE`**（**`SELECT` も待たされる**） |

- **`ACCESS EXCLUSIVE` は `SELECT` とも衝突する**唯一のモード。**`ALTER TABLE` を本番で実行するときは、`lock_timeout` を付けて長い待ちを避ける**のが定石。

### デッドロック

```
セッションA: BEGIN; UPDATE acc SET bal=bal WHERE id=1; (待つ) UPDATE acc SET bal=bal WHERE id=2; COMMIT;
セッションB: BEGIN; UPDATE acc SET bal=bal WHERE id=2; (待つ) UPDATE acc SET bal=bal WHERE id=1; COMMIT;
→ ERROR:  deadlock detected
  DETAIL:  Process 4824 waits for ShareLock on transaction 1392; blocked by process 4822.
  Process 4822 waits for ShareLock on transaction 1393; blocked by process 4824.
  HINT:  See server log for query details.
  CONTEXT:  while updating tuple (0,19) in relation "acc"
SHOW deadlock_timeout;
 1s
```

- **互いに相手のロックを待つとデッドロック**。**PostgreSQL は `deadlock_timeout`（既定 1 秒）待ってから検出し、どちらか一方のトランザクションを `ERROR: deadlock detected` で中止する**（もう一方は続行して成功する）。**ロックを取る順序を揃えると避けられる**。

### アドバイザリロック

```
SELECT pg_try_advisory_lock(42);  → t
SELECT pg_advisory_unlock(42);    → t
SELECT pg_advisory_unlock(42);
WARNING:  you don't own a lock of type ExclusiveLock
 f
```

- **アプリケーションが自分で意味を決める «名前だけの» ロック**（表や行とは無関係）。**セッション単位**（`pg_advisory_lock`）と**トランザクション単位**（`pg_advisory_xact_lock`）。

---

## 9. 判断の型

| 問われ方 | まず疑う答え |
| --- | --- |
| 文字数／バイト数 | **`char_length`／`octet_length`**（`length` は文字数） |
| 部分文字列（位置は 1 から） | **`substr`／`substring`** |
| 前後の空白を除く／左を 0 で埋める | **`trim`**／**`lpad`** |
| 四捨五入／切り捨て／切り上げ | **`round`**／**`trunc`**／**`ceil`** |
| 小数を整数にキャスト | **四捨五入される**（切り捨てではない） |
| 整数の割り算 | **整数（切り捨て）**（`10/4 = 2`） |
| 現在の日時（トランザクション内で一定／常に変わる） | **`now()`**／**`clock_timestamp()`** |
| 日付の部品を取り出す／切り捨てる | **`extract`／`date_part`**／**`date_trunc`** |
| 日付を文字列に／文字列を日付に | **`to_char`**／**`to_date`・`to_timestamp`** |
| NULL を無視する集約 | **`sum`・`avg`・`count(列)`**（`count(*)` は数える） |
| 行がないときの `sum` | **NULL**（`count` は 0） |
| トランザクションの途中に目印 | **`SAVEPOINT`**（`ROLLBACK TO`） |
| エラー後に続けて実行 | **できない**（`ROLLBACK` か `ROLLBACK TO`） |
| 既定の分離レベル | **READ COMMITTED** |
| 反復不能読み取りを防ぐ | **REPEATABLE READ 以上** |
| PostgreSQL の READ UNCOMMITTED | **READ COMMITTED と同じ** |
| 衝突時に再試行が要る | **REPEATABLE READ／SERIALIZABLE**（`could not serialize access`） |
| 行をロックして更新 | **`SELECT … FOR UPDATE`**（待たないなら `NOWAIT`、飛ばすなら `SKIP LOCKED`） |
| `SELECT` も待たされるロック | **`ACCESS EXCLUSIVE`** |
| デッドロックの扱い | **一方が `deadlock detected` で中止**（`deadlock_timeout` = 1s） |

---

## 事実と出典

| 事実 | 出典 |
| --- | --- |
| 文字列関数と演算子（`substr`・`trim`・`lpad`・`split_part`・`format`・`regexp_*`） | <https://www.postgresql.org/docs/19/functions-string.html> |
| 数学関数（`round`・`trunc`・`ceil`・`floor`・`mod`・`greatest`） | <https://www.postgresql.org/docs/19/functions-math.html> ・ <https://www.postgresql.org/docs/19/functions-conditional.html> |
| 日付時刻関数（`extract`・`date_trunc`・`age`・`now`・`clock_timestamp`） | <https://www.postgresql.org/docs/19/functions-datetime.html> |
| 書式関数（`to_char`・`to_date`・`to_timestamp`・`to_number`） | <https://www.postgresql.org/docs/19/functions-formatting.html> |
| 型変換（`CAST`・`::`・数値型の丸め） | <https://www.postgresql.org/docs/19/typeconv.html> ・ <https://www.postgresql.org/docs/19/sql-expressions.html#SQL-SYNTAX-TYPE-CASTS> |
| 集約関数（NULL の扱い） | <https://www.postgresql.org/docs/19/functions-aggregate.html> |
| トランザクション制御（`BEGIN`・`COMMIT`・`ROLLBACK`・`SAVEPOINT`） | <https://www.postgresql.org/docs/19/sql-begin.html> ・ <https://www.postgresql.org/docs/19/sql-savepoint.html> ・ <https://www.postgresql.org/docs/19/tutorial-transactions.html> |
| 分離レベルと PostgreSQL での実際（READ UNCOMMITTED＝READ COMMITTED） | <https://www.postgresql.org/docs/19/transaction-iso.html> ・ <https://www.postgresql.org/docs/19/sql-set-transaction.html> |
| 明示的ロック（テーブルロックのモード・行ロック・デッドロック・アドバイザリロック） | <https://www.postgresql.org/docs/19/explicit-locking.html> ・ <https://www.postgresql.org/docs/19/sql-lock.html> ・ <https://www.postgresql.org/docs/19/sql-select.html#SQL-FOR-UPDATE-SHARE> |
| `deadlock_timeout`・`lock_timeout`・`statement_timeout` | <https://www.postgresql.org/docs/19/runtime-config-locks.html> ・ <https://www.postgresql.org/docs/19/runtime-config-client.html> |
| 実機の出力 | PostgreSQL 19.0（公式 Docker イメージ）。旧版の差は PostgreSQL 14.25（公式 `postgres:14`）で実行 |
