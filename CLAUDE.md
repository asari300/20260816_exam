# このリポジトリでの作業ルール

過去問PDFを一次資料として、資格試験の学習教材（理論書・解説HTML・Ankiデッキ）を
生成・検証するリポジトリ。全体像は [README.md](README.md)。

以下は**このリポジトリで作業するとき必ず守ること**。

---

## 1. 作業は git worktree の feature ブランチで行う

`main` の作業ツリーを直接編集しない。作業ごとに worktree を切る。

```bash
cd /home/mermaidscandalous/monorepo/Chaos/20260816_exam
git fetch --all --prune 2>/dev/null || true
git worktree add -b feature/<topic> .git-worktree/<topic> main
cd .git-worktree/<topic>
uv sync                      # ← 必須。理由は下記
```

- ブランチ名は `feature/<topic>`（例 `feature/add-denki-1kyu`）。`<topic>` は英小文字とハイフン。
- worktree は `.git-worktree/<topic>`（リポジトリ内・`.gitignore` 済みなので追跡されない）。
- 作業が終わって取り込んだら片付ける:
  `git worktree remove .git-worktree/<topic> && git branch -d feature/<topic>`

**`.venv` を worktree 間で共有・symlink してはいけない。**
`examkit` は editable install（`.venv/.../_editable_impl_examkit.pth`）で、
**メインチェックアウトの `src/` を指す**。共有すると worktree で編集したコードが
反映されないまま「動いている」ように見える。worktree ごとに `uv sync` すること。
同じ理由で `.claude/settings.json` の `worktree.symlinkDirectories` に `.venv` を入れない。

コミットは worktree の feature ブランチに対して行う。`main` へ直接コミットしない。

---

## 2. ディレクトリ構造の意味

**入力は `exams/<slug>/` に閉じ、出力は種類ごとに分ける。エンジンは試験固有の値を持たない。**
この3層の切り分けがこのリポジトリの設計の核で、崩してはいけない。

| 場所 | 意味 | 編集してよいか |
| --- | --- | --- |
| `src/examkit/` | **エンジン**。試験に依存しない処理だけ | ○（試験固有の分岐を足すのは禁止） |
| `exams/<slug>/exam.yaml` | **試験の定義**。名称・年度・出題構成・分野・合格基準・取得先 | ○ 試験固有の値はすべてここ |
| `exams/<slug>/sources/` | 一次資料（PDF・SOURCES.md） | ×（`examkit fetch` の取得物） |
| `exams/<slug>/canon/` | PDFから抽出した**正典**。answers / structure / questions | ×（`examkit extract-*` の生成物） |
| `exams/<slug>/manual/` | テキスト層が無く目視転記した箇所、および**機械では決まらず人が判断して入れた事実**（分野の割り当てなど） | ○ 手入力 |
| `exams/<slug>/content/` | **人が書くのはここだけ**。theory / cards / explanations | ○ |
| `exams/<slug>/verify/` | 再解答の記録 | ○ 手入力 |
| `site/` `dist/` `reports/` | 生成物。コミットする | ×（直接編集しない。再生成する） |
| `logs/` | 作業とセッションの記録 | 下記5参照 |
| `.cache/` | 中間物。コミットしない | × |

- `exams/<slug>/canon/questions/{年度}.json` が**唯一の正典**。
  理論書・カード・解説はこれだけを読む。
- 1フォルダ = 1つの**試験区分**。第一次/第二次のように出題形式が違うものは
  同じ試験でも別 slug（`...-1ji` / `...-2ji`）にする。
- **コードに試験ごとの分岐を足さない。** 分岐が要るように見えたら
  exam.yaml に項目が足りていないので、そちらを増やす。
- `site/` や `dist/` を手で直したくなったら、それは生成側（`src/examkit/`）の不具合。

人間の編集だけを見るには `git diff -- exams/*/content`。

---

## 3. 生成するファイルの種類と内容

すべて `uv run examkit build`（PDF取得と抽出まで戻すなら `--extract`）で作られる。
**手で書き換えない。** 生成器を直して作り直す。

