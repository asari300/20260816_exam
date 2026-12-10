---
title: GitHub での共同作業（Issue・Pull Request・レビュー・fork・保護・マージ方法）
order: 10
field: GitHub での共同作業
desc: Git と GitHub の違い、GitHub flow、Issue と PR の連携キーワード、PR とレビュー、CODEOWNERS、3つのマージ方法が履歴に残すもの、fork と upstream、ブランチ保護、署名の Verified、HTTPS／SSH 認証
---

# GitHub での共同作業（Issue・Pull Request・レビュー・fork・保護・マージ方法）

この章が終わると、次のことができる。

- **Git と GitHub の役割の違い**を説明し、GitHub 上の共同作業が **Git のブランチ・マージ・リモートの上に乗っている**ことを前提に考えられる。
- Issue・PR・レビューの流れと、**Issue を PR で自動的に閉じる条件**を説明できる。
- **3つのマージ方法**が履歴とハッシュに何をするかを、手元で再現して確かめた結果から言える。
- fork を最新に保ち、ブランチ保護と CODEOWNERS が何を強制するかを説明できる。

教材全体での比重は **12%**（教材独自の配分）。

**この章の根拠について**：GitHub の機能は **docs.github.com の記述**（CC BY 4.0。出典の一覧は `sources/SOURCES.md`）を読んで自分の言葉でまとめたもの。**GitHub 上では何も実行していない**（`gh` も使っていない）。手元で確かめられる Git 側の挙動（マージ方法に相当する操作、fork の同期、`refs/pull` を取る refspec）だけを、ローカルのベアリポジトリで再現した。ページに書かれていなかった点は書かない、または〔補足〕とした。GitHub の機能は **プランや設定で変わり、画面も頻繁に変わる**ので、上限値・価格・ボタンの名前は扱わない。

---

## 1. Git と GitHub

| | Git | GitHub |
| --- | --- | --- |
| 何か | 分散バージョン管理のソフトウェア（1〜9 章） | Git リポジトリを **ホストし、共同作業の機能**（Issue・PR・レビュー・自動化）を足したサービス |
| 履歴の置き場所 | 各自の手元に全履歴 | 共有の «リモート»（8 章の `origin`） |
| 認証 | 無い（ローカル操作は認証不要） | ユーザー・組織・権限・2 要素認証など |

**PR・Issue・レビュー・Actions は Git の機能ではなく GitHub の機能**。ブランチ・コミット・マージ・push は Git。したがって «GitHub で見える履歴の形» は、**どの Git 操作で取り込んだか**（6 節）で決まる。

### 1-1. リポジトリの公開範囲と標準的なファイル

- 公開範囲：**public**（インターネット上の誰でもアクセス可）、**private**（所有者と明示的に権限を与えた人など）、**internal**（組織内のリポジトリの一部で使える）。**管理者権限のある人が変更できる**（docs.github.com「About repositories」）。
- **`SECURITY.md`** は «脆弱性の報告方法» を書くファイルで、公開リポジトリには置くことが勧められている（同上）。README・LICENSE・CONTRIBUTING も一般的な名前のファイルだが、**この章の根拠にしたページには書かれていない**〔補足：慣習としての記述〕。
- 既定ブランチ（default branch）：GitHub が «主となるブランチ» として扱う。**名前は Git の `init.defaultBranch` とは別の話**（1 章）。Issue を自動で閉じる条件（3 節）などで «既定ブランチ» が効く。

### 1-2. GitHub への認証（Git 操作）

| URL の形 | 認証 |
| --- | --- |
| HTTPS：`https://github.com/user/repo.git` | **パスワードの代わりに個人用アクセストークン**を入れる、または **credential helper** に任せる |
| SSH：`git@github.com:user/repo.git` | **鍵ペアを作って公開鍵を GitHub アカウントに登録**する（秘密鍵のパスフレーズを使う） |

- **パスワードによる Git の認証は廃止された**（docs.github.com「About remote repositories」）。«パスワードが通らない» の定番の原因。
- 手元の資格情報は Git Credential Manager や GitHub CLI などに覚えさせられる（上記ページ）。**トークンやキーをリポジトリにコミットしない**（11 章）。
- `git remote set-url`（8 章）で HTTPS と SSH を切り替えられる。

---

## 2. GitHub flow：ブランチ → PR → レビュー → マージ

