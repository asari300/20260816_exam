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
