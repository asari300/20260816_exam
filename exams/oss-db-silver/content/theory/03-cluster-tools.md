---
title: クラスタの作成と標準付属ツール（initdb・PGDATA・テンプレート・pg_ctl・psql・createdb ほか）
order: 3
field: クラスタの作成と標準付属ツール
desc: インストール方法・データベースクラスタとPGDATAの構造・initdbのオプション・template0とtemplate1の違い・pg_ctlの副コマンド・createuser/dropuser/createdb/dropdb・psqlの接続とメタコマンド・pg_config・pg_controldata・pg_isready・pg_resetwal
---

# クラスタの作成と標準付属ツール（initdb・PGDATA・テンプレート・pg_ctl・psql・createdb ほか）

試験範囲 **S2.1「インストール方法」**（重要度 2＝4%）と **S2.2「標準付属ツールの使い方」**（重要度 5＝10%）をあわせた章で、全体の **14%**。公式の FAQ によれば、Silver で問われるのは «コマンドの機能・使い方・オプション» であり、**コマンドの出力から何が読み取れるか**は Gold の範囲。コマンドは Linux 前提の表記（`$` プロンプトなど）で、OS 固有の動作は出ない。

| 試験範囲の用語・項目 | この章の節 |
| --- | --- |
| initdb コマンドの使い方 | 2・3 |
| データベースクラスタの概念と構造・PGDATA | 1 |
| template0・template1（テンプレートデータベース） | 4 |
| pg_ctl | 5 |
| createuser・dropuser・createdb・dropdb | 6 |
| psql・メタコマンド | 7 |
| pg_config・pg_controldata・pg_isready・pg_resetwal | 8 |

動作確認は PostgreSQL 19.0（公式 Docker イメージ・Debian）で行った。**この環境の都合で結果が実際の既定値と違うところ**（`listen_addresses`、既定のロケール）には注記した。

---

## 1. データベースクラスタとデータディレクトリ

- **データベースクラスタ**：**1つのサーバープロセス（postmaster）が管理するデータベースの集まり**。ファイルシステム上では**1つのディレクトリ**（データディレクトリ、環境変数名から **PGDATA** と呼ぶ）にすべてが入る。«クラスタ» は «サーバーを何台も束ねた構成» ではない。
- 初期化直後のクラスタには **`postgres`・`template0`・`template1`** の3つのデータベースがある。
- データディレクトリの場所に既定は無い（`/var/lib/postgresql/…`・`/var/lib/pgsql/…`・`/usr/local/pgsql/data` などが慣例）。パッケージ版は、そのパッケージが決めた場所と初期化用スクリプトを使う。

### PGDATA の中身（19.0 で実際に見たもの）

```
$ ls /tmp/pgdemo
base  global  pg_commit_ts  pg_dynshmem  pg_hba.conf  pg_hosts.conf  pg_ident.conf  pg_logical
pg_multixact  pg_notify  pg_replslot  pg_serial  pg_snapshots  pg_stat  pg_stat_tmp  pg_subtrans
pg_tblspc  pg_twophase  PG_VERSION  pg_wal  pg_xact  postgresql.auto.conf  postgresql.conf
```

| 名前 | 内容 |
| --- | --- |
| `PG_VERSION` | メジャーバージョン番号だけが入ったテキスト（`19`）。**データディレクトリの形式の版** |
| `base/` | **各データベースの実体**。下に **データベースの OID** の名前のディレクトリ（`1`＝template1、`4`＝template0、`5`＝postgres）が並び、その中にテーブルなどのファイルがある |
| `global/` | **クラスタ全体で共有**するカタログ（ロール・`pg_database`・表領域の定義など）と `pg_control` |
| `pg_wal/` | **WAL（先行書き込みログ）**のセグメント（既定 16 MB）。**手で消してはいけない** |
| `pg_xact/` | トランザクションの確定／中止の状態（commit log） |
| `pg_tblspc/` | **表領域**へのシンボリックリンク |
| `pg_commit_ts` `pg_multixact` `pg_subtrans` `pg_twophase` `pg_serial` `pg_snapshots` `pg_notify` `pg_replslot` `pg_logical` `pg_stat` `pg_dynshmem` | 内部状態のためのディレクトリ（**一つずつ覚える必要は無い**） |
| `postgresql.conf` | **メインの設定ファイル**（04 章） |
| `postgresql.auto.conf` | **`ALTER SYSTEM` が書く**設定ファイル。`postgresql.conf` の**後で**読まれ、優先される |
| `pg_hba.conf` | **クライアント認証**の設定（04 章） |
| `pg_ident.conf` | OS ユーザーとデータベースロールの対応表（ident・peer 認証のマップ） |
| `postmaster.pid` | **起動中だけ存在**するロックファイル。1行目がプロセス ID、続いてデータディレクトリ・起動時刻・ポート番号 |
| `pg_hosts.conf` | 〔版〕 **19 で追加**。SNI のホスト名と鍵の対応を書く設定ファイル（Silver の範囲外） |

