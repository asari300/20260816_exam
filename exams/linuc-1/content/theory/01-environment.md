---
title: 1.01 Linux環境の利用とインストール（接続・停止・インストール・デスクトップ）
order: 1
field: 1.01 環境の利用とインストール
desc: SSH とコンソールでの接続と切断・shutdown と systemctl による停止と再起動・インストールで決める項目・uname と lsblk と hostnamectl・Wayland と XWayland と GDM・SDDM
---

# 1.01 Linux環境の利用とインストール

101試験の主題1.01（重要度の小計 **8**）。項目は 1.01.1「Linux環境へのアクセスと基本操作」（重要度3）、1.01.2「Linuxシステムの基本インストール」（3）、1.01.3「デスクトップ環境の利用」（2）。
実務では最初の一歩にあたる章で、**どう入るか・どう抜けるか・どう止めるか**と、**入れるときに何を決めるか**、**画面が Wayland で動いているとき何が違うか**を扱う。

この教材の出力例は、Debian 13（trixie）と AlmaLinux 10 の使い捨てコンテナで実際に取ったもの。ユーザー名・ホスト名・パス・アドレスは `user` `host` `/home/user` `192.0.2.0/24` などに置き換えてある。

| 項目 | 内容 | 節 |
| --- | --- | --- |
| 1.01.1 | SSH クライアントでのログインと切断（`ssh -i -p`、`logout` `exit` `^D`） | 1・2・3 |
| 1.01.1 | コンソール・シリアルコンソール経由のログインと切断（`login`） | 1 |
| 1.01.1 | パスワード認証と秘密鍵（公開鍵）認証の違い | 3 |
| 1.01.1 | シャットダウンと再起動（`shutdown` `reboot` `halt` `poweroff` `systemctl reboot/halt/poweroff`） | 4・5 |
| 1.01.2 | ディストリビューションの選択 | 6 |
| 1.01.2 | UEFI/BIOS の設定でブートメディアの優先順位を変える | 7 |
| 1.01.2 | インストーラーで決める項目（GUI/CLI・パッケージグループ・パーティション `/` と swap・言語とタイムゾーン・ネットワーク・ユーザー） | 8 |
| 1.01.2 | インストール後の確認（`uname` `lsblk`）、ホスト名（`/etc/hostname` `hostnamectl`） | 9・10 |
| 1.01.3 | ディスプレイマネージャ（GDM, SDDM）、Wayland コンポジタ（GNOME, KDE Plasma）、XWayland、環境変数（`WAYLAND_DISPLAY` `DISPLAY`） | 11〜15 |

---

## 1. Linux 環境への入り口は3つ

サーバーを触る入口は、実際には次の3つに絞られる。どれから入っても、行き着く先は **ログインシェル**（bash など）である。

| 入口 | どんなとき | ログインを受け付ける側 |
| --- | --- | --- |
| ネットワーク越しの SSH | 普段の運用。クラウドも仮想マシンもまずこれ | `sshd`（サービス） |
| ローカルコンソール | 画面とキーボードを直接つないだ機器、仮想マシンのコンソール画面 | `getty` が出す `login:` プロンプト |
| シリアルコンソール | ネットワークが死んだとき、ディスプレイの無い組み込み・ラックのサーバー | シリアルポートに張った `getty` |

コンソールとシリアルでは、`login:` に続けてユーザー名とパスワードを打つと、内部で `login` コマンドが認証してシェルを起動する。ここで出るシェルは **ログインシェル**（第 6 章で別の話題になるが、`logout` が使えるのはこの種類だけ）である。

---

## 2. SSH で入る（`ssh -i`、`-p`、`-l`）

書式は `ssh [オプション] [ユーザー@]ホスト [コマンド]`。試験で聞かれるオプションは3つ。

| オプション | 意味 | 例 |
| --- | --- | --- |
| `-i ファイル` | 認証に使う **秘密鍵** のファイルを指定する | `ssh -i ~/.ssh/id_ed25519 user@host` |
| `-p ポート` | 接続先ポート。標準は 22 | `ssh -p 2222 user@host` |
| `-l ユーザー` | ログインするユーザー。`user@host` と同じ意味 | `ssh -l user host` |

実際に Debian のコンテナで、鍵を作って同じホストへ入った出力（標準ポートなので `-p 22` は省略できるが、書式の確認のため付けた）。

