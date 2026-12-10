---
title: 大きめの運用（worktree・submodule・フック・署名・gc・部分クローン）
order: 9
field: 大きめの運用
desc: 複数の作業ツリー（worktree）、サブモジュール（gitlink と protocol.file.allow）、フックと core.hooksPath、SSH 署名、オブジェクトの pack 化と gc、shallow／partial clone／sparse-checkout
---

# 大きめの運用（worktree・submodule・フック・署名・gc・部分クローン）

この章が終わると、次のことができる。

- **1つのリポジトリに複数の作業ツリー**を持ち、ブランチの切り替えなしで並行作業できる。
- サブモジュールが **«別リポジトリの特定のコミットを指すポインタ»** であることを前提に、追加・取得・更新ができる。
- フックで **コミット前後に検査**を挟み、共有の仕方（`core.hooksPath`）を説明できる。
- コミットとタグに署名し、検証できる。
- 大きなリポジトリを **浅く・部分的に** 取得する方法と、`gc` の働きを説明できる。

教材全体での比重は **10%**（教材独自の配分）。実機は git 2.53.0。署名は **SSH 鍵**（使い捨ての鍵をその場で作った）で実行した。GPG 署名は実行していない（本文で〔補足〕）。

---

## 1. git worktree：作業ツリーを複数持つ

**1つの `.git`（オブジェクトとブランチ）を共有したまま、別のディレクトリにもう1つの作業ツリーを作る**。`clone` し直すより軽く（オブジェクトを共有）、`stash` や切り替えをせずに «急ぎの修正» ができる。

```
$ git init -q -b main wt && cd wt
$ echo 1 > a.txt; git add a.txt; git commit -qm 'a1'; git branch hotfix
$ git worktree add ../wt-hotfix hotfix
Preparing worktree (checking out 'hotfix')
HEAD is now at bcfeee8 a1
$ git worktree list
/tmp/demo/c09/wt        bcfeee8 [main]
/tmp/demo/c09/wt-hotfix bcfeee8 [hotfix]
$ cat ../wt-hotfix/.git
gitdir: /tmp/demo/c09/wt/.git/worktrees/wt-hotfix
$ ls .git/worktrees
wt-hotfix
$ git switch hotfix
fatal: 'hotfix' is already used by worktree at '/tmp/demo/c09/wt-hotfix'
(終了コード 128)
$ git worktree add -b feature ../wt-feature; git worktree list
Preparing worktree (new branch 'feature')
HEAD is now at bcfeee8 a1
/tmp/demo/c09/wt         bcfeee8 [main]
/tmp/demo/c09/wt-feature bcfeee8 [feature]
/tmp/demo/c09/wt-hotfix  bcfeee8 [hotfix]
$ cd ../wt-hotfix && echo fix > h.txt && git add h.txt && git commit -qm 'hotfix の修正' && cd ../wt && git log --oneline --all --decorate
d0877ba (hotfix) hotfix の修正
bcfeee8 (HEAD -> main, feature) a1
$ git worktree remove ../wt-hotfix
(終了コード 0)
$ echo memo > ../wt-feature/memo.txt
$ git worktree remove ../wt-feature
fatal: '../wt-feature' contains modified or untracked files, use --force to delete it
(終了コード 128)
$ git worktree remove --force ../wt-feature; git worktree list; ls .git/worktrees 2>&1 | wc -l
/tmp/demo/c09/wt bcfeee8 [main]
1
$ rm -rf ../wt-hotfix; git worktree list; git worktree prune; git worktree list
/tmp/demo/c09/wt bcfeee8 [main]
/tmp/demo/c09/wt bcfeee8 [main]
```

- `git worktree add ../wt-hotfix hotfix` で、**別のディレクトリ**にブランチ `hotfix` をチェックアウトした。`git worktree list` で一覧。
- 追加した側の `.git` は **ディレクトリではなくファイル**（`gitdir: …/.git/worktrees/wt-hotfix`）。本体側の `.git/worktrees/` に、その作業ツリーの管理情報（HEAD や index など）がある。**ブランチ・タグ・オブジェクトは共有**。
- **既定では、同じブランチを2つの作業ツリーで同時に開けない**（`fatal: 'hotfix' is already used by worktree at …`。`git worktree add -f` で押し切ることはできるが、同じブランチを2か所で進める危険を自分で引き受けることになる。実行で確かめた）。同じブランチを2か所で進めて食い違うのを防ぐため。`git worktree add -b 新ブランチ パス` で作りながら新しいブランチを切れる。
- 別の作業ツリーでコミットした `hotfix` は、**本体側の `git log --all` にも出る**（同じリポジトリ）。
- `git worktree remove パス` で削除。**未追跡のファイルや変更がある作業ツリーは拒否され、`--force` が要る**。削除後は `.git/worktrees/` の管理情報も消える。
- ディレクトリを `rm -rf` で消しただけだと、`git worktree list` に **残骸として残る**。**`git worktree prune`** で掃除する（最後の2行：prune のあと消えた）。

