---
title: 設定ファイルと接続認証（postgresql.conf・pg_hba.conf・SET/SHOW・pg_settings・ログ）
order: 4
field: 設定ファイルと接続認証
desc: postgresql.confの記述方法と反映のしかた（reload/restart）・接続と認証・クライアント接続デフォルト・エラー報告とログ取得のパラメータ・pg_hba.confの書式と認証方式・pg_ident.conf・SET/SHOW/RESET・ALTER SYSTEM/ALTER ROLE SET・pg_settings
---

# 設定ファイルと接続認証（postgresql.conf・pg_hba.conf・SET/SHOW・pg_settings・ログ）

試験範囲 **S2.3「設定ファイル」**（重要度 5・全体の **10%**）にあたる。公式の範囲は、`postgresql.conf` の **記述方法・接続と認証・クライアント接続デフォルト・エラー報告とログ取得** の4項目、`pg_hba.conf` の設定方法、`SET`／`SHOW` の使い方。

| 試験範囲の用語・項目 | この章の節 |
| --- | --- |
| postgresql.conf の記述方法 | 1 |
| pg_ctl reload / restart・pg_settings | 2・3 |
| SET / SHOW | 4 |
| postgresql.conf：接続と認証 | 5 |
| postgresql.conf：クライアント接続デフォルト | 6 |
| postgresql.conf：エラー報告とログ取得 | 7 |
| pg_hba.conf の設定方法 | 8・9 |

実機は PostgreSQL 19.0（公式 Docker イメージ）。**既定値は `pg_settings.boot_val`（ビルド時の既定）で確認**した。データディレクトリは `/tmp/pgdemo`（03 章と同じ作業用クラスタ）。

---

## 1. postgresql.conf の記述方法

`postgresql.conf` は **データディレクトリ（PGDATA）にあるメインの設定ファイル**。1行に1つの設定、**`名前 = 値`**。

| 規則 | 内容 |
| --- | --- |
| `=` | **省略できる**（`log_min_duration_statement 500` と書いてもよい） |
| コメント | **`#` から行末まで** |
| 値の書き方 | 数値・識別子はそのまま。**それ以外（空白・記号を含む文字列）は単一引用符 `'...'`**。引用符の中の `'` は `''` と書く |
| 真偽値 | `on` / `off`（`true` / `false` / `yes` / `no` / `1` / `0` も可） |
| **単位** | 数値の後ろに単位を付けられる。**メモリ・サイズ**：`B` `kB` `MB` `GB` `TB`、**時間**：`us` `ms` `s` `min` `h` `d` |
| **同じ設定が複数回** | **最後の行が有効** |
| 別ファイルを読む | **`include 'file'`**（無ければエラー）、**`include_if_exists 'file'`**（無ければ読み飛ばす）、**`include_dir 'dir'`** |
| 大文字小文字 | **設定名は大文字小文字を区別しない**が、小文字で書くのが通例（クライアントの `SHOW` では見かけ上の大文字もある） |

```
# 実験用
work_mem = 8MB        # 単位つき
work_mem = 12MB
statement_timeout = 1min
log_min_duration_statement 500
```

これを末尾に足して `pg_ctl reload` した結果（`=` を省いた行も有効、`work_mem` は後ろの行が有効）：

```
$ psql -X -p 5433 -d sales -Atc "select name, setting, unit, source from pg_settings where name in ('work_mem','statement_timeout','log_min_duration_statement')"
log_min_duration_statement|500|ms|configuration file
statement_timeout|60000|ms|configuration file
work_mem|12288|kB|configuration file
```

`pg_file_settings` を見ると、**どの行が適用されたか**（`applied`）が分かる。同じ設定の前の行は `applied = f`：

```
 sourceline |            name            | setting | applied | error
------------+----------------------------+---------+---------+-------
        934 | work_mem                   | 8MB     | f       |
        935 | work_mem                   | 12MB    | t       |
        936 | statement_timeout          | 1min    | t       |
        937 | log_min_duration_statement | 500     | t       |
(4 rows)
```

**誤りがあるとどうなるか**：`postgresql.conf` に**未知の設定名**（`foo_bar = 1`）を足して `reload` すると、**ほかの行も含めて何も適用されず**、ログにこう出る（このとき `work_mem` は変わらなかった）。起動時なら**サーバーが起動しない**。

```
LOG:  unrecognized configuration parameter "foo_bar" in file "/tmp/pgdemo/postgresql.conf" line 938
LOG:  configuration file "/tmp/pgdemo/postgresql.conf" contains errors; no changes were applied
```

> **引っかけ**：reload で設定ファイルにエラーがあっても**サーバーは止まらず、古い設定のまま動き続ける**。エラーはサーバーログにしか出ないので、reload した後は `pg_file_settings` の `error` 列かログを確認する。（`postgresql.auto.conf` のエラーは «unaffected changes were applied»＝エラーの無い部分は適用、と文面が違った。）

---

## 2. 設定を反映する：reload と restart

設定ごとに **«いつ反映されるか»** が決まっていて、`pg_settings.context` に出る。