docs.github.com が «GitHub flow» として示す流れ（ブランチ名や機能の細部は組織ごとに違う）。

1. **ブランチを作る**（既定ブランチから。短くて内容が分かる名前）
2. **変更する**（コミットは «1つの完結した変更»、メッセージは明確に）
3. **PR（pull request）を作る**（変更の要約と解決する問題を書き、関連する Issue をリンクする。早い段階の意見がほしいときは **draft PR**）
4. **レビューのコメントに対応する**
5. **マージする**
6. **ブランチを削除する**（PR とコミット履歴は残る）

- 作業は **別のブランチ**で行い、**既定ブランチはマージされるまで影響を受けない**。無関係な変更は別のブランチ・別の PR に分ける。
- push は **作業のバックアップ**にもなる（リモートに複製が残る）。
- ここまでの手順の裏側は、5〜8 章のコマンド：`switch -c`・`commit`・`push -u`・`merge`・`push --delete`。

---

## 3. Issue と PR の連携

**Issue** は «課題・要望・バグの記録»。PR の説明やコミットメッセージに **キーワード** を書くと、PR と Issue が結び付き、**マージされたときに Issue が自動で閉じる**。

| 項目 | 内容（docs.github.com「Linking a pull request to an issue」） |
| --- | --- |
| キーワード | **close／closes／closed、fix／fixes／fixed、resolve／resolves／resolved**（大文字小文字は区別しない。後ろにコロンがあってもよい） |
| 同じリポジトリの Issue | `Closes #10` |
| 別のリポジトリの Issue | `Fixes owner/repository#100` |
| 複数 | **Issue ごとにキーワードと番号を書く** |
| 閉じる条件 | **PR がリポジトリの既定ブランチを対象にしている**こと。**他のブランチが対象だとキーワードは無視**され、リンクもできず、マージしても Issue に影響しない |
| 書く場所 | **PR の説明**に書くと PR と Issue が結び付く。**コミットメッセージ**でも、そのコミットが既定ブランチにマージされたとき Issue が閉じるが、その PR は «リンクされた PR» に出ない |

- **本文の `#10` だけでは «参照» の言及にすぎず**、キーワードが無いと自動では閉じない〔補足：言及と閉じるキーワードの区別は上記のページの記述の整理。言及だけの挙動は実行していない〕。
- キーワードの結び付きを解くには、PR の説明を編集してキーワードを消す。

---

## 4. Pull request とレビュー

**PR は «ブランチの変更を取り込む提案» と、その議論・レビューの場**。変更を持つ側（**head ブランチ**）を、取り込み先（**base ブランチ**）へマージしてよいかをレビューする。

- **タブ**：**Conversation**（説明・時系列・コメント・レビュー）、**Commits**（PR のブランチが時間とともにどう変わったか）、**Checks**（自動テストやビルドなどの結果）、**Files changed**（レビュアーが見る差分）。マージできない理由や足りない承認は **merge status** に出る。
- **draft PR** は **マージできず**、コードオーナーへのレビュー依頼も自動では出ない。«レビュー可» に変えるとコードオーナーに依頼が出る。いつでも draft に戻せる。
- **協力の2つの形**：
  - **共有リポジトリ型**：push 権限のある人が、同じリポジトリにトピックブランチを作って PR を出す。
  - **fork 型**：**読み取り権限があれば（所有者が許す場合）fork して**、自分の fork に push し、そこから upstream へ PR を出す。upstream の許可なしに自分の fork へ push できる。
- **Files changed の差分は、PR のページとブランチの比較ページで共通の祖先（merge base）が違う場合があり、同じブランチでも差分が変わることがある**（docs.github.com「About pull requests」）。base が進んだあとは特に。4 章の `A..B` と `A...B` の違い（共通祖先からの片側の差分）が、PR の差分を考えるときの手がかりになる〔補足：PR の差分を三点形式で計算していると断言する記述はそのページに無い。比較の考え方の整理〕。

### 4-1. 手元で PR を取り込む（refs/pull）

GitHub は PR ごとに **`refs/pull/ID/head`**（PR の先端のコミット）という参照を作る。**plain な git で取得できる**：

```text
git fetch origin pull/ID/head:BRANCH_NAME
```