---

## 2. サブモジュール：別のリポジトリを指す

サブモジュールは、**外側のリポジトリが «別のリポジトリのこのコミット» という1つの記録（gitlink）を持つ**仕組み。中身はコピーされない。

```
$ git init -q -b main lib && cd lib && echo 'v1' > lib.txt && git add lib.txt && git commit -qm 'lib v1'
$ git init -q -b main app && cd app && echo app > app.txt && git add app.txt && git commit -qm 'app'
$ git submodule add ../lib libs/lib
Cloning into '/tmp/demo/c09/app/libs/lib'...
fatal: transport 'file' not allowed
fatal: clone of '/tmp/demo/c09/lib' into submodule path '/tmp/demo/c09/app/libs/lib' failed
(終了コード 128)
$ git -c protocol.file.allow=always submodule add ../lib libs/lib
Cloning into '/tmp/demo/c09/app/libs/lib'...
done.
$ git status --short; cat .gitmodules; git ls-files --stage libs/lib
A  .gitmodules
A  libs/lib
[submodule "libs/lib"]
	path = libs/lib
	url = ../lib
160000 7edbd1e6c99b806fdc447516864978bb7f02c683 0	libs/lib
$ git commit -qm 'lib をサブモジュールとして追加'; git ls-tree HEAD
100644 blob 0e9360a1e89c06ab57958bf2db72fc347f944f39	.gitmodules
100644 blob b80f0bd60822d4fa4893de455958ef32f6c521bf	app.txt
040000 tree 79de7bc461754f2a205fd22a0e65b68c80273e49	libs
$ git submodule status
 7edbd1e6c99b806fdc447516864978bb7f02c683 libs/lib (heads/main)
$ git clone -q app app-plain; ls app-plain/libs/lib | wc -l
0
$ cd app-plain && git submodule status && git -c protocol.file.allow=always submodule update --init && ls libs/lib; git submodule status
-7edbd1e6c99b806fdc447516864978bb7f02c683 libs/lib
Submodule 'libs/lib' (/tmp/demo/c09/lib) registered for path 'libs/lib'
Cloning into '/tmp/demo/c09/app-plain/libs/lib'...
done.
Submodule path 'libs/lib': checked out '7edbd1e6c99b806fdc447516864978bb7f02c683'
lib.txt
 7edbd1e6c99b806fdc447516864978bb7f02c683 libs/lib (heads/main)
$ git -c protocol.file.allow=always clone -q --recurse-submodules app app-rec; ls app-rec/libs/lib
lib.txt
```

読み取れること。

- **〔設定〕ローカルのパスを URL にしたサブモジュールの追加は、既定では拒否される**（`fatal: transport 'file' not allowed`）。`protocol.file.allow` の既定が **`user`**（`man git-config`：file は «known-safe» ではなく既定が `user`）で、サブモジュールの再帰的な取得のように «ユーザーが直接指示していない» 取得では file が使えないため。例では `-c protocol.file.allow=always` を **その1回だけ**付けた。**通常の運用（https や ssh の URL）では関係しない**が、ローカルでの検証でよく当たる。
- `git submodule add URL パス` は、**clone して、`.gitmodules` を作り、パスを index に登録**する。`.gitmodules` は **パスと URL の対応**（コミットして共有する）。
- index とツリーでの種類は **`160000`（gitlink）**。`git ls-tree HEAD` では `libs` の tree の中に入っている。**値はサブモジュールの «コミットのハッシュ»**（1 章のモード表）。
- `git submodule status` の行頭の記号：**空白＝記録と一致、`-`＝未初期化（取得していない）、`+`＝記録と違うコミットをチェックアウト中**。
- **普通の `clone` ではサブモジュールの中身は空**（`ls | wc -l` が 0）。`git submodule update --init` で取得する。**`git clone --recurse-submodules`** なら最初から取得する。

