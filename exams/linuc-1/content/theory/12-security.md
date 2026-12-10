---
title: 1.12 セキュリティ（ローカル・ネットワークサービス・暗号化と公開鍵認証）
order: 12
field: 1.12 セキュリティ
desc: shadow パスワードと passwd/chage/usermod・login.defs と /etc/nologin・TMOUT・who/w/last・ulimit・su/sudo/visudo・ss/nmap/lsof/fuser・firewalld と ufw・公開鍵暗号・ssh-keygen/ssh-agent/ssh-add・ssh_config・authorized_keys/known_hosts・ポート転送・GnuPG
---

# 1.12 セキュリティ

102試験の主題1.12（重要度の小計 **12**）。項目は 1.12.1「ローカルセキュリティの管理」（重要度4）、1.12.2「ネットワークサービスの保護」（4）、1.12.3「暗号化と公開鍵認証の利用」（4）。
**`chage` の各項目の意味と `/etc/shadow` の対応**、**`sudo` の書式と `visudo`**、**`ss` `nmap` `lsof` `fuser` の使い分け**、**firewalld の実行時設定と永続設定の区別（`--permanent` と `--reload`）**、**`ufw` の基本**、**`ssh-keygen` から `authorized_keys` までの流れとファイルの権限**、**ポート転送の3種類**、**GnuPG の公開鍵・秘密鍵の使い分け**が中心になる。

| 項目 | 内容 | 節 |
| --- | --- | --- |
| 1.12.1 | シャドウパスワード（`/etc/passwd` `/etc/shadow`） | 1 |
| 1.12.1 | パスワードエージングとロック（`passwd` `usermod` `chage` `/etc/login.defs` `/etc/nologin` `TMOUT`） | 2〜4 |
| 1.12.1 | ログイン状況の把握（`who` `w` `last`） | 5 |
| 1.12.1 | 資源の制限（`ulimit`） | 6 |
| 1.12.1 | 管理者権限の委譲（`visudo` `su` `sudo` `/etc/sudoers` `/etc/sudoers.d/`） | 7 |
| 1.12.2 | 開いているポートの確認（`ss` `nmap` `lsof` `fuser`）、不要なサービスの停止（`systemctl`） | 9・10 |
| 1.12.2 | ファイアウォール（`firewalld` `firewall-cmd` `ufw`） | 11・12 |
| 1.12.3 | 公開鍵暗号、OpenSSH（`ssh-keygen` `ssh-agent` `ssh-add` `ssh_config` `authorized_keys` `known_hosts` `ssh-copy-id`）、鍵の種類（`rsa` `ecdsa` `ed25519`） | 14〜16 |
| 1.12.3 | SSH ポート転送 | 17 |
| 1.12.3 | GnuPG（`gpg` `gpg-agent` `~/.gnupg/`） | 18 |

実機の出力は **Debian 13 のコンテナ**（systemd が PID 1。OpenSSH 10.0p2、sudo 1.9.16、GnuPG 2.4.7）で取り、RPM 系の既定値は **AlmaLinux 10.3 のコンテナ**（OpenSSH 9.9p1、sudo 1.9.17p2、GnuPG 2.4.5）で確かめた。使ったユーザー・ホスト名・アドレスは `user` `example.com` `192.0.2.0/24` などの文書用の値に置き換えている。**firewalld のデーモンはコンテナの中で応答を得られず**（後述）、`firewall-cmd` の実行時の動作は man ページによる。

---

## 1. シャドウパスワード

昔は暗号化したパスワードを `/etc/passwd` に置いたが、`/etc/passwd` は **全ユーザーが読める**（ユーザー名と UID の対応を引くため）ので、ハッシュを **`/etc/shadow`（root だけが読める）** へ分けた。これが**シャドウパスワード**。

```console
$ ls -l /etc/passwd /etc/shadow
-rw-r--r-- 1 root root   ... /etc/passwd
-rw-r----- 1 root shadow ... /etc/shadow
```

| | `/etc/passwd`（7項目） | `/etc/shadow`（9項目） |
| --- | --- | --- |
| 権限 | **誰でも読める** | **root のみ**（Debian は `root:shadow` の `0640`） |
| パスワード欄 | **`x`**（「shadow を見よ」の印） | **ハッシュ**、`!`（ロック）、`*`（パスワードでは入れない） |
| 内容 | ユーザー名・UID・GID・コメント・ホーム・シェル | ユーザー名・ハッシュ・**最終変更日**・最短日数・最長日数・警告日数・猶予日数・失効日 |

実機（作ったばかりのユーザー `sec1`）。

```console
# grep '^sec1' /etc/passwd
sec1:x:3001:3001::/home/sec1:/bin/bash
# grep '^sec1' /etc/shadow            # ハッシュは $HASH に置換
sec1:$HASH:20797:0:99999:7:::
```

`shadow` の項目（`shadow(5)`）。

| # | 項目 | 実機の値 | 意味 |
| ---: | --- | --- | --- |
| 1 | ユーザー名 | `sec1` | |
| 2 | **ハッシュ** | `$y$...`（yescrypt） | **先頭が `!` ならロック**。`*` や `!` だけならパスワードでは入れない |
| 3 | **最終変更日** | `20797` | **1970-01-01 からの日数**。**`0` は「次のログインで変更を強制」**。空は「エージング機能なし」 |
| 4 | 最短日数 | `0` | **変更してから何日は再変更できないか** |
| 5 | **最長日数** | `99999` | **何日で期限切れか**（`99999` は事実上無期限） |
| 6 | 警告日数 | `7` | **期限の何日前から警告するか** |
| 7 | 猶予日数 | （空） | 期限切れ後に **何日までは変更すれば入れるか**。過ぎるとロック |
| 8 | 失効日 | （空） | **アカウントが使えなくなる日**（1970-01-01 からの日数） |
| 9 | 予約 | （空） | |

`date +%s` を 86400 で割った値（実機で `20797`）が「今日の日数」。`passwd` でパスワードを作ったばかりなので項目3と一致している。

ハッシュ欄の先頭の `$y$`（yescrypt）は **ENCRYPT_METHOD の既定**（Debian 13・AlmaLinux 10 ともに `/etc/login.defs` が `ENCRYPT_METHOD YESCRYPT`、実機）。`$6$` は SHA-512、`$5$` は SHA-256、`$1$` は MD5 で古い。

> **引っかけ**：`/etc/passwd` の第2欄の **`x` はパスワードそのものではなく「shadow を見よ」という印**。`x` を `!` と取り違えない。
> **引っかけ**：`shadow` の日付は **日付ではなく「1970-01-01 からの日数」**（`chage -l` が日付に直して表示する）。

---

## 2. パスワードとアカウントの制御：`passwd`、`usermod`、`chage`

### `passwd`

| コマンド | 意味 |
| --- | --- |
| `passwd`（`passwd ユーザー`） | **パスワードを変更**（一般ユーザーは自分だけ。root は全員） |
| **`passwd -l ユーザー`** | **ロック**（ハッシュ欄の先頭に `!` を付ける） |
| **`passwd -u ユーザー`** | **ロック解除** |
| `passwd -e ユーザー` | **直ちに期限切れ**（次のログインで変更を強制。最終変更日を 0 にする） |
| `passwd -S ユーザー` | **状態の表示** |
| `passwd -n 日 -x 日 -w 日 -i 日` | **最短・最長・警告・猶予**（`chage` の `-m -M -W -I` と同じ） |
| `passwd -d ユーザー` | **パスワードを空にする**（パスワード無しで入れる状態になるので危険） |

```console
# passwd -S sec1
sec1 P 1970-01-01 7 90 14 5
# passwd -l sec1
passwd: password changed.
# passwd -S sec1
sec1 L 1970-01-01 7 90 14 5
# grep '^sec1' /etc/shadow | cut -c1-9
sec1:!$y$
# passwd -u sec1
passwd: password changed.
```

`passwd -S` の7項目：**ユーザー名・状態（`P` 使える／`L` ロック／`NP` パスワード無し）・最終変更日・最短・最長・警告・猶予**。ロックするとハッシュの先頭に **`!` が付くだけ**で、ハッシュ自体は残る（解除すると元に戻る）。

### `chage`

**パスワードエージング（期限）を表示・設定**する。

| オプション | 意味 | `shadow` の項目 |
| --- | --- | --- |
| **`-l`** | **一覧表示**（日付で見せる） | |
| **`-d 日付`** | **最終変更日**（`0` で次回に変更を強制。`YYYY-MM-DD` も可） | 3 |
| **`-m 日`** | **最短日数** | 4 |
| **`-M 日`** | **最長日数** | 5 |
| **`-W 日`** | **警告日数** | 6 |
| **`-I 日`** | **猶予日数**（`-1` で無効） | 7 |
| **`-E 日付`** | **アカウントの失効日**（`-1` で無期限） | 8 |

```console
# chage -l sec1
Last password change					: Dec 10, 2026
Password expires					: never
Password inactive					: never
Account expires						: never
Minimum number of days between password change		: 0
Maximum number of days between password change		: 99999
Number of days of warning before password expires	: 7
# chage -M 90 -m 7 -W 14 -I 5 -E 2027-12-31 sec1
# chage -l sec1
Last password change					: Dec 10, 2026
Password expires					: Mar 10, 2027
Password inactive					: Mar 15, 2027
Account expires						: Dec 31, 2027
Minimum number of days between password change		: 7
Maximum number of days between password change		: 90
Number of days of warning before password expires	: 14
# grep '^sec1' /etc/shadow | sed 's/:\$[^:]*:/:$H:/'
sec1:$H:20797:7:90:14:5:21183:
```

**`Password expires` は「最終変更日 + 最長日数」**（2026-12-10 + 90日 = 2027-03-10）、**`Password inactive` は「期限 + 猶予日数」**（2027-03-10 + 5日 = 2027-03-15）。`Account expires` は **パスワードとは別の期限**で、過ぎるとパスワードが正しくても入れない。

```console
# chage -d 0 sec1
# chage -l sec1 | head -2
Last password change					: password must be changed
Password expires					: password must be changed
# usermod -e 2020-01-01 sec1
# su -l sec1 -c id
Your account has expired; please contact your system administrator.
su: Authentication failure
```

### `usermod` の関連オプション

| コマンド | 意味 |
| --- | --- |
| **`usermod -L ユーザー`** | **ロック**（`passwd -l` と同じ。ハッシュ欄に `!`） |
| **`usermod -U ユーザー`** | ロック解除 |
| **`usermod -e 日付 ユーザー`**（空文字 `''` で無期限） | **アカウントの失効日**（`chage -E` と同じ） |
| **`usermod -f 日数 ユーザー`**（`-1` で無効） | **猶予日数**（`chage -I`） |
| `usermod -s /usr/sbin/nologin ユーザー` | **ログインシェルを変更** |

> **引っかけ**：**`passwd -l` / `usermod -L` はパスワード認証だけを止める**。**公開鍵認証では入れてしまう**（実機：Debian 13 の sshd〔`UsePAM yes`〕で、`usermod -L` と `passwd -l` のどちらのあとも鍵でのログインが成功した）。**アカウントごと止めるのは `chage -E 0`**（失効日を過去にする。同じ実験で鍵でも拒否された）か、シェルを `nologin` にする。
> **引っかけ**：`chage -d 0` は **パスワードの期限切れ扱い**で、**アカウントの期限（`-E`）とは別物**。
> **引っかけ**：`passwd -x`（最長）と `passwd -n`（最短）は **`chage -M` と `-m`**。向きを取り違えやすい（`x` = maximum、`n` = minimum）。

---

## 3. 新しいユーザーの既定値と、ログインの拒否

### `/etc/login.defs`

**新しいユーザーを作るとき**の既定値と、ログインに関する規則を定める。実機（Debian 13）：

```console
# grep -E '^(PASS_|LOGIN_|ENCRYPT|UMASK)' /etc/login.defs
PASS_MAX_DAYS	99999
PASS_MIN_DAYS	0
PASS_WARN_AGE	7
LOGIN_RETRIES		5
LOGIN_TIMEOUT		60
ENCRYPT_METHOD YESCRYPT
```

AlmaLinux 10 では `UMASK 022`、`PASS_MAX_DAYS 99999`、`PASS_MIN_DAYS 0`、`PASS_MIN_LEN 8`、`PASS_WARN_AGE 7`、`ENCRYPT_METHOD YESCRYPT`（実機）。

