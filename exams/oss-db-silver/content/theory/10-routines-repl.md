---
title: 関数・手続き・レプリケーション（CREATE FUNCTION・PL/pgSQL・CALL・トリガー・ストリーミングレプリケーション・論理レプリケーション）
order: 10
field: 関数・手続き・レプリケーション
desc: SQL関数とPL/pgSQL・ストアドプロシージャ（CALL）・トリガー（BEFORE/AFTER・行/文・INSTEAD OF）・SECURITY DEFINER・DOブロック・ストリーミングレプリケーション（pg_basebackup -R・standby.signal・同期/非同期・スロット・昇格）・論理レプリケーション（PUBLICATION/SUBSCRIPTION）
---

# 関数・手続き・レプリケーション（CREATE FUNCTION・PL/pgSQL・CALL・トリガー・ストリーミングレプリケーション・論理レプリケーション）

試験範囲 **S3.1「SQL コマンド」の一部（関数・手続き・トリガー）** と **S2.4 付近のレプリケーションの概要**（S3.1 のうち 6% をこの章に割り当て。レプリケーションは範囲内の知識項目の数が少ないので、基本の仕組みと用語に絞る）。**関数とプロシージャの違い（`SELECT` と `CALL`）**、**トリガーの種類**、**レプリケーションの方式と用語**がよく問われる。

| 試験範囲の項目（番号と用語だけ） | この章の節 |
| --- | --- |
| ユーザー定義関数（SQL・PL/pgSQL） | 1・2 |
| ストアドプロシージャ（`CALL`） | 3 |
| トリガー | 4 |
| `DO` ブロック・`SECURITY DEFINER` | 5 |
| ストリーミングレプリケーション | 6 |
| 論理レプリケーション | 7 |

実機は PostgreSQL 19.0（`/tmp` 上にプライマリ・スタンバイ・サブスクライバの3クラスタを順に動かした）。

---

## 1. SQL 関数

```
CREATE FUNCTION add_tax(price numeric, rate numeric DEFAULT 0.1) RETURNS numeric LANGUAGE sql IMMUTABLE AS $$ SELECT price * (1 + rate) $$;
SELECT add_tax(100), add_tax(100, 0.08), add_tax(rate => 0.5, price => 10);
 add_tax | add_tax | add_tax
---------+---------+---------
   110.0 |  108.00 |    15.0
```

- **本体は文字列**（`AS '…'` または **ドル引用符 `$$ … $$`**）。**ドル引用符を使うと、本体の中の `'` をエスケープしなくてよい**。本体にもドル引用符を使うなら **タグを変える**（`$body$ … $body$`）。
- **引数に `DEFAULT`**、**名前つきの引数（`rate => 0.5`）** が使える。
- **`SQL` 関数の本体は SQL 文。最後の `SELECT` の結果が戻り値**。**引数は名前（`price`）か `$1`** で参照。

**戻り値の形**：

```
CREATE FUNCTION get_bal(p_id int) RETURNS int LANGUAGE sql STABLE AS 'SELECT bal FROM acct WHERE id = p_id';
SELECT get_bal(1), get_bal(9);
 100 | (NULL)                                   ← 行がなければ NULL
CREATE FUNCTION big_accts(min_bal int) RETURNS SETOF acct LANGUAGE sql AS $body$ SELECT * FROM acct WHERE bal >= min_bal ORDER BY id $body$;
SELECT * FROM big_accts(60);                    ← 複数行を返す関数は FROM に書ける
 1 | 100
CREATE FUNCTION two_cols(OUT a int, OUT b text) LANGUAGE sql AS $$ SELECT 1, 'x' $$;
SELECT * FROM two_cols();
 1 | x
CREATE FUNCTION tbl_fn(n int) RETURNS TABLE (i int, sq int) LANGUAGE sql AS $$ SELECT g, g*g FROM generate_series(1, n) g $$;
SELECT * FROM tbl_fn(3);
 1 | 1 / 2 | 4 / 3 | 9
```

| 戻り値の書き方 | 内容 |
| --- | --- |
| `RETURNS 型` | 1つの値 |
| **`RETURNS SETOF 型`** | **複数行**（`SELECT * FROM f()`） |
| **`RETURNS TABLE (列 型, …)`** | 複数行・複数列 |
| `OUT`／`INOUT` 引数 | 引数で戻り値の列を宣言 |
| `RETURNS void` | 戻り値なし |
| `RETURNS trigger` | トリガー関数（4 節） |

### 揮発性（VOLATILITY）

| 区分 | 意味 | 例 |
| --- | --- | --- |
| **`IMMUTABLE`** | **同じ引数なら常に同じ結果**（DB を参照しない）。**式インデックスに使える** | `add_tax` |
| **`STABLE`** | **1つの文の中では同じ引数で同じ結果**（DB は読むが変更しない） | `get_bal` |
| **`VOLATILE`**（**既定**） | **呼ぶたびに結果が変わりうる**・副作用がある | `random()`・更新を行う関数 |

```
SELECT proname, prokind, provolatile, prosecdef, pronargs FROM pg_proc WHERE proname IN ('add_tax','get_bal','transfer_fn') ORDER BY 1;
   proname   | prokind | provolatile | prosecdef | pronargs
-------------+---------+-------------+-----------+----------
 add_tax     | f       | i           | f         |        2
 get_bal     | f       | s           | f         |        1
 transfer_fn | f       | v           | f         |        3
```

- **`provolatile`**：`i`＝IMMUTABLE・`s`＝STABLE・`v`＝VOLATILE。**`prokind`**：`f`＝関数・`p`＝プロシージャ・`a`＝集約・`w`＝ウィンドウ関数。
- **区分を軽く宣言すると最適化できるが、嘘を書くと誤った結果になる**（IMMUTABLE と書いて DB を読むなど）。

### 関数の管理

