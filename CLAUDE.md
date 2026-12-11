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
| `logs/local/` | フックの出力。生ログを含む | ×（**コミットしない**。`.gitignore` 済み） |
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

### セッション記録（自動で保存し、伏せ字版だけをコミットする）

`.claude/settings.json` の `Stop` / `SessionEnd` フックが
[.claude/hooks/save_session_log.py](.claude/hooks/save_session_log.py) を呼び、
チャットの全内容を保存する。**消さない。**

```text
logs/local/<日付>-<セッションID>.md           整形版（伏せ字済み）      … コミットしない
logs/local/raw/<日付>-<セッションID>.jsonl.gz 完全な生ログ（伏せ字なし） … 絶対にコミットしない
logs/sessions/<日付>-<セッションID>.md        締めの手順でコピーした写し … コミットする
```

- フックは**メインのチェックアウト**の `logs/local/` に書く。追跡しているファイルを書き換えないので、main の作業ツリーは汚れない。
- 整形版はツール結果と思考を先頭だけに切り詰めてある。全文は手元の `logs/local/raw/` にある。
  毎ターン上書きされるので、途中で落ちても直前までが残る。
- 伏せ字にするもの: メールアドレス、ローカルのユーザー名とホームのパス、トークンらしき文字列。
- コミットするのは、締めの手順（`/finish-work`）で `logs/sessions/` にコピーした整形版だけ。
  コピーした後に `python3 .claude/hooks/save_session_log.py --check <コピーしたファイル>` で、取りこぼしが 0 件であることを確かめる。
- **生ログはコミットしない。** 貼り付けた画像やローカルのパスがそのまま入っている。
- 2026-11-26 より前の記録（`logs/sessions/` の整形版と `logs/sessions/raw/`）は旧版のフックが書いたもので、
  伏せてあるのはメールアドレスだけ。消さずにそのまま置いてある。
- フックの失敗は `logs/local/hook-errors.log` に出る。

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

## 6. 穴埋め問題の作り方

択一カードは «4つから選ぶ» 練習で、選択肢を見れば分かるものも当たってしまう。
穴埋めは **«白紙から思い出す»** 練習で、用語の定義・数値・順序のように
「見れば分かるが書けない」ところを潰すためにある。作るかどうかは
exam.yaml の `anki.decks` に `cloze` を挙げるかどうかで決まる。

### 記法

原稿は `exams/<slug>/content/cards/cloze_cards.yaml`。空欄は本文に `[[答え]]` と書く。

```yaml
cards:
  - id: Z-KISO-001
    field: 基礎理論              # exam.yaml の fields の文字列そのまま
    importance: A                # A/B/C
    topics: [2進数]
    text: 10進数の1桁を4ビットの2進数で表す方式を、英字3文字で [[BCD]] という。
    note: 正式名称は2進化10進数。               # 省略可
```

- **1枚の空欄は1〜3か所。** 穴だらけにすると文意が取れなくなる。
- 表面では `[[…]]` が **□で囲んだ `?`** になり、裏面では答えに置き換わる。
- 同じものを指す標準的な書き方が複数ある用語は `[[主|別名1|別名2]]` と宣言する。
  先頭が正式名（箱の幅と裏面の見出しはこれで決まる）、以降は裏面に括弧で併記され、
  再解答の突合ではどれに当たっても一致になる。
  **宣言してよいのは «同じものの呼び方が実際に複数ある» ときだけ。**
  別の概念や、言葉足らずな答えを通すために並べてはいけない。

### 箱の幅は答えに合わせる。答えは表面に出さない

描画は [src/examkit/cloze.py](src/examkit/cloze.py) に閉じてある。**ここを迂回しない。**

- 箱の幅は答えの見た目の幅（全角1.0em／半角0.55em、`$ \ { }` は数えない）から
  `\hspace{…em}` を計算して与える。幅を固定すると「何文字くらいか」の手がかりが消えて、
  実際に書けるかどうかの練習にならない。
- **`\phantom{答え}` で幅を取ってはいけない。** 1行で書けるが、
  答えがフィールドのHTMLに残り、ソースを見れば読めてしまう。

### 答えは «一意に決まる短い語句・数値» にする

手順4-b で **空欄ごとに文字列で突き合わせる**（吸収するのは全角半角と空白の揺れだけ）。
言い換えの効く答えを書いた時点で、この検証は何も担保しなくなる。

