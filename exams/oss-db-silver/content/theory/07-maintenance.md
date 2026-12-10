---
title: VACUUM・統計・システム情報（VACUUM・ANALYZE・autovacuum・統計ビュー・EXPLAIN・システムカタログ）
order: 7
field: VACUUM・統計・システム情報
desc: 不要領域とMVCC・VACUUM/VACUUM FULL/ANALYZE・autovacuumのしきい値・REINDEX/CLUSTER/REPACK・テーブルサイズ関数・pg_stat_*ビュー・EXPLAINの読み方・システムカタログとinformation_schema
---

# VACUUM・統計・システム情報（VACUUM・ANALYZE・autovacuum・統計ビュー・EXPLAIN・システムカタログ）

試験範囲 **S2.5「基本的な運用管理作業」のうち、VACUUM・統計情報・システム情報**（S2.5 の重要度 7 のうち、この章に半分の **3.5**。全体の **3.5%**。S2.6 という項目はない）。**VACUUM と VACUUM FULL の違い**、**ANALYZE の役割**、**統計ビューの名前**がよく問われる。

| 試験範囲の項目（番号と用語だけ） | この章の節 |
| --- | --- |
| VACUUM・VACUUM FULL・ANALYZE・autovacuum | 1〜4 |
| REINDEX・CLUSTER（と 19 の REPACK） | 5 |
| データベース・テーブルのサイズ | 6 |
| 統計情報ビュー・ `pg_stat_activity`・`pg_locks` | 7 |
| 実行計画（EXPLAIN） | 8 |
| システムカタログ・`information_schema`・バージョン確認 | 9 |

実機は PostgreSQL 19.0。出力の見た目が版で変わる箇所は〔版〕で示す。

---

## 1. なぜ VACUUM が要るのか（MVCC の後始末）

PostgreSQL の MVCC は、**更新・削除で古い行を消さずに «不要になった行（dead tuple）» として残す**（01 章）。**そのままでは領域が増え続ける**ので、**VACUUM が不要な行を回収して再利用できるようにする**。

```
DELETE FROM v1 WHERE id <= 5000;
DELETE 5000
SELECT n_live_tup, n_dead_tup FROM pg_stat_user_tables WHERE relname='v1';
 n_live_tup | n_dead_tup
------------+------------
       5000 |       5000
SELECT pg_size_pretty(pg_relation_size('v1'));
 1384 kB                               ← 削除してもファイルは縮まない
```

`VACUUM` を実行：

```
VACUUM (VERBOSE) v1;
INFO:  vacuuming "maint.public.v1"
INFO:  finished vacuuming "maint.public.v1": index scans: 1
pages: 0 removed, 173 remain, 173 scanned (100.00% of total), 0 eagerly scanned
tuples: 5000 removed, 5000 remain, 0 are dead but not yet removable
...
visibility map: 173 pages set all-visible, 86 pages set all-frozen (0 were all-visible)
...
SELECT n_live_tup, n_dead_tup, last_vacuum, vacuum_count FROM pg_stat_user_tables WHERE relname='v1';
 n_live_tup | n_dead_tup |          last_vacuum          | vacuum_count
------------+------------+-------------------------------+--------------
       5000 |          0 | 2026-12-10 16:51:40.843019+00 |            1
SELECT pg_size_pretty(pg_relation_size('v1'));
 1384 kB                               ← 通常の VACUUM でもファイルは縮まない
INSERT INTO v1 SELECT g, repeat('y',100) FROM generate_series(10001, 12000) g;
SELECT pg_size_pretty(pg_relation_size('v1'));
 1384 kB                               ← 回収した領域に新しい行が入った（ファイルは増えない）
```

- **通常の `VACUUM` は不要行の領域を «再利用可能» にするだけで、ファイルは OS に返さない**（**末尾が空なら縮む**ことがある）。**ほかのセッションの読み書きを妨げない**（`SHARE UPDATE EXCLUSIVE` ロック）。
- `tuples: 5000 removed, 5000 remain, 0 are dead but not yet removable` の **«not yet removable»** は、**古いトランザクションがまだ見ている行は回収できない**という意味。**長いトランザクションを放置すると VACUUM が効かない**。

**VACUUM の主な役割**：

1. **不要行の回収**（領域の再利用）
2. **可視性マップ（visibility map）の更新**（`all-visible` が付いたページは、インデックスオンリースキャンや次の VACUUM で飛ばせる）
3. **XID の凍結**（freeze。トランザクション ID の周回〔約 21 億〕対策。`relfrozenxid` を進める）
4. **統計の更新**（`VACUUM ANALYZE` のとき）

