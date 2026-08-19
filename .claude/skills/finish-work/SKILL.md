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

セッション記録（`logs/sessions/`）はフックが自動で更新している。消さない。

## 4. コミットする

```bash
git status --porcelain          # 生成物も含めて全部見る
git add -A
git commit
```

- **feature ブランチにコミットする。`main` へ直接コミットしない。**
- 生成物（`site/` `dist/` `reports/`）と `logs/` も一緒に入れる。
- コミットメッセージは「何を・なぜ」。生成物のファイル数は列挙しない。

コミット前に `git status` を読み、**意図していない差分が無いか**を必ず確認する。
`.apkg` は再生成のたびに中身が変わるので、内容を変えていないのに差分が出ていたら
その旨を報告する。

## 5. 報告する

ユーザーには次を伝える。

- 何を変えたか
- 検証の結果（数字）
- ブランチ名と worktree のパス、`main` への取り込み方
- 積み残しがあれば、その内容

worktree の片付け（`git worktree remove` / `git branch -d`）は
**取り込みが済んでからユーザーが判断する**。勝手に消さない。
