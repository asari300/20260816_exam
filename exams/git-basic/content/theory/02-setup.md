---
title: 設定とリポジトリの開始（git config・init・clone・.gitignore・.gitattributes）
order: 2
field: 設定とリポジトリの開始
desc: 設定の階層と優先順位、user.name／user.email、エイリアス、includeIf、init と clone、.gitignore の書き方と追跡済みファイルの落とし穴、.gitattributes と改行コード
---

# 設定とリポジトリの開始（git config・init・clone・.gitignore・.gitattributes）

この章が終わると、次のことができる。

- 設定が **どのファイルのどの階層から効いているか** を `--show-origin` で確かめ、優先順位を説明できる。
- 名前とメールアドレスの設定、エイリアス、ディレクトリごとに設定を切り替える `includeIf` を使える。
- リポジトリを `init`／`clone` で始め、**無視したいファイル** と **改行コードやバイナリの扱い** を `.gitignore`・`.gitattributes` で指定できる。
- «`.gitignore` に書いたのに無視されない» 理由を説明できる。

教材全体での比重は **7%**（教材独自の配分）。実機は git 2.53.0、例は使い捨ての環境（`HOME` を専用ディレクトリにして、実際の設定には触れていない）。

---

## 1. 設定の階層と優先順位

設定は `キー = 値` のファイルで、**範囲（スコープ）が4つ**ある。**後から読む方が前を上書きする**（`man git-config` の FILES）。

| スコープ | ファイル | `git config` のオプション | 用途 |
| --- | --- | --- | --- |
| system | インストール先の `etc/gitconfig` | `--system` | マシン全体 |
| global | `~/.gitconfig`（と、あれば `XDG_CONFIG_HOME/git/config`） | `--global` | そのユーザー全体 |
| local | `.git/config` | `--local`（**書き込みの既定**） | そのリポジトリだけ |
| worktree | `.git/config.worktree` | `--worktree` | `extensions.worktreeConfig` を有効にしたときだけ |
| command | `git -c キー=値`、環境変数 | | その1回のコマンドだけ |

優先は **system → global → local → worktree → command の順に強くなる**。`git config キー 値` は **何も付けなければ local に書く**。

```
$ git config --global user.name 'global-user'
$ git config --global user.email 'global@example.com'
$ git init -q repo && cd repo
$ git config user.name
global-user
$ git config --local user.name 'repo-user'
$ git config user.name
repo-user
$ git config --show-scope --show-origin --get-all user.name
global	file:/home/user/.gitconfig	global-user
local	file:.git/config	repo-user
$ git config --list --show-origin | grep 'user\.'
file:/home/user/.gitconfig	user.name=global-user
file:/home/user/.gitconfig	user.email=global@example.com
file:.git/config	user.name=repo-user
$ git config --global --unset user.email; git config user.email; echo "(終了コード $?)"
(終了コード 1)
```

- `git config user.name` は **値を1つ返す**（最後に読んだ local の値）。
- `--show-scope --show-origin --get-all` で、**どのスコープのどのファイルが何を持っているか** が分かる。«設定したのに効かない» ときの調べ方の第一歩。
- `--unset` のあと `git config user.email` は何も出さず **終了コード 1**（値が無い）。スクリプトで «設定があるか» を調べるときに使える。
- キーの大文字小文字：セクション名と変数名は区別されない（`--list` は小文字で出す。`init.defaultbranch`）。

設定ファイルの実体は **ただのテキスト**。直接編集してもよい。

```
$ cat ~/.gitconfig
[init]
	defaultBranch = main
[user]
	name = global-user
$ cat .git/config
[core]
	repositoryformatversion = 0
	filemode = true
	bare = false
	logallrefupdates = true
[user]
	name = repo-user
```

- global の書式は `[セクション]` の下に `キー = 値`。ローカルの `.git/config` には、`init` が書いた `[core]` の項目（`repositoryformatversion` など）も入っている。**`.git/config` はコミットされず、clone でも運ばれない**（リポジトリごとに手元だけの設定）。

### 1-1. 名前とメールアドレス