### 2-1. サブモジュールを更新する

```
$ echo v2 > lib.txt; git commit -qam 'lib v2'
$ git -c protocol.file.allow=always submodule update --remote libs/lib 2>&1 | tail -1; git submodule status
Submodule path 'libs/lib': checked out '53b3a31d583e2cc73be2292eb9691724843f90fa'
+53b3a31d583e2cc73be2292eb9691724843f90fa libs/lib (remotes/origin/HEAD)
$ git status --short; git diff
 M libs/lib
diff --git a/libs/lib b/libs/lib
index 7edbd1e..53b3a31 160000
--- a/libs/lib
+++ b/libs/lib
@@ -1 +1 @@
-Subproject commit 7edbd1e6c99b806fdc447516864978bb7f02c683
+Subproject commit 53b3a31d583e2cc73be2292eb9691724843f90fa
$ git add libs/lib; git commit -qm 'lib を v2 に更新'; git show --stat --format=%s HEAD | tail -3

 libs/lib | 2 +-
 1 file changed, 1 insertion(+), 1 deletion(-)
$ git pull -q; git submodule status
+7edbd1e6c99b806fdc447516864978bb7f02c683 libs/lib (heads/main)
$ git -c protocol.file.allow=always submodule update; git submodule status; cat libs/lib/lib.txt
Submodule path 'libs/lib': checked out '53b3a31d583e2cc73be2292eb9691724843f90fa'
 53b3a31d583e2cc73be2292eb9691724843f90fa libs/lib (remotes/origin/HEAD)
v2
```

- ライブラリ側が進んだら、**サブモジュールの中でそのコミットを取得して**（`git submodule update --remote`）、**外側で `git add libs/lib` して «指す先を新しいコミットに変える» コミット**を作る。`git diff` は **`Subproject commit 古い…` → `新しい…`**（外側のリポジトリが持つのはハッシュだけ）。
- **外側の変更を `pull` しただけでは、サブモジュールの作業ツリーは追従しない**（`+7edbd1e…` と、記録と違うコミットのまま）。**`git submodule update`** で記録されたコミットに合わせる。**この手順を忘れて、サブモジュールの «古い版» のままビルドする**事故が多い。
- 〔補足〕`git pull --recurse-submodules` や設定 `submodule.recurse` で自動化できる。未実行。

---

## 3. フック：コミットなどに検査を挟む

**フックは `.git/hooks/` にある実行ファイル**。ファイル名がタイミングで決まる。**コミット前などの «検査» のフックは、終了コードが 0 以外なら、そのコマンドを中止する**（実行で確かめた：`post-commit` のように **操作のあとに呼ばれるフックは、`exit 1` でもコミットは成功し、`git commit` の終了コードは 0 のまま**）。**実行権限が無いフックは無視される**（`hint: The '.git/hooks/pre-commit' hook was ignored because it's not set as executable.`）。

| フック | タイミング | 使い方の例 |
| --- | --- | --- |
| `pre-commit` | **コミット前**（`-m` の前） | Lint・禁止ファイルの検査 |
| `commit-msg` | メッセージ入力後（メッセージのファイル名を引数に取る） | メッセージの形式の検査 |
| `pre-push` | push の前 | テストの実行 |
| `post-merge` など | 操作のあと | 依存の再取得の通知 |

```
$ git init -q -b main hk && cd hk
$ ls .git/hooks | head -4; ls .git/hooks | wc -l
applypatch-msg.sample
commit-msg.sample
fsmonitor-watchman.sample
post-update.sample
14
$ echo s > secret.txt; git add secret.txt
$ git commit -m 'feat: secret'
pre-commit: secret* はコミットできません
(終了コード 1)
$ git rm -q --cached secret.txt; echo ok > a.txt; git add a.txt
$ git commit -m '何かを直した'
commit-msg: 'type: 件名' の形式にしてください
(終了コード 1)
$ git commit -m 'fix: 何かを直した'
[main (root-commit) c2bcfeb] fix: 何かを直した
 1 file changed, 1 insertion(+)
 create mode 100644 a.txt
(終了コード 0)
$ git log --oneline
c2bcfeb fix: 何かを直した
$ echo s > secret.txt; git add secret.txt; git commit --no-verify -qm '形式なし'; git log --oneline | head -1
b117aa1 形式なし
$ git clone -q hk hk-clone; ls hk-clone/.git/hooks | grep -vc sample
0
$ git rm -q --cached secret.txt; mkdir .githooks; mv .git/hooks/pre-commit .githooks/; rm .git/hooks/commit-msg; git config core.hooksPath .githooks; git config core.hooksPath
.githooks
$ echo s2 > secret2.txt; git add secret2.txt
$ git commit -m 'fix: secret2'
pre-commit: secret* はコミットできません
(終了コード 1)
```