| context | 反映のしかた | 例 |
| --- | --- | --- |
| **internal** | 変更不可（コンパイル時の値） | `block_size`・`server_version` |
| **postmaster** | **サーバーの再起動が必要** | `listen_addresses`・`port`・`max_connections`・`shared_buffers`・`wal_level`・`archive_mode`・`logging_collector`・`shared_preload_libraries` |
| **sighup** | **`reload`（設定の再読み込み）だけでよい**。再起動不要 | `log_destination`・`log_directory`・`log_line_prefix`・`log_checkpoints`・`autovacuum`・`max_wal_size`・`archive_command` |
| **superuser-backend** / **backend** | **接続開始時にだけ**決まる。接続後は変えられない（reload 後の新しい接続から有効） | `log_connections`・`log_disconnections`（19.0 の実機では `superuser-backend`） |
| **superuser** | **スーパーユーザーが SET で**セッション中に変えられる（権限を与えられたロールも可） | `log_min_duration_statement`・`log_statement`・`lc_messages` |
| **user** | **一般ユーザーが SET で**セッション中に変えられる | `work_mem`・`search_path`・`statement_timeout`・`password_encryption` |

実機（19.0）の分布：

```
      context      | count
-------------------+-------
 user              |   155
 sighup            |   115
 postmaster        |    71
 superuser         |    51
 internal          |    22
 superuser-backend |     4
 backend           |     2
```

反映の方法：

| 操作 | コマンド |
| --- | --- |
| 設定ファイルを再読み込み | **`pg_ctl reload`**、SQL の **`SELECT pg_reload_conf()`**、`kill -HUP` |
| 再起動 | **`pg_ctl restart`**（`-m` で停止方式を指定） |

- `reload` はサーバーのプロセスに `SIGHUP` を送る。**既存の接続にも**、実行中のコマンドが終わった後で新しい値が伝わる（`user`・`superuser` の値をセッションで SET 済みなら、その値が優先される）。
- **`postmaster` の設定を reload だけで変えても反映されない**。変更を書いて reload すると、**`pg_settings.pending_restart` が `t`** になり、「再起動待ち」だと分かる：

```
SELECT name, setting, unit, source, sourcefile, pending_restart FROM pg_settings WHERE name IN ('work_mem','max_connections');
      name       | setting | unit |       source       |            sourcefile            | pending_restart
-----------------+---------+------+--------------------+----------------------------------+-----------------
 max_connections | 100     |      | configuration file | /tmp/pgdemo/postgresql.conf      | t
 work_mem        | 16384   | kB   | configuration file | /tmp/pgdemo/postgresql.auto.conf | f
(2 rows)
```

（`max_connections` は `postgresql.auto.conf` に 120 を書いて reload した後。値は 100 のまま、`pending_restart` が `t`。）

> **引っかけ**：**`pg_hba.conf` の変更は reload だけで反映される**（再起動不要）。`listen_addresses`・`port`・`max_connections`・`shared_buffers` は再起動が要る。

---

## 3. pg_settings と SHOW ALL、ALTER SYSTEM

### pg_settings

**設定値を見る・（`UPDATE` で）変える**ためのシステムビュー（1設定が1行）。主な列：

| 列 | 内容 |
| --- | --- |
| `name` / `setting` / `unit` | 名前・現在の値・単位（`setting` は単位変換後の数値。`shared_buffers` は 8kB 単位の個数） |
| `context` | 反映のしかた（2 節） |
| `source` | **今の値がどこから来たか**：`default`・`configuration file`・`command line`・`environment variable`・`database`・`user`・`database user`・`session`・`override`・`client`・`test` |
| `boot_val` / `reset_val` | **ビルド時の既定値**／`RESET` したときに戻る値 |
| `sourcefile` / `sourceline` | 設定ファイルと行番号（スーパーユーザーだけ見える） |
| `pending_restart` | **再起動待ちか** |
| `min_val` / `max_val` / `enumvals` / `vartype` | 取りうる値の範囲・種類 |

```
SELECT name, setting, unit, source, boot_val, reset_val FROM pg_settings WHERE name='work_mem';
   name   | setting | unit | source  | boot_val | reset_val
----------+---------+------+---------+----------+-----------
 work_mem | 65536   | kB   | session | 4096     | 4096
(1 row)
```

（`SET work_mem = '64MB'` の直後。`source` が `session`、`boot_val` が既定の 4096 kB。）

**`SHOW ALL`** は全設定の名前・値・説明を返す（19.0 で 420 行）。

### ALTER SYSTEM

SQL で設定を書く。**`postgresql.auto.conf`（PGDATA）に書かれ、`postgresql.conf` の後で読まれるので優先される**。`reload` で反映。

```
ALTER SYSTEM SET work_mem = '16MB';
ALTER SYSTEM SET max_connections = 120;
```

```
$ cat /tmp/pgdemo/postgresql.auto.conf
# Do not edit this file manually!
# It will be overwritten by the ALTER SYSTEM command.
work_mem = '16MB'
max_connections = '120'
```

- **`ALTER SYSTEM RESET name`**／**`RESET ALL`** で `postgresql.auto.conf` から消す。
- **スーパーユーザー**（または `ALTER SYSTEM` の権限を与えられたロール）が使う。**トランザクション内では実行できない**：

```
BEGIN; ALTER SYSTEM SET work_mem='1MB'; COMMIT;
ERROR:  ALTER SYSTEM cannot run inside a transaction block
```
- `postgresql.auto.conf` を**手で編集しない**（`ALTER SYSTEM` が上書きする）。
- 〔版〕 **`allow_alter_system = off`**（17 で追加）にすると `ALTER SYSTEM` を禁止できる。設定を外部の仕組みで管理する運用向け。

---

## 4. SET / SHOW / RESET と、設定の優先順位