| 項目 | 意味 |
| --- | --- |
| `PASS_MAX_DAYS` `PASS_MIN_DAYS` `PASS_WARN_AGE` | **新しいユーザーに設定する**パスワード期限の既定値 |
| `LOGIN_RETRIES` `LOGIN_TIMEOUT` | ログインの再試行回数と、パスワード入力の制限時間（秒） |
| `ENCRYPT_METHOD` | ハッシュの方式 |
| `UMASK` | 新しいユーザーの umask（ホームの作成権限） |

**`/etc/login.defs` を変えても、すでにあるユーザーには効かない**。実機で `PASS_MAX_DAYS` を 45 にして新しいユーザー `sec2` を作ると、`sec2` の最長日数は `45`、既存の `sec1` は `chage -M` で入れた `60` のまま変わらなかった。

> **引っかけ**：`login.defs` の `PASS_MAX_DAYS` は **既存ユーザーに遡って適用されない**。既存ユーザーは `chage -M` で直す。

### ログインを拒否する2つの方法

| 方法 | 内容 | 効く範囲 |
| --- | --- | --- |
| **ログインシェルを `nologin` にする**（`usermod -s /usr/sbin/nologin`） | シェルを起動せず、**メッセージを出して終了**（終了状態は 1） | **そのユーザーだけ**。**サービス用ユーザーの標準** |
| **`/etc/nologin` ファイルを作る** | **root 以外のログインを全員拒否**（メンテナンス用） | **全ユーザー**（`login` と `sshd` の PAM が確認） |

```console
# usermod -s /usr/sbin/nologin sec1
# su -l sec1 -c id
This account is currently not available.
# echo 'maintenance until 12:00' > /etc/nologin
$ ssh -p 2222 user@127.0.0.1 'echo logged in'     # sshd に公開鍵で入ろうとした
maintenance until 12:00

Connection closed by 127.0.0.1 port 2222
# rm /etc/nologin
```

`/etc/nologin` の **中身がログイン拒否のときに表示される**。**ファイルを消せばすぐ戻る**（再起動不要）。

シェルのパスは Debian 13 でも AlmaLinux 10 でも **`/usr/sbin/nologin`**（実機：AlmaLinux 10 の `bin` や `nobody` の `/etc/passwd` の行が `/usr/sbin/nologin`。AlmaLinux 10 は `/sbin` が `usr/sbin` へのリンクなので `/sbin/nologin` でも同じ）。古い資料では `/sbin/nologin` と書かれる。`/etc/shells` に載っていないシェルは `chsh` で選べない。

> **引っかけ**：**`su -l` は `/etc/nologin` を見ない**。実機（Debian 13）で `/etc/nologin` があっても `su -l sec1 -c id` は成功した（`/etc/pam.d/su-l` に `pam_nologin` が無いため）。止まるのは **`login`（コンソール）と `sshd`**（AlmaLinux 10 の実機：`/etc/pam.d/sshd` と `/etc/pam.d/login` に `pam_nologin.so`）。
> **引っかけ**：**`/etc/nologin` で root は拒否されない**（実機：`/etc/nologin` があるとき、一般ユーザーの鍵でのログインは拒否され、root は ssh で入れた）。
> **引っかけ**：`/etc/nologin`（ファイル）と `/usr/sbin/nologin`（コマンド＝ログインシェル）は **別物**。名前が同じだが、前者は **全員を止める印**、後者は **1ユーザーのシェル**。

---

## 4. 自動ログアウト：`TMOUT`

**`TMOUT` に秒数を入れると、入力が無い状態がその秒数続いたシェルが自動で終了する**（bash の変数）。

```console
$ TMOUT=2
$ （2秒入力しない）
timed out waiting for input: auto-logout
```

実機（対話的な bash に `TMOUT=2` と入れて放置すると `timed out waiting for input: auto-logout` で終了した）。**`read` コマンドも `TMOUT` の影響を受け**、`read` が時間切れになると終了状態 **142**（128 + SIGALRM の 14）で返る。

**全ユーザーに適用するには `/etc/profile`（または `/etc/profile.d/*.sh`）に書き、`readonly` にして変更を防ぐ**。

```bash
# /etc/profile.d/autologout.sh
readonly TMOUT=600
export TMOUT
```

`readonly TMOUT=5` の後で `TMOUT=100` と書くと **`TMOUT: readonly variable`** で拒否された（実機）。

> **引っかけ**：**`TMOUT` は対話的なシェルの入力待ちに効く**。実行中のコマンド（`sleep` など）には効かず、**ssh の接続維持（`ClientAliveInterval`）とは別**。
> **引っかけ**：ユーザーが **自分で `TMOUT=0` と打てば無効にできる**。止めるには **`readonly`** にする。

---

## 5. ログイン状況：`who`、`w`、`last`

| コマンド | 意味 |
| --- | --- |
| **`who`** | **今ログインしているユーザー**（ユーザー・端末・ログイン時刻・接続元） |
| `who -a`（`-b` `-r` `-q` `-H`） | 全情報（`-a`）、**起動時刻**（`-b`）、ランレベル（`-r`）、**ユーザー数**（`-q`）、見出し付き（`-H`） |
| **`w`** | **ログイン中のユーザーと、何をしているか** + 上段に **起動後の時間と負荷平均** |
| `w ユーザー` | 指定ユーザーだけ |
| **`last`** | **過去のログイン履歴**（新しい順。`/var/log/wtmp` の内容） |
| `last -n 件数`（`last -5`） | 最新の件数 |
| `last reboot` | **再起動の履歴** |
| **`lastb`** | **ログインに失敗した履歴**（`/var/log/btmp`。root のみ） |
| **`lastlog`** | **各ユーザーの最終ログイン** |

```console
$ who -H
NAME     LINE         TIME         COMMENT
user     sshd pts/0   Dec 10 17:56 (127.0.0.1)
$ who -q
user
# users=1
$ w
 17:56:21 up 3 days, 12:18,  1 user,  load average: 0.93, 0.63, 0.82
USER     TTY      FROM             LOGIN@   IDLE   JCPU   PCPU  WHAT
user     pts/0    127.0.0.1        17:56    2.00s  0.00s   ?    sleep 25
$ last -n 2 -F
user     pts/0        127.0.0.1        Thu Dec 10 17:56:19 2026 - still logged in
user                                   Thu Dec 10 17:56:18 2026 - Thu Dec 10 17:56:18 2026  (00:00)
```

`w` の見出し：**`USER`（ユーザー）`TTY`（端末）`FROM`（接続元）`LOGIN@`（ログイン時刻）`IDLE`（無操作の時間）`JCPU`（その端末の全プロセスのCPU時間）`PCPU`（今のプロセスのCPU時間）`WHAT`（実行中のコマンド）**。

| 記録先 | 内容 |
| --- | --- |
| **`/var/run/utmp`**（`/run/utmp`） | **現在のログイン**（`who` `w`） |
| **`/var/log/wtmp`** | **ログインの履歴**（`last`） |
| **`/var/log/btmp`** | **失敗したログイン**（`lastb`） |
| `/var/log/lastlog` | **ユーザー別の最終ログイン**（`lastlog`） |

> **引っかけ（Debian 13 の違い）**：**Debian 13 では `last` が `wtmpdb` パッケージ**（`/usr/bin/last` → `wtmpdb`）で、**`lastlog` は `lastlog2`**。履歴は **`/var/lib/wtmpdb/wtmp.db`**（SQLite）に入る（実機：`dpkg -S $(command -v last)` が `wtmpdb: /usr/bin/last`、`last` コマンドは追加インストールが要った）。**`lastb` はこの環境に無かった**。**AlmaLinux 10 は `util-linux` の `last` `lastb` と、`shadow-utils` の `lastlog`**（実機：`rpm -qf` で確認）。**試験は従来の `wtmp` / `btmp` / `lastlog` の説明で答えて良い**が、Debian 13 の実機では別の名前になる。

---

## 6. 資源の制限：`ulimit`

**シェルとそこから起動するプロセスが使える資源に上限を付ける**（**シェルの組み込みコマンド**）。

```console
$ ulimit -a
core file size              (blocks, -c) 0
file size                   (blocks, -f) unlimited
max locked memory           (kbytes, -l) 65536
max memory size             (kbytes, -m) unlimited
open files                          (-n) 1024
stack size                  (kbytes, -s) 8192
cpu time                   (seconds, -t) unlimited
max user processes                  (-u) 31729
virtual memory              (kbytes, -v) unlimited
```

| オプション | 資源 |
| --- | --- |
| **`-n`** | **開けるファイル数**（open files。既定 1024） |
| **`-u`** | **ユーザーが持てるプロセス数** |
| **`-f`** | **作れるファイルの大きさ**（ブロック。bash は 1024 バイト単位） |
| **`-c`** | **コアダンプの大きさ**（`0` で出さない） |
| **`-v`** | **仮想メモリ**（キロバイト） |
| **`-t`** | **CPU 時間**（秒） |
| `-s` | スタックの大きさ |
| **`-S`** / **`-H`** | **ソフトリミット**／**ハードリミット** |
| `-a` | 一覧 |

**ソフトとハードの関係**（実機）。

```console
$ ulimit -Sn; ulimit -Hn
1024
1048576
$ ulimit -Sn 800        # ソフトを 800 に
$ ulimit -Hn 600        # ハードをソフト未満にしようとして失敗
bash: ulimit: open files: cannot modify limit: Invalid argument
$ ulimit -n 300         # -S/-H を付けないと両方を 300 にする
$ ulimit -Sn; ulimit -Hn
300
300
$ ulimit -Sn 400        # ハードを超えるので失敗
bash: ulimit: open files: cannot modify limit: Invalid argument
```

**ソフトリミット**は **実際に適用される値**で、**一般ユーザーが自分でハードまで上げ下げできる**。**ハードリミット**は **ソフトの上限**で、**一般ユーザーは下げるだけ**（上げられない）。**`-S` も `-H` も付けずに設定すると、両方を同時に変える**（実機：`ulimit -n 300` が `S=300 H=300`）。

```console
$ ulimit -f 1                                   # ファイルサイズを 1 ブロック（1024 バイト）に
$ head -c 4096 /dev/zero > /tmp/big
File size limit exceeded                        # SIGXFSZ で終了（終了状態 153）
$ ls -l /tmp/big
-rw-rw-r-- 1 user user 1024 Dec 10 17:56 /tmp/big
```

```console
$ ulimit -u 30; for i in $(seq 40); do sleep 5 & done
bash: fork: retry: Resource temporarily unavailable
```

### 恒久的な設定：`/etc/security/limits.conf` と `limits.d/`

**ログインのたびに適用する上限**を、**PAM の `pam_limits`** が読む。

```text
# /etc/security/limits.d/50-demo.conf
user  soft  nofile  333
user  hard  nofile  444
@users hard nproc 100
```

| 欄 | 意味 |
| --- | --- |
| 1 | **ユーザー名**、`@グループ`、`*`（全員） |
| 2 | **`soft`** / **`hard`** / `-`（両方） |
| 3 | **項目**（`nofile` 開けるファイル数、`nproc` プロセス数、`core`、`fsize`、`cpu`、`as` など） |
| 4 | 値 |

実機では、この設定を置くと **`su -l user` と `ssh` のログイン**の両方で `ulimit -Sn` が `333`、`-Hn` が `444` になった。

> **引っかけ**：**`limits.conf` は PAM（`pam_limits`）を通るログインに効く**。**systemd のサービスには効かず**、サービスの上限は **ユニットの `LimitNOFILE=`** などで決める（実機：`systemctl show -p LimitNOFILE cron` が `1048576`）。
> **引っかけ**：`ulimit` は **シェル単位**（その子プロセスに引き継がれる）。ほかのシェルや、すでに動いているプロセスには効かない。確認は **`/proc/PID/limits`** か **`prlimit --pid PID`**。
> **引っかけ**：**`ulimit -f` の単位**は bash では **1024 バイト**。`ulimit -a` の表示の `(blocks, -f)` を信じて 512 バイトと思い込まない（実機：`ulimit -f 1` で 1024 バイトで止まった）。

---

## 7. 管理者権限の委譲：`su`、`sudo`、`visudo`

### `su`

**別のユーザーに切り替える**（**そのユーザーのパスワード**が要る。root から切り替えるときは不要）。

| コマンド | 環境変数 | 作業ディレクトリ | 備考 |
| --- | --- | --- | --- |
| **`su ユーザー`** | **元のまま**（`USER` `HOME` の扱いは設定による） | **元のまま** | ログインシェルにならない |
| **`su - ユーザー`**（`-l`） | **ログインし直した環境**（元の変数は消える） | **相手のホーム** | `/etc/profile` などを読む |
| `su -m ユーザー`（`-p`） | **元の環境を保つ**（`HOME` `SHELL` も） | 元のまま | |
| `su -s シェル ユーザー` | | | **シェルを指定** |
| `su -c 'コマンド' ユーザー` | | | **1つだけ実行** |
| `su` | | | **root** へ |

