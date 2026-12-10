---
title: 1.10 システム管理（アカウント管理・ジョブスケジューリング・ローカライゼーション）
order: 10
field: 1.10 システム管理
desc: useradd usermod userdel groupadd groupmod groupdel passwd chage id・/etc/passwd /etc/shadow /etc/group・/etc/default/useradd /etc/login.defs /etc/skel・crontab cron anacron at atq atrm・systemd timer・LANG LC_ALL LC_* locale localectl・ASCII ISO-8859 Unicode UTF-8 UTF-16 ISO-2022・iconv
---

# 1.10 システム管理

102試験の主題1.10（重要度の小計 **12**）。項目は 1.10.1「アカウント管理」（重要度5）、1.10.2「ジョブスケジューリング」（4）、1.10.3「ローカライゼーションと国際化」（3）。
**3つのファイル（`/etc/passwd` `/etc/shadow` `/etc/group`）の各フィールド**、**`useradd` / `usermod` / `passwd` / `chage` のどれがどのフィールドを変えるか**、**cron の書式と置き場所**、**cron・anacron・at・systemd timer の使い分け**、**`LANG` と `LC_*` の優先順位**が中心になる。

| 項目 | 内容 | 節 |
| --- | --- | --- |
| 1.10.1 | ユーザーとグループの追加・変更・削除（`useradd` `userdel` `usermod` `groupadd` `groupdel` `groupmod`） | 2・3 |
| 1.10.1 | 新規作成時の既定値（`/etc/default/useradd` `/etc/login.defs` `/etc/skel/`） | 5 |
| 1.10.1 | データベースの役割と複数グループ（`passwd` `id`、`/etc/passwd` `/etc/shadow` `/etc/group`） | 1・3・4 |
| 1.10.2 | cron と at の管理（`crontab` `at` `atq` `atrm`、`/var/spool/cron/` `/etc/crontab` `/etc/cron.{d,daily,hourly,monthly,weekly}/`） | 6・7・9 |
| 1.10.2 | 利用の許可と拒否（`/etc/cron.allow` `/etc/cron.deny` `/etc/at.allow` `/etc/at.deny`） | 7・9 |
| 1.10.2 | anacron（`/etc/anacrontab`） | 8 |
| 1.10.2 | systemd timer（`systemctl list-timers`、`/etc/systemd/system/*.timer` `*.service`） | 10 |
| 1.10.3 | ロケールと環境変数（`LANG` `LC_ALL` `LC_*`、`/usr/bin/locale` `localectl`） | 12・13 |
| 1.10.3 | 文字コード（ASCII・ISO-8859・Unicode・UTF-8・UTF-16・ISO-2022 系）と `iconv` | 14・15 |

実機の出力は **Debian 13 のコンテナ**（使い捨て。systemd を PID 1 にした）で取り、RPM 系の既定値は **AlmaLinux 10.3 のコンテナ**で確かめた。ユーザー名は `alice`、`user` など。

---

## 1. アカウントの3つのデータベース

ユーザー・グループ・パスワードの情報は **テキストファイル**に入っている。1行 = 1アカウント、フィールドは **`:` 区切り**。

| ファイル | 内容 | 権限（Debian 13） |
| --- | --- | --- |
| `/etc/passwd` | ユーザーの基本情報（**全員が読める**） | `644` `root:root` |
| `/etc/shadow` | **パスワードのハッシュと有効期限**（root だけ） | `640` `root:shadow` |
| `/etc/group` | グループとメンバー | `644` `root:root` |
| `/etc/gshadow` | グループのパスワードと管理者 | `640` `root:shadow` |

### `/etc/passwd`（7フィールド）

```console
$ getent passwd alice
alice:x:1001:1001:Alice Example:/home/alice:/bin/bash
```

| 位置 | 値 | 意味 |
| ---: | --- | --- |
| 1 | `alice` | ログイン名 |
| 2 | `x` | パスワード。**`x` は「`/etc/shadow` にある」**という印（昔はここにハッシュがあった） |
| 3 | `1001` | **UID** |
| 4 | `1001` | **主グループの GID** |
| 5 | `Alice Example` | **GECOS**（コメント、本名など。`useradd -c`） |
| 6 | `/home/alice` | ホームディレクトリ |
| 7 | `/bin/bash` | **ログインシェル**。ログインさせないアカウントは `/usr/sbin/nologin` |

### `/etc/shadow`（9フィールド）

```console
# getent shadow alice
alice:$y$(省略):20797:0:99999:7:::
```

| 位置 | 値 | 意味 | 変える道具 |
| ---: | --- | --- | --- |
| 1 | `alice` | ログイン名 | |
| 2 | `$y$...` | **パスワードのハッシュ**。`!` で始まると **ロック**、**`!` か `*` だけ**ならパスワードでログインできない、**空**ならパスワード無しでログインできる | `passwd`、`usermod -L/-U` |
| 3 | `20797` | **最終変更日**（1970-01-01 からの日数） | `chage -d` |
| 4 | `0` | **変更できるまでの最小日数** | `chage -m`、`passwd -n` |
| 5 | `99999` | **有効な最大日数**（`99999` は事実上無期限） | `chage -M`、`passwd -x` |
| 6 | `7` | **期限の何日前から警告するか** | `chage -W`、`passwd -w` |
| 7 | （空） | **猶予日数**（期限切れの後にもログインできる日数） | `chage -I`、`passwd -i` |
| 8 | （空） | **アカウントの失効日**（1970-01-01 からの日数） | `chage -E`、`usermod -e` |
| 9 | （空） | 予約 | |

ハッシュの先頭は **アルゴリズム**を表す（`$y$` yescrypt、`$6$` SHA-512、`$5$` SHA-256、`$1$` MD5）。Debian 13 と AlmaLinux 10 はどちらも `ENCRYPT_METHOD YESCRYPT`（`/etc/login.defs`）。

> **引っかけ**：`/etc/passwd` の2番目が **`x`** のとき、**パスワードが `x` なのではない**。`/etc/shadow` を見ろという印。
> **引っかけ**：**パスワードの有効期限（4〜7）** と **アカウントの失効日（8）** は別物。期限が切れたパスワードは変更すれば使えるが、**失効したアカウントは管理者が直すまで使えない**。

### `/etc/group`（4フィールド）

```console
$ getent group staff
staff:x:2000:alice
```

| 位置 | 値 | 意味 |
| ---: | --- | --- |
| 1 | `staff` | グループ名 |
| 2 | `x` | グループのパスワード（`/etc/gshadow`） |
| 3 | `2000` | **GID** |
| 4 | `alice` | **追加メンバー**（`,` 区切り）。**主グループとして持つユーザーはここに載らない** |

---

## 2. ユーザーを作る・変える・消す

| コマンド | 内容 |
| --- | --- |
| `useradd 名前` | 作成 |
| `usermod 名前` | 変更 |
| `userdel 名前` | 削除（**`-r` でホームとメールスプールも消す**） |
| `passwd 名前` | パスワードの設定・状態表示 |
| `chage` | パスワードの有効期限（節 4） |
| `id 名前` | UID・GID・所属グループを表示 |
| `getent passwd 名前` | データベース（`nsswitch.conf` の順）から引く |

### `useradd` のオプション

| オプション | 意味 | 変わるフィールド |
| --- | --- | --- |
| **`-m`** | **ホームを作り、`/etc/skel` の内容をコピー**（`-M` で作らない） | |
| `-d ホーム` | ホームのパス | passwd 6 |
| `-s シェル` | ログインシェル | passwd 7 |
| `-c コメント` | GECOS | passwd 5 |
| `-u UID` | UID を指定 | passwd 3 |
| `-g グループ` | **主グループ**（名前か GID） | passwd 4 |
| **`-G g1,g2`** | **追加グループ** | group 4 |
| `-e 日付` | アカウントの失効日（`YYYY-MM-DD`） | shadow 8 |
| `-f 日数` | パスワード失効後の猶予日数 | shadow 7 |
| `-r` | **システムアカウント**（小さい UID、既定ではホームを作らない） | |
| `-k ディレクトリ` | 雛形（既定 `/etc/skel`）を差し替える（`-m` と併用） | |
| `-D` | **既定値を表示・変更**（節 5） | |

```console
# useradd -m -s /bin/bash -c 'Alice Example' -G staff alice
# id alice
uid=1001(alice) gid=1001(alice) groups=1001(alice),2000(staff)
# ls -la /home/alice
drwx------ 2 alice alice 4096 Dec 10 17:34 .
-rw-r--r-- 1 alice alice  220 Jul 12 16:58 .bash_logout
-rw-r--r-- 1 alice alice 3526 Jul 12 16:58 .bashrc
-rw-r--r-- 1 alice alice  807 Jul 12 16:58 .profile
# getent shadow alice | cut -d: -f1-3
alice:!:20797
# passwd -S alice
alice L 2026-12-10 0 99999 7 -1
```