| 生成物 | 作る手順 | 内容 |
| --- | --- | --- |
| `exams/<slug>/canon/answers/{年}.yaml` | `extract-answers` | 正答肢（複数正答は配列）・出題構成・PDFのsha256 |
| `exams/<slug>/canon/structure/{年}.json` | `extract-answers` | 必須／選択の区分（年度ごとに違う。決め打ち禁止） |
| `exams/<slug>/canon/questions/{年}.json` | `extract-questions` | ★正典。設問文・選択肢・正答・分野・図の有無・出典ページ |
| `site/<slug>/assets/figs/*.png` | `render` | 各問をPDFから切り出した画像（参照されなくなった分は自動削除） |
| `site/<slug>/theory/*.html` | `theory` | 分野別の理論書＋公式集。MathJax 同梱 |
| `site/<slug>/explanations/**` | `explanations` | 1問1ページの解説・年度別／分野別索引・頻出論点 |
| `site/index.html` | `build` | 試験の一覧 |
| `dist/<slug>/*.tsv` `*.apkg` | `cards` | Ankiカード（公式・理論・択一・応用能力・穴埋め。exam.yaml の `anki.decks` に挙げた種類だけ作る） |
| `dist/<slug>/COUNTS.md` `IMPORT.md` | `cards` | 枚数と取り込み手順 |
| `reports/<slug>/validate_report.md/.json` | `validate` | 機械検証。**ERRORが1件でもあれば失敗扱い** |
| `reports/<slug>/resolve_report.md` | `resolve` | 再解答と原稿の突合結果 |
| `exams/<slug>/content/theory/00-formulas.md` `README.md` | `theory` | 公式索引と目次（原稿フォルダにあるが生成物） |

**変更したら必ず `uv run examkit build` を通し、`validate` が ERROR 0 であることを確認する。**
Anki のノートタイプID・デッキ名・`guid_namespace` を変えると学習履歴が切れる。触らない。

---

## 4. HTML の見た目は CSS の再利用で統一する

**HTML を生成するコードは必ず [src/examkit/site.py](src/examkit/site.py) を通す。**

- 外枠は `site.page(...)`、パンくずは `site.crumbs(...)` を使う。
  ページごとに `<!doctype html>` を書き起こさない。
- スタイルは `site.CSS`（全ページ共通）と `site.EXPLAIN_CSS`（解説ページ用）の
  **2つだけ**。これらが `site/<slug>/assets/style.css` `explain.css` として書き出される。
- 新しい見た目が必要になったら、**その2つにクラスを足す**。
  `style="..."` のインライン指定や、ページ単位の `<style>` を書かない。
- 色は必ず CSS 変数（`--bg` `--fg` `--accent` `--line` `--quote` `--muted` `--mark`）を使う。
  ライト／ダークの両方が `prefers-color-scheme` で切り替わるので、生の色値を直書きすると片方で読めなくなる。
- 数式は `\(...\)` / `\[...\]`（MathJax）。Anki 側と同じ区切りに揃えてある。
- 相対リンクは `os.path.relpath` で組み立てる。`../../` を数えて書かない。

配色やナビの見た目を変えるときは site.py の1か所を直せば全ページに効く。効かないなら、
どこかが約束を破っている。

---

## 5. ログはすべて残す

### セッション記録（自動）

`.claude/settings.json` の `Stop` / `SessionEnd` フックが
[.claude/hooks/save_session_log.py](.claude/hooks/save_session_log.py) を呼び、
チャットの全内容を保存する。**消さない。**

```text
logs/sessions/<日付>-<セッションID>.md          読むための整形版
logs/sessions/raw/<日付>-<セッションID>.jsonl.gz 完全な生ログ（圧縮）
```

整形版はツール結果と思考を先頭だけに切り詰めてあるが、`raw/` には**全文が入っている**。
毎ターン上書きされるので、途中で落ちても直前までが残る。

### 作業記録（手動・作業ごとに1枚）

worktree で作業を始めたら `logs/work/<日付>-<topic>.md` を作り、終わりに書き上げる。
セッション記録は「何が起きたか」の全量だが、こちらは「何を決めたか」を残すためのもの。

```markdown
# <topic>

- 日付 / ブランチ / 対象の試験
- 依頼: 何を頼まれたか
- 決めたこと: 選択肢と、なぜそれを選んだか（後から読む人が再現できる粒度で）
- やったこと: 変更したファイルと理由
- 検証: build / validate / resolve の結果を数字で
- 残したこと: やらなかったこと・積み残し
```

### 検証レポート（自動）

`reports/<slug>/` に出る。生成物だが**コミットする**（検証を通した証跡なので）。

---

## 作業の締め方

1. `uv run examkit build` が通り、`validate` の ERROR が 0 であること
2. `logs/work/<日付>-<topic>.md` を書いたこと
3. feature ブランチにコミットしたこと（`main` へ直接コミットしない）
4. 生成物（`site/` `dist/` `reports/`）も一緒にコミットすること
