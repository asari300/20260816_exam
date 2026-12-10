# add-ossdb-silver

| | |
| --- | --- |
| 日付 | 2026-12-10 〜 2026-12-11 |
| ブランチ | `feature/add-ossdb-silver` |
| 対象の試験 | `oss-db-silver`（OSS-DB Exam Silver Ver.3.0、LPI-Japan） |
| セッション記録 | 未コピー（締めの手順で `logs/sessions/` へ） |

## 依頼

OSS-DB Silver の教材を作る（`kind: syllabus`）。この段階は exam.yaml・sources・理論書11章・`manual/coverage.md`・この作業記録まで。
カード（約250枚）は別の担当が後で書く。SQL とコマンドは実際に実行して確かめる。サブエージェント・`examkit build`・push は使わない。

## 決めたこと

1. **サイトの利用条件**: oss-db.jp にも lpi.or.jp にも転載・引用を許す規約は無い（プライバシーポリシーのみ。フッターは © EDUCO / © LPI-Japan）。
   許諾の無い著作物として扱い、**使うのは番号・項目名・比率と重要度の数字・用語名だけ**。説明文・知識範囲の文章・例題は写さず言い換えもしない。
   取得物は `sources/pdf/` に置き `sources/.gitignore` で外す（コミットするのは `SOURCES.md`）。
2. **分野11・weight**: 公式比率 S1=16% / S2=52% / S3=32%、重要度の合計 50（1点=2%）。小さい項目は束ね（S2.1+S2.2→03、S3.2+S3.3→11）、
   大きい項目は分けた（S2.5→06/07 を半分ずつ、S3.1 の 26% は知識範囲の項目数 4/10/4 で 6/14/6）。分割は教材の都合で公式の比率ではない（exam.yaml にも明記）。
3. **実機の版**: 現行版を1つ（`docker.io/library/postgres:latest` ＝ **PostgreSQL 19.0 (Debian 19.0-2.pgdg13+1)**、イメージ ID `d4bc84774caeb69f85d1453368c340824392d6ca9bca20ba8594b7f47ffa39e2`、
   digest `sha256:3fb624f672a1cb628d0bdc0f533cffad31345421eedf16ab1f85ed1ea0d07d2e`）、差分の確認だけ **PostgreSQL 14.25 (Debian 14.25-1.pgdg13+1)**（`postgres:14`、イメージ ID `220008d6458d…`、digest `sha256:c0e9c0e9bac7e4c1834b698217a03ee5c708de30d313c84a506972de0e24b059`）。
   `latest` はこの記録時点の値なので、再現するなら上の digest を指定する。
   範囲は «PostgreSQL 12 以上、14 まで対応» だが現行は 19。**〔版〕を付けて「範囲が載せる名前」と「現行版の挙動」を並べ**、14 の節で旧版の実機結果を示した（pg_start_backup/pg_stop_backup、recovery.conf、MERGE なし、生成列は STORED のみ、public スキーマ等）。
4. **根拠の分け方**: 各章末に「事実と出典」（事実→URL）。実機でもドキュメントでも確かめていないことは **〔補足〕**（カードにしない）。
   リリースノートで確かめられなかった版の帰属は書かないか〔補足〕にした（07 の `pg_stat_force_next_flush` の版など、一度書いた誤りは削除）。
5. **安全**: rootless podman の使い捨てコンテナ（`--rm`、`--memory=512m`、ポート公開なし、特権なし、ホストのマウントなし）。1度に1つ、`podman exec` 経由。自分が起動したものだけを止めた。

## やったこと

- `exams/oss-db-silver/exam.yaml`・`sources/SOURCES.md`・`sources/.gitignore`。
- `content/theory/01-oss.md` 〜 `11-func-tx.md`（11章、約7000行。01=349, 02=313, 03=635, 04=634, 05=973, 06=625, 07=534, 08=636, 09=928, 10=742, 11=613 行）。
- `manual/coverage.md`（項目→章・節の対応。カード列は空欄でカード担当が埋める）。
- `content/theory/README.md`・`00-formulas.md` は `examkit theory` の生成物（他の試験と同様に追跡）。公式集は空（数式の公式を持たない試験）。

## カード作成者への規則