- **主グループ**は、ユーザーごとに **同名のグループが自動で作られる**（`USERGROUPS_ENAB yes`）ため `gid=1001(alice)` になる。
- 作った直後は **パスワードが `!`（未設定）**で、`passwd -S` の2列目が **`L`（ロック）**。パスワードを設定すると `P`。
- **`-m` を付けないとホームが作られない**（実機：`useradd -s /bin/bash bob` の後 `/home/bob` は無い。passwd には `/home/bob` と書かれる）。**Debian 13 では `-m` が要る**（`/etc/login.defs` に `CREATE_HOME` が無い）。**RPM 系（AlmaLinux 10）は `login.defs` の `CREATE_HOME yes` があるので、`-m` が無くても既定で作る**（節 5 の表。ホームが作られることまでは実行していない）。
- **`passwd -S` の2列目**：`P` パスワードあり、**`L` ロック**、**`NP` パスワード無し**。続く数字は 最終変更日、最小日数、最大日数、警告日数、猶予日数。

### `usermod`

`useradd` とほぼ同じオプションで **既存のユーザー**を変える。

| オプション | 意味 |
| --- | --- |
| `-c` `-s` `-u` `-g` `-e` `-f` | `useradd` と同じ |
| **`-aG g1,g2`** | **追加グループに足す**（`-a` は **`-G` と一緒にだけ**使う） |
| **`-G g1,g2`** | **追加グループを置き換える**（指定しなかったグループからは **外れる**） |
| `-d ホーム` | ホームのパスを変える。**`-m` を足すと中身も移動** |
| `-l 新名` | **ログイン名を変える**（ホームとグループ名は **変わらない**） |
| **`-L`** / **`-U`** | **ロック**／アンロック（ハッシュの先頭に `!` を付ける／外す） |

```console
# usermod -G devs alice          # 追加グループを devs に置き換えた
# id alice
uid=1001(alice) gid=1001(alice) groups=1001(alice),2001(devs)       # staff から外れた
# usermod -aG staff alice
# id alice
uid=1001(alice) gid=1001(alice) groups=1001(alice),2000(staff),2001(devs)
# usermod -L alice
# passwd -S alice
alice L 2026-12-10 0 99999 7 -1
# getent shadow alice | cut -d: -f2 | cut -c1-8
!$y$j9T$                         # ハッシュの前に ! が付いた
# usermod -U alice
```

> **引っかけ**：**`usermod -G グループ` は追加グループを置き換える**。元のグループから外れる。足したいときは **`-aG`**（`-a` だけでは使えない）。
> **引っかけ**：**`usermod -l 新名` は名前だけ**。ホームのパスは `/home/旧名` のまま、同名の主グループも旧名のまま（実機：`alyce` に変えた後も `getent group alice` が残り、ホームは `/home/alice2`）。`-d 新ホーム -m` と `groupmod -n` を別に実行する。
> **引っかけ**：**`usermod -L` は「パスワードでのログイン」を止める**だけ。**鍵認証（SSH）は止まらない**ことがある（`sshd` の設定による）。確実に止めるには `usermod -e 1`（失効日を過去にする）か、シェルを `/usr/sbin/nologin` にする。

### `userdel`

```console
# useradd -m carol; userdel carol       # -r なし
# ls -ld /home/carol | awk '{print $3, $4}'
1003 1003                                # ホームは残り、所有者は「誰でもない」番号だけ
# useradd -m dave; userdel -r dave
userdel: dave mail spool (/var/mail/dave) not found
# ls -d /home/dave
ls: cannot access '/home/dave': No such file or directory
```

**`-r` が無いとホームは残る**。所有者の UID が別のユーザーに再割り当てされると、**その人に他人のファイルが見えてしまう**。

### Debian の `adduser` と `useradd`

Debian 系には **`adduser`**（`deluser` `addgroup`）という **対話式の上位コマンド**もある（Perl の補助スクリプト。`/usr/sbin/adduser` を実機で確認）。`adduser` は ホームの作成・パスワードの入力まで一度にやる。**RPM 系には無く、`useradd` を使う**。LinuC の項目に挙がるのは `useradd` `usermod` `userdel`。

---

## 3. グループ

| コマンド | 内容 |
| --- | --- |
| `groupadd グループ` | 作成（`-g GID`、`-r` システムグループ） |
| `groupmod -n 新名 旧名` | **名前を変える**（GID は変わらない。新旧を逆にすると、新名のグループが無くて失敗する） |
| `groupmod -g 新GID グループ` | **GID を変える**（そのグループ名でファイルを持つものの GID は **自動では変わらない**） |
| `groupdel グループ` | 削除 |
| `id [ユーザー]` | UID・GID・グループ |
| `groups [ユーザー]` | 所属グループ名 |
| `gpasswd -a ユーザー グループ` | メンバーを足す（`-d` で外す）。項目名には無い |

```console
# groupmod -n developers devs
# getent group developers
developers:x:2001:alice
# groupmod -g 2100 developers
developers:x:2100:alice
# groupdel developers
# getent group developers; echo "rc=$?"
rc=2
# useradd -g staff erin
# groupdel staff
groupdel: cannot remove the primary group of user 'erin'
```

> **引っかけ**：**ユーザーの主グループになっているグループは消せない**（先にユーザーの主グループを変えるか、ユーザーを消す）。
> **引っかけ**：`id` の `gid=` は **主グループ**、`groups=` に **主グループと追加グループ**が全部並ぶ。ログインし直さないと **グループの変更は今のセッションに反映されない**。

### 主グループと追加グループ

| | 主グループ | 追加グループ |
| --- | --- | --- |
| 保存 | `/etc/passwd` の4番目（GID） | `/etc/group` の4番目（メンバー） |
| **新しく作るファイルのグループ** | **これになる** | ならない |
| 数 | **1つ** | 複数 |
| 設定 | `useradd -g`、`usermod -g` | `useradd -G`、`usermod -aG` |

---

## 4. パスワードと有効期限：`passwd`、`chage`

| やりたいこと | コマンド | 変わるフィールド |
| --- | --- | --- |
| 自分のパスワードを変える | `passwd` | shadow 2、3 |
| 他人のパスワードを変える（root） | `passwd 名前` | 同上 |
| 状態の表示 | `passwd -S 名前` | － |
| **ロック／アンロック** | `passwd -l` / `-u` | shadow 2（`!`） |
| **パスワードを削除（空にする）** | `passwd -d` | shadow 2 |
| **次回ログイン時に変更させる** | `passwd -e`（`chage -d 0`） | shadow 3 を 0 に |
| 最小日数 / 最大日数 | `passwd -n` / `-x`（`chage -m` / `-M`） | shadow 4 / 5 |
| 警告日数 / 猶予日数 | `passwd -w` / `-i`（`chage -W` / `-I`） | shadow 6 / 7 |
| 失効日 | `chage -E 日付`（`usermod -e 日付`） | shadow 8 |
| **一覧で見る** | **`chage -l 名前`**（一般ユーザーは自分だけ） | － |

```console
# chage -m 7 -M 90 -W 14 -I 30 -E 2027-06-30 alice
# chage -l alice
Last password change					: Dec 10, 2026
Password expires					: Mar 10, 2027
Password inactive					: Apr 09, 2027
Account expires						: Jun 30, 2027
Minimum number of days between password change		: 7
Maximum number of days between password change		: 90
Number of days of warning before password expires	: 14
# getent shadow alice | sed -E 's/^(alice:\$y\$)[^:]*:/\1(hash):/'
alice:$y$(hash):20797:7:90:14:30:20999:
```

`Password expires` は **最終変更日 + 最大日数**（`Dec 10 + 90 日 = Mar 10`）。`Password inactive` は それに **猶予日数**を足した日。`shadow` の4〜8番目と、`chage -l` の行が **1対1**に対応する。

```console
# chage -d 0 alice                          # 次回ログインで変更を強制
# chage -l alice | head -2
Last password change					: password must be changed
Password expires					: password must be changed
# su - alice -c true
You are required to change your password immediately (administrator enforced).
Current password:
```

```console
# usermod -e 1 alice; chage -l alice | grep 'Account expires'
Account expires						: Jan 02, 1970
# usermod -e "" alice; chage -l alice | grep 'Account expires'
Account expires						: never
```