```
$ head -1 /tmp/pgdemo/postmaster.pid; sed -n 2,4p /tmp/pgdemo/postmaster.pid
125
/tmp/pgdemo
1796910656
5433
```

- 〔版〕 **PostgreSQL 10 で `pg_xlog` が `pg_wal` に、`pg_clog` が `pg_xact` に改名された**（«log» と付くので不要なログと誤解して消し、データを失う事故が相次いだため）。コマンドも `pg_resetxlog` → `pg_resetwal`、`pg_receivexlog` → `pg_receivewal` に改名された。試験範囲の用語は新しい名前（`pg_resetwal`）。
- **ロール（ユーザー）はクラスタ全体で共有**され、データベースごとには持たない（`global/` にある）。
- `base/` の下の数字は OID。名前との対応は `SELECT oid, datname FROM pg_database` で分かる（4 節）。

---

## 2. インストール方法

| 方法 | 内容 |
| --- | --- |
| **パッケージ**（OS の標準または PGDG の公式リポジトリ） | `apt` や `dnf` で入れる。**初期化用のスクリプトや systemd のサービスが付く**。データディレクトリ・実行ファイルの場所は配布元の慣例（例：この Debian ベースのイメージでは `pg_config --bindir` が `/usr/lib/postgresql/19/bin`） |
| **ソースからビルド** | `./configure` → `make` → `make install`（root）。その後で **`postgres` ユーザーを作り、`initdb` でクラスタを初期化**する |
| **コンテナ**（公式 Docker イメージ） | 起動時にクラスタが無ければ `initdb` を実行する。この教材の確認はこの方法 |
| インストーラ（Windows など） | 〔補足：Windows 版は今回確認していない〕 |

- **サーバープロセスは root では動かせない**。専用の **OS ユーザー（慣例で `postgres`）** を作り、そのユーザーで `initdb` とサーバー起動を行う。root で実行すると拒否される：

```
$ initdb -D /tmp/pgroot          （root で実行）
initdb: error: cannot be run as root
initdb: hint: Please log in (using, e.g., "su") as the (unprivileged) user that will own the server process.
```

- パッケージ版では «パッケージの初期化手順を使うのが基本» で、`initdb` を直接実行しないこともある（Debian 系は `pg_createcluster`、RHEL 系は `postgresql-setup --initdb` など）〔補足：配布元ごとの手順は今回確認していない。公式ドキュメントも «パッケージの流儀を優先せよ» と述べる〕。
- データディレクトリの置き場所は、**専用のファイルシステムを用意し、その直下ではなくサブディレクトリにする**ことが勧められる（マウントポイント直下の `lost+found` が邪魔になるため）〔補足：公式ドキュメントの «Use of Secondary File Systems»〕。

---

## 3. initdb

`initdb` は **データベースクラスタを初期化する**。PostgreSQL のユーザー（OS）で実行する。**ディレクトリが空でなければ拒否する**（上書き事故の防止）。

```
$ initdb -D /tmp/pgdemo -U postgres --auth-local=trust --auth-host=scram-sha-256 --encoding=UTF8 --locale=C.UTF-8 -k
The files belonging to this database system will be owned by user "postgres".
This user must also own the server process.

The database cluster will be initialized with locale "C.UTF-8".
The default text search configuration will be set to "english".

Data page checksums are enabled.

creating directory /tmp/pgdemo ... ok
creating subdirectories ... ok
selecting dynamic shared memory implementation ... posix
selecting default "max_connections" ... 100
selecting default "shared_buffers" ... 128MB
selecting default time zone ... Etc/UTC
creating configuration files ... ok
running bootstrap script ... ok
performing post-bootstrap initialization ... ok
syncing data to disk ... ok

Success. You can now start the database server using:

    pg_ctl -D /tmp/pgdemo -l logfile start
```

| オプション | 意味 |
| --- | --- |
| `-D DIR`（`--pgdata`） | **データディレクトリ**。省略すると環境変数 **`PGDATA`** を使う（両方無いとエラー） |
| `-U NAME`（`--username`） | データベースの**スーパーユーザー名**（既定は **OS の実行ユーザー名**。`postgres` とは限らない） |
| `-E NAME`（`--encoding`） | 新しい DB の**既定の文字コード**（`template1` の文字コード）。`UTF8` など |
| `--locale=LOCALE` | 既定のロケール（`--lc-collate`・`--lc-ctype` などで個別にも指定可）。`--no-locale` は `C` と同じ |
| `-A METHOD`（`--auth`）、`--auth-local`、`--auth-host` | **`pg_hba.conf` に書く既定の認証方式**（ローカルソケット用と TCP/IP 用を分けられる） |
| `-W`（`--pwprompt`）、`--pwfile=FILE` | **スーパーユーザーにパスワードを付ける**（プロンプトで入力／ファイルから読む） |
| `-k`（`--data-checksums`）、`--no-data-checksums` | **データページのチェックサム**を有効／無効にする |
| `-X DIR`（`--waldir`） | **WAL を別のディレクトリ**に置く（`pg_wal` はそこへのシンボリックリンクになる） |
| `--wal-segsize=SIZE` | WAL セグメントの大きさ（MB、1〜1024 の2のべき乗） |
| `-g`（`--allow-group-access`） | データディレクトリを**グループが読める**権限（0750／0640）で作る |
| `-c NAME=VALUE`（`--set`） | `postgresql.conf` に入れる設定値を指定 |
| `-n`・`-N`・`-s`・`-S` | `-n` 失敗時に片付けない／`-N` ディスクへの同期を待たない／`-s` 内部設定を表示／`-S` 同期だけ行う |

