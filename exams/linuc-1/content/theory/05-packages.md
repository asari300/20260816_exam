---
title: 1.05 リポジトリとパッケージ管理（apt・dpkg と dnf・rpm）
order: 5
field: 1.05 パッケージ管理
desc: Debian 系の apt と dpkg・sources と keyrings・RPM 系の dnf と rpm・リポジトリの追加と有効化・EPEL・パッケージとファイルの対応の調べ方・整合性と署名の確認
---

# 1.05 リポジトリとパッケージ管理

101試験の主題1.05（重要度の小計 **6**）。項目は 1.05.1「Debian系パッケージ管理」（重要度3）と 1.05.2「RPM系パッケージ管理」（3）。
**2系統を左右に並べて覚える**のが近道。どちらも「**高レベルのツール**（リポジトリから依存関係ごと解決する）」と「**低レベルのツール**（手元のパッケージファイル1つを扱う）」の2段構えで、役割が対応する。

| | Debian 系（Debian、Ubuntu） | RPM 系（RHEL、AlmaLinux、Rocky、Fedora） |
| --- | --- | --- |
| パッケージ形式 | `.deb` | `.rpm` |
| **高レベル**（リポジトリ・依存関係） | **`apt`**、`apt-get`、`apt-cache`、`apt-file` | **`dnf`**（旧 `yum`） |
| **低レベル**（ローカルのファイル） | **`dpkg`** | **`rpm`** |
| リポジトリの設定 | `/etc/apt/sources.list`、`/etc/apt/sources.list.d/` | `/etc/yum.repos.d/`、`/etc/dnf/dnf.conf` |
| 署名鍵の置き場 | `/etc/apt/keyrings/`（管理者が置く鍵） | `/etc/pki/rpm-gpg/`（`rpm --import` で取り込む） |

出力例は Debian 13（apt 3.0.4、dpkg）と AlmaLinux 10（dnf 4.20.0、rpm 4.19.1.1）で取った。

| 項目 | 内容 | 節 |
| --- | --- | --- |
| 1.05.1 | リポジトリの管理と設定（`/etc/apt/sources.list` `sources.list.d/` `keyrings/`） | 2 |
| 1.05.1 | `apt` `apt-get` `apt-cache` `apt-file` による検索・インストール・更新・削除 | 3・4 |
| 1.05.1 | `dpkg` でローカルの .deb を扱う、`dpkg-reconfigure` | 5・6 |
| 1.05.2 | リポジトリの概念、追加・有効化、設定ファイル（`/etc/dnf/dnf.conf` `/etc/yum.repos.d/` `dnf config-manager` `epel-release`） | 8・9 |
| 1.05.2 | `dnf` による検索（ファイル・ライブラリから）・インストール・更新・情報取得 | 10 |
| 1.05.2 | `rpm` でローカルの .rpm を扱う、バージョン・状態・依存・整合性・署名の確認 | 11・12 |
| 1.05.2 | パッケージとファイルの対応（どのファイルを提供するか、どのパッケージから来たか） | 13 |

---

## 1. なぜ2段構えなのか

| | 高レベル | 低レベル |
| --- | --- | --- |
| 入力 | パッケージ **名** | パッケージの **ファイル**（.deb / .rpm）またはインストール済みデータベース |
| 仕事 | リポジトリから **ダウンロード**し、**依存するパッケージも自動で**入れる | **そのファイル1つ**を展開・登録する。**依存関係は解決しない** |
| 失敗例 | － | 依存パッケージが足りないとエラーになる（`dependency problems`） |

実機で、依存が足りない .deb を `dpkg -i` で入れると次のようになり、`apt-get -f install` で依存を補って完了する。

```console
# dpkg -i gdb_*.deb
dpkg: error processing package gdb (--install):
 dependency problems - leaving unconfigured
Errors were encountered while processing:
 gdb
# apt-get -f install -y
Setting up gdb (16.3-1) ...
```

---

## 2. Debian 系のリポジトリ設定

リポジトリは **«どこから（URL）・どの版（スイート）・どの区画（コンポーネント）のパッケージを取るか»** を書いた設定。

| 場所 | 内容 |
| --- | --- |
| `/etc/apt/sources.list` | 1行1リポジトリの **従来形式**（`deb URL スイート コンポーネント`） |
| `/etc/apt/sources.list.d/` | リポジトリごとの設定ファイル。`.list`（従来形式）または **`.sources`（deb822 形式）** |
| `/etc/apt/keyrings/` | **管理者が置く署名鍵**（サードパーティのリポジトリ用） |
| `/usr/share/keyrings/` | **パッケージが置く署名鍵**（Debian 自身の鍵など） |

Debian 13 の最小インストールでは、`/etc/apt/sources.list` は無く、**deb822 形式の `debian.sources`** が使われている（実機で確認）。