- `git init` 直後の `.git/hooks/` には **`*.sample`**（14個。拡張子 `.sample` を外して実行権限を付けると有効）しか無い。
- 例の `pre-commit` は、`secret` で始まるファイルがステージされていると **`exit 1` で中止**した。`commit-msg` は `type: 件名` の形でないと中止した。
- **`git commit --no-verify`（`-n`）で `pre-commit` と `commit-msg` を飛ばせる**（上は `形式なし` が通った）。**フックは強制ではなく «手元の安全装置»**。**サーバー側でも検査する必要がある**（CI。11 章）。
- **フックは clone されない**：`.git/hooks` の中身はバージョン管理の外にあるため、**クローンの `.git/hooks` には sample しかない**（`grep -vc sample` が 0）。
- 共有するには **`core.hooksPath`** で、リポジトリ内のディレクトリ（`.githooks` など）を指す。そのディレクトリはコミットして配れるが、**各自が `git config core.hooksPath .githooks` を実行する必要がある**（設定が clone されないため）。上の例で `.git/hooks/pre-commit` を消しても `.githooks` の方が使われて中止された。

---

## 4. 署名：誰が作ったかを検証できるようにする

**コミットやタグに電子署名を付ける**と、作者の名乗りが «その鍵の持ち主» と結び付く。方式は GPG・SSH・X.509。**SSH 鍵での署名**を、使い捨ての鍵で実行した。

```
$ ssh-keygen -q -t ed25519 -N '' -C signer -f signkey; ls signkey*
signkey
signkey.pub
$ git init -q -b main sg && cd sg
# 設定（鍵のパスは絶対パス。下の出力は /tmp/demo に置き換え済み）
$ git config --get-regexp '^(gpg|user.signingkey)'
gpg.format ssh
user.signingkey /tmp/demo/c09/signkey.pub
gpg.ssh.allowedsignersfile /tmp/demo/c09/allowed_signers
$ echo 1 > a.txt; git add a.txt; git commit -q -S -m '署名つき'; git log -1 --format='%G? %GS'
G user@example.com
$ git log -1 --show-signature | head -4
commit 22d7955c6e846a1542a7b6a772269e7d9bf1f536
Good "git" signature for user@example.com with ED25519 key SHA256:IEpLpohLHntiBOohMTL2P0Q+f2eC8iGlAjrGRvMyXiY
Author: user <user@example.com>
Date:   Sat Jan 3 19:00:00 2026 +0000
$ git verify-commit HEAD
Good "git" signature for user@example.com with ED25519 key SHA256:IEpLpohLHntiBOohMTL2P0Q+f2eC8iGlAjrGRvMyXiY
$ git cat-file -p HEAD | sed -n '1,8p' | cut -c1-60
tree 02bdfa7bef60afbeb20ae09bb3145e2a4b1cb977
author user <user@example.com> 1767466800 +0000
committer user <user@example.com> 1767466800 +0000
gpgsig -----BEGIN SSH SIGNATURE-----
 U1NIU0lHAAAAAQAAADMAAAALc3NoLWVkMjU1MTkAAAAgbJfZivKTE19JdLs
 tTlnmmS3X++rG0rSwAAAADZ2l0AAAAAAAAAAZzaGE1MTIAAABTAAAAC3Nza
 AAAAQDjV9KD0/+5k83o3HsPlMnyfl16Tadt8XpLAf7J6a3nB5CImXZcqnCY
 lsZ8G8treSxy9dFllQigE=
$ git tag -s v1 -m '署名つきタグ'; git tag -v v1 2>&1 | head -3
Good "git" signature for user@example.com with ED25519 key SHA256:IEpLpohLHntiBOohMTL2P0Q+f2eC8iGlAjrGRvMyXiY
object 22d7955c6e846a1542a7b6a772269e7d9bf1f536
type commit
$ git config commit.gpgsign true; echo 2 > a.txt; git commit -qam '自動で署名'; git log -2 --format='%h %G? %s'
e7fb4f6 G 自動で署名
22d7955 G 署名つき
$ git commit -q --no-gpg-sign --allow-empty -m '署名なし'; git log -1 --format='%G? %s'
N 署名なし
```