実機（root のホームで、環境変数 `FOO=bar` を設定してから `su`）。

```console
# su sec1 -c 'echo "HOME=$HOME PWD=$PWD USER=$USER FOO=$FOO"'
HOME=/home/sec1 PWD=/root USER=sec1 FOO=bar
# su -l sec1 -c 'echo "HOME=$HOME PWD=$PWD USER=$USER FOO=$FOO"'
HOME=/home/sec1 PWD=/home/sec1 USER=sec1 FOO=
# su -m sec1 -c 'echo "HOME=$HOME PWD=$PWD USER=$USER FOO=$FOO"'
HOME=/root PWD=/root USER= FOO=bar
```

- **`su sec1`**：作業ディレクトリは **元のまま**（`/root`）、`FOO` も残る。ただし **`HOME` と `USER` は相手のもの**に変わる。
- **`su -l sec1`**：**環境が一新**され、**作業ディレクトリは相手のホーム**、**`FOO` は消える**。
- **`su -m sec1`**：**`HOME` も元のまま**（`/root`）。

### `sudo`

**許可されたコマンドを、別のユーザー（既定は root）として実行する**。**自分のパスワード**を入れる（相手のパスワードではない）。設定は **`/etc/sudoers`**（と `/etc/sudoers.d/`）。

| コマンド | 意味 |
| --- | --- |
| `sudo コマンド` | root として実行 |
| **`sudo -u ユーザー コマンド`** | **指定のユーザー**として実行 |
| **`sudo -i`** | **root のログインシェル**（`su -` と同じ環境） |
| **`sudo -s`** | **root のシェル**（環境は元のまま近い） |
| **`sudo -l`**（`-U ユーザー`） | **実行を許されたコマンドの一覧** |
| **`sudo -k`** | **認証の記憶（タイムスタンプ）を消す** |
| `sudo -n` | パスワードを聞かず、要るなら失敗 |
| `sudo -E` | 環境変数を保つ |

実機（`sudo -u sec1` を別ユーザーから）。

```console
$ cd /tmp
$ sudo -u sec1 bash -c 'echo "id=$(id -un) HOME=$HOME PWD=$PWD"'
id=sec1 HOME=/home/sec1 PWD=/tmp
$ sudo -u sec1 -i bash -c 'echo "id=$(id -un) HOME=$HOME PWD=$PWD"'
id=sec1 HOME=/home/sec1 PWD=/home/sec1
$ sudo -u sec1 -s bash -c 'echo "HOME=$HOME PWD=$PWD"'
HOME=/home/sec1 PWD=/tmp
```

**`-i` は作業ディレクトリが相手のホーム**、`-s` と省略形は **元のまま**。

### `/etc/sudoers` の書式

**`誰が ホスト=(実行するユーザー:グループ) コマンド`** の形。

```text
# /etc/sudoers（Debian 13 の既定）
Defaults	env_reset
Defaults	mail_badpass
Defaults	secure_path="/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
Defaults	use_pty
root	ALL=(ALL:ALL) ALL
%sudo	ALL=(ALL:ALL) ALL
@includedir /etc/sudoers.d
```

| 部分 | 意味 |
| --- | --- |
| `root` / **`%sudo`** | **ユーザー名** / **`%` が付くとグループ** |
| 最初の `ALL` | **どのホストで**（ホスト名または `ALL`） |
| **`(ALL:ALL)`** | **どのユーザー:グループとして実行できるか** |
| 最後の `ALL` | **どのコマンドを**（フルパスで指定。`ALL` は全部） |
| `Defaults` | 全体の既定の設定。**`Defaults:ユーザー`** でそのユーザーだけ |
| **`@includedir`**（`#includedir`） | **ディレクトリの中の設定を読む**（`/etc/sudoers.d/`） |

管理者グループの名前は **Debian 系が `sudo`、RPM 系が `wheel`**（実機：Debian 13 は `sudo:x:27:`、AlmaLinux 10 は `wheel:x:10:` と `%wheel ALL=(ALL) ALL`）。

AlmaLinux 10 の `/etc/sudoers` は **`Defaults always_set_home`** や `env_keep` に `LANG` `LC_*` などを加えている（実機）。Debian 13 の `secure_path` は `/usr/local/sbin:...`、AlmaLinux 10 は `/sbin:/bin:/usr/sbin:/usr/bin`。

`/etc/sudoers.d/` に **特定のコマンドだけを許す**例（実機）。

```text
# /etc/sudoers.d/10-op1
op1 ALL=(root) /usr/bin/systemctl status *, /usr/bin/systemctl restart cron
Defaults:op1 timestamp_timeout=0
```

```console
$ sudo systemctl status cron --no-pager        # 許可されている
[sudo] password for op1:
● cron.service - Regular background program processing daemon
$ sudo systemctl stop cron                     # 許可されていない
Sorry, user op1 is not allowed to execute '/usr/bin/systemctl stop cron' as root on host.
# sudo -l -U op1
User op1 may run the following commands on host:
    (root) /usr/bin/systemctl status *, /usr/bin/systemctl restart cron
```

**一覧にないユーザー**が `sudo` を使うと、`op1 is not in the sudoers file.`（実機）。

**パスワードを聞かない**（`NOPASSWD`）：

```text
adm1 ALL=(ALL) NOPASSWD: ALL
```

**`NOPASSWD:` はコマンドの直前、コロン付き**（`NOPASSWD ALL` は文法エラー）。実機：`op1 ALL=(ALL) NOPASSWD ALL` は `syntax error`。

### `visudo`

**`/etc/sudoers` を編集するための専用コマンド**。**保存するときに文法を検査**する。

| 使い方 | 意味 |
| --- | --- |
| **`visudo`** | `/etc/sudoers` を編集（**ロックをかけ、構文検査をしてから保存**） |
| **`visudo -f /etc/sudoers.d/ファイル`** | **別のファイル**を編集 |
| **`visudo -c`** | **検査だけ**（`-f` で特定のファイル） |

```console
# visudo -c
/etc/sudoers: parsed OK
/etc/sudoers.d/10-op1: parsed OK
# echo 'op1 ALL=(ALL) NOPASSWD ALL' > /etc/sudoers.d/99-bad
# visudo -c
/etc/sudoers.d/99-bad:1:24: syntax error
op1 ALL=(ALL) NOPASSWD ALL
                       ^~~
# chmod 644 /etc/sudoers.d/10-op1
# visudo -c
/etc/sudoers.d/10-op1: bad permissions, should be mode 0440
```

> **引っかけ**：**`/etc/sudoers.d/` のファイルの権限は `0440`**。違うと `bad permissions, should be mode 0440` になる（実機）。
> **引っかけ**：**`/etc/sudoers` を普通のエディタで編集してはいけない**。文法を間違えると **`sudo` が一切使えなくなる**。**必ず `visudo`**。
> **引っかけ**：`sudo` は **呼び出したユーザー自身のパスワード**を聞く（`su` は相手のパスワード）。
> **引っかけ**：`sudo` の操作は **ログに残る**。実機（Debian 13）：`journalctl -t sudo` に `adm1 : PWD=/home/adm1 ; USER=root ; COMMAND=/usr/bin/bash ...`、`/var/log/auth.log` にも同じ記録。RPM 系は `/var/log/secure`。
> **引っかけ**：`su` と `sudo -i` は似るが、**`su` は相手のパスワードを共有する**ことになり、**誰が何をしたかの記録が粗い**。`sudo` で **コマンド単位に許可・記録**する方が管理しやすい。

---

## 8. 判断の型（ローカルセキュリティ）

| 状況 | まず疑う答え |
| --- | --- |
| パスワードのハッシュはどこ | `/etc/shadow`（`/etc/passwd` の第2欄は `x`） |
| 90日ごとに変更させたい | `chage -M 90 ユーザー` |
| 次のログインで変更させたい | `chage -d 0`、`passwd -e` |
| アカウントを一時的に止める | `usermod -L` / `passwd -l`（ハッシュに `!`）、完全には `chage -E 0` |
| アカウントの期限を決める | `chage -E 日付`、`usermod -e` |
| パスワードの期限は | 最終変更日 + 最長日数。猶予日数を足すとロック |
| 新規ユーザーの既定値 | `/etc/login.defs`、`/etc/default/useradd`、`/etc/skel/`（既存ユーザーには効かない） |
| サービス用ユーザーのログインを禁止 | シェルを `/usr/sbin/nologin`（古い資料は `/sbin/nologin`） |
| 全員を一時的にログイン禁止 | `/etc/nologin`（root 以外。`login` と `sshd` に効く） |
| 放置したシェルを自動で終了 | `TMOUT=秒`（`readonly`） |
| 今のログインを見る | `who`、`w` |
| ログイン履歴、失敗、最終 | `last`、`lastb`、`lastlog` |
| ユーザーのプロセス数・ファイル数に上限 | `ulimit -u` `-n`（ソフトとハード）、恒久は `/etc/security/limits.conf` |
| 一般ユーザーに特定のコマンドだけ許可 | `/etc/sudoers.d/` に書く（`visudo -f`） |
| sudoers を安全に編集 | `visudo`（`-c` で検査） |
| root として環境ごと入る | `sudo -i`、`su -` |
| 自分に許されたコマンドの確認 | `sudo -l` |

---

## 9. 開いているポートの確認：`ss`、`nmap`、`lsof`、`fuser`

**アタックサーフェス（攻撃対象領域）を減らす**ために、**どのサービスが待ち受けているか**を調べる。

| コマンド | 見る範囲 | 向き |
| --- | --- | --- |
| **`ss`** | **自分のホストの**ソケット | **内側から**（どのプロセスが待ち受けているか） |
| **`lsof`** | **開いているファイルとソケット** | **プロセス側から**（そのプロセスが何を開いているか） |
| **`fuser`** | **そのポート・ファイルを使っているプロセス** | **ポート／ファイル側から** |
| **`nmap`** | **ネットワーク越し**に開いているポートを探す | **外側から**（攻撃者の目で見る） |

### `ss`

| オプション | 意味 |
| --- | --- |
| **`-t`** `-u` | **TCP**、**UDP** |
| **`-l`** | **待ち受け（LISTEN）** のみ |
| **`-n`** | **名前を引かず数値で表示**（ポート番号） |
| **`-p`** | **プロセス**を表示（**他人のプロセスは root でないと出ない**） |
| `-a` | すべての状態 |
| `-s` | 統計 |
| `-H` | 見出しなし |

`ss -tulnp` が定番（**TCP と UDP の待ち受けを、数値で、プロセス付きで**）。

```console
# ss -tulnp
Netid State  Recv-Q Send-Q Local Address:Port  Peer Address:PortProcess
tcp   LISTEN 0      5          127.0.0.1:8000       0.0.0.0:*    users:(("python3",pid=4212,fd=3))
tcp   LISTEN 0      128        127.0.0.1:2222       0.0.0.0:*    users:(("sshd",pid=8192,fd=7))
tcp   LISTEN 0      25         127.0.0.1:10514      0.0.0.0:*    users:(("rsyslogd",pid=7388,fd=5))
tcp   LISTEN 0      128          0.0.0.0:22         0.0.0.0:*    users:(("sshd",pid=45,fd=6))
tcp   LISTEN 0      128             [::]:22            [::]:*    users:(("sshd",pid=45,fd=7))
```

**`Local Address` の読み方**：

| 表示 | 意味 |
| --- | --- |
| **`127.0.0.1:8000`** | **自分自身からだけ**接続できる（外からは届かない） |
| **`0.0.0.0:22`** | **IPv4 のすべてのアドレス**で待ち受け（外から接続できる） |
| **`[::]:22`** | **IPv6 のすべてのアドレス**で待ち受け |
| `192.0.2.10:80` | **そのアドレスのインターフェース**だけ |

**一般ユーザーで実行すると `Process` の列は空**（実機）。

### `nmap`

**ネットワーク越しのポートスキャナー**。**許可のないホストをスキャンしてはいけない**（自分の管理するホストだけ）。

