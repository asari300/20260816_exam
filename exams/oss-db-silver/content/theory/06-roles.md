---
title: 起動・停止・ロール・権限（pg_ctl・シグナル・CREATE ROLE・GRANT/REVOKE・スキーマ）
order: 6
field: 起動・停止・ロール・権限
desc: サーバーの停止モード（smart/fast/immediate）・リロード・セッションの中断・ロールの作成と属性・メンバーシップ（INHERIT/SET）・GRANT/REVOKE・PUBLIC・既定権限・事前定義ロール・スキーマと search_path・行レベルセキュリティ
---

# 起動・停止・ロール・権限（pg_ctl・シグナル・CREATE ROLE・GRANT/REVOKE・スキーマ）

試験範囲 **S2.5「運用管理」系のうち、サーバーの起動・停止とロール・権限**に関する項目（S2.5 の重要度 7 のうち、この章に半分の **3.5**。全体の **3.5%**）。`pg_ctl` の停止モードの違い、ロールの属性、`GRANT`／`REVOKE` の対象と書式がよく問われる。コマンドラインツール（`createuser` など）は 03 章、`pg_hba.conf` は 04 章。

| 試験範囲の項目（番号と用語だけ） | この章の節 |
| --- | --- |
| サーバーの起動・停止（`pg_ctl`・シグナル） | 1・2 |
| 接続の中断（`pg_cancel_backend`・`pg_terminate_backend`） | 3 |
| ロールの作成・属性・メンバーシップ | 4・5 |
| 権限の付与と取り消し（`GRANT`／`REVOKE`） | 6・7 |
| スキーマ・`search_path` | 8 |
| 行レベルセキュリティ | 9 |

実機は PostgreSQL 19.0。**15 で `public` スキーマの既定権限が変わった**（8 節）ので、旧版の挙動は 14 で確かめた結果と並べる。

---

## 1. pg_ctl の停止モード

```
pg_ctl stop [-D データ領域] [-m smart|fast|immediate] [-t 秒] [-W]
```

| モード | シグナル | 新規接続 | 既存セッション | 次の起動 |
| --- | --- | --- | --- | --- |
| **smart** | **SIGTERM** | **拒否** | **終わるのを待つ**（全員が切断するまで終了しない） | そのまま起動 |
| **fast**（**既定**） | **SIGINT** | 拒否 | **実行中のトランザクションを中断（ロールバック）して切断** | そのまま起動（チェックポイントを書いてから止まる） |
| **immediate** | **SIGQUIT** | 拒否 | **即座にプロセスを終了**（チェックポイントなし） | **クラッシュ回復（WAL の再生）が走る** |

**実機の挙動**（19.0）：

```
$ (psql -X -p 5433 -d shop -c "select pg_sleep(30)" &)
$ pg_ctl -D /tmp/pgdemo stop -m smart -t 3
waiting for server to shut down...... failed
pg_ctl: server does not shut down
HINT: The "-m fast" option immediately disconnects sessions rather than
waiting for session-initiated disconnection.
$ psql -X -p 5433 -d shop -Atc "select 1"
psql: error: connection to server on socket "/var/run/postgresql/.s.PGSQL.5433" failed: FATAL:  the database system is shutting down
$ pg_ctl -D /tmp/pgdemo status | head -1
pg_ctl: server is running (PID: 3738)
$ pg_ctl -D /tmp/pgdemo stop -m fast
waiting for server to shut down.... done
server stopped
```

- **smart は、既存セッションが残っている間は止まらない**（`-t` の秒数で `pg_ctl` が諦めても、**サーバー側は «停止待ち» のまま**で、新規接続は `the database system is shutting down` で拒否され続ける）。セッションが切断した時点で停止する。
- **fast** では、実行中のセッションに `FATAL: terminating connection due to administrator command` が返り、セッションは切れる。サーバーは**シャットダウンチェックポイント**を書いて止まる（ログに `checkpoint starting: shutdown fast`）。次の起動に回復処理は要らない。
- **immediate は異常終了と同じ**。

```
$ pg_ctl -D /tmp/pgdemo stop -m immediate
$ pg_controldata -D /tmp/pgdemo | sed -n 4p
Database cluster state:               in production
$ pg_ctl -D /tmp/pgdemo -o "-p 5433" -l /tmp/pgdemo/log.txt start
LOG:  received immediate shutdown request
LOG:  database system was not properly shut down; automatic recovery in progress
LOG:  redo starts at 0/180000A8
LOG:  redo done at 0/180010F0 ...
LOG:  database system is ready to accept connections
```