```
\df add_tax
 Schema |  Name   | Result data type |           Argument data types           | Type
--------+---------+------------------+-----------------------------------------+------
 public | add_tax | numeric          | price numeric, rate numeric DEFAULT 0.1 | func
SELECT pg_get_functiondef('add_tax'::regproc);              -- 関数の定義全体（CREATE OR REPLACE FUNCTION …）
CREATE FUNCTION add_tax(price numeric) RETURNS numeric LANGUAGE sql AS 'select price';     -- 引数が違えば «別の関数»（オーバーロード）
SELECT add_tax(1);
ERROR:  function add_tax(integer) is not unique
CREATE OR REPLACE FUNCTION add_tax(price numeric, rate numeric DEFAULT 0.1) RETURNS int LANGUAGE sql AS 'select 1';
ERROR:  cannot change return type of existing function
HINT:  Use DROP FUNCTION add_tax(numeric,numeric) first.
DROP FUNCTION add_tax(numeric);           -- 引数の型で関数を特定する
DROP FUNCTION add_tax;                    -- 同名の関数が1つだけなら引数を省略できる
```

- **関数は «名前＋引数の型» で識別される**（同名で引数が違えば別の関数＝**オーバーロード**。呼び方があいまいだと `is not unique` エラー）。
- **`CREATE OR REPLACE FUNCTION`** は中身を差し替える。**戻り値の型や引数は変えられない**（`DROP` して作り直す）。
- 呼び出せる条件：**`EXECUTE` 権限**（**既定で PUBLIC に付与**。06 章）。

---

## 2. PL/pgSQL

**SQL に手続き型の制御（変数・条件分岐・ループ・例外処理）を加えた言語**。**既定で使える**（`pg_language` に `plpgsql`）。

```
SELECT lanname FROM pg_language ORDER BY 1;
 c / internal / plpgsql / sql
```

**構造**：

```
CREATE FUNCTION transfer_fn(p_from int, p_to int, p_amt int) RETURNS text LANGUAGE plpgsql AS $body$
DECLARE
  v_bal int;
BEGIN
  SELECT bal INTO v_bal FROM acct WHERE id = p_from FOR UPDATE;
  IF NOT FOUND THEN
    RAISE EXCEPTION 'no such account: %', p_from USING ERRCODE = 'P0002';
  ELSIF v_bal < p_amt THEN
    RAISE NOTICE 'insufficient: % < %', v_bal, p_amt;
    RETURN 'NG';
  END IF;
  UPDATE acct SET bal = bal - p_amt WHERE id = p_from;
  UPDATE acct SET bal = bal + p_amt WHERE id = p_to;
  RETURN 'OK';
EXCEPTION
  WHEN check_violation THEN
    RETURN 'CHECK';
END;
$body$;
SELECT transfer_fn(1, 2, 30), transfer_fn(1, 2, 500);
NOTICE:  insufficient: 70 < 500
 OK | NG
SELECT transfer_fn(9, 2, 1);
ERROR:  no such account: 9
CONTEXT:  PL/pgSQL function transfer_fn(integer,integer,integer) line 7 at RAISE
```

| 要素 | 内容 |
| --- | --- |
| **`DECLARE`** | 変数の宣言（`s int := 0;`）。ブロックの先頭 |
| **`BEGIN … END`** | 本体。**この `BEGIN` はトランザクションの `BEGIN` とは別物** |
| `SELECT … INTO 変数` | **問い合わせ結果を変数へ**（`FOUND` が真偽を示す） |
| `PERFORM 式` | **結果を捨てて実行**（PL/pgSQL では結果を使わない `SELECT` は `PERFORM`） |
| `IF … THEN … ELSIF … ELSE … END IF` | 条件分岐（**`ELSIF`**。`ELSEIF` でも可） |
| `CASE`・`LOOP`・`WHILE`・`FOR` | 繰り返し |
| `RETURN 値`／`RETURN NEXT`／`RETURN QUERY` | 戻り値（`SETOF` では `RETURN NEXT`／`RETURN QUERY`） |
| **`RAISE 水準 '書式 %', 値`** | メッセージ：`DEBUG`・`LOG`・`INFO`・`NOTICE`・`WARNING`・**`EXCEPTION`（エラー。処理を中断）** |
| **`EXCEPTION WHEN 条件 THEN …`** | 例外の捕捉（**捕捉するとそのブロックの変更は取り消される**） |
| `SQLSTATE`・`SQLERRM` | 例外ハンドラの中で使えるエラーコードとメッセージ |

**ループ**：

```
CREATE FUNCTION loop_demo(n int) RETURNS int LANGUAGE plpgsql AS $body$
DECLARE s int := 0; i int; r record;
BEGIN
  FOR i IN 1..n LOOP s := s + i; END LOOP;                 -- 1〜n（4 なら 10）
  FOR i IN REVERSE 3..1 LOOP s := s + 1000; END LOOP;      -- 3,2,1 の3回（+3000）
  WHILE s < 20 LOOP s := s + 1; END LOOP;                  -- 既に 3010 なので回らない
  FOR r IN SELECT id FROM acct ORDER BY id LOOP s := s + r.id * 100; END LOOP;     -- 問い合わせの各行（id=1,2 → +300）
  RETURN s;
END;
$body$;
SELECT loop_demo(4);
 3310
```

- **問い合わせの行を `FOR r IN SELECT …` で回すには、`r` を `record` 型（または行型）で宣言**する。宣言しないと `loop variable of loop over rows must be a record variable or list of scalar variables` というエラーになる（実機で確認）。
- **`FOR i IN REVERSE 上..下`** のように、`REVERSE` では **大きい値を先に書く**。

**例外の捕捉**：

```
CREATE FUNCTION div_demo(a int, b int) RETURNS text LANGUAGE plpgsql AS $body$
BEGIN
  RETURN (a / b)::text;
EXCEPTION WHEN division_by_zero THEN
  RETURN 'div0 ' || SQLSTATE || ' ' || SQLERRM;
END;
$body$;
SELECT div_demo(6,3), div_demo(1,0);
 2 | div0 22012 division by zero
```

- **例外ハンドラ付きのブロックは、サブトランザクション（SAVEPOINT 相当）を使うので、重いループの中では避ける**。

**変数名と列名の衝突**：

```
CREATE FUNCTION f_conflict(x int) RETURNS int LANGUAGE plpgsql AS $body$ DECLARE bal int; BEGIN SELECT bal INTO bal FROM acct WHERE id = x; RETURN bal; END $body$;
SELECT f_conflict(1);
ERROR:  column reference "bal" is ambiguous
DETAIL:  It could refer to either a PL/pgSQL variable or a table column.
```