> **引っかけ**：**`passwd -l`（パスワードのロック）と `usermod -e`（アカウントの失効）は別の仕組み**。`passwd -l` は **ハッシュを無効にするだけ**。
> **引っかけ**：**`chage` は一般ユーザーが自分のものを変えられない**（`chage: Permission denied`、実機）。参照（`-l`）だけ自分の分を見られる。
> **引っかけ**：`chage -d 0` で `Last password change` が **`password must be changed`** と表示される。次のログインで変更するまで使えない。
> **引っかけ**：`passwd -d` は **パスワードを空に**する（`passwd -S` が **`NP`**）。**認証なしでログインできる状態**になるので普通は使わない。

---

## 5. 新規作成時の既定値：`/etc/default/useradd`、`/etc/login.defs`、`/etc/skel/`

`useradd` は **3か所**から既定値を読む。

| 場所 | 内容 | 例 |
| --- | --- | --- |
| **`/etc/default/useradd`** | `useradd` の **既定のシェル・ホームの親・雛形・猶予日数**など。**`useradd -D` で表示し、`useradd -D -s /bin/bash` で書き換える** | `SHELL=` `HOME=` `SKEL=` `INACTIVE=` `EXPIRE=` |
| **`/etc/login.defs`** | **UID・GID の範囲、パスワードの有効期限の既定、`umask`、ホームの権限、ハッシュの方式**など（`login.defs(5)`） | `UID_MIN` `PASS_MAX_DAYS` `HOME_MODE` `USERGROUPS_ENAB` `ENCRYPT_METHOD` |
| **`/etc/skel/`** | **雛形**。`useradd -m` でホームにコピーされるファイル | `.bashrc` `.profile` |

```console
# useradd -D
GROUP=100
GROUPS=
HOME=/home
INACTIVE=-1
EXPIRE=
SHELL=/bin/sh
SKEL=/etc/skel
USRSKEL=/usr/etc/skel
CREATE_MAIL_SPOOL=no
LOG_INIT=yes
```

### 変更が **どの新規ユーザーに効くか**を確かめた（実機）

```console
# sed -i 's/^PASS_MAX_DAYS.*/PASS_MAX_DAYS\t90/; s/^PASS_MIN_DAYS.*/PASS_MIN_DAYS\t2/; s/^PASS_WARN_AGE.*/PASS_WARN_AGE\t14/; s/^HOME_MODE.*/HOME_MODE\t0750/' /etc/login.defs
# useradd -m newbie
# getent shadow newbie | cut -d: -f1,3-6
newbie:20797:2:90:14                    # 新規ユーザーには 2・90・14 が入った
# stat -c '%a' /home/newbie
750                                     # ホームの権限も HOME_MODE のとおり
# getent shadow alice | cut -d: -f1,3-6
alice:20797:0:99999:7                   # 既存のユーザーは変わらない
# useradd -D -s /bin/bash
# useradd -m newbie2; getent passwd newbie2
newbie2:x:3002:3002::/home/newbie2:/bin/bash
# echo welcome > /etc/skel/WELCOME.txt; useradd -m newbie3; ls -A /home/newbie3
.bash_logout  .bashrc  .profile  WELCOME.txt
```

> **引っかけ**：**`/etc/login.defs` の `PASS_MAX_DAYS` を直しても、既存のユーザーには効かない**。**これから作るユーザーの既定値**を決めるだけ。既存のユーザーは `chage` で直す。`/etc/skel` も同様（作成済みのホームには影響しない）。
> **引っかけ**：`/etc/skel` の内容は **`-m` でホームを作るときだけ**コピーされる。

### Debian 系と RPM 系の既定値（実機）

| | Debian 13 | AlmaLinux 10.3 |
| --- | --- | --- |
| `useradd -D` の `SHELL` | `/bin/sh` | **`/bin/bash`** |
| `CREATE_MAIL_SPOOL` | `no` | **`yes`** |
| `login.defs` の `CREATE_HOME` | 無し（`-m` が要る） | **`yes`** |
| `login.defs` の `UMASK` | 無し（PAM が設定） | **`022`** |
| `HOME_MODE` | `0700` | `0700` |
| `MAIL_DIR` | `/var/mail` | `/var/spool/mail` |
| `UID_MIN` | 1000 | 1000 |
| **`SYS_UID_MIN`〜`SYS_UID_MAX`** | （無し。システムアカウントは `useradd -r`） | **201〜999** |
| `PASS_MAX_DAYS` | 99999 | 99999 |
| `ENCRYPT_METHOD` | YESCRYPT | YESCRYPT |
| `/etc/skel` の中身 | `.bash_logout` `.bashrc` `.profile` | `.bash_logout` `.bash_profile` `.bashrc` |
| 管理者グループ | `sudo` | **`wheel`**（`/etc/sudoers` に `%wheel ALL=(ALL) ALL`） |

---

## 6. cron：定期的な実行

**cron** は **決まった時刻・間隔**でコマンドを実行する。デーモンは `cron`（Debian）または `crond`（RPM 系）。

### 書式（**5つの時刻フィールド＋コマンド**）

```text
# .---------------- 分 (0 - 59)
# |  .------------- 時 (0 - 23)
# |  |  .---------- 日 (1 - 31)
# |  |  |  .------- 月 (1 - 12)
# |  |  |  |  .---- 曜日 (0 - 7。0 と 7 が日曜)
# |  |  |  |  |
# *  *  *  *  *  コマンド
  30 3  *  *  1    /usr/local/bin/backup.sh
```

| 書き方 | 意味 |
| --- | --- |
| `*` | すべて |
| `1,15` | リスト（1日と15日） |
| `1-5` | 範囲（月〜金） |
| `*/10` | 間隔（10分ごと） |
| `0 */2 * * *` | 2時間ごと（毎時0分） |
| `@reboot` `@daily` `@weekly` `@monthly` `@hourly` | 起動時・毎日・毎週・毎月・毎時 |

**日と曜日を両方指定すると「どちらかに合えば」実行される**（AND ではなく OR）。`30 3 1 * 1` は「毎月1日 **または** 毎週月曜」の3:30。

### ユーザーの crontab

| コマンド | 内容 |
| --- | --- |
| `crontab -e` | 編集（`EDITOR` のエディタが開く） |
| `crontab -l` | 一覧 |
| `crontab -r` | **全削除**（確認なし） |
| `crontab ファイル` | **ファイルの内容に置き換える** |
| `crontab -u ユーザー` | 他のユーザーの（root のみ） |

ユーザーの crontab は **`/var/spool/cron/`** 以下に **ユーザー名のファイル**として置かれる。**直接編集しない**（`crontab -e` を使う）。

| | Debian 13 | AlmaLinux 10 |
| --- | --- | --- |
| ユーザーの crontab | **`/var/spool/cron/crontabs/ユーザー`**（`-rw------- user crontab`） | **`/var/spool/cron/ユーザー`**（ディレクトリは `drwx------`） |

```console
$ crontab -l
MAILTO=""
* * * * * echo "ran at $(date +\%T) PATH=$PATH SHELL=$SHELL HOME=$HOME" >> /tmp/cron_user.log 2>&1
$ cat /tmp/cron_user.log
ran at 17:37:01 PATH=/usr/bin:/bin SHELL=/bin/sh HOME=/home/user
```

出力から読めること：**cron の環境は最小限**。**`PATH=/usr/bin:/bin`、`SHELL=/bin/sh`**、`HOME` は実行ユーザーのホーム。**ログインシェルの設定（`~/.bash_profile` など）は読まれない**。

> **引っかけ**：cron のジョブが **端末では動くのに cron からは動かない**ときは、**`PATH` が違う**（フルパスで書く）。`crontab` の先頭で `PATH=...` や `SHELL=/bin/bash` と **変数を指定できる**。
> **引っかけ**：**`%` は改行と解釈される**。`date +%T` と書くと **`%` 以降が標準入力として渡され、コマンドが壊れる**（実機：`date +%T` のまま登録した行は、ジョブの記録に `date +)` と切れて出た）。**`\%` と書く**。
> **引っかけ**：書式が壊れたファイルは登録できない（実機：5フィールド未満で `bad day-of-week`、`errors in crontab file, can't install.`）。
> **引っかけ**：`crontab -r` は **確認なしで全部消える**。`crontab -e` と `-r` はキーが近いので、`crontab -l > backup` で控える習慣を。

### システムの crontab

| 場所 | 書式 | 内容 |
| --- | --- | --- |
| **`/etc/crontab`** | **6番目に「ユーザー名」が入る** | システム全体の予定。直接編集する |
| **`/etc/cron.d/`** | **同じ（ユーザー名つき）** | **パッケージが置く断片**。1ファイル1ジョブ群 |
| `/etc/cron.hourly/` `daily/` `weekly/` `monthly/` | **ジョブのスクリプトを置く**（時刻の書式は無い） | `run-parts` が実行する |

