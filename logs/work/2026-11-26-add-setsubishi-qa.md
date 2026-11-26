# add-setsubishi-qa

- 日付: 2026-11-26
- ブランチ: feature/add-setsubishi-qa
- worktree: .git-worktree/add-setsubishi-qa
- 対象の試験: shase-setsubishi-kucho（最優先）・shase-setsubishi-eisei → 完了後、他試験へ連続
- 依頼:
  - 設備士に択一・穴埋めカードを追加する（基本情報の例を参考に）
  - 択一は「A. xxx」形式、穴埋めは答えの長さに合わせた□で?を囲うTeX形式
  - 関連コラムがあれば補足併記（回答後=Ankiの「補足」欄に出る）
  - 一問一答・公式・択一・穴埋めはそれぞれ別単元（デッキ）
  - Ankiインポートファイルの作成
  - ponytail-audit でのレビュー
  - yomiyasu での校正
  - conclave を参考にリポジトリ運営方針（log・セッション履歴の保存など）を策定

## 決めたこと

- **択一・穴埋めは «過去問の設問の転載でなく、同じ論点を問い直した新規カード»**（kihon-joho
  の作りに揃える）。出典（元の年度・設問）を explanation / note に残す。
- **選択肢記号は exam.yaml で選べるようにした**（`anki.decks.mcq.choice_label: letter`）。
  既定は従来どおり `(1)`。設備士だけ letter（A. B. C. D.）にして、他試験の出力を変えない。
  （CLAUDE.md「コードに試験ごとの分岐を足さない」の原則どおり、エンジンは設定値で挙動を選ぶ）
- **コラムは `column:` という共通のフィールドで足した**。mcq（explanation の後）と
  cloze（note の後）に対応し、Anki の回答後「補足」欄に **【コラム】** 見出し付きで出る。
- **ノートタイプIDは新規に連番を取った**: 空調 1739284542/43、衛生 1739284552/53。
  既存ID（公式・一問一答）は触らない（学習履歴を切らないため）。
- **カード枚数は各試験 択一22枚＋穴埋め26枚**（11分野×2枚基準＋分野の実情で数枚の増減）。
  重要度Aの論点から選び、数値・定義・順序の «一意に決まる答え» を穴埋めに回した。
  択一と穴埋めで同じ論点を問うことがあるが、練習トラックが違う（«選ぶ» と «白紙から出す»）
  ので残してある。
- **再解答（resolve）は自分でパックを解いて verify/ に置いた**。人の学習者はいないので、
  «伏せたパックだけを見て解く» 手順に従った上での機械突合の初回記録とする。
  不一致 0（空調 38/38、衛生 35/35、択一は各 22/22 一致）。
- **ponytail-audit は番号付きレポートで残す**（`logs/work/2026-11-26-ponytail-audit.md`）。
  Must fix 2件・Should fix 3件をその場で直した（詳細はレポート）。
- **運営方針は docs/operations.md に策定**。conclave の «生ログはフラットに時刻名で残す、
  中間物はコミットしない» を読み替え、このリポジトリの sessions/・work/・reports/・
  .cache/ の扱い、レビュー（ponytail-audit）・校正（yomiyasu）の進め方を1枚にまとめた。
- **校正（yomiyasu）は lint で点検し、直したらビフォー/アフターを残す**:
  - docs/operations.md: excess_bold の1件を直した（«メインのチェックアウトに書かれる» から
    太字を外す。事実であって強調でないため）。excess_list（35%）と metaphor_label（«原則»）は
    方針文書の構成上そのまま（箇条書きはルールの列挙に向く）。
  - anki-import.md 2件: excess_bold（1,000字あたり9.3個）は **kihon-joho の anki-import.md
    と同じ密度** で、太字は «必ず・1つずつ» など注意の目印。意味を変えないため直さない。
  - カード原稿（YAML）は出題文なので校正対象にしない。

## やったこと

- エンジン（`src/examkit/`）:
  - `steps/cards.py`: `choice_marks`（択一の選択肢記号）、`_supplement`（コラム併記）、
    デッキ種別不明時は落とす（黙って飛ばさない）。
  - `steps/validate.py`: V115（未定義分野）を mcq/mcq2/theory にも拡大、
    V118（カードIDのファイル跨ぎ重複）新設、docstring の SyntaxWarning 修正。
  - `tests/test_text.py`: `test_choice_marks`・`test_supplement_column` 追加。