| 操作 | 内容 |
| --- | --- |
| `SET name = value` / `SET name TO value`（`SET SESSION`） | **現在のセッションだけ**、接続が続く間有効 |
| `SET LOCAL name = value` | **現在のトランザクションだけ**（`COMMIT`／`ROLLBACK` で元に戻る） |
| `SHOW name` | 現在の値 |
| `RESET name` / `SET name TO DEFAULT` | 既定に戻す |
| `RESET ALL` | 全部戻す |
| `SELECT set_config('name', 'value', is_local)` | 関数版の `SET`（`is_local = true` なら `SET LOCAL` と同じ） |
| `SELECT current_setting('name')` | 関数版の `SHOW` |

```
SHOW work_mem;       → 4MB
SET work_mem = '64MB';
SHOW work_mem;       → 64MB
RESET work_mem;
SHOW work_mem;       → 4MB

BEGIN;
SET LOCAL work_mem = '1GB';
SHOW work_mem;       → 1GB
COMMIT;
SHOW work_mem;       → 4MB          （SET LOCAL はコミットで元に戻る）

SELECT set_config('work_mem', '8MB', false);   → 8MB
```

`SET` できるのは **context が `user`／`superuser`**（権限があれば）の設定だけ。`postmaster` の設定を SET するとエラーになる：

```
SET max_connections = 50;
ERROR:  parameter "max_connections" cannot be changed without restarting the server
SET shared_buffers = '256MB';
ERROR:  parameter "shared_buffers" cannot be changed without restarting the server
```

### ロール・データベースごとの既定

**`ALTER DATABASE db SET name = value`**、**`ALTER ROLE role SET name = value`**、**`ALTER ROLE role IN DATABASE db SET ...`** は、**その DB／ロールで接続したときの既定値**を保存する（`pg_db_role_setting`）。**接続し直すと効く**（接続中のセッションは変わらない）。

優先順位（後ろほど優先）：

| 順 | 設定の場所 | `pg_settings.source` |
| --- | --- | --- |
| 1 | ビルド時の既定 | `default` |
| 2 | `postgresql.conf` | `configuration file` |
| 3 | `postgresql.auto.conf`（`ALTER SYSTEM`） | `configuration file` |
| 4 | **`postgres` のコマンドライン**（`-c`・`-o "-p 5433"`） | `command line` |
| 5 | **`ALTER DATABASE ... SET`** | `database` |
| 6 | **`ALTER ROLE ... SET`**（**データベースの設定より優先**） | `user` |
| 7 | **`ALTER ROLE ... IN DATABASE ... SET`** | `database user` |
| 8 | **セッションの `SET`** | `session` |

実機で確かめる（`sales` DB に 32MB、ロール `rep` に 48MB、`rep` の `sales` では 96MB）：

```
SELECT setdatabase::regdatabase, setrole::regrole, setconfig FROM pg_db_role_setting;
 setdatabase | setrole |    setconfig
-------------+---------+-----------------
 sales       | -       | {work_mem=32MB}
 -           | rep     | {work_mem=48MB}
 sales       | rep     | {work_mem=96MB}
(3 rows)
```

| 接続 | `SHOW work_mem` | `source` |
| --- | --- | --- |
| postgres が sales に接続 | 32MB | database |
| rep が sales に接続 | **96MB** | database user |
| rep が postgres DB に接続 | 48MB | （user） |
| rep が接続中に `SET work_mem='1MB'` | 1MB | session |

（`rep` が `sales` に接続し、DB の設定とロールの設定だけがあるとき（役割単位の設定があり、`IN DATABASE` の設定が無いとき）は、**ロールの 48MB が DB の 32MB に勝つ**ことも確認した。）

**`ALTER ROLE rep RESET ALL`**・**`ALTER DATABASE sales RESET work_mem`** で戻す。

---

## 5. postgresql.conf：接続と認証

| パラメータ | 既定 | context | 内容 |
| --- | --- | --- | --- |
| **`listen_addresses`** | **`localhost`** | postmaster | **TCP/IP で待ち受けるアドレス**。`'*'` で全て、`''` で TCP/IP を使わない（Unix ソケットのみ）。**他のホストから接続するなら変更が必要** |
| **`port`** | **5432** | postmaster | 待ち受けのポート番号 |
| **`max_connections`** | **100** | postmaster | 同時接続の最大数 |
| `superuser_reserved_connections` | 3 | postmaster | スーパーユーザー専用に**予約する接続枠**（`max_connections` の内側） |
| `reserved_connections` | 0 | postmaster | 〔版〕16 で追加。`pg_use_reserved_connections` ロールのメンバー用の予約枠 |
| `unix_socket_directories` | `/tmp`（ビルド時の既定。Debian 系は `/var/run/postgresql`） | postmaster | Unix ドメインソケットの置き場 |
| `unix_socket_permissions` | 0777 | postmaster | ソケットファイルの権限 |
| `authentication_timeout` | 1min | sighup | 認証を完了するまでの制限時間 |
| **`password_encryption`** | **`scram-sha-256`** | user | `CREATE ROLE`／`ALTER ROLE` でパスワードを**保存する形式**（`scram-sha-256`／`md5`） |
| `ssl` | off | sighup | SSL/TLS を有効にする（`ssl_cert_file`・`ssl_key_file` が必要） |
| `tcp_keepalives_idle` など | | | TCP の死活確認（Silver の範囲外に近い） |