---

## 2. VACUUM FULL

```
VACUUM FULL VERBOSE v1;
INFO:  repacking "public.v1" in physical order
INFO:  "public.v1": found 0 removable, 7000 nonremovable row versions in 173 pages
VACUUM
SELECT pg_size_pretty(pg_relation_size('v1'));
 968 kB                                ← 1384 kB から縮んだ
```

- **`VACUUM FULL` は表を «新しいファイルに作り直す»**（実機：`relfilenode` が変わった）。**不要行を取り除いて詰め、ファイルを小さくして OS に返す**。
- **作り直しの間、表に `ACCESS EXCLUSIVE` ロックがかかり、読み書きとも待たされる**。**元の表と同じ大きさの空きディスクが一時的に必要**。**インデックスも作り直される**。
- **通常運用では多用しない**（大量の削除の後など、**ファイルを縮めたいとき**だけ）。

```
SELECT relfilenode FROM pg_class WHERE relname='v1';   16927
VACUUM v1;            → relfilenode 16927（変わらない）
VACUUM FULL v1;       → relfilenode 16933（変わった）
SELECT pg_relation_filepath('v1');
 base/16912/16933                      ← 16912 が DB の OID、16933 が relfilenode
```

| | **VACUUM** | **VACUUM FULL** |
| --- | --- | --- |
| 不要行 | 領域を**再利用可能にする** | **取り除いて詰める** |
| ファイルのサイズ | **縮まない**（末尾が空なら縮むことがある） | **縮む**（新しいファイルを作る） |
| ロック | **`SHARE UPDATE EXCLUSIVE`**（読み書きできる） | **`ACCESS EXCLUSIVE`**（読み書きできない） |
| 必要なディスク | ほぼ不要 | **表のサイズ分の空き** |
| 実行中のほかの操作 | 通常どおり | **待たされる** |
| `relfilenode` | 変わらない | **変わる** |

### VACUUM のオプション

| オプション | 意味 |
| --- | --- |
| `VERBOSE` | 詳細を表示 |
| `ANALYZE` | **VACUUM の後に ANALYZE** も実行 |
| `FULL` | 上の VACUUM FULL |
| `FREEZE` | 行を積極的に凍結（`vacuum_freeze_min_age = 0` 相当） |
| `INDEX_CLEANUP` | インデックスの掃除をするか（`auto`/`on`/`off`） |
| `PARALLEL n` | インデックスの掃除を並列で実行 |
| `DISABLE_PAGE_SKIPPING` | 可視性マップによるページのスキップをしない |

```
VACUUM (ANALYZE) v1;       VACUUM (FULL, ANALYZE) v1;     VACUUM (INDEX_CLEANUP off) v1;
VACUUM (FREEZE) v1;        VACUUM (PARALLEL 2) v1;        VACUUM v1, v2;
VACUUM (VERBOSE, ANALYZE) nosuch;
ERROR:  relation "nosuch" does not exist
```

（上はすべて実機で成功。**表名を省略すると、データベース内の全テーブルが対象**。括弧なしの古い書き方 `VACUUM FULL VERBOSE ANALYZE tbl` も使える。）

- **`vacuumdb`** コマンド（03 章のクライアントユーティリティ）は、これらを SQL を書かずに実行する（`vacuumdb -z` で `VACUUM ANALYZE`、`-f` で FULL、`-a` で全 DB）。

---

## 3. ANALYZE と統計情報

**ANALYZE** は **テーブルの内容を標本調査して、プランナー（問い合わせの計画を立てる部分）が使う統計を `pg_statistic`（ビュー `pg_stats`）と `pg_class.reltuples`／`relpages` に保存**する。

```
CREATE TABLE v2 (id int, c int);
INSERT INTO v2 SELECT g, g%10 FROM generate_series(1,20000) g;
EXPLAIN SELECT * FROM v2 WHERE id = 100;
 Seq Scan on v2  (cost=0.00..340.43 rows=101 width=8)         ← 統計がないので推定が粗い（実際は1行）
SELECT relname, reltuples, relpages FROM pg_class WHERE relname='v2';
 v2      |        -1 |        0
ANALYZE v2;
SELECT relname, reltuples, relpages FROM pg_class WHERE relname='v2';
 v2      |     20000 |       89
EXPLAIN SELECT * FROM v2 WHERE id = 100;
 Seq Scan on v2  (cost=0.00..339.00 rows=1 width=8)           ← rows=1 に改善
```