- **変数名と列名が同じだと曖昧（`ambiguous`）エラー**になる（既定。`#variable_conflict` で挙動を変えられる）。**変数には `v_` などの接頭辞を付ける**のが定石。

**PL/pgSQL の注意点**：

- **ドル引用符 `$$ … $$` を使う**（本体の `'` をエスケープしなくてよい）。
- **関数全体が呼び出し元のトランザクションの一部**。**関数の中で `COMMIT` はできない**（プロシージャでは可：3 節）。
- **`SELECT … INTO` は PL/pgSQL では «変数に代入»、SQL の `SELECT … INTO 新しい表` は表を作る**（意味が違う。08 章）。
- **ほかに `PL/Perl`・`PL/Python`・`PL/Tcl` もある**が、別途拡張として入れる（実機の `pg_language` には `c`・`internal`・`plpgsql`・`sql` のみ）。

---

## 3. プロシージャと CALL

**プロシージャ（`CREATE PROCEDURE`）は、戻り値を持たず `CALL` で呼ぶ。トランザクション制御（`COMMIT`／`ROLLBACK`）ができる**。（〔版〕プロシージャは **11 で追加**：11 のリリースノート «SQL stored procedures that support embedded transactions»。）

```
CREATE PROCEDURE p_add(p_id int, p_amt int) LANGUAGE plpgsql AS $body$
BEGIN
  UPDATE acct SET bal = bal + p_amt WHERE id = p_id;
  COMMIT;                                              -- ここまでを確定
  UPDATE acct SET bal = bal + 1000 WHERE id = p_id;
  ROLLBACK;                                            -- ここからを取り消し
END;
$body$;
CALL p_add(1, 5);
CALL
SELECT bal FROM acct WHERE id = 1;
  76                                                   ← +5 だけ反映（+1000 は ROLLBACK で消えた）
SELECT p_add(1, 5);
ERROR:  p_add(integer, integer) is a procedure
HINT:  To call a procedure, use CALL.
CALL get_bal(1);
ERROR:  get_bal(integer) is not a procedure
HINT:  To call a function, use SELECT.
BEGIN; CALL p_add(1, 5); ROLLBACK;
ERROR:  invalid transaction termination
CONTEXT:  PL/pgSQL function p_add(integer,integer) line 4 at COMMIT
CREATE PROCEDURE p_out(IN a int, INOUT b int) LANGUAGE sql AS $$ SELECT a + b $$;
CALL p_out(1, 2);
 b
---
 3                                                     ← INOUT 引数が結果として返る
SELECT proname, prokind FROM pg_proc WHERE proname IN ('p_add','p_out','get_bal') ORDER BY 1;
 get_bal | f / p_add | p / p_out | p
\df p_add
 public | p_add |                  | IN p_id integer, IN p_amt integer | proc
```

| | **関数（FUNCTION）** | **プロシージャ（PROCEDURE）** |
| --- | --- | --- |
| 呼び方 | **`SELECT f(…)`**（式の中でも使える） | **`CALL p(…)`**（式の中では使えない） |
| 戻り値 | **ある**（`RETURNS`） | **ない**（`INOUT` 引数で返せる） |
| `COMMIT`／`ROLLBACK` | **できない** | **できる**（**トランザクションブロックの外から `CALL` したとき**。ブロックの中から呼ぶと `invalid transaction termination`） |
| 誤った呼び方 | | `SELECT p()` → `is a procedure` ／ `CALL f()` → `is not a procedure` |
| `pg_proc.prokind` | `f` | `p` |

---

## 4. トリガー

**表への `INSERT`／`UPDATE`／`DELETE`／`TRUNCATE` を契機に、関数を自動で実行する**。**トリガー関数（`RETURNS trigger`）と、`CREATE TRIGGER` の2つで作る**。

```
CREATE FUNCTION trg_audit() RETURNS trigger LANGUAGE plpgsql AS $body$
BEGIN
  IF TG_OP = 'INSERT' THEN INSERT INTO audit (tbl, op, new_row) VALUES (TG_TABLE_NAME, TG_OP, to_jsonb(NEW));
  ELSIF TG_OP = 'UPDATE' THEN INSERT INTO audit (tbl, op, old_row, new_row) VALUES (TG_TABLE_NAME, TG_OP, to_jsonb(OLD), to_jsonb(NEW));
  ELSE INSERT INTO audit (tbl, op, old_row) VALUES (TG_TABLE_NAME, TG_OP, to_jsonb(OLD));
  END IF;
  RETURN NULL;
END;
$body$;
CREATE TRIGGER acct_audit AFTER INSERT OR UPDATE OR DELETE ON acct FOR EACH ROW EXECUTE FUNCTION trg_audit();
INSERT INTO acct VALUES (3, 10);
UPDATE acct SET bal = bal + 5 WHERE id IN (2,3);
DELETE FROM acct WHERE id = 3;
SELECT tbl, op, old_row, new_row FROM audit ORDER BY id;
 tbl  |   op   |       old_row        |       new_row
------+--------+----------------------+----------------------
 acct | INSERT |                      | {"id": 3, "bal": 10}
 acct | UPDATE | {"id": 2, "bal": 80} | {"id": 2, "bal": 85}
 acct | UPDATE | {"id": 3, "bal": 10} | {"id": 3, "bal": 15}
 acct | DELETE | {"id": 3, "bal": 15} |
```

### トリガーの種類

| 区分 | 選択肢 | 内容 |
| --- | --- | --- |
| **タイミング** | **`BEFORE`**／**`AFTER`**／**`INSTEAD OF`** | 操作の前／後／ビューの操作の代わり |
| **イベント** | `INSERT`・`UPDATE [OF 列]`・`DELETE`・`TRUNCATE` | `OR` でつなげられる |
| **粒度** | **`FOR EACH ROW`**／**`FOR EACH STATEMENT`** | 行ごと／文ごと（**既定は `FOR EACH STATEMENT`**） |
| 条件 | `WHEN (条件)` | 条件を満たすときだけ（行トリガーにも文トリガーにも付けられる。実機 19.0 で文トリガーに `WHEN (true)` を付けて作成できた。14.25 でも作成できた。<https://www.postgresql.org/docs/19/sql-createtrigger.html>） |