- **`listen_addresses` の既定は `localhost`**（本来の既定。実機の Docker イメージは雛形を `'*'` に書き換えている）。«外から繋がらない» ときは、①`listen_addresses`、②`pg_hba.conf`、③ファイアウォールの順に疑う。
- **`max_connections` を増やすと共有メモリを多く使う**。接続が多いなら**接続プーラ**（pgBouncer など）〔補足：製品名の紹介〕。

### パスワードの保存形式

```
$ psql -X -p 5433 -c "SET password_encryption='scram-sha-256'; CREATE ROLE alice LOGIN PASSWORD 'alicepw'"
$ psql -X -p 5433 -c "SET password_encryption='md5'; CREATE ROLE olduser LOGIN PASSWORD 'oldpw'"
WARNING:  setting an MD5-encrypted password
DETAIL:  MD5 password support is deprecated and will be removed in a future release of PostgreSQL.
$ psql -X -p 5433 -Atc "select rolname, left(rolpassword, 16) from pg_authid where rolname in ('alice','olduser') order by 1"
alice|SCRAM-SHA-256$40
olduser|md5e9cc12c94afa4
```

- `pg_authid.rolpassword` には、SCRAM は `SCRAM-SHA-256$...`、MD5 は **`md5` + 32桁の16進**。**平文のパスワードは保存されない**。
- 〔版〕 **`password_encryption` の既定は PostgreSQL 13 まで `md5`、14 から `scram-sha-256`**。**18 で MD5 は非推奨**になり、`CREATE ROLE`／`ALTER ROLE` が MD5 パスワードを設定すると警告を出す（`md5_password_warnings` で抑止）。**19 では MD5 認証に成功したときも警告**が出る（上の例）。
- 古い（MD5 しか使えない）クライアントのために `md5` を使う場合は、`pg_hba.conf` の方式も `md5` にしておく。**`pg_hba.conf` を `scram-sha-256` にするなら、ロールのパスワードも SCRAM で保存し直す**（8 節で実機確認）。

---

## 6. postgresql.conf：クライアント接続デフォルト

**セッションが始まったときの既定値**にあたる設定。ほとんどが `user` で、`SET` で変えられ、`ALTER ROLE`／`ALTER DATABASE` でも既定を変えられる。

| パラメータ | 既定 | 内容 |
| --- | --- | --- |
| **`search_path`** | `"$user", public` | 修飾なしの名前を探すスキーマの順（09 章） |
| `default_tablespace` | 空（`pg_default`） | `CREATE TABLE` などの既定の表領域 |
| `temp_tablespaces` | 空 | 一時ファイルや一時表の表領域 |
| **`default_transaction_isolation`** | `read committed` | トランザクション分離レベルの既定（11 章） |
| `default_transaction_read_only` | off | 読み取り専用のトランザクションを既定にする |
| **`statement_timeout`** | 0（無制限）ms | **1つの文の実行時間の上限**。超えるとキャンセル |
| `lock_timeout` | 0 ms | ロック待ちの上限 |
| `idle_in_transaction_session_timeout` | 0 ms | **`BEGIN` したまま放置**のセッションを切るまでの時間 |
| **`client_encoding`** | サーバー側が決める（`UTF8` など） | クライアントの文字コード |
| **`DateStyle`** | `ISO, MDY` | 日付の表示と入力の解釈順 |
| **`TimeZone`** | initdb が決める | セッションのタイムゾーン |
| `lc_messages` / `lc_monetary` / `lc_numeric` / `lc_time` | initdb が決める | メッセージ・通貨・数値・日時の**ロケール** |
| `default_text_search_config` | ロケールで決まる | 全文検索の設定 |
| **`shared_preload_libraries`** | 空 | **サーバー起動時に読み込む共有ライブラリ**（`pg_stat_statements` など）。**postmaster（要再起動）** |
| `session_preload_libraries` | 空 | 接続のたびに読み込む |
| `bytea_output` | `hex` | `bytea` の出力形式 |
| `extra_float_digits` | 1 | 浮動小数点の出力桁数 |

```
SHOW search_path;
SHOW TimeZone;
SET TIME ZONE 'Asia/Tokyo';
```

（これらは通常の `SET`／`SHOW` で、4 節の出力と同じ形。）

```
SET statement_timeout='100ms';
select pg_sleep(1);
ERROR:  canceling statement due to statement timeout
```

---

## 7. postgresql.conf：エラー報告とログ取得

**サーバーログをどこへ、いつ、何を出すか**。

### どこへ

| パラメータ | 既定 | 内容 |
| --- | --- | --- |
| **`log_destination`** | `stderr` | 出力先：`stderr`・`csvlog`・`jsonlog`（15 以降）・`syslog`・`eventlog`（Windows）。カンマで複数 |
| **`logging_collector`** | **off**（postmaster） | **標準エラーに出たログを集めてファイルに書く**子プロセスを使うか。再起動が必要 |
| `log_directory` | `log` | ログファイルを置くディレクトリ（`logging_collector` が on のとき。PGDATA からの相対） |
| `log_filename` | `postgresql-%Y-%m-%d_%H%M%S.log` | ファイル名（`strftime` の書式） |
| `log_rotation_age` | 1d（1440分） | **ファイルを切り替える間隔** |
| `log_rotation_size` | 10MB | **ファイルを切り替えるサイズ** |
| `log_truncate_on_rotation` | off | 同名ファイルがあれば**上書き**する（曜日名のファイル名で1週間の循環にするときに on） |
| `log_file_mode` | 0600 | ログファイルの権限 |

