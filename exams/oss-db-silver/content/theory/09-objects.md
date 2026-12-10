---
title: データ型・表定義・各種オブジェクト（型・制約・ALTER TABLE・インデックス・ビュー・シーケンス・パーティション・表領域）
order: 9
field: データ型・表定義・各種オブジェクト
desc: 数値・文字列・日時・boolean・配列・JSON・列挙・範囲型・制約（PK/FK/UNIQUE/CHECK/NOT NULL）・ALTER TABLE・インデックス（btree/hash/GIN/GiST/BRIN）・ビュー・マテリアライズドビュー・シーケンス・識別列・生成列・パーティション・継承・表領域・TOAST
---

# データ型・表定義・各種オブジェクト（型・制約・ALTER TABLE・インデックス・ビュー・シーケンス・パーティション・表領域）

試験範囲 **S3.1「SQL コマンド」のうち、データ型・テーブル定義・各種データベースオブジェクト**（S3.1 全体は 26%。この教材では 14% を本章に割り当て）。**型の特徴**（`char` と `varchar`・`numeric` と `float`・`timestamp` と `timestamptz`）、**制約の挙動**、**インデックスの種類と使われる条件**、**ビューとマテリアライズドビューの違い**が出る。

| 試験範囲の項目（番号と用語だけ） | この章の節 |
| --- | --- |
| データ型（数値・文字・日付時刻・boolean・配列・JSON ほか） | 1 |
| テーブルの作成・制約 | 2 |
| ALTER TABLE・DROP | 3 |
| インデックス | 4 |
| ビュー・マテリアライズドビュー | 5 |
| シーケンス・識別列・生成列 | 6 |
| パーティション・継承 | 7 |
| 表領域・TOAST・一時表 | 8 |
| ドメイン・コメント | 9 |

実機は PostgreSQL 19.0。**NOT NULL の格納、生成列の既定、TOAST の圧縮方式など、新しい版で変わった点は〔版〕で示す**。

---

## 1. データ型

### 数値型

| 型 | サイズ | 範囲・特徴 |
| --- | --- | --- |
| `smallint`（`int2`） | 2 バイト | −32768〜32767 |
| `integer`（`int`・`int4`） | 4 バイト | −2147483648〜2147483647 |
| `bigint`（`int8`） | 8 バイト | 約 ±9.2×10¹⁸ |
| **`numeric(p, s)`**（`decimal`） | 可変 | **正確な十進数**（精度 p・小数 s）。**金額に使う** |
| `real`（`float4`）／`double precision`（`float8`） | 4／8 バイト | **近似値の浮動小数点** |
| `serial`・`bigserial`・`smallserial` | | 連番（6 節）。型ではなく **`int` ＋ シーケンス ＋ DEFAULT** の略記 |

```
SELECT typname, typlen FROM pg_type WHERE typname IN ('int2','int4','int8','float4','float8') ORDER BY typlen;
 int2 2 / float4 4 / int4 4 / float8 8 / int8 8
SELECT 32767::smallint, 2147483647::int, 9223372036854775807::bigint;
SELECT 2147483647::int + 1;
ERROR:  integer out of range
SELECT 32768::smallint;
ERROR:  smallint out of range
SELECT 0.1::float8 + 0.2::float8 = 0.3::float8, 0.1::numeric + 0.2::numeric = 0.3::numeric, 0.1::float8 + 0.2::float8;
 f | t | 0.30000000000000004
SELECT 1.5::numeric(5,2), 123.456::numeric(5,2);
 1.50 | 123.46                            ← 小数部は四捨五入して丸める
SELECT 123456.789::numeric(5,2);
ERROR:  numeric field overflow
DETAIL:  A field with precision 5, scale 2 must round to an absolute value less than 10^3.
SELECT 1/0;
ERROR:  division by zero
```

- **`numeric(5,2)`** は **全体 5 桁・小数 2 桁**＝整数部は 3 桁まで（上限は 10³ 未満）。
- **`float` は誤差が出る**ので、等値比較や金額には不向き。

**丸めの関数**（`round` は `numeric` と `float` で挙動が違う）：

```
SELECT round(2.5), round(3.5), round(2.5::float8), round(-2.5), trunc(2.7), ceil(2.1), floor(-2.1), round(123.456, 1), round(123.456, -1);
 3 | 4 | 2 | -3 | 2 | 3 | -3 | 123.5 | 120
```

- **`numeric` の `round(2.5)` は 3（四捨五入、0 から遠い方向）**、**`float8` の `round(2.5)` は 2（偶数への丸め）**。**`trunc` は切り捨て、`ceil` は切り上げ、`floor` は切り下げ**（負の数では `floor(-2.1) = -3`）。

### 文字列型

| 型 | 内容 |
| --- | --- |
| **`char(n)`**（`bpchar`） | **固定長（空白で埋める）**。**末尾の空白は比較で無視される** |
| **`varchar(n)`** | **最大 n 文字の可変長**（空白で埋めない） |
| **`text`** | **長さ制限なしの可変長**（PostgreSQL では `varchar` と性能差なし） |

```
SELECT 'abc'::char(5) = 'abc  '::char(5), length('abc'::char(5)), octet_length('abc'::char(5)), 'abc'::char(5) || 'x', length('日本語'), octet_length('日本語'), 'abcdef'::varchar(3);
 t | 3 | 5 | abcx | 3 | 9 | abc
CREATE TABLE t (c char(5), v varchar(5), x text);
INSERT INTO t VALUES ('ab', 'ab', 'ab');
INSERT INTO t VALUES ('abcdefg', 'ab', 'ab');
ERROR:  value too long for type character(5)
SELECT c, v, length(c), length(v), c = 'ab', c || '|', v || '|' FROM t;
   c   | v  | length | length | ?column? | ?column? | ?column?
-------+----+--------+--------+----------+----------+----------
 ab    | ab |      2 |      2 | t        | ab|      | ab|
```

- **`char(5)` に `'ab'` を入れると `'ab   '`（5 文字）で格納される**が、**`length()` は末尾の空白を数えず 2**、**`octet_length()` は 5**。**`||` で連結すると（`text` に変換されて）末尾の空白が消える**（`'abc'::char(5) || 'x'` は `abcx`）。
- **`length()`・`char_length()` は文字数**、**`octet_length()` はバイト数**（`'日本語'` は 3 文字・9 バイト。UTF-8）。
- **長すぎる値の挿入は、`char(n)`・`varchar(n)` ともエラー**（`value too long for type ...`）。ただし、**明示的なキャスト `'abcdef'::varchar(3)` は黙って切り詰められる**（結果は `abc`）。

### 日付・時刻型

| 型 | 内容 |
| --- | --- |
| `date` | 日付 |
| `time`（`time without time zone`）／`timetz` | 時刻 |
| **`timestamp`**（`without time zone`） | 日時（**タイムゾーンなし**） |
| **`timestamptz`**（`timestamp with time zone`） | **日時（内部は UTC。表示時にセッションのタイムゾーンへ変換）** |
| `interval` | 期間（`1 day 02:00:00`） |

```
SHOW timezone;
 Etc/UTC
SELECT '2026-12-10 13:45:00+09'::timestamptz, '2026-12-10 13:45:00+09'::timestamp;
 2026-12-10 04:45:00+00 | 2026-12-10 13:45:00         ← timestamp はオフセットを無視する
SET timezone = 'Asia/Tokyo';
SELECT '2026-12-10 13:45:00+09'::timestamptz;
 2026-12-10 13:45:00+09
SELECT '2026-12-10 13:45:00'::timestamptz;           ← オフセットなしはセッションのタイムゾーンとみなす
 2026-12-10 13:45:00+09
```