- **統計が古い・無いと、プランナーが悪い計画（インデックスを使わないなど）を選ぶ**。**大量の `INSERT`／`UPDATE`／`DELETE` の後や `COPY` のロード後は `ANALYZE`**。
- 〔版〕**`reltuples` が `-1`（«一度も VACUUM／ANALYZE されていない»）になるのは PostgreSQL 14 以降**。13 以前は `0`。（14.25 の実機で `-1` を確認。「13 以前は 0」はリリースノートの grep では見つからず、〔補足〕として扱う）
- `pg_stats` で列ごとの統計が見られる：

```
SELECT attname, n_distinct, null_frac, avg_width FROM pg_stats WHERE tablename='v1' ORDER BY attname;
 attname | n_distinct | null_frac | avg_width
---------+------------+-----------+-----------
 id      |         -1 |         0 |         4          ← -1 は «すべて異なる値»
 val     |          2 |         0 |       101
```

- **`ANALYZE tbl (列名)`** で列を指定でき、**`ANALYZE`** だけなら全テーブル。**`ANALYZE VERBOSE`** は標本の件数を表示（`scanned 121 of 121 pages, containing 7000 live rows ...`）。
- 標本の精度は **`default_statistics_target`**（既定 100）と、列ごとの `ALTER TABLE … ALTER COLUMN … SET STATISTICS n`。

---

## 4. autovacuum

**バックグラウンドで自動的に VACUUM と ANALYZE を実行する**仕組み。**既定で有効**。

```
SELECT name, setting, unit, context FROM pg_settings WHERE name LIKE 'autovacuum%' OR name IN ('track_counts','vacuum_freeze_min_age','vacuum_freeze_table_age') ORDER BY 1;
                name                |  setting  | unit |  context
------------------------------------+-----------+------+------------
 autovacuum                         | on        |      | sighup
 autovacuum_analyze_scale_factor    | 0.1       |      | sighup
 autovacuum_analyze_threshold       | 50        |      | sighup
 autovacuum_freeze_max_age          | 200000000 |      | postmaster
 autovacuum_max_workers             | 3         |      | sighup           ← 19.0 の実機。14 では postmaster（再起動が必要）
 autovacuum_naptime                 | 60        | s    | sighup
 autovacuum_vacuum_cost_delay       | 2         | ms   | sighup
 autovacuum_vacuum_insert_threshold | 1000      |      | sighup
 autovacuum_vacuum_scale_factor     | 0.2       |      | sighup
 autovacuum_vacuum_threshold        | 50        |      | sighup
 track_counts                       | on        |      | superuser
 vacuum_freeze_min_age              | 50000000  |      | user
 vacuum_freeze_table_age            | 150000000 |      | user
```

（表は抜粋。）

| パラメータ | 内容 |
| --- | --- |
| `autovacuum` | autovacuum の有効・無効（**既定 on**） |
| **`autovacuum_naptime`** | autovacuum の起動間隔（**既定 60 秒**） |
| **`autovacuum_vacuum_threshold`** + **`autovacuum_vacuum_scale_factor`** | **不要行がこの数を超えると VACUUM**：**50 + 0.2 × 行数** |
| `autovacuum_analyze_threshold` + `autovacuum_analyze_scale_factor` | **変更された行がこの数を超えると ANALYZE**：**50 + 0.1 × 行数** |
| `autovacuum_max_workers` | 同時に動くワーカーの数（既定 3）。〔版〕**14 では context が postmaster で、変更に再起動が要る**（14.25 の実機で確認）。18 以降は `autovacuum_worker_slots` の範囲で再起動なしに変えられる（<https://www.postgresql.org/docs/release/18.0/>） |
| `autovacuum_freeze_max_age` | **XID の年齢がこの値を超えると、無効にしていても強制的に freeze のための VACUUM**（既定 2 億。**変更に再起動が要る**） |
| `track_counts` | 統計の収集（**autovacuum に必須**。既定 on） |

**実機でのしきい値の確認**：行数 20000 のテーブル `v2` に、5000 行の `UPDATE` をした。

```
SELECT 50 + 0.2 * 20000 AS vacuum_threshold, 50 + 0.1 * 20000 AS analyze_threshold;
 vacuum_threshold | analyze_threshold
------------------+-------------------
           4050.0 |            2050.0
UPDATE v2 SET c = c + 1 WHERE id <= 5000;       -- 5000 行 > 4050 なので VACUUM の対象
SELECT n_dead_tup FROM pg_stat_user_tables WHERE relname='v2';
 5000
（約1分後）
SELECT relname, n_dead_tup, last_autovacuum IS NOT NULL AS av, autovacuum_count, last_autoanalyze IS NOT NULL AS aa, autoanalyze_count FROM pg_stat_user_tables WHERE relname='v2';
 v2      |          0 | t  |                1 | t  |                 1
```