- 止めた直後なのに `Database cluster state` が **`in production`** のまま（正常停止なら `shut down`）。次の起動でログに **`not properly shut down; automatic recovery in progress`** と出て WAL を再生した。**コミット済みのデータは失われない**（直前に `COMMIT` した行が残っていた）。
- **`-m` を省略すると fast**（9.5 以降。それ以前は smart）。〔補足：正確な切り替わりバージョンはリリースノートで未確認〕

### 起動と状態

| コマンド | 内容 |
| --- | --- |
| `pg_ctl start -D … -l ログ -o "オプション"` | 起動（**`-w` が既定で、接続できるまで待つ**）。`-o` は `postgres` コマンドへ渡すオプション（`-o "-p 5433"`） |
| `pg_ctl status -D …` | 稼働中なら `server is running (PID: …)` とコマンドライン。止まっていれば `no server running` |
| `pg_ctl restart` | 停止（`-m` 指定可）してから起動 |
| **`pg_ctl reload`** | **`SIGHUP` を送る**。**設定ファイル（`postgresql.conf`・`pg_hba.conf`・`pg_ident.conf`）を再読み込み**（接続は切れない）。04 章の contexts を参照 |
| `pg_ctl promote` | **スタンバイをプライマリへ昇格**。スタンバイでなければ `server is not in standby mode` で失敗 |
| `pg_ctl logrotate` | ログファイルを切り替える（`logging_collector` 利用時） |
| `pg_ctl kill シグナル名 PID` | プロセスにシグナルを送る |

```
$ pg_ctl -D /tmp/pgdemo reload
server signaled
$ pg_ctl -D /tmp/pgdemo promote
pg_ctl: cannot promote server; server is not in standby mode
$ psql -X -p 5433 -Atc "select pg_promote()"
ERROR:  recovery is not in progress
HINT:  Recovery control functions can only be executed during recovery.
```

- **データディレクトリの `postmaster.pid`** の1行目が postmaster の PID。停止すると削除される。**immediate で止めると残る場合がある**が、今回の実機（`ls` で確認）では消えていた。

> **引っかけ**：**pg_ctl のモードの既定は fast**。**smart は「待つ」、fast は「切る」、immediate は「回復が走る」**。

---

## 2. シグナルとサーバープロセス

`postgres` の親（postmaster）プロセスへ送るシグナル：

| シグナル | 意味 |
| --- | --- |
| **SIGHUP** | 設定ファイルの再読み込み（`pg_ctl reload` 相当） |
| **SIGTERM** | smart shutdown |
| **SIGINT** | fast shutdown |
| **SIGQUIT** | immediate shutdown |

- **`kill -9`（SIGKILL）は使わない**（postmaster を即死させると、子プロセスが残るなど後始末ができず、共有メモリが残る）。公式ドキュメントも推奨しない。

---

## 3. セッションの中断

| 関数 | 動作 |
| --- | --- |
| **`pg_cancel_backend(pid)`** | **実行中の問い合わせだけ**を取り消す（**セッションは残る**）。`SIGINT` 相当 |
| **`pg_terminate_backend(pid)`** | **セッションごと終了**する。`SIGTERM` 相当 |
| `pg_reload_conf()` | 設定を再読み込み（SQL から `reload`） |

```
$ psql -X -p 5433 -d shop -Atc "select pid, state, left(query,30) from pg_stat_activity where query like 'select pg_sleep%'"
4013|active|select pg_sleep(60)
$ psql -X -p 5433 -d shop -Atc "select pg_cancel_backend(4013)"
t
（長い問い合わせ側）ERROR:  canceling statement due to user request
$ psql -X -p 5433 -d shop -Atc "select pg_terminate_backend(…)"
t
（セッション側）FATAL:  terminating connection due to administrator command
```

- **使える人**：スーパーユーザー、**同じロールのセッション**、または **`pg_signal_backend`** ロールのメンバー（スーパーユーザーのセッションは対象外）。

---

## 4. ロールの作成と属性

**PostgreSQL では、ユーザーとグループの区別がなく、すべて «ロール»**。

| 書き方 | 意味 |
| --- | --- |
| `CREATE ROLE 名` | ロールを作る。**既定では `NOLOGIN`（ログインできない）** |
| **`CREATE USER 名`** | **`CREATE ROLE 名 LOGIN`** と同じ（**既定で LOGIN**） |
| **`CREATE GROUP 名`** | `CREATE ROLE`（旧い書き方。互換のために残る） |