| オプション | 意味 |
| --- | --- |
| `nmap ホスト` | **よく使われる上位1000ポート**を調べる |
| **`-p ポート`**（`-p 22,80` `-p 1-1000` `-p-`） | **ポートを指定**（`-p-` は全 65535 ポート） |
| **`-sT`** | **TCP connect スキャン**（**一般ユーザーでも可**） |
| **`-sS`** | **SYN スキャン**（既定。**root（raw ソケット）が必要**） |
| **`-sU`** | **UDP スキャン**（root が必要） |
| **`-sV`** | **サービスのバージョンを調べる** |
| **`-Pn`** | **ホストの死活確認を省略**（ping を無視するホストでもスキャン） |
| **`-sn`** | **ポートはスキャンせず、ホストが生きているかだけ** |
| `-F` | 高速（上位100ポート） |
| `--top-ports N` | 上位 N ポート |
| `-O` | OS の推定（root が必要） |

実機（コンテナの `127.0.0.1` に対して。コンテナに raw ソケットの権限が無いため `-sT`）。

```console
$ nmap -sT -Pn -p 22,2222,8000,10514,5432 127.0.0.1
PORT      STATE  SERVICE
22/tcp    open   ssh
2222/tcp  open   EtherNetIP-1
5432/tcp  closed postgresql
8000/tcp  open   http-alt
10514/tcp open   unknown
$ nmap -sT -Pn -sV -p 2222 127.0.0.1
PORT     STATE SERVICE VERSION
2222/tcp open  ssh     OpenSSH 10.0p2 Debian 7+deb13u4 (protocol 2.0)
$ nmap -sT -Pn -F 127.0.0.1                   # 上位100ポートだけ
22/tcp   open  ssh
8000/tcp open  http-alt
$ nmap -sT -Pn -p- 127.0.0.1                  # 全ポート
22/tcp    open  ssh
2222/tcp  open  EtherNetIP-1
8000/tcp  open  http-alt
10514/tcp open  unknown
```

- **`STATE`**：**`open`** 待ち受けている、**`closed`** 到達できるが待ち受けていない、**`filtered`**（ファイアウォールが捨てて判別できない。本実機では出なかった）。
- **`SERVICE` はポート番号からの推測**（`2222/tcp` が `EtherNetIP-1` と出たが実体は sshd）。**`-sV` で実際のサービスを調べる**。
- **`-F` は上位100ポートだけ**なので、2222 や 10514 のような**珍しいポートは見落とす**。**全部を調べるのは `-p-`**。

実機で **一般ユーザーが `nmap`（既定の SYN スキャン）や `-sU` を使うと** `Couldn't open a raw socket. Error: Operation not permitted` になった（コンテナに `CAP_NET_RAW` が無いため。通常のホストでは **root が必要**）。

### `lsof` と `fuser`

| コマンド | 意味 |
| --- | --- |
| **`lsof -i`** | **ネットワークの接続**を持つプロセス |
| `lsof -i :2222` | **そのポート** |
| `lsof -i tcp -sTCP:LISTEN -P -n` | **TCP の待ち受けだけ**、ポートと IP を数値のまま |
| `lsof -p PID` | **そのプロセスが開いているファイル** |
| `lsof -u ユーザー` | **そのユーザーのプロセス** |
| `lsof +D ディレクトリ` | **ディレクトリ以下を開いているプロセス** |
| **`fuser -v 22/tcp`**（`fuser -n tcp 22`） | **そのポートを使っているプロセス** |
| `fuser -v ファイル` | **そのファイルを使っているプロセス** |
| **`fuser -k`** | **そのプロセスを kill する**（使うプロセスを止める） |

```console
# lsof -i :2222
COMMAND  PID USER FD   TYPE   DEVICE SIZE/OFF NODE NAME
sshd    8192 root 7u  IPv4 46255918      0t0  TCP localhost:2222 (LISTEN)
# fuser -v 22/tcp
                     USER        PID ACCESS COMMAND
22/tcp:              root         45 F.... sshd
# fuser -v /var/log/syslog
                     USER        PID ACCESS COMMAND
/var/log/syslog:     root       7388 F.... rsyslogd
# python3 -m http.server 8765 --bind 127.0.0.1 &    # 試験用の待ち受け
# fuser -n tcp 8765
8765/tcp:             11484
# fuser -k -n tcp 8765
8765/tcp:             11484
# ss -tln | grep -c 8765
0
```

`fuser` の `ACCESS` 欄：**`F`**（ファイルを開いている）、**`c`**（カレントディレクトリ）、**`e`**（実行中）、**`m`**（メモリ上に載せている）など。**`fuser -k` は待ち受けていたプロセスを止める**（実機：その後 `ss` で 8765 が消えた）。

> **引っかけ**：**`ss` は自分のホストの内側**、**`nmap` は外側から**見る。**内側で `127.0.0.1` だけで待ち受けているサービスは、外から `nmap` しても見えない**。逆に **`0.0.0.0` で待ち受けていても、ファイアウォールが塞げば `nmap` で `filtered`**。両方を見て初めて実態が分かる。
> **引っかけ**：**`netstat`（net-tools）は古い**。`ss` が現在の標準（1.09）。
> **引っかけ**：**`fuser` は PID を標準出力、見出しを標準エラー**に出す。`fuser -v` で見出し付きになる。

---

## 10. 使わないサービスを止める：`systemctl`

**待ち受けるサービスが少ないほど攻撃される場所も減る**。**使わないサービスは「止めて、起動時にも立ち上がらないようにする」**。

| コマンド | 意味 |
| --- | --- |
| **`systemctl stop ユニット`** | **今止める**（再起動すると戻る） |
| **`systemctl disable ユニット`** | **起動時に立ち上げない**（**今は止まらない**） |
| **`systemctl disable --now ユニット`** | **止めて、無効にする**（上の2つを一度に） |
| `systemctl enable --now ユニット` | **有効にして今すぐ起動** |
| **`systemctl mask ユニット`** | **`/dev/null` へのリンクにし、起動を完全に禁止**（手動の `start` も拒否） |
| `systemctl unmask ユニット` | マスクの解除 |
| `systemctl is-active` `is-enabled` | 今の状態、起動時の設定 |
| `systemctl list-unit-files --state=enabled` | 起動時に立ち上がるもの |
| `systemctl list-sockets` | **ソケット（待ち受け）を持つユニット** |

実機（`atd`）。

```console
# systemctl is-active atd; systemctl is-enabled atd
active
enabled
# systemctl disable --now atd
Removed '/etc/systemd/system/multi-user.target.wants/atd.service'.
# systemctl is-active atd; systemctl is-enabled atd
inactive
disabled
# systemctl mask atd
Created symlink '/etc/systemd/system/atd.service' → '/dev/null'.
# systemctl start atd
Failed to start atd.service: Unit atd.service is masked.
# systemctl unmask atd
Removed '/etc/systemd/system/atd.service'.
```

> **引っかけ**：**`disable` だけでは今動いているサービスは止まらない**。止めるのは `stop`、両方なら `disable --now`。
> **引っかけ**：**ソケットアクティベーション**（`xxx.socket`）で待ち受けているサービスは、**`.service` を止めても `.socket` が待ち受け続け**、接続があれば再び起動する。**`.socket` も止めて無効にする**（Debian 13 の `ssh` は実機で `ssh.service` が `enabled`、`ssh.socket` が `disabled` だった）。
> **引っかけ**：`mask` は **「無効」より強い**。ほかのサービスの依存で勝手に起動されることも防ぐ。

---

## 11. firewalld

**RPM 系（RHEL 系）の標準のファイアウォール管理**。**デーモン（`firewalld`）が netfilter（nftables）を操作**し、**操作は `firewall-cmd`**。Debian でも `firewalld` パッケージで使える。

### ゾーンとサービス

| 用語 | 意味 |
| --- | --- |
| **ゾーン** | **信頼の度合いで分けたルールの集まり**。インターフェースやアドレスをゾーンに割り当てる |
| **サービス** | **ポートとプロトコルの組に付けた名前**（`ssh` = 22/tcp、`http` = 80/tcp） |
| **デフォルトゾーン** | ゾーンを指定しない通信に使うゾーン |

標準のゾーン（実機の `/usr/lib/firewalld/zones/`）：**`block`** `dmz` **`drop`** `external` `home` `internal` `nm-shared` `public` `trusted` `work`。

| ゾーン | 性格 |
| --- | --- |
| **`drop`** | **すべて捨てる**（応答もしない） |
| **`block`** | **すべて拒否**（ICMP で「拒否」と返す） |
| **`public`** | **既定。信頼できないネットワーク**。選んだ入力だけ許す |
| `home` `internal` `work` | 信頼度が高め |
| **`trusted`** | **すべて許す** |

**既定のデフォルトゾーンは `public`**（AlmaLinux 10 の `firewalld.conf` が `DefaultZone=public`。実機）。**`public` の既定のサービスは `ssh` と `dhcpv6-client`**（Debian 13 の firewalld 2.3.1。実機）で、**AlmaLinux 10 は `cockpit` も加わる**（`cockpit dhcpv6-client ssh`。実機）。

```console
# firewall-offline-cmd --get-default-zone
public
# firewall-offline-cmd --list-all
public (default)
  target: default
  ingress-priority: 0
  egress-priority: 0
  icmp-block-inversion: no
  interfaces: 
  sources: 
  services: dhcpv6-client ssh
  ports: 
  protocols: 
  forward: yes
  masquerade: no
  forward-ports: 
  source-ports: 
  icmp-blocks: 
  rich rules: 
```

（上は **デーモンが無くても設定ファイルを直接編集する `firewall-offline-cmd`** の出力。`firewall-cmd --list-all` と同じ形式。）

### `firewall-cmd` の基本

| コマンド | 意味 |
| --- | --- |
| **`firewall-cmd --state`** | **デーモンが動いているか**（`running` / `not running`） |
| **`firewall-cmd --get-default-zone`** | **デフォルトゾーン** |
| `firewall-cmd --get-active-zones` | **使われているゾーン**とそのインターフェース |
| **`firewall-cmd --list-all`**（`--zone=ゾーン`） | **そのゾーンの全設定**（services・ports など） |
| `firewall-cmd --get-zones` / `--get-services` | **ゾーン／サービスの一覧**（実機で259個のサービス） |
| **`--add-service=http`** | **サービスを許可** |
| **`--remove-service=http`** | **許可を取り消す** |
| **`--add-port=8080/tcp`**（`5000-5010/udp`） | **ポートを許可** |
| **`--remove-port=8080/tcp`** | ポートの許可を取り消す |
| **`--permanent`** | **永続的な設定**（**今すぐは効かない**） |
| **`--reload`** | **永続設定を読み直して実行中に反映**（**実行時だけの設定は消える**） |
| `--runtime-to-permanent` | **今の実行時設定を永続設定へ保存** |
| `--timeout=秒` | 実行時の設定を **指定秒で自動削除** |
| `--set-default-zone=ゾーン` | デフォルトゾーンを変更 |

```console
# firewall-cmd --state
not running
# echo $?
252
```

デーモンが無いコンテナでは `not running`、終了状態 **252**（`NOT_RUNNING`。実機）。

### **実行時の設定と永続設定**

**firewalld の設定は2層**（`firewall-cmd(1)`）。

| | 実行時（runtime） | 永続（permanent） |
| --- | --- | --- |
| 付け方 | **`--permanent` を付けない** | **`--permanent` を付ける** |
| 効くか | **今すぐ** | **今は効かない**（`--reload` か再起動で反映） |
| 再起動すると | **消える** | **残る** |
| 保存先 | メモリ上 | **`/etc/firewalld/`**（XML） |

**永続化の2つの流れ**。

```console
# （流れ1）実行時に試し、うまくいったら保存
# firewall-cmd --add-service=http
# firewall-cmd --runtime-to-permanent
# （流れ2）永続に書いて反映
# firewall-cmd --permanent --add-service=http
# firewall-cmd --reload
```

> **引っかけ**：**`--permanent` だけで `--reload` を忘れると、今は効いていない**。逆に **`--permanent` なしで追加したものは、`--reload` や再起動で消える**。
> **引っかけ**：**`--reload` は永続設定が新しい実行時設定になる**ので、**実行時だけで追加したルールは失われる**（`firewall-cmd(1)` の `--reload`）。

**永続設定の中身**（`firewall-offline-cmd` で `http` `https` を追加、8080/tcp を追加、`http` を削除）：

```console
# firewall-offline-cmd --add-service=http --add-service=https
success
success
# firewall-offline-cmd --add-port=8080/tcp
success
# firewall-offline-cmd --remove-service=http
Removing service 'http' from default zone.
success
# cat /etc/firewalld/zones/public.xml
<?xml version="1.0" encoding="utf-8"?>
<zone>
  <short>Public</short>
  <description>For use in public areas. ...</description>
  <service name="ssh"/>
  <service name="dhcpv6-client"/>
  <service name="https"/>
  <port port="8080" protocol="tcp"/>
  <forward/>
</zone>
```