コミットには作者の名前とメールアドレスが入る（1 章）。**未設定だと `commit` が失敗する**。

```
$ git init -q r2 && cd r2
$ echo a > a.txt; git add a.txt
$ env -u GIT_AUTHOR_NAME -u GIT_AUTHOR_EMAIL -u GIT_COMMITTER_NAME -u GIT_COMMITTER_EMAIL git commit -m first
Author identity unknown

*** Please tell me who you are.

Run

  git config --global user.email "you@example.com"
  git config --global user.name "Your Name"

to set your account's default identity.
Omit --global to set the identity only in this repository.

fatal: no email was given and auto-detection is disabled
(終了コード 128)
```

- 上は `user.useConfigOnly=true`（名前とメールアドレスを **推測させず、設定からだけ取る** 設定）にして、環境変数での指定も外した例。この実行環境では、設定が無い状態でこの設定を付けなくても同じエラーになった。ただし Git は未設定のときにユーザー名やホスト名からの推測を試みるので、推測できる環境ではその名前でコミットされうる〔補足：推測が成功する環境の挙動はここでは確かめていない〕。**推測に頼らず明示するのが安全**。
- この教材では `GIT_AUTHOR_*` などの環境変数で固定しているが、**環境変数で与えた名前は設定ファイルより優先される**。

### 1-2. 設定コマンドの書き方（版で変わった点）

```
$ git config set --global alias.st 'status --short'
$ git config get alias.st
status --short
$ git config get --all alias.st
status --short
$ git init -q r3 && cd r3
$ echo a > a.txt; git st
?? a.txt
$ git config --global alias.lg 'log --oneline'; cat ~/.gitconfig
[init]
	defaultBranch = main
[alias]
	st = status --short
	lg = log --oneline
```

- **〔版〕2.46 で `git config` にサブコマンド（`set`・`get`・`unset`・`list`・`edit` など）が入り**、`git config キー 値` や `--get` の旧来の形は «非推奨» とされた（リリースノート 2.46.0 の記述）。旧い形は **今も動き、古い版ではこちらしか使えない**。資料や記事では旧い形が多い。
- **エイリアス**（`alias.名前`）は `git 名前` で呼べる。先頭に `!` を付けるとシェルコマンドになる（実行で確かめた：`git config --global alias.hi '!echo hi'` のあと `git hi` が `hi` と出力した）。

### 1-3. ディレクトリごとに設定を切り替える（includeIf）

仕事用と個人用でメールアドレスを分けたいときは、**`includeIf "gitdir:…"`** で、指定したディレクトリ配下のリポジトリにだけ別のファイルを読み込ませる。

```
$ cat ~/.gitconfig
[init]
	defaultBranch = main
[user]
	email = personal@example.com
[includeIf "gitdir:/tmp/demo/c02d/work/"]
	path = /home/user/work.gitconfig
$ git config user.email
work@example.com
$ git config user.email
personal@example.com
```

- `gitdir:` の後ろの **末尾が `/` なら、そのディレクトリ配下すべてに一致**（`/work/` 以下の `proj` が一致した）。一致しない `other` は元の値のまま。
- 読み込みの位置が «`includeIf` の行の場所» で、**後ろに書いた設定が勝つ**ので、`includeIf` は元の設定より後に書く。〔補足：読み込み位置の詳細は `man git-config` の Includes の節による。実行では確かめていない〕
- **末尾の `/` が無い `gitdir:/…/proj` は、`proj` 配下のリポジトリに一致しなかった**（`git config user.email` が終了コード 1）。**`gitdir:` は大文字小文字を区別し**（`PROJ/` では一致しない）、**区別しない `gitdir/i:` なら一致した**（実行で確かめた）。

---

## 2. リポジトリを始める

| 方法 | コマンド | 結果 |
| --- | --- | --- |
| 新しく作る | `git init [ディレクトリ]` | `.git` を作る。**初期ブランチ名は `init.defaultBranch`**（未設定なら 2.53 でも `master`。1 章） |
| 名前を指定 | `git init -b 名前` | その名前のブランチで始める |
| サーバー用（作業ツリー無し） | `git init --bare` | `.git` の中身が直接ディレクトリに置かれる。**プッシュの受け口** |
| 他から複製 | `git clone URL [ディレクトリ]` | 履歴を丸ごと取得し、`origin` を登録し、既定ブランチをチェックアウト |
| 履歴だけ複製 | `git clone --bare` | 作業ツリー無しで複製（バックアップや受け口に使う） |