```console
$ ssh -i ~/.ssh/id_lab -p 22 -o StrictHostKeyChecking=accept-new user@localhost 'hostname; whoami'
Warning: Permanently added 'localhost' (ED25519) to the list of known hosts.
host
user
```

最初の `Warning: Permanently added ...` は、**初めて接続するサーバーのホスト鍵を `~/.ssh/known_hosts` に記録した**という通知。この記録があると、次回以降にサーバーの鍵が変わった（なりすましの疑い）ときに警告が出る。通常は `-o StrictHostKeyChecking=accept-new` を付けずに、指紋の確認を求める問い合わせに `yes` と答える。

> **引っかけ**：`-p`（小文字）は `ssh` ではポート指定。ファイル転送の `scp` では **`-P`（大文字）がポート**で、`-p` は「更新時刻などを保つ」という別の意味になる（`scp` は 1.09.4）。`ssh` と `scp` でポートの大文字小文字が逆になっている点は定番の出題。`scp` の `-l` は転送帯域の上限（Kbit/s）、`-i` は `ssh` と同じ秘密鍵のファイル指定（`scp(1)`）。

SSH で入ったあとの終了は次の節。詳しい設定（`~/.ssh/config`、鍵の生成）は 1.12.3 の範囲で、102試験で学ぶ。

---

## 3. 認証の2種類：パスワード認証と公開鍵認証

| | パスワード認証 | 公開鍵認証 |
| --- | --- | --- |
| 持ち物・知識 | パスワード（覚えているもの） | **秘密鍵のファイル**（持っているもの）。多くは鍵にパスフレーズも付ける |
| サーバーに置くもの | ハッシュ化したパスワード（`/etc/shadow`） | **公開鍵**（`~/.ssh/authorized_keys` の1行） |
| ネットワークに流れるもの | 暗号化された通信路の中でパスワードを送る | 秘密鍵は送らない。鍵を持つ証明だけを送る |
| 弱点 | 総当たり・使い回し | 秘密鍵の漏洩・紛失 |
| この教材での扱い | ここでは違いだけ | 鍵の作成と配置は 1.12.3 |

「あらかじめ提供された秘密鍵を使う」場面とは、クラウドで **インスタンスを作るときに渡された鍵ファイル**を `ssh -i` に指定して入るような場合。鍵のパーミッションが緩い（他人が読める）と OpenSSH は **使用を拒否する**ので、`chmod 600` が必要（実際の挙動は 1.12.3）。

パスワード認証を禁止したサーバーに、鍵なしで入ろうとするとこうなる。

```console
$ ssh -p 22 -o PasswordAuthentication=no user@localhost true
user@localhost: Permission denied (publickey,password).
```

括弧の中の `publickey,password` は、**サーバー側が受け付ける認証方式の一覧**。クライアントが `PasswordAuthentication=no` と指定したので、使えるのは鍵だけになり、鍵が無くて拒否された。

---

## 4. ログアウトと切断：`logout`、`exit`、`^D`

| 操作 | 意味 | 注意 |
| --- | --- | --- |
| `exit` | 今のシェルを終了する | どのシェルでも使える（ログインシェルでも、サブシェルでも） |
| `logout` | ログインシェルを終了する | **ログインシェル以外では使えない** |
| `^D`（Ctrl+D） | 入力の終わり（EOF）をシェルに送る。空の行で押すと終了 | `IGNOREEOF` が設定されていると、指定回数押さないと終了しない |
| `~.` | **応答しなくなった SSH 接続を切る** | 行頭で `~` に続けて `.`。通信が止まって `exit` も効かないとき |

ログインシェルかどうかは `shopt login_shell` で確認できる。実際の出力。