**変更した永続設定は `/etc/firewalld/zones/ゾーン名.xml`**、既定の定義は **`/usr/lib/firewalld/`**（パッケージが置く。**直接編集しない**）。サービスの定義（`/usr/lib/firewalld/services/ssh.xml`）には `<port protocol="tcp" port="22"/>` とある（実機）。

> **注意**：**Debian 13 のコンテナで `firewalld` のデーモンを起動しても、`firewall-cmd` が `Did not receive a reply`（D-Bus の応答が来ない）となり、実行時の動作は確認できなかった**。上の `firewall-cmd --state` の `not running` と、**`firewall-offline-cmd` による永続設定の編集**までを実機で確認し、`--add-service` などの **実行時の動作**は `firewall-cmd(1)` による。

---

## 12. ufw

**Debian 系（Ubuntu で標準）の簡易なファイアウォール管理**。**iptables（nftables）の設定を簡単な書式で書く**。RPM 系の標準ではない（AlmaLinux 10 のリポジトリに `ufw` は無かった。実機）。

| コマンド | 意味 |
| --- | --- |
| **`ufw status`**（`verbose` `numbered`） | **状態とルールの表示**（`verbose` は既定のポリシーも） |
| **`ufw enable`** / `disable` | **有効化**（起動時にも有効）／無効化 |
| **`ufw allow 22/tcp`**（`ufw allow ssh`） | **許可**（ポート/プロトコル、またはサービス名） |
| **`ufw deny 23/tcp`** | **拒否**（捨てる） |
| `ufw reject ...` | 拒否して通知を返す |
| **`ufw limit 22/tcp`** | **接続回数を制限**（短時間に6回以上で拒否。ブルートフォース対策） |
| `ufw allow from 192.0.2.0/24 to any port 3306 proto tcp` | **送信元・宛先を指定** |
| **`ufw delete 番号`**（`ufw delete allow 22/tcp`） | **ルールの削除**（番号は `status numbered`） |
| `ufw default deny incoming` | **既定のポリシー** |
| `ufw reload` / `ufw reset` | 再読み込み／初期化 |
| `ufw app list` | **アプリケーションのプロファイル**（`/etc/ufw/applications.d/`） |
| `ufw logging on` | ログ |

**既定のポリシー**：`/etc/default/ufw` の `DEFAULT_INPUT_POLICY="DROP"`（入力は拒否）、`DEFAULT_OUTPUT_POLICY="ACCEPT"`（出力は許可）、`DEFAULT_FORWARD_POLICY="DROP"`（実機）。**インストール直後は `Status: inactive`**（`/etc/ufw/ufw.conf` の `ENABLED=no`。実機）。

実機（ユーザー名前空間の中で `iptables`（nf_tables）が使える状態にして実行）。

```console
# ufw status verbose
Status: inactive
# ufw enable
Firewall is active and enabled on system startup
# ufw allow 22/tcp
Rule added
Rule added (v6)
# ufw allow ssh
Skipping adding existing rule
Skipping adding existing rule (v6)
# ufw allow from 192.0.2.0/24 to any port 3306 proto tcp
Rule added
# ufw deny 23/tcp
Rule added
Rule added (v6)
# ufw allow 8000:8010/tcp
Rule added
Rule added (v6)
# ufw limit 22/tcp
Rule updated
Rule updated (v6)
# ufw status numbered
Status: active

     To                         Action      From
     --                         ------      ----
[ 1] 22/tcp                     LIMIT IN    Anywhere                  
[ 2] 3306/tcp                   ALLOW IN    192.0.2.0/24              
[ 3] 23/tcp                     DENY IN     Anywhere                  
[ 4] 8000:8010/tcp              ALLOW IN    Anywhere                  
[ 5] 22/tcp (v6)                LIMIT IN    Anywhere (v6)             
[ 6] 23/tcp (v6)                DENY IN     Anywhere (v6)             
[ 7] 8000:8010/tcp (v6)         ALLOW IN    Anywhere (v6)             
```

- **`ufw allow ssh` は `22/tcp` と同じ**（`/etc/services` のサービス名）。すでにあるので `Skipping adding existing rule`。
- **`ufw limit 22/tcp` は既存の `allow 22/tcp` を `LIMIT` に置き換えた**（`Rule updated`）。
- **IPv4 と IPv6 は別のルール**として並ぶ（`(v6)`）。

```console
# ufw delete 3
...
Proceed with operation (y|n)? y
Rule deleted
# ufw status numbered
[ 1] 22/tcp                     LIMIT IN    Anywhere
[ 2] 3306/tcp                   ALLOW IN    192.0.2.0/24
[ 3] 8000:8010/tcp              ALLOW IN    Anywhere
[ 4] Anywhere                   DENY IN     198.51.100.7
[ 5] 22/tcp (v6)                LIMIT IN    Anywhere (v6)
[ 6] 23/tcp (v6)                DENY IN     Anywhere (v6)
...
```

**番号で消すと、その1行（ここでは IPv4 の `23/tcp`）だけが消え、IPv6 版（`23/tcp (v6)`）は残る**（実機）。**ルールを内容で指定して消す**（`ufw delete deny 23/tcp`）と、IPv4 と IPv6 の両方が消える（`Rules updated` と `Rules updated (v6)`。実機）。プロトコルを省いた `ufw delete deny 23` や動作が違う `ufw delete allow 23/tcp` は同じ規則と見なされず、`Could not delete non-existent rule` になる。

ルールは **`/etc/ufw/user.rules`**（IPv6 は `user6.rules`）に保存される（実機：`### tuple ### limit tcp 22 0.0.0.0/0 any 0.0.0.0/0 in` の形）。

**ufw の「永続化」は不要**（`ufw enable` で書いたルールは、そのまま次回起動時にも有効）。**firewalld の `--permanent` に当たる区別が無い**。

| | firewalld | ufw |
| --- | --- | --- |
| 標準のディストリビューション | **RHEL 系** | **Ubuntu**（Debian では追加） |
| 概念 | **ゾーン・サービス** | **単純な allow/deny の一覧** |
| 状態の確認 | `firewall-cmd --state` `--list-all` | `ufw status` |
| 許可 | `--add-service` `--add-port` | `allow` |
| 永続化 | **`--permanent` + `--reload`**（実行時と永続は別） | **すぐに永続**（`ufw enable` 後） |
| 設定ファイル | `/etc/firewalld/` | `/etc/ufw/` |

> **引っかけ**：**`ufw` を `enable` する前にルールを追加しても、`enable` するまで効かない**。**SSH で作業している場合は、先に `ufw allow 22/tcp` してから `ufw enable`**（自分を締め出さないため）。
> **引っかけ**：**`firewalld` と `ufw` を同時に使わない**（どちらも netfilter を操作し、互いのルールを壊す）。

---

## 13. 判断の型（ネットワークサービスの保護）

| 状況 | まず疑う答え |
| --- | --- |
| 待ち受けているポートとプロセスを見たい | `ss -tulnp`（root で） |
| あるポートを使っているプロセス | `ss -tlnp \| grep :ポート`、`lsof -i :ポート`、`fuser -n tcp ポート` |
| あるファイルを開いているプロセス | `lsof ファイル`、`fuser -v ファイル` |
| 外から見たときの開いているポート | `nmap -p- ホスト`（自分の管理下のホストだけ） |
| 一般ユーザーでスキャンしたい | `nmap -sT` |
| `127.0.0.1:ポート` と表示 | 自分からしか届かない |
| 使わないサービスを止める | `systemctl disable --now` |
| 起動を完全に禁止 | `systemctl mask` |
| firewalld の状態 | `firewall-cmd --state`、`--get-default-zone`、`--list-all` |
| サービスを許可して再起動後も残す | `--permanent --add-service=` + `--reload`（または `--runtime-to-permanent`） |
| ポートを許可 | `--add-port=8080/tcp` |
| 試したあと戻したい | `--permanent` なしで追加（`--reload` で消える） |
| ufw の状態と許可 | `ufw status`、`ufw allow 22/tcp` |
| ssh を過度の試行から守る | `ufw limit 22/tcp` |

---

## 14. 公開鍵暗号の基礎

| | **共通鍵暗号** | **公開鍵暗号** |
| --- | --- | --- |
| 鍵 | **同じ鍵**で暗号化・復号 | **公開鍵と秘密鍵のペア** |
| 速さ | 速い | 遅い |
| 課題 | **鍵を安全に渡す方法**が要る | 鍵の渡し方の問題が小さい |
| 例 | AES | RSA、ECDSA、Ed25519 |

**公開鍵暗号の2つの使い方**。

| 目的 | 使う鍵 | 流れ |
| --- | --- | --- |
| **暗号化（秘匿）** | 相手の **公開鍵で暗号化**し、相手が **自分の秘密鍵で復号** | 公開鍵は誰に配っても良い |
| **署名（本人確認・改ざん検知）** | **自分の秘密鍵で署名**し、相手が **自分の公開鍵で検証** | **署名は秘密鍵を持つ人にしか作れない** |

**秘密鍵は決して他人に渡さない**。公開鍵は配ってよい。

**SSH の公開鍵認証**は「署名」の方：**クライアントが秘密鍵で署名し、サーバーが `authorized_keys` の公開鍵で検証**する（秘密鍵そのものはネットワークを流れない）。

---

## 15. OpenSSH の基本：サーバーの確認、鍵の種類

| ファイル | 役割 |
| --- | --- |
| **`/etc/ssh/sshd_config`** | **サーバー**（`sshd`）の設定 |
| **`/etc/ssh/ssh_config`** | **クライアント**（`ssh`）の全体設定 |
| **`~/.ssh/config`** | **ユーザーごとのクライアント設定**（`ssh_config` より優先） |
| `/etc/ssh/ssh_host_*_key` | **サーバーのホスト鍵（秘密鍵）**。`.pub` が公開鍵 |
| **`~/.ssh/known_hosts`** | **接続先サーバーのホスト鍵**の記録（クライアント側） |
| **`~/.ssh/authorized_keys`** | **このユーザーとして入ってよい公開鍵**（サーバー側） |
| `~/.ssh/id_ed25519`（`id_rsa` `id_ecdsa`） | **ユーザーの秘密鍵**（`.pub` が公開鍵） |

### 鍵の種類

| アルゴリズム | `ssh-keygen -t` | 特徴 |
| --- | --- | --- |
| **RSA** | `rsa` | **古くからある**。**鍵が長い**（既定 3072 ビット。実機で公開鍵が571バイト）。広く互換性がある |
| **ECDSA** | `ecdsa` | **楕円曲線**。**鍵が短い**（256ビットで公開鍵が179バイト）。曲線に NIST のものを使う |
| **Ed25519** | `ed25519` | **楕円曲線（Curve25519）**。**鍵が短く（公開鍵が91バイト）、速く、実装が安全で、`ssh-keygen` の既定**（`ssh-keygen(1)`：`"ed25519 (the default)"`） |

```console
$ ssh-keygen -t ed25519 -N "" -C "user@host" -f ~/.ssh/id_ed25519
Generating public/private ed25519 key pair.
Your identification has been saved in /home/user/.ssh/id_ed25519
Your public key has been saved in /home/user/.ssh/id_ed25519.pub
The key fingerprint is:
SHA256:...
$ ls -l ~/.ssh
-rw------- 1 user user 399 Dec 10 17:55 id_ed25519
-rw-r--r-- 1 user user  91 Dec 10 17:55 id_ed25519.pub
$ cat ~/.ssh/id_ed25519.pub
ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIFAAXOxOmEhW09GP6aRDZQOVnZ4SlsIvhPwTGy3ciNCx user@host
$ ssh-keygen -lf ~/.ssh/id_ed25519.pub              # フィンガープリントを表示
256 SHA256:hmPUQPlZv7pvJEATSyyz7fgnQnw0z0i8BbA5BSH4RKA user@host (ED25519)
$ ssh-keygen -t rsa -b 3072 -N "" -f /tmp/k_rsa -q
$ ssh-keygen -lf /tmp/k_rsa.pub
3072 SHA256:HeERx30vW9QiiNP0eJMgBBJTqaX2vIe7I8SvlRZnAS0 user@host (RSA)
$ ssh-keygen -t ecdsa -b 256 -N "" -f /tmp/k_ecdsa -q
$ ssh-keygen -lf /tmp/k_ecdsa.pub
256 SHA256:Ajo+qWrpC/KWbumUM7K9bLWn+TjfXmMf5iBBgU++nVk user@host (ECDSA)
```