- 〔版〕 `log_directory` の既定は **PostgreSQL 10 から `pg_log` ではなく `log`**。
- `logging_collector = off` のときは、`pg_ctl start -l logfile` やサービスの管理側（systemd・コンテナ）が標準エラーを受ける。**この教材の実機でもログを `log.txt` に `pg_ctl -l` で受けている**。

### いつ（どの重大度から）

| パラメータ | 既定 | 内容 |
| --- | --- | --- |
| **`log_min_messages`** | **`warning`** | **サーバーログに出す最低の重大度** |
| **`client_min_messages`** | **`notice`** | **クライアントへ送る最低の重大度** |
| **`log_min_error_statement`** | **`error`** | **この重大度以上のエラーが出たとき、その SQL 文もログに出す** |
| **`log_min_duration_statement`** | **-1（無効）** ms | **この時間以上かかった文を実行時間つきでログに出す**。`0` で全文、`-1` で無効 |
| **`log_statement`** | **`none`** | **文をログに出す範囲**：`none`・`ddl`・`mod`・`all` |
| `log_duration` | off | 全文の実行時間を出す |

**重大度の並び**（左ほど細かく、右ほど重大）：

- `log_min_messages` の値：**`DEBUG5` `DEBUG4` `DEBUG3` `DEBUG2` `DEBUG1` `INFO` `NOTICE` `WARNING` `ERROR` `LOG` `FATAL` `PANIC`**
- `client_min_messages` の値：`DEBUG5` … `DEBUG1` `LOG` `NOTICE` `WARNING` `ERROR`（**`LOG` が `NOTICE` より前**）

> **引っかけ**：**`LOG` の順位が両者で違う**。`log_min_messages` では `LOG` は **`ERROR` より重大**（`ERROR` に設定しても `LOG` は出る）。`client_min_messages` では `LOG` は **`NOTICE` より軽い**。公式ドキュメントも «LOG はここでは `client_min_messages` と順位が違う» と書く。
>
> 〔版〕 19 の `log_min_messages` は、**プロセスの種類ごと**の設定も書ける文字列型になった。実機では `SET log_min_messages = 'walsender:debug1, autovacuum:debug1, error'` が通り、`SHOW` は `error, autovacuum:debug1, walsender:debug1` と整理して返した。**単独のレベル名だけの指定は従来どおり**（全プロセスに適用）。

### 何を出すか

| パラメータ | 既定 | 内容 |
| --- | --- | --- |
| **`log_line_prefix`** | `%m [%p] ` | **各行の先頭に付ける書式**。`%t` 時刻・`%m` ミリ秒つき時刻・`%p` プロセス ID・`%u` ユーザー・`%d` DB・`%a` アプリ名・`%h` ホスト・`%x` トランザクション ID・`%l` 行番号・`%q` セッション外では打ち切り・`%%` |
| **`log_connections`** | off | **接続を記録**。〔版〕18 で値の文字列化（`receipt`・`authentication`・`authorization`・`setup_durations`、`on`/`off` も可）。実機（19）の既定は空 |
| **`log_disconnections`** | off | 切断を記録（セッションの時間つき） |
| `log_checkpoints` | **on** | チェックポイントの記録。〔版〕**15 から既定 on**（14 まで off） |
| **`log_lock_waits`** | **on** | `deadlock_timeout`（既定 1 秒）を超えてロックを待ったときに記録（〔版〕**19 から既定 on**。18 以前は off） |
| `log_temp_files` | -1 | 指定サイズ以上の**一時ファイルの作成**を記録（`0` で全部） |
| `log_autovacuum_min_duration` | 10min | その時間以上かかった autovacuum を記録（〔版〕15 から既定 10 分、14 までは無効） |
| `log_hostname` | off | IP アドレスを逆引きしてホスト名で記録 |
| `log_error_verbosity` | `default` | エラー詳細の量：`terse`・`default`・`verbose` |
| `application_name` | | 接続のアプリ名（ログと `pg_stat_activity` に出る） |

**ログ設定の実験**（`ALTER SYSTEM` で設定して `pg_reload_conf()`）：

```
ALTER SYSTEM SET log_min_duration_statement = 0;
ALTER SYSTEM SET log_statement = 'ddl';
ALTER SYSTEM SET log_connections = 'authentication';
ALTER SYSTEM SET log_disconnections = on;
ALTER SYSTEM SET log_line_prefix = '%m [%p] %u@%d %a ';
SELECT pg_reload_conf();
```

```
$ psql -X -p 5433 -d sales -c "create table logt(id int)" -c "select * from nosuch_tbl"
CREATE TABLE
ERROR:  relation "nosuch_tbl" does not exist
LINE 1: select * from nosuch_tbl
                      ^
$ tail log.txt
2026-12-10 14:01:34.948 UTC [755] postgres@sales [unknown] LOG:  connection authenticated: user="postgres" method=trust (/tmp/pgdemo/pg_hba.conf:117)
2026-12-10 14:01:34.950 UTC [755] postgres@sales psql LOG:  statement: create table logt(id int)
2026-12-10 14:01:34.952 UTC [755] postgres@sales psql LOG:  duration: 2.039 ms
2026-12-10 14:01:34.952 UTC [755] postgres@sales psql ERROR:  relation "nosuch_tbl" does not exist at character 15
2026-12-10 14:01:34.952 UTC [755] postgres@sales psql STATEMENT:  select * from nosuch_tbl
2026-12-10 14:01:34.953 UTC [755] postgres@sales psql LOG:  disconnection: session time: 0:00:00.005 user=postgres database=sales host=[local]
```