```
$ git init --bare -q -b trunk origin.git
$ git init -q -b trunk work1 && cd work1
$ echo a > a.txt; git add a.txt; git commit -qm 初回; git remote add origin ../origin.git; git push -q -u origin trunk
$ git clone origin.git copy1
Cloning into 'copy1'...
done.
$ git -C copy1 branch -a; git -C copy1 remote -v; ls -a copy1 | head -5
* trunk
  remotes/origin/HEAD -> origin/trunk
  remotes/origin/trunk
origin	/tmp/demo/c02g/origin.git (fetch)
origin	/tmp/demo/c02g/origin.git (push)
.
..
.git
a.txt
$ git clone --bare origin.git mirror.git; ls mirror.git | head -4; git -C mirror.git rev-parse --is-bare-repository
Cloning into bare repository 'mirror.git'...
done.
HEAD
config
description
hooks
true
```

- `clone` は **`origin` という名前のリモートを登録し、リモートの既定ブランチを手元のブランチとして作る**。`remotes/origin/HEAD -> origin/trunk` は «相手の既定ブランチはこれ» の印。
- ここでは受け口を `-b trunk` で作った。**ベアリポジトリの HEAD が指すブランチ（既定ブランチ）と、実際に push したブランチが違う**と、clone しても何もチェックアウトされず警告が出る（実行して確かめたが、この例では揃えた）。clone の詳細とリモートの扱いは 8 章。
- `--bare` の複製は `.git` の中身（`HEAD` `config` `objects` `refs` …）が **そのまま並ぶ**。`rev-parse --is-bare-repository` が `true`。

---

## 3. .gitignore：追跡しないファイルを決める

**ビルド成果物・ログ・秘密情報のファイルなど、Git に入れたくないもの** のパターンを書く。**まだ追跡されていないファイルにだけ効く**（これが最大の落とし穴）。

主な書き方。

| 書き方 | 意味 |
| --- | --- |
| `*.log` | パターン。ディレクトリを問わず、どの階層の `.log` にも一致 |
| `build/` | **末尾の `/` はディレクトリだけ** に一致 |
| `/todo.txt` | **先頭の `/` で、その `.gitignore` のあるディレクトリ直下だけ** |
| `docs/*.md` | 途中に `/` があると、そのファイルの場所を基準にした相対パス |
| `**/tmp` | **任意の深さにある `tmp` という名前のもの**（ファイルでもディレクトリでも一致。`**` は階層をまたぐ） |
| `!keep.log` | **否定**（無視しない）。直前までのパターンで無視された名前を戻す |
| `# …` | コメント。**行末のコメントは書けない**（その行全体がパターンになる） |

〔補足：`/todo.txt`・`docs/*.md` の例は、`man gitignore` の PATTERN FORMAT の記述による。実行では確かめていない。`**/tmp` は実行で確かめた：`a/b/tmp` というファイルも、`c/tmp/` というディレクトリも、直下の `tmp` も `!!`（無視中）になった。行末に `foo # comment` と書くと、`foo` は無視されず、`foo # comment` という名前のファイルが無視された〕

置き場所は **優先の強い順** に（同じパターンが食い違うと、上のものが勝つ）、

1. リポジトリ内の `.gitignore`（**コミットして仲間と共有する**）
2. `.git/info/exclude`（**自分だけ。コミットされない**）
3. `core.excludesFile` で指すファイル（自分の全リポジトリ共通。エディタの一時ファイルなど）