| `ssh-keygen` のオプション | 意味 |
| --- | --- |
| **`-t 種類`** | **鍵の種類**（`rsa` `ecdsa` `ed25519`） |
| **`-b ビット数`** | **鍵の長さ**（RSA で `-b 4096`） |
| **`-C コメント`** | **コメント**（`user@host` など。鍵の識別用） |
| **`-f ファイル`** | 出力先 |
| **`-N パスフレーズ`** | **パスフレーズ**（`-N ""` で無し） |
| **`-l -f 公開鍵`** | **フィンガープリントを表示** |
| `-R ホスト` | **`known_hosts` からそのホストを削除** |
| `-A` | **ホスト鍵がなければ全種類作る**（サーバー用） |
| `-p` | 既存の鍵のパスフレーズを変更 |

> **引っかけ**：**秘密鍵のファイル権限は `0600`**（実機で `ssh-keygen` が自動で `-rw-------` にする）。**緩いと ssh が鍵を使わない**。
> **引っかけ**：**フィンガープリントは公開鍵のハッシュ**で、**本人確認（サーバーのホスト鍵を初回に確かめる）に使う**。鍵そのものではない。
> **引っかけ**：**鍵に付けるパスフレーズは、秘密鍵ファイルを暗号化するもの**。**サーバーのログイン用パスワードとは別**。

---

## 16. 公開鍵認証の準備と使い方

### 流れ

1. **クライアントで鍵を作る**（`ssh-keygen`）。
2. **公開鍵をサーバーの `~/.ssh/authorized_keys` に追加する**（`ssh-copy-id`）。
3. **サーバー側のファイルの権限を整える**。
4. **鍵認証で接続する**（`ssh`）。必要なら **`ssh-agent`** にパスフレーズ付きの鍵を預ける。

```console
$ ssh-copy-id -p 2222 user@127.0.0.1
/usr/bin/ssh-copy-id: INFO: Source of key(s) to be installed: "/home/user/.ssh/id_ed25519.pub"
/usr/bin/ssh-copy-id: INFO: attempting to log in with the new key(s), to filter out any that are already installed
/usr/bin/ssh-copy-id: INFO: 1 key(s) remain to be installed -- if you are prompted now it is to install the new keys
Number of key(s) added: 1
Now try logging into the machine, with: "ssh -p 2222 'user@127.0.0.1'"
$ ssh -p 2222 -o PasswordAuthentication=no user@127.0.0.1 'echo key-login ok'
key-login ok
```

**`ssh-copy-id` は、公開鍵を相手の `~/.ssh/authorized_keys` に追記し、権限も整える**（実機：サーバー側の `~/.ssh/authorized_keys` が `-rw-------`）。**初回はパスワード認証が要る**（鍵がまだ無いため）。

**ファイルの権限**（`sshd_config` の `StrictModes yes` が既定。実機の `sshd -T`）：

| ファイル | 権限 |
| --- | --- |
| `~/.ssh/` | **`0700`**（自分だけ） |
| `~/.ssh/authorized_keys` | **`0600`**（`0644` でも可） |
| 秘密鍵 | **`0600`** |
| `~`（ホーム） | **自分以外が書き込めない** |

```console
$ chmod 777 ~/.ssh
$ ssh -p 2222 -o PasswordAuthentication=no -o BatchMode=yes user@127.0.0.1 'echo ok'
user@127.0.0.1: Permission denied (publickey,password).
# tail -1 /tmp/sshd.log                         # サーバー側のログ
Authentication refused: bad ownership or modes for directory /home/user/.ssh
$ chmod 700 ~/.ssh
$ ssh -p 2222 -o PasswordAuthentication=no -o BatchMode=yes user@127.0.0.1 'echo key-login ok again'
key-login ok again
```

**サーバーの権限が緩いと、鍵認証が静かに失敗し、パスワード認証へ進む**（`bad ownership or modes`）。**原因はサーバー側のログ（Debian は `auth.log`／`journalctl -u ssh`、RPM は `/var/log/secure`）に出る**。

> **引っかけ**：**鍵認証が通らない原因の第一は権限**。`~/.ssh` を `0700`、`authorized_keys` を `0600`、秘密鍵を `0600` にする。クライアント側で `ssh -v` を付けると、どの鍵を提示したか（`Offering public key: ...`）と、最終的な認証方式（`Authenticated to ... using "publickey"`）が見える。

### `known_hosts` と「ホスト鍵が変わった」警告

**初回接続で、サーバーの公開鍵（ホスト鍵）を `~/.ssh/known_hosts` に記録**する。**次回以降、同じ鍵かを確認**する。

```console
$ ssh -p 2222 user@127.0.0.1 true
Warning: Permanently added '[127.0.0.1]:2222' (ED25519) to the list of known hosts.
$ cut -c1-70 ~/.ssh/known_hosts
|1|fU79xjfg/r4ZE3tV/p/w9PJy6LE=|r7+fus8HeSEyex8o9WryA8mWjh8= ssh-ed255
```

**Debian の `/etc/ssh/ssh_config` は `HashKnownHosts yes`**（ホスト名がハッシュ化されて `|1|...` で保存される。実機）。**ホスト名を検索するには `ssh-keygen -F ホスト`**。

**サーバーのホスト鍵が変わった（再インストールや中間者攻撃）と、接続を拒否する**（実機：サーバー側で ed25519 のホスト鍵を作り直して接続）：

```console
$ ssh -p 2222 -o BatchMode=yes user@127.0.0.1 true
@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
@    WARNING: REMOTE HOST IDENTIFICATION HAS CHANGED!     @
@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
IT IS POSSIBLE THAT SOMEONE IS DOING SOMETHING NASTY!
...
$ ssh-keygen -R "[127.0.0.1]:2222"             # 古い記録を削除
$ ssh -p 2222 -o StrictHostKeyChecking=accept-new user@127.0.0.1 'echo ok after -R'
Warning: Permanently added '[127.0.0.1]:2222' (ED25519) to the list of known hosts.
ok after -R
```

> **引っかけ**：**この警告は「サーバーを入れ替えた」場合の正常な動作のこともあるが、中間者攻撃の可能性もある**。**`ssh-keygen -R` で消す前に、フィンガープリントを別の経路で確かめる**。
> **引っかけ**：**`known_hosts`（クライアントが覚えるサーバーの鍵）と `authorized_keys`（サーバーが許す、ユーザーの鍵）は逆向き**。

### `ssh-agent` と `ssh-add`

**パスフレーズ付きの秘密鍵を、メモリに預けておき、毎回パスフレーズを打たずに使う**ための仕組み。

| コマンド | 意味 |
| --- | --- |
| **`eval $(ssh-agent -s)`** | **エージェントを起動**し、環境変数（`SSH_AUTH_SOCK` `SSH_AGENT_PID`）を現在のシェルに設定 |
| **`ssh-add 鍵ファイル`** | **鍵を預ける**（パスフレーズを聞かれる） |
| **`ssh-add -l`** | **預けている鍵の一覧**（フィンガープリント） |
| `ssh-add -L` | **公開鍵の全文**で一覧 |
| **`ssh-add -d 鍵ファイル`** | **その鍵を取り除く** |
| **`ssh-add -D`** | **全部取り除く** |
| `ssh-add -t 秒` | **時間で自動で忘れる** |
| `ssh-agent -k` | **エージェントを終了** |

```console
$ ssh-keygen -q -t ed25519 -N "s3cret" -f ~/.ssh/id_pp -C pp-key      # パスフレーズ付き
$ eval $(ssh-agent -s)
$ ssh-add -l
The agent has no identities.
$ ssh-add ~/.ssh/id_pp
Identity added: /home/user/.ssh/id_pp (pp-key)
$ ssh-add -l
256 SHA256:v+vbX6ApKAt7M53F3jQlJyYHE/lOP+NRpIuXgIm449c pp-key (ED25519)
$ ssh-add -d ~/.ssh/id_pp
Identity removed: /home/user/.ssh/id_pp ED25519 (pp-key)
$ ssh-add -D
All identities removed.
$ ssh-agent -k
```

（実機では `ssh-add` のパスフレーズ入力を `SSH_ASKPASS` で自動化した。対話ではプロンプトが出る。）

**`ssh-agent` が動いているかは `SSH_AUTH_SOCK` が設定されているかで分かる**。**エージェント転送**（`ssh -A`、`ForwardAgent yes`）は、**接続先でも手元のエージェントの鍵を使える**が、**接続先の管理者や侵害された接続先が、その間エージェントを使える**ので、**信頼できる相手だけ**（実機では未実行。`ssh_config(5)` による）。

> **引っかけ**：**`ssh-agent` はそれを起動したシェルとその子にしか環境変数が伝わらない**。`ssh-agent` だけ実行しても `eval` しないと、現在のシェルから使えない。
> **引っかけ**：**`ssh-add` は秘密鍵を預けるだけで、サーバーへの登録（`ssh-copy-id`）は別**。

### クライアント設定：`~/.ssh/config`

```text
# ~/.ssh/config
Host lab
    HostName 127.0.0.1
    Port 2222
    User user
    IdentityFile ~/.ssh/id_ed25519
```

```console
$ ssh lab 'hostname -s; echo via alias'
9f624c2ae431
via alias
```

| 設定 | 意味 |
| --- | --- |
| **`Host 名前`** | **この名前で呼んだときの設定**（ワイルドカード可） |
| `HostName` | **実際の接続先**（名前や IP） |
| `Port` | ポート |
| `User` | ユーザー名 |
| **`IdentityFile`** | **使う秘密鍵** |
| `ForwardAgent` | エージェントの転送 |
| `LocalForward` `RemoteForward` `DynamicForward` | ポート転送 |
| `ProxyJump` | **踏み台**経由 |
| `StrictHostKeyChecking` | ホスト鍵の確認の厳しさ |

**設定ファイルの優先順位**（`ssh_config(5)`）：**コマンドラインの引数 → `~/.ssh/config` → `/etc/ssh/ssh_config`**。**各項目は「最初に見つかった値」が採用**されるので、**ホスト固有の設定は前に、`Host *` の一般設定は後ろに書く**。

Debian 13 の `/etc/ssh/ssh_config` は `Include /etc/ssh/ssh_config.d/*.conf`、`SendEnv LANG LC_* COLORTERM NO_COLOR`、`HashKnownHosts yes`、`GSSAPIAuthentication yes`（実機）。AlmaLinux 10 は `Include /etc/ssh/ssh_config.d/*.conf`、`Match final all` の中で `Include /etc/crypto-policies/back-ends/openssh.config`、`GSSAPIAuthentication yes`、`ForwardX11Trusted yes`。

### サーバー（`sshd_config`）の既定

| 設定 | Debian 13（実機の `sshd -T`） | AlmaLinux 10（実機の `sshd -T`） |
| --- | --- | --- |
| `PermitRootLogin` | `without-password`（`prohibit-password` の古い名前） | **`yes`** |
| `PasswordAuthentication` | `yes` | `yes` |
| `PubkeyAuthentication` | `yes` | `yes` |
| `AuthorizedKeysFile` | `.ssh/authorized_keys .ssh/authorized_keys2` | `.ssh/authorized_keys` |
| `StrictModes` | `yes` | |

（AlmaLinux 10 の最小のコンテナで確認した値。`/etc/ssh/sshd_config.d/` の断片で変わりうる。）

> **引っかけ**：**`PermitRootLogin yes` はパスワードで root が入れる**。**`prohibit-password`（`without-password`）は鍵だけ**。**`no` は完全禁止**。
> **引っかけ**：**`sshd_config` を変えたら `systemctl reload sshd`（Debian は `ssh`）**。**既存の接続は切れない**。

---

## 17. SSH ポート転送

**SSH の暗号化された接続を使って、別のポートの通信を運ぶ**。3種類。

| 種類 | オプション | 向き | 使い方 |
| --- | --- | --- | --- |
| **ローカル転送** | **`-L 手元ポート:宛先ホスト:宛先ポート`** | **手元のポート → SSH → 宛先** | **手元の `localhost:手元ポート` へ接続すると、SSH サーバー側から宛先に届く**（内部のサービスへ入る） |
| **リモート転送** | **`-R 相手ポート:宛先ホスト:宛先ポート`** | **相手のポート → SSH → 手元側の宛先** | **SSH サーバー側のポートへの接続を、手元（または手元から届く先）へ運ぶ** |
| **ダイナミック転送** | **`-D ポート`** | **手元のポートが SOCKS プロキシになる** | **ブラウザなどの通信を SSH 経由にする** |

補助のオプション：**`-N`**（コマンドを実行しない）、**`-f`**（バックグラウンドへ）。

実機（`127.0.0.1:8000` で簡単な Web サーバーを動かし、`lab`（`127.0.0.1:2222` の sshd）へ接続）。