- 良い: `[[3]]` `[[2の補数]]` `[[クリティカルパス]]` `[[FIFO]]`
- 悪い: `[[効率がよくなる]]`（言い方が何通りもある）
- **空欄の直後に語を続けない。** `[[デュアル]]システム` は「システム」を答えに
  含めるか決まらない。`[[デュアルシステム]]` と書く。
- 略語と日本語で揺れるものは、本文で書き方を指定する（「英字3文字で」）か、
  `[[主|別名]]` で両方を宣言する。**設問に綴りの指示を足し続けない** —
  カードが読みにくくなるだけなので、2つ以上の指示が要るなら別表記の宣言に寄せる。

### 検証は «裁定して閉じる»

自由記述は、独立した解き手と完全一致させ続けられない（言い回しが実行ごとに揺れる）。
完全一致を追うと、設問が綴りの注記だらけになるか、解き手の癖を別表記として
飲み込んで検証が形骸化するかのどちらかになる。だから **一件ずつ理由を書いて閉じる**。

再解答の側が誤っていた空欄は `verify/cloze_answers.yaml` の `adjudicated:` に書く。

```yaml
adjudicated:
  Z-DEV-004:
    1:
      answer: 5        # 裁定を下した時点の原稿の正式名。原稿の答えを変えると失効する
      reason: 空欄は特性の「個数」を問うている。モデル名を答えており設問の読み違い。
```

理由を書いたものだけが «裁定済み» として閉じられ、理由は
`reports/<slug>/resolve_report.md` に表で残る。**理由を書かずに並べない。**
書けないなら、それは原稿の側に不備があるということ。

択一の不一致も同じ形で閉じる。`verify/mcq_answers.yaml` の `adjudicated:` に
`Q-XXX: {answer: <原稿の正答>, reason: <理由>}` と書く（原稿の答えを変えると失効する）。
過去問の空欄（`format.unit: blank`）の不一致も同じ考え方で、`verify/blank_answers.yaml` の
`adjudicated: {QID: {"<空欄番号>": {answer: <公式正答>, reason: <理由>}}}` に書く
（公式正答が変わると失効し、理由が空ならエラー。閉じた空欄は一致に数えず、理由つきで `resolve_report.md` に出る）。

---

## 7. 記号・穴埋め選択・検算（全カード共通）

### 記号の意味 `symbols:`

数式 `$...$` に記号を書いたカードは、裏面に `記号: $ρ$ 密度〔kg/m³〕／…` が自動で付く。
意味は、カードの `symbols: [{sym, desc, unit}]` → 公式集 `formulas.yaml` の vars
（**定義が1つに決まる記号だけ**）の順で探す。どちらにも無い記号があれば validate が
**V120（ERROR）**。カードの文脈で意味が違うときも `symbols:` に書く。
トークンの切り方は [src/examkit/symbols.py](src/examkit/symbols.py) の1か所だけ。
`\text{}` `\mathrm{}` の中（単位）は記号に数えないので、単位は数式の外か `\mathrm{}` に書く。
`Q_{OA}` と `Q_OA` は同じ記号として扱う。

### 穴埋め選択（択一・択二の `[[]]`）

`question` に **空の `[[]]` をちょうど1つ**置くと、表面で □? になる。箱の幅は
**最長の選択肢**に合わせる（正答の幅だと箱の長さが手がかりになる）。答え入りの
`[[…]]` は置けない（**V122**）。再解答パックでは `［____］` になる。

### 検算 `calc:`

計算で出した数値を持つカードは `calc: [{expr, value, tol?}]` を付ける。ビルドのたびに
`expr` を評価し、`value` と相対誤差 `tol`（既定 0.01）を超えて違えば **V121（ERROR）**。
使えるのは四則・`**`・括弧・`ln log10 sqrt exp sin cos tan`・`pi` だけ
（[src/examkit/calc.py](src/examkit/calc.py)。`eval` は使わない）。

---

## 作業の締め方

1. `uv run examkit build` が通り、`validate` の ERROR が 0 であること
2. `logs/work/<日付>-<topic>.md` を書いたこと
3. feature ブランチにコミットしたこと（`main` へ直接コミットしない）
4. 生成物（`site/` `dist/` `reports/`）も一緒にコミットすること
5. セッション記録の整形版を feature ブランチの `logs/sessions/` にコピーし、`--check` で伏せ字の取りこぼしが
   0 件であることを確かめてからコミットすること（手順は `/finish-work`。放っておくと誰もコミットせず残らない）。
   生ログ（`logs/local/raw/`）はコミットしない