- **`timestamptz` は « 絶対的な時点 » を保存**し、**表示だけセッションの `TimeZone` で変わる**。**`timestamp` は «壁時計の値» をそのまま保存**する。**迷ったら `timestamptz`**。

**日時の計算と書式**：

```
SELECT date '2026-12-10' + 30, date '2026-12-10' - date '2026-01-01', timestamp '2026-12-10 13:45' - timestamp '2026-12-10 08:00', date '2026-01-31' + interval '1 month';
 2027-01-09 | 343 | 05:45:00 | 2026-02-28 00:00:00
SELECT extract(year FROM date '2026-12-10'), extract(dow FROM date '2026-12-10'), date_trunc('month', timestamp '2026-12-10 13:45'), to_char(timestamp '2026-12-10 13:45', 'YYYY/MM/DD HH24:MI'), to_date('2026/12/10','YYYY/MM/DD');
 2026 | 4 | 2026-12-01 00:00:00 | 2026/12/10 13:45 | 2026-12-10
```

- **`date + 整数`＝日数を足す**、**`date − date` は整数（日数）**、**`timestamp − timestamp` は `interval`**。**`1/31 + 1 か月` は月末に丸められて 2/28**。
- **`extract(dow …)`**：**日曜が 0**（2026-12-10 は木曜で 4）。**`date_trunc`** は指定した単位に切り捨て。

### その他の型

| 型 | 内容 |
| --- | --- |
| **`boolean`** | `true`/`false`/NULL。入力は `t`・`yes`・`1`・`on` ほか |
| **`uuid`** | 128 ビットの識別子（`gen_random_uuid()` で生成） |
| `bytea` | バイナリ（`'\xDEADBEEF'`） |
| **`inet`**・`cidr`・`macaddr` | ネットワークアドレス |
| **配列**（`int[]`・`text[]`） | 1次元以上の配列 |
| **`json`**・**`jsonb`** | JSON |
| **列挙型**（`CREATE TYPE … AS ENUM`） | 決まった値の順序つき集合 |
| **範囲型**（`int4range`・`daterange` …） | 範囲 |
| `money` | 通貨（ロケール依存。使わないのが無難） |

```
SELECT true, 'yes'::boolean, 't'::boolean, '0'::boolean, NULL::boolean;
 t | t | t | f | (NULL)
SELECT 'maybe'::boolean;
ERROR:  invalid input syntax for type boolean: "maybe"
SELECT 'a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11'::uuid, '\xDEADBEEF'::bytea, '192.168.0.1/24'::inet, '192.168.0.0/24'::cidr, host('192.168.0.1/24'::inet);
 a0eebc99-... | \xdeadbeef | 192.168.0.1/24 | 192.168.0.0/24 | 192.168.0.1
```

**配列**：

```
SELECT ARRAY[1,2,3], (ARRAY[10,20,30])[2], (ARRAY[10,20,30])[0], array_length(ARRAY[1,2,3],1), '{1,2,3}'::int[], ARRAY[1,2] || 3, 2 = ANY(ARRAY[1,2,3]), ARRAY[1,2,3] @> ARRAY[2];
 {1,2,3} | 20 | (NULL) | 3 | {1,2,3} | {1,2,3} | t | t
SELECT unnest(ARRAY[7,8]);
 7 / 8
```

- **配列の添字は 1 から始まる**（`[0]` は NULL。エラーにならない）。`@>` は «含む»、`= ANY(配列)` は «どれかに等しい»、**`unnest`** は配列を行に展開。

**JSON と JSONB**：

```
SELECT '{"a":1,"b":[1,2]}'::json, '{"a":1,  "a":2}'::json, '{"a":1,  "a":2}'::jsonb;
 {"a":1,"b":[1,2]} | {"a":1,  "a":2} | {"a": 2}
SELECT '[1,2]'::jsonb @> '[1]', '{"a":{"b":5}}'::jsonb #>> '{a,b}', '{"a":1}'::jsonb ->> 'a', '{"a":1}'::jsonb -> 'a', jsonb_typeof('{"a":1}'::jsonb -> 'a');
 t | 5 | 1 | 1 | number
```

| | **json** | **jsonb** |
| --- | --- | --- |
| 格納 | **入力文字列そのまま**（空白・キーの順・重複キーを保持） | **バイナリに分解**（空白は消え、**重複キーは後の値が残る**） |
| 書き込み | 速い | やや遅い |
| 検索・演算子 | 少ない | **`@>`・`?`・GIN インデックスが使える** |
| 通常は | | **こちらを使う** |

| 演算子 | 内容 |
| --- | --- |
| **`->`** | **JSON オブジェクトのフィールド（結果は json／jsonb 型）** |
| **`->>`** | **フィールドを text として取り出す** |
| `#>`／`#>>` | **パス（`{a,b}`）で取り出す**（json／text） |
| **`@>`** | **左が右を含む**（jsonb） |
| `?` | キーが存在するか |

**列挙型と範囲型**：

```
CREATE TYPE mood AS ENUM ('sad','ok','happy');
SELECT 'ok'::mood, 'ok'::mood < 'happy'::mood, enum_range(NULL::mood);
 ok | t | {sad,ok,happy}                    ← 並びの順で大小比較できる
SELECT 'meh'::mood;
ERROR:  invalid input value for enum mood: "meh"
SELECT int4range(1,10), int4range(1,10) @> 5, '[1,5]'::int4range, upper('[1,5]'::int4range), daterange('2026-01-01','2026-02-01') @> date '2026-01-31';
 [1,10) | t | [1,6) | 6 | t                 ← 整数範囲は «半開区間 [下端, 上端)» に正規化される
```

**型の確認**：

```
SELECT pg_typeof(1), pg_typeof(1.5), pg_typeof(now()), pg_typeof(1::bigint + 1), pg_typeof(1 + 1.5), pg_typeof(current_date), pg_typeof(ARRAY[1]), pg_typeof(true);
 integer | numeric | timestamp with time zone | bigint | numeric | date | integer[] | boolean
```

---

## 2. テーブルの作成と制約

```
CREATE TABLE parent (
    id     int PRIMARY KEY,
    name   text NOT NULL UNIQUE,
    age    int CHECK (age >= 0),
    status text DEFAULT 'new' CONSTRAINT status_ck CHECK (status IN ('new','done'))
);
CREATE TABLE child (cid serial PRIMARY KEY, pid int REFERENCES parent(id) ON DELETE CASCADE, memo text);
```

| 制約 | 内容 | NULL |
| --- | --- | --- |
| **`PRIMARY KEY`** | **一意で NULL 不可**。**表に1つだけ**。**自動的に一意インデックスができる** | 不可 |
| **`UNIQUE`** | **重複不可**（インデックスができる） | **NULL は何個でも入る**（NULL どうしは «等しくない»） |
| **`NOT NULL`** | NULL 不可 | 不可 |
| **`CHECK (条件)`** | **条件が偽になる行を拒否**（**NULL（不明）は拒否されない**） | |
| **`FOREIGN KEY … REFERENCES`** | 参照整合性 | 外部キー列の NULL は許される |
| `DEFAULT 式` | 省略時の値 | |
| `EXCLUDE` | 排他制約（範囲の重なりを禁止など） | |

**実機で違反させたときのメッセージ**：

