---
title: バックアップとリストア（pg_dump・pg_restore・pg_dumpall・COPY・pg_basebackup・WALアーカイブ・PITR）
order: 5
field: バックアップとリストア
desc: 論理バックアップ（pg_dumpの4形式・pg_restore・pg_dumpall・psqlでの復元）・COPYと\copy・ファイルシステムレベルのバックアップ・WALとアーカイブ・pg_basebackup・ポイントインタイムリカバリ（PITR）・pg_start_backup/pg_backup_start・backup_label・tablespace_map・recovery.signal
---

# バックアップとリストア（pg_dump・pg_restore・pg_dumpall・COPY・pg_basebackup・WALアーカイブ・PITR）

試験範囲 **S2.4「バックアップ方法」**（重要度 7・全体で最大の **14%**）にあたる。**コマンドの違い**（`pg_dump`／`pg_dumpall`／`pg_basebackup`、形式と復元ツール）と、**PITR の手順とパラメータ**がよく問われる。

| 試験範囲の用語・項目 | この章の節 |
| --- | --- |
| 各種バックアップコマンドの使い方（pg_dump・pg_dumpall・pg_restore・psql） | 1〜4 |
| COPY 文（SQL）・¥copy コマンド（psql） | 5 |
| ファイルシステムレベルのバックアップとリストア | 6 |
| トランザクションログ（WAL）と WAL アーカイブ・postgresql.conf の Archive Recovery | 7・9 |
| pg_basebackup | 8 |
| ポイントインタイムリカバリ（PITR）の概念と手順・recovery.signal | 9 |
| 非排他的低レベルバックアップ・pg_start_backup() / pg_stop_backup()・backup_label・tablespace_map | 10・11 |

実機は PostgreSQL 19.0。**範囲に載る `pg_start_backup()`／`pg_stop_backup()` は 15 で `pg_backup_start()`／`pg_backup_stop()` に改名された**ので、10 節で新旧を並べる（旧名は PostgreSQL 14 で実行して確かめた）。

---

## 1. バックアップの種類

| | 論理バックアップ | 物理バックアップ |
| --- | --- | --- |
| **中身** | **SQL（またはその圧縮アーカイブ）**。テーブルの定義とデータ | **データファイルそのもの**（PGDATA のコピー） |
| **ツール** | `pg_dump`・`pg_dumpall`・`COPY` | ファイルコピー・`pg_basebackup`・低レベル API ＋ WAL アーカイブ |
| **復元の単位** | **DB 単位・スキーマ・テーブル単位**で選べる | **クラスタ全体**（一部だけ戻すことはできない） |
| **異なるメジャーバージョン・OS・アーキテクチャへ** | **戻せる**（アップグレードにも使う） | **戻せない**（同じメジャーバージョン・同じ構成のみ） |
| **サーバーの停止** | **不要**（一貫したスナップショットを取る） | ファイルコピーは**停止**。`pg_basebackup` と低レベル API は**稼働中**に取れる |
| **PITR（時点復旧）** | **できない**（取った時点にしか戻せない） | **WAL アーカイブと組み合わせるとできる** |
| **速度** | 大きな DB では遅い（復元は再構築） | 速い |

### 3つのコマンドの違い

| コマンド | 対象 | 出力 | 主な用途 |
| --- | --- | --- | --- |
| **`pg_dump`** | **1つのデータベース**（またはその一部） | テキスト／カスタム／ディレクトリ／tar | 論理バックアップの基本。**ロール・表領域は含まない** |
| **`pg_dumpall`** | **クラスタ内のすべての DB ＋ グローバルオブジェクト**（ロール・表領域の定義） | **テキストの SQL スクリプトのみ** | クラスタ全体の論理バックアップ。`-g`（グローバルだけ）でロールだけ取るのによく使う |
| **`pg_basebackup`** | **クラスタ全体の物理コピー**（稼働中に取得） | プレーン（そのまま PGDATA）／tar | 物理バックアップ・スタンバイの作成・PITR のベース |

> **引っかけ**：**`pg_dump` はロールを出力しない**。DB をほかのクラスタへ移すときは、先に `pg_dumpall -g`（または `-r`）で**ロールを移す**。ロールが無いと、`OWNER` や `GRANT` の復元でエラーになる。

---

## 2. pg_dump

```
pg_dump [接続オプション] [オプション] DB名
```

接続は `-h` `-p` `-U` `-W`（psql と同じ）。**サーバーに接続して SQL とデータを読む**ので、読み取り中に他の更新があっても、**1つのスナップショット**から一貫した内容が取れる（バックアップ中も更新を止めない）。

### 出力形式（`-F`）

| `-F` | 形式 | 拡張子の例 | 復元ツール | 特徴 |
| --- | --- | --- | --- | --- |
| **`p`**（既定） | **プレーンテキストの SQL スクリプト** | `.sql` | **`psql`** | 人が読める。そのまま編集できる。選択的な復元はできない |
| **`c`** | **カスタム形式**（独自のアーカイブ。**既定で圧縮**） | `.dump` | **`pg_restore`** | **選択的に復元できる**・並列復元できる・圧縮される |
| **`d`** | **ディレクトリ形式**（テーブルごとのファイル＋目次） | ディレクトリ | **`pg_restore`** | **`pg_dump -j`（並列ダンプ）が使える唯一の形式**・圧縮される |
| **`t`** | **tar 形式** | `.tar` | **`pg_restore`** | tar コマンドで中身が読める。**圧縮されない**。並列・選択の自由度は低い |

```
$ pg_dump -p 5433 shop > /tmp/dump/shop.sql
$ pg_dump -p 5433 -Fc -f /tmp/dump/shop.dump shop
$ pg_dump -p 5433 -Fd -j 2 -f /tmp/dump/shop.dir shop
$ pg_dump -p 5433 -Ft -f /tmp/dump/shop.tar shop
$ pg_dump -p 5433 -Z gzip:6 -f /tmp/dump/shop.sql.gz shop
$ ls -l /tmp/dump | awk '{print $5, $9}'
4096 shop.dir
5026 shop.dump
3617 shop.sql
1110 shop.sql.gz
16384 shop.tar
$ ls /tmp/dump/shop.dir
3485.dat.gz
3486.dat.gz
3487.dat.gz
3488.dat.gz
toc.dat
$ head -c 5 /tmp/dump/shop.dump; echo
PGDMP
```

（小さい DB なので圧縮の効果は見えにくい。`.tar` は 512 バイト単位の詰め物で大きく見える。）

プレーン形式の中身（先頭の `SET` 群を除いたもの）。**`COPY ... FROM stdin;` でデータを入れる**形になっている：

```
CREATE SCHEMA hr;
ALTER SCHEMA hr OWNER TO postgres;
CREATE TABLE hr.emp (
    id integer NOT NULL,
    name text
);
ALTER TABLE hr.emp OWNER TO postgres;
...
COPY public.customers (customer_id, name, city) FROM stdin;
1	佐藤	東京
2	鈴木	大阪
3	高橋	名古屋
\.
...
ALTER TABLE ONLY public.customers
    ADD CONSTRAINT customers_pkey PRIMARY KEY (customer_id);
```

- **テーブル定義 → データ → 主キー・インデックス・外部キー**の順。**データを入れた後に制約とインデックスを作る**ので、大量のデータの復元が速い。
- `--inserts`（`INSERT` 文で出力。他の DBMS への移行向け。遅い）・`--column-inserts`（列名つき `INSERT`）を付けると、`COPY` ではなく `INSERT INTO public.customers VALUES (1, '佐藤', '東京');` の形になる。

### 主なオプション