```
CREATE ROLE r1;   CREATE USER u1;   CREATE GROUP g1;
SELECT rolname, rolcanlogin, rolsuper, rolinherit, rolcreaterole, rolcreatedb FROM pg_roles WHERE rolname IN ('r1','u1','g1') ORDER BY 1;
 rolname | rolcanlogin | rolsuper | rolinherit | rolcreaterole | rolcreatedb
---------+-------------+----------+------------+---------------+-------------
 g1      | f           | f        | t          | f             | f
 r1      | f           | f        | t          | f             | f
 u1      | t           | f        | t          | f             | f
```

主な属性：

| 属性 | 反対 | 意味 |
| --- | --- | --- |
| `SUPERUSER` | `NOSUPERUSER`（既定） | すべての権限検査をスキップ |
| `CREATEDB` | `NOCREATEDB`（既定） | DB を作れる |
| `CREATEROLE` | `NOCREATEROLE`（既定） | ロールを作れる〔補足：16 で、作成者が管理できるロールの範囲が変わった。詳細は未確認〕 |
| `LOGIN` | `NOLOGIN` | ログインできる |
| `REPLICATION` | `NOREPLICATION` | レプリケーション接続ができる |
| `BYPASSRLS` | `NOBYPASSRLS` | 行レベルセキュリティを無視する |
| `INHERIT` | `NOINHERIT` | 所属ロールの権限を引き継ぐ（既定は INHERIT） |
| `PASSWORD '文字列'` | `PASSWORD NULL` | パスワード（`password_encryption` で格納形式が決まる。04 章） |
| `CONNECTION LIMIT n` | `-1`（無制限・既定） | 同時接続数の上限 |
| `VALID UNTIL '日時'` | `'infinity'` | パスワードの有効期限（**認証にだけ効き、ロールが消えるわけではない**） |
| `IN ROLE 親` | | 作成と同時に親ロールのメンバーにする |

```
CREATE ROLE dev1 LOGIN PASSWORD 'devpw' CREATEDB CONNECTION LIMIT 5 VALID UNTIL '2030-01-01';
CREATE ROLE staff NOLOGIN;
CREATE ROLE ann LOGIN IN ROLE staff;
\du
 Role name |                         Attributes
-----------+------------------------------------------------------------
 ann       |
 dev1      | Create DB                                                 +
           | 5 connections                                             +
           | Password valid until 2030-01-01 00:00:00+00
 g1        | Cannot login
 postgres  | Superuser, Create role, Create DB, Replication, Bypass RLS
 r1        | Cannot login
 staff     | Cannot login
 u1        |
```

**変更・削除**：

```
ALTER ROLE dev1 NOCREATEDB;
ALTER ROLE dev1 RENAME TO developer1;
ALTER ROLE developer1 PASSWORD 'newpw' CONNECTION LIMIT -1;
ALTER ROLE developer1 VALID UNTIL 'infinity';
\du developer1
 Role name  |          Attributes
------------+-------------------------------
 developer1 | Password valid until infinity
```

- **`\du`／`\du+`** で一覧。属性が全て既定なら空欄になる。
- **`DROP ROLE`** は、そのロールが **オブジェクトを所有している・権限を持っている**と失敗する（6 節の実機）。**`REASSIGN OWNED BY 旧 TO 新`**（所有者を移す）→ **`DROP OWNED BY 旧`**（残りの権限・オブジェクトを削除）→ **`DROP ROLE`** の順で消す。**`DROP ROLE IF EXISTS`** は無くてもエラーにならず `NOTICE ... skipping`。

---

## 5. メンバーシップと INHERIT／SET

**ロールを別のロールの «メンバー» にして、権限をまとめて管理**する。

```
GRANT staff TO ann;
GRANT staff TO ann WITH INHERIT FALSE, SET TRUE;     -- 16 以降の書き方
SELECT a.inherit_option, a.set_option, a.admin_option FROM pg_auth_members a JOIN pg_roles r ON r.oid=a.roleid WHERE r.rolname='staff';
 inherit_option | set_option | admin_option
----------------+------------+--------------
 f              | t          | f
```

| オプション | 意味 |
| --- | --- |
| **INHERIT** | **メンバーが親の権限を «自動で» 使える**（既定は、メンバー側ロールの `INHERIT` 属性に従う） |
| **SET** | メンバーが **`SET ROLE 親`** で親になれる |
| **ADMIN** | メンバーが親のメンバーシップを他者に与えられる（`WITH ADMIN OPTION`） |