**トリガー関数で使える変数**：

| 変数 | 内容 |
| --- | --- |
| **`NEW`** | **挿入・更新後の行**（`INSERT`・`UPDATE` の行トリガー） |
| **`OLD`** | **更新・削除前の行**（`UPDATE`・`DELETE` の行トリガー） |
| **`TG_OP`** | `'INSERT'`・`'UPDATE'`・`'DELETE'`・`'TRUNCATE'` |
| `TG_WHEN`・`TG_LEVEL` | `BEFORE`／`AFTER`・`ROW`／`STATEMENT` |
| `TG_TABLE_NAME`・`TG_NAME` | 表名・トリガー名 |

### BEFORE と AFTER の違い（戻り値の意味）

| | **BEFORE 行トリガー** | **AFTER 行トリガー** |
| --- | --- | --- |
| 戻り値 | **`NEW`（または変更した `NEW`）で続行、`NULL` でその行の操作を取りやめる** | **無視される**（`NULL` でよい） |
| 用途 | **値の補正・検証**（`NEW` を書き換える） | **監査ログ・他表の更新** |

```
CREATE FUNCTION trg_before() RETURNS trigger LANGUAGE plpgsql AS $body$
BEGIN
  IF NEW.bal > 1000 THEN RAISE EXCEPTION 'too much: %', NEW.bal; END IF;
  IF TG_OP = 'INSERT' AND NEW.bal IS NULL THEN NEW.bal := 0; END IF;
  RETURN NEW;
END;
$body$;
CREATE TRIGGER acct_before BEFORE INSERT OR UPDATE ON acct FOR EACH ROW EXECUTE FUNCTION trg_before();
UPDATE acct SET bal = 5000 WHERE id = 1;
ERROR:  too much: 5000
CREATE FUNCTION trg_skip() RETURNS trigger LANGUAGE plpgsql AS $body$ BEGIN RETURN NULL; END $body$;
CREATE TRIGGER acct_skip BEFORE DELETE ON acct FOR EACH ROW EXECUTE FUNCTION trg_skip();
DELETE FROM acct WHERE id = 2;
DELETE 0                                               ← BEFORE トリガーが NULL を返したので削除されなかった
```

### 行トリガーと文トリガー、WHEN

```
CREATE TRIGGER acct_stmt AFTER UPDATE ON acct FOR EACH STATEMENT EXECUTE FUNCTION trg_stmt();
UPDATE acct SET bal = bal;                -- 2 行更新
NOTICE:  stmt-level AFTER UPDATE STATEMENT      ← 文トリガーは1回
UPDATE acct SET bal = bal WHERE false;    -- 0 行
NOTICE:  stmt-level AFTER UPDATE STATEMENT      ← 0 行でも1回発火
CREATE TRIGGER acct_when AFTER UPDATE ON acct FOR EACH ROW WHEN (OLD.bal IS DISTINCT FROM NEW.bal) EXECUTE FUNCTION trg_stmt();
UPDATE acct SET bal = bal + 1 WHERE id = 1;
NOTICE:  stmt-level AFTER UPDATE ROW             ← 行トリガー（値が変わった行だけ）
NOTICE:  stmt-level AFTER UPDATE STATEMENT       ← 文トリガー
```

- **文トリガーは対象の行が 0 件でも 1 回発火する**。**行トリガーは行ごと**に発火する。**`NEW`／`OLD` が使えるのは行トリガーだけ**。
- **同じイベントに複数のトリガーがあると、トリガー名のアルファベット順に発火する**（実機：`z_t`・`a_t`・`m_t` の順に作って `INSERT` すると `a_t`→`m_t`→`z_t`）。

### INSTEAD OF トリガー（ビュー用）

```
CREATE VIEW v_acct AS SELECT id, bal FROM acct;
CREATE FUNCTION trg_inst() RETURNS trigger LANGUAGE plpgsql AS $body$ BEGIN INSERT INTO acct VALUES (NEW.id, NEW.bal * 2); RETURN NEW; END $body$;
CREATE TRIGGER v_acct_ins INSTEAD OF INSERT ON v_acct FOR EACH ROW EXECUTE FUNCTION trg_inst();
INSERT INTO v_acct VALUES (7, 21);
SELECT * FROM acct WHERE id = 7;
  7 |  42                                                ← 関数の中で2倍にして実表へ挿入
```

- **`INSTEAD OF` トリガーは、ビューの操作の代わりに関数を実行**する（更新できないビューにも書き込めるようにする：09 章）。**行トリガーのみ**。

### トリガーの管理

```
\d acct
Triggers:
    acct_audit AFTER INSERT OR DELETE OR UPDATE ON acct FOR EACH ROW EXECUTE FUNCTION trg_audit()
    acct_before BEFORE INSERT OR UPDATE ON acct FOR EACH ROW EXECUTE FUNCTION trg_before()
    ...
SELECT tgname, tgenabled, tgtype FROM pg_trigger WHERE tgrelid = 'acct'::regclass AND NOT tgisinternal ORDER BY 1;
SELECT trigger_name, event_manipulation, action_timing, action_orientation FROM information_schema.triggers WHERE event_object_table='acct' ORDER BY 1, 2;
ALTER TABLE acct DISABLE TRIGGER acct_skip;          -- 無効化（DELETE が通るようになる）
ALTER TABLE acct ENABLE TRIGGER acct_skip;
DROP TRIGGER acct_skip ON acct;                      -- 表名が必要
DROP TRIGGER IF EXISTS nosuch ON acct;
NOTICE:  trigger "nosuch" for relation "acct" does not exist, skipping
```