```
INSERT INTO parent VALUES (1,'a',10),(2,'b',20);
INSERT INTO parent VALUES (3,'a',10);
ERROR:  duplicate key value violates unique constraint "parent_name_key"
DETAIL:  Key (name)=(a) already exists.
INSERT INTO parent VALUES (3,'c',-1);
ERROR:  new row for relation "parent" violates check constraint "parent_age_check"
DETAIL:  Failing row contains (3, c, -1, new).
INSERT INTO parent VALUES (3,'c',1,'bad');
ERROR:  new row for relation "parent" violates check constraint "status_ck"
INSERT INTO parent (id) VALUES (9);
ERROR:  null value in column "name" of relation "parent" violates not-null constraint
INSERT INTO parent VALUES (3,'u1',NULL), (4,'u2',NULL);       ← age が NULL の CHECK は通る
INSERT 0 2
INSERT INTO child (pid) VALUES (99);
ERROR:  insert or update on table "child" violates foreign key constraint "child_pid_fkey"
DETAIL:  Key (pid)=(99) is not present in table "parent".
```

- **制約名は省略すると `表_列_種別`（`parent_name_key`・`parent_age_check`・`child_pid_fkey`・`parent_pkey`）で自動命名**される。`CONSTRAINT 名` で明示できる。

**制約の一覧**（`pg_constraint`）：

```
SELECT conname, contype, pg_get_constraintdef(oid) FROM pg_constraint WHERE conrelid IN ('parent'::regclass,'child'::regclass) ORDER BY conname;
       conname        | contype |                   pg_get_constraintdef
----------------------+---------+-----------------------------------------------------------
 child_cid_not_null   | n       | NOT NULL cid
 child_pid_fkey       | f       | FOREIGN KEY (pid) REFERENCES parent(id) ON DELETE CASCADE
 child_pkey           | p       | PRIMARY KEY (cid)
 parent_age_check     | c       | CHECK ((age >= 0))
 parent_id_not_null   | n       | NOT NULL id
 parent_name_key      | u       | UNIQUE (name)
 parent_name_not_null | n       | NOT NULL name
 parent_pkey          | p       | PRIMARY KEY (id)
 status_ck            | c       | CHECK ((status = ANY (ARRAY['new'::text, 'done'::text])))
```

- `contype`：**`p`＝主キー・`f`＝外部キー・`u`＝一意・`c`＝CHECK・`n`＝NOT NULL・`x`＝排他**。
- 〔版〕**`NOT NULL` が `pg_constraint` に入る（`contype = 'n'`）のは 18 以降**（18 のリリースノート。`NOT NULL` に名前を付けられる）。**17 以前は `pg_attribute.attnotnull` にだけ記録され、`pg_constraint` には出ない**（14.25 の実機で 0 行を確認。15〜17 は未確認）。

### 外部キーの動作（ON DELETE／ON UPDATE）

```
CREATE TABLE child  (cid serial PRIMARY KEY, pid int REFERENCES parent(id) ON DELETE CASCADE, memo text);
CREATE TABLE child2 (cid serial PRIMARY KEY, pid int REFERENCES parent(id) ON DELETE SET NULL ON UPDATE CASCADE);
CREATE TABLE child3 (cid serial PRIMARY KEY, pid int REFERENCES parent(id));
\d parent
Referenced by:
    TABLE "child2" CONSTRAINT "child2_pid_fkey" FOREIGN KEY (pid) REFERENCES parent(id) ON UPDATE CASCADE ON DELETE SET NULL
    TABLE "child3" CONSTRAINT "child3_pid_fkey" FOREIGN KEY (pid) REFERENCES parent(id)
    TABLE "child" CONSTRAINT "child_pid_fkey" FOREIGN KEY (pid) REFERENCES parent(id) ON DELETE CASCADE
```

| アクション | 親の行を削除・更新したとき |
| --- | --- |
| **`NO ACTION`（既定）** | **エラー**（検査はコマンドの最後まで遅らせられる） |
| `RESTRICT` | **エラー**（即座に検査。遅延できない） |
| **`CASCADE`** | **子の行も削除／更新** |
| **`SET NULL`** | 子の外部キー列を **NULL** に |
| `SET DEFAULT` | 子の外部キー列を **DEFAULT** に |

```
INSERT INTO child (pid) VALUES (1),(1),(2);   INSERT INTO child2 (pid) VALUES (1),(2);   INSERT INTO child3 (pid) VALUES (1);
DELETE FROM parent WHERE id = 1;
ERROR:  update or delete on table "parent" violates foreign key constraint "child3_pid_fkey" on table "child3"
DETAIL:  Key (id)=(1) is still referenced from table "child3".        ← child3 が NO ACTION なので全体が失敗（child への CASCADE も取り消し）
UPDATE parent SET id = 20 WHERE id = 2;
ERROR:  update or delete on table "parent" violates foreign key constraint "child_pid_fkey" on table "child"
                                                                      ← child の ON UPDATE は既定（NO ACTION）
```

- **外部キーの参照先は、主キーまたは UNIQUE 制約のある列**でなければならない。
- **子の外部キー列にインデックスは自動では作られない**（親の行の削除・更新が遅い原因になる。**自分で作る**）。

### 一時表・UNLOGGED 表

```
CREATE TEMP TABLE tmp1 (a int);
CREATE UNLOGGED TABLE unl (a int);
SELECT relname, relpersistence, relnamespace::regnamespace FROM pg_class WHERE relname IN ('tmp1','unl') ORDER BY 1;
 tmp1 | t | pg_temp_39
 unl  | u | public
CREATE TEMP TABLE tmp2 (a int) ON COMMIT DROP;     -- コミットで消える
```

| | 内容 |
| --- | --- |
| **`TEMP`（`TEMPORARY`）表** | **セッションの終わりに自動で消える**。他のセッションからは見えない（`pg_temp_N` スキーマ）。**`ON COMMIT DROP`／`DELETE ROWS`／`PRESERVE ROWS`（既定）** |
| **`UNLOGGED` 表** | **WAL に書かない**ので速いが、**クラッシュ後は空になる**。レプリケーションされない |

---

## 3. ALTER TABLE と DROP

```
ALTER TABLE parent ADD COLUMN email text;
ALTER TABLE parent ADD COLUMN flag boolean NOT NULL DEFAULT false;      -- 既存行は既定値で埋まる
ALTER TABLE parent ALTER COLUMN email SET NOT NULL;
ERROR:  column "email" of relation "parent" contains null values        ← 既存の NULL があると失敗
ALTER TABLE parent ALTER COLUMN age TYPE bigint;
ALTER TABLE parent ALTER COLUMN name TYPE int;
ERROR:  column "name" cannot be cast automatically to type integer
HINT:  You might need to specify "USING name::integer".
ALTER TABLE parent ALTER COLUMN name TYPE varchar(30);
ALTER TABLE parent ALTER COLUMN age SET DEFAULT 18;    ALTER TABLE parent ALTER COLUMN age DROP DEFAULT;
ALTER TABLE parent RENAME COLUMN email TO mail;        ALTER TABLE parent ALTER COLUMN mail DROP NOT NULL;
ALTER TABLE parent ADD CONSTRAINT age_max CHECK (age < 150);
ALTER TABLE parent ADD CONSTRAINT age_neg CHECK (age > 0) NOT VALID;      -- 既存行を検査せず、以後の行だけ検査
ALTER TABLE parent VALIDATE CONSTRAINT age_neg;                            -- あとで既存行を検査
ALTER TABLE parent DROP CONSTRAINT age_max;
ALTER TABLE parent DROP COLUMN mail;
ALTER TABLE parent RENAME TO parent2;
```