```console
# ls /etc/apt/sources.list.d/
debian.sources
# cat /etc/apt/sources.list.d/debian.sources
Types: deb
URIs: http://deb.debian.org/debian
Suites: stable stable-updates
Components: main
Signed-By: /usr/share/keyrings/debian-archive-keyring.pgp

Types: deb
URIs: http://deb.debian.org/debian-security
Suites: stable-security
Components: main
Signed-By: /usr/share/keyrings/debian-archive-keyring.pgp
```

| 項目 | 意味 |
| --- | --- |
| `Types: deb` | バイナリパッケージ（`deb-src` はソース） |
| `URIs` | リポジトリの URL |
| `Suites` | 配布の名前（`stable` や `trixie`）。`-updates` `-security` の別枠もある |
| `Components` | `main`（Debian の自由なソフトウェア）、`contrib`、`non-free`、`non-free-firmware` |
| **`Signed-By`** | **このリポジトリの署名検証に使う鍵ファイル** |

サードパーティのリポジトリを足すときは、公開鍵を `/etc/apt/keyrings/` に置き、設定の `Signed-By`（従来形式なら `[signed-by=...]`）でそのリポジトリだけに鍵を結びつけるのが現在の流儀。`sources.list(5)` に「推奨の鍵の置き場所は、パッケージが管理するものは `/usr/share/keyrings`、システム管理者が管理するものは `/etc/apt/keyrings`」と書かれている。

> **引っかけ（旧来のやり方との違い）**：昔は `apt-key add` で **全リポジトリ共通の鍵束**に追加していたが、1つの鍵を全リポジトリに信用させてしまうため廃れ、**Debian 13（apt 3.0.4）には `apt-key` コマンド自体が無い**（`which apt-key` が何も返さず、man ページも無い。実機で確認）。現在は **鍵を `/etc/apt/keyrings/` に置き、`Signed-By` で結びつける**。

設定を変えたら **`apt update`** でパッケージの一覧（索引）を取り直す。**`apt install` の前に `apt update`**。

---

## 3. `apt` と `apt-get`、`apt-cache`、`apt-file` の使い分け

| コマンド | 役割 |
| --- | --- |
| **`apt`** | **対話的に使うための統合コマンド**。進捗バーやパッケージの色分けがある。普段はこれ |
| **`apt-get`** | **スクリプト向け**の安定したインターフェース。出力の形式が変わりにくい |
| **`apt-cache`** | **ローカルにある索引の検索と表示**（ネットワークには出ない） |
| **`apt-file`** | **ファイル名からパッケージを探す**（まだ入れていないパッケージも対象）。初回に `apt-file update` |

| やりたいこと | `apt` | `apt-get` / `apt-cache` |
| --- | --- | --- |
| 索引の更新 | `apt update` | `apt-get update` |
| インストール | `apt install パッケージ` | `apt-get install パッケージ` |
| 更新（全体） | `apt upgrade` | `apt-get upgrade` |
| 更新（削除も許す） | `apt full-upgrade` | `apt-get dist-upgrade` |
| 削除（設定は残す） | `apt remove` | `apt-get remove` |
| 削除（設定も消す） | `apt purge` | `apt-get purge` |
| 不要な依存の削除 | `apt autoremove` | `apt-get autoremove` |
| ダウンロード済みの .deb（キャッシュ）の削除 | `apt clean` | `apt-get clean` |
| 検索 | `apt search キーワード` | `apt-cache search キーワード` |
| 情報 | `apt show パッケージ` | `apt-cache show パッケージ` |
| 依存関係 | － | `apt-cache depends パッケージ`、`apt-cache rdepends パッケージ`（逆依存） |
| 候補バージョンとリポジトリ | `apt policy`（`apt-cache policy`） | `apt-cache policy パッケージ` |
| ダウンロードだけ | － | `apt-get download パッケージ` |
| ファイル名から探す | － | `apt-file search ファイル名` |

`upgrade` と `full-upgrade` の差は、`apt(8)` に「`full-upgrade` は `upgrade` と同じ処理に加え、**システム全体を更新するために必要なら、インストール済みのパッケージを削除する**」とある。`upgrade` は **既存のパッケージを削除しない**。

```console
# apt-cache search '^tree$'
tree - displays an indented directory tree, in color
# apt-cache policy tree
tree:
  Installed: (none)
  Candidate: 2.2.1-1
  Version table:
     2.2.1-1 500
        500 http://deb.debian.org/debian stable/main amd64 Packages
# apt-get -s install tree           # -s: 実際には入れずに結果を予測する
The following NEW packages will be installed:
  tree
0 upgraded, 1 newly installed, 0 to remove and 1 not upgraded.
# apt-cache depends tree
tree
  Depends: libc6
# apt-file search bin/htop
htop: /usr/bin/htop
```

`apt-cache policy` の `Installed` と `Candidate`（候補）の違いに注意。`500` は優先度。