- **`DROP TRIGGER トリガー名 ON 表名`**（表名が必要）。**トリガー関数は、トリガーがあると `DROP FUNCTION` できない**（トリガーを先に消す）。
- **`pg_trigger.tgenabled`**：`O`＝有効（origin）・`D`＝無効。**`ALTER TABLE … DISABLE TRIGGER ALL`** で全部。
- **主キー・外部キー制約は内部的にトリガー（`tgisinternal`）で実装される**。上の問い合わせで `NOT tgisinternal` を付けて除いた。
- **トリガー関数の `RETURNS trigger` は、通常の関数と違い `SELECT` では呼べない**（`CREATE TRIGGER` からのみ）。

---

## 5. DO ブロックと SECURITY DEFINER

**`DO`**：**名前のない一度きりの PL/pgSQL ブロックを実行**する（関数を作らない）。

```
DO $do$ BEGIN RAISE NOTICE 'hello from DO'; UPDATE acct SET bal = bal + 1 WHERE id = 1; END $do$;
NOTICE:  hello from DO
DO
DO LANGUAGE plpgsql $x$ BEGIN PERFORM 1; RAISE WARNING 'warn'; RAISE INFO 'info'; RAISE DEBUG 'dbg'; RAISE LOG 'lg'; END $x$;
WARNING:  warn
INFO:  info                                           ← DEBUG と LOG は、既定の client_min_messages では表示されない
```

- **引数も戻り値もない**。**マイグレーションや一括処理の補助**に使う。

**`SECURITY DEFINER` と `SECURITY INVOKER`**：

```
CREATE FUNCTION sd() RETURNS text LANGUAGE sql SECURITY DEFINER AS 'select current_user::text';
CREATE FUNCTION si() RETURNS text LANGUAGE sql AS 'select current_user::text';
CREATE ROLE fnuser LOGIN;
GRANT EXECUTE ON FUNCTION sd(), si() TO fnuser;
\c fn fnuser
SELECT sd(), si(), session_user;
    sd    |   si   | session_user
----------+--------+--------------
 postgres | fnuser | fnuser
```

| | **SECURITY INVOKER（既定）** | **SECURITY DEFINER** |
| --- | --- | --- |
| 権限 | **呼び出したロール** | **関数の所有者** |
| `current_user` | 呼び出したロール | **所有者** |
| 用途 | | **権限のないユーザーに、限られた操作だけを許す**（特権の «窓口»） |

- **`SECURITY DEFINER` の関数は、`search_path` を固定する（`SET search_path = …`）のが定石**（呼び出し側が偽のオブジェクトを差し込めないように）。〔補足：公式ドキュメントの注意事項。実機では確認していない〕
- **`session_user`** は変わらない（ログインしたロール）。

---

## 6. ストリーミングレプリケーション（物理レプリケーション）

**プライマリの WAL をスタンバイへ送り、スタンバイが再生して «同一内容のコピー» を保つ**。**クラスタ全体を複製**し、**スタンバイは読み取り専用（ホットスタンバイ）**。

**用語**：

| 用語 | 意味 |
| --- | --- |
| **プライマリ**（マスター） | 書き込みを受け付ける側 |
| **スタンバイ**（レプリカ） | WAL を受信して再生する側 |
| **WAL sender／WAL receiver** | プライマリ側の送信プロセス／スタンバイ側の受信プロセス |
| **ホットスタンバイ** | スタンバイが読み取り専用の問い合わせを受け付けられる状態（`hot_standby = on`） |
| **同期／非同期** | コミット時にスタンバイの受信確認を待つ／待たない |
| **レプリケーションスロット** | スタンバイが未受信の WAL をプライマリが **削除せずに保持する**仕組み |
| **昇格（promote）** | スタンバイをプライマリにする |

### 構築手順

1. プライマリ：`wal_level = replica`（既定）、`max_wal_senders`（既定 10）、`pg_hba.conf` に **`replication`** 用の接続許可、**`REPLICATION` 属性のロール**。
2. スタンバイ：**`pg_basebackup -R -X stream`** でベースバックアップを取る（05 章）。**`-R`** が **`standby.signal`** と **`primary_conninfo`**（`postgresql.auto.conf`）を作る。
3. スタンバイを起動。

```
$ pg_basebackup -p 5433 -D /tmp/stby1 -R -X stream -c fast
$ ls /tmp/stby1 | grep -E "signal|auto"
postgresql.auto.conf
standby.signal
$ tail -1 /tmp/stby1/postgresql.auto.conf
primary_conninfo = 'user=postgres passfile=''/var/lib/postgresql/.pgpass'' channel_binding=prefer port=5433 sslmode=prefer ...'
$ pg_ctl -D /tmp/stby1 -l /tmp/stby1/log.txt start      （同じ機械なので port と archive_mode を変えて起動した）
```

### 動作の確認

```
-- スタンバイ
SELECT pg_is_in_recovery(), current_setting('hot_standby');
 t | on
-- プライマリ
SELECT pid, usename, application_name, state, sync_state, sent_lsn, write_lsn, flush_lsn, replay_lsn FROM pg_stat_replication;
 application_name | state     | sync_state | sent_lsn   | write_lsn  | flush_lsn  | replay_lsn
------------------+-----------+------------+------------+------------+------------+------------
 walreceiver      | streaming | async      | 0/1D000060 | 0/1D000060 | 0/1D000060 | 0/1D000060
-- プライマリで INSERT → スタンバイで SELECT すると見える
INSERT INTO acct VALUES (50, 500);               （プライマリ）
SELECT * FROM acct WHERE id = 50;                （スタンバイ）→ 50 | 500
INSERT INTO acct VALUES (51, 1);                 （スタンバイ）
ERROR:  cannot execute INSERT in a read-only transaction
-- スタンバイ
SELECT status, sender_host, sender_port, slot_name FROM pg_stat_wal_receiver;
 streaming | /var/run/postgresql | 5433 |
SELECT pg_last_wal_receive_lsn(), pg_last_wal_replay_lsn(), pg_last_xact_replay_timestamp() IS NOT NULL;
 0/1D000970 | 0/1D000970 | t
```