```
$ git init -q ig && cd ig
$ mkdir src build; echo 'int x;' > src/main.c; echo log > app.log; echo log > keep.log; echo o > build/a.o; echo k > build/keep.txt
$ printf '*.log\nbuild/\n!keep.log\n!build/keep.txt\n' > .gitignore; cat .gitignore
*.log
build/
!keep.log
!build/keep.txt
$ git status --short
?? .gitignore
?? keep.log
?? src/
$ git check-ignore -v app.log keep.log build/a.o build/keep.txt
.gitignore:1:*.log	app.log
.gitignore:3:!keep.log	keep.log
.gitignore:2:build/	build/a.o
.gitignore:2:build/	build/keep.txt
$ git check-ignore -v keep.log
.gitignore:3:!keep.log	keep.log
(終了コード 0)
$ git status --short --ignored
?? .gitignore
?? keep.log
?? src/
!! app.log
!! build/
$ git add .gitignore src keep.log; git commit -qm 初回; git ls-files
.gitignore
keep.log
src/main.c
# 追跡済みのファイルは .gitignore に書いても効かない
$ git add -f app.log; git commit -qm 'ログを間違えて追加'; echo more >> app.log; git status --short
 M app.log
$ git rm --cached -q app.log; git status --short; git commit -qm 'app.log を追跡から外す'; git status --short; ls app.log
D  app.log
app.log
# リポジトリ内に共有しない除外は .git/info/exclude
$ echo 'memo.txt' >> .git/info/exclude; echo m > memo.txt; git status --short
```

読み取れること。

- `*.log` で `app.log` は無視され、`!keep.log` で `keep.log` は戻った。**`check-ignore -v` は «どのファイルの何行目のどのパターンか» を出す**。`!` で始まるパターンが出たときは «無視されない» という意味（終了コード 0 でも、無視されているとは限らない。`man git-check-ignore` の `-v` の項）。
- **`build/` を無視したあとに `!build/keep.txt` と書いても戻らない**（`build/a.o` と同じ行 `build/` が当たっている）。**親のディレクトリごと除外されると、中のファイルを個別に戻すことはできない**。戻したいなら `build/*` のようにディレクトリの中身を対象にして、そのあとで `!build/keep.txt` と書く（実行で確かめた：`printf 'build/*\n!build/keep.txt\n' > .gitignore` のとき、`git status --short -uall` に `?? build/keep.txt` が出て、`build/a.o` は出なかった）。
- `git status --short --ignored` の `!!` が «無視中»。
- **追跡済みのファイルには `.gitignore` が効かない**。`git add -f` で入れた `app.log` は、`*.log` がある状態でも変更が `M` と出た。**追跡をやめるには `git rm --cached ファイル`**（作業ツリーのファイルは残り、次のコミットでリポジトリから消える）。
- `.git/info/exclude` に書いた `memo.txt` は `status` に出ない。
- **置き場所が違うパターンが食い違うと、`.gitignore` が `.git/info/exclude` と `core.excludesFile` に勝つ**（実行で確かめた：`core.excludesFile` に `x`、`.gitignore` に `!x` → `x` は `??` で見える。`.gitignore` に `x`、`core.excludesFile` に `!x` → `x` は無視された。`.git/info/exclude` に `!x`、`.gitignore` に `x` でも無視された）。

> **落としやすい点**：履歴に **一度入った秘密情報は `.gitignore` に書いても消えない**。過去のコミットに残っている（`rm --cached` は次のコミット以降の話）。消すには履歴の書き換え（6 章）と、**そもそもその秘密を無効にする**（11 章）。

---

## 4. .gitattributes：パスごとの扱いを決める

**パスのパターンごとに «Git の扱い» を指定する**。コミットして共有する。

| 属性 | 効果 |
| --- | --- |
| `text` / `-text` / `text=auto` | テキストとして扱う（改行変換の対象）／しない／**自動判定** |
| `eol=lf` / `eol=crlf` | **作業ツリー側の改行コード** を指定（リポジトリ内部は LF で保存される） |
| `binary` | `-diff -merge -text` の略（差分もマージも改行変換もしない） |
| `export-ignore` | `git archive` で作るアーカイブに **含めない** |
| `diff=…` `merge=…` | 差分・マージの方法を切り替える（ドライバ名を指定） |

