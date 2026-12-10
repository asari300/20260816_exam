# OSS-DB Exam Silver OSS-DB Silver 学習教材（Markdown版）

公式のシラバス（試験ガイド）に沿って作成した理論とオリジナル問題。

HTML版は `../../../../site/oss-db-silver/index.html`、Ankiデッキは `../../../../dist/oss-db-silver/` にある。

## 目次

- [公式集](00-formulas.md)
- [OSS-DBとPostgreSQLの一般知識（機能・ライセンス・バージョン・コミュニティ）](01-oss.md) — PostgreSQL の機能の全体像・MVCC・拡張機能・OSS のライセンス（PostgreSQL License・BSD・MIT・Apache・GPL・LGPL）・メジャー／マイナーバージョン・リリースサイクルとサポート期間・バグ報告・コミュニティへの参加方法
- [リレーショナルデータベースとSQLの一般知識（関係モデル・DBMSの役割・DDL/DML/DCL・正規化）](02-rdb.md) — 関係モデルの用語（リレーション・タプル・属性・キー）・整合性制約・関係演算とSQLの対応・DBMSの役割とACID・SQLの分類（DDL・DML・DCL・TCL）・ER図・第1〜第3正規形とBCNF・非正規形から正規形への分解
- [クラスタの作成と標準付属ツール（initdb・PGDATA・テンプレート・pg_ctl・psql・createdb ほか）](03-cluster-tools.md) — インストール方法・データベースクラスタとPGDATAの構造・initdbのオプション・template0とtemplate1の違い・pg_ctlの副コマンド・createuser/dropuser/createdb/dropdb・psqlの接続とメタコマンド・pg_config・pg_controldata・pg_isready・pg_resetwal
- [設定ファイルと接続認証（postgresql.conf・pg_hba.conf・SET/SHOW・pg_settings・ログ）](04-config.md) — postgresql.confの記述方法と反映のしかた（reload/restart）・接続と認証・クライアント接続デフォルト・エラー報告とログ取得のパラメータ・pg_hba.confの書式と認証方式・pg_ident.conf・SET/SHOW/RESET・ALTER SYSTEM/ALTER ROLE SET・pg_settings
- [バックアップとリストア（pg_dump・pg_restore・pg_dumpall・COPY・pg_basebackup・WALアーカイブ・PITR）](05-backup.md) — 論理バックアップ（pg_dumpの4形式・pg_restore・pg_dumpall・psqlでの復元）・COPYと\copy・ファイルシステムレベルのバックアップ・WALとアーカイブ・pg_basebackup・ポイントインタイムリカバリ（PITR）・pg_start_backup/pg_backup_start・backup_label・tablespace_map・recovery.signal
- [起動・停止・ロール・権限（pg_ctl・シグナル・CREATE ROLE・GRANT/REVOKE・スキーマ）](06-roles.md) — サーバーの停止モード（smart/fast/immediate）・リロード・セッションの中断・ロールの作成と属性・メンバーシップ（INHERIT/SET）・GRANT/REVOKE・PUBLIC・既定権限・事前定義ロール・スキーマと search_path・行レベルセキュリティ
- [VACUUM・統計・システム情報（VACUUM・ANALYZE・autovacuum・統計ビュー・EXPLAIN・システムカタログ）](07-maintenance.md) — 不要領域とMVCC・VACUUM/VACUUM FULL/ANALYZE・autovacuumのしきい値・REINDEX/CLUSTER/REPACK・テーブルサイズ関数・pg_stat_*ビュー・EXPLAINの読み方・システムカタログとinformation_schema
- [SQL文（SELECT・INSERT・UPDATE・DELETE・結合・集計・サブクエリ・WITH・ウィンドウ関数・MERGE）](08-sql.md) — SELECTの句と評価順・NULLの扱い・LIKEと正規表現・結合（INNER/OUTER/CROSS）・集計とGROUP BY/HAVING・サブクエリ・集合演算・WITH（再帰）・ウィンドウ関数・INSERT/UPDATE/DELETE/RETURNING/ON CONFLICT/MERGE・TRUNCATE
- [データ型・表定義・各種オブジェクト（型・制約・ALTER TABLE・インデックス・ビュー・シーケンス・パーティション・表領域）](09-objects.md) — 数値・文字列・日時・boolean・配列・JSON・列挙・範囲型・制約（PK/FK/UNIQUE/CHECK/NOT NULL）・ALTER TABLE・インデックス（btree/hash/GIN/GiST/BRIN）・ビュー・マテリアライズドビュー・シーケンス・識別列・生成列・パーティション・継承・表領域・TOAST
- [関数・手続き・レプリケーション（CREATE FUNCTION・PL/pgSQL・CALL・トリガー・ストリーミングレプリケーション・論理レプリケーション）](10-routines-repl.md) — SQL関数とPL/pgSQL・ストアドプロシージャ（CALL）・トリガー（BEFORE/AFTER・行/文・INSTEAD OF）・SECURITY DEFINER・DOブロック・ストリーミングレプリケーション（pg_basebackup -R・standby.signal・同期/非同期・スロット・昇格）・論理レプリケーション（PUBLICATION/SUBSCRIPTION）
- [組み込み関数とトランザクション（文字列・数値・日付時刻・型変換・集約・BEGIN/COMMIT・SAVEPOINT・分離レベル・ロック）](11-func-tx.md) — 文字列・数値・日付時刻・書式変換（to_char/to_date）・型変換・条件式・集約の組み込み関数・BEGIN/COMMIT/ROLLBACK・SAVEPOINT・READ COMMITTED/REPEATABLE READ/SERIALIZABLE・SELECT FOR UPDATE・LOCK TABLE・デッドロック

## 出典

`../../sources/SOURCES.md` を参照。生成物は個人の学習用。