```console
$ cat /etc/crontab
SHELL=/bin/sh
PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
# m h dom mon dow user  command
17 *	* * *	root	cd / && run-parts --report /etc/cron.hourly
25 6	* * *	root	test -x /usr/sbin/anacron || { cd / && run-parts --report /etc/cron.daily; }
47 6	* * 7	root	test -x /usr/sbin/anacron || { cd / && run-parts --report /etc/cron.weekly; }
52 6	1 * *	root	test -x /usr/sbin/anacron || { cd / && run-parts --report /etc/cron.monthly; }
```

`/etc/crontab` と `/etc/cron.d/` には **ユーザー名の列**がある（`user` の crontab には無い）。`run-parts` は **ディレクトリ内の実行可能なファイルを順に実行**する。ファイル名の規則：

```console
# ls /etc/cron.daily
0anacron  apt-compat  dpkg  logrotate  man-db  myjob  myjob.sh  noexec  plocate
# run-parts --test /etc/cron.daily        # 実行される予定のものだけを表示
/etc/cron.daily/0anacron
/etc/cron.daily/apt-compat
/etc/cron.daily/dpkg
/etc/cron.daily/logrotate
/etc/cron.daily/man-db
/etc/cron.daily/myjob
/etc/cron.daily/plocate
```

`myjob.sh`（**ドットを含む名前**）と `noexec`（**実行権なし**）は **実行されない**（実機。Debian の `run-parts` は英数字と `_` `-` だけの名前を対象にする）。

> **引っかけ**：`/etc/cron.daily/` に **`backup.sh` と拡張子を付けたスクリプトを置くと動かない**（Debian 系の `run-parts`）。**実行権（`chmod +x`）も必要**。
> **引っかけ**：`/etc/cron.hourly` の実行は `/etc/crontab` の `17 * * * *` による（**毎時17分**）。時刻は `/etc/crontab` の行で決まる。

### cron の利用制限：`/etc/cron.allow`、`/etc/cron.deny`

| ファイル | 意味 |
| --- | --- |
| `/etc/cron.allow` が **ある** | **載っているユーザーだけ**が `crontab` を使える（`cron.deny` は無視される） |
| `/etc/cron.allow` が無く `/etc/cron.deny` が **ある** | **載っているユーザーだけが使えない** |
| **どちらも無い** | Debian 系は **全員が使える**（`crontab(1)`） |

```console
# echo user > /etc/cron.deny
$ crontab -l
You (user) are not allowed to use this program (crontab)
See crontab(1) for more information
# rm /etc/cron.deny; echo root > /etc/cron.allow
$ crontab -l
You (user) are not allowed to use this program (crontab)       # allow に載っていないので拒否
# rm /etc/cron.allow
$ crontab -l
no crontab for user
```

AlmaLinux 10 は **空の `/etc/cron.deny` が最初から置かれている**（実機）。空なので全員が使える。

---

## 7. `at`：一度だけ実行する

`at` は **指定した時刻に1回だけ**コマンドを実行する。デーモンは `atd`。

```console
$ echo 'echo "at ran as $(id -un) in $(pwd)" > /tmp/at_out' | at now + 1 minute
warning: commands will be executed using /bin/sh
job 1 at Thu Dec 10 17:40:00 2026
$ atq
1	Thu Dec 10 17:40:00 2026 a user
$ at -c 1 | tail -3                         # ジョブの中身（環境変数と cd つき）
...
echo "at ran as $(id -un) in $(pwd)" > /tmp/at_out
$ cat /tmp/at_out                           # 1分後
at ran as user in /tmp
$ atq                                       # 実行後は消える
$ echo x | at 23:59; atq; atrm 2; atq
```

| コマンド | 内容 |
| --- | --- |
| `at 時刻` | 標準入力（または `-f ファイル`）のコマンドを実行。**Ctrl+D で入力終了** |
| `atq`（`at -l`） | 待ち行列の一覧（ジョブ番号・予定時刻・キュー名・ユーザー） |
| `atrm 番号`（`at -r`） | ジョブを削除 |
| `at -c 番号` | ジョブの内容を表示 |

| 時刻の書き方 | 例（実機の結果は現在時刻 17:40 を基準にした） |
| --- | --- |
| 絶対 | `at 23:59`、`at 4pm`（**過ぎていれば翌日**。実機：`4pm` は `Fri Dec 11 16:00`） |
| 相対 | `at now + 2 hours`（`19:40`）、`now + 1 minute` |
| 日付つき | `noon tomorrow`（`Fri Dec 11 12:00`）、`midnight`（`00:00`）、`teatime`（16:00） |

- **cron は繰り返し、`at` は1回**。`at` の実行は **`/bin/sh`**（`warning: commands will be executed using /bin/sh`）で、**ジョブを登録したときの環境変数とカレントディレクトリ**が再現される（実機：`pwd` が `/tmp`）。
- 時刻は **分で丸められる**（`now + 1 minute` が `17:40:00` ちょうど）。

### `at` の利用制限：`/etc/at.allow`、`/etc/at.deny`

cron と **同じ考え方**。`/etc/at.allow` があれば **載っているユーザーだけ**、無ければ `/etc/at.deny` に **載っていないユーザー**が使える。

```console
# echo user > /etc/at.deny
$ echo x | at now + 5 minutes
You do not have permission to use at.
```

> **引っかけ**：Debian 系の **`/etc/at.deny` には既定でシステムアカウント名（`alias` `backup` `bin` …）が入っている**（実機）。`at.allow` が **あるが中身が足りない**と、使えるはずのユーザーが **`You do not have permission to use at.`** になる。
> **引っかけ**：**`cron.allow` / `at.allow` が存在すると、`deny` は読まれない**。空の `allow` は **誰も使えない**。

---

## 8. anacron：止まっていた間の分を実行する

cron は **その時刻に電源が入っていないとジョブを飛ばす**。**anacron** は **「前回いつ実行したか」を記録**し、**起動後に遅れた分を実行**する。ノート PC のように **常時は起動していない機器**向け。

**書式（`/etc/anacrontab`）：`周期（日）  遅延（分）  識別名  コマンド`**。

```console
$ cat /etc/anacrontab
SHELL=/bin/sh
PATH=/usr/local/sbin:/usr/local/bin:/sbin:/bin:/usr/sbin:/usr/bin
HOME=/root
LOGNAME=root

# These replace cron's entries
1	5	cron.daily	run-parts --report /etc/cron.daily
7	10	cron.weekly	run-parts --report /etc/cron.weekly
@monthly	15	cron.monthly	run-parts --report /etc/cron.monthly
@yearly	20	cron.yearly	run-parts --report /etc/cron.yearly
```

| フィールド | 意味 |
| --- | --- |
| 周期 | **何日ごとか**（`1` 毎日、`7` 毎週、`@monthly` 毎月） |
| 遅延 | 起動してから **何分待って**から実行するか（同時に走るのを避ける） |
| 識別名 | **タイムスタンプのファイル名**（`/var/spool/anacron/識別名`）に使われる |
| コマンド | 実行するコマンド |

| | cron | anacron |
| --- | --- | --- |
| 最小の単位 | **分** | **日** |
| 時刻の指定 | 指定できる（毎日 3:30 など） | 指定できない（`START_HOURS_RANGE` の範囲内で実行） |
| 電源が切れていたら | **飛ばす** | **次の起動後に実行** |
| 一般ユーザーが使えるか | 使える（`crontab`） | **ふつう root（システム用）** |

実際は **cron が毎時 `anacron` を呼ぶ**形で組み合わさっている。上の `/etc/crontab` に `test -x /usr/sbin/anacron || { ... run-parts ... }` とあり、**anacron が入っていれば cron の `cron.daily` の行は実行されず、anacron に任される**（Debian 系）。

AlmaLinux 10 の `/etc/anacrontab`（実機）は同じ形式で、`RANDOM_DELAY=45`、`START_HOURS_RANGE=3-22` が付き、`nice run-parts /etc/cron.daily` となっている。`/etc/cron.hourly/0anacron` と `/etc/cron.d/0hourly` が置かれている（中身の確認はしていない）。

---

## 9. 使い分け：cron・anacron・at・systemd timer

