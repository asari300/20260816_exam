# ponytail-audit（2026-11-26）

対象: リポジトリ全体（worktree `add-setsubishi-qa` 時点）。レポートのみで、監査はコードを変えない。
変更は指摘ごとに「直す/直さない」を決めて、直すものは直後に修正して `build` で確認した。

## What this repo does

過去問PDFから正典・理論書・解説・Ankiデッキを生成し、機械検証と再解答の突合で
正しさを確認する学習教材リポジトリ。負荷の想定は «1人（または1エージェント）が
手順を1回ずつ実行する»。同時実行や多ユーザーは考慮しない。

## Findings

**Must fix**

1. `validate.py` の docstring に生の `\lt` があり、**Python 3.12 が SyntaxWarning を毎回出す**
   - **What:** 全手順で無害でない警告が標準エラーに出る。
   - **Problem:** docstring 内の `\l` が無効なエスケープ列。
   - **Fix:** docstring を修正（`\lt` → エスケープ済み）。1行。
   - **If we skip it:** 実害なし。ただし全実行で警告が混ざり、本当の警告が埋もれる。
   - → **直した**（build で警告消失を確認）。

2. 択一・一問一答カードの `field` は **未定義分野でも検証を通る**（V115 が穴埋めにしか掛かっていない）
   - **What:** 分野名のタイプミスがあると、手元の意図しない分野のデッキが生成される。
   - **Problem:** 同じルールを4つのカードファイルに別々に適用している。
   - **Fix:** V115 の分野チェックを mcq・mcq2・theory にも掛ける。数行。
   - **If we skip it:** デッキ階層が壊れても ERROR 0 で「通った」ことになる。
   - → **直した**。

**Should fix**

3. `.apkg` は1ファイルに全デッキを入れるのに、**ID の重複チェックがファイル単位**（V111）だけ
   - **What:** mcq_cards.yaml と theory_cards.yaml に同じ ID を書いても検証を通る。
   - **Problem:** guid は `guid_for(namespace, ID)` なので、跨ぎ重複は apkg 内で衝突する。
   - **Fix:** 4ファイルの ID を集めて V118（跨ぎ重複）を ERROR にする。
   - **If we skip it:** 学習履歴が切れる事故が検証で防げない。
   - → **直した**（V118 追加）。

4. `cards.main` が **作り方の分からないデッキ種別を黙って飛ばす**
   - **What:** `anki.decks` に typo（例 `cloze2`）があっても build は成功し、
     そのデッキだけが存在しないまま出荷される。
   - **Problem:** エラーを飲み込んでいる（«作ったつもりが作られていない»）。
   - **Fix:** 見つけたら exit 1 で落とす。
   - **If we skip it:** デッキ欠けに気づけない。
   - → **直した**。

5. 新規ロジック（`choice_marks`・`_supplement`）に **テストが無い**
   - **What:** 選択肢記号の切替とコラム併記は、択一カードの見た目を決める核。
   - **Fix:** `tests/test_text.py` に 2 テスト追加。
   - → **直した**。

**Nice to have（今回は直さない）**

6. `mcq2_cards` だけ `choice_marks` を使わず `(1)` をハードコードしている。
   応用能力（四肢択二）は足切りデッキで番号が定番なので現状維持。使いたくなったら
   `choice_label` を同じ仕組みに寄せる（数行）。
7. `write_tsv` が `id`・`deck` 列をエスケープしない。原稿側でタブを入れない運用が
   前提だが、カードIDにタブが入ると TSV が壊れる。原稿側の検査（V111系）で拾えるはずなので放置。

## Verdict

healthy。指摘は上の5件を修正済み。起きた環境障害（WSL からインターネット不通）は
コードの問題ではなく `logs/work/2026-11-26-add-setsubishi-qa.md` に調査結果を残した。

## Not checked

- `src/examkit/pdf/`（extract/glyphfix/plain）の内部は今回読んでいない。管工事の
  字形復元は複雑で、2026-11-15 の監査で重点確認済み。
- `site.py`・`explanations.py`・`resolve.py` の詳細（生成HTMLの外枠と突合の内側）。
  今回の変更はこれらに触れないため。