| 操作 | 構文 |
| --- | --- |
| 列の追加／削除 | `ADD COLUMN`／`DROP COLUMN` |
| 型の変更 | **`ALTER COLUMN … TYPE 型 [USING 式]`**（自動変換できない型には `USING`） |
| 既定値 | `SET DEFAULT`／`DROP DEFAULT` |
| NOT NULL | `SET NOT NULL`／`DROP NOT NULL` |
| 列名・表名の変更 | `RENAME COLUMN a TO b`／`RENAME TO` |
| 制約の追加・削除 | `ADD CONSTRAINT`／`DROP CONSTRAINT`（`NOT VALID` → `VALIDATE CONSTRAINT`） |
| 所有者・スキーマ・表領域 | `OWNER TO`／`SET SCHEMA`／`SET TABLESPACE` |

**依存関係と `DROP`**：

```
ALTER TABLE parent DROP COLUMN id;
ERROR:  cannot drop column id of table parent because other objects depend on it
DETAIL:  constraint child_pid_fkey on table child depends on column id of table parent
...
HINT:  Use DROP ... CASCADE to drop the dependent objects too.
ALTER TABLE parent DROP COLUMN id CASCADE;
NOTICE:  drop cascades to 3 other objects        ← 外部キー制約が消えた（子の表そのものは消えない）
DROP TABLE nosuch;
ERROR:  table "nosuch" does not exist
DROP TABLE IF EXISTS nosuch;
NOTICE:  table "nosuch" does not exist, skipping
```

- **`DROP … RESTRICT`（既定）** は依存するオブジェクトがあれば失敗、**`CASCADE`** は依存するオブジェクト（**外部キー制約・ビューなど。表の行データは対象外**）も一緒に削除する。
- **`DROP TABLE a, b, c`** と複数まとめて削除できる。**`IF EXISTS`** は存在しなくてもエラーにしない。

---

## 4. インデックス

```
CREATE INDEX ix_a ON ix (a);                              -- 通常（btree）
CREATE UNIQUE INDEX ix_b ON ix (b);                       -- 一意
CREATE INDEX ix_ab ON ix (a, b);                          -- 複数列
CREATE INDEX ix_lower ON ix (lower(b));                   -- 式インデックス
CREATE INDEX ix_part ON ix (a) WHERE c = 'even';          -- 部分インデックス
CREATE INDEX ix_hash ON ix USING hash (b);
CREATE INDEX ix_gin ON ix USING gin (d);
CREATE INDEX ix_brin ON ix USING brin (created);
CREATE INDEX ix_cover ON ix (a) INCLUDE (b);              -- 被覆インデックス（INCLUDE）
```

### インデックスの種類

| 種類 | 向いている用途 | 備考 |
| --- | --- | --- |
| **B-tree**（既定） | **`=`・`<`・`>`・`BETWEEN`・`ORDER BY`・前方一致** | 最も一般的。**主キー・UNIQUE は B-tree** |
| **Hash** | **`=` のみ** | 範囲検索・`ORDER BY` は不可。サイズが大きくなる傾向（下の実測） |
| **GIN** | **配列・jsonb・全文検索**（`@>`・`?`・`@@`）— «1つの値に複数の要素» | |
| **GiST** | **範囲型・幾何・全文検索・近傍検索** | |
| **SP-GiST** | 分割できるデータ（電話番号・IP など） | |
| **BRIN** | **物理的な並びと値が相関する巨大な表**（ログ・時系列） | **極めて小さい** |

実機で作った各インデックスのサイズ（20000 行の表）：

```
SELECT indexname, pg_size_pretty(pg_relation_size(indexname::regclass)) FROM pg_indexes WHERE tablename='ix' ORDER BY 1;
  indexname  | pg_size_pretty
-------------+----------------
 ix_a        | 152 kB
 ix_ab       | 632 kB
 ix_b        | 624 kB
 ix_brin     | 24 kB          ← BRIN は桁違いに小さい
 ix_cover    | 632 kB
 ix_gin      | 104 kB
 ix_gin_tags | 56 kB
 ix_hash     | 1040 kB
 ix_lower    | 624 kB
 ix_part     | 88 kB          ← 部分インデックス（条件に合う行だけ）
 ix_pkey     | 456 kB
```

### インデックスが使われる条件（実機の EXPLAIN）

```
EXPLAIN (COSTS off) SELECT * FROM ix WHERE lower(b) = 'name5';
 Bitmap Heap Scan on ix → Bitmap Index Scan on ix_lower          ← 式インデックスは «式がそのまま一致» するとき使われる
EXPLAIN (COSTS off) SELECT * FROM ix WHERE upper(b) = 'NAME5';
 Seq Scan on ix                                                  ← 別の式（upper）では使えない
EXPLAIN (COSTS off) SELECT * FROM ix WHERE a + 1 = 6;
 Seq Scan on ix   Filter: ((a + 1) = 6)                          ← 列に演算をかけると使えない（a = 5 と書く）
EXPLAIN (COSTS off) SELECT * FROM ix WHERE d @> '{"k": 3}';
 Bitmap Heap Scan on ix → Bitmap Index Scan on ix_gin           ← jsonb の @> は GIN
EXPLAIN (COSTS off) SELECT * FROM ix WHERE tags @> ARRAY['t1'];
 Bitmap Index Scan on ix_gin_tags                                ← 配列の @> も GIN
EXPLAIN (COSTS off) SELECT * FROM ix WHERE a = 5 AND c = 'even';
 Bitmap Index Scan on ix_part  Index Cond: (a = 5)               ← 部分インデックス（WHERE の条件が一致）
EXPLAIN (COSTS off) SELECT id FROM ix WHERE id < 10;
 Index Only Scan using ix_pkey on ix                             ← 必要な列がすべてインデックスにある
EXPLAIN (COSTS off) SELECT count(*) FROM ix WHERE created > now() + interval '1 day';
 Bitmap Index Scan on ix_brin
EXPLAIN (COSTS off) SELECT * FROM ix WHERE b > 'name9' ORDER BY b LIMIT 3;
 Limit → Index Scan using ix_b                                   ← ORDER BY もインデックスで済む
```

**`LIKE` の前方一致**（`b LIKE 'name5%'`）：

```
EXPLAIN (COSTS off) SELECT * FROM ix WHERE b LIKE 'name5%';
 Seq Scan on ix  Filter: (b ~~ 'name5%'::text)       ← 通常の B-tree があっても使われない
CREATE INDEX ix_pat ON ix (b text_pattern_ops);
EXPLAIN (COSTS off) SELECT * FROM ix WHERE b LIKE 'name5%';
 Bitmap Index Scan on ix_pat  Index Cond: ((b ~>=~ 'name5'::text) AND (b ~<~ 'name6'::text))
EXPLAIN (COSTS off) SELECT * FROM ix WHERE b LIKE '%me5';
 Seq Scan on ix                                       ← 後方一致・部分一致は B-tree では使えない
```

- **データベースの照合順序が `C` でない（この DB は `C.UTF-8`）と、`LIKE 'xxx%'` に通常の B-tree は使われない**。**`text_pattern_ops`（`varchar_pattern_ops`）の演算子クラスを指定したインデックス**を作る。**`%…` で始まる検索には使えない**（全文検索や `pg_trgm` 拡張が必要）。
- 〔補足：データベースの照合順序が `C` のときは通常の B-tree が前方一致に使えるが、実機では `C` の DB を作って確認していない〕

**複数列インデックス**：**先頭の列（左端）から順に使える**。`(a, b)` は `a` だけの条件と `a, b` の条件に効くが、**`b` だけの条件には効きにくい**（実機でも `b = 'name105'` は別の `ix_b` が使われた）。

### インデックスの管理