```
$ git init -q at && cd at
$ printf 'a\r\nb\r\n' > win.bat; printf 'a\nb\n' > unix.sh; printf '\211PNG\r\n' > pic.png; mkdir docs; echo d > docs/x.md; echo c > main.c
$ printf '*.sh text eol=lf\n*.bat text eol=crlf\n*.png binary\ndocs/ export-ignore\n' > .gitattributes; cat .gitattributes
*.sh text eol=lf
*.bat text eol=crlf
*.png binary
docs/ export-ignore
$ git add . ; git ls-files --eol
i/lf    w/lf    attr/                 	.gitattributes
i/lf    w/lf    attr/                 	docs/x.md
i/lf    w/lf    attr/                 	main.c
i/crlf  w/crlf  attr/-text            	pic.png
i/lf    w/lf    attr/text eol=lf      	unix.sh
i/lf    w/crlf  attr/text eol=crlf    	win.bat
$ git check-attr -a win.bat pic.png
win.bat: text: set
win.bat: eol: crlf
pic.png: binary: set
pic.png: diff: unset
pic.png: merge: unset
pic.png: text: unset
$ git commit -qm 初回; git archive HEAD | tar t
.gitattributes
main.c
pic.png
unix.sh
win.bat
```

- `git ls-files --eol` の `i/` は index（リポジトリに入る形）、`w/` は作業ツリーの改行コード、`attr/` は適用された属性。**`win.bat` はリポジトリ内部が `lf` で、作業ツリーが `crlf`**（`eol=crlf` のため）。`unix.sh` は `eol=lf`。
- `pic.png` は `binary` で `-text`（改行変換なし。`i/crlf` のまま保存された）。`binary` 属性は `diff`・`merge`・`text` を unset にする。
- `git archive` の結果から `docs/x.md` が消えている（`export-ignore`）。

### 4-1. 改行コードの設定（core.autocrlf）

属性が無いファイルには、設定 **`core.autocrlf`** が効く。

| 値 | 動作 |
| --- | --- |
| `true` | コミット時に CRLF → LF、チェックアウト時に LF → CRLF（Windows 向け） |
| `input` | コミット時に CRLF → LF のみ（チェックアウト時は変換しない） |
| `false` | 何もしない（**既定**） |

上の実行の続きで確かめる（`-c` でその1回だけ設定した）。

```
$ printf 'x\r\ny\r\n' > plain.txt; git -c core.autocrlf=input add plain.txt; git ls-files --eol plain.txt
warning: in the working copy of 'plain.txt', CRLF will be replaced by LF the next time Git touches it
i/lf    w/crlf  attr/                 	plain.txt
$ printf 'x\ny\n' > plain2.txt; git -c core.autocrlf=true add plain2.txt; git ls-files --eol plain2.txt
warning: in the working copy of 'plain2.txt', LF will be replaced by CRLF the next time Git touches it
i/lf    w/lf    attr/                 	plain2.txt
```

- `autocrlf=input` で CRLF のファイルを add すると、**index に入る形は `lf`**（`i/lf`）。警告 `CRLF will be replaced by LF` が出る。
- `autocrlf=true` で LF のファイルを add すると、警告 `LF will be replaced by CRLF the next time Git touches it`（**次に Git が触るときに CRLF に変わる**）が出る。
- **混在するチームでは、`.gitattributes` に `* text=auto` と、必要なファイルへの `eol` を書いてリポジトリ側で決める**のが安定する（個人の `core.autocrlf` に依存しない）。（実行で確かめた：`.gitattributes` に `* text=auto` を書いて CRLF の `w.txt` を add すると、`git ls-files --eol` が `i/lf w/crlf attr/text=auto` と出し、`CRLF will be replaced by LF` の警告が出た）

---

## 5. 判断の型