**実機で確かめた違い**（`staff` に `t1` の `SELECT` を付与）：

```
（INHERIT のとき）           ann:  SELECT * FROM t1;  → 2 行
（INHERIT FALSE のとき）     ann:  SELECT count(*) FROM t1;  → ERROR:  permission denied for table t1
                             ann:  SET ROLE staff;  SELECT count(*) FROM t1;  → 2
SELECT current_user, session_user;   （SET ROLE staff のあと）
 current_user | session_user
--------------+--------------
 staff        | ann
```

- **INHERIT の無いメンバーは、親の権限が «自動では» 使えない**が、**`SET ROLE 親` すれば親として振る舞える**（`SET` オプションがあれば）。`SET ROLE` は **`current_user` だけを変え、`session_user`（ログインしたロール）は変わらない**。**`RESET ROLE`** で戻る。
- **メンバーでないロールへの `SET ROLE` は拒否**される：`ERROR: permission denied to set role "developer1"`。
- **`REVOKE 親 FROM メンバー`** でメンバーシップを取り消す。
- 〔版〕**16 でメンバーシップごとに `INHERIT`／`SET` を指定できるようになり**、`pg_auth_members` に `inherit_option`・`set_option` 列が増えた。**15 以前は `INHERIT` はロールの属性だけで決まり**、メンバーシップごとの指定は無かった。（14.25 の実機で `pg_auth_members` は 4 列で、`WITH INHERIT` は構文エラー。15 は未確認）

### 事前定義ロール（実機 19.0 の一覧）

`pg_` で始まる名前は予約されていて、ユーザーが作れない。

```
SELECT rolname FROM pg_roles WHERE rolname LIKE 'pg\_%' ORDER BY 1;
           rolname
-----------------------------
 pg_checkpoint
 pg_create_subscription
 pg_database_owner
 pg_execute_server_program
 pg_maintain
 pg_monitor
 pg_read_all_data
 pg_read_all_settings
 pg_read_all_stats
 pg_read_server_files
 pg_signal_autovacuum_worker
 pg_signal_backend
 pg_stat_scan_tables
 pg_use_reserved_connections
 pg_write_all_data
 pg_write_server_files
(16 rows)
```

| ロール | 内容 |
| --- | --- |
| `pg_read_all_data` / `pg_write_all_data` | **全テーブルの SELECT／書き込み** |
| `pg_read_all_settings` / `pg_read_all_stats` | 全設定値／全統計の閲覧 |
| `pg_monitor` | 上の2つ ＋ `pg_stat_scan_tables` をまとめた監視用 |
| `pg_read_server_files` / `pg_write_server_files` / `pg_execute_server_program` | **サーバー側のファイル・プログラムでの `COPY`** など（05 章） |
| `pg_signal_backend` | **他のセッションに `pg_cancel_backend`／`pg_terminate_backend`** |
| `pg_database_owner` | **現在のデータベースの所有者**に暗黙にメンバーになるロール |
| `pg_checkpoint`・`pg_maintain` ほか | **`CHECKPOINT` の実行**（15）、**VACUUM 等の保守**（17）。**一覧は版で増える** |

〔版〕**この一覧は 19.0 のもの**。`pg_read_all_data`／`pg_write_all_data` は 14、`pg_checkpoint` は 15、`pg_maintain` は 17 で追加された。14.25 の実機の一覧（下の「14 での確認」）には `pg_checkpoint`・`pg_maintain` が無く、`pg_read_all_data`・`pg_write_all_data` は有る。15・16 の一覧そのものは確認していない。

---

## 6. GRANT と REVOKE

**構文**：

```
GRANT  権限[, ...] ON 対象 TO ロール[, ...] [WITH GRANT OPTION]
REVOKE [GRANT OPTION FOR] 権限[, ...] ON 対象 FROM ロール[, ...] [CASCADE | RESTRICT]
```

| 対象 | 付けられる権限 |
| --- | --- |
| **テーブル**（ビュー・シーケンスも） | `SELECT`・`INSERT`・`UPDATE`・`DELETE`・`TRUNCATE`・`REFERENCES`・`TRIGGER`・（17 以降）`MAINTAIN`。**`ALL`** で全部 |
| **列** | `SELECT`・`INSERT`・`UPDATE`・`REFERENCES`（`GRANT UPDATE (name) ON t1 TO …`） |
| **シーケンス** | `USAGE`・`SELECT`・`UPDATE` |
| **データベース** | **`CONNECT`**・**`CREATE`**（スキーマの作成）・`TEMPORARY` |
| **スキーマ** | **`USAGE`**（中のオブジェクトを参照する）・**`CREATE`**（中にオブジェクトを作る） |
| **関数** | **`EXECUTE`** |
| 表領域・言語・型 など | `CREATE`・`USAGE` など |