```
DROP INDEX ix_a;       DROP INDEX IF EXISTS nosuch_idx;
CREATE INDEX CONCURRENTLY ix_c2 ON ix (c);        -- 書き込みを止めずに作る（時間はかかる）
ALTER INDEX ix_c2 RENAME TO ix_c;
BEGIN; CREATE INDEX ix_t ON ix (id); ROLLBACK;     -- CONCURRENTLY でなければトランザクション内で作れる
CREATE UNIQUE INDEX CONCURRENTLY ix_uc ON ix (c);
ERROR:  could not create unique index "ix_uc"
DETAIL:  Key (c)=(even) is duplicated.
\d ix
    "ix_uc" UNIQUE, btree (c) INVALID                   ← 失敗した CONCURRENTLY は INVALID なインデックスを残す
DROP INDEX ix_uc;
```

- **`CREATE INDEX CONCURRENTLY` は失敗すると `INVALID` なインデックスが残る**（`pg_index.indisvalid = false`）。**`DROP` して作り直す**（または `REINDEX`）。**`CONCURRENTLY` はトランザクションブロックの中では使えない**。
- **インデックスを増やすと `INSERT`／`UPDATE`／`DELETE` が遅くなり、ディスクも食う**。**使われていないものは `pg_stat_user_indexes.idx_scan = 0` で見つける**（07 章）。
- **主キー・UNIQUE 制約には自動で一意インデックスができる**（`parent_pkey`・`parent_name_key`）。**`DROP INDEX` では消せず**（`cannot drop index ix_pkey because constraint ix_pkey on table ix requires it`）、**`ALTER TABLE … DROP CONSTRAINT`** で消す。
- **`INCLUDE (列)`**：**キーではなく «付加列» をインデックスに載せ、`Index Only Scan` を可能にする**（14.25 の実機で `INCLUDE` 付きの作成と `\d` の `Key? no` の表示を確認。追加された版そのものは 〔補足：未確認〕）。

---

## 5. ビューとマテリアライズドビュー

### 通常のビュー（VIEW）

**保存された問い合わせ**。**参照のたびに実行される**（データは持たない）。

```
CREATE VIEW v_east AS SELECT id, amt FROM sales WHERE region = 'east';
SELECT * FROM v_east;
 1 | 100
 3 | 300
\d+ v_east
View definition:
 SELECT id,
    amt
   FROM sales
  WHERE region = 'east'::text;
```

**更新できるビュー**（単純なビューは `INSERT`／`UPDATE`／`DELETE` できる）：

```
INSERT INTO v_east VALUES (4, 50);            -- 通る。ただし region は NULL で入る
SELECT * FROM sales ORDER BY id;
  4 |        |  50                                ← ビューの条件（region = 'east'）を満たさない行ができた
DELETE FROM v_east WHERE id = 4;
DELETE 0                                           ← ビューから見えないので消せない
CREATE VIEW v_east_chk AS SELECT id, region, amt FROM sales WHERE region = 'east' WITH CHECK OPTION;
INSERT INTO v_east_chk VALUES (5, 'west', 10);
ERROR:  new row violates check option for view "v_east_chk"
CREATE VIEW v_agg AS SELECT region, sum(amt) AS total FROM sales GROUP BY region;
INSERT INTO v_agg VALUES ('x', 1);
ERROR:  cannot insert into view "v_agg"
DETAIL:  Views containing GROUP BY are not automatically updatable.
HINT:  To enable inserting into the view, provide an INSTEAD OF INSERT trigger or an unconditional ON INSERT DO INSTEAD rule.
```

- **`WITH CHECK OPTION`** は **ビューの条件に合わない行の挿入・更新を拒否**する。
- **`GROUP BY`・`DISTINCT`・集計・`UNION` などを含むビューは更新できない**（`INSTEAD OF` トリガー〔10 章〕で対応）。

**ビューの変更と依存**：

```
CREATE OR REPLACE VIEW v_east AS SELECT id, amt, region FROM sales WHERE region = 'east';   -- 列を後ろに足すのは可
CREATE OR REPLACE VIEW v_east AS SELECT id FROM sales WHERE region = 'east';
ERROR:  cannot drop columns from view                                                         ← 列を減らすのは不可（DROP して作り直す）
ALTER TABLE sales DROP COLUMN amt;
ERROR:  cannot drop column amt of table sales because other objects depend on it
DETAIL:  view v_east depends on column amt of table sales ...
SELECT definition FROM pg_views WHERE viewname='v_east';
```

### マテリアライズドビュー

**問い合わせの結果を実際に保存する**ビュー。**更新は `REFRESH` で手動**。

```
CREATE MATERIALIZED VIEW mv_sales AS SELECT region, sum(amt) AS total FROM sales GROUP BY region;
INSERT INTO sales VALUES (6,'west',1000);
SELECT * FROM mv_sales ORDER BY 1;
 east | 411 / west | 200 / (NULL) | 50          ← 元の表を変えても古いまま
REFRESH MATERIALIZED VIEW mv_sales;
SELECT * FROM mv_sales ORDER BY 1;
 east | 411 / west | 1200 / (NULL) | 50          ← 更新された
CREATE UNIQUE INDEX mv_sales_region ON mv_sales (region);
REFRESH MATERIALIZED VIEW CONCURRENTLY mv_sales;     -- 参照を止めずに更新（一意インデックスが必要）
CREATE MATERIALIZED VIEW mv_nodata AS SELECT 1 AS x WITH NO DATA;
SELECT * FROM mv_nodata;
ERROR:  materialized view "mv_nodata" has not been populated
HINT:  Use the REFRESH MATERIALIZED VIEW command.
INSERT INTO mv_sales VALUES ('z', 1);
ERROR:  cannot change materialized view "mv_sales"
\dm                                                    -- マテリアライズドビューの一覧
SELECT matviewname, ispopulated FROM pg_matviews ORDER BY 1;
```

| | **VIEW** | **MATERIALIZED VIEW** |
| --- | --- | --- |
| データ | **持たない**（参照時に実行） | **持つ**（結果を保存） |
| 最新性 | **常に最新** | **`REFRESH` するまで古い** |
| 速さ | 元の問い合わせと同じ | 速い（保存した結果を読む） |
| インデックス | 作れない | **作れる** |
| 更新（`INSERT` 等） | 単純なら可 | **不可** |
| 更新手段 | | `REFRESH MATERIALIZED VIEW [CONCURRENTLY]` |

- **`REFRESH … CONCURRENTLY` には一意インデックスが必要**。**`WITH NO DATA`** で作ると、`REFRESH` するまで参照できない。

---

## 6. シーケンス・識別列・生成列

### シーケンス

```
CREATE SEQUENCE s1;
SELECT nextval('s1'), nextval('s1'), currval('s1'), lastval();
 1 | 2 | 2 | 2
SELECT setval('s1', 100), nextval('s1');                  → 100 | 101      ← setval の値の «次» が出る
SELECT setval('s1', 200, false), nextval('s1');           → 200 | 200      ← 第3引数 false で、その値そのものが次に出る
CREATE SEQUENCE s2 START 10 INCREMENT 5 MINVALUE 10 MAXVALUE 22 CYCLE;
SELECT nextval('s2') FROM generate_series(1,6);           → 10, 15, 20, 10, 15, 20     ← 25 は上限超過なので最小値へ戻る
CREATE SEQUENCE s3 MAXVALUE 2;
SELECT nextval('s3'), nextval('s3'), nextval('s3');
ERROR:  nextval: reached maximum value of sequence "s3" (2)       ← CYCLE がなければ上限でエラー
ALTER SEQUENCE s1 RESTART WITH 1;
ALTER SEQUENCE s1 INCREMENT BY -1 MINVALUE -10 MAXVALUE 1;        -- 降順の連番
SELECT nextval('s1');  → 0
\d s2
  Type  | Start | Minimum | Maximum | Increment | Cycles? | Cache
 bigint |    10 |      10 |      22 |         5 | yes     |     1
SELECT * FROM s2;      -- シーケンス自体の状態
 last_value | log_cnt | is_called
         20 |       0 | t
```

