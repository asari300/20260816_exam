---
name: finish-work
description: このリポジトリの作業を締める。生成物を作り直して検証し、作業記録を仕上げ、feature ブランチにコミットする。「作業を終わる」「まとめて」「コミットして」と言われたとき、または一区切りついたときに使う。
---

# 作業の締め

順番に通す。**どれかが落ちたら、そこで止めて報告する。**
検証を通さずにコミットしない。

## 1. 生成物を作り直す

```bash
uv run examkit build
```

原稿（`exams/*/content/`）や `exam.yaml`、`src/examkit/` を触ったなら必須。
PDF取得や抽出のコードを触ったなら `--extract` を付けて抽出からやり直し、
`canon/` の差分が**意図した分だけ**であることを確認する。

期待する結果:

- 機械検証 **ERROR 0**（WARN は内容を確認して報告する）
- 再解答の突合 **不一致 0 / 未解答 0**

### 原稿（カード・穴埋め）を足したなら、必ず解き直してから締める

自分で作った問題は、**答えを伏せたパックだけを見て解き直し**、原稿と突き合わせる。
原稿を書いた本人に解かせない（自分の誤りは自分では見えない）。

```bash
uv run examkit resolve --pack     # .cache/<slug>/resolve/ にパックが出る
#   mcq_pack.md    … 択一・択二。選択肢の番号で答える
#   cloze_pack.md  … 穴埋め。空欄ごとの語句で答える
uv run examkit resolve            # verify/ の再解答と原稿を突合
```

- 択一は `verify/mcq_answers.yaml`、穴埋めは `verify/cloze_answers.yaml` に記録する。
- **不一致は必ず1件ずつ調べる。** 原稿が誤っていることも、設問が両義的なことも、
  再解答が誤っていることもある。原稿を直したら、**書き直した問題を伏せた状態で
  もう一度解き直して**一致を確かめる（直した文言に合わせて記録を書き換えない）。
- 穴埋めで «中身は合っているのに書き方が違う» ものは、
  同じものの呼び方が複数あるなら `[[主|別名]]` を宣言し、
  再解答の側が誤っているなら `adjudicated:` に理由を書いて閉じる。
  詳しくは [CLAUDE.md](../../../CLAUDE.md) の「6. 穴埋め問題の作り方」。

## 2. 生成物の健全性を確認する

HTML を触ったなら、リンク切れが無いことを確かめる。

```bash
python3 - <<'PY'
import re
from pathlib import Path
from urllib.parse import unquote
ATTR = re.compile(r'(?:href|src)="([^"]+)"')
bad, n = [], 0
for html in sorted(Path("site").rglob("*.html")):
    for raw in ATTR.findall(html.read_text(encoding="utf-8")):
        if raw.startswith(("http://", "https://", "#", "mailto:", "data:")):
            continue
        t = unquote(raw.split("#")[0])
        if not t:
            continue
        n += 1
        if not (html.parent / t).resolve().exists():
            bad.append((html.as_posix(), raw))
print(f"相対リンク {n} 件 / 切れ {len(bad)} 件")
for f, l in bad[:20]:
    print(" ", f, "->", l)
PY
```

見た目を変えたなら、`src/examkit/site.py` の共通CSSだけで済んでいるか確認する
（インライン `style=` やページ単位の `<style>` を足していないこと）。

## 3. 作業記録を仕上げる

`logs/work/<日付>-<topic>.md` の「決めたこと / やったこと / 検証 / 残したこと」を埋める。
検証は**数字で**書く。通っていない項目は「通っていない」と書く。

## 4. セッション記録をコピーして伏せ字を検査する

フックはメインのチェックアウトの `logs/local/` に整形版を書いている。
最新の状態に書き直してから、worktree の `logs/sessions/` にコピーする。

```bash
MAIN=$(git worktree list --porcelain | awk '/^worktree /{print $2; exit}')
BRANCH=$(git branch --show-current)
MD=$(CLAUDE_PROJECT_DIR="$MAIN" python3 .claude/hooks/save_session_log.py --latest --match "$BRANCH" --out "$MAIN/logs/local")
cp "$MD" logs/sessions/
python3 .claude/hooks/save_session_log.py --check "logs/sessions/$(basename "$MD")"
```

- 同じプロジェクトで別のセッションが並行して動いていることがある。`--match "$BRANCH"` で、
  このブランチ名を含む transcript に絞る。セッション ID が分かっているなら `--session <ID>` の方が確実。
- `--check` の取りこぼしが **0 件**であること。1 件でもあれば、フックの `REDACTIONS` に規則を足して作り直す。手で直さない。
- 検査するのは今回コピーしたファイルだけ。2026-11-26 より前の記録は旧版のフックが書いたもので、検査には通らない。
- `logs/local/raw/` の生ログは**絶対にコミットしない**（`.gitignore` 済み。`git add -f` で入れない）。

## 5. コミットする

```bash
git status --porcelain          # 生成物も含めて全部見る
git add -A
git commit
```

- **feature ブランチにコミットする。`main` へ直接コミットしない。**
- 生成物（`site/` `dist/` `reports/`）と `logs/work/` `logs/sessions/` も一緒に入れる。
- コミットメッセージは「何を・なぜ」。生成物のファイル数は列挙しない。

コミット前に `git status` を読み、**意図していない差分が無いか**を必ず確認する。
`.apkg` は再生成のたびに中身が変わるので、内容を変えていないのに差分が出ていたら
その旨を報告する。

## 6. 報告する

ユーザーには次を伝える。

- 何を変えたか
- 検証の結果（数字）
- ブランチ名と worktree のパス、`main` への取り込み方
- 積み残しがあれば、その内容

worktree の片付け（`git worktree remove` / `git branch -d`）は
**取り込みが済んでからユーザーが判断する**。勝手に消さない。