- **ロケールと文字コードは、`initdb` 時に決めると後から変えられない**（`template1` と `template0` のもの）。ただし新しい DB は別の文字コードで作れる（4 節）。
- **`pg_ctl initdb`** でも初期化でき、`-o` で `initdb` のオプションを渡せる：`pg_ctl -D /tmp/pgx initdb -o "--no-instructions -A trust"`。〔版〕 試験範囲の旧版（Ver.2.0）には `pg_ctl initdb` が載っていたが、Ver.3.0 では削除されている。コマンド自体は 19 にもある。
- パスワードを付けず、`-A` も指定しないと、**ローカル接続が `trust`（パスワード不要）**になり、次の警告が出る。公式ドキュメントも «信頼できないローカルユーザーがいるなら `-W` と `-A scram-sha-256` を使え» と勧める：

```
initdb: warning: enabling "trust" authentication for local connections
initdb: hint: You can change this by editing pg_hba.conf or using the option -A, or --auth-local and --auth-host, the next time you run initdb.
```

- **データディレクトリの権限は 0700（グループ読み取りを許すなら 0750）でなければ、サーバーが起動しない**：

```
$ chmod 755 /tmp/pgx
$ postgres -D /tmp/pgx -p 5444
FATAL:  data directory "/tmp/pgx" has invalid permissions
DETAIL:  Permissions should be u=rwx (0700) or u=rwx,g=rx (0750).
```

- 〔版〕 **データページのチェックサムは、PostgreSQL 17 までは既定で無効（`-k` で有効化）、18 以降は既定で有効（`--no-data-checksums` で無効化）**。実機（19.0）でオプション無しの `initdb` は «Data page checksums are enabled.» と表示する。チェックサムはディスク上のデータ破損の検出に使う。
- 〔実機の注意〕 公式 Docker イメージは `postgresql.conf` の雛形を書き換えて `listen_addresses = '*'` にしてあるため、`initdb` した直後の設定が本来の既定（`localhost`）と違う。`pg_settings` の `boot_val` 列が本来の既定値で、実機では `listen_addresses` の `boot_val` は `localhost`、`setting` は `*` だった。

---

## 4. テンプレートデータベース

`CREATE DATABASE` は **既存のデータベースをコピーして**新しい DB を作る。**既定のコピー元が `template1`**。

| DB | 役割 | 接続 | 変更してよいか |
| --- | --- | --- | --- |
| **`template1`** | **新しい DB の既定の雛形**。ここに作ったオブジェクト（拡張・表・関数）は、以後作る DB にコピーされる | できる | 自分のサイトの共通設定を入れる用途で変えてよい |
| **`template0`** | **初期状態のまま変えない予備の雛形**。接続不可（`datallowconn = false`） | **できない** | **変えてはならない** |
| **`postgres`** | 管理ツールやユーザーが最初に接続する既定の DB。`template1` のコピー | できる | 削除・再作成してもよい（ただし多くのツールが存在を前提にする） |

```
$ psql -Xc "select oid, datname, datistemplate, datallowconn from pg_database order by oid"
 oid |  datname  | datistemplate | datallowconn
-----+-----------+---------------+--------------
   1 | template1 | t             | t
   4 | template0 | t             | f
   5 | postgres  | f             | t
(3 rows)

$ psql -d template0 -c 'select 1'
psql: error: connection to server on socket "/var/run/postgresql/.s.PGSQL.5433" failed: FATAL:  database "template0" is not currently accepting connections
```

**template1 に作ったものは新しい DB に入る**：

```
$ psql -Xc "CREATE TABLE common_tbl(id int)" -d template1
CREATE TABLE
$ createdb -e fromt1
CREATE DATABASE fromt1;
$ psql -X -d fromt1 -c '\dt'
             List of tables
 Schema |    Name    | Type  |  Owner
--------+------------+-------+----------
 public | common_tbl | table | postgres
(1 row)
```

**`template0` を使う場面**（`template1` のコピーは `template1` と同じ文字コード・ロケールでなければならないため）：

1. **文字コードやロケールが違う DB を作る**
2. **`pg_dump` のダンプを復元するための、まっさらな DB を作る**（`template1` に入れた独自のオブジェクトとダンプが衝突しないように）