| 関数 | 内容 |
| --- | --- |
| **`nextval('s')`** | 次の値を取り出す |
| **`currval('s')`** | **このセッションで最後に `nextval` した値**（他のセッションの影響を受けない。一度も `nextval` していないとエラー） |
| `lastval()` | このセッションで最後に `nextval` した値（どのシーケンスでも） |
| **`setval('s', 値 [, is_called])`** | 値を設定する |
| `pg_get_serial_sequence('表','列')` | 列に結びついたシーケンス名 |

- **`nextval` はトランザクションのロールバックでも戻らない**（欠番になる）：

```
CREATE SEQUENCE s4;
BEGIN; SELECT nextval('s4'); ROLLBACK;      → 1
SELECT nextval('s4');                       → 2
```

- シーケンスの定義は `pg_sequences` ビューまたは `\d シーケンス名`。**既定のデータ型は `bigint`**、`CACHE` は既定 1。

### serial と識別列（IDENTITY）

```
CREATE TABLE ser (id serial, bid bigserial, sid smallserial);
\d ser
 id  | integer  | not null | nextval('ser_id_seq'::regclass)
 bid | bigint   | not null | nextval('ser_bid_seq'::regclass)
 sid | smallint | not null | nextval('ser_sid_seq'::regclass)
CREATE TABLE idt (id int GENERATED ALWAYS AS IDENTITY, id2 int GENERATED BY DEFAULT AS IDENTITY (START WITH 100 INCREMENT BY 10), v text);
INSERT INTO idt (v) VALUES ('a'),('b') RETURNING *;
 1 | 100 | a
 2 | 110 | b
INSERT INTO idt (id, v) VALUES (5, 'c');
ERROR:  cannot insert a non-DEFAULT value into column "id"
DETAIL:  Column "id" is an identity column defined as GENERATED ALWAYS.
HINT:  Use OVERRIDING SYSTEM VALUE to override.
INSERT INTO idt (id, v) OVERRIDING SYSTEM VALUE VALUES (5, 'c');       -- 通る
INSERT INTO idt (id2, v) VALUES (1, 'd');                               -- BY DEFAULT は直接指定できる
\d idt
 id  | integer | not null | generated always as identity
 id2 | integer | not null | generated by default as identity
```

| | **serial** | **識別列（IDENTITY）** |
| --- | --- | --- |
| 実体 | `integer` ＋ シーケンス ＋ `DEFAULT nextval(…)` ＋ `NOT NULL` | 標準 SQL の構文（10 で追加） |
| 値の手動指定 | **できる** | **`ALWAYS` はエラー（`OVERRIDING SYSTEM VALUE` で上書き）**、`BY DEFAULT` は指定できる |
| 表を削除したとき | **所有しているシーケンスも消える**（`DROP TABLE ser` の後に `ser%` のシーケンスは 0 件） | 同様 |
| `TRUNCATE … RESTART IDENTITY` | 効く（同じ表のシーケンスなら） | 効く |

- 〔版〕**識別列は 10 で追加**（10 のリリースノート：identity columns）。

### 生成列（GENERATED … AS (式)）

```
CREATE TABLE gen (w numeric, h numeric, area numeric GENERATED ALWAYS AS (w * h) STORED);
INSERT INTO gen (w, h) VALUES (2, 3);
INSERT INTO gen (w, h, area) VALUES (2, 3, 1);
ERROR:  cannot insert a non-DEFAULT value into column "area"
DETAIL:  Column "area" is a generated column.
UPDATE gen SET w = 10;
SELECT * FROM gen;
 10 | 3 | 30                                       ← 他の列の更新に追従する
CREATE TABLE gen2 (w int, h int, a int GENERATED ALWAYS AS (w*h));          -- STORED を省略
SELECT attname, attgenerated FROM pg_attribute WHERE attrelid='gen2'::regclass AND attnum>0;
 w | (空) / h | (空) / a | v                       ← v = virtual（保存されない。参照時に計算）
```

- **生成列は直接書き込めない**。**`STORED`**＝計算結果を保存、**`VIRTUAL`**＝参照時に計算。
- 〔版〕**生成列は 12 で追加**（12 のリリースノート：stored generated columns、つまり `STORED` のみ）。**18 で `VIRTUAL` が追加され、`STORED` を省くと `VIRTUAL` になった**（18 のリリースノート：«virtual generated columns ... now the default»）。**17 以前では `STORED` が必須**。（14.25 の実機で `STORED` 無しは構文エラー、`STORED` 付きは成功。15〜17 は未確認）

---

## 7. パーティションと継承

### 宣言的パーティション

**大きな表を、キーの値で複数の «パーティション» に分割する**。親表が «入口» で、**行は自動的に該当するパーティションに入る**。

| 方式 | 指定 |
| --- | --- |
| **範囲（RANGE）** | `FOR VALUES FROM (下端) TO (上端)`（**下端を含み上端を含まない**） |
| **リスト（LIST）** | `FOR VALUES IN ('east','north')` |
| **ハッシュ（HASH）** | `FOR VALUES WITH (MODULUS 2, REMAINDER 0)` |
| **DEFAULT パーティション** | どれにも当てはまらない行を受ける（`PARTITION OF … DEFAULT`） |

```
CREATE TABLE meas (id int, logdate date NOT NULL, val int) PARTITION BY RANGE (logdate);
CREATE TABLE meas_2026q1 PARTITION OF meas FOR VALUES FROM ('2026-01-01') TO ('2026-04-01');
CREATE TABLE meas_2026q2 PARTITION OF meas FOR VALUES FROM ('2026-04-01') TO ('2026-07-01');
CREATE TABLE meas_def PARTITION OF meas DEFAULT;
INSERT INTO meas VALUES (1,'2026-02-01',10),(2,'2026-05-01',20),(3,'2027-01-01',30);
SELECT tableoid::regclass, * FROM meas ORDER BY id;
  tableoid   | id |  logdate   | val
-------------+----+------------+-----
 meas_2026q1 |  1 | 2026-02-01 |  10
 meas_2026q2 |  2 | 2026-05-01 |  20
 meas_def    |  3 | 2027-01-01 |  30
\d+ meas
Partitioned table "public.meas"
Partition key: RANGE (logdate)
Partitions:
    meas_2026q1 FOR VALUES FROM ('2026-01-01') TO ('2026-04-01')
    meas_2026q2 FOR VALUES FROM ('2026-04-01') TO ('2026-07-01')
    meas_def DEFAULT
```

- **`tableoid::regclass`** で、**行がどのパーティションに入っているか**を確認できる。

**パーティションの除外（プルーニング）**：

```
EXPLAIN (COSTS off) SELECT * FROM meas WHERE logdate = '2026-05-10';
 Seq Scan on meas_2026q2 meas              ← 該当パーティションだけ読む
EXPLAIN (COSTS off) SELECT * FROM meas;
 Append → Seq Scan on meas_2026q1 / meas_2026q2 / meas_def
```

**付け外し（ATTACH／DETACH）と制約**：