- **すべて独自の問題**。公式の例題・知識範囲の文を写さない。カードに `source:`／`sources:` を書かない（V125）。
- **カードに使ってよい根拠は、各章の実機の出力とドキュメントで確認済みの事実だけ**。**〔補足〕の付いた記述はカードにしない**。
- **版で答えが変わる問いは、問いの中で版を指定する**（例「15 以降で」「14 まで」）。範囲が «14 まで» なので、旧名（`pg_start_backup`・`recovery.conf` の廃止など）と新名の対応は出題の対象にしてよいが、現行版の既定値・表示を «旧版の答え» にしない。
- **実機でエラーになる／ならない、出力の文字列そのまま** は、章に載せた実行結果と一致させる（コマンドと結果の対応は章の記載が正）。
- 穴埋めは CLAUDE.md §6（一意に決まる短い語句・数値、空欄 1〜3）。択一は選択肢の紛らわしさを章末の「判断の型」の表（«引っかけ»）から取る。
- 記号 `$...$` は使わない（数式を持たない試験。V108 の対象は本文全体なので、コードの `$$` も避け、必要なら `$body$`）。
- 分野（`field:`）は exam.yaml の `fields[].name` の文字列そのまま。分野ごとの目標枚数は weight に比例（合計約250枚）: 01=20, 02=20, 03=35, 04=25, 05=35, 06=18, 07=18, 08=15, 09=35, 10=15, 11=14 を目安にする。

## 検証

- `uv run examkit build` は使っていない（依頼の制約）。`uv run examkit theory --exam oss-db-silver`: 12ページ生成。
- `uv run examkit validate --exam oss-db-silver`: **ERROR 0 / WARN 0**（初回は V108 が 2 件。`$$ … >= … $$` と awk の `$9`。05 のコマンドを `ls -l` に、10 の `$$` を `$body$` に直して解消）。
  カードが無いことによる ERROR は出なかった（syllabus 試験では未作成は ERROR にならない）。
- 理論の SQL・コマンドは 19.0 で実行して出力を貼った。旧版の差は 14.25 で実行。
- 実行したが範囲の都合で貼っていない／確認しきれていない項目は章内の〔補足〕に残した（約30件）。

## 残したこと

- カード約250枚、`verify/` の再解答。
- 15〜18 の中間版は未確認（版の境目はリリースノートで確認した分だけ書き、実機は 14.25 と 19.0 の2点）。
- 〔補足〕のうち、一般知識（正規化・ACID・GPL の整理・コミュニティの詳細）は実機で確かめられない。Windows 版・各ディストリビューションのインストール手順は未確認。
- `site/` `dist/` `reports/` は作り直さずに戻した（`examkit build` を使わない依頼のため）。

## 第2段階: 理論の査読とカード作成（Sonnet 5.5・2026-12-11）

### 試験の対象バージョン

公式ページ（https://oss-db.jp/outline/silver）は「PostgreSQL 12 以降」を対象とし、「2023年2月現在、14まで対応」と書く。Ver.3.0 の改定資料（PDF）は「PostgreSQL 12〜14」。理論書の記述はこれと合っており、直す箇所はなかった。カードは **14 で実行して確かめた事実**だけを使い、版で結果が変わる問い（14 と新版で違うもの）は問いの中で「PostgreSQL 14 で」と指定した。

### 理論書で見つけた誤り・不足と直し方

| 章 | 内容 | 直し | 出典 |
| --- | --- | --- | --- |
| 06・07 | 冒頭が存在しない「S2.6」で、重要度を 7（7%）としていた。S2.5 の重要度 7 は 06/07 に半分ずつ | 3.5・3.5% に直し、07 の「S2.6」を S2.5 に | coverage.md の対応 |
| 08 | FROM 句の副問い合わせは別名が必要と書くだけで版差がなかった。16 以降は省略できる（14.25 は `subquery in FROM must have an alias`） | 〔版〕を追記 | https://www.postgresql.org/docs/16/release-16.html |
| 10 | トリガーの `WHEN` を「行トリガーのみ」と書いていたが、文トリガーにも付けられる（19.0 と 14.25 で作成できた） | 直した | https://www.postgresql.org/docs/19/sql-createtrigger.html |
| 01 | セキュリティ上の問題の報告先に具体名がなかった | `security@postgresql.org` を追記 | https://www.postgresql.org/docs/19/bug-reporting.html |
| 07 | `autovacuum_max_workers` の context を sighup とだけ書いていた。14 は postmaster（再起動が必要）、18 以降で再起動なしに変更可。14.25 で確認 | 版を追記 | https://www.postgresql.org/docs/release/18.0/ |
| 07 | `pg_stat_checkpointer` に版がなかった。17 で追加（14 には無い。14.25 で確認） | 版を追記 | https://www.postgresql.org/docs/release/17.0/ |

### 章ごとに確かめた事実（実機で実行。カードの根拠）