| オプション | 意味 |
| --- | --- |
| `-f FILE` | 出力ファイル（省略すると標準出力） |
| `-F p|c|d|t` | 出力形式 |
| **`-s`**（`--schema-only`） | **定義だけ**（データなし） |
| **`-a`**（`--data-only`） | **データだけ**（定義なし） |
| **`-t` 表**（`--table`）／`-T` 表 | **指定した表だけ**／**除外** |
| **`-n` スキーマ**（`--schema`）／`-N` スキーマ | 指定スキーマだけ／除外 |
| `--exclude-table-data=表` | その表の**定義だけ**出してデータは出さない |
| **`-C`**（`--create`） | **`CREATE DATABASE` を出力に含める**（復元先にまだ DB が無いとき） |
| **`-c`**（`--clean`）・`--if-exists` | 復元の前に**オブジェクトを `DROP`**する（`IF EXISTS` つき） |
| `-O`（`--no-owner`）・`-x`（`--no-privileges`） | 所有者の設定／`GRANT` を出力しない |
| `-j N` | **並列ダンプ（ディレクトリ形式のみ）** |
| `-Z 方式:レベル` | 圧縮（`gzip`・`lz4`・`zstd`・`none`） |
| `-b`（`--large-objects`） | ラージオブジェクトを含める |
| `-v` | 詳細表示 |

```
$ pg_dump -p 5433 -s -t customers shop
...
CREATE TABLE public.customers (
    customer_id integer NOT NULL,
    name text NOT NULL,
    city text NOT NULL
);
...
ALTER TABLE ONLY public.customers
    ADD CONSTRAINT customers_pkey PRIMARY KEY (customer_id);
$ pg_dump -p 5433 -a --inserts -t customers shop
INSERT INTO public.customers VALUES (1, '佐藤', '東京');
INSERT INTO public.customers VALUES (2, '鈴木', '大阪');
INSERT INTO public.customers VALUES (3, '高橋', '名古屋');
$ pg_dump -p 5433 -C shop | grep -E "^(CREATE DATABASE|\\connect|ALTER DATABASE)"
CREATE DATABASE shop WITH TEMPLATE = template0 ENCODING = 'UTF8' LOCALE_PROVIDER = libc LOCALE = 'C.UTF-8';
ALTER DATABASE shop OWNER TO postgres;
\connect shop
$ pg_dump -p 5433 -c --if-exists -t customers -s shop | grep -E "^(DROP|CREATE)"
DROP TABLE IF EXISTS public.customers;
CREATE TABLE public.customers (
```

- **`-C` の `CREATE DATABASE` は `template0` をコピー元にする**（`template1` の独自オブジェクトとダンプが衝突しないため。03 章）。
- **カスタム形式とディレクトリ形式は既定で圧縮**される（`pg_restore -l` のヘッダに `Compression: gzip`）。`-Z 0` で `none`、`-Z zstd:3` で `zstd`。
- 〔版〕 プレーン形式の出力に `\restrict ...` と `\unrestrict ...` という **psql のメタコマンドの行**が付く（実機 19.0）。ダンプを `psql` で流すときの安全対策で、**セキュリティ修正の入ったマイナーバージョン**以降の `pg_dump`／`pg_dumpall` が出力する。古い `psql` では解釈できず、エラーになる。`--restrict-key=KEY` で固定の鍵にできる（テスト用）。〔補足：どのマイナーバージョンから入ったかは確認していない〕

---

## 3. pg_restore と psql での復元

**形式と復元ツールの対応**（取り違えが定番の出題）：

| ダンプの形式 | 復元ツール | 備考 |
| --- | --- | --- |
| **プレーン（`-Fp`）** | **`psql -f ファイル`** | **`pg_restore` では復元できない** |
| **カスタム（`-Fc`）・ディレクトリ（`-Fd`）・tar（`-Ft`）** | **`pg_restore`** | **`psql` では復元できない** |

```
$ pg_restore -p 5433 -d shop_copy /tmp/dump/shop.sql
pg_restore: error: input file appears to be a text format dump. Please use psql.
```

### pg_restore

```
pg_restore [オプション] [ダンプファイル]
```

**`-d DB` を付けるとその DB へ復元**する。**`-d` を付けなければ、SQL スクリプトを標準出力へ出す**（**`-d` と `-f` は同時に指定できない**：実機で `options -d/--dbname and -f/--file cannot be used together`）。

| オプション | 意味 |
| --- | --- |
| **`-d DB`** | 接続して復元する DB。**復元先の DB は先に作っておく**（`createdb`）。`-C` を使うときは任意の既存 DB（`postgres` など）に接続して指定する |
| **`-C`**（`--create`） | **DB を作ってから**復元する（ダンプに `CREATE DATABASE` を含む） |
| **`-c`**（`--clean`）・`--if-exists` | 復元前にオブジェクトを `DROP` する |
| **`-l`**（`--list`）／**`-L ファイル`** | **目次を表示**／**目次ファイルに残した項目だけ復元** |
| **`-t` 表** / `-n` スキーマ | **指定した表／スキーマだけ**復元 |
| **`-s`** / **`-a`** | **定義だけ**／**データだけ** |
| **`-j N`** | **並列復元**（カスタム・ディレクトリ形式。データのロードとインデックス・制約の作成を並行） |
| **`-1`**（`--single-transaction`） | **1つのトランザクション**で復元（失敗したら全体を取り消す） |
| **`-e`**（`--exit-on-error`） | **エラーで止まる**（既定はエラーを無視して続行し、最後に件数を報告） |
| `-O`・`-x` | 所有者の設定／権限の設定をしない |
| `-F c|d|t` | 形式の指定（通常は自動判別） |

目次の確認（`-l`）。**セクションの順に TOC が並ぶ**（先頭にバージョン・形式のヘッダ）：

```
$ pg_restore -l /tmp/dump/shop.dump
;     dbname: shop
;     TOC Entries: 19
;     Compression: gzip
;     Dump Version: 1.16-0
;     Format: CUSTOM
...
6; 2615 16465 SCHEMA - hr postgres
229; 1259 16466 TABLE hr emp postgres
226; 1259 16430 TABLE public customers postgres
...
3488; 0 16466 TABLE DATA hr emp postgres
3485; 0 16430 TABLE DATA public customers postgres
...
3330; 2606 16473 CONSTRAINT hr emp emp_pkey postgres
3326; 1259 16464 INDEX public orders_cust_idx postgres
3331; 2606 16459 FK CONSTRAINT public orders orders_customer_id_fkey postgres
```

**実機で確かめた復元の挙動**：

```
$ createdb -p 5433 shop_copy
$ pg_restore -p 5433 -d shop_copy /tmp/dump/shop.dump; echo "exit=$?"
exit=0
```

```
$ pg_restore -p 5433 -d shop_copy /tmp/dump/shop.dump; echo "exit=$?"          （2回目：すでにある）
pg_restore: error: could not execute query: ERROR:  schema "hr" already exists
Command was: CREATE SCHEMA hr;
...
pg_restore: error: COPY failed for table "customers": ERROR:  duplicate key value violates unique constraint "customers_pkey"
DETAIL:  Key (customer_id)=(1) already exists.
...
pg_restore: warning: errors ignored on restore: 16
exit=1
```

```
$ pg_restore -p 5433 -d shop_copy --clean --if-exists /tmp/dump/shop.dump; echo "exit=$?"
exit=0
```