```
CREATE TABLE meas_2026q3 (LIKE meas INCLUDING DEFAULTS);
ALTER TABLE meas ATTACH PARTITION meas_2026q3 FOR VALUES FROM ('2026-07-01') TO ('2026-10-01');
ALTER TABLE meas DETACH PARTITION meas_2026q1;                 -- 切り離すと単独の表になる（データは残る）
SELECT count(*) FROM meas;           → 2
SELECT count(*) FROM meas_2026q1;    → 1
CREATE TABLE meas_bad PARTITION OF meas FOR VALUES FROM ('2026-05-01') TO ('2026-06-01');
ERROR:  partition "meas_bad" would overlap partition "meas_2026q2"
INSERT INTO lp VALUES (3,'south');                   -- lp は LIST 分割で south の受け皿なし
ERROR:  no partition of relation "lp" found for row
DETAIL:  Partition key of the failing row contains (region) = (south).
INSERT INTO meas VALUES (4, NULL, 1);
ERROR:  null value in column "logdate" of relation "meas_def" violates not-null constraint
CREATE TABLE pk_part (id int PRIMARY KEY, d date) PARTITION BY RANGE (d);
ERROR:  PRIMARY KEY constraint on partitioned table must include all partitioning columns
DETAIL:  PRIMARY KEY constraint on table "pk_part" lacks column "d" which is part of the partition key.
CREATE TABLE pk_part2 (id int, d date, PRIMARY KEY (id, d)) PARTITION BY RANGE (d);   -- キーを含めれば OK
UPDATE meas SET logdate = '2026-08-01' WHERE id = 2;        -- パーティションをまたぐ更新（行が移動する）
SELECT tableoid::regclass, id FROM meas ORDER BY id;
 meas_2026q3 | 2
 meas_def    | 3
DROP TABLE meas_2026q2;                                     -- パーティションの削除（その範囲のデータごと）
```

- **範囲パーティションが重なると作れない**。**行に合うパーティションがない（DEFAULT もない）と挿入エラー**。
- **主キー・一意制約は、パーティションキーの列を含む必要がある**。
- **`DETACH PARTITION`** は古いデータの切り離し、**`ATTACH PARTITION`** は既存の表の取り込みに使う（**`DROP TABLE パーティション`** で一気に消せる。`DELETE` より速い）。
- 〔版〕**宣言的パーティションは 10 で追加**（10 のリリースノート）、**11 でハッシュ分割が追加**（11 のリリースノート）など版ごとに拡張された。**14 の `DETACH PARTITION … CONCURRENTLY`**（14.25 の実機で成功）。

### 継承（INHERITS）

```
CREATE TABLE inh_p (id int, n text);
CREATE TABLE inh_c (extra int) INHERITS (inh_p);
INSERT INTO inh_p VALUES (1,'p');   INSERT INTO inh_c VALUES (2,'c',9);
SELECT tableoid::regclass, * FROM inh_p ORDER BY id;
 inh_p | 1 | p
 inh_c | 2 | c                    ← 親の問い合わせに子の行も含まれる
SELECT * FROM ONLY inh_p;         → 1 | p     ← ONLY で親だけ
UPDATE inh_p SET n = n || '!';    → UPDATE 2  （子の行も更新される）
```

- **子表は親の列をすべて持ち、親への `SELECT`／`UPDATE`／`DELETE` は子にも及ぶ**。**`ONLY` で親だけ**。**親の制約（主キー・外部キー）は子に引き継がれない**。**宣言的パーティションが普及し、継承はあまり使われない**。

---

## 8. 表領域・TOAST

### 表領域（TABLESPACE）

**データファイルを置くディレクトリを、データベース管理者が追加できる**仕組み（別のディスクに置くなど）。

```
CREATE TABLESPACE ts_a LOCATION '/tmp/ts_a';          -- ディレクトリは空で、postgres ユーザー所有
\db
        List of tablespaces
    Name    |  Owner   | Location
------------+----------+-----------
 pg_default | postgres |
 pg_global  | postgres |
 ts_a       | postgres | /tmp/ts_a
CREATE TABLE in_ts (a int) TABLESPACE ts_a;
CREATE INDEX in_ts_idx ON in_ts (a) TABLESPACE pg_default;
SELECT relname, reltablespace, pg_relation_filepath(oid) FROM pg_class WHERE relname IN ('in_ts','in_ts_idx');
  relname  | reltablespace |            pg_relation_filepath
-----------+---------------+---------------------------------------------
 in_ts     |         17363 | pg_tblspc/17363/PG_19_202610061/17069/17364
 in_ts_idx |             0 | base/17069/17367
SET default_tablespace = ts_a;      CREATE TABLE in_ts2 (a int);         -- 既定の表領域を切り替える
ALTER TABLE in_ts SET TABLESPACE pg_default;                              -- 表の移動（ファイルをコピーする。排他ロック）
DROP TABLESPACE ts_a;
ERROR:  tablespace "ts_a" is not empty                                    ← 中身があると削除できない
CREATE TABLESPACE ts_rel LOCATION 'relative/path';
ERROR:  tablespace location must be an absolute path
CREATE DATABASE tsdb TABLESPACE ts_b;                                     -- データベースの既定の表領域
```

- **`pg_default`**＝既定（`$PGDATA/base`）、**`pg_global`**＝共有システムカタログ（`$PGDATA/global`）。
- **`pg_tblspc/表領域OID`** がシンボリックリンクで場所を指す。**配下のディレクトリ名 `PG_19_202610061` は、メジャーバージョンとカタログバージョンから決まる**（版が違えば別名）。
- **表領域の作成はスーパーユーザーだけ**（実機：一般ユーザーは `permission denied to create tablespace "ts_x"` / `Must be superuser to create a tablespace.`）。**場所は絶対パス**。
- 表領域のバックアップは、ベースバックアップで `-T` や `tablespace_map` を使う（05 章）。

### TOAST

**大きな値（約 2KB 超）を、別の «TOAST テーブル» に分けて（圧縮して）格納する**仕組み。**ユーザーは意識しなくてよい**。

```
CREATE TABLE tt (id int, big text);
INSERT INTO tt VALUES (1, repeat('abcdefghij', 1000)), (2, 'small');
SELECT id, pg_column_size(big), length(big), pg_column_compression(big) FROM tt ORDER BY 1;
 id | pg_column_size | length | pg_column_compression
----+----------------+--------+-----------------------
  1 |             67 |  10000 | lz4                    ← 1万文字が 67 バイトに圧縮された
  2 |              6 |      5 |
SELECT reltoastrelid::regclass FROM pg_class WHERE relname='tt';
 pg_toast.pg_toast_17377
SELECT attname, attstorage FROM pg_attribute WHERE attrelid='tt'::regclass AND attnum>0;
 id  | p
 big | x
ALTER TABLE tt ALTER COLUMN big SET STORAGE EXTERNAL;      → e
```

| `attstorage` | 意味 |
| --- | --- |
| **`p`（PLAIN）** | 圧縮も外部格納もしない（`int` など） |
| **`x`（EXTENDED）** | **圧縮して、必要なら外部格納**（`text` の既定） |
| **`e`（EXTERNAL）** | 外部格納のみ（圧縮しない。部分取り出しが速い） |
| `m`（MAIN） | 圧縮優先（外部格納は最後の手段） |

- 〔版〕**TOAST の圧縮方式の選択肢（`pglz`／`lz4`）は 14 で追加**。**既定は 18 まで `pglz`、19 で `lz4`**（19 のリリースノート）。実機 19.0 は `default_toast_compression = lz4`（上の `lz4`）。14.25 の実機は `pglz`（`pg_column_compression` も `pglz`）。

---

## 9. ドメイン・コメント

```
CREATE DOMAIN posint AS int CHECK (VALUE > 0);
CREATE TABLE dm (n posint);
INSERT INTO dm VALUES (1);
INSERT INTO dm VALUES (-1);
ERROR:  value for domain posint violates check constraint "posint_check"
COMMENT ON TABLE dm IS '正の整数';
COMMENT ON COLUMN dm.n IS '値';
\d+ dm
 n      | posint |           |          |         | plain   |             |              | 値
SELECT obj_description('dm'::regclass), col_description('dm'::regclass, 1);
 正の整数 | 値
```