```console
$ bash -lc 'shopt login_shell'
login_shell    	on
$ bash -c 'shopt login_shell'
login_shell    	off
$ bash -c logout
bash: line 1: logout: not login shell: use `exit'
```

> **引っかけ**：`^D` は「ログアウトキー」ではない。**EOF を送る**キーで、シェルは EOF を受けると終了する。同じキーを `cat` に使えば入力の終わりになり、別の意味になる。

---

## 5. 停止と再起動：`shutdown`、`reboot`、`halt`、`poweroff`、`systemctl`

systemd のシステムでは、`reboot` `halt` `poweroff` `shutdown` はどれも実体が **`systemctl` へのシンボリックリンク**で、呼ばれた名前で動作を切り替える。Debian 13 で確認した。

```console
$ ls -l /usr/sbin/reboot /usr/sbin/halt /usr/sbin/poweroff /usr/sbin/shutdown
lrwxrwxrwx 1 root root 16 Apr 13  2026 /usr/sbin/halt -> ../bin/systemctl
lrwxrwxrwx 1 root root 16 Apr 13  2026 /usr/sbin/poweroff -> ../bin/systemctl
lrwxrwxrwx 1 root root 16 Apr 13  2026 /usr/sbin/reboot -> ../bin/systemctl
lrwxrwxrwx 1 root root 16 Apr 13  2026 /usr/sbin/shutdown -> ../bin/systemctl
```

| コマンド | 動作 |
| --- | --- |
| `systemctl reboot`（`reboot`） | 停止処理のあと **再起動** |
| `systemctl poweroff`（`poweroff`） | 停止処理のあと **電源を切る** |
| `systemctl halt`（`halt`） | 停止処理のあと **OS を止める（電源は入ったまま）** |
| `shutdown [オプション] 時刻 [メッセージ]` | 時刻を指定して停止。既定は電源断（`-P`）。`-r` 再起動、`-H` ホルト、`-c` 予約の取り消し |

`systemctl halt` の説明に「ハードウェアの電源は入ったまま」と明記されている。**電源を切りたいなら `poweroff`**。なお `systemctl suspend` は電源を切らずに中断（スリープ）する別の操作（`systemctl(1)`）。

`shutdown` の時刻指定は `now`、`+分`、`hh:mm`。**時刻を省くと `+1`（1分後）とみなされる**。時刻を指定した場合は、停止の **5分前** に新規ログインを拒む `/run/nologin` が作られる（`shutdown(8)`）。実際の動作。

```console
# shutdown +30
Shutdown scheduled for Thu 2026-12-10 14:19:01 UTC, use 'shutdown -c' to cancel.
# shutdown --show
Shutdown scheduled for Thu 2026-12-10 14:19:01 UTC, use 'shutdown -c' to cancel.
# shutdown -c
# shutdown --show
No scheduled shutdown.
```

| 目的 | コマンド |
| --- | --- |
| 今すぐ再起動 | `shutdown -r now` / `systemctl reboot` / `reboot` |
| 10分後に電源断 | `shutdown -h +10`（`-h` は `--poweroff` と同じ） |
| 予約の取り消し | `shutdown -c` |
| 本当には止めず、警告だけ配る | `shutdown -k` |

> **引っかけ**：`halt` は電源を切らない。`shutdown -h` の `-h` は「halt」の略だが、systemd の `shutdown` では **`-h` は `--poweroff` と同じ**（`-H` が halt）。「halt = 電源断」と思い込むと誤る。

---

## 6. ディストリビューションの選び方

試験範囲は特定のディストリビューションに偏らない（「Linuxのすべてのディストリビューションに共通」の知識が前提）が、実際には **Debian 系**と **RPM 系**の2系統を対で覚える。

| 系統 | 代表例 | パッケージ形式 | 高レベルのツール | この教材の試験範囲 |
| --- | --- | --- | --- | --- |
| Debian 系 | Debian、Ubuntu | `.deb` | `apt`、低レベルは `dpkg` | 1.05.1 |
| RPM 系 | RHEL、AlmaLinux、Rocky Linux、Fedora | `.rpm` | `dnf`、低レベルは `rpm` | 1.05.2 |

選ぶ視点は、**使うソフト・サポート期間・社内の標準・クラウドで用意されているイメージ**。試験では「Debian 系／RPM 系のどちらの話か」を判別できることが先に問われる。

---

## 7. UEFI/BIOS とブートメディアの優先順位

PC やサーバーは電源を入れると、まず **ファームウェア**（BIOS または UEFI）が起動し、**どの装置から OS を読み込むか**を、設定された優先順位に従って探す。インストールは ISO イメージを書き込んだ USB メモリや DVD、仮想マシンの仮想 CD から始めるので、**ブートメディアを内蔵ディスクより先に**する必要がある。

| 項目 | BIOS（レガシー） | UEFI |
| --- | --- | --- |
| 起動の入口 | ディスク先頭の MBR | **ESP（EFI System Partition）** の中の EFI プログラム |
| パーティション形式 | 主に MBR | 主に GPT |
| 設定の出し方 | 起動直後に所定のキー（機種ごとに違う）で設定画面を開く | 同様。メーカー固有のブートメニューキーもある |

ESP とパーティション形式は 1.06.2 で扱う。この章で押さえるのは、**インストール後は内蔵ディスクを優先に戻す（そうしないと毎回インストーラーが起動する）**という運用の点。

---

## 8. インストーラーで決める項目

どのディストリビューションのインストーラーも、おおむね次を決める。

| 決める項目 | 内容・選び方 |
| --- | --- |
| インストール形態（GUI/CLI） | デスクトップを入れるか、コマンドラインだけのサーバーにするか。サーバー用途では CLI のほうが小さく、攻撃面も狭い |
| パッケージグループ | まとめて入れるソフトの束。下の表 |
| パーティション分割 | 基本は **`/`（ルート）と swap**。`/home` `/var` を分ける設計は 1.06.2 |
| 言語・地域・タイムゾーン | 表示言語、キーボード、タイムゾーン（日本なら Asia/Tokyo） |
| ネットワークの初期設定 | DHCP か固定 IP か、ホスト名 |
| ユーザー作成とパスワード | 管理者ユーザーと、必要なら root のパスワード |

パッケージグループの名前は系統で違う。**Debian 系は tasksel の「タスク」**、**RPM 系は dnf の「環境グループ」**。

| 系統 | 仕組み | 例 |
| --- | --- | --- |
| Debian | インストーラーの最後に `tasksel` が出す選択肢（デスクトップ環境、SSH サーバー、標準システムユーティリティなど）。**既定のデスクトップは GNOME** と公式の手引きにある | Debian desktop environment、SSH server、standard system utilities |
| AlmaLinux / RHEL 系 | `dnf group list` に **環境グループ**（Environment Groups）が出る | Server with GUI、Server、Minimal Install、Workstation、Virtualization Host、Custom Operating System |

AlmaLinux 10 での実際の出力（抜粋）。

```console
# dnf group list
Available Environment Groups:
   Server with GUI
   Server
   Minimal Install
   Workstation
   Virtualization Host
   Custom Operating System