- **既存のオブジェクトにぶつかるとエラーになるが、既定では続行**し、最後に `errors ignored on restore: 16` と報告して終了コード 1 を返す。**`--clean --if-exists` を付けると先に消すので、同じ内容を何度でも戻せる**。
- `-e` を付けると最初のエラーで止まる（`pg_restore -d shop_copy -e -1 ...` は最初の `schema "hr" already exists` で終了）。

**部分復元**：

```
$ pg_restore -p 5433 -d shop_copy -t customers /tmp/dump/shop.dump
$ psql -p 5433 -d shop_copy -XAtc "\dt"
public|customers|table|postgres
```

```
$ pg_restore -p 5433 -d shop_copy -s /tmp/dump/shop.dir      （定義だけ）
$ psql -p 5433 -d shop_copy -XAtc "select count(*) from customers"
0
$ pg_restore -p 5433 -d shop_copy -a /tmp/dump/shop.dir      （続けてデータだけ）
$ psql -p 5433 -d shop_copy -XAtc "select count(*) from customers"
3
```

- **`-t customers` は表 `customers` だけ**を戻す（他の表や外部キーは戻らない）。〔観察〕19.0 で `-n hr`（スキーマ `hr`）を指定したとき、**スキーマ `hr` が復元先に無いと** `schema "hr" does not exist` で失敗した（`-n` は «スキーマの中のオブジェクト» を選ぶもので、スキーマ自体の作成は含まれなかった）。
- **`-l` の出力を編集して `-L` に渡す**と、目次から消した項目（例：`FK CONSTRAINT` の行）を除いて復元できる（実機で、外部キーを除いて復元できたことを確認）。

**`-C` で DB ごと復元**（接続先は既存の `postgres` DB。ダンプ元の `shop` を先に削除してから）：

```
$ dropdb -p 5433 shop
$ pg_restore -p 5433 -d postgres -C /tmp/dump/shop.dump; echo "exit=$?"
exit=0
$ psql -p 5433 -d shop -XAtc "select count(*) from orders"
3
```

### psql でプレーンダンプを復元する

```
$ psql -p 5433 -d shop_copy -X -q -f /tmp/dump/shop.sql
```

| オプション | 意味 |
| --- | --- |
| `-f ファイル` | ファイルの SQL を実行 |
| **`-v ON_ERROR_STOP=1`** | **最初のエラーで止める**（既定は**エラーを無視して最後まで流す**） |
| **`-1`**（`--single-transaction`） | **全体を1トランザクション**にする（失敗したら全部取り消し） |

- **psql は既定ではエラーが出ても止まらない**。上のダンプを既存の DB に重ねて流すと、エラーが 15 件出ても最後まで走った（`-v ON_ERROR_STOP=1` を付けると最初の `schema "hr" already exists` で終了）。**確実に復元するなら `ON_ERROR_STOP=1` と `-1` を併用する**のが定石。

> **引っかけ**：`pg_dump -C` で作ったダンプは、**復元先に DB が無くてもよい**（スクリプトが `CREATE DATABASE` して `\connect` する）。`-C` が無いダンプは、**復元先の DB を先に作っておく**。

---

## 4. pg_dumpall

**クラスタ全体**（すべての DB とグローバルオブジェクト）をプレーンテキストの SQL にする。**出力形式は常にテキストで、`-F`（形式指定）は無い**（実機で `pg_dumpall -Fc` は `invalid option -- 'F'`）。したがって**復元は `psql`**。

| オプション | 意味 |
| --- | --- |
| **`-g`**（`--globals-only`） | **ロールと表領域の定義だけ**（DB の中身は出さない） |
| **`-r`**（`--roles-only`） | **ロールだけ** |
| `-t`（`--tablespaces-only`） | 表領域だけ |
| `-f ファイル` | 出力先 |
| `--no-role-passwords` | ロールのパスワードを出力しない |

```
$ pg_dumpall -p 5433 -g
CREATE ROLE alice;
ALTER ROLE alice WITH NOSUPERUSER INHERIT NOCREATEROLE NOCREATEDB LOGIN NOREPLICATION NOBYPASSRLS PASSWORD 'SCRAM-SHA-256$4096:gjqkb/...';
CREATE ROLE olduser;
ALTER ROLE olduser WITH NOSUPERUSER INHERIT NOCREATEROLE NOCREATEDB LOGIN NOREPLICATION NOBYPASSRLS PASSWORD 'md5e9cc12c94afa47e96ecc3561f3191ba0';
CREATE ROLE postgres;
ALTER ROLE postgres WITH SUPERUSER INHERIT CREATEROLE CREATEDB LOGIN REPLICATION BYPASSRLS;
...
$ pg_dumpall -p 5433 | grep -E "^(CREATE DATABASE|\\connect)"
\connect template1
CREATE DATABASE sales WITH TEMPLATE = template0 ENCODING = 'UTF8' LOCALE_PROVIDER = libc LOCALE = 'C.UTF-8';
\connect sales
CREATE DATABASE shop WITH TEMPLATE = template0 ENCODING = 'UTF8' LOCALE_PROVIDER = libc LOCALE = 'C.UTF-8';
\connect shop
```

- **ロールのパスワードは（ハッシュ化された形で）ダンプに入る**（`pg_authid` を読むので、スーパーユーザーの権限が要る）。
- **DB ごとに `pg_dump` 相当を順に実行**する。**DB が多いと全体のスナップショットは一貫しない**（DB ごとのスナップショット）。
- **大きな DB・形式を選びたいとき**は、`pg_dumpall -g` でロールを、**DB ごとに `pg_dump -Fc`** で本体を取る使い分けが定番。

---

## 5. COPY と \copy

**テーブルとファイル（または標準入出力）の間でデータをやりとりする**。バルクのロードや CSV 出力に使う。

| | **`COPY`**（SQL） | **`\copy`**（psql のメタコマンド） |
| --- | --- | --- |
| 実行する場所 | **サーバー**（ファイルはサーバーのファイルシステム） | **クライアント**（ファイルは psql を動かしている側） |
| 必要な権限 | **スーパーユーザー**、または **`pg_read_server_files`／`pg_write_server_files`／`pg_execute_server_program`** ロールのメンバー | **ふつうのユーザー**（表への権限だけ） |
| 実体 | サーバーがファイルを読み書きする | psql がファイルを読み、**`COPY ... FROM/TO STDIN/STDOUT`** でサーバーとやりとりする |
| 終わりの印 | | `COPY 3`（件数） |

```
COPY items TO '/tmp/items.csv' WITH (FORMAT csv, HEADER);
COPY 3
```

```
$ cat /tmp/items.csv
id,name,price,note
1,ペン,100.50,
2,"カンマ,入り",200.00,"引用""符"
3,ノート,,""
```

- **CSV では NULL は «引用符なしの空»、空文字列は `""`**。上の1行目の `note` は NULL、3行目は空文字列。
- **テキスト形式（既定）では、区切りは タブ、NULL は `\N`**。

```
COPY items TO STDOUT;
1	ペン	100.50	\N
2	カンマ,入り	200.00	引用"符
3	ノート	\N	
```

```
COPY items (id, name) TO STDOUT WITH (FORMAT csv, DELIMITER '|', NULL '-');
1|ペン
2|カンマ,入り
3|ノート
COPY (SELECT id, name FROM items WHERE price > 150) TO STDOUT WITH (FORMAT csv);
2,"カンマ,入り"
```

- **`COPY (SELECT ...) TO`** で**問い合わせの結果**をそのまま出力できる（`COPY 表 TO` は表全体）。**`COPY FROM` は表にしか入れられない**（問い合わせは不可）。
- 列を指定できる：`COPY items (id, name) ...`。