```
GRANT SELECT ON t1 TO staff;
GRANT INSERT, UPDATE (name) ON t1 TO developer1;
\dp t1
                                    Access privileges
 Schema | Name | Type  |     Access privileges      |    Column privileges    | Policies
--------+------+-------+----------------------------+-------------------------+----------
 public | t1   | table | postgres=arwdDxtm/postgres+| name:                  +|
        |      |       | staff=r/postgres          +|   developer1=w/postgres |
        |      |       | developer1=a/postgres      |                         |
```

**`\dp` の読み方**：`ロール=権限文字/付与した人`。

| 文字 | 権限 | | 文字 | 権限 |
| --- | --- | --- | --- | --- |
| `r` | SELECT（read） | | `D` | TRUNCATE |
| `a` | INSERT（append） | | `x` | REFERENCES |
| `w` | UPDATE（write） | | `t` | TRIGGER |
| `d` | DELETE | | `m` | MAINTAIN（17 以降） |

- `postgres=arwdDxtm/postgres` は **所有者の既定の全権限**（19.0 は `m` を含む）。**`=r/postgres` のように «=» の左が空**だと **PUBLIC（全員）**への付与。**`*`**（`ann=r*/postgres`）は **`WITH GRANT OPTION`**（他人に再付与できる）。
- 〔版〕`MAINTAIN` 権限と `m` は **17 で追加**。
- **所有者は常に全権限を持つ**が、**所有者自身でも `REVOKE` すれば自分の権限を落とせる**。**所有者の変更は `ALTER TABLE … OWNER TO`**（スーパーユーザーか、新旧どちらの所有者のメンバーであること）。

**確かめ**：`has_table_privilege`・`has_schema_privilege`・`has_database_privilege`、または `information_schema.role_table_grants`（表単位）・`column_privileges`（列単位）：

```
SELECT grantee, privilege_type FROM information_schema.role_table_grants WHERE table_name='t1' ORDER BY 1,2;
  grantee   | privilege_type
------------+----------------
 developer1 | INSERT
 postgres   | DELETE
 ...
 staff      | SELECT
SELECT has_table_privilege('staff', 't1', 'SELECT') AS staff_select, has_table_privilege('developer1', 't1', 'SELECT') AS dev_select;
 staff_select | dev_select
--------------+------------
 t            | f
```

- `GRANT INSERT, UPDATE (name) ON t1` は、**表全体の `INSERT`** と **列 `name` だけの `UPDATE`** を付ける。`column_privileges` には `name` の `UPDATE` と、全列の `INSERT` が並ぶ。

**取り消し**：

```
REVOKE SELECT ON t1 FROM staff;
GRANT SELECT ON t1 TO PUBLIC;
GRANT SELECT ON t1 TO ann WITH GRANT OPTION;
REVOKE GRANT OPTION FOR SELECT ON t1 FROM ann;     -- 再付与の権利だけ取り消す
REVOKE ALL ON t1 FROM PUBLIC, ann, developer1;
\dp t1
 public | t1   | table | postgres=arwdDxtm/postgres |                   |
```

- **`REVOKE ALL ON 表 FROM ロール`** で、表の権限は全て外れるが、**列の権限（`name:` の行）も同時に消えた**（上の出力で `Column privileges` が空）。
- **`DROP ROLE` は、権限が残っていると失敗する**：

```
DROP ROLE ann;
ERROR:  role "ann" cannot be dropped because some objects depend on it
DETAIL:  privileges for schema public
owner of table ann_t
owner of default privileges on new relations belonging to role ann in schema public
owner of table ann_t2
REASSIGN OWNED BY ann TO postgres;
DROP OWNED BY ann;
DROP ROLE ann;
```

**一括付与**：**`GRANT SELECT ON ALL TABLES IN SCHEMA public TO staff`**。**付与した時点で存在するテーブルだけ**が対象。**将来作るテーブルには効かない**ので、**`ALTER DEFAULT PRIVILEGES`**（下）を使う。

### ALTER DEFAULT PRIVILEGES