- 〔版〕**`autovacuum_vacuum_insert_threshold`（INSERT だけの表でも VACUUM する）は 13 で追加**（13 のリリースノート）。
- **テーブルごとの設定**は、`CREATE TABLE … WITH (autovacuum_enabled = false)` や `ALTER TABLE … SET (autovacuum_vacuum_scale_factor = 0.05)`。**実験では `autovacuum_enabled = false` を使い、自動 VACUUM が割り込むのを防いだ**。
- 〔版〕`log_autovacuum_min_duration` の既定は **15 以降 10 分**（それ以前は無効）。04 章。

**トランザクション ID の周回（wraparound）**：XID は 32 ビット。**古い行の `xmin` が新しい XID と比較不能になる前に、VACUUM が «凍結（freeze）» する**。**年齢**は：

```
SELECT age(datfrozenxid), datname FROM pg_database ORDER BY 2;
 age |  datname
-----+-----------
 382 | maint
 ...
SELECT txid_current(), pg_current_xact_id();
 1036 | 1036
SELECT relname, age(relfrozenxid) FROM pg_class WHERE relname='v1';
 v1      |   2
```

- **`age(datfrozenxid)`／`age(relfrozenxid)` が `autovacuum_freeze_max_age`（2 億）に近づくと、強制的な VACUUM が走る**。**監視には `pg_database.datfrozenxid`・`pg_class.relfrozenxid`**。

---

## 5. REINDEX・CLUSTER・REPACK

| コマンド | 内容 | ロック |
| --- | --- | --- |
| **`REINDEX INDEX 名`／`TABLE 名`／`DATABASE 名`** | **インデックスを作り直す**（肥大化・破損の対策） | **書き込みを止める**（`SHARE`）。通常は読み取りは可 |
| **`REINDEX … CONCURRENTLY`** | **ほぼ止めずに**作り直す（**12 で追加**）  | 書き込みを妨げない（時間はかかる） |
| **`CLUSTER 表 USING インデックス`** | **インデックスの順に表を物理的に並べ替えて作り直す**（一度だけ。以後の更新で崩れる） | **`ACCESS EXCLUSIVE`** |
| **`VACUUM FULL`** | 表を詰めて作り直す（順序は変えない） | `ACCESS EXCLUSIVE` |

```
REINDEX INDEX v1_pkey;           REINDEX TABLE v1;
REINDEX (VERBOSE) INDEX CONCURRENTLY v1_pkey;
INFO:  index "public.v1_pkey" was reindexed
CLUSTER v1 USING v1_pkey;
\d v1
Indexes:
    "v1_pkey" PRIMARY KEY, btree (id) CLUSTER      ← 次回以降 CLUSTER v1 だけで同じインデックスを使う
```

- 〔版〕**19 では新コマンド `REPACK`**（表を作り直して領域を回収し、並べ替えもできる）が入り、**`REPACK (CONCURRENTLY)` はテーブルへの読み書きを止めずに作り直せる**（リリースノート）。実機では `CLUSTER VERBOSE`／`VACUUM FULL VERBOSE` の `INFO` も **`repacking "public.v1" in physical order`** と出る。**`REPACK 表 USING INDEX 名`** がインデックス順の並べ替え（`CLUSTER` 相当）。〔補足：`CLUSTER`／`VACUUM FULL` との関係の詳細は未確認。試験範囲は 14 まで〕

```
REPACK (VERBOSE) v2;
INFO:  repacking "public.v2" in physical order
REPACK
REPACK v2 USING INDEX v2_id;
REPACK
```

---

## 6. サイズを調べる関数

| 関数 | 内容 |
| --- | --- |
| **`pg_relation_size('表')`** | **メインフォーク（表そのもの）のサイズ**（バイト） |
| **`pg_table_size('表')`** | 表 ＋ TOAST ＋ 空き領域マップ・可視性マップ（**インデックスは除く**） |
| **`pg_indexes_size('表')`** | **その表のインデックスの合計** |
| **`pg_total_relation_size('表')`** | **表 ＋ TOAST ＋ インデックス すべて** |
| **`pg_database_size('DB')`** | **データベース全体** |
| `pg_tablespace_size('表領域')` | 表領域全体 |
| `pg_size_pretty(bigint)` | 読みやすい単位（kB・MB…）に整形 |
| `pg_column_size(値)` | 値が占めるバイト数 |
| `pg_relation_filepath('表')` | データファイルのパス（`base/DBのOID/relfilenode`） |