> **引っかけ**：`apt-cache` は **ネットワークに出ず、手元の索引だけ**を見る。`apt update` をしていなければ古いままで、新しいパッケージは見つからない。
>
> **引っかけ**：**`apt remove` は設定ファイルを残す**。`apt purge` で消える。「再インストールしたら昔の設定が復活した」の原因。

---

## 4. 削除の違いを実機で見る

`at` パッケージ（設定ファイル `/etc/at.deny` を持つ）で、`remove` と `purge` の違いを確かめた。

```console
# dpkg -L at | grep etc
/etc
/etc/at.deny
# apt-get remove -y at
Removing at (3.2.5-2.2) ...
# dpkg -l at | tail -1
rc  at             3.2.5-2.2    amd64        Delayed job execution and batch processing
# ls -l /etc/at.deny
-rw-r----- 1 root daemon 144 May  4  2025 /etc/at.deny
# apt-get purge -y at
Purging configuration files for at (3.2.5-2.2) ...
# dpkg -l at
dpkg-query: no packages found matching at
# ls /etc/at.deny
ls: cannot access '/etc/at.deny': No such file or directory
```

`dpkg -l` の先頭2文字が **状態**。

| 先頭の表示 | 意味 |
| --- | --- |
| `ii` | **インストール済み**（希望：install、状態：installed） |
| **`rc`** | **削除済みだが設定ファイルが残っている**（remove した後） |
| `un` | 未インストール（知られているが入っていない） |
| `hi` | 保留（hold）されてインストール済み |

---

## 5. `dpkg`：ローカルの .deb を扱う

| オプション | 意味 |
| --- | --- |
| `dpkg -i ファイル.deb` | **インストール**（依存が足りないとエラー） |
| `dpkg -r パッケージ` | 削除（設定は残す） |
| `dpkg -P パッケージ` | 完全に削除（設定も消す。purge） |
| `dpkg -l [パターン]` | インストール済みの **一覧**（状態つき） |
| `dpkg -L パッケージ` | そのパッケージが **インストールしたファイルの一覧** |
| **`dpkg -S パス`** | **そのファイルがどのパッケージのものか** |
| `dpkg -s パッケージ` | **状態と詳細**（バージョン・依存・説明）。`Status: install ok installed` |
| `dpkg -I ファイル.deb`（`--info`） | **.deb の中身の制御情報**（インストール前の確認） |
| `dpkg -c ファイル.deb` | .deb に含まれるファイルの一覧 |
| `dpkg -V [パッケージ]` | **インストール後に改変されていないか**を検証 |
| `dpkg --configure -a` | 途中で止まった設定を完了させる |

```console
# dpkg -S /usr/bin/tree
tree: /usr/bin/tree
# dpkg -s tree
Package: tree
Status: install ok installed
Version: 2.2.1-1
Depends: libc6 (>= 2.38)
...
# dpkg -I tree_2.2.1-1_amd64.deb
 new Debian package, version 2.0.
 Package: tree
 Version: 2.2.1-1
 Depends: libc6 (>= 2.38)
# dpkg -c tree_2.2.1-1_amd64.deb
drwxr-xr-x root/root         0 2024-11-26 20:06 ./usr/bin/
-rwxr-xr-x root/root     93744 2024-11-26 20:06 ./usr/bin/tree
# apt-get download tree
# dpkg -i tree_2.2.1-1_amd64.deb
Setting up tree (2.2.1-1) ...
```

`dpkg -V` は **インストール時に記録されたファイルのチェックサムと比べる**。改変すると、`rpm -V` と同じ形式で変更点が出る。

```console
# dpkg -V tree
(出力なし。rc=0)
# echo x >> /usr/bin/tree
# dpkg -V tree
??5??????   /usr/bin/tree
```

`5` は **MD5 チェックサムの不一致**。`dpkg(1)` に「現在機能する検査は md5sum だけで、整合性の確認であってセキュリティ検証ではない」とある。

> **引っかけ**：現在の Debian（`/bin` が `/usr/bin` へのリンク）では、`dpkg -S /bin/ls` が **当たらない**（`no path found matching pattern /bin/ls`）。`/usr/bin/ls` で調べる。
>
> **引っかけ**：`dpkg -l` が出すのは **インストール済み（と削除済みで設定が残るもの）** で、**リポジトリにある未インストールのパッケージは出ない**。それは `apt-cache search` / `apt search`。

---

## 6. `dpkg-reconfigure`：インストール済みパッケージを再設定する

パッケージのインストール時に出た **設定の質問（debconf）** を、もう一度やり直す。タイムゾーン（`tzdata`）、ロケール（`locales`）、キーボードなどに使う。

```console
# dpkg-reconfigure tzdata
Current default time zone: 'Etc/UTC'
Local time is now:      Thu Dec 10 13:52:10 UTC 2026.
Universal Time is now:  Thu Dec 10 13:52:10 UTC 2026.
```