01: 版番号の読み方・拡張・MVCC 列（ctid・xmin）。02: 主キー制約名・NOT NULL・外部キーのエラー。03: initdb の既定（チェックサム無効、14 は `-k` で有効）・`dropdb -f`・pg_isready の終了コード・template0／template1。04: `ALTER SYSTEM` のトランザクション内エラー・`pending_restart`・ALTER ROLE／DATABASE の優先順位・pg_hba の評価順・`pg_hba_file_rules` のエラー・reload 時の全体無効。05: `pg_restore` にプレーン形式を渡すエラー・`-j` はディレクトリ形式のみ・`pg_dumpall` に `-F` なし・`pg_basebackup` の出力先・14 で recovery.conf を置くと起動しない・複数の recovery_target のエラー・`pg_start_backup` の排他/非排他。06: `public` スキーマの 14 の既定・USAGE の要否・将来の表と既定権限・NOINHERIT・RLS の既定拒否。07: autovacuum の既定・VACUUM がトランザクション内でエラー・VACUUM と FULL のサイズ・EXPLAIN ANALYZE の DELETE。08: 外部結合の WHERE/ON・NOT IN と NULL・DISTINCT ON と NULL・RETURNING・MERGE が 14 にない。09: 14 の生成列は STORED のみ・識別列・シーケンスの欠番・パーティション・マテリアライズドビュー・ビュー更新。10: 関数・プロシージャ・トリガー・ビューのトリガー・DO・スロット。11: 文字列・数値・日付関数・分離レベルの 2 セッション実行・NOWAIT／SKIP LOCKED／lock_timeout。

### 作ったカード

- 穴埋め 148 枚・択一 145 枚（合計 293 枚。目標 250 に対し多い。重複の少ない事実だけを残した。弱い 8 枚は落とした）。
- 択一の正答位置は A 37・B 36・C 36・D 36。正答が最長の択一は 51/145（35%）。
- スクリプトで結果を確かめたのは、範囲を揃えた 24 本の実行用ファイルと、それぞれ数十の文（19.0 と 14.25 の2つの実機）。
- 検証: `theory` 12 ページ、`cards` 293 枚、`validate` ERROR 0 / WARN 0。

### エンジンの修正（1か所）

`src/examkit/anki.py`: `exam.yaml` の `model_ids` に書いてあっても `decks` に挙げていない種類（この試験は `formula`・`theory` を持たない）で `notetype()` が KeyError になり、`.apkg` が作れなかった。`decks` にある種類だけ Model を作るようにした。ノートタイプID・デッキ名・guid_namespace は変えていない。

### 残したこと

- 再解答の突合（`verify/`）。マスクしたパックは別途作成。
- 状況問題（スクリプト・エラー・要件から答える問い）は厳密に数えて 70/145（48%）。緩い基準なら大半。
- 15〜18 の中間版は引き続き未確認。

## 第3段階: 再解答の突合と裁定（2026-12-11）

目隠し解き手の答え（穴埋め148・択一145）を `verify/cloze_answers.yaml`・`mcq_answers.yaml` にそのまま写し、`examkit resolve` で突合した。

### 初回の突合

- 択一: 144/145 一致。不一致は **S-CFG-010**（原稿 2・解き手 3）の1件。
- 穴埋め: 194/196 か所一致。不一致は **Z-FTX-006** の2か所（原稿が小文字 `coalesce`/`nullif`、解き手が `COALESCE`/`NULLIF`。突合は大文字小文字を区別する）。

### 不一致の決着

| ID | 区分 | 内容 |
| --- | --- | --- |
| S-CFG-010 | c（裁定） | 14.25 で postgresql.conf に `foo_bar = 1` と `work_mem = '9MB'` を足して reload。ログに `unrecognized configuration parameter "foo_bar"` と `contains errors; no changes were applied`、`SHOW work_mem` は 4MB のまま、`pg_file_settings` は work_mem が applied=f。原稿の 2 が正。根拠 URL: https://www.postgresql.org/docs/14/view-pg-file-settings.html |
| Z-FTX-006 | a | SQL の関数名は大文字で書く表記に揃え、`[[COALESCE]]` `[[NULLIF]]` にした（綴りの違いではなく、原稿の表記ぶれ。別表記の宣言はしない）。 |

### 一致していても直したもの（依頼のチェックリスト）

関係の理論（理論書 `02-rdb.md` も直した）:

- S-RDB-008 / Z-RDB-008: 第2正規形は «候補キーの一部だけに従属する非キー列» を禁じる形。主キーが1列でも、主キー以外の候補キーが複合なら部分関数従属が起こりうるので、問いを «候補キーがすべて1列» に直した。理論書の表と「引っかけ」も同じに直した。
- Z-RDB-009: BCNF は «自明でない関数従属の決定項がすべて候補キー（厳密には超キー）»。理論書も同じ。
- Z-RDB-005: «NULL でない外部キーの値は参照先に存在する値» に直し、列が NOT NULL なら NULL は入れられないこと、複数列の外部キーで一部だけ NULL のときは MATCH の指定による（既定の MATCH SIMPLE は検査しない）ことを note と理論書に足した。14.25 で実行して確認（MATCH FULL は `MATCH FULL does not allow mixing of null and nonnull key values.` で拒否、既定は `(1,NULL)` が入る）。
- S-RDB-007: 候補キーが customer_id だけだと明記。«第3正規形になる» を «近づく» に和らげ、多値従属・結合従属が範囲外という言い方をやめた。
- Z-OSS-001: ヒントが «英字5文字» で答え ORDBMS（6文字）と食い違っていた。ヒントを 6文字 にした（答えは ORDBMS のまま。PostgreSQL 公式は object-relational と書く）。

答えが複数ありうるもの:

- Z-RDB-001 `[[選択|セレクション]]` `[[射影|プロジェクション]]`、Z-RDB-002 `[[タプル|組]]` `[[属性|アトリビュート]]`（標準的な別名）、Z-BAK-001 `[[ディレクトリ|directory]]`（`pg_dump -F` が `d` と `directory` を受け付ける）。
- Z-RDB-010: 中間表の呼び名が複数あるので、空欄を «2つの 1対多 の関連に分解する» に変えた。
- Z-OBJ-012: `lastval()` も «最後に取り出した番号» を返すので、«シーケンス名を引数に取り、そのシーケンスについて» を足して `currval` に絞った。
- Z-FTX-003: `ROLLBACK TO` の `TO` だけを問うのは弱いので、空欄を `SAVEPOINT` にした。
- Z-ROL-007: 既定値の書き方（`"$user", public` の引用符・空白）で揺れるので、空欄を `public` だけにした。`$` を含む本文は V107/V120 を起こすので `$user` は書かない。
- Z-ROL-008: «表に対して» を `ALTER TABLE 表名 …` の形にして、空欄を句だけにした。
- Z-CFG-011: `ident` も OS のユーザー名を使うので、«カーネルから得た OS ユーザー名» «Unix ドメインソケットで接続する型» と書いて peer／local に絞った。
- 変えなかった: Z-FTX-004（`strpos|position` は同じものの別の書き方）、Z-FTX-005（`date_part|extract`）、Z-CLU-018（`\du|\dg`）、Z-CLU-019（終了コードは 0/1/2/3 で一意）、Z-OSS-003（ctid・xmin は一意）、Z-CFG-008（問いに「14 以降」とある）。

実機（PostgreSQL 14.25、digest `sha256:c0e9c0e9…`）で再実行したもの:

- S-CLU-007: **14.25 の `createuser -e alice` は `CREATE ROLE alice NOSUPERUSER NOCREATEDB NOCREATEROLE INHERIT LOGIN;` で、`NOREPLICATION NOBYPASSRLS` が付かない**。19.0 では付く。カードは 19.0 の出力を答えにしていたので、問いに «PostgreSQL 14» を入れて選択肢を 14 の出力に直した（書き直し）。
- S-CLU-008（`psql -c` では `:'name'` が展開されず構文エラー、標準入力と `-f` では展開）、S-ROL-001（`pg_ctl stop -m smart -t 3`: `server does not shut down` で終了コード 1、サーバーは停止待ちで新規接続は `the database system is shutting down`）、S-CFG-004（ロール 48MB > データベース 32MB > ALTER SYSTEM。`ALTER ROLE … IN DATABASE` があればそれが最優先）、S-CFG-011（`log_min_messages` の順は info・notice・warning・error・log・fatal・panic、`client_min_messages` は log が notice より軽い）、S-FTX-003（`round(2.5)` は 3、`round(2.5::float8)` は 2。説明に «環境依存だが多くの環境で偶数丸め» を足した）: いずれも原稿どおり。
- S-MNT-001: 消した行が表の末尾だと VACUUM が末尾ページを切り詰めうるので、問いに «ファイルの先頭側の半分を DELETE、残りは後ろ側» と書いた（実行したのも id ≤ 5000 の側）。
- 版に依存するカード（S-SQL-013・S-SQL-014・S-OBJ-015・S-BAK-011・S-FTX-006・S-ROL-012・S-MNT-011・Z-CFG-008）は、問いの本文にすでに版が入っていた。直した箇所なし。

### 削ったカード（出題範囲の用語表に無い雑学）