- `log_statement = 'ddl'` で `CREATE TABLE` が `statement:` として記録された（`select` は対象外）。`log_min_duration_statement = 0` で**全文の実行時間**（`duration:`）が出る。
- エラーの後ろの **`STATEMENT:`** 行は、`log_min_error_statement`（既定 `error`）のおかげで出る。
- **`log_statement` の値**：`none`（なし）／**`ddl`**（`CREATE`・`ALTER`・`DROP`）／**`mod`**（DDL ＋ `INSERT`・`UPDATE`・`DELETE`・`TRUNCATE`・`COPY FROM`）／**`all`**（すべて）。

> **引っかけ**：**スロークエリを探すなら `log_min_duration_statement`**（時間のしきい値）。`log_statement = 'all'` は**全文を出す**もので、時間は出ない（`log_duration` と組み合わせる）。

---

## 8. pg_hba.conf：クライアント認証

**`pg_hba.conf`**（HBA＝host-based authentication）は、**«どこから・どの DB に・どのユーザーが・どの方法で接続できるか»** を決める。PGDATA にある。**変更は `reload` で反映**（再起動不要）。

### 書式

1行が1つの規則。**上から順に見て、最初に一致した行だけ**が使われる。**そこで認証に失敗しても、次の行は試さない**（«fall-through» しない）。**どの行にも一致しなければ接続は拒否される**。

```
local     database  user  method [options]
host      database  user  address  method [options]
hostssl   database  user  address  method [options]
hostnossl database  user  address  method [options]
```

| フィールド | 値 |
| --- | --- |
| **接続の型** | **`local`**（Unix ドメインソケット）・**`host`**（TCP/IP。SSL の有無を問わない）・**`hostssl`**（SSL 接続のみ）・**`hostnossl`**（SSL でない接続のみ）・`hostgssenc`／`hostnogssenc`（GSSAPI 暗号化の有無） |
| **database** | **`all`**・DB 名（カンマ区切りで複数）・**`sameuser`**（DB 名＝ユーザー名）・**`samerole`**・**`replication`**（物理レプリケーション接続。**DB の名前ではない**）・`@ファイル名`・正規表現（16 以降）〔版〕 |
| **user** | **`all`**・ロール名・**`+グループ名`（そのロールのメンバー）**・`@ファイル名` |
| **address**（`local` 以外） | **CIDR 表記**（`127.0.0.1/32`・`192.168.1.0/24`・`::1/128`）、**IP アドレスとネットマスクを別欄で**（`10.0.0.0 255.0.0.0`）、**`all`**・**`samehost`**・**`samenet`**、**ホスト名**（`.example.com` のようにドットで始めると後方一致） |
| **method** | 下表 |

### 認証方式

| 方式 | 内容 |
| --- | --- |
| **`trust`** | **無条件で許可**（パスワードも要らない）。**ローカルの開発用以外では使わない** |
| **`reject`** | **無条件で拒否**（特定のホストやユーザーを先に弾くのに使う） |
| **`scram-sha-256`** | **SCRAM-SHA-256 によるパスワード認証**。**パスワードを平文で流さない**。**現在の推奨** |
| **`md5`** | MD5 によるパスワード認証。SCRAM が使えない古いクライアント向け。〔版〕18 で非推奨 |
| **`password`** | **平文のパスワードを送る**。**暗号化していない回線では使わない** |
| **`peer`** | **OS のユーザー名を取得**し、それと同じ名前のロールとして接続する。**`local`（Unix ソケット）専用**で TCP/IP では使えない |
| **`ident`** | クライアントの ident サービスに OS のユーザー名を問い合わせる（**TCP/IP 用**。`local` で指定すると `peer` として扱われる） |
| `cert` | **SSL クライアント証明書**で認証（`hostssl` と組み合わせる） |
| `ldap`・`gss`・`sspi`・`pam`・`bsd`・`oauth` | 外部の認証基盤を使う |
| `radius` | 〔版〕**19 で削除された**（UDP 上の RADIUS が安全でないため） |

**既定の `pg_hba.conf`**（`initdb` が `--auth-local=trust --auth-host=scram-sha-256` で作ったもの）：

```
local   all             all                                     trust
host    all             all             127.0.0.1/32            scram-sha-256
host    all             all             ::1/128                 scram-sha-256
local   replication     all                                     trust
host    replication     all             127.0.0.1/32            scram-sha-256
host    replication     all             ::1/128                 scram-sha-256
```

（`initdb` が `-A` の指定なしだと、`local`／`host` どちらも `trust` になり警告が出る。03 章）

### 実機で確かめる

次の `pg_hba.conf` を書いて `pg_ctl reload`：

```
local   all   postgres                    peer
host    all   baduser   127.0.0.1/32    reject
host    sales alice     127.0.0.1/32    scram-sha-256
host    sales olduser   127.0.0.1/32    md5
host    all   all       127.0.0.1/32    scram-sha-256
local   all   all                       peer
```

**`pg_hba_file_rules` ビュー**で、ファイルがどう解釈されたか（エラーがあれば `error` 列に出る）を確認できる：