```console
$ ssh -f -N -L 18080:127.0.0.1:8000 lab
$ curl -s http://127.0.0.1:18080/index.txt
from the remote side
$ ss -tlnp | grep 18080
LISTEN 0      128        127.0.0.1:18080      0.0.0.0:*    users:(("ssh",pid=8456,fd=5))
LISTEN 0      128            [::1]:18080         [::]:*    users:(("ssh",pid=8456,fd=4))
$ ssh -f -N -R 19090:127.0.0.1:8000 lab
$ curl -s http://127.0.0.1:19090/index.txt
from the remote side
$ ssh -f -N -D 11080 lab
$ curl -s --socks5-hostname 127.0.0.1:11080 http://127.0.0.1:8000/index.txt
from the remote side
```

- **`-L`**：**手元の `18080` で待ち受けるのは `ssh` プロセス**（`ss` の `users:(("ssh",...))`）。**接続すると、ssh サーバー側から `127.0.0.1:8000` へ届く**。**宛先は「ssh サーバーから見た」アドレス**であることが重要。
- **`-R`**：**サーバー側の `19090` で待ち受け**、接続を**クライアント側**から `127.0.0.1:8000` へ届ける。
- **`-D`**：**手元の `11080` が SOCKS プロキシ**。**宛先のホスト名はプロキシ側で解決**する（`curl --socks5-hostname`）。

> **引っかけ**：**`-L` と `-R` の向き**：**`-L` は「手元に待ち受けを作る」、`-R` は「相手側に待ち受けを作る」**。**L = Local（手元）、R = Remote（相手）**。
> **引っかけ**：**`-L` の「宛先ホスト」は、SSH サーバーから見た名前**。`-L 18080:localhost:8000` の `localhost` は **サーバー自身**を指す。
> **引っかけ**：**転送は既定で `127.0.0.1` にだけ待ち受ける**（`GatewayPorts no`）。**ほかのホストからも使わせるには `-L 0.0.0.0:...`（または `GatewayPorts`）**。**そうすると外に開くので注意**。
> **引っかけ**：**ポート転送は ssh の認証を通ったユーザー全員が使える**。**サーバー側で禁止するのは `AllowTcpForwarding no`**（`sshd -T` で実機は `allowtcpforwarding yes` が既定）。

---

## 18. GnuPG

**OpenPGP を実装したツール**（コマンドは **`gpg`**）。**ファイルやメールの暗号化と署名**に使う。**公開鍵暗号**（14節）の **暗号化と署名**の両方を扱う。

| コマンド | 意味 |
| --- | --- |
| **`gpg --full-generate-key`**（`--gen-key`） | **鍵の生成**（対話。鍵の種類・期限・名前・メール・パスフレーズ） |
| `gpg --batch --generate-key パラメータファイル` | **非対話の生成** |
| **`gpg --list-keys`**（`-k`） | **公開鍵の一覧** |
| **`gpg --list-secret-keys`**（`-K`） | **秘密鍵の一覧** |
| `gpg --fingerprint` | **フィンガープリント** |
| **`gpg --export -a ユーザー`** | **公開鍵を出力**（`-a` は ASCII の囲み） |
| **`gpg --import ファイル`** | **鍵を取り込む** |
| **`gpg -e -r 相手`**（`--encrypt --recipient`） | **相手の公開鍵で暗号化** |
| **`gpg -d ファイル`**（`--decrypt`） | **復号** |
| **`gpg -c ファイル`**（`--symmetric`） | **共通鍵（パスフレーズ）で暗号化** |
| **`gpg -s`** / **`--clearsign`** / **`--detach-sign`** | **署名**（埋め込み／平文のまま署名を付ける／署名を別ファイルに） |
| **`gpg --verify`** | **署名の検証** |
| `gpg --edit-key ユーザー` | **鍵の編集**（`trust` で信頼度、`expire` で期限） |
| `gpg --delete-secret-and-public-key` | 鍵の削除 |
| `gpg --gen-revoke` / `--generate-revocation` | **失効証明書の作成** |
| `gpg -a` | **ASCII アーマー**（テキスト形式の出力。`-----BEGIN PGP MESSAGE-----`） |
| `gpg --homedir ディレクトリ` | **別の鍵束**（`GNUPGHOME` 環境変数でも指定） |

### `~/.gnupg/` と `gpg-agent`

**初めて `gpg` を実行すると `~/.gnupg/` が作られる**（実機）。

```console
$ gpg --list-keys
gpg: directory '/home/user/.gnupg' created
gpg: keybox '/home/user/.gnupg/pubring.kbx' created
gpg: /home/user/.gnupg/trustdb.gpg: trustdb created
$ ls -ld ~/.gnupg
drwx------ 2 user user 4096 Dec 10 18:06 /home/user/.gnupg
```

| `~/.gnupg/` の中 | 役割 |
| --- | --- |
| **`pubring.kbx`** | **公開鍵束**（keybox 形式） |
| **`private-keys-v1.d/`** | **秘密鍵**（**`gpg-agent` が管理**。1鍵につき1ファイル） |
| `trustdb.gpg` | **信頼度のデータベース** |
| **`openpgp-revocs.d/`** | **鍵生成時に自動で作られる失効証明書** |
| `gpg.conf` `gpg-agent.conf` | 設定ファイル |
| `random_seed` | 乱数の種 |

**`~/.gnupg` の権限は `0700`**。実機で `0755` に変えると **`gpg: WARNING: unsafe permissions on homedir`** と警告された。

**`gpg-agent` は秘密鍵とパスフレーズを預かる常駐プロセス**で、`gpg` が **必要なときに自動で起動**する（実機：`pgrep` で `gpg-agent --supervised` が見え、ソケットは `/run/user/1000/gnupg/S.gpg-agent`）。**`gpgconf --kill gpg-agent`** で終了、**`gpg-connect-agent 'getinfo version' /bye`** で動作確認（実機：`D 2.4.7` / `OK`）。**`ssh-agent` と似た役割**（秘密鍵を預かり、毎回パスフレーズを聞かない）。

### 鍵の生成と一覧（実機）

```console
$ gpg --batch --generate-key /home/user/keyparams
gpg: revocation certificate stored as '/home/user/.gnupg/openpgp-revocs.d/4BE481264A1B29C6E5CDE2C0065F26FE8D053338.rev'
$ gpg --list-keys
/home/user/.gnupg/pubring.kbx
-----------------------------
pub   ed25519 2026-12-10 [SC] [expires: 2027-12-10]
      18F229F75739E0C76452A140F16DC9402B87C698
uid           [ultimate] Test User <user@example.com>
sub   cv25519 2026-12-10 [E] [expires: 2027-12-10]
$ gpg -K
sec   ed25519 2026-12-10 [SC] [expires: 2027-12-10]
      18F229F75739E0C76452A140F16DC9402B87C698
uid           [ultimate] Test User <user@example.com>
ssb   cv25519 2026-12-10 [E] [expires: 2027-12-10]
```

| 表示 | 意味 |
| --- | --- |
| **`pub`** / `sec` | **公開鍵（主鍵）** / **秘密鍵（主鍵）** |
| **`sub`** / `ssb` | **公開サブ鍵** / **秘密サブ鍵** |
| **`[SC]`** | **S** = 署名（Sign）、**C** = 他の鍵の証明（Certify） |
| **`[E]`** | **暗号化（Encrypt）**（サブ鍵が担当） |
| `[A]` | 認証（Authenticate） |
| **`ed25519`** `cv25519` | **鍵の種類**（Ed25519 が署名、Curve25519 が暗号化） |
| `[ultimate]` | **信頼度**（自分の鍵） |
| `[expires: ...]` | **有効期限** |

**GnuPG の鍵は「署名・証明用の主鍵」と「暗号化用のサブ鍵」の組**になる（実機のとおり `[SC]` と `[E]`）。

### 暗号化・署名・検証（実機）

```console
$ gpg -e -r user@example.com -o memo.txt.gpg memo.txt        # 公開鍵で暗号化
$ gpg -d memo.txt.gpg                                         # 秘密鍵で復号
gpg: encrypted with cv25519 key, ID A580F20029D4637D, created 2026-12-10
      "Test User <user@example.com>"
secret memo
$ gpg --armor -e -r user@example.com -o memo.asc memo.txt
$ head -2 memo.asc
-----BEGIN PGP MESSAGE-----

$ gpg --clearsign -o memo.clear memo.txt                      # 署名を平文に埋め込む
$ gpg --verify memo.clear
gpg: Good signature from "Test User <user@example.com>" [ultimate]
$ gpg --detach-sign -o memo.sig memo.txt                      # 署名を別ファイルへ
$ gpg --verify memo.sig memo.txt
gpg: Good signature from "Test User <user@example.com>" [ultimate]
$ echo tampered >> memo.txt; gpg --verify memo.sig memo.txt   # 改ざんすると
gpg: BAD signature from "Test User <user@example.com>" [ultimate]
$ gpg -c -o memo.sym memo.txt                                 # パスフレーズで暗号化（共通鍵）
$ gpg -d memo.sym
gpg: encrypted with 1 passphrase
secret memo
```

**暗号化に使うのは相手の「公開鍵」、復号に使うのは相手の「秘密鍵」**。**署名には自分の秘密鍵、検証には相手が持つ自分の公開鍵**（14節）。

### 公開鍵の受け渡しと信頼

**相手に暗号化してもらうには、自分の公開鍵を渡す**（`gpg --armor --export ユーザー > pub.asc`、相手が `gpg --import pub.asc`）。

```console
$ gpg --armor --export user@example.com > pub.asc
$ export GNUPGHOME=$HOME/gh2                                  # 別の鍵束（別人のつもり）
$ gpg --import pub.asc
gpg: key 065F26FE8D053338: public key "Test User <user@example.com>" imported
$ gpg -e -r user@example.com -o hi.gpg hi.txt
gpg: A580F20029D4637D: There is no assurance this key belongs to the named user
gpg: hi.txt: encryption failed: Unusable public key
$ echo "<フィンガープリント>:6:" | gpg --import-ownertrust
gpg: inserting ownertrust of 6
$ gpg -e -r user@example.com -o hi.gpg hi.txt                 # 信頼を与えたので成功
```

**取り込んだだけの鍵は信頼されておらず、`gpg -e` が拒否する**（`Unusable public key`。対話では「本当に使うか」を尋ねる）。**フィンガープリントを相手と電話などで確認してから、`gpg --edit-key` の `trust` や `--import-ownertrust`（実機で使用。`6` は ultimate）で信頼を与える**。

> **引っかけ**：**暗号化は相手の公開鍵、復号は自分の秘密鍵。署名は自分の秘密鍵、検証は相手の公開鍵**。**4つの組み合わせを取り違えない**。
> **引っかけ**：**`gpg -c`（共通鍵）は公開鍵を使わない**。パスフレーズで暗号化・復号する。
> **引っかけ**：**失効証明書は鍵と同時に作って安全な場所へ置く**。**秘密鍵を失ったとき、失効させるために要る**（`openpgp-revocs.d/`）。
> **引っかけ**：**`gpg --list-keys` は公開鍵、`gpg -K`（`--list-secret-keys`）は秘密鍵**。

---

## 19. 判断の型（暗号化と公開鍵認証）

| 状況 | まず疑う答え |
| --- | --- |
| 鍵ペアを作る | `ssh-keygen -t ed25519` |
| 公開鍵をサーバーに置く | `ssh-copy-id`（`~/.ssh/authorized_keys` へ追記） |
| 鍵認証が効かない | **権限**：`~/.ssh` 0700、`authorized_keys` 0600、秘密鍵 0600。サーバーのログを見る |
| パスフレーズを毎回打ちたくない | `ssh-agent` + `ssh-add` |
| 預けた鍵を見る・消す | `ssh-add -l`、`-d`、`-D` |
| サーバーの鍵が変わった警告 | `ssh-keygen -R ホスト`（確認してから） |
| 接続先の別名と設定 | `~/.ssh/config`（`Host` `HostName` `User` `IdentityFile`） |
| 手元から内部のサービスへ | `-L 手元:宛先:ポート` |
| 相手側から手元のサービスへ | `-R` |
| ブラウザを SSH 経由にする | `-D`（SOCKS） |
| ファイルを暗号化して相手に送る | `gpg -e -r 相手`（相手の公開鍵） |
| 自分の署名を付ける | `gpg --clearsign` / `--detach-sign` |
| 署名を確認する | `gpg --verify` |
| パスフレーズだけで暗号化 | `gpg -c` |
| 鍵の一覧（公開／秘密） | `gpg -k` / `gpg -K` |