```
$ createdb -e -E EUC_JP euc
CREATE DATABASE euc ENCODING 'EUC_JP';
createdb: error: database creation failed: ERROR:  encoding "EUC_JP" does not match locale "C.UTF-8"
DETAIL:  The chosen LC_CTYPE setting requires encoding "UTF8".

$ createdb -e -E EUC_JP -T template0 --locale=C euc
CREATE DATABASE euc ENCODING 'EUC_JP' TEMPLATE template0 LOCALE 'C';
```

```
$ psql -Xl | grep -E "euc|Name"
   Name    |  Owner   | Encoding | Locale Provider | Collate |  Ctype  | Locale | ICU Rules |   Access privileges
 euc       | postgres | EUC_JP   | libc            | C       | C       |        |           |
```

**コピー元に他の接続があると失敗する**（`template1` を誰かが使っている間は作れない）：

```
$ createdb -T template1 busy4
createdb: error: database creation failed: ERROR:  source database "template1" is being accessed by other users
DETAIL:  There is 1 other session using the database.
```

〔実機の観察〕 19.0 では、他の接続が数秒で切れる場合、`CREATE DATABASE` はすぐ失敗せず**しばらく待ってから**成功した（切れなければ上のエラー）。待つ時間の厳密な長さは確認していない。

- `-T`（`--template`）は `CREATE DATABASE ... TEMPLATE ...` に対応。**存在しないテンプレートを指定すると `template database "nosuch" does not exist`**。
- **`datistemplate = true`** のDBは、CREATEDB 権限を持つ**誰でも**コピー元にできる。false なら**スーパーユーザーか所有者だけ**。
- **`CREATE DATABASE` は、コピー元のデータベースレベルの `GRANT` 権限をコピーしない**（新しい DB は既定の権限になる）。
- `template1` を壊したら、`template0` から作り直せる（`datistemplate` を一度 false にして DROP する）。
- 〔版〕 PostgreSQL 15 以降の `CREATE DATABASE` は、既定で **`STRATEGY = WAL_LOG`**（ブロックごとに WAL に書いてコピー。小さいテンプレートに有利。コピーのためのチェックポイントが要らない）。以前の方式は `FILE_COPY` として選べる。Silver の範囲外。

---

## 5. pg_ctl

`pg_ctl` は **サーバーの起動・停止・再起動・設定の再読み込み・状態確認・昇格**を行う付属ツール。データディレクトリは **`-D`**（または環境変数 `PGDATA`）で指す。**PostgreSQL のユーザーで実行**する。

| 副コマンド | 動作 |
| --- | --- |
| `init`（`initdb`） | クラスタの初期化（`initdb` のラッパー。オプションは `-o`） |
| `start` | **起動**。`-l FILE` でサーバーログの出力先、`-o "OPTIONS"` で `postgres` に渡すオプション（例：ポート `-p 5433`） |
| `stop` | **停止**。`-m smart`・`fast`・`immediate`（06 章で詳しく） |
| `restart` | 停止→起動。`-m` で停止の方式を指定 |
| `reload` | **設定ファイルを再読み込み**（`SIGHUP`）。プロセスは止めない（04 章） |
| `status` | 起動中か（起動中なら PID とコマンドラインを表示） |
| `promote` | **スタンバイをプライマリへ昇格**（10 章） |
| `logrotate` | ログファイルをローテーション |
| `kill SIGNAME PID` | プロセスにシグナルを送る |

```
$ pg_ctl -D /tmp/pgdemo -o "-p 5433" -l /tmp/pgdemo/log.txt start
waiting for server to start.... done
server started
$ pg_ctl -D /tmp/pgdemo status
pg_ctl: server is running (PID: 416)
/usr/lib/postgresql/19/bin/postgres "-p" "5433"
$ pg_ctl -D /tmp/pgdemo reload
server signaled
$ pg_ctl -D /tmp/pgdemo stop
waiting for server to shut down.... done
server stopped
$ pg_ctl -D /tmp/pgdemo status; echo "exit=$?"
pg_ctl: no server running
exit=3
```

- **停止状態の `status` は終了コード 3**。
- 〔版〕 **PostgreSQL 10 から、すべての `pg_ctl` 操作が既定で完了まで待つ**（以前は `start` 以外は `-w` が必要だった）。待たせないときは `-W`。
- `pg_ctl` を使わず、`postgres -D DIR` を直接実行しても起動できる（フォアグラウンド）。OS のサービス（systemd など）で起動する構成も多い。

---

## 6. createuser・dropuser・createdb・dropdb

OS のコマンドラインから、**SQL を使わずに**ロールや DB を作る・消すラッパー。内部で対応する SQL を実行する。**`-e`（`--echo`）を付けると送った SQL が見える**。