対話画面が出るので、通常は端末で実行する（上は事前に回答を `debconf-set-selections` で与えた非対話の実行）。**RPM 系に同じ仕組みは無い**（設定は個別のファイルを編集する）。

---

## 7. 保留（hold）と自動インストール

| 操作 | コマンド |
| --- | --- |
| 更新されないよう保留 | `apt-mark hold パッケージ` |
| 保留の確認 | `apt-mark showhold` |
| 保留の解除 | `apt-mark unhold パッケージ` |
| 依存で入ったパッケージの印を付ける | `apt-mark auto` / `manual` |

`autoremove` は **「依存関係で自動的に入って、もう誰からも必要とされていない」パッケージ**を消す。手動で入れたものは消えない。

---

## 8. RPM 系のリポジトリ設定

| 場所 | 内容 |
| --- | --- |
| **`/etc/yum.repos.d/*.repo`** | **リポジトリの定義**（1ファイルに複数可） |
| **`/etc/dnf/dnf.conf`** | **dnf 全体の設定**（`gpgcheck`、`installonly_limit` など） |
| `/etc/pki/rpm-gpg/` | **署名の公開鍵**の置き場所 |

AlmaLinux 10 の実際の設定。

```console
# cat /etc/dnf/dnf.conf
[main]
gpgcheck=1
installonly_limit=3
clean_requirements_on_remove=True
best=True
skip_if_unavailable=False
# head -12 /etc/yum.repos.d/almalinux-baseos.repo
[baseos]
name=AlmaLinux $releasever - BaseOS
mirrorlist=https://mirrors.almalinux.org/mirrorlist/$releasever/baseos
# baseurl=https://repo.almalinux.org/almalinux/$releasever/BaseOS/$basearch/os/
enabled=1
gpgcheck=1
countme=1
gpgkey=file:///etc/pki/rpm-gpg/RPM-GPG-KEY-AlmaLinux-10
metadata_expire=86400
```

| 項目 | 意味 |
| --- | --- |
| `[baseos]` | **リポジトリID**（`dnf repolist` に出る名前） |
| `name` | 表示名 |
| `mirrorlist` / `baseurl` | リポジトリの場所（ミラー一覧の URL か、直接の URL） |
| **`enabled=1`** | 有効（`0` で無効） |
| **`gpgcheck=1`** | **パッケージの署名を検証する**（`0` は検証しない＝避ける） |
| `gpgkey` | 検証に使う公開鍵 |
| `$releasever` `$basearch` | 版・アーキテクチャに置き換わる変数 |

> **引っかけ**：**`yum` は `dnf` の別名**に変わった。AlmaLinux 10 では `/usr/bin/yum -> dnf-3` の **シンボリックリンク**（実機で確認）。設定ファイルの置き場所が `/etc/yum.repos.d/` のまま残っているのは、この互換のため。Version 11.0 の項目は `dnf` で、`yum` は書かれていない。

---

## 9. リポジトリの確認・追加・有効化：`dnf config-manager`、EPEL

| コマンド | 動作 |
| --- | --- |
| `dnf repolist` | **有効な**リポジトリの一覧 |
| `dnf repolist --all` | **無効なものも含めて**一覧（状態つき） |
| `dnf config-manager --add-repo URL` | `.repo` ファイルを `/etc/yum.repos.d/` に **追加** |
| `dnf config-manager --set-enabled リポジトリID` | **有効化** |
| `dnf config-manager --set-disabled リポジトリID` | **無効化** |
| `dnf --enablerepo=ID ...` | **その1回だけ**有効にして実行 |
| `dnf --disablerepo=ID ...` | その1回だけ無効にして実行 |

**`dnf config-manager` は `dnf-plugins-core` パッケージのプラグイン**。`dnf repoquery --whatprovides 'dnf-command(config-manager)'` の答えは `dnf-plugins-core`（AlmaLinux 10.3 実機）。なお実体の `.py` は依存の `python3-dnf-plugins-core` に入っており、AlmaLinux 10 の最小イメージでは `dnf-plugins-core` 本体は未導入でも `dnf config-manager` は動く。ディストリビューションによっては `dnf install dnf-plugins-core` が要る。

```console
# dnf config-manager --add-repo file:///work/demo.repo
Adding repo from: file:///work/demo.repo
# ls /etc/yum.repos.d | grep demo
demo.repo
# dnf repolist --all | grep -i demo
demo                       Demo repo                                    enabled
# dnf config-manager --set-disabled demo
# dnf repolist --all | grep -i demo
demo                       Demo repo                                    disabled
# dnf config-manager --set-disabled crb
# dnf repolist --all | grep -i "^crb "
crb                        AlmaLinux 10 - CRB                           disabled
# dnf config-manager --set-enabled crb
```

`--add-repo` で追加した設定は **`/etc/yum.repos.d/` に `.repo` ファイルとして保存**され、有効・無効の切り替えはそのファイルの `enabled=` の値を書き換える。