| | cron | anacron | at | systemd timer |
| --- | --- | --- | --- | --- |
| 繰り返し | **する** | する（日単位） | **しない（1回）** | する（OnCalendar）／しない（一度だけ） |
| 最小の周期 | 分 | 日 | － | **秒**（`AccuracySec` で制御） |
| 電源が切れていた分 | 飛ばす | **実行する** | 飛ばす | **`Persistent=true` で実行する** |
| 設定 | `crontab -e` | `/etc/anacrontab` | `at` コマンド | **`.timer` と `.service` の2つのユニット** |
| ログ | `journalctl -u cron`（Debian）、`/var/log/cron`（RPM） | 同 | メールまたは出力なし | **`journalctl -u 名前.service`** |
| 依存関係・資源制限 | 無い | 無い | 無い | **systemd の機能（`After=` `MemoryMax=` など）が使える** |

---

## 10. systemd timer

**タイマーユニット（`.timer`）が、同名のサービスユニット（`.service`）を起動する**。2つのファイルを `/etc/systemd/system/` に置く。

```ini
# /etc/systemd/system/demo-job.service
[Unit]
Description=Demo job run by a timer

[Service]
Type=oneshot
ExecStart=/bin/sh -c 'echo "demo-job ran at $(date +%%T)" >> /tmp/timer_out.log'
```

```ini
# /etc/systemd/system/demo-job.timer
[Unit]
Description=Run demo-job every minute

[Timer]
OnCalendar=*-*-* *:*:00
Persistent=true
AccuracySec=1s

[Install]
WantedBy=timers.target
```

```console
# systemctl daemon-reload
# systemd-analyze verify /etc/systemd/system/demo-job.service /etc/systemd/system/demo-job.timer; echo "rc=$?"
rc=0
# systemctl enable --now demo-job.timer
Created symlink '/etc/systemd/system/timers.target.wants/demo-job.timer' → '/etc/systemd/system/demo-job.timer'.
# systemctl list-timers --all --no-pager | head -3
NEXT                            LEFT LAST                           PASSED UNIT                         ACTIVATES
Thu 2026-12-10 17:41:00 UTC      41s -                                   - demo-job.timer               demo-job.service
Thu 2026-12-10 22:39:22 UTC 4h 59min Thu 2026-12-10 13:42:54 UTC         - apt-daily.timer              apt-daily.service
# cat /tmp/timer_out.log                  # 1分後
demo-job ran at 17:41:00
# systemctl status demo-job.service --no-pager | head -4
○ demo-job.service - Demo job run by a timer
     Loaded: loaded (/etc/systemd/system/demo-job.service; static)
     Active: inactive (dead) since Thu 2026-12-10 17:41:00 UTC; 22s ago
TriggeredBy: ● demo-job.timer
```

| 点 | 内容 |
| --- | --- |
| **有効にするのはタイマー** | `systemctl enable --now 名前.timer`。**サービス側は `enable` しない**（`is-enabled` が `static`） |
| 名前の対応 | `foo.timer` が **`foo.service`** を起動する（`Unit=` で変えられる） |
| `[Install]` は **timer 側** | `WantedBy=timers.target` |
| `Type=oneshot` | 実行して終わるジョブ。終わるとサービスは `inactive (dead)`（`status` に `TriggeredBy: ● demo-job.timer` と出る） |
| `%` | **ユニットファイルでは `%` が特殊**（`%T` などの指定子）。**`date +%%T` と2つ書く**。cron の `\%` とは違う |
| 確認 | **`systemctl list-timers`**（`--all` で非アクティブも）。`NEXT` 次回、`LEFT` 残り、`LAST` 前回、`PASSED` 経過 |
| 文法の検査 | `systemd-analyze verify ファイル` |
| 時刻式の確認 | `systemd-analyze calendar '式'` |

### `[Timer]` の主な設定

| 設定 | 意味 |
| --- | --- |
| **`OnCalendar=`** | **時計の時刻**（`cron` 型）。`daily`、`Mon *-*-* 03:30:00` など |
| **`OnBootSec=`** | **起動してから**の経過時間（モノトニック） |
| **`OnUnitActiveSec=`** | **サービスを前回起動してから**の経過時間（繰り返し） |
| `OnStartupSec=` `OnActiveSec=` | systemd の起動後／タイマー自身の起動後 |
| **`Persistent=true`** | **電源が切れていて実行できなかった分を、次の起動時に実行**（`OnCalendar` と使う。anacron と同じ働き） |
| `RandomizedDelaySec=` | 実行時刻をランダムにずらす |
| `AccuracySec=` | 許容する誤差（**既定は1分**） |

```console
$ systemd-analyze calendar 'Mon *-*-* 03:30:00'
Normalized form: Mon *-*-* 03:30:00
    Next elapse: Mon 2026-12-14 03:30:00 UTC
$ systemd-analyze calendar daily
Normalized form: *-*-* 00:00:00
$ systemd-analyze calendar '*-*-1 04:00'
Normalized form: *-*-01 04:00:00
```

| `OnCalendar` の略記 | 意味 |
| --- | --- |
| `minutely` `hourly` `daily` `weekly` `monthly` | 毎分・毎時・毎日（0時）・毎週（月曜0時）・毎月（1日0時） |
| `*-*-* 03:30:00` | 毎日 3:30 |
| `Mon *-*-* 03:30` | 毎週月曜の 3:30 |

Debian 13 には **パッケージが入れたタイマー**がすでに並んでいる（`apt-daily.timer` `dpkg-db-backup.timer` `man-db.timer` `fstrim.timer` `logrotate.timer` `anacron.timer` など。実機）。**`logrotate` は cron でなくタイマーで動く環境が多い**（1.11.2）。

> **引っかけ**：**`.timer` だけ書いても動かない**。対応する **`.service` が必要**。`.timer` を **`enable` していないと起動後に動かない**。ユニットを書いたら **`systemctl daemon-reload`**。
> **引っかけ**：**`OnCalendar` は時刻、`OnBootSec` `OnUnitActiveSec` は経過時間**。「起動の5分後から1時間ごと」は `OnBootSec=5min` と `OnUnitActiveSec=1h`。
> **引っかけ**：`AccuracySec` の **既定は1分**。秒単位の精度が要るなら小さくする（実機：`AccuracySec=1s` で `17:41:00` ちょうどに実行された。一方 `systemd-run --on-active=5` の一時タイマーは 7 秒待っても動かなかった）。

---

## 11. 判断の型（ジョブ）