- 設定：`gpg.format=ssh`、`user.signingkey=公開鍵のパス`、**検証用に `gpg.ssh.allowedSignersFile`**（「メールアドレス 公開鍵」の一覧）。
- `git commit -S` で署名。`git log --format='%G? %GS'` の **`G`＝正しい署名**、`N`＝署名なし。`--show-signature` と `git verify-commit` で検証メッセージ。
- 署名はコミットオブジェクトの **`gpgsig` ヘッダ**に入る（1 章：コミットの中身）。
- `git tag -s` は **署名つきの注釈付きタグ**。`git tag -v` で検証。
- **`commit.gpgsign=true`** で全コミットが自動で署名される。`--no-gpg-sign` で1回だけ外せる。
- **検証には許可リスト（`allowedSignersFile`）が必要**。実行で確かめた：設定が無いと `git verify-commit` は `error: gpg.ssh.allowedSignersFile needs to be configured and exist for ssh signature verification` で失敗し、`%G?` は `N`（署名が付いていても «署名なし» と同じ表示）になった。
- GPG 署名も同じコマンド（`gpg.format` の既定は openpgp）で、鍵の準備だけが違う〔補足：GPG は未実行〕。
- 署名は **「その鍵で署名された」ことだけ**を示す。**GitHub 上での «Verified» 表示の条件は 10 章**。

---

## 5. オブジェクトの pack 化と gc

Git は最初、**1つのオブジェクトにつき1ファイル**（ゆるいオブジェクト＝loose）で保存する（1 章）。数が増えると効率が悪いので、**pack ファイル**にまとめる（複数のオブジェクトを差分圧縮して1つのファイルに入れる）。

```
$ git init -q -b main gc && cd gc
$ seq 30 | xargs -I{} sh -c 'echo {} >> f.txt; git add f.txt; git commit -qm c{}'
$ git count-objects -v
count: 90
size: 360
in-pack: 0
packs: 0
size-pack: 0
prune-packable: 0
garbage: 0
size-garbage: 0
$ git gc -q; git count-objects -v
count: 0
size: 0
in-pack: 90
packs: 1
size-pack: 9
prune-packable: 0
garbage: 0
size-garbage: 0
$ ls .git/objects/pack; cat .git/packed-refs 2>/dev/null | wc -l; find .git/objects -type f | grep -vc 'pack\|info'
pack-523f6d37eb4349dbe49e638126d984d183ad2815.idx
pack-523f6d37eb4349dbe49e638126d984d183ad2815.pack
pack-523f6d37eb4349dbe49e638126d984d183ad2815.rev
2
0
$ git config gc.auto; git config --get gc.auto; echo "(終了コード $?)"
(終了コード 1)
$ git fsck; echo "(終了コード $?)"
(終了コード 0)
```

- 30コミットで **loose が 90個**（コミット30・tree30・blob30）。`git gc` のあと **`in-pack: 90`・`packs: 1`・`count: 0`**（loose が pack に移った）。`.git/objects/pack` に `.pack`（本体）と `.idx`（索引）。
- `gc` は **参照も `packed-refs` にまとめる**（1 章）。
- `gc.auto` の既定は **6700**（loose の数）（`man git-config`）。**手動で `gc` しなくても、コミットなどのコマンドの途中で閾値を超えたら自動で走る**（`gc --auto`）。
- **`git gc` が消すのは «どこからも到達できず、古い» オブジェクト**（既定 2 週間より古いもの。7 章の `fsck`）。**通常のブランチやタグから辿れるものは残る**。
- `git fsck` は **オブジェクトの整合性の検査**（`exit 0` で問題なし）。
- 〔補足〕`git maintenance`（定期的な gc・commit-graph の更新など）は未実行（設定を書き換えるため、使い捨ての環境でも行わなかった）。

---

## 6. 取得する量を減らす：shallow・partial・sparse

| 手段 | 減らすもの | 例 |
| --- | --- | --- |
| **shallow clone** | **履歴の深さ** | `git clone --depth 1 URL` |
| **partial clone** | **ファイル（blob）の中身**を必要になるまで取らない | `git clone --filter=blob:none URL` |
| **sparse-checkout** | **作業ツリーに出すディレクトリ** | `git sparse-checkout set ディレクトリ` |