### EPEL

**EPEL**（Extra Packages for Enterprise Linux）は、**RHEL 系の標準リポジトリに無いパッケージ**を提供する、Fedora プロジェクトのリポジトリ。`epel-release` を入れると、リポジトリの定義と鍵が入る。

```console
# dnf -y install epel-release
# rpm -q epel-release
epel-release-10-9.el10.noarch
# ls /etc/yum.repos.d | grep -i epel
epel-testing.repo
epel.repo
# ls /etc/pki/rpm-gpg | grep -i epel
RPM-GPG-KEY-EPEL-10
```

> **引っかけ**：EPEL は **ディストリビューションの公式の標準リポジトリではない**ので、EPEL のパッケージは別枠（コミュニティ）。AlmaLinux 10 の `crb`（CodeReady Builder）は **標準リポジトリの一部だが既定では無効**になっている場合があり、EPEL の依存で必要になるときがある（本環境の `crb` は最初から `enabled` だった）。

---

## 10. `dnf` の操作

| やりたいこと | コマンド |
| --- | --- |
| 検索 | `dnf search キーワード` |
| 情報 | `dnf info パッケージ` |
| インストール | `dnf install パッケージ`（ローカルの .rpm も `dnf install ./foo.rpm` で依存込みで入る） |
| 削除 | `dnf remove パッケージ` |
| 更新（全体 / 1つ） | `dnf upgrade`（`update`）/ `dnf upgrade パッケージ` |
| 更新の有無を確認 | `dnf check-update`（**更新があると終了コード 100**） |
| 再インストール | `dnf reinstall パッケージ` |
| インストール済みの一覧 | `dnf list installed` |
| **ファイル・ライブラリからパッケージを探す** | **`dnf provides ファイル名`**（`dnf whatprovides`） |
| パッケージの中身のファイル一覧（未インストールでも） | `dnf repoquery -l パッケージ` |
| グループ | `dnf group list` / `dnf group install "グループ名"` / `dnf group info "グループ名"` |
| 履歴 | `dnf history`（取り消しは `dnf history undo ID`） |
| キャッシュ | `dnf clean all`、`dnf makecache` |

```console
# dnf info tree
Available Packages
Name         : tree
Version      : 2.1.0
Release      : 8.el10
Architecture : x86_64
Repository   : baseos
Summary      : File system tree viewer
# dnf provides /usr/bin/tree
tree-2.1.0-8.el10.x86_64 : File system tree viewer
Repo        : baseos
Matched from:
Filename    : /usr/bin/tree
# dnf provides '*bin/ss'
iproute-7.0.0-2.el10.x86_64 : Advanced IP routing and network device configuration tools
Other       : *bin/ss
# dnf provides 'libssl.so.3()(64bit)'
openssl-libs-1:3.5.9-1.el10_3.alma.1.x86_64 : A general purpose cryptography library with TLS implementation
# dnf repoquery -l tree
/usr/bin/tree
/usr/lib/.build-id
...
# dnf install -y tree
Installed:
  tree-2.1.0-8.el10.x86_64
Complete!
# dnf history
ID     | Command line             | Date and time    | Action(s)      | Altered
    10 | -y remove tree           | 2026-12-10 14:03 | Removed        |    1
     9 | -y install tree          | 2026-12-10 14:03 | Install        |    1
# dnf check-update; echo $?
...（更新があるパッケージの一覧）
100
```

> **引っかけ**：`dnf provides` は、**ワイルドカードを含むときはクォート**する（シェルに展開されないように）。`libssl.so.3()(64bit)` のように **ライブラリの名前と、`()(64bit)` の形式**で指定する。**「このファイル（コマンド）を入れるにはどのパッケージか」は `dnf provides`**（`apt-file search` に相当）。
>
> **引っかけ**：`dnf group install` のグループ名には空白があるので、ダブルクォートで囲む（`"Development Tools"`）。

---

## 11. `rpm`：ローカルの .rpm とインストール済みデータベース

`rpm` は **問い合わせ（`-q`）**、**インストール・更新・削除**、**検証（`-V`、`-K`）** の3系統。

### 問い合わせ（Query）

`rpm -q` が基本で、後ろに **何を問い合わせるか**の記号を付ける。

| コマンド | 意味 |
| --- | --- |
| `rpm -q パッケージ` | **インストールされているか**（バージョン）。無ければ `package ... is not installed` |
| `rpm -qa` | インストール済みの **全パッケージ**の一覧。`--last` で新しい順 |
| `rpm -qi パッケージ` | **詳細情報**（バージョン・インストール日・署名など） |
| `rpm -ql パッケージ` | **含まれるファイルの一覧** |
| **`rpm -qf ファイル`** | **そのファイルを提供したパッケージ** |
| `rpm -qR パッケージ` | **依存している**もの（Requires） |
| `rpm -qc パッケージ` / `-qd パッケージ` | **設定ファイル**だけ / **ドキュメント**だけ |
| `rpm -q --whatprovides ファイル` | その機能やファイルを提供するインストール済みパッケージ |
| `rpm -qp ファイル.rpm` | **インストール前の .rpm ファイル**を問い合わせる（`-qpi` `-qpl` `-qpR`） |