| 状況 | まず疑う答え |
| --- | --- |
| 毎日 3:30 に実行 | cron `30 3 * * *`、または timer の `OnCalendar` |
| 電源が切れていても必ず実行 | anacron、timer の `Persistent=true` |
| 来週の水曜に1回だけ | `at` |
| cron では動かず端末では動く | `PATH`（`/usr/bin:/bin`）、環境変数、`%` の `\` |
| `/etc/cron.daily` のスクリプトが動かない | 実行権・名前のドット（Debian） |
| システムの cron の書式 | **ユーザー名の列**がある（`/etc/crontab`、`/etc/cron.d/`） |
| 特定のユーザーだけ cron 禁止 | `/etc/cron.deny` に書く。`cron.allow` があれば allow だけが有効 |
| `.timer` を作ったが動かない | `.service`、`daemon-reload`、`enable --now` |
| 次の実行予定を見る | `systemctl list-timers` |

---

## 12. ロケール：`LANG`、`LC_*`、`LC_ALL`

**ロケール**は **言語・地域・文字コードに合わせた表示や並べ方**の設定。例：`ja_JP.UTF-8`（**言語 `ja`・地域 `JP`・文字コード `UTF-8`**）。

| 環境変数 | 内容 |
| --- | --- |
| **`LANG`** | **既定のロケール**。個別の `LC_*` が未設定のときに使われる |
| `LC_CTYPE` | 文字の分類・文字コード |
| `LC_COLLATE` | **並べ替えの順序**（`sort` `ls`） |
| `LC_TIME` | 日付と時刻の表示 |
| `LC_NUMERIC` | 数値の書式（小数点・桁区切り） |
| `LC_MONETARY` | 通貨 |
| `LC_MESSAGES` | メッセージの言語（`ls` のエラーなど） |
| **`LC_ALL`** | **すべての `LC_*` と `LANG` を上書き**（最優先） |

**優先順位は `LC_ALL` ＞ 個別の `LC_*` ＞ `LANG`**。

```console
$ LANG=ja_JP.UTF-8 LC_TIME=C bash -c 'locale | grep -E "^(LANG|LC_TIME|LC_MESSAGES|LC_ALL)"'
LANG=ja_JP.UTF-8
LC_TIME=C
LC_MESSAGES="ja_JP.UTF-8"
LC_ALL=
$ LANG=ja_JP.UTF-8 LC_TIME=C LC_ALL=en_US.UTF-8 bash -c 'locale | grep -E "^(LANG|LC_TIME|LC_MESSAGES|LC_ALL)"'
LANG=ja_JP.UTF-8
LC_TIME="en_US.UTF-8"
LC_MESSAGES="en_US.UTF-8"
LC_ALL=en_US.UTF-8
```

`locale` の出力で **引用符が付いているものは「LANG などから決まった値」**、**付いていないものは「自分で設定した値」**。`LC_TIME=C` は自分で設定した（引用符なし）ので `LANG` に勝つ。**`LC_ALL` を設定すると `LC_TIME=C` も `en_US.UTF-8` に上書きされる**。

### `locale` コマンド

| コマンド | 内容 |
| --- | --- |
| `locale` | 現在の設定（`LANG` と各 `LC_*`） |
| `locale -a` | **生成済み（使える）ロケール**の一覧 |
| `locale -m` | **使える文字コード**の一覧 |
| `locale charmap` | 現在の文字コード名 |

```console
$ locale -a
C
C.utf8
POSIX
en_US.utf8
ja_JP.utf8
```

### 日付の表示が変わる（実機）

```console
$ LANG=C date -d '2026-12-10 15:04:05' '+%c | %A %B'
Thu Dec 10 15:04:05 2026 | Thursday December
$ LANG=ja_JP.UTF-8 date -d '2026-12-10 15:04:05' '+%c | %A %B'
2026年12月10日 15時04分05秒 | 木曜日 12月
```

### スクリプトで `LANG=C`（`LC_ALL=C`）にする理由

`C`（または `POSIX`）は **何も地域化しない基準のロケール**。スクリプトでは **出力形式と並べ順が環境で変わらない**ように、`LC_ALL=C` を指定する。

| 変わるもの | `LC_ALL=C` | `en_US.UTF-8` |
| --- | --- | --- |
| **`sort` の順序** | **ASCII の順**（大文字が先） | 辞書順（大文字小文字をまとめる） |
| 日時・メッセージの言語 | 英語 | ロケールの言語 |
| `wc -m` の文字数 | **バイト数**（日本語を数えない） | 文字数 |

```console
$ LC_ALL=C sort /tmp/words | tr '\n' ' '
Apple Banana apple banana cherry
$ LC_ALL=en_US.UTF-8 sort /tmp/words | tr '\n' ' '
apple Apple banana Banana cherry
```

> **引っかけ**：`sort` の結果が **環境で違う**のは `LC_COLLATE`（`LANG`）のせい。**スクリプトの結果を固定したい・コマンドの出力を解析したい**ときは **`LC_ALL=C`**（`LANG=C` だけでは `LC_ALL` や個別の `LC_*` が設定されていると負ける）。
> **引っかけ**：**`LANG` を変えても、そのロケールが生成されていなければ効かない**（`locale -a` に無い名前は `C` と同じ扱いになる）。

---

## 13. ロケールを設定する：`localectl`、Debian 系と RPM 系

| | Debian 系 | RPM 系（AlmaLinux 10） |
| --- | --- | --- |
| 生成するロケールの選択 | **`/etc/locale.gen`**（行頭の `#` を外す）→ **`locale-gen`** | **`glibc-langpack-ja`** のような **言語パックを入れる**（`dnf install`） |
| システムの既定の保存先 | **`/etc/default/locale`** | **`/etc/locale.conf`** |
| 設定のコマンド | `update-locale LANG=ja_JP.UTF-8`、`dpkg-reconfigure locales` | **`localectl set-locale LANG=ja_JP.UTF-8`** |
| 確認 | `locale`、`locale -a`、`localectl status` | 同じ |

```console
# sed -i 's/^# \(ja_JP.UTF-8 UTF-8\)/\1/' /etc/locale.gen
# locale-gen
Generating locales (this might take a while)...
  ja_JP.UTF-8... done
Generation complete.
# update-locale LANG=ja_JP.UTF-8
# cat /etc/default/locale
#  File generated by update-locale
LANG=ja_JP.UTF-8
# localectl status | head -1
System Locale: LANG=ja_JP.UTF-8
```

**`localectl`** は systemd の **ロケール・キーマップ（`VC Keymap`）・X11 のレイアウト**の設定コマンド。

| コマンド | 内容 |
| --- | --- |
| `localectl status` | 現在の設定 |
| `localectl set-locale LANG=...` | システムのロケールを変える（RPM 系は `/etc/locale.conf` に書く） |
| `localectl list-locales` | 使えるロケール |
| `localectl set-keymap` `set-x11-keymap` | キーマップ |

> **引っかけ**：**Debian 系はロケールを「生成」してから使う**（`/etc/locale.gen` → `locale-gen`）。RPM 系は **パッケージ（langpack）**。**設定のファイルも違う**（`/etc/default/locale` と `/etc/locale.conf`）。
> **引っかけ**：システムの既定を変えても、**ログイン中のシェルの環境変数は変わらない**。ログインし直す。

AlmaLinux 10 のコンテナでは `glibc-langpack-ja` を入れると `locale -a` に `ja_JP.eucjp` と `ja_JP.utf8` が出た。`/etc/locale.conf` と `localectl` は存在した（実機）。

---

## 14. 文字コードとエンコード方式

**文字コード**は **文字に付けた番号**、**エンコード方式**は **その番号をバイト列にする方法**。

| 名前 | 内容 | 1文字のバイト数 |
| --- | --- | --- |
| **ASCII** | 英数字と記号の **7ビット**（0〜127）。すべての基礎 | 1 |
| **ISO-8859**（`ISO-8859-1` など） | **8ビットで欧州の言語**を足す。`-1` は西欧（Latin-1）、`-15` は Latin-1 にユーロ記号などを足したもの | 1 |
| **Unicode** | **世界中の文字に番号（コードポイント）を付けた規格** | （方式による） |
| **UTF-8** | Unicode の **可変長**エンコード。**ASCII と互換**。日本語は **3バイト** | **1〜4** |
| **UTF-16** | Unicode の **2バイトまたは4バイト**エンコード。**BOM**（バイト順マーク）で並びを示す | 2 または 4 |
| **EUC-JP** | 日本語の古いエンコード（UNIX で使われた） | 1または2〜3 |
| **Shift_JIS**（`CP932`） | 日本語の古いエンコード（Windows で使われた） | 1〜2 |
| **ISO-2022-JP** | 日本語の **7ビット**エンコード（**エスケープシーケンスで文字集合を切り替える**。メールで使われた） | 可変 |

**ISO-2022 系**は「各言語・地域向けのエンコード方式の系列」で、日本語は `ISO-2022-JP`、韓国語は `ISO-2022-KR`、中国語は `ISO-2022-CN` と地域ごとにある。

文字列 `Aあ漢`（「A」「あ」「漢」）を各方式で見る（実機、16進ダンプ）。

```console
$ hexdump -C u8.txt                                       # UTF-8
00000000  41 e3 81 82 e6 bc a2 0a                           |A.......|
$ iconv -f UTF-8 -t EUC-JP u8.txt | hexdump -C
00000000  41 a4 a2 b4 c1 0a                                 |A.....|
$ iconv -f UTF-8 -t SHIFT_JIS u8.txt | hexdump -C
00000000  41 82 a0 8a bf 0a                                 |A.....|
$ iconv -f UTF-8 -t ISO-2022-JP u8.txt | hexdump -C
00000000  41 1b 24 42 24 22 34 41  1b 28 42 0a              |A.$B$"4A.(B.|
$ iconv -f UTF-8 -t UTF-16 u8.txt | hexdump -C
00000000  ff fe 41 00 42 30 22 6f  0a 00                    |..A.B0"o..|
$ iconv -f UTF-8 -t UTF-16BE u8.txt | hexdump -C
00000000  00 41 30 42 6f 22 00 0a                           |.A0Bo"..|
```

| 方式 | `A` | `あ` | `漢` |
| --- | --- | --- | --- |
| UTF-8 | `41`（1バイト） | `e3 81 82`（**3バイト**） | `e6 bc a2`（3バイト） |
| EUC-JP | `41` | `a4 a2`（2バイト） | `b4 c1` |
| Shift_JIS | `41` | `82 a0` | `8a bf` |
| ISO-2022-JP | `41` | `1b 24 42` **24 22** `1b 28 42`（**ESC `$B` ～ ESC `(B`** で挟む） | `34 41`（同じ区間の中） |
| UTF-16（BOM つき） | `ff fe`（BOM）`41 00` | `42 30`（リトルエンディアン） | `22 6f` |

