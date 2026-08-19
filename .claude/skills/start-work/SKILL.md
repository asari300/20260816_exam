---
name: start-work
description: このリポジトリで新しい作業を始める。git worktree に feature ブランチを切り、uv sync して、作業記録の下書きを作る。「作業を始める」「worktree を切って」「feature ブランチで作業して」と言われたとき、またはこのリポジトリで実装・修正・追加を始める前に使う。
---

# 作業の開始

このリポジトリでは **`main` の作業ツリーを直接編集しない**。
worktree に feature ブランチを切ってから作業する。理由は
[CLAUDE.md](../../../CLAUDE.md) の「1. 作業は git worktree の feature ブランチで行う」。

## 手順

### 1. topic を決める

英小文字とハイフンで、何をするかがわかる短い名前（例 `add-denki-1kyu`,
`fix-trap-links`, `restructure-cards`）。ユーザーの依頼から自分で決めてよい。
迷うときだけ確認する。

### 2. worktree を作る

```bash
MAIN=/home/mermaidscandalous/monorepo/20260816_exam
TOPIC=<topic>
WT="$MAIN/../20260816_exam.worktrees/$TOPIC"

cd "$MAIN"
git worktree list                      # 同名が無いか確認
git status --porcelain                 # main 側に未コミットの変更が無いか確認
git worktree add -b "feature/$TOPIC" "$WT" main
```

`main` に未コミットの変更が残っていたら、**そこで止めてユーザーに伝える**。
勝手にコミットも stash もしない。

### 3. 依存を入れる

```bash
cd "$WT" && uv sync && uv run examkit exams
```

**`.venv` を main からコピー・symlink してはいけない。**
`examkit` は editable install で main の `src/` を指すため、
共有すると worktree で編集したコードが反映されないまま動いてしまう。

`examkit exams` が試験一覧を出せば準備完了。

### 4. 作業記録の下書きを作る

`logs/work/<YYYY-MM-DD>-<topic>.md` を
[`logs/work/_TEMPLATE.md`](../../../logs/work/_TEMPLATE.md) から作り、
「日付 / ブランチ / worktree / 対象の試験 / 依頼」まで埋める。
残りは作業しながら書き足す。

### 5. 以降はこの worktree の中で作業する

すべてのコマンドとファイル編集を `$WT` 側で行う。
`$MAIN` のパスを使っていないか、最初のファイル操作のときに一度確認すること。

## 終わったら

`/finish-work` を使う（検証 → 作業記録の仕上げ → コミット）。