| コマンド | 実行される SQL | 主なオプション |
| --- | --- | --- |
| **`createuser`** | `CREATE ROLE ... LOGIN`（ロールを作る） | `-s` スーパーユーザー・`-d` DB 作成可・`-r` ロール作成可・`-P`（`--pwprompt`）パスワードを聞く・`-g`（`--member-of`）所属させるロール・`--no-login`・`-e`・`--interactive` |
| **`dropuser`** | `DROP ROLE` | `-i`（`--interactive`）確認する・`--if-exists`・`-e` |
| **`createdb`** | `CREATE DATABASE` | `-O` 所有者・`-T` テンプレート・`-E` 文字コード・`--locale`・`-e` |
| **`dropdb`** | `DROP DATABASE` | `--if-exists`・`-f`（`--force`）接続を切って削除・`-i`・`-e` |

共通の接続オプションは **`-h`（ホスト）・`-p`（ポート）・`-U`（ユーザー）・`-w`（パスワードを聞かない）・`-W`（パスワードを聞く）**。

```
$ createuser -e alice
CREATE ROLE alice NOSUPERUSER NOCREATEDB NOCREATEROLE INHERIT LOGIN NOREPLICATION NOBYPASSRLS;
$ createuser -e --createdb --login bob
CREATE ROLE bob NOSUPERUSER CREATEDB NOCREATEROLE INHERIT LOGIN NOREPLICATION NOBYPASSRLS;
$ createuser -e --no-login --role=alice carol
CREATE ROLE carol NOSUPERUSER NOCREATEDB NOCREATEROLE INHERIT NOLOGIN NOREPLICATION NOBYPASSRLS IN ROLE alice;
（`--role` は 16 で非推奨。今は `-g` / `--member-of`）
$ createuser -e -s boss
CREATE ROLE boss SUPERUSER CREATEDB CREATEROLE INHERIT LOGIN NOREPLICATION NOBYPASSRLS;
$ dropuser -e bob
DROP ROLE bob;
$ createdb -e -O alice -T template1 -E UTF8 sales
CREATE DATABASE sales OWNER alice ENCODING 'UTF8' TEMPLATE template1;
$ dropdb -e --if-exists nosuchdb
NOTICE:  database "nosuchdb" does not exist, skipping
DROP DATABASE IF EXISTS nosuchdb;
$ dropdb nosuchdb
dropdb: error: database removal failed: ERROR:  database "nosuchdb" does not exist
```

- **`createuser` が作るロールは、SQL の `CREATE ROLE` と違って最初から `LOGIN` が付く**（`CREATE ROLE` 単独はログイン不可。`CREATE USER` は `LOGIN` 付き）。06 章で比べる。
- **`createuser -s` は `SUPERUSER CREATEDB CREATEROLE` をまとめて付ける**。
- `createuser` は既定でパスワードを設定しない。**`-P`** で対話的に入力させる。
- **`dropdb` は他の接続があると失敗する**。`-f`（`--force`、PostgreSQL 13 以降の `DROP DATABASE ... WITH (FORCE)`）は接続を強制終了してから削除する〔版〕。
- 接続先・ユーザーを省略すると、**環境変数（`PGHOST` `PGPORT` `PGUSER`）→ 既定（Unix ソケット・5432・OS のユーザー名）**の順で決まる。

---

## 7. psql

`psql` は **対話型のターミナル**で、SQL とメタコマンドを使う。

### 接続

```
psql [オプション] [DB名 [ユーザー名]]
```

| オプション | 意味 |
| --- | --- |
| `-h HOST` / `-p PORT` / `-U USER` / `-d DBNAME` | 接続先（既定はソケット・5432・OS のユーザー名・ユーザー名と同名の DB） |
| `-W` / `-w` | パスワードを必ず聞く／決して聞かない |
| `-c "SQL"` | **1つのコマンドを実行して終了**（複数回指定できる） |
| `-f FILE` | **ファイルの SQL を実行**して終了 |
| `-l` | データベース一覧を表示して終了（`\l` と同じ） |
| `-X` | **`~/.psqlrc` を読まない** |
| `-A`・`-t`・`-F SEP`・`--csv` | 整列しない／見出しと行数を出さない／区切り文字／CSV 出力 |
| `-v NAME=VALUE` | **変数**を設定（`:name` で参照） |
| `-a`・`-e`・`-E` | 入力を表示／送った SQL を表示／メタコマンドが内部で送る SQL を表示 |
| `-1`（`--single-transaction`） | `-f` の全体を**1つのトランザクション**で実行 |
| `--version` | バージョン |

```
$ psql -X "postgresql://boss@localhost:5433/sales?connect_timeout=3" -c 'select 1 as ok'      （接続文字列の形式）
$ psql -X "host=localhost port=5433 dbname=sales user=boss" -tAc 'select 2'                    （key=value の形式）
```

（これらは TCP 接続でパスワード認証を要求したため、実行すると `Password for user boss:` を聞かれる。環境変数 **`PGPASSWORD`**、パスワードファイル **`~/.pgpass`**、サービスファイルでも渡せる。）