| ビュー・関数 | どちらで | 内容 |
| --- | --- | --- |
| **`pg_stat_replication`** | **プライマリ** | **接続しているスタンバイごとの状態と LSN**（`sent`・`write`・`flush`・`replay`）。**差がレプリケーションの遅れ** |
| **`pg_stat_wal_receiver`** | **スタンバイ** | **WAL の受信状況** |
| `pg_is_in_recovery()` | スタンバイで `t` | リカバリ（スタンバイ）中か |
| `pg_last_wal_receive_lsn()`・`pg_last_wal_replay_lsn()` | スタンバイ | 受信済み／再生済みの LSN |
| `pg_current_wal_lsn()` | プライマリ | 現在の WAL の位置 |
| `pg_replication_slots` | プライマリ | スロット |

### 関連するパラメータ

| パラメータ | 内容 |
| --- | --- |
| `wal_level` | **`replica` 以上**（既定 `replica`） |
| `max_wal_senders` | 同時に接続できるスタンバイ等の数（既定 10） |
| `hot_standby` | スタンバイで読み取りを許す（**既定 on**） |
| `primary_conninfo` | **スタンバイ側**：プライマリへの接続情報 |
| `primary_slot_name` | スタンバイ側：使うスロット |
| `wal_keep_size` | スロットを使わずに、プライマリが残しておく WAL の量（既定 0） |
| `synchronous_standby_names` | **同期スタンバイの名前**（空＝非同期） |
| `synchronous_commit` | コミットが待つ条件（既定 `on`） |
| `hot_standby_feedback` | スタンバイの問い合わせのために、プライマリの VACUUM を遅らせる（既定 off） |
| `max_standby_streaming_delay` | 再生と衝突する問い合わせを待つ時間（既定 30 秒） |

### 同期と非同期

```
ALTER SYSTEM SET synchronous_standby_names = '*';      SELECT pg_reload_conf();
SELECT application_name, sync_state FROM pg_stat_replication;
 walreceiver | sync                                     ← async → sync に変わった
INSERT INTO acct VALUES (52, 1);                         → 通る（スタンバイが応答する）
（スタンバイを停止）
INSERT INTO acct VALUES (53, 1);                         → 応答が返らず、待ち続ける（5 秒で timeout が打ち切った）
SELECT count(*) FROM pg_stat_replication;                → 0
ALTER SYSTEM RESET synchronous_standby_names;  SELECT pg_reload_conf();     → 待ちが解除される
```

| | **非同期（既定）** | **同期** |
| --- | --- | --- |
| コミットの待ち | スタンバイを待たない | **スタンバイの受信（既定では flush）を待つ** |
| 速度 | 速い | 遅れる |
| 障害時のデータ損失 | **プライマリ障害の直前の数トランザクションを失う可能性** | **失わない**（スタンバイが確認済み） |
| スタンバイが落ちると | 影響なし | **コミットが止まる**（実機で確認） |

### レプリケーションスロット

```
SELECT pg_create_physical_replication_slot('slot_s1');
SELECT slot_name, slot_type, active, restart_lsn IS NOT NULL AS has_restart FROM pg_replication_slots;
 slot_s1 | physical | f | f
（スタンバイに primary_slot_name = 'slot_s1' を設定して再起動）
SELECT slot_name, active, wal_status FROM pg_replication_slots;
 slot_s1 | t | reserved
SELECT pg_drop_replication_slot('slot_s1');
```

- **スロットは «スタンバイが読むまで WAL を捨てない»** ので、**スタンバイが長く止まると、プライマリの `pg_wal` が溜まってディスクが埋まる**。使わなくなったスロットは **`pg_drop_replication_slot`** で消す。

### 昇格（フェイルオーバー）

```
$ pg_ctl -D /tmp/stby1 promote
waiting for server to promote.... done
server promoted
SELECT pg_is_in_recovery();  → f
INSERT INTO acct VALUES (54, 1);   → 通る（書き込めるプライマリになった）
$ ls /tmp/stby1 | grep -E "signal"       （standby.signal が消えた）
$ pg_controldata -D /tmp/stby1 | grep "TimeLineID"
Latest checkpoint's TimeLineID:       2          ← 新しいタイムライン
```

- **昇格の方法**：**`pg_ctl promote`**、**SQL 関数 `pg_promote()`**。昇格すると **`standby.signal` が消え、新しいタイムラインが始まる**（PITR の `recovery.signal`、05 章と同じ仕組み）。
- 〔版〕**`promote_trigger_file`（ファイルを作って昇格）は 16 で削除**（16 のリリースノート）。**12 で `recovery.conf` が廃止され、`standby_mode` も廃止**（05 章）。**`wal_keep_segments` は 13 で `wal_keep_size` に改名**（13 のリリースノート）。

### 論理レプリケーションとの違い（概要）

| | **物理（ストリーミング）** | **論理** |
| --- | --- | --- |
| 単位 | **クラスタ全体**（バイト単位の WAL） | **テーブル単位**（行の変更を SQL レベルで） |
| 複製先 | 同じメジャーバージョン・同じ構成 | **別のメジャーバージョンでも可**（アップグレードに使える） |
| 複製先の書き込み | **不可（読み取り専用）** | **可**（複製先に別の表を作れる） |
| DDL の複製 | される（全部同じ） | **されない** |

---

## 7. 論理レプリケーション

**パブリッシャー（発行側）が `PUBLICATION` で «どの表の変更を送るか» を定義し、サブスクライバー（購読側）が `SUBSCRIPTION` で受け取る**。**表単位の行の変更（`INSERT`・`UPDATE`・`DELETE`・`TRUNCATE`）を複製**する。

**前提**：パブリッシャーで **`wal_level = logical`**（`postmaster` なので **変更には再起動が必要**）。〔版〕**19 では `wal_level = replica` のままでも、最初の論理スロットを作るとき自動的に実効のレベル（`effective_wal_level`）が `logical` に上がり、再起動が要らなくなった**（19 のリリースノートと `runtime-config-wal`。**18 以前は `logical` への変更と再起動が必須**）。実機は `wal_level = logical` に設定して再起動した。