| オプション（`WITH (...)`） | 意味 |
| --- | --- |
| `FORMAT` | `text`（既定）・`csv`・`binary` |
| `DELIMITER` | 区切り文字（text は **タブ**、csv は **カンマ**） |
| `NULL` | NULL を表す文字列（text は **`\N`**、csv は **空文字列**） |
| `HEADER` | 先頭に見出し行（読み込みでは**飛ばす**） |
| `QUOTE`・`ESCAPE` | csv の引用符とエスケープ文字（既定はともに `"`） |
| `ENCODING` | ファイルの文字コード |
| `FREEZE`・`DEFAULT`・`ON_ERROR` など | 〔版〕`ON_ERROR ignore` は **17 で追加**（型エラーの行を飛ばす） |

**読み込み**：

```
CREATE TABLE items2 (LIKE items);
COPY items2 FROM '/tmp/items.csv' WITH (FORMAT csv, HEADER);
COPY 3
SELECT id, note IS NULL AS note_is_null, note = '' AS note_empty FROM items2 ORDER BY id;
 id | note_is_null | note_empty
----+--------------+------------
  1 | t            |
  2 | f            | f
  3 | f            | t
(3 rows)
```

**psql の `\copy`（クライアント側）**：

```
\copy items2 FROM '/tmp/items.csv' WITH (FORMAT csv, HEADER)
COPY 3
\copy items2 TO '/tmp/items_client.tsv'
COPY 3
```

**標準入力から**（`COPY ... FROM STDIN` の後にデータの行を書き、**`\.`** で終わる）：

```
COPY items2 FROM STDIN;
9	stdin行	1	n
\.
COPY 1
```

**権限とエラー**：

```
COPY items2 FROM '/tmp/nosuch.csv';
ERROR:  could not open file "/tmp/nosuch.csv" for reading: No such file or directory
HINT:  COPY FROM instructs the PostgreSQL server process to read a file. You may want a client-side facility such as psql's \copy.
```

```
\c shop plain
COPY items TO '/tmp/plain_out.csv';
ERROR:  permission denied to COPY to a file
DETAIL:  Only roles with privileges of the "pg_write_server_files" role may COPY to a file.
HINT:  Anyone can COPY to stdout or from stdin. psql's \copy command also works for anyone.
\copy items TO '/tmp/plain_out.csv'
COPY 3
```

- 一般ユーザーは**サーバー側ファイルへの `COPY` が拒否される**が、**`\copy` は使える**。**標準入出力（`STDIN`／`STDOUT`）なら一般ユーザーも `COPY` できる**。
- **サーバー側ファイルの読み書きはサーバーの OS ユーザー（`postgres`）の権限**で行われる。パスは**サーバーから見たパス**。
- 型エラーがあると、**既定ではその `COPY` 全体が失敗**（1行目が数値でなければ全部取り消し）：

```
COPY items2 FROM STDIN WITH (FORMAT csv);
1,a,b,c
oops
\.
ERROR:  invalid input syntax for type numeric: "b"
CONTEXT:  COPY items2, line 1, column price: "b"
```

- 〔版〕17 以降は **`ON_ERROR ignore`** で型が合わない行を飛ばせる：

```
COPY items2 FROM STDIN WITH (FORMAT csv, ON_ERROR ignore);
1,a,xx,c
5,ok,1.5,z
\.
NOTICE:  1 row was skipped due to data type incompatibility
COPY 1
```

- **`COPY ... TO PROGRAM 'コマンド'`** で出力を外部コマンドへ渡せる（`pg_execute_server_program` が要る）：

```
COPY items TO PROGRAM 'gzip > /tmp/items.gz';
COPY 3
```

> **引っかけ**：**`COPY` はテーブルの内容だけ**を扱い、**表の定義（DDL）は含まない**。バックアップとしては `pg_dump` が代わりにならない。**`pg_dump` のプレーン出力の中身が `COPY ... FROM stdin`**（2 節）。

---

## 6. ファイルシステムレベルのバックアップ

**PGDATA のファイルをそのままコピー**する（`tar`・`cp`・`rsync`・ストレージのスナップショット）。**一貫した内容にするには、サーバーを止めておく**のが基本。

```
$ pg_ctl -D /tmp/pgdemo stop
waiting for server to shut down.... done
server stopped
$ tar -C /tmp -czf /tmp/offline_backup.tar.gz pgdemo
$ pg_ctl -D /tmp/pgdemo -o "-p 5433" -l /tmp/pgdemo/log.txt start
waiting for server to start.... done
server started
```

| 注意 | 内容 |
| --- | --- |
| **クラスタ全体をコピーする** | 一部のデータベースやテーブルのファイルだけをコピーして戻すことはできない（コミット状態の `pg_xact` などが全体で一組のため） |
| **停止して取る** | 稼働中のコピーは**不整合**になる。止められないなら、ファイルシステムの**一貫したスナップショット**（全ファイルを同時点で）か、`pg_basebackup`／低レベル API を使う |
| **同じメジャーバージョン・同じ OS・アーキテクチャ** にしか戻せない | |
| **表領域がある場合**は、そのディレクトリも一緒に | `pg_tblspc` のリンク先 |
| **WAL も一緒に**（スナップショットなら PGDATA と WAL が同じスナップショットに入っていること） | |

- **サーバーが動いている間のファイルコピーは、そのままでは使えない**（コピーの途中でファイルが変わる）。ただし、**後で WAL を再生して整合を取る**前提の方法が、次に説明する **WAL アーカイブ＋ベースバックアップ**。

---

## 7. WAL とアーカイブ

**WAL（Write-Ahead Log、先行書き込みログ）**：データファイルを変更する**前に**、変更の内容を先にログに書く仕組み。クラッシュ時は、最後のチェックポイント以降の WAL を**再生（redo）**して整合を取る。WAL は **`pg_wal`** にあり、**1ファイルが既定 16MB（WAL セグメント）**で、ファイル名は 24 桁の16進（タイムライン・ログ番号・セグメント番号）。

```
$ ls /tmp/pgdemo/pg_wal
000000010000000000000001  archive_status  summaries
```

**WAL アーカイブ**：**満杯になった WAL セグメントを別の場所に保管する**。ベースバックアップと組み合わせて、**任意の時点まで戻す（PITR）**ために使う。

| パラメータ | 内容 |
| --- | --- |
| **`wal_level`** | WAL に出す情報の量：`minimal`・**`replica`（既定）**・`logical`。**アーカイブとレプリケーションは `replica` 以上が必要** |
| **`archive_mode`** | **`off`（既定）・`on`・`always`**。**変更には再起動が要る**（postmaster） |
| **`archive_command`** | **WAL セグメントを保管する外部コマンド**。**`%p`＝ファイルのパス、`%f`＝ファイル名**。**成功は終了コード 0**（0 以外は失敗として**再試行**される）。`sighup` |
| `archive_timeout` | **この秒数が経つと、まだ満杯でなくても WAL を切り替えて**アーカイブする（既定 0＝無効） |
| `max_wal_senders` | `pg_basebackup` やスタンバイの接続の上限（既定 10） |

`archive_command` の例：**上書きを防ぐ**書き方（同名のファイルがあれば失敗させる）。

```
archive_command = 'test ! -f /tmp/arch/%f && cp %p /tmp/arch/%f'
```

```
$ psql -X -p 5433 -c "ALTER SYSTEM SET archive_mode = on" -c "ALTER SYSTEM SET archive_command = 'test ! -f /tmp/arch/%f && cp %p /tmp/arch/%f'"
$ pg_ctl -D /tmp/pgdemo restart -l /tmp/pgdemo/log.txt -o "-p 5433"
$ psql -X -p 5433 -Atc "show archive_mode; show archive_command"
on
test ! -f /tmp/arch/%f && cp %p /tmp/arch/%f
```