```
ALTER DEFAULT PRIVILEGES FOR ROLE ann IN SCHEMA public GRANT SELECT ON TABLES TO staff;
（ann が）CREATE TABLE public.ann_t2 (id int);
\dp public.ann_t*
 Schema |  Name  | Type  | Access privileges
--------+--------+-------+-------------------
 public | ann_t  | table |
 public | ann_t2 | table | staff=r/ann      +
        |        |       | ann=arwdDxtm/ann
```

- **設定後に `ann` が作った表 `ann_t2` にだけ `staff` の `SELECT` が付く**（設定前に作った `ann_t` には付かない）。`FOR ROLE` を省くと **実行したロール自身が今後作るもの**が対象。

### PUBLIC と既定の権限

- **`PUBLIC`** は **すべてのロールを表す疑似ロール**。
- **新規オブジェクトの既定権限**：
  - データベース：**`PUBLIC` に `CONNECT` と `TEMPORARY`**
  - **関数：`PUBLIC` に `EXECUTE`**（`\df+` の `Access privileges` が空＝既定）
  - **テーブルなど：`PUBLIC` に何も付かない**

```
\l perm
 Name |  Owner   | ... |   Access privileges
------+----------+-----+-----------------------
 perm | postgres | ... | =T/postgres          +     ← PUBLIC に TEMPORARY(T)。CONNECT(c) は REVOKE 前は =Tc
      |          |     | postgres=CTc/postgres+
      |          |     | staff=c/postgres
```

（`REVOKE CONNECT ON DATABASE perm FROM PUBLIC` の後。`C`＝CREATE、`T`＝TEMPORARY、`c`＝CONNECT。）

```
CREATE FUNCTION f1() RETURNS int LANGUAGE sql AS 'select 1';
\df+ f1       →  Access privileges 列が空（＝既定：PUBLIC に EXECUTE）
REVOKE EXECUTE ON FUNCTION f1() FROM PUBLIC;
\df+ f1       →  postgres=X/postgres
```

> **引っかけ**：**データベースには既定で PUBLIC に `CONNECT` が付いている**。特定ユーザーだけに接続を許したいなら、まず **`REVOKE CONNECT ON DATABASE … FROM PUBLIC`**。ロールに `CONNECT` を付けるだけでは、**PUBLIC 経由で全員が接続できる**。同様に**関数は既定で全員が実行できる**。

---

## 7. 所有者と権限のまとめ

| 操作 | 必要なもの |
| --- | --- |
| オブジェクトの変更・削除 | **所有者**（またはそのロールのメンバー）か **スーパーユーザー** |
| テーブルの参照 | その表の `SELECT` ＋ **スキーマの `USAGE`** |
| スキーマにオブジェクトを作る | スキーマの `CREATE` |
| データベースにスキーマを作る | **データベースの `CREATE`** |
| データベースへ接続 | **データベースの `CONNECT`**（PUBLIC 既定付与）＋ **`pg_hba.conf` の許可** ＋ ロールの `LOGIN` |

実機：

```
perm=> CREATE SCHEMA ann_s;
ERROR:  permission denied for database perm
perm=> CREATE TABLE public.ann_t (id int);
ERROR:  permission denied for schema public       ← 19.0 の public スキーマでは一般ユーザーは作れない
```

---

## 8. スキーマと search_path

**スキーマ**＝データベースの中の名前空間。同じ名前のテーブルを別スキーマに置ける。名前が **`スキーマ名.オブジェクト名`**。

```
SHOW search_path;
   search_path
-----------------
 "$user", public
SELECT current_schemas(false), current_schema();
 current_schemas | current_schema
-----------------+----------------
 {public}        | public
```

- **`search_path` の既定は `"$user", public`**：**ログインしたロール名と同名のスキーマ**があればそれを先に探し、**無ければ `public`**。上の `current_schemas(false)` は **実在するスキーマだけ**を返すので `{public}` になる。
- **オブジェクトの作成先は、`search_path` の最初に実在するスキーマ**（`current_schema()`）。
- **同じ名前があれば、先に見つかったほうが使われる**：

```
SELECT * FROM tt;
ERROR:  relation "tt" does not exist            ← s1・s2 のどちらも search_path に無い
SET search_path = s2, public;
SELECT * FROM tt;
 v
----
 s2
SELECT current_schema();
 s2
```

- **`SET search_path`** はそのセッションだけ。**`ALTER ROLE … SET search_path = …`** と **`ALTER DATABASE … SET …`** で既定を保存できる（04 章の優先順位）。**`\drds`** で確認：