```
 line_number | type  | database | user_name  |  address  |     netmask     |  auth_method  | options | error
-------------+-------+----------+------------+-----------+-----------------+---------------+---------+-------
           1 | local | {all}    | {postgres} |           |                 | peer          |         |
           2 | host  | {all}    | {baduser}  | 127.0.0.1 | 255.255.255.255 | reject        |         |
           3 | host  | {sales}  | {alice}    | 127.0.0.1 | 255.255.255.255 | scram-sha-256 |         |
           4 | host  | {sales}  | {olduser}  | 127.0.0.1 | 255.255.255.255 | md5           |         |
           5 | host  | {all}    | {all}      | 127.0.0.1 | 255.255.255.255 | scram-sha-256 |         |
           6 | local | {all}    | {all}      |           |                 | peer          |         |
(6 rows)
```

接続を試す：

```
$ PGPASSWORD=alicepw psql -X -h 127.0.0.1 -p 5433 -U alice -d sales -Atc "select current_user"
alice
$ PGPASSWORD=wrong psql -X -h 127.0.0.1 -p 5433 -U alice -d sales -Atc "select current_user"
psql: error: connection to server at "127.0.0.1", port 5433 failed: FATAL:  password authentication failed for user "alice"
$ PGPASSWORD=badpw psql -X -h 127.0.0.1 -p 5433 -U baduser -d sales -Atc "select 1"
psql: error: connection to server at "127.0.0.1", port 5433 failed: FATAL:  pg_hba.conf rejects connection for host "127.0.0.1", user "baduser", database "sales", no encryption
$ PGPASSWORD=alicepw psql -X -h ::1 -p 5433 -U alice -d sales -Atc "select 1"
psql: error: connection to server at "::1", port 5433 failed: FATAL:  no pg_hba.conf entry for host "::1", user "alice", database "sales", no encryption
$ psql -X -p 5433 -U alice -d sales -Atc "select 1"
psql: error: connection to server on socket "/var/run/postgresql/.s.PGSQL.5433" failed: FATAL:  Peer authentication failed for user "alice"
```

| メッセージ | 意味 |
| --- | --- |
| `password authentication failed for user "alice"` | **一致した行はあったが、パスワードが違う** |
| `pg_hba.conf rejects connection for ...` | **`reject` の行に一致**した |
| `no pg_hba.conf entry for host ...` | **どの行にも一致しなかった**（IPv6 の `::1` の行が無い） |
| `Peer authentication failed for user "alice"` | **OS のユーザー名（`postgres`）と要求したロール名（`alice`）が違う** |

サーバーログにはどの行で一致したかが出る（`DETAIL:  Connection matched file ".../pg_hba.conf" line 3: "host sales alice ..."`）。

- **`md5` の行では、SCRAM 形式のパスワードのロールも認証できる**（サーバーが保存形式を見て SCRAM に切り替える）。逆に **`scram-sha-256` の行では、MD5 形式のパスワードのロールは認証できない**。実機（`olduser` は MD5 形式）：

```
$ PGPASSWORD=alicepw psql -X -h 127.0.0.1 -p 5433 -U alice -d sales -Atc "select 'alice via md5 line ok'"
alice via md5 line ok
$ PGPASSWORD=oldpw psql -X -h 127.0.0.1 -p 5433 -U olduser -d sales -Atc "select 'olduser via scram line ok'"
psql: error: connection to server at "127.0.0.1", port 5433 failed: FATAL:  password authentication failed for user "olduser"
```

  サーバーログには `User "olduser" does not have a valid SCRAM secret.` と出る。
- **MD5 パスワードで認証すると、19 では警告**（`WARNING:  authenticated with an MD5-encrypted password`）が出る。
- **`pg_hba.conf` に誤りがあると、reload してもそのファイルは読み込まれず、前のまま**になる：

```
LOG:  invalid authentication method "trusted"
CONTEXT:  line 1 of configuration file "/tmp/pgdemo/pg_hba.conf"
LOG:  /tmp/pgdemo/pg_hba.conf was not reloaded
```

- **`include`**・`include_if_exists`・`include_dir` で別ファイルを読める。`@users.txt` の形式で、ユーザー名や DB 名のリストをファイルから読むこともできる（無いファイルを指すと `pg_hba_file_rules` の `error` に `could not open file ...`）。
- 〔版〕 **`hostssl` の行は、`ssl = off` だと一致しない**（`pg_hba_file_rules` の `error` に `hostssl record cannot match because SSL is disabled` と出る）。

---

## 9. pg_ident.conf（ユーザー名のマッピング）

**OS のユーザー名と、データベースのロール名が違うとき**の対応表。`peer`・`ident`（と `gss`・`cert` など）の認証で、`pg_hba.conf` の方式の後ろに **`map=マップ名`** を付ける。

```
# pg_ident.conf
# MAPNAME   SYSTEM-USERNAME   PG-USERNAME
mymap       postgres          alice
```

```
# pg_hba.conf
local   sales   alice   peer map=mymap
```

```
$ psql -X -p 5433 -c "select map_name, sys_name, pg_username from pg_ident_file_mappings"
 map_name | sys_name | pg_username
----------+----------+-------------
 mymap    | postgres | alice
(1 row)

$ psql -X -p 5433 -U alice -d sales -Atc "select current_user"
alice
```

OS ユーザー `postgres` が、ロール `alice` として `peer` 認証で接続できた。`pg_ident_file_mappings` ビューでマップの解釈を確認できる。