```
ALTER SYSTEM SET wal_level = logical;      -- pg_ctl restart
SHOW wal_level;
 logical
CREATE TABLE lr_pk (id int PRIMARY KEY, v text);
CREATE TABLE lr_nopk (id int, v text);
CREATE PUBLICATION pub_all FOR ALL TABLES;
CREATE PUBLICATION pub_one FOR TABLE lr_pk;
CREATE PUBLICATION pub_ins FOR TABLE lr_nopk WITH (publish = 'insert');
SELECT pubname, puballtables, pubinsert, pubupdate, pubdelete, pubtruncate FROM pg_publication ORDER BY 1;
 pub_all | t | t | t | t | t
 pub_ins | f | t | f | f | f           ← insert だけ発行
 pub_one | f | t | t | t | t
SELECT * FROM pg_publication_tables WHERE pubname <> 'pub_all' ORDER BY 1,3;
 pub_ins | public | lr_nopk | {id,v}
 pub_one | public | lr_pk   | {id,v}
```

**サブスクライバー側**（別のクラスタ。**表は自分で同じ定義で作っておく**）：

```
CREATE TABLE lr_pk (id int PRIMARY KEY, v text);   CREATE TABLE lr_nopk (id int, v text);
CREATE SUBSCRIPTION sub1 CONNECTION 'port=5433 dbname=fn' PUBLICATION pub_one, pub_ins;
NOTICE:  created replication slot "sub1" on publisher
SELECT * FROM lr_pk ORDER BY id;           ← 作成と同時に既存データが初期コピーされる
 1 | a / 2 | b
```

**変更の複製**：

```
-- パブリッシャー
INSERT INTO lr_pk VALUES (3,'c');  UPDATE lr_pk SET v='B' WHERE id=2;  DELETE FROM lr_pk WHERE id=1;  INSERT INTO lr_nopk VALUES (2,'z');
-- サブスクライバー
SELECT * FROM lr_pk ORDER BY id;          → 2 | B / 3 | c
SELECT * FROM lr_nopk ORDER BY id;        → 1 | x / 2 | z
```

**制約**：

```
UPDATE lr_nopk SET v = 'y';
ERROR:  cannot update table "lr_nopk" because it does not have a replica identity and publishes updates
HINT:  To enable updating the table, set REPLICA IDENTITY using ALTER TABLE.
```

- **`UPDATE`／`DELETE` を複製するには、行を特定できる必要がある**＝ **主キー（または `REPLICA IDENTITY`）** が要る。**主キーのない表は、`publish = 'insert'` に限るか、`REPLICA IDENTITY FULL` を設定する**。上の `lr_nopk` は `insert` のみの発行なので、挿入だけが複製された。
- **DDL は複製されない**：

```
-- パブリッシャー
ALTER TABLE lr_pk ADD COLUMN extra int;   INSERT INTO lr_pk VALUES (4,'d',1);
-- サブスクライバーのログ
ERROR:  logical replication target relation "public.lr_pk" is missing replicated column: "extra"
LOG:  background worker "logical replication apply worker" (PID 4537) exited with exit code 1
-- サブスクライバー側でも ALTER TABLE lr_pk ADD COLUMN extra int; すると、自動で再開して追いつく
SELECT * FROM lr_pk ORDER BY id;
 2 | B |  / 3 | c |  / 4 | d | 1
```

- **サブスクライバー側で列が足りないと、適用ワーカーがエラーで止まり、再試行を続ける**。**DDL は両側で手作業で揃える**。

**監視と後始末**：

```
-- パブリッシャー
SELECT slot_name, slot_type, plugin, active FROM pg_replication_slots;
 sub1 | logical | pgoutput | t                ← サブスクリプションごとに論理スロットができる
SELECT application_name, state FROM pg_stat_replication;
 sub1 | streaming
-- サブスクライバー
SELECT subname, subenabled, subpublications FROM pg_subscription;
 sub1 | t | {pub_one,pub_ins}
SELECT subname, pid IS NOT NULL AS running, received_lsn FROM pg_stat_subscription;
ALTER SUBSCRIPTION sub1 DISABLE;
DROP SUBSCRIPTION sub1;
NOTICE:  dropped replication slot "sub1" on publisher     ← パブリッシャーのスロットも消える
DROP PUBLICATION pub_one;   DROP PUBLICATION pub_ins;
```

- **`DROP SUBSCRIPTION` は発行側のスロットも削除する**。**サブスクリプションを消さずにサブスクライバーを捨てると、スロットが残って WAL が溜まる**（06 節のスロットと同じ危険）。
- **`\dRp+`**（publication の詳細）、**`\dRs`**（subscription）。〔版〕**`\dRp+` の列（`Generated columns`・`Description` など）は版で増えている**（実機 19.0）。
- 〔版〕**論理レプリケーションは 10 で追加**（10 のリリースノート：publish/subscribe）。**列リストと行フィルタ（表の一部の列・行だけを発行する）は 15 で追加**（15 のリリースノート）、**シーケンスの値の論理レプリケーションは 19 で追加**（19 のリリースノート。`\dRp+` の `All sequences` 列）。

---

## 旧版との違い（PostgreSQL 14 実機）

```
CREATE PROCEDURE p_add(p_id int, p_amt int) LANGUAGE plpgsql AS …
  UPDATE acct SET bal = bal + p_amt WHERE id = p_id;  COMMIT;
  UPDATE acct SET bal = bal + 1000 WHERE id = p_id;   ROLLBACK;
CALL p_add(1, 5);   SELECT bal FROM acct;   → 105      ← COMMIT 済みの +5 だけが残る

CREATE PUBLICATION p1 FOR ALL TABLES IN SCHEMA public;
ERROR:  syntax error at or near "IN"                    ← 15 で追加
CREATE PUBLICATION p2 FOR TABLE acct (id);
ERROR:  syntax error at or near "("                     ← 列リストは 15 で追加
CREATE PUBLICATION p3 FOR TABLE acct WHERE (id > 1);
ERROR:  syntax error at or near "WHERE"                 ← 行フィルタは 15 で追加
CREATE PUBLICATION p4 FOR TABLE acct;
WARNING:  wal_level is insufficient to publish logical changes
HINT:  Set wal_level to logical before creating subscriptions.
\dRp+ p4
 Owner | All tables | Inserts | Updates | Deletes | Truncates | Via root      ← 列は 8 つだけ
Tables:  "public.acct"
SHOW wal_level;  → replica      SHOW max_wal_senders;  → 10      SHOW wal_keep_size;  → 0
SHOW synchronous_standby_names;  → （空）
```