```
\drds
 Role  | Database |        Settings
-------+----------+------------------------
 staff |          | search_path=s1
       | perm     | search_path=s2, public
```

**スキーマの操作**：

```
CREATE SCHEMA AUTHORIZATION staff;        -- ロール名と同じ名前のスキーマを、そのロールの所有で作る
DROP SCHEMA s1;
ERROR:  cannot drop schema s1 because other objects depend on it
DETAIL:  table s1.tt depends on schema s1
HINT:  Use DROP ... CASCADE to drop the dependent objects too.
DROP SCHEMA s1 CASCADE;
NOTICE:  drop cascades to table s1.tt
ALTER SCHEMA s2 RENAME TO s2new;
ALTER TABLE t1 SET SCHEMA s2new;          -- テーブルを別スキーマへ移す
```

- **中身があるスキーマは `DROP SCHEMA` できない**（`CASCADE` で中ごと削除）。

### public スキーマの権限

```
\dn+ public
  Name  |       Owner       |           Access privileges            |      Description
--------+-------------------+----------------------------------------+------------------------
 public | pg_database_owner | pg_database_owner=UC/pg_database_owner+| standard public schema
        |                   | =U/pg_database_owner                   |
```

- 19.0（と **15 以降**）では、**`public` スキーマの所有者は `pg_database_owner`**（＝データベースの所有者）で、**PUBLIC には `USAGE` のみ**（`=U`）。**一般ユーザーは `public` にオブジェクトを作れない**：

```
ann=> CREATE TABLE public.ann_t (id int);
ERROR:  permission denied for schema public
postgres=# GRANT CREATE ON SCHEMA public TO ann;
ann=> CREATE TABLE public.ann_t (id int);     → 成功
```

〔版〕**14 以前は `public` スキーマの所有者がスーパーユーザーで、`PUBLIC` に `CREATE` と `USAGE` が付いていた**（誰でも `public` にオブジェクトを作れた）。**15 で `PUBLIC` から `CREATE` を外し、所有者を `pg_database_owner` にした**（リリースノート）。

### 14 での確認

実機 PostgreSQL 14.25。

```
\dn+ public
 public | postgres | postgres=UC/postgres+| standard public schema
        |          | =UC/postgres         |                       ← PUBLIC（=）に U（USAGE）と C（CREATE）
\c perm ann
CREATE TABLE public.ann_t (id int);      → 成功（権限を足していない一般ロールが public に作れる）
SELECT rolname FROM pg_roles WHERE rolname LIKE 'pg\_%' ORDER BY 1;
 pg_database_owner / pg_execute_server_program / pg_monitor / pg_read_all_data / pg_read_all_settings
 pg_read_all_stats / pg_read_server_files / pg_signal_backend / pg_stat_scan_tables
 pg_write_all_data / pg_write_server_files                         （11 個）
SELECT * FROM pg_auth_members;           -- 列は roleid / member / grantor / admin_option の 4 つ
GRANT staff TO ann WITH INHERIT FALSE;
ERROR:  syntax error at or near "INHERIT"
SHOW password_encryption;   → scram-sha-256
```

- 〔版〕**14 は `public` に誰でも作成できる**（15 で `PUBLIC` の `CREATE` が外れた）。
- 〔版〕**14 の定義済みロール 11 個には `pg_checkpoint`（15 で追加）も `pg_maintain`（17 で追加）も無い**。`pg_read_all_data`・`pg_write_all_data`・`pg_database_owner` は 14 で追加（14 のリリースノート）。
- 〔版〕**メンバーシップに `INHERIT`・`SET` の指定が付けられるのは 16 から**（14 の `pg_auth_members` には `admin_option` しか無い）。14 でメンバーの権限継承を切るには **ロールの属性 `NOINHERIT`** を使う：

```
ALTER ROLE ann NOINHERIT;
\c perm ann
SELECT * FROM t1;               -- staff が SELECT を持つ表
ERROR:  permission denied for table t1                     ← staff の権限を自動では使えない
SET ROLE staff;                                            ← 明示すると使える
```


---

## 9. 行レベルセキュリティ（RLS）

**行ごとにアクセスを制限**する。テーブルで RLS を有効にし、ポリシーを作る。