```
$ psql -X -d sales -tA -F ',' -c "select 1 as a, 'x' as b"
1,x
$ psql -X -d sales --csv -c "select 1 as a, 'x,y' as b"
a,b
1,"x,y"
$ psql -X -d sales -f /tmp/q.sql
 src
-----
   1
(1 row)
$ psql -XAtl | head -3
demo|postgres|UTF8|libc|C.UTF-8|C.UTF-8|||
postgres|postgres|UTF8|libc|C.UTF-8|C.UTF-8|||
sales|alice|UTF8|libc|C.UTF-8|C.UTF-8|||
```

- **終了コード**（実機）：SQL エラー（存在しない表）で **1**、存在しない DB に接続できなかったときは **2**。公式の説明は «0＝正常終了、1＝psql 自身の致命的エラー、2＝接続が切れて非対話、3＝スクリプトでエラーが起き `ON_ERROR_STOP` が設定されていた»。
- **`-c` ではメタコマンドと SQL を混ぜられない**（SQL 文字列は1つの文として送られる）。変数の置換（`:name`）も **`-c` の中では効かない**（標準入力か `-f` を使う）：

```
$ psql -X -d sales -v name=alice -tAc "select :'name'"
ERROR:  syntax error at or near ":"
LINE 1: select :'name'
               ^
```

### メタコマンド（バックスラッシュコマンド）

**`\` で始まるコマンドは SQL ではなく psql が解釈する**。サーバーには送られない（`\d` 系は内部でカタログを問い合わせる）。

| メタコマンド | 内容 |
| --- | --- |
| `\?` / `\h [コマンド]` | メタコマンドの一覧／**SQL コマンドの構文ヘルプ** |
| `\q` | psql を終了 |
| `\l`（`\l+`） | データベース一覧 |
| `\c DB [USER]` | **別の DB／ユーザーに接続し直す** |
| `\conninfo` | 現在の接続情報 |
| `\d [名前]` / `\d+ 名前` | **表・ビュー・シーケンス・インデックスなどの構造**（`+` で詳細） |
| `\dt` `\di` `\dv` `\ds` `\dm` | **表／インデックス／ビュー／シーケンス／マテリアライズドビュー**の一覧 |
| `\dn` `\df` `\dx` `\dT` `\dD` | **スキーマ／関数／拡張／データ型／ドメイン**の一覧 |
| `\du` `\dg` | **ロール**の一覧（同じもの） |
| `\dp` `\z` | **アクセス権限**の一覧（同じもの） |
| `\x` | **拡張表示**（1列1行）の切り替え |
| `\timing` | 実行時間の表示の切り替え |
| `\a` `\t` `\H` `\pset` | 整列なし／見出しなし／HTML／表示オプション |
| `\set NAME VALUE` | **psql の変数**を設定。`:NAME` で参照 |
| `\echo` / `\! コマンド` | メッセージを表示／**シェルコマンド**を実行 |
| `\i FILE` | **ファイルの SQL を実行** |
| `\o FILE` | **出力をファイルへ**（もう一度 `\o` だけで戻す） |
| `\g`・`\gset`・`\gexec` | **直前のクエリを実行**／結果を変数へ／**結果の各行を SQL として実行** |
| `\watch` | クエリを一定間隔で繰り返す |
| `\sf 関数` / `\sv ビュー` | **関数／ビューの定義を表示** |
| `\copy` | **クライアント側のファイルへ**入出力（05 章） |
| `\encoding` | クライアントの文字コード |
| `\password [ロール]` | **ロールのパスワードを変更**（入力を表示せず、ハッシュ化して送る） |

```
\c sales
You are now connected to database "sales" as user "postgres".
```

```
\d hr.emp
                  Table "hr.emp"
 Column |  Type   | Collation | Nullable | Default
--------+---------+-----------+----------+---------
 id     | integer |           | not null |
 name   | text    |           |          |
 dept   | text    |           |          |
Indexes:
    "emp_pkey" PRIMARY KEY, btree (id)
    "emp_dept_idx" btree (dept)
```

```
\dn
      List of schemas
  Name  |       Owner
--------+-------------------
 hr     | postgres
 public | pg_database_owner
(2 rows)
```

```
\x
Expanded display is on.
SELECT * FROM hr.emp WHERE id = 1;
-[ RECORD 1 ]
id   | 1
name | 佐藤
dept | 営業
```

```
\set myid 2
SELECT * FROM hr.emp WHERE id = :myid;
 id | name | dept
----+------+------
  2 | 鈴木 | 開発
(1 row)

\echo :myid :DBNAME :USER
2 sales postgres
```

```
\o /tmp/out.txt
SELECT 1;
\o
\! cat /tmp/out.txt
 ?column?
----------
        1
(1 row)
```

```
\sv hr.emp_v
CREATE OR REPLACE VIEW hr.emp_v AS
 SELECT id,
    name
   FROM hr.emp