```
SELECT pg_size_pretty(pg_table_size('v1')) AS tbl, pg_size_pretty(pg_indexes_size('v1')) AS idx, pg_size_pretty(pg_total_relation_size('v1')) AS total;
  tbl   |  idx   |  total
--------+--------+---------
 976 kB | 176 kB | 1152 kB
SELECT pg_size_pretty(pg_database_size('maint'));
 8975 kB
```

（`tbl + idx = total`。`pg_size_pretty` の引数が `integer` だと **`function pg_size_pretty(integer) is not unique`** になる。`bigint` か `numeric` にキャストする。）

- コマンドラインでは **`\l+`**（データベースのサイズ）・**`\dt+`**（テーブルのサイズ）・`\di+`（インデックス）。

---

## 7. 統計情報ビューと活動の監視

**統計の収集は `track_counts`（既定 on）**。〔版〕**14 以前は «統計コレクタ» という別プロセスが統計を集めていたが、15 で統計を共有メモリに置く方式に変わり、そのプロセスはなくなった**（15 のリリースノート）。

| ビュー | 内容 |
| --- | --- |
| **`pg_stat_activity`** | **現在のセッション**（1行 = 1つのバックエンド）：`pid`・`usename`・`datname`・`state`・`query`・`wait_event` |
| **`pg_stat_database`** | **データベース単位**の統計：`xact_commit`・`xact_rollback`・`blks_read`・`blks_hit`・`tup_*`・`deadlocks` |
| **`pg_stat_user_tables`**（`pg_stat_all_tables`・`pg_stat_sys_tables`） | **テーブル単位**：`seq_scan`・`idx_scan`・`n_tup_ins/upd/del`・`n_live_tup`・`n_dead_tup`・`last_vacuum`・`last_autovacuum`・`last_analyze`・`last_autoanalyze` |
| **`pg_stat_user_indexes`** | **インデックス単位**：`idx_scan`・`idx_tup_read`（使われていないインデックスを見つける） |
| `pg_statio_user_tables` | テーブルの I/O（ブロックの読み込みとヒット） |
| `pg_stat_bgwriter`・`pg_stat_checkpointer` | バックグラウンドライタ・チェックポイントの統計。〔版〕**`pg_stat_checkpointer` は 17 で追加**（14 には無く、`relation does not exist` になる。14.25 の実機で確認。<https://www.postgresql.org/docs/release/17.0/>） |
| `pg_stat_archiver` | WAL アーカイブ（05 章） |
| `pg_stat_replication`・`pg_stat_wal_receiver` | レプリケーション（10 章） |
| `pg_stat_progress_vacuum` ほか | VACUUM などの進捗 |

```
SELECT relname, seq_scan, idx_scan, n_tup_ins, n_tup_upd, n_tup_del, n_live_tup, n_dead_tup FROM pg_stat_user_tables WHERE relname IN ('v1','v2') ORDER BY 1;
 relname | seq_scan | idx_scan | n_tup_ins | n_tup_upd | n_tup_del | n_live_tup | n_dead_tup
---------+----------+----------+-----------+-----------+-----------+------------+------------
 v1      |       15 |        7 |     12000 |         0 |      5000 |       7000 |          0
 v2      |        0 |        0 |         0 |         0 |         0 |      20000 |          0
```

- **他のセッションの更新は、統計に少し遅れて反映される**（実機では、1万行を `INSERT` した直後の同じセッションで `n_live_tup` が `0` のままだった）。試験では «統計は非同期に集計される» と覚えておけばよい。〔補足：文書化されていない内部関数で即時に反映させたが、ここでは扱わない〕
- **`pg_stat_reset()`** でカウンタをリセット。

**`pg_stat_activity`**：

```
SELECT pid, usename, datname, state, wait_event_type, left(query,40) AS q FROM pg_stat_activity WHERE backend_type='client backend' ORDER BY pid;
 pid  | usename  | datname | state  | wait_event_type |                    q
------+----------+---------+--------+-----------------+------------------------------------------
 4080 | postgres | maint   | active |                 | SELECT pid, usename, datname, state, wai
SELECT backend_type, count(*) FROM pg_stat_activity GROUP BY 1 ORDER BY 1;
         backend_type         | count
------------------------------+-------
 archiver                     |     1
 autovacuum launcher          |     1
 background writer            |     1
 checkpointer                 |     1
 client backend               |     1
 io worker                    |     2
 logical replication launcher |     1
 walwriter                    |     1
```