```
$ pg_basebackup -h /tmp -p 5441 -D /tmp/s14 -R -X stream -c fast      -- standby.signal が作られる
$ pg_ctl -D /tmp/s14 start
SELECT pg_is_in_recovery();                              → t
SELECT application_name, state, sync_state FROM pg_stat_replication;   -- 主サーバーで
 walreceiver | streaming | async
$ pg_ctl -D /tmp/s14 promote   →  server promoted
SELECT pg_is_in_recovery();                              → f
```

- **プロシージャ（`CREATE PROCEDURE`／`CALL`）の中の `COMMIT`・`ROLLBACK` は 11 から使える**（14 でも動作）。
- 〔版〕**14 の `CREATE PUBLICATION` は `FOR TABLE`／`FOR ALL TABLES` のみ**。**`FOR TABLES IN SCHEMA`・列リスト・行フィルタは 15**。
- **ストリーミングレプリケーションの流れ（`pg_basebackup -R` → `standby.signal` → `pg_ctl promote`）は 14 でも同じ**。**`wal_level` の既定は `replica` なので、論理レプリケーションには `logical` が要る**（`WARNING: wal_level is insufficient…`）。

---

## 8. 判断の型

| 問われ方 | まず疑う答え |
| --- | --- |
| 関数を呼ぶ／プロシージャを呼ぶ | **`SELECT f()`**／**`CALL p()`** |
| トランザクション制御ができる | **プロシージャ**（ブロック外から `CALL`） |
| 複数行を返す関数 | **`RETURNS SETOF`／`RETURNS TABLE`** |
| 同じ入力で常に同じ結果・式インデックス | **`IMMUTABLE`** |
| 呼び出した人でなく所有者の権限で | **`SECURITY DEFINER`** |
| 一度きりの手続き | **`DO`** |
| 関数の中の本体を囲む記号 | **`$$ … $$`**（ドル引用符） |
| 行を変更前に補正・拒否 | **`BEFORE` 行トリガー（`RETURN NEW`）** |
| 変更後に監査ログ | **`AFTER` トリガー** |
| ビューへの更新を実表へ振る | **`INSTEAD OF` トリガー** |
| 行トリガーで使う変更前後の行 | **`OLD`／`NEW`** |
| トリガーを削除する書式 | **`DROP TRIGGER 名 ON 表`** |
| クラスタ全体を複製・読み取り専用 | **ストリーミング（物理）レプリケーション** |
| 表単位の複製・別バージョンへも | **論理レプリケーション（`PUBLICATION`／`SUBSCRIPTION`）** |
| スタンバイを作る基本の手順 | **`pg_basebackup -R`** → `standby.signal` |
| スタンバイを昇格 | **`pg_ctl promote`／`pg_promote()`** |
| 同期レプリケーションを指定 | **`synchronous_standby_names`** |
| 論理レプリケーションの `wal_level` | **`logical`**（試験範囲の 14 までは設定変更と再起動が必要） |
| スタンバイの状態を見る（プライマリで） | **`pg_stat_replication`** |
| WAL をスタンバイが読むまで保持 | **レプリケーションスロット** |

---

## 事実と出典

| 事実 | 出典 |
| --- | --- |
| `CREATE FUNCTION`（引数・戻り値・`LANGUAGE`・揮発性・`SECURITY DEFINER`） | <https://www.postgresql.org/docs/19/sql-createfunction.html> |
| ユーザー定義関数・関数のオーバーロード・揮発性 | <https://www.postgresql.org/docs/19/xfunc.html> ・ <https://www.postgresql.org/docs/19/xfunc-volatility.html> |
| PL/pgSQL（構造・制御構文・例外・`RAISE`・変数の衝突） | <https://www.postgresql.org/docs/19/plpgsql.html> |
| `CREATE PROCEDURE`・`CALL`・プロシージャ内のトランザクション制御 | <https://www.postgresql.org/docs/19/sql-createprocedure.html> ・ <https://www.postgresql.org/docs/19/sql-call.html> ・ <https://www.postgresql.org/docs/19/plpgsql-transactions.html> |
| `DO` | <https://www.postgresql.org/docs/19/sql-do.html> |
| トリガー（`CREATE TRIGGER`・トリガー関数・`NEW`／`OLD`／`TG_*`・発火順） | <https://www.postgresql.org/docs/19/sql-createtrigger.html> ・ <https://www.postgresql.org/docs/19/plpgsql-trigger.html> ・ <https://www.postgresql.org/docs/19/trigger-definition.html> |
| ストリーミングレプリケーション・ホットスタンバイ・スロット・同期 | <https://www.postgresql.org/docs/19/warm-standby.html> ・ <https://www.postgresql.org/docs/19/hot-standby.html> |
| レプリケーション関連パラメータ | <https://www.postgresql.org/docs/19/runtime-config-replication.html> |
| 論理レプリケーション（`PUBLICATION`・`SUBSCRIPTION`・制約・DDL は複製されない） | <https://www.postgresql.org/docs/19/logical-replication.html> ・ <https://www.postgresql.org/docs/19/sql-createpublication.html> ・ <https://www.postgresql.org/docs/19/sql-createsubscription.html> |
| 監視ビュー（`pg_stat_replication`・`pg_stat_wal_receiver`・`pg_replication_slots`） | <https://www.postgresql.org/docs/19/monitoring-stats.html> ・ <https://www.postgresql.org/docs/19/view-pg-replication-slots.html> |
| 12 で `recovery.conf` を廃止、`trigger_file` は `promote_trigger_file` に／13 で `wal_keep_size`／16 で `promote_trigger_file` 削除／19 で `wal_level` の自動引き上げ | <https://www.postgresql.org/docs/12/release-12.html> ・ <https://www.postgresql.org/docs/13/release-13.html> ・ <https://www.postgresql.org/docs/16/release-16.html> ・ <https://www.postgresql.org/docs/19/release-19.html> |
| 実機の出力 | PostgreSQL 19.0（公式 Docker イメージ）。旧版の差は PostgreSQL 14 で実行 |