```console
# rpm -q tree
tree-2.1.0-8.el10.x86_64
# rpm -qf /usr/bin/tree
tree-2.1.0-8.el10.x86_64
# rpm -qf /etc/passwd
setup-2.14.5-7.el10.noarch
# rpm -ql tree | head -3
/usr/bin/tree
/usr/lib/.build-id
/usr/lib/.build-id/10
# rpm -qR tree
setup-2.14.5-7.el10.noarch
libc.so.6()(64bit)
...
# rpm -qc bash
/etc/skel/.bash_logout
/etc/skel/.bash_profile
/etc/skel/.bashrc
# rpm -qa --last | head -3
tree-2.1.0-8.el10.x86_64                      Thu Dec 10 14:03:58 2026
epel-release-10-9.el10.noarch                 Thu Dec 10 13:54:47 2026
dnf-plugins-core-4.7.0-12.el10.noarch         Thu Dec 10 13:54:44 2026
# rpm -qpi tree-*.rpm | head -3        # 入れる前の .rpm を調べる
Name        : tree
Version     : 2.1.0
Release     : 8.el10
```

### インストール・更新・削除

| コマンド | 意味 |
| --- | --- |
| `rpm -ivh ファイル.rpm` | **インストール**（`-i` install、`-v` 詳細、`-h` 進捗の `#`）。**依存は解決しない** |
| `rpm -Uvh ファイル.rpm` | **更新（入っていなければインストール）** |
| `rpm -Fvh ファイル.rpm` | **入っているものだけ更新**（freshen） |
| `rpm --reinstall ファイル.rpm` | 同じバージョンを入れ直す（`dnf reinstall` に当たる） |
| `rpm -e パッケージ` | **削除**（erase） |

```console
# rpm -ivh tree-*.rpm
Preparing...                          ########################################
Updating / installing...
tree-2.1.0-8.el10                     ########################################
# rpm -Uvh tree-*.rpm
	package tree-2.1.0-8.el10.x86_64 is already installed
# rpm -e tree; rpm -q tree
package tree is not installed
```

> **引っかけ**：**`rpm -U` は新しいバージョンに上げる**。同じバージョンをもう一度 `-U` しても入れ直されず、`already installed` となる（実機で確認）。
>
> **引っかけ**：`rpm -i`（install）と `rpm -U`（upgrade）の違い。`-i` は **古いバージョンを残したまま**新しいものを追加しようとして競合する。ふつうは **`-U`** を使う（カーネルのように複数バージョンを並べて入れたいものだけ `-i`）。

---

## 12. 整合性と署名の確認：`rpm -V`、`rpm -K`

### インストール後の整合性：`rpm -V`

**インストール時に記録された状態と、今のファイルを比べる**。変更があったファイルだけ、**属性コードと種類**を出す。

```console
# rpm -V tree; echo "rc=$?"
rc=0
# touch /usr/bin/tree
# rpm -V tree
.......T.    /usr/bin/tree
```

`.......T.` は **9桁の記号で、変更された項目だけ文字になる**。

| 位置 | 文字 | 変更された項目 |
| --- | --- | --- |
| 1 | `S` | サイズ |
| 2 | `M` | **モード**（パーミッション） |
| 3 | `5` | **MD5/ダイジェスト**（内容） |
| 4 | `D` | デバイス |
| 5 | `L` | リンク先 |
| 6 | `U` | 所有者 |
| 7 | `G` | グループ |
| 8 | **`T`** | **更新時刻**（mtime） |
| 9 | `P` | ケーパビリティ |

上の例は **`T` だけ**＝更新時刻だけが違う（`touch` したため）。行末の `c` は設定ファイル。

### 署名の確認：`rpm -K`（`--checksig`）

**パッケージ自体が改ざんされていないか、署名が正しいか**を調べる。

```console
# rpm -K tree-*.rpm
tree-2.1.0-8.el10.x86_64.rpm: digests signatures OK
# rpm --checksig tree-*.rpm
tree-2.1.0-8.el10.x86_64.rpm: digests signatures OK
```

署名を検証するには、**公開鍵が RPM のデータベースに取り込まれている**必要がある。

| コマンド | 意味 |
| --- | --- |
| `rpm --import 鍵ファイル` | **公開鍵を取り込む**（`/etc/pki/rpm-gpg/RPM-GPG-KEY-...`） |
| `rpm -qa 'gpg-pubkey*'` | **取り込み済みの公開鍵**（`gpg-pubkey-...` という名前のパッケージとして見える） |
| `rpm -K ファイル` | 署名・ダイジェストの検証 |