- **UTF-16 の BOM `ff fe`** は **リトルエンディアン**、`fe ff` は ビッグエンディアン。`UTF-16LE` `UTF-16BE` は **BOM なし**（`iconv` が付けるのは `UTF-16` だけ）。
- UTF-16 では **ASCII の `A` も 2バイト**（`41 00`）。**ASCII の中に `00` が混ざる**ので、テキストとして扱うと壊れる。
- **ISO-2022-JP は7ビット**（すべてのバイトが `7f` 以下）で、**エスケープで切り替える**。

> **引っかけ**：**UTF-8 は ASCII と互換**（ASCII の文字は1バイトで同じ値）。**UTF-16 は互換でない**。
> **引っかけ**：`wc -c` は **バイト数**、`wc -m` は **文字数**（ロケールが UTF-8 のとき）。`Aあ漢\n` は 8バイト・4文字（実機。`LC_ALL=C` では `wc -m` も 8）。
> **引っかけ**：`file -i` は **文字コードの推測**で、**間違えることがある**（実機：EUC-JP のファイルを `charset=iso-8859-1` と判定した）。

---

## 15. 文字コードの変換：`iconv`

```console
$ iconv -f UTF-8 -t EUC-JP u8.txt > euc.txt     # -f 元、-t 先
$ iconv -f EUC-JP -t UTF-8 euc.txt
Aあ漢
$ iconv -f UTF-8 -t EUC-JP -o out.txt u8.txt    # -o で出力ファイルを指定
$ iconv -l | tr ' ' '\n' | grep -c .            # 対応する名前の数（Debian 13）
1180
```

| オプション | 意味 |
| --- | --- |
| **`-f 文字コード`** | **変換元** |
| **`-t 文字コード`** | **変換先** |
| `-l` | 使える文字コードの一覧 |
| `-o ファイル` | 出力先（無ければ標準出力） |
| **`-c`** | **変換できない文字を取り除く**（エラーにしない） |
| `//TRANSLIT` | **近い文字に置き換える**（`-t ASCII//TRANSLIT`） |
| `//IGNORE` | 変換できない文字を無視する |

**間違いの例**（実機）。

```console
$ iconv -f UTF-8 -t UTF-8 euc.txt            # EUC-JP のファイルを UTF-8 と思って読む
Aiconv: illegal input sequence at position 1
$ echo $?
1
$ iconv -f UTF-8 -t ASCII u8.txt             # ASCII に無い文字を変換する
Aiconv: illegal input sequence at position 1
$ iconv -f UTF-8 -t ASCII//TRANSLIT u8.txt
A??
$ printf 'caf\xc3\xa9\n' | iconv -f UTF-8 -t ASCII//TRANSLIT
cafe
$ iconv -c -f UTF-8 -t ASCII u8.txt
A
```

- **`-c` を付けても終了コードは 1**（実機：glibc 2.41。変換できない文字を捨てて出力は最後まで出るが、`$?` は 0 にならない）。
- **`-f` を間違えると `illegal input sequence`**（終了コード 1）。**変換元の文字コードが分からないと、元に戻せない**。
- `//TRANSLIT` は **`é` → `e`** のように近い文字にするが、**対応が無いものは `?`**（日本語は `??`）。
- 変換結果は **標準出力に出る**。**元のファイルは変わらない**。`iconv -f ... file > file` と **同じファイルに書くと空になる**（シェルのリダイレクトが先に開くため）。別名にして置き換える。

---

## 16. 判断の型（アカウントとロケール）

| 状況 | まず疑う答え |
| --- | --- |
| `/etc/passwd` の2番目が `x` | パスワードは `/etc/shadow` にある |
| ホームごとユーザーを消す | `userdel -r` |
| グループを足す（元を残す） | `usermod -aG` |
| `usermod -G` で元のグループが消えた | `-G` は置き換え。`-a` が必要 |
| ログイン名を変えたらホームが変わらない | `usermod -l` は名前だけ。`-d -m` を別に |
| パスワードを一時的に使えなくする | `usermod -L`（`passwd -l`） |
| アカウントそのものを止める | `usermod -e 1`（失効日） |
| 次回ログインで変更させる | `chage -d 0`（`passwd -e`） |
| 新規ユーザーの既定の期限を変える | `/etc/login.defs`（既存のユーザーには効かない） |
| 新規ユーザーのホームに入れるファイル | `/etc/skel/` |
| 既定のシェルを変える | `useradd -D -s` |
| 優先順位 | **`LC_ALL` ＞ `LC_*` ＞ `LANG`** |
| スクリプトで並び順・言語を固定 | `LC_ALL=C` |
| ロケールが効かない | `locale -a` に無い。Debian は `locale-gen`、RPM は langpack |
| 文字化け | 変換元の文字コードを確認し `iconv -f ... -t UTF-8` |

---

## 〔補足〕LPIC-1（102-500）のみで問われる点、旧版にしかない点（カードにしない）

LinuC 11.0 の項目の一覧に名前が無い、または LPIC-1 側にだけ挙がるもの。LinuC 11.0 の学習ではカードにしない。

- **LPIC-1 107.1**：`getent`（本文では使った）。特別な目的の **制限付きアカウント**を作る知識。
- **LPIC-1 107.2**：**`systemd-run`**（一時的なタイマー。本文で試したが LinuC の項目名には無い）。
- **LPIC-1 107.3**：`LC_*` の一覧、`TZ`、`tzselect`、`timedatectl`、`date`（LinuC では 1.11.1 の項目）。
- **LPIC-1 108.3（MTA）**：cron の出力はメールで送られるため、`MAILTO` の意味に MTA が関わる（本文の `MAILTO=""` は出力を捨てる指定。実機で `No MTA installed, discarding output` と出た）。MTA の設定（`~/.forward` `newaliases` `mailq` `postfix` `sendmail` `exim`）は LinuC 11.0 の範囲に無い。
- 出典：https://wiki.lpi.org/wiki/LPIC-1_Objectives_V5.0（2026-12-11 取得。User-Agent は自己紹介つきの `linuc-study-notes/1.0`。項目名と用語だけを参照）。

---

## 事実 → 根拠