---

## 10. 判断の型（まとめ）

| 問われ方 | まず疑う答え |
| --- | --- |
| 設定ファイルを変えたが反映されない | `postmaster` の設定は**再起動**が要る（`pending_restart`）。`sighup` の設定は **reload** |
| `pg_hba.conf` を変更した | **reload だけで反映**（再起動不要） |
| 設定値がどこから来たか／再起動が要るかを SQL で調べる | **`pg_settings`**（`source`・`context`・`pending_restart`） |
| セッションだけ・トランザクションだけ設定を変える | `SET`／**`SET LOCAL`** |
| 全体の既定を SQL で変える | **`ALTER SYSTEM`**（`postgresql.auto.conf` に書かれる） |
| ロール・DB ごとの既定 | `ALTER ROLE ... SET`／`ALTER DATABASE ... SET`（**ロールが DB に勝つ**） |
| 外のホストから接続できない | `listen_addresses`（既定 `localhost`）→ `pg_hba.conf` の `host` 行 → ファイアウォール |
| 認証に使う方式で平文を流さない | **`scram-sha-256`**（`password` は平文、`md5` は非推奨） |
| `local` 専用で OS のユーザー名を使う認証 | **`peer`**（TCP/IP 用は `ident`） |
| 先に弾く | **`reject`** の行を上に置く（最初に一致した行が勝つ） |
| 時間のかかった SQL をログに出す | **`log_min_duration_statement`** |
| DDL だけログに出す／更新系も出す／すべて出す | `log_statement` = **`ddl`／`mod`／`all`** |
| ログファイルに書き出して切り替える | `logging_collector = on`（再起動）・`log_rotation_age`・`log_rotation_size` |
| 接続・切断を記録 | `log_connections`・`log_disconnections` |
| 起動時にライブラリを読む（再起動要） | `shared_preload_libraries` |

---

## 事実と出典

| 事実 | 出典 |
| --- | --- |
| 設定ファイルの書式（`=` 省略可・単位・引用符・`include`・最後の行が有効）・ALTER SYSTEM・postgresql.auto.conf・SIGHUP での再読み込み・DB／ロールごとの既定 | <https://www.postgresql.org/docs/19/config-setting.html> |
| `pg_settings` の列（`context` `source` `pending_restart`）と context の意味 | <https://www.postgresql.org/docs/19/view-pg-settings.html> |
| `pg_file_settings`・`pg_hba_file_rules`・`pg_ident_file_mappings` | <https://www.postgresql.org/docs/19/view-pg-file-settings.html> ・ <https://www.postgresql.org/docs/19/view-pg-hba-file-rules.html> ・ <https://www.postgresql.org/docs/19/view-pg-ident-file-mappings.html> |
| 接続と認証のパラメータ（listen_addresses・port・max_connections・password_encryption ほか） | <https://www.postgresql.org/docs/19/runtime-config-connection.html> |
| クライアント接続デフォルトのパラメータ | <https://www.postgresql.org/docs/19/runtime-config-client.html> |
| エラー報告とログ取得のパラメータ・重大度の並び（`LOG` の順位が `client_min_messages` と違う） | <https://www.postgresql.org/docs/19/runtime-config-logging.html> |
| `pg_hba.conf` の書式・最初に一致した行・fall-through しない・各フィールド | <https://www.postgresql.org/docs/19/auth-pg-hba-conf.html> |
| 認証方式（trust・password・peer・ident・cert ほか）と pg_ident.conf のマップ | <https://www.postgresql.org/docs/19/client-authentication.html> ・ <https://www.postgresql.org/docs/19/auth-username-maps.html> |
| `SET`・`SHOW`・`RESET`・`ALTER SYSTEM`・`ALTER ROLE`・`ALTER DATABASE` | <https://www.postgresql.org/docs/19/sql-set.html> ・ <https://www.postgresql.org/docs/19/sql-show.html> ・ <https://www.postgresql.org/docs/19/sql-altersystem.html> |
| 14 で `password_encryption` の既定が `scram-sha-256` に | <https://www.postgresql.org/docs/14/release-14.html> |
| 15 で `log_checkpoints` の既定が on・`log_autovacuum_min_duration` の既定が10分に | <https://www.postgresql.org/docs/15/release-15.html> |
| 16 で `reserved_connections`・`pg_hba.conf` の正規表現 | <https://www.postgresql.org/docs/16/release-16.html> |
| 18 で MD5 パスワードを非推奨・`log_connections` の細分化 | <https://www.postgresql.org/docs/18/release-18.html> |
| 19 で MD5 認証成功時の警告・RADIUS 削除・`pg_hosts.conf` | <https://www.postgresql.org/docs/19/release-19.html> |
| 実機の出力（`pg_settings`・`pg_file_settings`・`pg_hba_file_rules`・ログ・エラーメッセージ） | PostgreSQL 19.0（公式 Docker イメージ）で実行 |
| 17 で `allow_alter_system` が追加・19 で `log_lock_waits` の既定が on | <https://www.postgresql.org/docs/17/release-17.html> ・ <https://www.postgresql.org/docs/19/release-19.html> |
| 10 で `log_directory` の既定が `pg_log` から `log` に | <https://www.postgresql.org/docs/10/release-10.html> |
| 15 で JSON 形式のログ出力（`jsonlog`） | <https://www.postgresql.org/docs/15/release-15.html> |