```

```
SELECT format('CREATE TABLE hr.t%s(id int)', g) FROM generate_series(1,2) g \gexec
CREATE TABLE
CREATE TABLE
```

```
\h DROP INDEX
Command:     DROP INDEX
Description: remove an index
Syntax:
DROP INDEX [ CONCURRENTLY ] [ IF EXISTS ] name [, ...] [ CASCADE | RESTRICT ]
```

- 〔版〕 `\conninfo` の出力は **PostgreSQL 18 以降の psql で表形式**（Parameter／Value）に変わった（それ以前は1行の文章）。
- **`\copy` はメタコマンド（クライアント側）、`COPY` は SQL（サーバー側）**。違いは 05 章。
- 〔版〕 `\watch` の間隔と回数を名前付きで指定する形（`\watch i=1 c=2`）は PostgreSQL 16 から使える。

> **引っかけ**：メタコマンドの末尾に `;` は不要（付けても無視されるものが多い）。SQL は `;` が要る。**`\dt` は表だけ**で、ビューは `\dv`、シーケンスは `\ds`、インデックスは `\di`。

---

## 8. pg_config・pg_controldata・pg_isready・pg_resetwal

### pg_config

**インストールされた PostgreSQL のビルド情報**（実行ファイル・設定ファイル・ライブラリの場所、バージョン、コンパイラのオプション）を表示する。拡張機能のビルドで使う。

```
$ pg_config --version; pg_config --bindir; pg_config --sharedir; pg_config --sysconfdir; pg_config --pkglibdir
PostgreSQL 19.0 (Debian 19.0-2.pgdg13+1)
/usr/lib/postgresql/19/bin
/usr/share/postgresql/19
/etc/postgresql-common
/usr/lib/postgresql/19/lib
```

### pg_controldata

**`pg_control` ファイル（クラスタの制御情報）の内容を表示**する。データディレクトリを `-D`（または `PGDATA`）で指す。**サーバーが止まっていても読める**。

```
$ pg_controldata -D /tmp/pgdemo | head -9
pg_control version number:            1905
Catalog version number:               202610061
Database system identifier:           7717673359380865342
Database cluster state:               in production
pg_control last modified:             Thu 10 Dec 2026 01:54:17 PM UTC
Latest checkpoint location:           0/0175F200
Latest checkpoint's REDO location:    0/0175F200
Latest checkpoint's REDO WAL file:    000000010000000000000001
Latest checkpoint's TimeLineID:       1
```

| 項目 | 意味 |
| --- | --- |
| **Database cluster state** | `in production`（稼働中）・`shut down`（正常停止）・`in crash recovery`・`in archive recovery` など |
| **Database system identifier** | クラスタ固有の ID（バックアップとスタンバイが同じクラスタ由来かの確認に使う） |
| **Latest checkpoint location / REDO location** | 直近のチェックポイントの WAL 上の位置（クラッシュ回復はここから WAL を再生する） |
| **TimeLineID** | タイムライン（PITR やフェイルオーバーで増える） |
| Catalog version number | カタログの版。**メジャーバージョンが違うと互換性がない** |

停止した後は `Database cluster state: shut down`。

### pg_isready

**サーバーが接続を受け付けるかを調べる**。出力は1行、結果は**終了コード**で判断できる（死活監視・起動待ちのスクリプトに使う）。

| 終了コード | 意味 |
| --- | --- |
| **0** | **接続を受け付けている** |
| **1** | **接続を拒否している**（起動処理中など） |
| **2** | **応答がない** |
| **3** | **接続の試行をしなかった**（引数が不正など） |

```
$ pg_isready -p 5433; echo "exit=$?"
/var/run/postgresql:5433 - accepting connections
exit=0
$ pg_isready -p 5999; echo "exit=$?"
/var/run/postgresql:5999 - no response
exit=2
$ pg_isready -h localhost -p 5433 -d demo -U postgres
localhost:5433 - accepting connections
```

- **接続を実際に確立しない（認証までは進まない）ので、パスワードも不要**。`-h` `-p` `-d` `-U` `-t`（タイムアウト秒）を取る。

### pg_resetwal

**WAL をクリアし、`pg_control` の情報をリセットする。最後の手段**。WAL や `pg_control` が壊れてサーバーが起動できないときだけ使う。

```
$ pg_resetwal -n -D /tmp/pgdemo
Current pg_control values:

pg_control version number:            1905
Catalog version number:               202610061
Database system identifier:           7717673359380865342
Latest checkpoint's TimeLineID:       1
...
Values to be changed:

First log segment after reset:        000000010000000000000006
```

| オプション | 意味 |
| --- | --- |
| `-n`（`--dry-run`） | **実際には変更せず**、再構築した値と変更予定の値を表示（事前確認用） |
| `-f`（`--force`） | **安全でない状況でも強制**（サーバーが正常に停止していなかった場合など） |
| `-D DIR` | データディレクトリ |

- **サーバーを止めてから実行**する。**実行後は、未反映の WAL が失われてデータの整合性が崩れる**可能性がある。使った後は **`pg_dump` で取り出して、新しいクラスタに入れ直す**のが定石。
- 通常のクラッシュ回復（起動時の自動回復）では使わない。**WAL ファイルを手で消す代わりに使うものでもない**。
- 〔版〕 旧名は **`pg_resetxlog`**（10 で改名）。

---

## 9. 判断の型（まとめ）

| 問われ方 | まず疑う答え |
| --- | --- |
| クラスタを初期化するコマンド | **`initdb`**（`pg_ctl initdb` でも可） |
| 初期化先を指定する | `-D` または環境変数 **`PGDATA`** |
| ロケール・文字コードが違う DB を作る／ダンプ復元用のまっさらな DB | **`template0`** をコピー元にする |
| 新しい DB の既定のコピー元・共通オブジェクトを置く場所 | **`template1`** |
| 接続できないテンプレート | `template0`（`datallowconn = false`） |
| 起動中だけ存在するファイル | `postmaster.pid` |
| 設定を再読み込み（再起動不要） | `pg_ctl reload` |
| サーバーが動いているか（終了コード） | `pg_isready`：0 受付・1 拒否・2 応答なし・3 試行なし |
| クラスタの状態・チェックポイントを見る | `pg_controldata` |
| 実行ファイルの場所などビルド情報 | `pg_config` |
| WAL を捨ててでも起動したい（最後の手段） | `pg_resetwal`（`-n` で事前確認） |
| SQL を使わずロール／DB を作る・消す | `createuser`／`dropuser`／`createdb`／`dropdb`（`-e` で SQL を表示） |
| psql で SQL を1つ実行／ファイルを実行 | `-c`／`-f` |
| psql で表の構造・ヘルプ | `\d`／`\h` |

---

## 事実と出典

| 事実 | 出典 |
| --- | --- |
| データベースクラスタ・データディレクトリ・`initdb`・root で実行しない・権限 0700／0750・`pg_ctl initdb`・trust 認証の注意 | <https://www.postgresql.org/docs/19/creating-cluster.html> |
| `initdb` のオプション一覧（実機の `initdb --help` と一致を確認） | <https://www.postgresql.org/docs/19/app-initdb.html> |
| データベースクラスタの内部構造（PGDATA の各ファイル・ディレクトリ） | <https://www.postgresql.org/docs/19/storage-file-layout.html> |
| テンプレートデータベース（template0・template1・datistemplate・datallowconn・コピー中は他の接続不可） | <https://www.postgresql.org/docs/19/manage-ag-templatedbs.html> |
| `CREATE DATABASE`（TEMPLATE・ENCODING・STRATEGY） | <https://www.postgresql.org/docs/19/sql-createdatabase.html> |
| ソースからのビルド手順（configure・make・make install） | <https://www.postgresql.org/docs/19/install-make.html> |
| `pg_ctl` の副コマンドとオプション | <https://www.postgresql.org/docs/19/app-pg-ctl.html> |
| `createuser`・`dropuser`・`createdb`・`dropdb` | <https://www.postgresql.org/docs/19/app-createuser.html> ・ <https://www.postgresql.org/docs/19/app-dropuser.html> ・ <https://www.postgresql.org/docs/19/app-createdb.html> ・ <https://www.postgresql.org/docs/19/app-dropdb.html> |
| `psql` のオプション・終了コード・メタコマンド | <https://www.postgresql.org/docs/19/app-psql.html> |
| `pg_config`・`pg_controldata` | <https://www.postgresql.org/docs/19/app-pgconfig.html> ・ <https://www.postgresql.org/docs/19/app-pgcontroldata.html> |
| `pg_isready` の終了コード 0／1／2／3 | <https://www.postgresql.org/docs/19/app-pg-isready.html> |
| `pg_resetwal`（最後の手段・`-n`・`-f`） | <https://www.postgresql.org/docs/19/app-pgresetwal.html> |
| 10 で `pg_xlog`→`pg_wal`・`pg_clog`→`pg_xact`・`pg_resetxlog`→`pg_resetwal`・`pg_ctl` が既定で完了を待つ | <https://www.postgresql.org/docs/19/release-10.html> |
| 18 で `initdb` の既定がデータチェックサム有効に | <https://www.postgresql.org/docs/18/release-18.html> |
| 19 で `pg_hosts.conf` が追加 | <https://www.postgresql.org/docs/19/release-19.html> |
| 実機の出力（`initdb`・`pg_ctl`・`pg_controldata`・`pg_isready`・`pg_resetwal -n`・`createdb -e` ほか） | PostgreSQL 19.0（公式 Docker イメージ）で実行 |
| `\conninfo` が表形式になったのは 18、`\watch` の `i=` `c=` が 16、`dropdb -f`（`DROP DATABASE ... FORCE`）が 13、`CREATE DATABASE` の既定が `WAL_LOG` になったのが 15、`createuser --role` の非推奨が 16 | 各版のリリースノート <https://www.postgresql.org/docs/18/release-18.html> ・ <https://www.postgresql.org/docs/16/release-16.html> ・ <https://www.postgresql.org/docs/13/release-13.html> ・ <https://www.postgresql.org/docs/15/release-15.html> |