- `ID` は PR の番号、`BRANCH_NAME` は作られる手元のブランチ（docs.github.com「Checking out pull requests locally」）。
- **`refs/pull/` は読み取り専用**。`refs/pull/ID/head` への push は `deny updating a hidden ref` で失敗する。
- fork 側の PR でも同じ形で取れる。

次は **ローカルのベアリポジトリに `refs/pull/7/head` を手で作って模擬**した結果（GitHub 上の実行ではない）。refspec の仕組み（8 章）で通常のブランチと同じように取れる。

```
# GitHub が PR ごとに作る refs/pull/番号/head を、手元で模擬する（本物の GitHub では実行していない）
$ git -C fork.git update-ref refs/pull/7/head $(git -C fork.git rev-parse fix-typo)
$ git -C fork.git for-each-ref refs/pull
b4e33ec4fb72fe09fb4ad9de3f9ee5169e98a85b commit	refs/pull/7/head
$ git fetch origin pull/7/head:pr-7 2>&1 | tail -1; git log --oneline -1 pr-7
 * [new ref]         refs/pull/7/head -> pr-7
b4e33ec fix-typo: 自分の修正
$ git branch -r | grep -c pull; git show-ref | grep -c refs/pull
0
0
```

- `git fetch origin pull/7/head:pr-7` で、`refs/pull/7/head` が手元の `pr-7` ブランチになった。
- `git branch -r` や `show-ref` に `refs/pull` が出ない：**既定の fetch の refspec は `refs/heads/*` だけ**を写すため（8 章の `fetch = +refs/heads/*:refs/remotes/origin/*`）。PR の ref は **明示して取る**。

---

## 5. レビューと CODEOWNERS

**レビューの3種類**（docs.github.com「About pull request reviews」）：

| 種類 | 意味 |
| --- | --- |
| **Comment** | 承認も変更要求もしない一般的な意見 |
| **Approve** | «マージしてよい» |
| **Request changes** | マージ前に対応してほしい指摘 |

- 読み取り権限があれば PR をレビュー・コメントできる。**«承認を必須にする» のはブランチ保護（7 節）の設定**。レビューの機能だけでは強制されない。
- **CODEOWNERS** ファイルで **«このパスの変更は誰がレビューするか»** を決める。PR が所有者のコードを変更すると、**レビューが自動で依頼される**。

| 項目 | 内容（docs.github.com「About code owners」） |
| --- | --- |
| 置き場所 | **`.github/`・リポジトリのルート・`docs/`** のいずれかの `CODEOWNERS`。複数あれば **この順で最初に見つかったもの** |
| 書き方 | **gitignore に近いパターン** ＋ 所有者（**`@ユーザー名`**、**`@組織/チーム名`**、場合によりメールアドレス）。**複数の所有者は同じ行に並べる** |
| 複数の行が一致 | **最後に一致した行が優先**（順序が重要） |
| 使えない gitignore の機能 | `#` のエスケープ、`!` の否定、`[ ]` の文字範囲 |
| どのブランチのファイルか | **PR の base ブランチ**のもの（fork から upstream への PR なら upstream のもの） |
| 条件 | **コードオーナーは書き込み（write）権限が必要** |
| 強制するには | **ブランチ保護で «コードオーナーのレビューを必須» にする**。所有者のうち **誰か1人の承認**で足りる |

- **«CODEOWNERS を置いた＝承認が必須» ではない**。必須にするのは保護の設定。
- CODEOWNERS ファイル自体を保護するには、そのファイルにも所有者を割り当てる（上記ページ）。

---

## 6. マージの3つの方法：履歴に何が残るか

PR をマージする方法は **3つ**（docs.github.com「About pull request merges」。**書き込み権限が要り、リポジトリがその方法を許可している必要がある**）。手元で **同じ状況から3通りに再現した**（`main` が先へ進み、`feature` が分岐している）。