| 状況 | 何をするか |
| --- | --- |
| 「この設定はどこから来た？」 | `git config --show-scope --show-origin --get-all キー` |
| このリポジトリだけ別のメールアドレス | `git config user.email …`（local）。ディレクトリ単位なら `includeIf` |
| 全リポジトリで効かせたい | `git config --global …` |
| コミットがエラー `Author identity unknown` | `user.name`／`user.email` を設定 |
| ログやビルド成果物を入れたくない | `.gitignore`（共有）。自分だけなら `.git/info/exclude` |
| 追跡済みのファイルを無視したい | `git rm --cached ファイル` してから `.gitignore` に書く |
| なぜ無視される／されないか分からない | `git check-ignore -v パス` |
| 改行コードの差でファイルが丸ごと変更に見える | `.gitattributes` の `text` `eol`、`git ls-files --eol` で確認 |
| バイナリを差分・マージ対象にしたくない | `binary` 属性 |
| 受け口になるサーバー側のリポジトリ | `git init --bare` |

## 6. 落としやすい点

1. **`.gitignore` は追跡済みのファイルに効かない。** 一度 `add` したものは `git rm --cached` するまで追跡が続く。
2. **無視された親ディレクトリの中は、`!` で戻せない。**
3. **コミットされた秘密は、`.gitignore` では消えない。** 履歴の書き換えと、秘密の失効が要る。
4. **`.git/config` は clone で運ばれない。** エイリアスや `user.email` は clone した先では新たに設定する。
5. **`git config` は何も付けないと local に書く。** `--global` を付け忘れて «他のリポジトリで効かない»。
6. **`core.autocrlf` は個人の設定。** チームの規則は `.gitattributes` に入れて共有する。
7. **`git init` の初期ブランチ名は設定で決まる。** 未設定なら master。サーバーの既定ブランチと手元の名前が違うと、clone や push で戸惑う。

---

## 事実 → 根拠（URL か実行）

| 事実 | 根拠 |
| --- | --- |
| 設定は system・global・local・worktree・command のスコープで、後から読むものが勝つ | `man git-config`（FILES・SCOPES）。<https://git-scm.com/docs/git-config> |
| `git config` は何も付けないと local（`.git/config`）に書く | `man git-config`（FILES の «By default, options are only written to the repository specific configuration file»）・実行：`levels` ブロック |
| `--show-scope --show-origin --get-all` でスコープとファイルが分かる | 実行：`levels` ブロック |
| `--unset` 後の `git config キー` は終了コード 1 | 実行：`levels` ブロック |
| 名前・メール未設定の commit は `Author identity unknown` で失敗（終了コード 128） | 実行：`ident` ブロック |
| `git config set`／`get` は 2.46 で導入、旧形式は非推奨 | `/usr/share/doc/git/RelNotes/2.46.0.adoc`・実行：`setget` ブロック |
| `includeIf "gitdir:…/"` で配下のリポジトリにだけ別の設定を読み込む | 実行：`includeif` ブロック。<https://git-scm.com/docs/git-config>（Conditional includes） |
| `git clone` は origin を登録し、リモートの既定ブランチを手元に作る | 実行：`clone` ブロック。<https://git-scm.com/docs/git-clone> |
| `init --bare`／`clone --bare` は作業ツリーが無く `.git` の中身が並ぶ | 実行：`clone` ブロック。<https://git-scm.com/docs/git-init> |
| `.gitignore` の置き場所と優先（`.git/info/exclude`・`core.excludesFile`） | <https://git-scm.com/docs/gitignore> |
| `check-ignore -v` は «ファイル:行:パターン» を出し、`!` のパターンは無視されないことを表す | `man git-check-ignore`・実行：`ignore` ブロック |
| ディレクトリごと除外されると中のファイルは `!` で戻せない | 実行：`ignore` ブロック（`build/keep.txt`）。<https://git-scm.com/docs/gitignore> |
| 追跡済みのファイルに `.gitignore` は効かず、`git rm --cached` で追跡を外す | 実行：`ignore` ブロック。<https://git-scm.com/docs/git-rm> |
| `.gitattributes` の `text` `eol` `binary` `export-ignore` | <https://git-scm.com/docs/gitattributes>・実行：`attr` ブロック |
| `git ls-files --eol` の `i/` `w/` `attr/` の見方 | <https://git-scm.com/docs/git-ls-files>・実行：`attr` ブロック |
| `core.autocrlf` の `true`／`input`／`false` と警告 | <https://git-scm.com/docs/git-config>・実行：`attr2` ブロック |