- **`archive_mode` を変えると再起動が要る**が、**`archive_command` だけなら reload でよい**。
- **`pg_switch_wal()`** で現在の WAL セグメントを強制的に切り替えて、アーカイブさせられる。**`pg_stat_archiver`** でアーカイブの状況（成功・失敗の回数）を見る。

```
SELECT pg_switch_wal();
 pg_switch_wal
---------------
 0/0D00F3F8
$ ls /tmp/arch
00000001000000000000000B
00000001000000000000000C
00000001000000000000000C.00000028.backup
00000001000000000000000D
SELECT archived_count, last_archived_wal, failed_count FROM pg_stat_archiver;
 archived_count |    last_archived_wal     | failed_count
----------------+--------------------------+--------------
              4 | 00000001000000000000000D |            0
```

- アーカイブ先に **`.backup` という履歴ファイル**（ベースバックアップの開始・終了位置）も入る（10 節）。
- **アーカイブが失敗し続けると、WAL が `pg_wal` に溜まってディスクが埋まる**。`archive_command` の失敗は `failed_count` とサーバーログで気づける。

---

## 8. pg_basebackup

**稼働中のサーバーから、クラスタ全体の物理バックアップ（ベースバックアップ）を取る**付属ツール。**レプリケーション接続**（`pg_hba.conf` の `replication` 行と、`REPLICATION` 属性か `pg_basebackup` 用のロール）で、サーバーからデータをストリームで受け取る。

| オプション | 意味 |
| --- | --- |
| **`-D DIR`**（`--pgdata`） | **出力先**。**空のディレクトリ**（空でないと拒否：`directory "/tmp/bk_plain" exists but is not empty`） |
| **`-F p|t`**（`--format`） | **`p`（既定）＝プレーン（PGDATA そのもの）**、**`t`＝tar** |
| **`-X 方式`**（`--wal-method`） | **バックアップ中の WAL の扱い**：**`stream`**（並行して WAL を受け取る。**既定**）・**`fetch`**（最後にまとめて取る。`wal_keep_size` が足りないと失敗）・**`none`**（含めない。**アーカイブから WAL を取る前提**） |
| **`-c fast|spread`** | **チェックポイントを即座に行う**（`fast`）か、負荷を抑えてゆっくり（`spread`、既定） |
| `-P` / `-v` | 進捗／詳細表示 |
| **`-z`**・**`-Z 方式`** | 圧縮（tar 形式） |
| **`-R`**（`--write-recovery-conf`） | **スタンバイ用の設定を書く**：`standby.signal` と、`postgresql.auto.conf` の **`primary_conninfo`** |
| **`-T 旧=新`**（`--tablespace-mapping`） | **表領域の配置先を変える**（プレーン形式。**同じ場所に書くと元の表領域と衝突する**） |
| `-l ラベル` / `-r 速度` / `-S スロット` / `-C` | バックアップのラベル／転送速度の上限／レプリケーションスロット／スロットの作成 |
| `--no-manifest`・`--manifest-checksums` | バックアップマニフェスト（`backup_manifest`）を省く／チェックサム方式 |
| 〔版〕`-i`（`--incremental`） | **17 で追加**：増分バックアップ |

```
$ pg_basebackup -p 5433 -D /tmp/bk_plain -Fp -X stream -c fast -P -v -T /tmp/ts1=/tmp/bk_ts1
pg_basebackup: initiating base backup, waiting for checkpoint to complete
pg_basebackup: checkpoint completed
pg_basebackup: write-ahead log start point: 0/07000028 on timeline 1
pg_basebackup: starting background WAL receiver
pg_basebackup: created temporary replication slot "pg_basebackup_1209"
...
pg_basebackup: write-ahead log end point: 0/07000128
pg_basebackup: waiting for background process to finish streaming ...
pg_basebackup: syncing data to disk ...
pg_basebackup: renaming backup_manifest.tmp to backup_manifest
pg_basebackup: base backup completed
```

```
$ ls /tmp/bk_plain
backup_label  backup_manifest  base  global  pg_commit_ts  ...  pg_wal  pg_xact  postgresql.auto.conf  postgresql.conf
$ cat /tmp/bk_plain/backup_label
START WAL LOCATION: 0/07000028 (file 000000010000000000000007)
CHECKPOINT LOCATION: 0/07000080
BACKUP METHOD: streamed
BACKUP FROM: primary
START TIME: 2026-12-10 14:07:31 UTC
LABEL: pg_basebackup base backup
START TIMELINE: 1
$ ls -l /tmp/bk_plain/pg_tblspc/        （権限・所有者・日付の列は省略して名前と向き先だけ示す）
16860 -> /tmp/bk_ts1
$ ls /tmp/bk_plain/pg_wal
000000010000000000000007  archive_status  summaries
$ pg_verifybackup /tmp/bk_plain
backup successfully verified
```

- 表領域があるプレーン形式で `-T` を付けないと、**元の表領域と同じパスに書こうとして失敗**し、出力先のディレクトリも消える（`directory "/tmp/ts1" exists but is not empty` → `removing data directory`）。
- **tar 形式（`-Ft`）では、`base.tar`（`-z` なら `base.tar.gz`）・表領域ごとの `OID.tar`・（`-X stream` なら）`pg_wal.tar`・`backup_manifest`** ができる。**表領域があると `base.tar` の中に `backup_label` と `tablespace_map` が入る**（実機：`tablespace_map` の中身は `16870 /tmp/ts9`、つまり «表領域の OID と元のディレクトリ»）。
- **`-X stream` なら、そのバックアップだけで起動できる**（必要な WAL が `pg_wal` に入っている）。`-X none` なら、起動するには**アーカイブされた WAL が必要**。
- **`pg_verifybackup`** で、バックアップマニフェストを使い**バックアップが壊れていないか**を検査できる。

**`-R`（スタンバイ用）**：

```
$ pg_basebackup -p 5433 -D /tmp/bk_r -R -X stream -c fast -T /tmp/ts1=/tmp/bk_ts1r
$ ls /tmp/bk_r | grep -E "signal|auto"
postgresql.auto.conf
standby.signal
$ cat /tmp/bk_r/postgresql.auto.conf
# Do not edit this file manually!
# It will be overwritten by the ALTER SYSTEM command.
primary_conninfo = 'user=postgres passfile=''/var/lib/postgresql/.pgpass'' channel_binding=prefer port=5433 sslmode=prefer ...'
```

- **`standby.signal`** があるとスタンバイとして起動する（10 章）。

---

## 9. ポイントインタイムリカバリ（PITR）

**ベースバックアップ ＋ WAL アーカイブを使い、過去の任意の時点へデータベースを戻す**。**誤って表を削除した**ときに、削除の直前まで戻す、といった用途。

### 手順

1. **事前**：`wal_level = replica` 以上、`archive_mode = on`、`archive_command` を設定（7 節）。**ベースバックアップを定期的に取る**（8 節）。
2. **障害が起きたら**サーバーを停止する。
3. **壊れた PGDATA を退避または削除**し、**ベースバックアップを戻す**（`pg_wal` の古いファイルは使わない。必要な WAL はアーカイブから取る）。
4. **復旧の設定**を書く（`postgresql.conf` または `postgresql.auto.conf`）：**`restore_command`**（アーカイブから WAL を取り出すコマンド）と**復旧目標**。
5. PGDATA に **`recovery.signal`** ファイルを置く。
6. サーバーを**起動**する。WAL を再生し、目標に達すると終了する。
7. **データを確認**して問題なければ、**`ALTER SYSTEM RESET` や設定の削除**をして通常の運用へ（`recovery.signal` は昇格のときに自動で消える）。