| 事実 | 根拠 |
| --- | --- |
| `/etc/passwd` 7フィールド、`/etc/shadow` 9フィールド、`/etc/group` 4フィールド | 実出力（`getent`）。`passwd(5)` `shadow(5)` `group(5)`（フィールドの意味。本文の表は man の項目の言い換え） |
| `/etc/passwd` `/etc/group` は `644`、`/etc/shadow` `/etc/gshadow` は `640 root:shadow` | `ls -l` の実出力（Debian 13） |
| ハッシュの先頭 `$y$` が yescrypt、`ENCRYPT_METHOD YESCRYPT` | 実出力（`/etc/shadow`、`/etc/login.defs`。Debian 13 と AlmaLinux 10）。`$6$` `$5$` `$1$` の対応は `crypt(5)` の一般的な説明で本環境では確認していない |
| `useradd -m -s -c -G`、`usermod -G` は置き換え・`-aG` は追加、`-L`/`-U`、`-d -m`、`-l`（ホームとグループ名は変わらない） | 実出力 |
| 作成直後の `passwd -S` は `L`、パスワード設定後は `P`、`passwd -d` で `NP` | 実出力 |
| `userdel` に `-r` が無いとホームが残り、所有者が番号になる | 実出力 |
| 主グループは `groupdel` できない、`groupmod -n` `-g` | 実出力 |
| `chage -l` と shadow の4〜8フィールドの対応、`chage -d 0`、`usermod -e 1`、一般ユーザーは `chage` で変更できない | 実出力 |
| `/etc/login.defs` の `PASS_*` `HOME_MODE` は新規ユーザーにだけ効く、`useradd -D -s` は `/etc/default/useradd` を書き換える、`/etc/skel` を `-m` でコピー、`-k` で差し替え | 実出力（Debian 13。実行後に元へ戻した） |
| Debian と AlmaLinux 10 の `useradd -D`、`login.defs`、`/etc/skel` の違い | 実出力（両方。AlmaLinux 10.3 のコンテナ） |
| Debian の `adduser` `deluser` `addgroup` が `/usr/sbin` にある | `command -v` の実出力。RPM 系に無いことは確認していない（AlmaLinux 10 の最小構成のコンテナには `adduser` コマンドを入れていない） |
| `usermod -L` では鍵認証が止まらないことがあるという説明、`userdel` がログイン中のユーザーを拒むこと | 一般的な説明。**確認していない**（カードに使わない） |
| `wheel` が RPM 系の管理者グループ、`%wheel ALL=(ALL) ALL` | 実出力（AlmaLinux 10.3 の `/etc/sudoers`、`getent group wheel`）。Debian 側の `sudo` グループは本環境の `/etc/sudoers` では確認していない（1.12.1 で扱う） |
| crontab のユーザー用の置き場所（Debian `/var/spool/cron/crontabs/`、RPM `/var/spool/cron/`） | 実出力（Debian 13 は `ls -l`、AlmaLinux 10 は `ls -ld /var/spool/cron`（ユーザーのファイルまでは作っていない）） |
| cron の環境（`PATH=/usr/bin:/bin`、`SHELL=/bin/sh`）、`%` の問題と `\%`、`MAILTO=""`、書式エラー | 実出力（Debian 13、cron 3.0pl1。実際に1分待って実行させた） |
| `/etc/crontab` の書式（ユーザー名の列）、`/etc/cron.d/` | 実出力。`cron.d` の動作も実際に実行した（`cron.d ran as root`） |
| `run-parts` はドットを含む名前と実行権のないファイルを実行しない | 実出力（`run-parts --test`）。Debian の `run-parts(8)` の規則。**RPM 系の規則は未確認** |
| `cron.allow` と `cron.deny` の優先と動作 | 実出力。`crontab(1)` の説明。どちらも無いときの既定は Debian 系で実出力（`crontab -l` が `no crontab for user`）、**RPM 系は未確認**（空の `/etc/cron.deny` が置かれていることだけ確認した） |
| `at` の動作（`atq` `atrm` `at -c`、時刻の指定、分の丸め、`/bin/sh`、ディレクトリの再現） | 実出力（at 3.2.5 相当、Debian 13） |
| `at.allow` と `at.deny` の動作、Debian の `at.deny` の既定内容 | 実出力。`at.allow` が存在すると使えない（この環境ではテスト用に作られていた）。**再確認 2026-12-11**：`apt-get download at` した deb（3.2.5-2.2）の `/etc/at.deny` は 24 行のシステムアカウント名（`alias` `backup` `bin` `daemon` `ftp` …）で、権限 `0640 root:daemon` |
| **再確認 2026-12-11**：`crontab(1)` は「`cron.allow` があれば載っている者だけ。無く `cron.deny` があれば載っていない者だけ。どちらも無いときは設定によって root だけか全員」「両方あれば `cron.allow` が優先」「Debian の標準では全員」。日と曜日は「少なくとも一方が合えば」実行。`@reboot` `@yearly`（=`@annually`）`@midnight`（=`@daily`）`@hourly` がある | `crontab(1)`・`crontab(5)`（Debian 13 の man ページ） |
| **再確認**：`usermod -a` を `-G` なしで使うと使い方の表示で終了（rc 2）。存在しないグループを `-aG` で指定すると `group 'nogroupxx' does not exist`（rc 6）。UID の重複は `useradd -u` が `UID 1001 is not unique`（rc 4）。`useradd -r` でシステムアカウント（Debian では GID 991・UID 985 のように 999 以下）、ホームは作らない。`passwd -l` のあと `passwd -u` はパスワード未設定だと `unlocking the password would result in a passwordless account` で拒否される | 実出力（Debian 13） |
| **再確認**：`run-parts` は名前が `^[a-zA-Z0-9_-]+$` などに合うものだけ（ドット付きは対象外）。`systemd.timer(5)`：`AccuracySec=` の既定は 1min、`Persistent=` は `OnCalendar=` のタイマーにだけ効く。`systemd-analyze calendar` で `weekly` は `Mon *-*-* 00:00:00`、`monthly` は `*-*-01 00:00:00`、`hourly` は `*-*-* *:00:00` | `run-parts(8)`、`systemd.timer(5)`、実出力（Debian 13） |
| **再確認**：`LC_ALL=C` の `wc -m` はバイト数（8）、UTF-8 では文字数（4）。`LC_ALL=C sort` は `Apple Banana apple banana cherry` | 実出力（Debian 13） |
| `/etc/anacrontab` の書式、AlmaLinux 10 の `RANDOM_DELAY` `START_HOURS_RANGE` | 実出力（cronie-anacron 1.7.0）。`anacron` を実際に実行して遅延分が走ることまでは確認していない（`anacron(8)` の説明） |
| `systemd-analyze verify/calendar`、`list-timers`、`enable --now`、`Persistent`、`%%` | 実出力（Debian 13、systemd 257）。`Persistent=true` の再起動後の動作は確認していない（`systemd.timer(5)`） |
| `OnBootSec` と `OnUnitActiveSec` | `systemd.timer(5)` の説明。`systemd-analyze verify` で構文だけ確認（実行は未確認） |
| `AccuracySec` の既定が1分 | `systemd.timer(5)`。実機では `AccuracySec=1s` で定刻に実行されたことと、`--on-active=5` が7秒で動かなかったことを確認 |
| `LC_ALL` ＞ `LC_*` ＞ `LANG`、`locale` の引用符 | 実出力（上の `bash -c` の2つの実行）。`locale(1)` `locale(7)` |
| `sort` の順序の違い（`C` と `en_US.UTF-8`）、`wc -m` の違い | 実出力 |
| `/etc/locale.gen`・`locale-gen`・`update-locale`・`/etc/default/locale` | 実出力（Debian 13） |
| `/etc/locale.conf` と `glibc-langpack-ja`、`localectl` | AlmaLinux 10.3 の実出力（`ls /etc/locale.conf`、`locale -a`）。`localectl set-locale` の書き込み先（`/etc/locale.conf`）は実行しておらず、`localectl(1)` と `locale.conf(5)` の説明による |
| `iconv` の動作（`-f` `-t` `-c` `-o`、`//TRANSLIT`、`illegal input sequence`、終了コード 1） | 実出力（glibc 2.41。Debian 13）。`//IGNORE` が `illegal input sequence` を出しながら出力する挙動は実機で確認した（使い方は勧めない） |
| 各エンコードのバイト列（UTF-8 3バイト、EUC-JP、Shift_JIS、ISO-2022-JP のエスケープ、UTF-16 の BOM） | 実出力（`hexdump -C`） |
| `file -i` の推測が外れた | 実出力 |
| ISO-8859-15 が Latin-1 にユーロ記号などを足したもの、Shift_JIS と CP932 の関係、ISO-2022-KR/CN の存在 | 一般的な説明。本環境では確認していない（カードに使わない） |
| **再確認 2026-12-11**：`useradd bob`（`-m` 無し）は Debian ではホームを作らない。`usermod -G` は補助グループを置き換え、`-aG` は追加。`groupdel` は主グループだと `cannot remove the primary group of user`。`userdel` は `-r` 無しでホームを残し、所有者は数値 UID のまま（UID は再利用されうる）。`chage -d 2026-12-10 -M 90 -I 5` で `Password expires` は 2027-03-10、`Password inactive` は 2027-03-15。`su user -c pwd` は元の `/root`、`su -l`・`su -` はホーム。ソフト制限をハード制限より大きくする（`ulimit -Sn 800; ulimit -Hn 600` の後の状態）操作は `Invalid argument` で失敗（rc 1）。`date -d '2026-12-10 +90 days'` は 2027-03-10。`TZ=Asia/Tokyo` で 2026-12-11 00:00 JST、`TZ=JST-9` も同じ（POSIX 形式は符号が逆）、綴り違いは UTC のまま略称だけが `Asia`。`iconv -f UTF-8 -t ASCII` は `illegal input sequence at position 3`（rc 1）、`-c` は黙って捨てる（rc 1）、`//TRANSLIT` は `é` を `e`。`UTF-8` の `A あ 漢` は 8 バイト、`UTF-16` は 10 バイト、`EUC-JP` は 6 バイト | 実出力（Debian 13） |
| **カード検証 2026-12-11**：`groupadd dev` のあと `groupmod -n developers dev` で GID 1000 のまま名前だけが変わる。`groupmod -g developers dev` は `invalid group ID 'developers'`、`groupmod developers dev` は Usage。UTF-8 のロケールで `printf 'あ' \| wc -c` は 3、`wc -m` は 1 | 実出力（Debian 13） |
| **再確認 2026-12-11（AlmaLinux 10.3）**：`/var/spool/cron/ユーザー` は `-rw------- root root`（`crontab -u` で root が作った場合）、`logrotate` パッケージは `logrotate.timer` と `logrotate.service` を持つ | 実出力（`rpm -ql`、`ls -l`） |
| LPIC-1 102-500 の 107.1〜107.3 の用語 | https://wiki.lpi.org/wiki/LPIC-1_Objectives_V5.0（2026-12-11 取得、User-Agent は `linuc-study-notes/1.0`） |