```
ALTER TABLE t1 ENABLE ROW LEVEL SECURITY;
CREATE POLICY p1 ON t1 USING (id = 1);
GRANT SELECT ON t1 TO staff;
-- rls_user（staff のメンバー）で
SELECT * FROM t1;
 id | name | secret
----+------+--------
  1 | a    | x
-- 所有者（postgres）で
SELECT * FROM t1;
 id | name | secret
----+------+--------
  1 | a    | x
  2 | b    | y
SELECT relrowsecurity, relforcerowsecurity FROM pg_class WHERE relname='t1';
 relrowsecurity | relforcerowsecurity
----------------+---------------------
 t              | f
```

- **所有者とスーパーユーザー、`BYPASSRLS` 属性のロールは、RLS を受けない**（上の最後の `SELECT` で所有者は 2 行見えた）。**所有者にも適用したいときは `ALTER TABLE … FORCE ROW LEVEL SECURITY`**。
- **ポリシーがない状態で RLS を有効にすると、所有者以外は何も見えない**（既定拒否）。
- `USING (…)` は **既存の行の可視条件**、`WITH CHECK (…)` は **挿入・更新後の行が満たすべき条件**。

---

## 10. 判断の型

| 問われ方 | まず疑う答え |
| --- | --- |
| 接続中のセッションが終わるのを待って止める | **`pg_ctl stop -m smart`** |
| 接続を切ってすぐ止める（正常なチェックポイントあり） | **`-m fast`（既定）** |
| 回復が必要になる停止 | **`-m immediate`** |
| 設定の再読み込み | **`pg_ctl reload`**／**`SELECT pg_reload_conf()`**／`SIGHUP` |
| 問い合わせだけ取り消す／セッションを終わらせる | **`pg_cancel_backend`**／**`pg_terminate_backend`** |
| ログインできるロール | **`CREATE USER`**（`CREATE ROLE … LOGIN`） |
| ロールの既定 | **`NOLOGIN`（`CREATE ROLE`）** |
| 権限を一括管理 | **グループ的なロールを作り、`GRANT ロール TO メンバー`** |
| 権限を取り消すのに残る PUBLIC 権限 | **`REVOKE … FROM PUBLIC`** |
| 将来作るオブジェクトへの権限 | **`ALTER DEFAULT PRIVILEGES`** |
| ロールを消す前の後始末 | **`REASSIGN OWNED`** → **`DROP OWNED`** → `DROP ROLE` |
| 表が見えない（権限は付けたのに） | **スキーマの `USAGE`** と **`search_path`** を疑う |
| 15 以降の `public` スキーマ | **一般ユーザーは作れない**（所有者は `pg_database_owner`） |

---

## 事実と出典

| 事実 | 出典 |
| --- | --- |
| サーバーの停止（SIGTERM=smart・SIGINT=fast・SIGQUIT=immediate） | <https://www.postgresql.org/docs/19/server-shutdown.html> |
| `pg_ctl` のコマンドと停止モード | <https://www.postgresql.org/docs/19/app-pg-ctl.html> |
| `pg_cancel_backend`・`pg_terminate_backend`・`pg_reload_conf`・`pg_promote` | <https://www.postgresql.org/docs/19/functions-admin.html> |
| ロールの属性・メンバーシップ | <https://www.postgresql.org/docs/19/user-manag.html> ・ <https://www.postgresql.org/docs/19/role-attributes.html> ・ <https://www.postgresql.org/docs/19/role-membership.html> |
| `CREATE ROLE`・`CREATE USER`・`CREATE GROUP`・`ALTER ROLE`・`DROP ROLE` | <https://www.postgresql.org/docs/19/sql-createrole.html> ほか |
| 事前定義ロール | <https://www.postgresql.org/docs/19/predefined-roles.html> |
| `GRANT`・`REVOKE`・権限の表示（`\dp` の文字） | <https://www.postgresql.org/docs/19/sql-grant.html> ・ <https://www.postgresql.org/docs/19/ddl-priv.html> |
| `ALTER DEFAULT PRIVILEGES`・`REASSIGN OWNED`・`DROP OWNED` | <https://www.postgresql.org/docs/19/sql-alterdefaultprivileges.html> ほか |
| スキーマ・`search_path`・`public` スキーマの使い方 | <https://www.postgresql.org/docs/19/ddl-schemas.html> |
| 15 で `public` スキーマの `CREATE` を外し所有者を `pg_database_owner` に | <https://www.postgresql.org/docs/15/release-15.html> |
| 行レベルセキュリティ | <https://www.postgresql.org/docs/19/ddl-rowsecurity.html> |
| 実機の出力 | PostgreSQL 19.0（公式 Docker イメージ）。旧版の差は PostgreSQL 14 で実行 |