| パラメータ | 内容 |
| --- | --- |
| **`restore_command`** | **アーカイブから WAL を取り出す**コマンド。**`%f`＝ファイル名、`%p`＝コピー先のパス**。例：`cp /tmp/arch/%f %p` |
| **`recovery_target_time`** | **この時刻まで**戻す（タイムスタンプ） |
| `recovery_target_xid` | **このトランザクション ID まで** |
| `recovery_target_lsn` | **この LSN まで** |
| **`recovery_target_name`** | **`pg_create_restore_point('名前')` で打った名前の位置まで** |
| **`recovery_target = 'immediate'`** | **整合性が取れた時点で止める**（ベースバックアップの終了直後。**これだけが指定できる値**） |
| **`recovery_target_inclusive`** | 目標を**含めるか**（既定 `on`＝目標の直後まで、`off`＝目標の直前まで） |
| **`recovery_target_action`** | **目標に達したら何をするか**：**`pause`（既定）**・`promote`・`shutdown` |
| `recovery_target_timeline` | どのタイムラインに沿って復旧するか（既定 `latest`） |
| `archive_cleanup_command`・`recovery_end_command` | 再起動ポイントごと／復旧の終わりに実行するコマンド |

- **復旧目標（`recovery_target_*`）は同時に1つだけ**指定できる。複数あるとエラーになる（12 以降）。
- **`recovery.signal`**（アーカイブリカバリ／PITR）と **`standby.signal`**（スタンバイ）の違い：`recovery.signal` は**目標まで進めたら通常の（書き込み可能な）サーバーになる**。`standby.signal` は**スタンバイとして動き続ける**。**両方あると `standby.signal` が優先**される〔補足：優先の仕様は公式の説明による。今回は実行していない〕。

### 実機で PITR を再現する

1. ベースバックアップを取る（`pg_basebackup -D /tmp/base1 -Fp -X stream -c fast`）。
2. 表 `pitr_t` に **1 行（基準点より前）** を入れ、**基準時刻 T1 を取得**する。
3. **T1 の後で**行を足し、その後 **`DROP TABLE orders CASCADE`（誤操作）**。`pg_switch_wal()` でアーカイブ。
4. ベースバックアップを新しいディレクトリへコピーし、復旧の設定を書いて起動する。

```
$ psql -X -p 5433 -d shop -Atc "select to_char(now(), 'YYYY-MM-DD HH24:MI:SS.US TZH') as t1" | tee /tmp/t1.txt
2026-12-10 16:42:11.390756 +00
$ psql -X -p 5433 -d shop -c "INSERT INTO pitr_t(id, note) VALUES (3,'基準点より後（誤操作の前）')" -c "DROP TABLE orders CASCADE" -c "SELECT pg_switch_wal()"
```

```
$ cp -a /tmp/base1 /tmp/pitr1
$ tail -5 /tmp/pitr1/postgresql.auto.conf
port = 5434
archive_mode = off
restore_command = 'cp /tmp/arch/%f %p'
recovery_target_time = '2026-12-10 16:42:11.390756 +00'
recovery_target_action = 'promote'
$ touch /tmp/pitr1/recovery.signal
$ pg_ctl -D /tmp/pitr1 -l /tmp/pitr1/log.txt start
```

（`port`・`archive_mode = off` は、元のサーバーと同じ場所で動かさないための実験用の設定。）復旧のログ：

```
LOG:  restored log file "00000001000000000000000C" from archive
LOG:  starting point-in-time recovery to 2026-12-10 16:42:11.390756+00
LOG:  restored log file "00000001000000000000000D" from archive
LOG:  database system is ready to accept read-only connections
LOG:  recovery stopping before commit of transaction 945, time 2026-12-10 16:42:15.061026+00
LOG:  redo done at 0/0D000F70 system usage: CPU: user: 0.00 s, system: 0.00 s, elapsed: 0.01 s
LOG:  selected new timeline ID: 2
LOG:  archive recovery complete
LOG:  database system is ready to accept connections
```

```
$ psql -X -p 5434 -d shop -c "select id, note from pitr_t order by id" -c "select to_regclass('orders')" -c "select pg_is_in_recovery()"
 id |     note
----+--------------
  1 | base前
  2 | 基準点より前
(2 rows)

 to_regclass
-------------
 orders
(1 row)

 pg_is_in_recovery
-------------------
 f
(1 row)
```

- **T1 より後のコミット（行 3 と `DROP TABLE`）は再生されず**、`orders` 表が残っている。`recovery stopping before commit of transaction 945` は **T1 の後の最初のコミット**の直前で止まったという意味。
- **復旧が終わると新しいタイムライン（ID 2）が作られ**、`00000002.history` が生まれる。**以前のタイムライン（1）の WAL と混ざらないように**するための仕組み。

```
$ ls /tmp/pitr1/pg_wal
00000001000000000000000D  00000002000000000000000D  00000002000000000000000E  00000002.history  archive_status  summaries
$ cat /tmp/pitr1/pg_wal/00000002.history
1	0/0D000F70	before 2026-12-10 16:42:15.061026+00
```

**復旧目標の別の指定**：**名前つき復元ポイント**と **`recovery_target_action = 'pause'`**。

```
SELECT pg_create_restore_point('before_cleanup');
 pg_create_restore_point
-------------------------
 0/10001150
```

```
recovery_target_name = 'before_cleanup'
recovery_target_action = 'pause'
```

```
LOG:  recovery stopping at restore point "before_cleanup", time 2026-12-10 16:43:22.25718+00
LOG:  pausing at the end of recovery
$ psql -X -p 5436 -d shop -Atc "select pg_is_in_recovery(), pg_get_wal_replay_pause_state()"
t|paused
$ psql -X -p 5436 -d shop -c "insert into pitr_t(id) values (99)"
ERROR:  cannot execute INSERT in a read-only transaction
$ psql -X -p 5436 -d shop -Atc "select pg_wal_replay_resume()"
$ psql -X -p 5436 -d shop -Atc "select pg_is_in_recovery()"
f
$ psql -X -p 5436 -d shop -c "insert into pitr_t(id) values (99)"
INSERT 0 1
```

- **`pause`（既定）では、目標に達したところで読み取り専用で止まる**。**データを確認し、よければ `pg_wal_replay_resume()`（昇格）**。まだ戻しすぎ・足りないなら、**目標を変えて再度やり直す**（`pause` のうちは書き込めない）。
- 〔版〕**recovery.conf は PostgreSQL 12 で廃止**：設定は `postgresql.conf` に移り、**`recovery.signal`／`standby.signal`** で復旧／スタンバイを切り替える。**`recovery.conf` というファイルが残っていると、12 以降のサーバーは起動しない**（リリースノート）。**`trigger_file` は `promote_trigger_file` に改名され、16 で削除された**（昇格は `pg_ctl promote` か `pg_promote()`）。**`standby_mode` も削除**された。

> **引っかけ**：**PITR に必要なのは «ベースバックアップ＋ WAL アーカイブ»**。`pg_dump` のダンプでは PITR できない。**ベースバックアップを取った時点より前へは戻せない**。

---

## 10. 低レベル API による非排他的バックアップ（pg_backup_start/stop・旧 pg_start_backup/stop）

`pg_basebackup` を使わず、**自分でファイルをコピーする**物理バックアップ。**スナップショットやストレージ機能を使いたいとき**に使う。

**手順**：