- **ドメイン**＝**制約つきの型**（基底の型＋ `CHECK`・`NOT NULL`・`DEFAULT`）。**複数の表で同じ制約を再利用**できる。
- **`COMMENT ON オブジェクト IS '説明'`** はカタログに説明を保存し、**`\d+` で表示**される。**`COMMENT ON … IS NULL`** で消す。

---

## 旧版との違い（PostgreSQL 14 実機）

```
CREATE TABLE gen2 (w int, h int, a int GENERATED ALWAYS AS (w*h));
ERROR:  syntax error at or near ")"                        ← STORED が必須（仮想生成列は 18 で追加）
CREATE TABLE gen3 (w int, h int, a int GENERATED ALWAYS AS (w*h) STORED);   → 成功。INSERT (2,3) → a = 6
CREATE TABLE ntn (id int NOT NULL, x text);
SELECT conname, contype FROM pg_constraint WHERE conrelid='ntn'::regclass;  → 0 行
SELECT attname, attnotnull FROM pg_attribute WHERE attrelid='ntn'::regclass AND attnum>0;
 id | t / x | f                                             ← NOT NULL は pg_attribute にだけある
INSERT INTO ntn VALUES (NULL, 'a');
ERROR:  null value in column "id" of relation "ntn" violates not-null constraint
SHOW default_toast_compression;   → pglz
SELECT pg_column_size(big), pg_column_compression(big) FROM tt;     -- repeat('abcdefghij', 1000)
 135 | pglz
CREATE TABLE tt2 (id int, big text COMPRESSION lz4);                -- この Docker イメージは lz4 付き
 67 | lz4
ALTER TABLE meas DETACH PARTITION meas_a CONCURRENTLY;   → 成功（14 で追加）
SELECT pg_relation_filepath('in_ts');                    -- 表領域 ts14 の表
 pg_tblspc/16442/PG_14_202107181/16396/16443            ← PG_<メジャー>_<カタログ版>
```

- 〔版〕**14 の生成列は `STORED` のみ**（12 で追加。18 で仮想が既定）。
- 〔版〕**`NOT NULL` が `pg_constraint` に行を持つのは 18 から**（14 では 0 行）。`information_schema` や `pg_attribute.attnotnull` を見る。
- 〔版〕**`default_toast_compression` は 14 で追加、既定は `pglz`**。本書の実機 19.0 の既定は `lz4`（19 のリリースノート）。**`COMPRESSION` 列オプションは 14 から**。
- **`DETACH PARTITION … CONCURRENTLY` は 14 で追加**。識別列・宣言的パーティション・表領域のパス表記は 14 でも同じ。

---

## 10. 判断の型

| 問われ方 | まず疑う答え |
| --- | --- |
| 金額・誤差を許さない小数 | **`numeric`**（`float` は誤差が出る） |
| 固定長・空白埋め／最大長つき／長さ制限なし | **`char(n)`**／**`varchar(n)`**／**`text`** |
| 時点を正しく扱う（タイムゾーン） | **`timestamptz`** |
| JSON を検索・インデックス | **`jsonb`**（`@>`・GIN） |
| JSON からテキストで取り出す演算子 | **`->>`**（`->` は JSON のまま） |
| 配列の添字の開始 | **1** |
| 外部キーで親を消すと子も消える | **`ON DELETE CASCADE`** |
| 一意で NULL を許さない／NULL を許す | **`PRIMARY KEY`**／**`UNIQUE`** |
| CHECK で NULL | **拒否されない**（不明は偽ではない） |
| 参照先の条件に合わない行を挿入できないビュー | **`WITH CHECK OPTION`** |
| 結果を保存する・手動更新 | **マテリアライズドビュー**（`REFRESH`） |
| 範囲検索・並び替えに効く | **B-tree**（等価だけなら Hash も可） |
| jsonb・配列の検索 | **GIN** |
| 巨大な時系列の表を小さく索引 | **BRIN** |
| `LIKE 'abc%'` に索引を効かせる（`C` 以外の照合） | **`text_pattern_ops`** |
| 書き込みを止めずに索引を作る | **`CREATE INDEX CONCURRENTLY`**（失敗すると INVALID が残る） |
| 採番がロールバックされても戻らない | **シーケンス**（欠番） |
| 既存の列値を直接書けない自動採番 | **`GENERATED ALWAYS AS IDENTITY`** |
| パーティションの追加・切り離し | **`ATTACH`／`DETACH PARTITION`** |
| 表のデータファイルを別のディスクへ | **表領域**（`CREATE TABLESPACE`、スーパーユーザー） |
| 大きな列値の別格納 | **TOAST** |

---

## 事実と出典

| 事実 | 出典 |
| --- | --- |
| データ型の一覧と数値・文字・日時型 | <https://www.postgresql.org/docs/19/datatype.html> ・ <https://www.postgresql.org/docs/19/datatype-numeric.html> ・ <https://www.postgresql.org/docs/19/datatype-character.html> ・ <https://www.postgresql.org/docs/19/datatype-datetime.html> |
| 配列・JSON・列挙型・範囲型 | <https://www.postgresql.org/docs/19/arrays.html> ・ <https://www.postgresql.org/docs/19/datatype-json.html> ・ <https://www.postgresql.org/docs/19/datatype-enum.html> ・ <https://www.postgresql.org/docs/19/rangetypes.html> |
| 制約（PK・UNIQUE・CHECK・NOT NULL・外部キーの動作） | <https://www.postgresql.org/docs/19/ddl-constraints.html> |
| `CREATE TABLE`・`ALTER TABLE`・`DROP` と依存関係 | <https://www.postgresql.org/docs/19/sql-createtable.html> ・ <https://www.postgresql.org/docs/19/sql-altertable.html> ・ <https://www.postgresql.org/docs/19/ddl-depend.html> |
| 18 で NOT NULL を `pg_constraint` に格納・仮想生成列 | <https://www.postgresql.org/docs/18/release-18.html> |
| インデックスの種類・式・部分・複数列・演算子クラス | <https://www.postgresql.org/docs/19/indexes.html> ・ <https://www.postgresql.org/docs/19/indexes-opclass.html> ・ <https://www.postgresql.org/docs/19/sql-createindex.html> |
| ビュー・マテリアライズドビュー | <https://www.postgresql.org/docs/19/sql-createview.html> ・ <https://www.postgresql.org/docs/19/sql-creatematerializedview.html> ・ <https://www.postgresql.org/docs/19/sql-refreshmaterializedview.html> |
| シーケンス・識別列・生成列 | <https://www.postgresql.org/docs/19/sql-createsequence.html> ・ <https://www.postgresql.org/docs/19/functions-sequence.html> ・ <https://www.postgresql.org/docs/19/ddl-generated-columns.html> |
| パーティションと継承 | <https://www.postgresql.org/docs/19/ddl-partitioning.html> ・ <https://www.postgresql.org/docs/19/ddl-inherit.html> |
| 表領域 | <https://www.postgresql.org/docs/19/manage-ag-tablespaces.html> ・ <https://www.postgresql.org/docs/19/sql-createtablespace.html> |
| TOAST と 19 の圧縮方式の既定 | <https://www.postgresql.org/docs/19/storage-toast.html> ・ <https://www.postgresql.org/docs/19/release-19.html> |
| ドメイン・`COMMENT` | <https://www.postgresql.org/docs/19/sql-createdomain.html> ・ <https://www.postgresql.org/docs/19/sql-comment.html> |
| 実機の出力 | PostgreSQL 19.0（公式 Docker イメージ）。旧版の差は PostgreSQL 14 で実行 |