```
$ git log --oneline --graph --all --decorate
* e8e9b9d (HEAD -> main) m2: main が先へ進んだ
| * a159e9e (feature) f2: 機能を完成
| * ca09520 f1: 機能の下地
|/  
* 0c64141 m1
# 1. Merge commit（--no-ff に相当）
$ git merge --no-ff feature -m 'PR #1 を取り込む'; git log --oneline --graph --decorate
Merge made by the 'ort' strategy.
 f1.txt | 1 +
 f2.txt | 1 +
 2 files changed, 2 insertions(+)
 create mode 100644 f1.txt
 create mode 100644 f2.txt
*   10651df (HEAD -> main) PR #1 を取り込む
|\  
| * a159e9e (feature) f2: 機能を完成
| * ca09520 f1: 機能の下地
* | e8e9b9d m2: main が先へ進んだ
|/  
* 0c64141 m1
$ git cat-file -p HEAD | grep -c '^parent'
2
# 2. Squash and merge（--squash ＋ commit に相当）
$ git merge --squash feature -q; git commit -qm 'PR #1: 機能を追加'; git log --oneline --graph --decorate --all
Automatic merge went well; stopped before committing as requested
Squash commit -- not updating HEAD
* 6c23e4f (HEAD -> main) PR #1: 機能を追加
* bd7679a m2: main が先へ進んだ
| * fe29c44 (feature) f2: 機能を完成
| * a2f60f8 f1: 機能の下地
|/  
* 8cca5c5 m1
$ git branch --no-merged; git cat-file -p HEAD | grep -c '^parent'
  feature
1
$ git show --stat --format=%s HEAD | tail -4

 f1.txt | 1 +
 f2.txt | 1 +
 2 files changed, 2 insertions(+)
# 3. Rebase and merge（rebase してから fast-forward に相当）
$ git log --format='%h %s' feature
6c17bec f2: 機能を完成
321d703 f1: 機能の下地
2f970d1 m1
$ git rebase -q main feature; git switch -q main; git merge -q --ff-only feature; git log --oneline --graph --decorate --all
* 5aeafdb (HEAD -> main, feature) f2: 機能を完成
* e5c70af f1: 機能の下地
* a76cf86 m2: main が先へ進んだ
* 2f970d1 m1
$ git branch --no-merged
```

| 方法 | docs の説明 | 手元の再現で確かめたこと |
| --- | --- | --- |
| **Merge commit** | すべてのコミットを取り込み、**マージコミットを足す**（`--no-ff`）。«明示的な合流点» が残る | **親が2つ**のマージコミットができ、`feature` のコミットのハッシュは **そのまま** |
| **Squash and merge** | PR の全コミットを **1つのコミットにまとめて** base へ。中間のコミットは残らない | base に **1コミット（親1つ）**。**`feature` の元のコミットは base から辿れない**ので、`git branch --no-merged` に残る |
| **Rebase and merge** | **各コミットを個別に**足し、マージコミットは作らず **線形の履歴**。**新しいコミット（新しい SHA）にし、コミッター情報は必ず更新**される。**最初から空のコミットは落とす**（plain `git rebase` は既定で保持） | `feature` の2コミットが **新しいハッシュで `main` の先頭に並び**、履歴が一直線。マージコミットなし |

読み取れること。

- **履歴の形が変わる**：merge commit は枝分かれが残り、squash は «1PR＝1コミット»、rebase は一直線で元のコミットは別のハッシュになる（6 章）。**どれを使うかはチームの方針**。
- **squash／rebase は、元のブランチのコミットと «別のコミット»** を base に作る。ブランチ側から見ると **取り込み済みと判定できない**：squash の再現で `git branch --no-merged` に `feature` が残った（5 章の `--squash` と同じ）。**削除は PR のあとに GitHub 側で行うか、手元では `-D`**。
- **PR のあとにブランチを使い回すと**：

```
# 続き：squash 後、同じ feature に新しいコミットを足して再び PR にすると
$ git switch -q feature; echo f3 > f3.txt; git add f3.txt; git commit -qm 'f3: 追加の修正'
$ git log --oneline main..feature
cd10aec f3: 追加の修正
fe29c44 f2: 機能を完成
a2f60f8 f1: 機能の下地
$ git diff --stat main...feature
 f1.txt | 1 +
 f2.txt | 1 +
 f3.txt | 1 +
 3 files changed, 3 insertions(+)
# squash 済みのコミットは main 側に別のハッシュで入っているため、feature の古いコミットも「main に無い」扱いになる
$ git rebase main 2>&1 | tail -3
Rebasing (1/3)
dropping a2f60f867612b2872874b3d075b5b86a57012ad3 f1: 機能の下地 -- patch contents already upstream
Rebasing (2/3)
dropping fe29c4488ee1f7459cf20fd35e4fb2767e7825e0 f2: 機能を完成 -- patch contents already upstream
Rebasing (3/3)
Successfully rebased and updated refs/heads/feature.
```