1. **`pg_backup_start('ラベル')`**（旧 `pg_start_backup`）を実行 → チェックポイントが行われ、**バックアップの開始位置（LSN）**が返る。
2. **PGDATA をコピー**する（`tar` など。`postmaster.pid`・`pg_wal` の中身は不要）。**この間、`pg_backup_start` を実行した接続を閉じない**。
3. **`pg_backup_stop()`**（旧 `pg_stop_backup`）を実行 → **終了位置（LSN）・`backup_label` の内容・`tablespace_map` の内容**を返す。
4. **返された `backup_label`（と `tablespace_map`）の内容を、コピー先のバックアップに `backup_label`（`tablespace_map`）という名前のファイルとして書く**。**PGDATA の中のファイルをコピーするのではなく、関数が返した内容を使う**。
5. バックアップ時に必要な WAL を**アーカイブで確保**する（`pg_backup_stop` は、アーカイブ有効なら **«必要な WAL がすべてアーカイブされるまで待つ»**）。

**非排他的**＝ `backup_label` を PGDATA に書かず、**関数の戻り値として返す**方式。古い**排他的（exclusive）バックアップ**は `backup_label` を PGDATA に書き込み、途中でサーバーが落ちると**起動しなくなる**危険があった。

実機（PostgreSQL 19.0）：**1つの psql セッションの中で**開始 → コピー → 終了する。

```
SELECT pg_backup_start('lowlevel', true);
 pg_backup_start
-----------------
 0/0F000028
(1 row)

\! tar -C /tmp/pgdemo --exclude=postmaster.pid --exclude='pg_wal/*' --exclude=log.txt -cf /tmp/lowlevel.tar .

SELECT * FROM pg_backup_stop(true) \gset
NOTICE:  all required WAL segments have been archived
\echo lsn = :lsn
lsn = 0/0F000160
```

（`\gset` が列 `lsn`・`labelfile`・`spcmapfile` を psql の変数にする。`labelfile` の内容を `backup_label` というファイルに書いた。）

```
$ cat /tmp/backup_label.out
START WAL LOCATION: 0/0F000028 (file 00000001000000000000000F)
CHECKPOINT LOCATION: 0/0F000080
BACKUP METHOD: streamed
BACKUP FROM: primary
START TIME: 2026-12-10 16:42:53 UTC
LABEL: lowlevel
START TIMELINE: 1
```

- `pg_backup_start(label, fast)` の第2引数 **`fast = true`** は、**チェックポイントを即座に行う**（`false` は負荷を抑えてゆっくり）。
- **表領域が無いとき `spcmapfile` は空**（実機で長さ 0）。表領域があれば `tablespace_map` の内容が返る。

**復元**：コピーを展開し、**`backup_label` を置き、`recovery.signal` と `restore_command` を設定**して起動する。

```
$ tar -C /tmp/pitr2 -xf /tmp/lowlevel.tar
$ cp /tmp/backup_label.out /tmp/pitr2/backup_label
$ printf "port = 5435\narchive_mode = off\nrestore_command = 'cp /tmp/arch/%%f %%p'\nrecovery_target = 'immediate'\nrecovery_target_action = 'promote'\n" >> /tmp/pitr2/postgresql.auto.conf
$ touch /tmp/pitr2/recovery.signal
$ pg_ctl -D /tmp/pitr2 -l /tmp/pitr2/log2.txt start
```

```
LOG:  starting backup recovery with redo LSN 0/0F000028, checkpoint LSN 0/0F000080, on timeline ID 1
LOG:  restored log file "00000001000000000000000F" from archive
LOG:  consistent recovery state reached at 0/0F000160
LOG:  recovery stopping after reaching consistency
LOG:  archive recovery complete
LOG:  database system is ready to accept connections
$ ls /tmp/pitr2 | grep -E "backup_label|signal"
backup_label.old
$ psql -X -p 5435 -d shop -Atc "select count(*) from pitr_t"
3
```

- 復旧が終わると **`backup_label` は `backup_label.old` に改名**され、`recovery.signal` は消える。
- **`recovery_target = 'immediate'`** で、**バックアップが整合した時点（`consistent recovery state`）で復旧を止めた**。

### 旧名（PostgreSQL 14 以前）と 15 以降

実機 PostgreSQL 14.25（公式 Docker イメージ `postgres:14`）。新しい名前の関数は 14 には無く、**旧名の関数が動く**。

```
SELECT pg_backup_start('x');
ERROR:  function pg_backup_start(unknown) does not exist
SELECT pg_start_backup('x');                       -- 排他的バックアップ（引数1つ）
 0/2000028
$ cat $PGDATA/backup_label
START WAL LOCATION: 0/2000028 (file 000000010000000000000002)
CHECKPOINT LOCATION: 0/2000060
BACKUP METHOD: pg_start_backup                      ← 排他的。データディレクトリに backup_label が残る
BACKUP FROM: primary
START TIME: 2026-12-10 17:13:43 UTC
LABEL: x
START TIMELINE: 1
SELECT pg_start_backup('y');
ERROR:  a backup is already in progress
HINT:  Run pg_stop_backup() and try again.
SELECT * FROM pg_stop_backup();
NOTICE:  WAL archiving is not enabled; you must ensure that all required WAL segments are copied through other means to complete the backup
 0/2000100                                          ← backup_label は消える
SELECT pg_stop_backup();
ERROR:  exclusive backup not in progress
```

```
SELECT pg_start_backup('nonexcl', true, false);     -- 第3引数 false ＝ 非排他的
 0/3000028                                          ← backup_label は作られない
SELECT pg_start_backup('second', true, false);
ERROR:  a backup is already in progress in this session
SELECT pg_is_in_backup();                           → f   （排他的バックアップだけを数える）
SELECT * FROM pg_stop_backup(false, true) \gset     -- 同じセッションで呼ぶ
 lsn = 0/3000100
 labelfile = START WAL LOCATION: 0/3000028 (file 000000010000000000000003) …
             BACKUP METHOD: streamed                ← 非排他的
 spcmapfile = （空）
SELECT pg_stop_backup(false, true);
ERROR:  non-exclusive backup is not in progress
HINT:  Did you mean to use pg_stop_backup('t')?
```

| 14 以前 | 15 以降 |
| --- | --- |
| `pg_start_backup(label [, fast [, exclusive]])` | `pg_backup_start(label [, fast])` |
| `pg_stop_backup()`（排他的）／`pg_stop_backup(false [, wait_for_archive])`（非排他的） | `pg_backup_stop([wait_for_archive])` |
| **排他的バックアップが既定**（データディレクトリに `backup_label`。クラッシュすると起動時に混乱する） | **排他的バックアップは廃止**（非排他的だけ） |

- 〔版〕**排他的バックアップの廃止と関数名の変更は 15**（15 のリリースノート）。**試験範囲には旧名が載っているので、旧名と新名を対応づけて覚える**。
- 非排他的は **開始したセッションを維持したまま** `pg_stop_backup(false)`（新名では `pg_backup_stop()`）を呼び、**戻り値の `labelfile` と `spcmapfile` を自分で `backup_label`・`tablespace_map` として保存**する。

### 14 での復旧設定