```
$ git init -q -b main srv && cd srv
$ seq 3 | xargs -I{} sh -c 'head -c 20000 /dev/urandom | base64 > big.txt; git add .; git commit -qm c{}'; git log --oneline | wc -l
3
$ git config uploadpack.allowFilter true
$ git clone --depth 1 srv sh-local 2>&1 | head -2
Cloning into 'sh-local'...
warning: --depth is ignored in local clones; use file:// instead.
$ git clone -q --depth 1 file://$PWD/srv shallow; git -C shallow log --oneline; git -C shallow rev-parse --is-shallow-repository; cat shallow/.git/shallow | wc -l
f35d7b4 c3
true
1
$ git -C shallow fetch -q --unshallow; git -C shallow log --oneline | wc -l; git -C shallow rev-parse --is-shallow-repository
3
false
$ git clone -q --filter=blob:none file://$PWD/srv partial; git -C partial config remote.origin.promisor; git -C partial config remote.origin.partialclonefilter
true
blob:none
$ git -C partial rev-list --objects --all --missing=print | grep -c '^?'
2
$ git -C partial cat-file -p HEAD~2:big.txt | wc -c; git -C partial rev-list --objects --all --missing=print | grep -c '^?'
27019
1
```

- **shallow**：`--depth 1` で **最新の1コミットだけ**（`log` が1行、`rev-parse --is-shallow-repository` が `true`）。**ローカルのパスから clone すると `--depth is ignored in local clones; use file:// instead.`** と警告されて無視される。**`file://` の形の URL なら効く**。`git fetch --unshallow` で全履歴を取れる（`3` コミット・`false` に戻った）。**浅いリポジトリは履歴を辿る操作（merge-base・blame・bisect）が制限される**〔補足：未実行〕。
- **partial**：`--filter=blob:none` は **過去のファイルの中身を取らず、必要になったとき取得する**。`remote.origin.promisor=true` が «足りないオブジェクトは後で取れる» の印。**サーバーが許可している必要がある**（例では `uploadpack.allowFilter` を有効にした。ホスティングサービスの対応は〔補足：未確認〕）。取得直後の `--missing=print` の `?` が2つ（**過去の2つの版の blob がまだ無い**）、`HEAD~2:big.txt` を読むと **自動で取得されて `?` が1つに減った**。
- **sparse-checkout**：

```
$ git init -q -b main mono && cd mono
$ mkdir -p a b c; echo 1 > a/x.txt; echo 2 > b/y.txt; echo 3 > c/z.txt; echo r > root.txt; git add .; git commit -qm 'mono'
$ git sparse-checkout set a; ls; git sparse-checkout list
a
root.txt
a
$ git status --short; git ls-files | wc -l
4
$ git sparse-checkout add b; ls
a
b
root.txt
$ git sparse-checkout disable; ls
a
b
c
root.txt
```

- `sparse-checkout set a` で、**作業ツリーに出るのは `a/` とルート直下のファイル**（`b/`・`c/` は出ない）。**index には全ファイルがあるまま**（`git ls-files` は4件）。`add` で足し、`disable` で戻す。**巨大なモノレポで、自分が触る部分だけ展開する**ための機能。
- partial と sparse は **組み合わせられる**（必要な部分だけ取得・展開）〔補足：組み合わせは未実行〕。

---

## 7. 判断の型

| 状況 | どうする |
| --- | --- |
| 作業中に急ぎの修正が入った（stash したくない） | `git worktree add ../hotfix ブランチ` |
| 同じブランチを2か所で開こうとした | 不可。別ブランチにするか、片方を閉じる |
| 作業ツリーのフォルダを消してしまった | `git worktree prune` |
| サブモジュールの中身が空 | `git submodule update --init`（または `clone --recurse-submodules`） |
| サブモジュールを新しい版に進めた | 外側で `git add パス` してコミット |
| ローカルのサブモジュールで `transport 'file' not allowed` | 検証用に `-c protocol.file.allow=always`（本番の URL なら不要） |
| コミット前に自動検査したい | `pre-commit` フック（`core.hooksPath` で共有） |
| フックを飛ばして急ぎコミット | `git commit --no-verify`（サーバー側の検査は残す） |
| コミットの作者を検証可能にしたい | `gpg.format`・`user.signingkey`・`commit.gpgsign`、検証は `verify-commit` |
| CI で最新だけが欲しい | `git clone --depth 1`（ローカルは `file://`） |
| 巨大な履歴を軽く取りたい | `--filter=blob:none` |
| モノレポの一部だけ展開したい | `git sparse-checkout set ディレクトリ` |
| リポジトリが重い | `git gc`、`git count-objects -v` |