- **`state`**：`active`（実行中）・`idle`（待機）・**`idle in transaction`**（**トランザクションを開いたまま止まっている。VACUUM を妨げる**）・`idle in transaction (aborted)` など。
- 〔版〕`io worker` は **非同期 I/O（AIO）サブシステムのワーカー**で、**18 で AIO が追加された**（18 のリリースノート）ことで現れた（実機 19.0 の出力）。14 以前にはない。

**`pg_locks`**（ロックの状況）：

```
SELECT locktype, mode, granted, relation::regclass FROM pg_locks WHERE pid=pg_backend_pid() ORDER BY 1,2;
  locktype  |      mode       | granted | relation
------------+-----------------+---------+----------
 relation   | AccessShareLock | t       | pg_locks
 virtualxid | ExclusiveLock   | t       |
```

- **`granted = f`** の行は **ロックを待っているセッション**。ロックの種類は 11 章。

---

## 8. EXPLAIN

**問い合わせの実行計画を表示**する。

```
EXPLAIN SELECT * FROM v1 WHERE id = 6000;
 Index Scan using v1_pkey on v1  (cost=0.28..8.30 rows=1 width=105)
   Index Cond: (id = 6000)
EXPLAIN SELECT * FROM v1 WHERE val = 'y';
 Seq Scan on v1  (cost=0.00..208.50 rows=1 width=105)
   Filter: (val = 'y'::text)
```

| 項目 | 意味 |
| --- | --- |
| `Seq Scan` | **テーブル全体を順に読む**（全件走査） |
| `Index Scan` | **インデックスで探してから表を読む** |
| `Index Only Scan` | インデックスだけで答えられる（可視性マップが使える） |
| `Bitmap Heap Scan` | ビットマップで複数のページをまとめて読む |
| **`cost=開始コスト..総コスト`** | **見積もりのコスト（任意の単位）**。推定であり**時間ではない** |
| **`rows`** | **推定の行数**（統計から） |
| `width` | 推定の1行の平均バイト数 |

**`EXPLAIN ANALYZE`＝実際に実行して実測値も出す**：

```
EXPLAIN (ANALYZE, BUFFERS) SELECT * FROM v1 WHERE id = 6000;
 Index Scan using v1_pkey on v1  (cost=0.28..8.30 rows=1 width=105) (actual time=… rows=1.00 loops=1)
   Index Cond: (id = 6000)
   Index Searches: 1
   Buffers: shared hit=2 read=1
 Planning Time: 0.030 ms
 Execution Time: 0.046 ms
```

- **`EXPLAIN ANALYZE` は本当に実行する**（`INSERT`・`UPDATE`・`DELETE` も実行される）。**データを変えたくないなら `BEGIN; EXPLAIN ANALYZE …; ROLLBACK;`**（実機で、`DELETE` の `EXPLAIN ANALYZE` を `ROLLBACK` して元の件数 7000 を確認）。
- **`actual`（実測）と `rows`（推定）が大きく食い違うなら、統計が古い**（`ANALYZE`）。
- 〔版〕**`Index Searches`・`rows=1.00`（小数の行数）は 18 以降の表示**。**14.25 の実機は `rows=1`** で `Index Searches` の行は出ない（15〜17 は未確認）。
- **オプション**：`ANALYZE`・`VERBOSE`・`COSTS`・`BUFFERS`・`TIMING`・`FORMAT {TEXT|JSON|XML|YAML}`。
- **インデックスがあっても使われない理由**：行の大部分を読むとき・統計が古いとき・小さな表のとき。**実験用に `SET enable_indexscan = off`・`enable_seqscan = off` で計画を切り替えて比較できる**：

```
SET enable_indexscan = off; SET enable_bitmapscan = off;
EXPLAIN SELECT * FROM v1 WHERE id = 6000;
 Seq Scan on v1  (cost=0.00..208.50 rows=1 width=105)       ← 本番では設定しない（診断用）
```

---

## 9. システムカタログと情報スキーマ

| | 内容 |
| --- | --- |
| **`pg_catalog` スキーマ** | **PostgreSQL 独自のシステムカタログ**（`pg_class`・`pg_database`・`pg_roles`・`pg_tables`・`pg_indexes`・`pg_settings`・`pg_stat_*` など）。**`search_path` に暗黙に含まれる** |
| **`information_schema`** | **SQL 標準のビュー**（`tables`・`columns`・`table_privileges` など）。**ほかの DBMS と互換性のある書き方で見られる** |