```

サーバー用途の目安は `Minimal Install`（最小）か `Server`。`dnf group info` では、`Minimal Install` の必須グループは `Core` だけ、`Server` の必須グループは `Container Management`・`Core`・`Hardware Support`・`Headless Management`・`Server product core`・`Standard` で、`Server` のほうが多い。GUI を入れた `Server with GUI` や `Workstation` はデスクトップ用途。**Minimal Install では起動ターゲットが `multi-user.target`**（テキストモード）になり、GUI を入れると `graphical.target` になる（1.02.1）。

> **引っかけ**：パッケージグループは **後からでも追加できる**。インストール時に GUI を入れなかったからといって、GUI が一生使えないわけではない。入れ直しも不要。

---

## 9. インストール後の基本確認：`uname`、`lsblk`

| コマンド | 確認できること | よく使うオプション |
| --- | --- | --- |
| `uname` | カーネル情報 | `-r` カーネルのバージョン、`-m` ハードウェア（`x86_64` など）、`-s` カーネル名、`-n` ホスト名、`-a` 全部 |
| `lsblk` | ブロックデバイス（ディスクとパーティション）の一覧と、**マウント先** | `-f` ファイルシステムの種類・ラベル・UUID、`-o 列名` 表示列の指定 |

```console
$ uname -s -r -m
Linux 6.18.58.1-microsoft-standard-WSL2 x86_64
$ uname -n
host
```

`lsblk` の出力はディスクの接続状況で決まる。WSL2 上のコンテナで取ったものを示す（実機では `sda1` `sda2` のようにパーティションが `└─` で続き、`MOUNTPOINTS` に `/` や `/boot` などが並ぶ）。

```console
$ lsblk -o NAME,SIZE,TYPE,MOUNTPOINTS
NAME   SIZE TYPE MOUNTPOINTS
sda  722.9M disk
sdb   97.4M disk
sdc     64G disk [SWAP]
```

`lsblk` は root でなくても使える。`TYPE` には `disk`、`part`（パーティション）、`lvm`（LVM の論理ボリューム）、`rom` などが出る。LVM は 1.06.2。

---

## 10. ホスト名：`/etc/hostname` と `hostnamectl`

ホスト名には3種類ある。

| 種類 | 意味 |
| --- | --- |
| static（静的） | 管理者が設定した名前。**`/etc/hostname` に保存**される。再起動しても残る |
| transient（一時的） | DHCP などネットワーク設定から受け取る仮の名前。static が設定されていれば使われない |
| pretty（表示用） | 日本語や空白も使える自由な名前。表示用 |

static と transient は、ドメイン名で使える文字に限られ、**最大64文字**。確認と設定は `hostnamectl`。

| 操作 | コマンド |
| --- | --- |
| 現在の状態を見る | `hostnamectl`（`status`） |
| 静的ホスト名だけを見る | `hostnamectl --static` |
| ホスト名を設定する | `hostnamectl set-hostname host01`（`/etc/hostname` が書き換わる） |
| 古いやり方 | `hostname`（表示のみ、または再起動で消える設定）、`/etc/hostname` を直接編集して再起動 |

Debian 系も RHEL 系も、**ホスト名は `/etc/hostname`** に書く（古い RHEL 6 系の `/etc/sysconfig/network` は使わない）。`/etc/hosts` は名前と IP アドレスの対応表、`/etc/machine-id` はマシン固有の ID で、どちらもホスト名の保存先ではない（`hostname(5)`）。

---

## 11. デスクトップの2つの世代：X11 と Wayland

Linux の GUI は、長く **X Window System（X11）** が土台だった。**Wayland** はその後継にあたる新しい仕組みで、現行の主要なデスクトップ環境は Wayland のセッションで動く。

| | X11 | Wayland |
| --- | --- | --- |
| 画面の管理役 | **X サーバー**（Xorg）。ウィンドウマネージャーやコンポジタとは別プログラム | **コンポジタ**（画面合成と入力処理を1つで担う）が表示サーバーを兼ねる |
| クライアントのつなぎ方 | 環境変数 **`DISPLAY`**（例 `:0`）が指す X サーバーに接続 | 環境変数 **`WAYLAND_DISPLAY`**（例 `wayland-0`）が指す **ソケット**に接続 |
| 通信路 | ネットワーク越しにも使える設計（X のリモート表示） | **UNIX ドメインソケット**（同じ機械の中） |
| 代表的な実装 | Xorg | GNOME の Mutter、KDE Plasma の KWin など（デスクトップ環境が組み込む） |

Wayland の通信路は、公式の文書に「UNIX ドメインのストリームソケットで、エンドポイントは通常 `wayland-0` という名前で、`WAYLAND_DISPLAY` で変えられる」とある。

---

## 12. ディスプレイマネージャ：GDM と SDDM

**ディスプレイマネージャ**は、グラフィカルなログイン画面を出し、**ユーザー認証とログインセッションの開始**をするプログラム。

| ディスプレイマネージャ | 組み合わせるデスクトップ | 備考 |
| --- | --- | --- |
| **GDM** | **GNOME** | Debian では `gdm3` パッケージ |
| **SDDM** | **KDE Plasma** | Debian では `sddm` パッケージ |

ログイン画面で **セッションの種類**（Wayland か X11 か）を選べる構成が多い。どちらが既定かはデスクトップ環境とディストリビューションの版による。

`graphical.target`（1.02.1）が既定のシステムでは、起動するとディスプレイマネージャのサービスが立ち上がり、ログイン画面が出る。`multi-user.target` ではディスプレイマネージャは起動しない。

---

## 13. デスクトップ環境：GNOME と KDE Plasma

| デスクトップ環境 | Wayland コンポジタ | ディスプレイマネージャ | 特徴 |
| --- | --- | --- | --- |
| **GNOME** | GNOME Shell（Mutter） | GDM | Debian の既定。RHEL 系の標準 |
| **KDE Plasma** | KWin | SDDM | 設定項目が多い |

試験で聞かれるのは「**GNOME と KDE Plasma は、それぞれ Wayland セッションで GUI 環境を提供できる**」という関係。個別の操作手順は範囲外。

---

## 14. XWayland：古い X11 アプリを Wayland で動かす

Wayland のセッションでも、**X11 専用に作られた古いアプリケーション**を動かしたい。そのために Wayland コンポジタが **XWayland** を起動する。XWayland は **X サーバーであると同時に Wayland のクライアント**で、旧来の X クライアントと Wayland サーバーとの間の中継役を果たす（`Xwayland(1)`）。通常は Wayland サーバーが自動で起動し、アプリのウィンドウは他の Wayland ウィンドウと同じように並ぶ。

つまり Wayland のデスクトップでは、**ネイティブな Wayland アプリと、XWayland 経由の X11 アプリが同居する**。

---

## 15. 出力先を決める環境変数：`WAYLAND_DISPLAY` と `DISPLAY`

GUI アプリは起動時に、この2つの環境変数を見て **どこへ描くか**を決める。Wayland セッションの手元端末で実際に取った値。

```console
$ echo "WAYLAND_DISPLAY=$WAYLAND_DISPLAY DISPLAY=$DISPLAY"
WAYLAND_DISPLAY=wayland-0 DISPLAY=:0
```

| 変数 | 値の意味 | 意味するもの |
| --- | --- | --- |
| `WAYLAND_DISPLAY` | `wayland-0` | Wayland のソケット名。設定されていれば Wayland のセッション |
| `DISPLAY` | `:0` | X のディスプレイ番号 `0`。**Wayland セッションでも、XWayland が提供する X 用に設定される** |

> **引っかけ**：Wayland セッションでも `DISPLAY` が設定されているのは正常で、XWayland 経由の X11 アプリ用。`DISPLAY` が空でなくても、そのデスクトップが X11 とは限らない。判別は `WAYLAND_DISPLAY` が設定されているか（またはセッションの種類を示す `XDG_SESSION_TYPE`）で行う。
>
> **引っかけ**：X11 時代の `xhost` や `xauth`（X サーバーへのアクセス制御）や、`/etc/X11/xorg.conf` による設定は、Wayland のネイティブなアプリには効かない。この教材の範囲（Version 11.0）では、X11 の設定ファイルを書く作業は項目に挙がっておらず、Wayland の利用が中心になっている。

---

## 16. 判断の型（まとめ）

| 状況 | まず疑う答え |
| --- | --- |
| 応答しなくなった SSH を抜けたい | `~.`（行頭で） |
| `logout` が「not login shell」と言う | `exit` を使う |
| 電源まで切りたい | `poweroff`（`halt` は電源が入ったまま） |
| 30分後に再起動する予約を取り消したい | `shutdown -c` |
| `ssh` でポートを指定 | `-p`（`scp` は `-P`） |
| RPM 系で GUI なしのサーバーを作る | 環境グループ `Minimal Install` か `Server` |
| ホスト名を永続的に変える | `hostnamectl set-hostname`（実体は `/etc/hostname`） |
| Wayland か X11 か判別 | `WAYLAND_DISPLAY` の有無（`DISPLAY` は Wayland でも立つ） |
| 古い X11 アプリが Wayland で動く理由 | **XWayland**（X サーバー兼 Wayland クライアント） |

---

## 〔補足〕LPIC-1（101-500）のみで問われる点（カードにしない）

この主題に当たる範囲で、LinuC の項目に名前が無く LPIC-1 の目標にだけ挙がるものは次のとおり。LinuC の範囲外なので、問題には使わない。

- **SysV init と runlevel**（`/etc/inittab`、`telinit`、`runlevel`、`/etc/init.d/`）。LinuC 11.0 は systemd のターゲットだけを扱う（1.02.1）。
- **X11 の設定と起動**（`/etc/X11/xorg.conf`、`xhost`、`xauth`）。LinuC 11.0 は Wayland が中心。
- **アクセシビリティ**（スクリーンリーダー、拡大鏡、スティッキーキー）。

---

## 事実 → 根拠

| 事実 | 根拠 |
| --- | --- |
| `ssh` の `-i` は秘密鍵、`-p` はポート、`-l` はログイン名 | `ssh(1)`（Debian 13、OpenSSH 10.0p2）。実機で `-i -p` の接続を確認 |
| `~.` は SSH 接続を切る | `ssh(1)` の ESCAPE CHARACTERS の節（`~.  Disconnect.`） |
| `logout` はログインシェルでしか使えない | `bash -c logout` の実出力 `not login shell: use 'exit'`（Debian 13、bash 5.2）。`bash(1)` の `logout` |
| `^D` は EOF。`IGNOREEOF` で終了回数を変えられる | `bash(1)` の `IGNOREEOF` |
| `reboot` `halt` `poweroff` `shutdown` は `systemctl` へのシンボリックリンク | `ls -l /usr/sbin/reboot` などの実出力（Debian 13）。`systemctl(1)` |
| `halt` は電源を入れたまま OS を止める。電源断は `poweroff` | `systemctl(1)` の `halt` の項（`leaving the hardware powered on. Use systemctl poweroff ...`） |
| `shutdown +30` と `--show` `-c` の動作 | 実出力（Debian 13、systemd 257）。`shutdown(8)` |
| 時刻を省いた `shutdown` は `+1`、`/run/nologin` は停止の5分前に作られる | `shutdown(8)`（再確認で追記。初稿は「予約中」と書いていた） |
| `shutdown -h` は `--poweroff` と同じ、`-H` が halt | `shutdown --help` の実出力（`-h  Equivalent to --poweroff, overridden by --halt`） |
| Debian のインストーラーは tasksel でタスクを選び、既定のデスクトップは GNOME | https://www.debian.org/releases/stable/amd64/ch06s03.en.html |
| AlmaLinux 10 の環境グループ（Server with GUI、Server、Minimal Install、Workstation、Virtualization Host、Custom Operating System） | `dnf group list` の実出力（AlmaLinux 10.3、dnf 4.20.0）。`dnf(8)` |
| `uname` の `-s -r -m -n`、`lsblk` の `-f -o` | `uname(1)`、`lsblk(8)`（実出力 Debian 13） |
| ホスト名の3種類（static/transient/pretty）と64文字の制限、`hostnamectl set-hostname` で変更 | `hostnamectl(1)`。実機の `hostnamectl set-hostname` はコンテナのファイルが固定されていて実行不可（`Device or resource busy`）のため、man ページに拠る |
| Wayland の通信は UNIX ドメインのストリームソケットで、名前は通常 `wayland-0`、`WAYLAND_DISPLAY` で変更 | https://wayland.freedesktop.org/docs/html/ch04.html（Wire Format） |
| XWayland は X サーバーかつ Wayland クライアントで、旧来の X クライアントとの中継役 | `Xwayland(1)`（Debian 13 の xwayland パッケージ） |
| GDM は GNOME、SDDM は KDE Plasma のディスプレイマネージャ | Debian の `gdm3` `sddm` パッケージの説明（`apt-cache show`）。デスクトップ環境との組み合わせは各プロジェクトの公式ドキュメントによる一般的な構成 |
| `/etc/hostname` がホスト名の設定ファイル | `hostname(5)`（Debian 13、systemd 257）。再確認で追記 |
| `scp` の `-P` はポート、`-l` は帯域（Kbit/s）、`-i` は秘密鍵、`-p` は時刻・モードの保存 | `scp(1)`（Debian 13）。再確認で追記 |
| 手元の Wayland セッションの `WAYLAND_DISPLAY=wayland-0` と `DISPLAY=:0` | 手元の端末での実出力（読み取りのみ） |
| 〔再確認 2026-12-11〕`ssh -i -p -l`、`scp -P`（`-p` は時刻保存）、`~.`、`shutdown` の既定が `-P`・`-h`・`-k`・`-c`、`hostnamectl` の 64 文字、`IGNOREEOF`、AlmaLinux 10 でも `reboot` `halt` `poweroff` `shutdown` が `systemctl` へのリンク、`dnf group list` の環境グループ | Debian 13 の man ページ（ssh scp shutdown systemctl hostnamectl bash）の本文と、AlmaLinux 10.3（イメージ digest `sha256:ccf2…7375`）の `ls -l`・`dnf group list` の実出力。Debian 13 は `docker.io/library/debian` の digest `sha256:a64d…cab`。誤りは「`/run/nologin` は予約中」（正しくは停止の5分前）の1件 |
| **カード検証 2026-12-11**：`dnf group info "Minimal Install"` の Mandatory Groups は `Core` のみ、`dnf group info Server` は上記の6つ | 実出力（AlmaLinux 10.3、`docker.io/library/almalinux@sha256:ccf2…7375`） |