```
$ pg_basebackup -h /tmp -p 5441 -D /tmp/b14 -X stream -c fast       -- backup_manifest も作られる
$ printf "restore_command = 'cp /tmp/arch14/%f %p'\n" > /tmp/r14/recovery.conf
$ pg_ctl -D /tmp/r14 start
FATAL:  using recovery command file "recovery.conf" is not supported         ← 12 以降は起動しない
$ rm /tmp/r14/recovery.conf; touch /tmp/r14/recovery.signal
（postgresql.conf に restore_command、recovery_target = 'immediate'、recovery_target_action = 'promote'）
LOG:  starting point-in-time recovery to earliest consistent point
LOG:  consistent recovery state reached at 0/2000100
LOG:  recovery stopping after reaching consistency
LOG:  archive recovery complete
SELECT pg_is_in_recovery(), count(*) FROM t;   → f | 1
$ pg_basebackup -h /tmp -p 5441 -D /tmp/s14 -R -X stream -c fast;  ls /tmp/s14 | grep signal
standby.signal                                       ← -R で作られる
SHOW wal_level;   → replica        SHOW archive_mode;   → off
SHOW recovery_target_action;   → pause
SHOW data_checksums;   → off       SHOW log_checkpoints;   → off
```

- 〔版〕**14 でも `recovery.conf` は使えない**（12 で廃止。リリースノート）。**スタンバイは `standby.signal`、アーカイブ復旧は `recovery.signal`**、設定は `postgresql.conf` へ。
- 14 でも **`recovery_target_action` の既定は `pause`**、`wal_level` の既定は `replica`、チェックサムは既定で無効（`initdb` の出力 `Data page checksums are disabled.`）。

---

## 11. backup_label と tablespace_map

| ファイル | 内容 | いつできるか |
| --- | --- | --- |
| **`backup_label`** | **バックアップの開始位置（START WAL LOCATION）・チェックポイントの位置・ラベル・開始時刻・方式（`streamed` など）** | `pg_basebackup` がバックアップに入れる（プレーン形式では PGDATA に、tar 形式では `base.tar` の中に）／**`pg_backup_stop` が返す内容を自分で書く** |
| **`tablespace_map`** | **表領域の OID と、元のディレクトリの対応**（`pg_tblspc` のシンボリックリンクを復元するため） | `pg_basebackup` が **tar 形式で**入れる／**`pg_backup_stop` が返す内容を自分で書く**。**表領域が無ければ作られない** |

- **`backup_label` があると、サーバーは «バックアップからの復旧» と判断して、そこに書かれた開始位置から WAL を再生**する。無いと、クラッシュ回復と同じ扱いで、バックアップが**壊れた状態で起動**する恐れがある。
- **`pg_basebackup` のプレーン形式のバックアップは、`backup_label` を含む**（8 節）。表領域は `pg_tblspc` のシンボリックリンクで復元され、`tablespace_map` が要らない（実機で `tablespace_map` は作られず、`pg_tblspc/16860 -> /tmp/bk_ts1` のリンクができた）。
- **誤って `backup_label` を消した・残したまま通常起動する**と、復旧位置を誤って**データを失う**ことがある（公式ドキュメントが注意している）〔補足：今回は再現していない〕。

---

## 12. 判断の型（まとめ）

| 問われ方 | まず疑う答え |
| --- | --- |
| 1つの DB の論理バックアップ | **`pg_dump`** |
| クラスタ全体・ロール・表領域の論理バックアップ | **`pg_dumpall`**（ロールだけなら `-g`／`-r`） |
| プレーン形式のダンプを復元 | **`psql`**（`pg_restore` は不可） |
| カスタム／ディレクトリ／tar を復元 | **`pg_restore`** |
| 並列でダンプ | **`pg_dump -Fd -j N`**（ディレクトリ形式のみ） |
| 並列で復元 | **`pg_restore -j N`** |
| 一部の表だけ復元 | `pg_restore -t`（アーカイブ形式）。**`-l`／`-L` で目次を編集** |
| 復元先の DB を作りながら戻す | `pg_restore -C`（`pg_dump -C` のダンプ） |
| 復元中のエラーで止める | `pg_restore -e`／`psql -v ON_ERROR_STOP=1`。全部取り消すなら **`-1`** |
| サーバー側ファイル／クライアント側ファイルへの出し入れ | **`COPY`**（スーパーユーザーまたは専用ロール）／**`\copy`** |
| 稼働中の物理バックアップ（ツール） | **`pg_basebackup`** |
| 稼働中の物理バックアップ（自分でコピー） | **`pg_backup_start()`／`pg_backup_stop()`**（≤14 は `pg_start_backup()`／`pg_stop_backup()`） |
| 時点復旧（PITR）に必要なもの | **ベースバックアップ ＋ WAL アーカイブ**（`archive_mode`・`archive_command`・`restore_command`） |
| PITR を始めるための印 | PGDATA に **`recovery.signal`** |
| PITR の目標 | `recovery_target_time`／`_xid`／`_lsn`／`_name`／`'immediate'`（**1つだけ**） |
| 目標に達したときの動作の既定 | **`pause`** |
| バックアップの開始位置を記録するファイル | **`backup_label`** |
| 12 以降で廃止されたファイル | **`recovery.conf`** |

---

## 事実と出典

| 事実 | 出典 |
| --- | --- |
| バックアップの種類（SQL ダンプ・ファイルシステムレベル・連続アーカイブと PITR） | <https://www.postgresql.org/docs/19/backup.html> |
| `pg_dump` の形式・オプション・`-j` はディレクトリ形式のみ・`-C`・`--restrict-key` | <https://www.postgresql.org/docs/19/app-pgdump.html> |
| `pg_restore` のオプション（`-l`・`-L`・`-j`・`-C`・`-c`・`-1`・`-e`・`-d` と `-f` の併用不可） | <https://www.postgresql.org/docs/19/app-pgrestore.html> |
| `pg_dumpall`（テキスト形式のみ・`-g`・`-r`） | <https://www.postgresql.org/docs/19/app-pg-dumpall.html> |
| SQL ダンプ（psql でのリストア・`ON_ERROR_STOP`・`-1`） | <https://www.postgresql.org/docs/19/backup-dump.html> |
| `COPY` の構文とオプション・権限 | <https://www.postgresql.org/docs/19/sql-copy.html> |
| psql の `\copy` | <https://www.postgresql.org/docs/19/app-psql.html> |
| ファイルシステムレベルのバックアップ（停止・クラスタ全体） | <https://www.postgresql.org/docs/19/backup-file.html> |
| 連続アーカイブ（WAL アーカイブ・`archive_command`・低レベル API・`backup_label`・`tablespace_map`・PITR） | <https://www.postgresql.org/docs/19/continuous-archiving.html> |
| WAL のパラメータ（`wal_level`・`archive_mode`・`archive_command`・`restore_command`・`recovery_target_*`） | <https://www.postgresql.org/docs/19/runtime-config-wal.html> |
| `pg_basebackup`・`pg_verifybackup` | <https://www.postgresql.org/docs/19/app-pgbasebackup.html> ・ <https://www.postgresql.org/docs/19/app-pgverifybackup.html> |
| バックアップ制御関数（`pg_backup_start`・`pg_backup_stop`・`pg_switch_wal`・`pg_create_restore_point`） | <https://www.postgresql.org/docs/19/functions-admin.html> |
| 12 で `recovery.conf` を廃止し `recovery.signal`／`standby.signal` に | <https://www.postgresql.org/docs/12/release-12.html> |
| 15 で排他的バックアップの廃止と `pg_start_backup`→`pg_backup_start` の改名 | <https://www.postgresql.org/docs/15/release-15.html> |
| 17 で `pg_basebackup` の増分バックアップ・`COPY ON_ERROR` | <https://www.postgresql.org/docs/17/release-17.html> |
| 実機の出力（本章のコマンドと結果すべて） | PostgreSQL 19.0（公式 Docker イメージ）で実行。旧名は PostgreSQL 14 で実行 |