Z-OSS-011（PGDG の略称）、Z-OSS-012（メーリングリスト名）、S-OSS-003（security@ の宛先）、S-OSS-009（server_version_num の値）、Z-CLU-006（pg_xlog→pg_wal の改名）、Z-BAK-019・Z-BAK-020（recovery.conf 廃止・pg_start_backup 改名の版番号）、S-RDB-002・S-RDB-003（自動で付く制約名）。
範囲の用語表（`sources/pdf/ossdb_silver_outline.html` の写し）で確認した。9枚。どの範囲項目も他のカードが残っているので、補充は書いていない。
**残した**: Z-CFG-004（`pg_settings` の context が postmaster／sighup）。範囲の用語に `pg_settings` があり、再起動が要るかを見分ける実用の知識なので。ID は詰め直さない（guid が ID 由来）。`manual/coverage.md` のカード列に欠番を記した。

### 択一の体裁

- 数値だけの選択肢を昇順にした（S-RDB-008・S-CFG-004・S-SQL-001・S-SQL-006・S-FTX-005）。S-CFG-004・S-SQL-001・S-SQL-006・S-FTX-005・S-BAK-013 は並べ替えで正答の位置が変わったので、解き手の答えを «同じ選択肢を指す番号» に付け替えて記録した（解き手が選んだ内容は変えていない）。
- 正答が一意に最長の択一は 54/145（37%）から 47/141（33%）にした。誤答を長く書き足した（S-FTX-010・S-BAK-001・S-ROL-007・S-FTX-011・S-OBJ-016・S-RTN-008・S-OBJ-022・S-OBJ-021・S-BAK-013・S-OBJ-008）ほか、エラーメッセージの正答を短くした。
- 正答位置は A 36・B 35・C 35・D 35。

### 検証

- `resolve`: 択一 一致 136/137、裁定済み 1、不一致 0、未解答 4。穴埋め 一致 177/177 か所、未解決 0、未解答 9 問。
- 未解答（書き直したカード。新しい解き手が解く）: 穴埋め Z-RDB-005・Z-RDB-008・Z-RDB-009・Z-RDB-010・Z-OBJ-012・Z-FTX-003・Z-ROL-007・Z-ROL-008・Z-CFG-011、択一 S-RDB-007・S-RDB-008・S-CLU-007・S-MNT-001。
- `theory` 12 ページ、`cards` 284 枚（穴埋め143・択一141）、`validate` ERROR 0 / WARN 0。
- 分野別の枚数（目標 weight 比）: 一般知識19・RDB18・クラスタ36・設定29・バックアップ37・ロール21・VACUUM20・SQL21・オブジェクト41・関数手続き23・組み込み関数19。

## 第4段階: 書き換え後の2回目の再解答と完成（2026-12-11）

書き直した穴埋め9問・択一4問と、並べ替えで答えの位置が変わり手で付け替えた5問（S-CFG-004・S-SQL-001・S-SQL-006・S-FTX-005・S-BAK-013）の計18問を、答えを伏せたパックだけを見た別の解き手が解き直した。
答えは `verify/cloze_answers.yaml`・`mcq_answers.yaml` にそのまま写した（行末に `# 2回目: 書き換え後に別の解き手が解き直した`）。付け替えた5問は解き手自身の答えで置き換えた（番号は付け替え後と同じだった）。裁定は追加していない。カードも変えていない。

- 不一致は 0 件。解き手の推測は無し（SQL・設定の優先順位・VACUUM の切り詰め・`DISTINCT ON` の NULL 順はいずれも既知の挙動）。
- `resolve`: 択一 一致 140/141（裁定 1）、不一致 0、未解答 0。穴埋め 一致 189/189 か所、未解決 0、未解答 0 問。
- `theory` 12 ページ、`cards` 284 枚（穴埋め143・択一141）、`validate` ERROR 0 / WARN 0。
- 実機で実行した版は PostgreSQL 19.0 と 14.25 の2つだけ。**15〜18 は実行していない**。版で結果が変わる記述は 14 で確かめた事実か、リリースノートの記載に限った。
- `main` を取り込んだ（衝突なし）。`tests/test_text.py` に `test_apkg_models_follow_decks`（`model_ids` が `decks` より多くても .apkg が作れる）を追加し、`anki.py` の修正を外すと KeyError で落ちることを確かめた。`cka` の `cards` も通る。
- ノートタイプID（1739284830〜33）と `guid_namespace` は `exams/*/exam.yaml` の中で他の試験と重ならない。
- README に oss-db-silver の行を足し、試験数を 27 にした。