- squash 済みの `feature` に新しいコミットを足すと、`main..feature` には **古い2コミットも出る**。`git diff main...feature` の差分にも **古い変更が再び現れる**（共通祖先が `m1` のままだから）。**同じブランチを再利用すると、重複や衝突の原因になる**（docs も «squash は短命なブランチ向き» と述べ、再利用での繰り返しの衝突を注意する）。ここでは `git rebase main` が **`patch contents already upstream` で古い2コミットを落とした**ので、最新の `main` へ rebase してから PR にすれば解消する。
- **間接的なマージ**：PR の head のコミットが、別の PR や直接の push で base から辿れるようになると、**その PR も «マージ済み» になる**。**ブランチ保護の条件を満たしていなくても**そうなる（docs.github.com の同ページ）。
- rebase and merge が自動でできないときは、**手元で rebase して衝突を解決し、ブランチを push し直す**。

---

## 7. ブランチの保護

**重要なブランチ（`main` など）に、マージ・push の条件をかける**。docs.github.com「About protected branches」が挙げる主な項目：

| 項目 | 意味 |
| --- | --- |
| **PR のレビューを必須にする** | 指定数の承認が必要。**新しいコミットで古い承認を無効にする**・**コードオーナーの承認を必須にする**・**最後に push した人以外の承認を必須にする**といったオプション。**Changes requested のレビューは解消されるまでマージできない** |
| **ステータスチェックを必須にする** | 必須の CI などが **成功（またはスキップ・中立）**。**strict** にすると «base に最新の状態であること» も要求 |
| **会話の解決を必須にする** | PR のコメントがすべて解決済み |
| **署名つきコミットを必須にする** | 署名され、検証できるコミットだけ push できる |
| **線形の履歴を必須にする** | **マージコミットを禁止**（squash または rebase のマージだけ） |
| **マージキュー** | 混み合うブランチへのマージを自動で順番待ちにし、最新状態でテストする |
| **push できる人を制限する** | 指定したユーザー・チーム・アプリだけ |
| **force push を許可／削除を許可** | **既定ではどちらも禁止** |
| **バイパスを許さない** | 管理者なども同じ制限を受ける |

- **既定で保護されたブランチへの force push と削除は禁止**。許可しても **他のルールを上書きしない**（線形履歴の保護があれば force push したマージコミットも拒否される）。8 章の `--force-with-lease` でも、**保護されたブランチには通らない**ことが多い。
- **既定では管理者（admin）はルールの制限を受けない**。受けさせるには «バイパスを許さない» にする。**「保護している」でも管理者には効かない設定**がありうる。
- **ブランチ保護ルール**は **同時に1つしか適用されない**（重なると予測しにくい）。**ルールセット**にはこの制限が無く、既存の保護ルールを変換できる（上記ページ）。
- **プランや所有者（個人／組織）で使える項目が違う**（例：push の制限は組織所有のリポジトリなど）。**使える機能は契約と設定を確認する**〔この教材では各プランの内訳は扱わない〕。

---

## 8. fork と upstream

**fork は «別のリポジトリとして作られるコピー»**（元は upstream）。**独自の設定とアクセス権を持ちつつ、元との関連が保たれる**。ブランチとは別物で、**fork は自分の Issue・PR・Actions などを持つ**。

- 同じネットワーク内のリポジトリは **Git のデータを共有**するので、**一方に push したコミットが、他の fork や upstream からアクセスできることがある**（docs.github.com「About forks」）。
- **公開リポジトリの fork は公開、非公開リポジトリの fork は非公開**。fork 単独では公開範囲を変えられない。
- PR の作者が許せば、**upstream の保守者が PR のブランチに push できる**（個人所有の fork の場合）。
- **fork ≠ clone**：clone は手元へのコピー（8 章）、fork は GitHub 上のサーバー側のコピー。fork を **clone して作業する**のが普通。

### 8-1. fork を upstream に追従させる（Git の手順）

GitHub のページは «同期の手順» を書いていないので、**Git の機能として** 手元で再現した（upstream と fork はローカルのベアリポジトリ）。