## 8. 落としやすい点

1. **同じブランチは複数の worktree で同時に開けない**。
2. **worktree のフォルダを手で消すと残骸が残る**。`worktree prune`。
3. **サブモジュールは «コミットへのポインタ»**。外側が進んでも中身は自動では追従しない（`submodule update`）。
4. **普通の clone ではサブモジュールが空**。
5. **フックは clone されない**。共有には `core.hooksPath` と、各自の設定が要る。
6. **フックは `--no-verify` で飛ばせる**。強制力が要るなら CI／サーバー側で。
7. **署名の検証には鍵の許可リストが要る**（SSH）。署名が付いている＝信頼できる、ではない。
8. **`--depth` はローカルのパスでは無視される**（`file://` を使う）。
9. **gc は «到達できて新しい» ものは消さない**。消えるのは到達不能で古いオブジェクト。
10. **partial clone はサーバーの対応が要る**。

---

## 事実 → 根拠（URL か実行）

| 事実 | 根拠 |
| --- | --- |
| `git worktree add／list／remove／prune`、同じブランチは2つの worktree で開けない、リンクは `.git` ファイル | <https://git-scm.com/docs/git-worktree>・実行：`worktree` ブロック |
| 未追跡ファイルのある worktree の `remove` は拒否され `--force` が要る | 実行：`worktree` ブロック。<https://git-scm.com/docs/git-worktree> |
| サブモジュールは gitlink（モード 160000）を持ち、`.gitmodules` にパスと URL | <https://git-scm.com/docs/git-submodule>・<https://git-scm.com/docs/gitsubmodules>・実行：`submodule` ブロック |
| `protocol.file.allow` の既定は `user`、ローカルパスのサブモジュール追加は既定で拒否される | `man git-config`（protocol.allow）・実行：`submodule` ブロック |
| `submodule status` の `-`／`+` の意味、`clone --recurse-submodules`、`submodule update --init`／`--remote` | <https://git-scm.com/docs/git-submodule>・実行：`submodule`／`submodule2` ブロック |
| フックは `.git/hooks`、`--no-verify` で `pre-commit`／`commit-msg` を飛ばせる | <https://git-scm.com/docs/githooks>・<https://git-scm.com/docs/git-commit>・実行：`hooks` ブロック |
| フックは clone されず、`core.hooksPath` で場所を変えられる | <https://git-scm.com/docs/githooks>・<https://git-scm.com/docs/git-config>・実行：`hooks` ブロック |
| SSH 署名（`gpg.format=ssh`・`user.signingkey`・`allowedSignersFile`）、`-S`／`tag -s`／`verify-commit`／`%G?` | <https://git-scm.com/docs/git-commit>・<https://git-scm.com/docs/git-config>・実行：`sign` ブロック |
| 署名は `gpgsig` ヘッダ、`commit.gpgsign`、`--no-gpg-sign` | 実行：`sign` ブロック。<https://git-scm.com/docs/git-config> |
| gc で loose オブジェクトが pack にまとまる、`gc.auto` の既定は 6700 | <https://git-scm.com/docs/git-gc>・`man git-config`・実行：`gc` ブロック |
| `gc` は到達不能で古い（既定 2 週間）オブジェクトを消す | <https://git-scm.com/docs/git-gc>（`--prune`）。7 章の実行 |
| `--depth` はローカルパスでは無視される、`file://` で有効、`--unshallow` | <https://git-scm.com/docs/git-clone>・<https://git-scm.com/docs/git-fetch>・実行：`partial` ブロック |
| `--filter=blob:none` は blob を必要時に取得（promisor）、サーバー側の許可が要る | <https://git-scm.com/docs/git-clone>・<https://git-scm.com/docs/partial-clone>・実行：`partial` ブロック |
| `sparse-checkout set／add／disable`、index は全件のまま | <https://git-scm.com/docs/git-sparse-checkout>・実行：`sparse` ブロック |