```console
# rpm -qa gpg-pubkey*
gpg-pubkey-c2a1e572-668fe8ef
# ls /etc/pki/rpm-gpg
RPM-GPG-KEY-AlmaLinux-10
RPM-GPG-KEY-EPEL-10
```

> **引っかけ**：`rpm -V` は **インストール済みの状態**、`rpm -K` は **パッケージファイルの署名**。対象が違う。
>
> **引っかけ**：`rpm -V` で何も出なければ **変更なし**。**出力が無い＝正常**。
>
> **対応**：Debian 側の `dpkg -V` は `rpm -V` と同じ形式の出力（`??5??????`）。署名の検証は apt が **リポジトリの索引**（`Release` ファイル）の署名で行い、個別の .deb の署名は検証しない。

---

## 13. パッケージとファイルの対応（まとめ）

| 知りたいこと | Debian 系 | RPM 系 |
| --- | --- | --- |
| **このパッケージが提供するファイル**（入っている） | `dpkg -L パッケージ` | `rpm -ql パッケージ` |
| **このパッケージが提供するファイル**（未インストール） | `apt-file list パッケージ` | `dnf repoquery -l パッケージ` |
| **このファイルはどのパッケージのもの**（入っている） | `dpkg -S ファイル` | `rpm -qf ファイル` |
| **このファイルを入れるにはどのパッケージ**（未インストール） | `apt-file search ファイル` | `dnf provides ファイル` |
| バージョンと状態 | `dpkg -s パッケージ` / `dpkg -l` | `rpm -q` / `rpm -qi` |
| 依存関係 | `apt-cache depends パッケージ` | `rpm -qR パッケージ` |
| 逆依存（これを必要とするもの） | `apt-cache rdepends パッケージ` | `rpm -q --whatrequires パッケージ`（入っているもの） |
| 整合性 | `dpkg -V` | `rpm -V` |
| 署名 | （リポジトリ単位で検証） | `rpm -K` |

---

## 14. Version 11.0 で変わった点

| 旧来 | 11.0 |
| --- | --- |
| `yum` / `yumdownloader` | **`dnf`** |
| `/etc/yum.conf` | **`/etc/dnf/dnf.conf`** |
| `apt-key add` | **`/etc/apt/keyrings/`**＋`Signed-By`（`apt-key` 自体が無い） |
| `apt-get`／`apt-cache` が中心 | **`apt`** を日常用、`apt-get` はスクリプト用（`apt-get` `apt-cache` `apt-file` も範囲に残る） |
| `sources.list` の1行形式 | **`.sources`（deb822）** の併用 |
| リポジトリ追加の例 | **`dnf config-manager`、`epel-release`** |

---

## 15. 判断の型（まとめ）

| 状況 | まず疑う答え |
| --- | --- |
| 依存ごと入れたい | `apt install` / `dnf install` |
| 手元の .deb／.rpm を入れたい（依存が無い） | `dpkg -i` / `rpm -ivh` |
| `dpkg -i` で依存エラー | `apt-get -f install` |
| 設定まで消したい | `apt purge` / `dpkg -P` |
| `rc` と表示される | 削除済みで設定が残っている |
| ファイルを提供するパッケージ（入っている） | `dpkg -S` / `rpm -qf` |
| ファイルを提供するパッケージ（未インストール） | `apt-file search` / `dnf provides` |
| 改ざん確認 | `dpkg -V` / `rpm -V`（署名は `rpm -K`） |
| リポジトリを一時的に無効にしたい | `dnf config-manager --set-disabled` |
| 標準に無いソフト（RHEL 系） | `epel-release` |
| 署名を検証できない | `rpm --import` で鍵を取り込む |
| 更新するが削除はしてほしくない | `apt upgrade`（`full-upgrade` は削除もする） |

---

## 〔補足〕LPIC-1（101-500）のみで問われる点（カードにしない）

- **共有ライブラリの管理**：`ldd`、`ldconfig`、`/etc/ld.so.conf`、`LD_LIBRARY_PATH`。LinuC 11.0 の 1.05 には項目が無い。
- **`rpm2cpio`**（.rpm から中身を取り出す）、**`zypper`**（SUSE 系のパッケージ管理）、`/etc/yum.conf`（LinuC は `dnf.conf`）。
- **ブートマネージャのインストール**（`grub-install`、`grub-mkconfig`）。起動の項目（1.02）の〔補足〕と同じ扱い。

---

## 事実 → 根拠