```
$ git init -q --bare -b main upstream.git
$ git clone -q upstream.git seed; cd seed; echo u1 > u.txt; git add u.txt; git commit -qm 'upstream: u1'; git push -q origin main
warning: You appear to have cloned an empty repository.
$ git clone -q --bare upstream.git fork.git
$ git clone -q fork.git me && cd me
$ git remote -v
origin	/tmp/demo/c10/fork.git (fetch)
origin	/tmp/demo/c10/fork.git (push)
$ git remote add upstream ../upstream.git; git remote -v | grep upstream
upstream	../upstream.git (fetch)
upstream	../upstream.git (push)
# --- upstream 側で別の人が進める ---
$ echo u2 > u.txt; git commit -qam 'upstream: u2'; git push -q origin main
# --- 自分の fork を最新にする ---
$ git switch -q -c fix-typo; echo my > my.txt; git add my.txt; git commit -qm 'fix-typo: 自分の修正'; git switch -q main
$ git fetch upstream; git status -sb
From ../upstream
 * [new branch]      main       -> upstream/main
## main...origin/main
$ git merge --ff-only upstream/main; git push -q origin main; git status -sb
Updating 5866af9..2e363bc
Fast-forward
 u.txt | 2 +-
 1 file changed, 1 insertion(+), 1 deletion(-)
## main...origin/main
$ git rebase main fix-typo -q; git push -q -u origin fix-typo; git log --oneline --graph --all --decorate | head -5
* b4e33ec (HEAD -> fix-typo, origin/fix-typo) fix-typo: 自分の修正
* 2e363bc (upstream/main, upstream/HEAD, origin/main, origin/HEAD, main) upstream: u2
* 5866af9 upstream: u1
```

- fork を clone した `origin` に加えて、**元のリポジトリを `upstream` という名前のリモートに追加**する（名前は慣習）。
- `git fetch upstream` で `upstream/main` が手に入り、`git status -sb` はまだ `origin/main` と同期（**fetch しただけでは `main` は動かない**。8 章）。
- `git merge --ff-only upstream/main`（履歴を勝手に作らない）→ `git push origin main` で、**自分の fork の `main` を upstream に揃えた**。
- 作業ブランチ `fix-typo` は **`git rebase main fix-typo`**（未 push のうちに）で最新の `main` の上へ載せ替えた。**push 済みのものは force が要る**（6・8 章）。
- **自分の fork の `main` に直接コミットしない**のが無難：upstream と食い違い、同期が衝突する。

---

## 9. 署名の Verified

**GitHub は GPG・SSH・S/MIME の署名を検証できる**（SSH は Git 2.34 以降、S/MIME は 2.19 以降）。9 章で実行した署名のコミットに対して、表示は次のようになる（docs.github.com「About commit signature verification」）。

| 表示 | 意味 |
| --- | --- |
| **Verified** | 署名があり、GitHub が検証できた |
| **Unverified** | 署名はあるが、GitHub が検証できなかった |
| 表示なし | 署名がない |

- **GPG・SSH は公開鍵を GitHub のアカウントに追加**して検証する。S/MIME は公開鍵のアップロードは不要。
- **vigilant mode**（既定ではオフ）にすると、より厳しい表示（「Partially verified」など）になる。
- ブランチ保護で **署名つきコミットを必須**にできる（7 節）。
- ローカルの `git log --show-signature` が `Good` でも、**GitHub 側に鍵を登録しないと Verified にならない**（9 章の検証は «手元の許可リスト» が基準）。

---

## 10. 判断の型

| 状況 | どうする |
| --- | --- |
| 作業を始める | 既定ブランチから `git switch -c 内容が分かる名前` |
| 早い段階で意見がほしい | **draft PR** にする |
| PR で Issue を閉じたい | PR の説明に `Closes #番号`（**既定ブランチ宛**であること） |
| 特定のパスのレビューを必ず通したい | **CODEOWNERS** ＋ ブランチ保護で «コードオーナーの承認を必須» |
| 履歴を一直線にしたい | **Rebase and merge**（または保護で «線形の履歴を必須»） |
| PR を1コミットにまとめたい | **Squash and merge**（ブランチの再利用は避ける） |
| 枝分かれの記録を残したい | **Merge commit** |
| 他人のリポジトリに貢献したい | **fork ＋ PR** |
| fork を最新にしたい | `git remote add upstream …` → `fetch upstream` → `merge --ff-only upstream/main` → `push` |
| PR の中身を手元で試したい | `git fetch origin pull/ID/head:ブランチ` |
| `main` を事故から守りたい | ブランチ保護（レビュー・ステータスチェック・force push 禁止） |
| HTTPS の push でパスワードが通らない | **トークン**か credential helper、または SSH |