```
SELECT count(*) FROM pg_catalog.pg_class;
 427
SELECT table_schema, table_name FROM information_schema.tables WHERE table_schema='public' ORDER BY 2;
 public       | v1
 public       | v2
SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY 1;
SELECT indexname, indexdef FROM pg_indexes WHERE tablename='v2';
 v2_id     | CREATE INDEX v2_id ON public.v2 USING btree (id)
SELECT oid, relname, relkind FROM pg_class WHERE relname IN ('v2','v2_id');
 16955 | v2      | r
 16958 | v2_id   | i
```

- **`pg_class.relkind`**：`r`＝通常のテーブル・`i`＝インデックス・`S`＝シーケンス・`v`＝ビュー・`m`＝マテリアライズドビュー・`t`＝TOAST テーブル・`c`＝複合型・`f`＝外部テーブル・`p`＝パーティションテーブル。
- **`pg_database`**（DB の OID → `base/OID` のディレクトリ）・**`pg_roles`**（ロール。`pg_authid` はパスワードを含むのでスーパーユーザーのみ）・**`pg_settings`**（04 章）・`pg_namespace`（スキーマ）・`pg_attribute`（列）・`pg_index`（インデックス）。
- **psql のメタコマンド**（`\d` 系）は、内部でこれらのカタログを問い合わせている（`psql -E` で SQL が見える）。

**バージョンとサーバーの情報**：

```
SELECT version();
 PostgreSQL 19.0 (Debian 19.0-2.pgdg13+1) on x86_64-pc-linux-gnu, compiled by gcc (Debian 14.2.0-19) 14.2.0, 64-bit
SELECT current_setting('server_version'), current_setting('server_version_num');
 19.0 (Debian 19.0-2.pgdg13+1) | 190000
SELECT current_database(), current_user, pg_backend_pid() IS NOT NULL;
```

- **`server_version_num`** は 10 以降 `メジャー×10000 + マイナー`（19.0 → `190000`）、9.x 以前は 3 桁（9.6.5 → `90605`）。〔補足：9.x の形式は公式ドキュメントの記述による。実機では未確認〕
- **`SELECT * FROM pg_available_extensions`** で入れられる拡張を一覧（`amcheck`・`bloom`・`btree_gin`・`btree_gist` …）。

---

## 旧版との違い（PostgreSQL 14 実機）

```
CREATE TABLE v2 (id int, c int);  INSERT INTO v2 SELECT g, g%10 FROM generate_series(1,20000) g;
SELECT relname, reltuples, relpages FROM pg_class WHERE relname='v2';
 v2 |        -1 |        0                         ← 一度も VACUUM・ANALYZE していないと -1
EXPLAIN SELECT * FROM v2 WHERE id = 100;
 Seq Scan on v2  (cost=0.00..340.43 rows=101 width=8)       ← 統計が無く、ページ数から推定
ANALYZE v2;
 v2 |     20000 |       89
EXPLAIN SELECT * FROM v2 WHERE id = 100;
 Seq Scan on v2  (cost=0.00..339.00 rows=1 width=8)
EXPLAIN (ANALYZE, BUFFERS) SELECT * FROM v2 WHERE id = 6000;
 Index Scan using v2_id on v2  (cost=0.29..8.30 rows=1 width=8) (actual time=0.038..0.039 rows=1 loops=1)
   Index Cond: (id = 6000)
   Buffers: shared hit=1 read=2
 Planning:
   Buffers: shared hit=15 read=1
 Planning Time: 0.212 ms
 Execution Time: 0.052 ms
```

- 〔版〕**`reltuples` が `-1` になるのは「まだ一度も解析していない」印**（14 での実機。本書の 19 でも同じ読み方）。〔補足：13 以前は 0 だった〕
- **14 の `EXPLAIN ANALYZE` は `actual … rows=1 loops=1`**（整数）。本書の 19 の出力にある小数表記（`rows=1.00`）や `Index Searches` の行は **新しい版で増えた表示**で、14 には無い。**読み方（見積もり `rows` と実測 `actual rows` の比較）は同じ**。