| 事実 | 根拠 |
| --- | --- |
| Debian 13 は `/etc/apt/sources.list` が無く、deb822 形式の `debian.sources` を使う | `/etc/apt/sources.list.d/debian.sources` の実出力（Debian 13）。`sources.list(5)` |
| 鍵の推奨の置き場所は、パッケージ管理が `/usr/share/keyrings`、管理者が `/etc/apt/keyrings` | `sources.list(5)`（`The recommended locations for keyrings are /usr/share/keyrings ... /etc/apt/keyrings`） |
| `full-upgrade` は必要なら既存パッケージを削除する | `apt(8)` |
| `apt-get remove` は設定ファイルを残す | `apt-get(8)`（`removing a package leaves its configuration files on the system`）。実出力（`rc  at ...`、`/etc/at.deny` が残る） |
| `purge` で設定ファイルも消える | 実出力（`Purging configuration files for at`、`/etc/at.deny` が消えた） |
| `dpkg -l` の `ii` `rc` | `dpkg-query(1)`（`-l` の状態表記）、実出力 |
| `dpkg -i` は依存を解決せず `apt-get -f install` で補う | 実出力（`gdb` で `dependency problems`） |
| `dpkg -V` は md5sum だけを比較し、整合性の確認でありセキュリティ検証ではない | `dpkg(1)`、実出力（`??5??????`） |
| `dpkg -S /bin/ls` が当たらない（merged-/usr） | 実出力（`dpkg-query: no path found matching pattern /bin/ls`）、`dpkg -S /usr/bin/ls` は成功 |
| `dpkg-reconfigure tzdata` でタイムゾーンの再設定 | 実出力（非対話モード）。`dpkg-reconfigure(8)` |
| `apt-file search` はファイル名からパッケージを探す | `apt-file(1)`、実出力（`htop: /usr/bin/htop`） |
| `apt-mark hold` `showhold` `unhold` | 実出力、`apt-mark(8)` |
| `yum` は `dnf-3` へのシンボリックリンク（AlmaLinux 10） | `ls -l /usr/bin/yum` の実出力（`/usr/bin/yum -> dnf-3`） |
| dnf のバージョンは 4.20.0、rpm は 4.19.1.1 | `dnf --version`、`rpm --version`（AlmaLinux 10.3） |
| `/etc/dnf/dnf.conf` と `/etc/yum.repos.d/*.repo` の内容、`enabled` `gpgcheck` `gpgkey` | 実出力（AlmaLinux 10）。`dnf.conf(5)` |
| `dnf config-manager` は `dnf-plugins-core` のプラグイン。`--add-repo` `--set-enabled` `--set-disabled` | 実出力（AlmaLinux 10.3、再確認 2026-12-11）：`dnf repoquery --whatprovides 'dnf-command(config-manager)'` が `dnf-plugins-core-4.7.0-12.el10`、`rpm -qf` で実体は `python3-dnf-plugins-core`（最小イメージに導入済み、`dnf-plugins-core` 本体は未導入） |
| `epel-release` で `epel.repo` と鍵（`RPM-GPG-KEY-EPEL-10`）が入る | 実出力（AlmaLinux 10） |
| `dnf provides` はファイル・ライブラリ（`libssl.so.3()(64bit)`）から探す | `dnf(8)`、実出力 |
| `dnf check-update` は更新があると終了コード 100 | 実出力（`check-update rc=100`）。`dnf(8)` |
| `rpm -q` の各オプション（`-qa -qi -ql -qf -qR -qc -qd -qp`） | `rpm(8)`、実出力 |
| `rpm -V` の出力形式（`.......T.` の `T` は更新時刻の差） | `rpm(8)` の VERIFY OPTIONS、実出力 |
| `rpm -K` / `--checksig` が `digests signatures OK`。公開鍵は `gpg-pubkey-...` として登録 | 実出力（`rpm -K`、`rpm -qa gpg-pubkey*`）、`rpm(8)` |
| `rpm -Uvh` は同じバージョンを再度入れない | 実出力（`package tree-2.1.0-8.el10.x86_64 is already installed`） |
| AlmaLinux 10 のコンテナでは `crb` が最初から `enabled` だった | `dnf repolist --all` の実出力 |
| Debian 13 に `apt-key` が無い | `which apt-key`、`man -w apt-key` の実出力（何も返らない／`No manual entry`） |
| `rpm -q --whatrequires` で逆依存を調べる | `rpm(8)`（実機では未実行） |
| 〔再確認 2026-12-11〕`dpkg` の `-i -r -P -V --configure`、`apt upgrade` は削除しない・`full-upgrade` は削除もする、Debian 13 の `sources.list` 無し・`apt-key` 無し、AlmaLinux 10 の `rpm -F` `-U` の man の記述、`rpm -V` の `M` `U` `G` `S` `5` `T`（`chmod` `chown` `chgrp` と追記で実験）、`rpm -K` が `digests signatures OK`、`dnf check-update` が 100、`dnf provides` が `*bin/ss` と `/usr/bin/tree` で当たる、`yum -> dnf-3` | Debian 13 と AlmaLinux 10.3 の man ページと実行結果。誤りは見つからなかった |