## 11. 落としやすい点

1. **PR・Issue・Actions は Git の機能ではない**。履歴の形を決めるのは **マージ方法**。
2. **`Closes #番号` は «既定ブランチ宛の PR» でしか効かない**。
3. **squash／rebase のマージは元のコミットを残さない**。ブランチを使い回すと重複・衝突のもと。ブランチは取り込み済みと判定されない（`-d` 不可）。
4. **レビューの «Approve» だけでは強制にならない**。必須にするのはブランチ保護。
5. **CODEOWNERS は base ブランチのものが使われる**。最後に一致した行が勝つ。所有者は write 権限が必要。
6. **管理者は既定で保護の制限を受けない**。
7. **既定の fetch は `refs/pull/*` を取らない**。明示して取る。
8. **fork に直接 `main` へコミットしない**。upstream の同期が衝突する。
9. **Verified には GitHub 側の鍵の登録が要る**。
10. **GitHub の機能名・画面・上限はプランや時期で変わる**。概念を押さえ、細部は最新のドキュメントで確認する。

---

## 事実 → 根拠（URL か実行）

| 事実 | 根拠 |
| --- | --- |
| リポジトリの公開範囲（public／private／internal）、SECURITY.md | <https://docs.github.com/en/repositories/creating-and-managing-repositories/about-repositories> |
| HTTPS／SSH の URL、トークンか鍵での認証、パスワード認証の廃止 | <https://docs.github.com/en/get-started/git-basics/about-remote-repositories> |
| GitHub flow の6つの手順と原則 | <https://docs.github.com/en/get-started/using-github/github-flow> |
| Issue を閉じるキーワードの一覧・書式・既定ブランチ宛の条件・コミットメッセージの場合 | <https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/linking-a-pull-request-to-an-issue> |
| PR のタブ、draft PR、共有リポジトリ型と fork 型、PR とブランチ比較で merge base が違いうる | <https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/proposing-changes-to-your-work-with-pull-requests/about-pull-requests> |
| `git fetch origin pull/ID/head:BRANCH_NAME`、`refs/pull/` は読み取り専用 | <https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/reviewing-changes-in-pull-requests/checking-out-pull-requests-locally> |
| 既定の fetch の refspec は `refs/heads/*` だけで `refs/pull` は写らない／refspec で PR の ref を取れる（ローカルでの模擬） | 実行：`pullref` ブロック。8 章 |
| レビューの3種類（Comment・Approve・Request changes）、承認の必須化は保護の設定 | <https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/reviewing-changes-in-pull-requests/about-pull-request-reviews> |
| CODEOWNERS の場所・書き方・最後に一致した行が優先・base ブランチのファイル・write 権限・保護との関係 | <https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners> |
| 3つのマージ方法の定義（merge commit は `--no-ff`、squash は1コミット、rebase は新しい SHA・コミッター更新・空のコミットは落とす）、間接的なマージ、squash は短命なブランチ向き | <https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/incorporating-changes-from-a-pull-request/about-pull-request-merges> |
| 3つの方法に相当する Git 操作の結果（親の数・ハッシュ・`--no-merged`）、squash 後のブランチ再利用の重複 | 実行：`methods`・`aftersquash` ブロック（ローカルでの再現。GitHub 上では未実行） |
| ブランチ保護の項目、force push と削除は既定で禁止、管理者は既定で制限を受けない、保護ルールは同時に1つ、ルールセット | <https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches> |
| fork の定義、upstream、ネットワークでデータを共有、公開範囲、PR のブランチへの push の許可 | <https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/working-with-forks/about-forks> |
| `upstream` リモートを足して `fetch`→`merge --ff-only`→`push` で fork を同期する（Git の手順） | 実行：`fork` ブロック（ローカルのベアリポジトリ）。8 章 |
| GPG・SSH・S/MIME の署名の検証、Verified／Unverified、公開鍵の追加、vigilant mode | <https://docs.github.com/en/authentication/managing-commit-signature-verification/about-commit-signature-verification> |