- 設備士 空調（`exams/shase-setsubishi-kucho/`）:
  - `content/cards/mcq_cards.yaml`（22枚）・`cloze_cards.yaml`（26枚）新規。
  - `exam.yaml` に mcq/cloze デッキとノートタイプID。
  - `content/anki-import.md` に択一・穴埋めデッキの説明。
  - `verify/mcq_answers.yaml`・`cloze_answers.yaml`（再解答）。
- 設備士 衛生（`exams/shase-setsubishi-eisei/`）: 同上（択一22枚・穴埋め26枚）。
- `docs/operations.md`（運営方針）新規、`README.md` に状態表と方針へのリンク。
- 生成物を作り直し（site/ dist/ reports/）。
- 作り直しの過程で判明: main にコミット済みの `dist/kankoji-1kyu-1ji/kankoji_mcq.tsv` が
  現行エンジン（`(1)` 表記・`正答 (4)`）と食い違う古い形式（`1.`・`正答 4`）のままだった
  （監査修正コミットで作り直し漏れ）。今回は現行エンジンで作り直した結果、基本情報と同じ
  現行形式に揃った。カードID・guid は変わらないので学習履歴は保たれる。
  既存デッキの見た目を勝手に変えないよう、`choice_label` が未指定の試験は従来どおり
  `(1)` ／ `正答 (3)` で出すよう `answer_mark` を分離してある。

## 検証

- `uv run examkit build`（worktree 環境のため wheel 持ち込みで実行）: 全5試験成功。
- `validate`: 5試験とも **ERROR 0 / WARN 0**。
- `resolve`（再解答突合）:
  - 空調: 択一 22/22（100%）、穴埋め 38/38 空欄（100%）
  - 衛生: 択一 22/22（100%）、穴埋め 35/35 空欄（100%）
- `tests/test_text.py`: 6テスト全パス。
- 枚数: 空調 1165枚（公式76・一問一答1041・択一22・穴埋め26）、衛生 1122枚（公式70・一問一答1004・択一22・穴埋め26）。

## 環境の記録（調査結果の保存先）

- WSL からインターネット不通の原因調査 → 有線LANのWAN不通 ＋ WSL mirrored が
  既定ルートを有線に向ける ＋ DNS（192.168.1.1）が応答しない の重ね合わせ。
  詳細はこのセッションの整形版 `logs/sessions/` に残る。修正はしていない（ユーザー確認事項）。
- 代替環境: Windows 側で Linux x86_64 wheel を取得（`C:/Users/0383611/AppData/Local/Temp/examkit-wheels`）
  → `/mnt/c` 経由で `PYTHONPATH` に渡し、uv 管理の CPython 3.12.14 で実行するラッパ
  `examkit-run.sh` を Temp に置いた。リポジトリ外なのでコミットしない。

## 残したこと

- [Image #1] は添付として受け取れていない（穴埋めの箱の見た目は既存 cloze.py の仕様＝
  答えの長さに合わせた□の中に? と一致していると解釈して進めた。食い違うなら cloze.py の
  幅係数の見直し）。
- ponytail-audit の Nice to have 2件（mcq2 の記号のハードコード、TSV の id/deck 列の
  エスケープ）は直していない（理由は監査レポート）。
- 設備士の穴埋め再解答は «作成者自身» の初回解答。人の再解答が増えたら差し替え。
- **他試験への連続作業の結果**:
  - エネ管の公式 `vars` 欠落: **対応済み**（20式に vars を追加。残る F-MGT-001・F-MGT-005 は
    記号を持たない換算式・指標なので vars 不要）。管工事の25式も全て数値基準の列挙で
    記号が無いため vars の対象外と確認した。
  - **管工事の穴埋めカードは未着手のまま**（この topic の範囲が設備士のため）。2026-09-03 の
    作業記録に «130枚・分野別配分» の設計があるので、次は
    `feature/add-kankoji-cloze` の専用 worktree で行うのがよい。