---

## 〔補足〕LPIC-1（102-500）のみで問われる点、旧版にしかない点（カードにしない）

- **LPIC-1 110.1（ローカルセキュリティ）**：**`find` で SUID/SGID の検索、`fuser` `lsof` `nmap` `netstat`、`/etc/nologin` `/etc/inetd.conf` `xinetd`、TCP wrappers（`/etc/hosts.allow` `/etc/hosts.deny`）** など。LinuC 11.0 の項目に `netstat` TCP wrappers `xinetd` は無い。
- **LPIC-1 110.2（SSH）**：**`/etc/ssh/sshd_config` のサーバー設定**、SSH ポート転送、鍵の保管。LinuC 11.0 ではクライアント側（`ssh_config` `~/.ssh/config`）と鍵の扱いが中心。
- **LPIC-1 110.3（GnuPG）**：**`gpg` の基本**（`--gen-key` `--import` `--export` `--encrypt` `--decrypt` `--sign` `--verify`）。LinuC 11.0 は `gpg-agent` と `~/.gnupg/` が加わる。
- **旧 LinuC のファイアウォール**：**`iptables` `ip6tables`、`nftables` の `nft`**。LinuC 11.0 の項目は **firewalld と ufw** のみ（`iptables` の詳細は範囲に無い）。
- 出典：https://wiki.lpi.org/wiki/LPIC-1_Objectives_V5.0（2026-12-11 取得、User-Agent は `linuc-study-notes/1.0`。項目名と用語だけを参照）。

---

## 事実 → 根拠

| 事実 | 根拠 |
| --- | --- |
| `/etc/passwd` の第2欄が `x`、`/etc/shadow` の9項目と `0640 root:shadow` | 実出力（Debian 13、`grep` と `ls -l`）。`shadow(5)`（9項目と0の意味） |
| ハッシュの方式の既定が yescrypt（`$y$`）、`ENCRYPT_METHOD YESCRYPT` | 実出力（Debian 13 と AlmaLinux 10 の `/etc/login.defs`、`shadow` のハッシュ先頭） |
| `chage -l` の7行と、`-M -m -W -I -E -d` の効果、期限の計算 | 実出力（shadow-utils。`shadow` の値との対応も実出力）。オプションの説明は `chage(1)` |
| `passwd -S` の7項目、`-l` で先頭に `!`、`-u` で戻る | 実出力。項目の意味は `passwd(1)` |
| `chage -d 0` が `password must be changed` | 実出力 |
| `usermod -e` 過去日付で `Your account has expired` | 実出力（`su -l`） |
| `usermod -L` / `passwd -l` でも鍵認証で入れる。`chage -E 0` なら鍵でも拒否される | 実出力（Debian 13、再確認 2026-12-11。自分のコンテナ内の `sshd -p 2299`〔127.0.0.1〕に鍵で接続。`UsePAM yes`） |
| `login.defs` を変えても既存ユーザーに効かない（`PASS_MAX_DAYS`） | 実出力（`sec2` は 45、`sec1` は 60） |
| nologin シェルのメッセージ、`/etc/nologin` で `sshd` の接続が拒否される | 実出力。`su -l` が `/etc/nologin` で止まらないことも実出力（Debian 13） |
| `/etc/nologin` が root を拒否しない | `nologin(5)`。実出力（Debian 13、再確認 2026-12-11：`/etc/nologin` ありで一般ユーザーは ssh で拒否、root は成功） |
| **再確認 2026-12-11**：Debian 13 の `sshd -T` の既定は `permitrootlogin without-password`、`passwordauthentication yes`、`maxauthtries 6`、`logingracetime 120`、`allowtcpforwarding yes`、`gatewayports no`、`strictmodes yes`、`x11forwarding yes`、`clientaliveinterval 0`。ホームが `777` だと鍵認証が拒否され（`bad ownership or modes for directory /home/sx`）、ログには `Authentication refused` | 実出力（Debian 13、OpenSSH 10.0p2。`sshd -T`、`/tmp/sshd.log`） |
| AlmaLinux 10 の `pam_nologin` が `sshd` と `login` にある | 実出力（`grep -rn pam_nologin /etc/pam.d`） |
| `TMOUT` の自動ログアウトと `readonly` | 実出力（pty 上の bash）。`read` の終了状態 142 も実出力 |
| `who` `w` `last` の出力と各項目の意味 | 実出力（`who(1)` の説明）。`w` の列の意味は `w(1)` による |
| Debian 13 の `last` が `wtmpdb`、`lastlog` が `lastlog2`、`lastb` が無い | 実出力（`dpkg -S`、`command -v`）。AlmaLinux 10 の `last` `lastb` `lastlog` の所属パッケージも実出力（`rpm -qf`） |
| `utmp` `wtmp` `btmp` `lastlog` の記録先 | 一般的な説明。Debian 13 では `/var/run/utmp` が見つからなかった（実出力）ため、**パスの細部は確認していない** |
| `ulimit` のソフト／ハードの挙動、`-n` が両方を変える、`-f` の単位 | 実出力（bash 5.2） |
| `limits.d` の設定が `su -l` と ssh のログインで効く | 実出力（`pam_limits`）。systemd のサービスに効かないことは `limits.conf(5)` による。**サービスでの実機確認はしていない**（`LimitNOFILE` の値だけ実出力） |
| `su` の4通りの環境の違い | 実出力（root から `su sec1`、`su -l`、`su -m`） |
| `sudo -u` `-i` `-s` の作業ディレクトリの違い | 実出力（sudo 1.9.16） |
| `/etc/sudoers` の既定、`%sudo`（Debian）、`%wheel`（AlmaLinux）、`@includedir` | 実出力 |
| `visudo -c` の構文エラーと `bad permissions, should be mode 0440` | 実出力 |
| `NOPASSWD:` の位置の誤りで `syntax error` | 実出力 |
| sudo の記録が `journalctl -t sudo` と `/var/log/auth.log` に残る | 実出力（Debian 13）。RPM 系の `/var/log/secure` は**未確認** |
| `ss -tulnp` の出力と `Local Address` の読み方、一般ユーザーでは `Process` が空 | 実出力 |
| `nmap -sT` の結果、`-sV`、`-F`、`-p-`、raw ソケットが無いとき一般ユーザーでは失敗 | 実出力（nmap 7.95） |
| `lsof -i` `fuser -v` `fuser -k` の出力 | 実出力 |
| `systemctl disable --now` `mask` `unmask` の動作 | 実出力（atd） |
| `ssh.service` が `enabled` で `ssh.socket` が `disabled`（Debian 13） | 実出力 |
| firewalld のゾーン一覧、既定ゾーン `public`、サービス `ssh` `dhcpv6-client`（AlmaLinux は `cockpit` も） | 実出力（Debian 13 の firewalld 2.3.1 と AlmaLinux 10 の `firewall-offline-cmd`） |
| `firewall-cmd --state` が `not running`、終了状態 252 | 実出力 |
| `firewall-offline-cmd` による永続設定の追加・削除と `/etc/firewalld/zones/public.xml` | 実出力 |
| `firewall-cmd` の実行時の動作（`--add-service` `--permanent` `--reload` `--runtime-to-permanent`） | `firewall-cmd(1)`。**デーモンがコンテナで応答せず実機の確認ができなかった** |
| `ufw` の `enable` `allow` `deny` `limit` `delete` と `status numbered`、`user.rules` の内容、`ufw allow ssh` が `22/tcp` と同じ | 実出力（ufw 0.36.2。ユーザー名前空間の中の iptables-nft で実行） |
| `ufw delete 番号` で v6 側が残る | 実出力。`ufw delete deny 23/tcp` で両方消えることは `ufw(8)` による（未実行） |
| AlmaLinux 10 に `ufw` が無い | 実出力（`dnf list --available ufw`） |
| `ssh-keygen` の既定が ed25519、鍵ごとの公開鍵のバイト数、フィンガープリント | `ssh-keygen(1)`。バイト数とフィンガープリントは実出力 |
| `ssh-copy-id`、権限、`bad ownership or modes`、`known_hosts` のハッシュ化、ホスト鍵の変更警告と `-R` | 実出力（OpenSSH 10.0p2） |
| `ssh-agent` `ssh-add` の `-l` `-L` `-d` `-D` | 実出力（`SSH_ASKPASS` で自動入力） |
| `ssh -A` / `ForwardAgent` の説明 | `ssh_config(5)`。**未実行** |
| `ssh_config` が「最初に得た値を使う」 | `ssh_config(5)` |
| `sshd -T` の既定値（Debian 13 と AlmaLinux 10） | 実出力 |
| ポート転送の `-L` `-R` `-D` の動作 | 実出力（`127.0.0.1` 同士のループバック。`ss` の待ち受けも実出力） |
| `GatewayPorts` が既定で `127.0.0.1` だけに待ち受けること、`AllowTcpForwarding no` による禁止 | `sshd_config(5)`・`ssh(1)` による。`allowtcpforwarding yes` が既定であることは実出力。禁止した状態は**未実行** |
| GnuPG の `~/.gnupg/` の構成、`gpg --batch --generate-key`、`--list-keys` `-K` の表示、暗号化・復号・署名・検証・改ざん検出・共通鍵・取り込みと信頼 | 実出力（GnuPG 2.4.7） |
| 取り込んだだけの鍵では `gpg -e` が `Unusable public key` | 実出力 |
| `~/.gnupg` の権限が緩いと `unsafe permissions` の警告 | 実出力 |
| `gpg-agent` の動作、ソケット、`gpgconf --kill` | 実出力 |
| `gpg-agent` が `ssh-agent` に似た役割 | 一般的な説明。ssh 用のソケット（`enable-ssh-support`）は**未確認** |
| **再確認 2026-12-11**：`visudo -c` は `/etc/sudoers.d/` のファイルが `0440` でなければ `bad permissions, should be mode 0440`（`0400` `0640` `0644` はいずれも警告）。`nmap -sT -Pn -F 127.0.0.1` は名前空間内のループバックで開いているポートだけを列挙（`22/tcp open ssh`、自前の `8000`）、`-sS` は非 root では `Couldn't open a raw socket`。`fuser -k -n tcp 8765` で使用中のプロセスを kill できる。`ufw allow 22/tcp`・`deny 23/tcp`・`allow from 192.0.2.0/24 to any port 3306 proto tcp` の後、`ufw status numbered` は IPv4 と IPv6 を別行に並べ（`[ 4] 22/tcp (v6)`）、`ufw delete 3` で番号指定、`ufw delete deny 23/tcp` で規則指定の削除ができ、v6 の規則も一緒に消える。`ufw` は権限が無いと `you must be root` | 実出力（Debian 13、`unshare -Urn` と自前のコンテナ） |
| **カード検証 2026-12-11**：`ufw deny 23/tcp` のあと、`ufw delete deny 23`・`ufw delete allow 23/tcp` は `Could not delete non-existent rule`（v6 も）、`ufw delete deny 23/tcp` は `Rules updated` と `Rules updated (v6)` で `ufw show added` が空になる（権限の警告は出るが規則の編集は通った）。`ssh-keygen` を `-t` なしで実行すると `ed25519`（Debian 13 の OpenSSH 10.0、AlmaLinux 10 の OpenSSH 9.9）。`usermod -L` `passwd -l` `passwd -d` のあとも鍵で入れ、`chage -E 0` のあとは `Connection closed`。`/etc/nologin` があると一般ユーザーの鍵ログインは `Connection closed`、root は成功 | 実出力（Debian 13 の使い捨てコンテナ内の sshd、AlmaLinux 10.3。`PasswordAuthentication=no` の鍵認証） |
| **再確認 2026-12-11（AlmaLinux 10.3）**：`sshd -T` の既定は `permitrootlogin yes`（`/etc/ssh/sshd_config.d/25-permitrootlogin.conf` が `PermitRootLogin yes` を置く。`sshd_config` 本体はコメントの `#PermitRootLogin prohibit-password`）、`passwordauthentication yes`、`maxauthtries 6`、`x11forwarding yes`、`usepam yes`。コンテナ内で `firewall-cmd --state` は D-Bus に繋がらず `DBUS_ERROR`（rc 36）。`firewall-offline-cmd` の既定ゾーンは `public`（サービスは `cockpit dhcpv6-client ssh`） | 実出力（AlmaLinux 10.3 のコンテナ） |
| LPIC-1 102-500 の 110.1〜110.3 の用語 | https://wiki.lpi.org/wiki/LPIC-1_Objectives_V5.0（2026-12-11 取得、User-Agent は `linuc-study-notes/1.0`） |