```
VACUUM (VERBOSE) v2;                                   （5000 行を DELETE した後）
INFO:  table "v2": removed 5000 dead item identifiers in 23 pages
INFO:  index "v2_id" now contains 15000 row versions in 57 pages
INFO:  table "v2": found 5000 removable, 15000 nonremovable row versions in 89 out of 89 pages
VACUUM FULL VERBOSE v2;
INFO:  "v2": found 0 removable, 15000 nonremovable row versions in 89 pages
CLUSTER VERBOSE v2 USING v2_id;
INFO:  clustering "public.v2" using index scan on "v2_id"
REPACK v2;
ERROR:  syntax error at or near "REPACK"             ← REPACK は新しい版のコマンド（本書の 19 では動く）
SHOW autovacuum_vacuum_insert_threshold;  → 1000     SHOW vacuum_failsafe_age;  → 1600000000
SHOW autovacuum_vacuum_cost_delay;  → 2              SHOW log_autovacuum_min_duration;  → -1
```

- **VACUUM VERBOSE の文言は版で違う**（14 は `removed N dead item identifiers`／`found N removable, M nonremovable row versions`）。**意味は同じ：回収した死んだ行と、まだ必要な行**。
- 〔版〕**`CLUSTER` と `VACUUM FULL` は 14 でも動く**。**REPACK は 19 のコマンド**（19 のリリースノート。14 では構文エラー）。
- 14 でも **`autovacuum_vacuum_insert_threshold`（13 で追加）が効く**（既定 1000）。

---

## 10. 判断の型

| 問われ方 | まず疑う答え |
| --- | --- |
| 不要行を回収して再利用可能にする（ロックが軽い） | **`VACUUM`** |
| ファイルを縮めて OS に返す | **`VACUUM FULL`**（排他ロック・要空き容量） |
| 統計情報を更新 | **`ANALYZE`**（`VACUUM ANALYZE` なら両方） |
| 自動で VACUUM／ANALYZE する仕組み | **autovacuum**（`track_counts` が必要） |
| autovacuum の VACUUM のしきい値 | **50 + 0.2 × 行数** |
| ANALYZE のしきい値 | **50 + 0.1 × 行数** |
| インデックスの作り直し | **`REINDEX`**（止めずに行うなら `CONCURRENTLY`） |
| 表の物理的な並べ替え | **`CLUSTER`** |
| 実行計画 | **`EXPLAIN`**（実測は `EXPLAIN ANALYZE`。更新系は `ROLLBACK` で守る） |
| 現在のセッション | **`pg_stat_activity`** |
| テーブルごとの scan 回数・不要行 | **`pg_stat_user_tables`** |
| 使われていないインデックス | **`pg_stat_user_indexes`**（`idx_scan = 0`） |
| 表＋インデックスの全サイズ | **`pg_total_relation_size`** |
| インデックスを除いたサイズ | **`pg_table_size`**（メインだけなら `pg_relation_size`） |
| XID 周回の対策 | **VACUUM による凍結**（`age(datfrozenxid)` を監視） |

---

## 事実と出典

| 事実 | 出典 |
| --- | --- |
| VACUUM の目的（領域の回収・統計・可視性マップ・XID の周回対策） | <https://www.postgresql.org/docs/19/routine-vacuuming.html> |
| `VACUUM` の構文とオプション（`VACUUM FULL` は排他ロックで新しいファイルに書く） | <https://www.postgresql.org/docs/19/sql-vacuum.html> |
| `ANALYZE` | <https://www.postgresql.org/docs/19/sql-analyze.html> |
| autovacuum のパラメータとしきい値の式 | <https://www.postgresql.org/docs/19/runtime-config-vacuum.html> ・ <https://www.postgresql.org/docs/19/routine-vacuuming.html#AUTOVACUUM> |
| `REINDEX`・`CLUSTER` | <https://www.postgresql.org/docs/19/sql-reindex.html> ・ <https://www.postgresql.org/docs/19/sql-cluster.html> |
| `REPACK`（19 で追加） | <https://www.postgresql.org/docs/19/sql-repack.html> ・ <https://www.postgresql.org/docs/19/release-19.html> |
| サイズ関数 | <https://www.postgresql.org/docs/19/functions-admin.html#FUNCTIONS-ADMIN-DBSIZE> |
| 統計ビュー（`pg_stat_activity`・`pg_stat_user_tables` など） | <https://www.postgresql.org/docs/19/monitoring-stats.html> |
| `pg_locks` | <https://www.postgresql.org/docs/19/view-pg-locks.html> |
| `EXPLAIN` と読み方 | <https://www.postgresql.org/docs/19/sql-explain.html> ・ <https://www.postgresql.org/docs/19/using-explain.html> |
| システムカタログ・`information_schema` | <https://www.postgresql.org/docs/19/catalogs.html> ・ <https://www.postgresql.org/docs/19/information-schema.html> |
| 実機の出力 | PostgreSQL 19.0（公式 Docker イメージ）。旧版の差は PostgreSQL 14 で実行 |
