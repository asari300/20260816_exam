# 範囲項目 → 理論書の節 → カード（101・102試験の範囲）

項目番号と主題の重要度は公式の範囲ページ（Version 11.0）による。本文は引用せず、項目の言い換え（扱うコマンド・ファイル名）だけを書く。
「カード」列は、カードを書く担当が埋める（カードIDを入れる）。空欄の項目は未カード化。

重要度：1.01=8、1.02=7、1.03=13、1.04=15、1.05=6、1.06=9、1.07=2（101 計60）、1.08=9、1.09=14、1.10=12、1.11=8、1.12=12、1.13=5（102 計60）

| 項目 | 内容（コマンド・ファイル） | 理論書 | 節 | カード |
| --- | --- | --- | --- | --- |
| 1.01.1 | SSH クライアントでのログインと切断（`ssh -i -p`、`logout` `exit` `^D`） | 01-environment.md | 1・2・3 | Z-ENV-001 Z-ENV-002 S-ENV-001 S-ENV-002 |
| 1.01.1 | コンソール・シリアルコンソール経由のログインと切断（`login`） | 01-environment.md | 1 | Z-ENV-003 |
| 1.01.1 | パスワード認証と秘密鍵（公開鍵）認証の違い | 01-environment.md | 3 | S-ENV-009 S-ENV-010 |
| 1.01.1 | シャットダウンと再起動（`shutdown` `reboot` `halt` `poweroff` `systemctl reboot/halt/poweroff`） | 01-environment.md | 4・5 | Z-ENV-004 Z-ENV-005 S-ENV-003 S-ENV-004 |
| 1.01.2 | ディストリビューションの選択 | 01-environment.md | 6 | S-ENV-011 |
| 1.01.2 | UEFI/BIOS の設定でブートメディアの優先順位を変える | 01-environment.md | 7 | S-ENV-012 |
| 1.01.2 | インストーラーで決める項目（GUI/CLI・パッケージグループ・パーティション `/` と swap・言語とタイムゾーン・ネットワーク・ユーザー） | 01-environment.md | 8 | S-ENV-005 |
| 1.01.2 | インストール後の確認（`uname` `lsblk`）、ホスト名（`/etc/hostname` `hostnamectl`） | 01-environment.md | 9・10 | Z-ENV-006 Z-ENV-007 S-ENV-007 S-ENV-008 |
| 1.01.3 | ディスプレイマネージャ（GDM, SDDM）、Wayland コンポジタ（GNOME, KDE Plasma）、XWayland、環境変数（`WAYLAND_DISPLAY` `DISPLAY`） | 01-environment.md | 11〜15 | Z-ENV-008 Z-ENV-009 Z-ENV-010 S-ENV-006 |
| 1.02.1 | UEFI/BIOS からブート完了までの手順 | 02-boot-process.md | 1 | Z-BOOT-007 |
| 1.02.1 | ブートターゲット（`multi-user.target` `graphical.target`）の変更（`systemctl get-default` `set-default` `isolate`） | 02-boot-process.md | 2・3 | Z-BOOT-001 Z-BOOT-002 |
| 1.02.1 | サービスやユニットの状態確認（`systemctl status` `is-active` `is-enabled`） | 02-boot-process.md | 4 | S-BOOT-001 |
| 1.02.1 | 実行状態の制御（`systemctl start` `stop` `restart`） | 02-boot-process.md | 5 | S-BOOT-009 |
| 1.02.1 | 自動起動と無効化（`systemctl enable` `disable` `mask` `unmask`） | 02-boot-process.md | 6 | Z-BOOT-003 Z-BOOT-004 S-BOOT-002 S-BOOT-003 |
| 1.02.2 | フォアグラウンドとバックグラウンド（`&` `bg` `fg` `jobs`） | 02-boot-process.md | 9 | Z-BOOT-005 S-BOOT-004 |
| 1.02.2 | セッション切断後も継続（`nohup` `tmux`） | 02-boot-process.md | 10 | Z-BOOT-006 S-BOOT-006 |
| 1.02.2 | プロセスの監視（`top` `ps` `pstree` `uptime`）と検索（`pgrep`） | 02-boot-process.md | 11・12 | Z-BOOT-008 |
| 1.02.2 | シグナルの送信（`kill` `pkill` `killall`） | 02-boot-process.md | 13 | S-BOOT-005 S-BOOT-007 S-BOOT-008 |
| 1.03.1 | ファイル・スペシャルファイル・ディレクトリのアクセス権（`chmod` `ls`） | 03-files.md | 1・2 | S-FILE-003 S-FILE-015 |
| 1.03.1 | SUID・SGID・スティッキービット | 03-files.md | 3 | Z-FILE-001 Z-FILE-002 Z-FILE-003 S-FILE-001 S-FILE-002 S-FILE-004 S-FILE-005 |
| 1.03.1 | ファイル作成マスク（`umask`） | 03-files.md | 4 | Z-FILE-004 S-FILE-006 |
| 1.03.1 | 所有者・所有グループの変更（`chown` `chgrp`） | 03-files.md | 5 | Z-FILE-005 S-FILE-007 |
| 1.03.2 | メタデータ（iノード番号・サイズ・タイムスタンプ・リンク数・所有者・アクセス権限） | 03-files.md | 6 | Z-FILE-006 Z-FILE-007 |
| 1.03.2 | `ls` `file` `touch` `cp` `mv` `rm` `mkdir` `rmdir` `cd` `pwd`、再帰コピー、再帰削除（`rm` `find`） | 03-files.md | 7・8 | S-FILE-014 |
| 1.03.2 | ワイルドカード（ファイル名のパターンマッチ） | 03-files.md | 9 | S-FILE-008 |
| 1.03.2 | `find` による検索と実行 | 03-files.md | 10 | Z-FILE-008 Z-FILE-009 S-FILE-009 |
| 1.03.2 | `tar` `gzip` `gunzip` `bzip2` `xz` | 03-files.md | 11 | Z-FILE-010 Z-FILE-015 S-FILE-010 |
| 1.03.3 | `ln` `ln -s`、`ls -lFi` での識別、コピーとリンクの違い、バージョン切り替えへの利用 | 03-files.md | 12・13 | S-FILE-011 S-FILE-012 |
| 1.03.4 | `find` `locate`（mlocate, plocate）`updatedb` `/etc/updatedb.conf` `type` `whereis` `which` | 03-files.md | 14 | Z-FILE-011 Z-FILE-012 S-FILE-013 |
| 1.03.4 | FHS の主要ディレクトリ | 03-files.md | 15 | Z-FILE-013 Z-FILE-014 |
| 1.04.1 | シェル変数と環境変数（`set` `unset` `export` `env` `echo`）、引用符、コマンド置換 | 04-commands.md | 2・3 | Z-CMD-001 Z-CMD-002 S-CMD-001 S-CMD-002 |
| 1.04.1 | コマンド履歴（`history` `.bash_history`） | 04-commands.md | 5 | Z-CMD-005 S-CMD-004 |
| 1.04.1 | コマンドの呼び出し（`bash` `pwd` `.` 相対パス・絶対パス） | 04-commands.md | 4 | Z-CMD-003 Z-CMD-004 S-CMD-003 |
| 1.04.1 | マニュアル（`man`） | 04-commands.md | 6 | Z-CMD-006 Z-CMD-007 |
| 1.04.2 | `cat` `head` `less` `sed` `sort` `tail` `uniq` `wc` `hexdump` | 04-commands.md | 7 | Z-CMD-008 Z-CMD-009 Z-CMD-010 Z-CMD-011 S-CMD-005 S-CMD-006 |
| 1.04.3 | リダイレクト（`<` `>` `>>` `2>&1`）、パイプ（`\|`）、`xargs`、`tee` | 04-commands.md | 8 | Z-CMD-012 Z-CMD-013 Z-CMD-014 S-CMD-008 S-CMD-009 S-CMD-010 S-CMD-017 |
| 1.04.4 | 正規表現、`sed` による置換、`grep` `grep -E` `grep -F` | 04-commands.md | 9・10 | Z-CMD-015 Z-CMD-018 S-CMD-007 S-CMD-011 S-CMD-012 S-CMD-013 S-CMD-015 |
| 1.04.5 | vi（`i` `a` `ESC` `h j k l` `x dd yy p u` `:w :wq :q!` `/ ?`）、`EDITOR` `nano` `emacs` | 04-commands.md | 11・12 | Z-CMD-016 Z-CMD-017 S-CMD-014 S-CMD-016 |
| 1.05.1 | リポジトリの管理と設定（`/etc/apt/sources.list` `sources.list.d/` `keyrings/`） | 05-packages.md | 2 | Z-PKG-001 S-PKG-001 |
| 1.05.1 | `apt` `apt-get` `apt-cache` `apt-file` による検索・インストール・更新・削除 | 05-packages.md | 3・4 | S-PKG-002 S-PKG-007 |
| 1.05.1 | `dpkg` でローカルの .deb を扱う、`dpkg-reconfigure` | 05-packages.md | 5・6 | Z-PKG-002 Z-PKG-007 S-PKG-003 |
| 1.05.2 | リポジトリの概念、追加・有効化、設定ファイル（`/etc/dnf/dnf.conf` `/etc/yum.repos.d/` `dnf config-manager` `epel-release`） | 05-packages.md | 8・9 | Z-PKG-005 Z-PKG-006 |
| 1.05.2 | `dnf` による検索（ファイル・ライブラリから）・インストール・更新・情報取得 | 05-packages.md | 10 | Z-PKG-004 |
| 1.05.2 | `rpm` でローカルの .rpm を扱う、バージョン・状態・依存・整合性・署名の確認 | 05-packages.md | 11・12 | S-PKG-004 S-PKG-005 S-PKG-006 |
| 1.05.2 | パッケージとファイルの対応（どのファイルを提供するか、どのパッケージから来たか） | 05-packages.md | 13 | Z-PKG-003 Z-PKG-004 |
| 1.06.1 | 周辺機器（カーネルモジュール）の有効・無効（`modprobe` `insmod` `rmmod` `lsmod`） | 06-disks.md | 2 | Z-DISK-001 |
| 1.06.1 | 記憶装置の違い（HDD・SSD・光学ストレージ） | 06-disks.md | 3 | Z-DISK-009 |
| 1.06.1 | ハードウェア情報の取得（`lsusb` `lspci` `/sys/` `/proc/` `/dev/`） | 06-disks.md | 1・4 | Z-DISK-002 |
| 1.06.1 | USB デバイスが認識されてから通知されるまで（sysfs・udev・D-Bus） | 06-disks.md | 5 | Z-DISK-003 |
| 1.06.2 | パーティションテーブルの形式（MBR・GPT） | 06-disks.md | 6 | Z-DISK-004 S-DISK-001 S-DISK-010 |
| 1.06.2 | UEFI と起動に必要なパーティション（ESP） | 06-disks.md | 7 | S-DISK-002 |
| 1.06.2 | `fdisk` `gdisk` `parted` | 06-disks.md | 8 | S-DISK-003 |
| 1.06.2 | 用途に沿った割り当て（`/` `/var` `/home` `/boot` スワップ） | 06-disks.md | 9 | Z-DISK-012 |
| 1.06.2 | LVM の基本概念（物理ボリューム・論理ボリューム・動的拡張・縮小） | 06-disks.md | 10 | Z-DISK-008 S-DISK-009 |
| 1.06.3 | ファイルシステムの種類と特徴（ext4・XFS・VFAT・exFAT・Btrfs・tmpfs） | 06-disks.md | 11 | Z-DISK-010 S-DISK-011 |
| 1.06.3 | `mkfs`、スワップ（`fallocate` `dd` `mkswap` `swapon` `swapoff`） | 06-disks.md | 12・13 | Z-DISK-005 Z-DISK-006 S-DISK-004 |
| 1.06.3 | `mount` `umount`、`/etc/fstab`、`df` `du`、`blkid` `lsblk`、UUID とラベル、`/media` | 06-disks.md | 14〜17 | Z-DISK-007 Z-DISK-011 S-DISK-005 S-DISK-006 S-DISK-007 S-DISK-008 |
| 1.07.1 | オープンソースソフトウェア（OSS）の定義 | 07-oss.md | 1 | S-OSS-003 |
| 1.07.1 | コピーレフトとパーミッシブ | 07-oss.md | 2 | Z-OSS-001 |
| 1.07.1 | 代表的なライセンス（GPL・LGPL・AGPL・MPL・Apache・BSD・MIT）の特徴 | 07-oss.md | 3〜5 | Z-OSS-002 Z-OSS-004 S-OSS-001 S-OSS-002 |
| 1.07.1 | ライセンスの違いの判断、ライセンスの確認方法 | 07-oss.md | 6・7 | S-OSS-001 S-OSS-003 |
| 1.07.1 | ディストリビューションとコミュニティ | 07-oss.md | 8 | Z-OSS-003 |
| 1.08.1 | ログイン／非ログイン／非対話シェルの起動ファイル（`/etc/profile` `/etc/bashrc` `/etc/bash.bashrc` `~/.bash_profile` `~/.bash_login` `~/.profile` `~/.bashrc` `~/.bash_logout`） | 08-shell.md | 1 | Z-SHELL-001 Z-SHELL-002 Z-SHELL-003 |
| 1.08.1 | `.` `source`、コマンドリスト（`;` `&&` `\|\|`） | 08-shell.md | 2・3 | Z-SHELL-004 S-SHELL-001 |
| 1.08.1 | `alias`、`PATH` | 08-shell.md | 4・5 | Z-SHELL-005 S-SHELL-008 S-SHELL-009 |
| 1.08.2 | 関数（`function`）、先頭行（`#!`）とシェルによる構文の互換性、スクリプトの位置・所有権・実行権（`chown` `chmod`） | 08-shell.md | 6・12・14 | Z-SHELL-010 S-SHELL-007 S-SHELL-010 S-SHELL-012 |
| 1.08.2 | `if` `case` `for` `while` `trap` | 08-shell.md | 9〜11・13 | S-SHELL-002 S-SHELL-006 S-SHELL-013 S-SHELL-014 S-SHELL-005 Z-SHELL-009 |
| 1.08.2 | 戻り値（`$?` `exit`） | 08-shell.md | 8 | S-SHELL-005 S-SHELL-014 |
| 1.08.2 | 引数（`$#` `$*` `$@` `$0` `$1..$n` `shift`） | 08-shell.md | 7 | Z-SHELL-006 Z-SHELL-007 Z-SHELL-008 S-SHELL-003 S-SHELL-004 |
| 1.08.2 | 利用者に依存しないスクリプト（`PATH`）、デバッグ（`bash -v` `bash -x`） | 08-shell.md | 14・15 | Z-SHELL-005 S-SHELL-011 |
| 1.09.1 | MAC アドレスと IP アドレス、ネットマスク・CIDR・サブネット化、パブリック／プライベート、ブロードキャスト | 09-network.md | 1〜3 | Z-NET-001 Z-NET-002 Z-NET-003 Z-NET-004 Z-NET-005 S-NET-001 S-NET-002 S-NET-003 |
| 1.09.1 | デフォルトゲートウェイ、ループバック、TCP・UDP・ICMP、ポート番号（22/SSH 25/SMTP 53/DNS 80/HTTP 123/NTP 443/HTTPS） | 09-network.md | 3・5・6・9 | Z-NET-006 Z-NET-007 Z-NET-008 Z-NET-009 S-NET-004 |
| 1.09.2 | インターフェース名と状態、`ip` | 09-network.md | 7・8 | S-NET-016 |
| 1.09.2 | NetworkManager（`nmcli` `nmtui` `/etc/NetworkManager/`）、Netplan（`netplan apply` `/etc/netplan/`）、ifupdown（`ifup` `ifdown` `/etc/network/interfaces`） | 09-network.md | 10〜12 | Z-NET-010 Z-NET-011 Z-NET-012 S-NET-007 |
| 1.09.2 | `iw`、`/etc/resolv.conf` `/etc/hosts` | 09-network.md | 13・14 | Z-NET-013 Z-NET-014 Z-NET-018 S-NET-008 S-NET-011 |
| 1.09.3 | `host` `dig` `ping` `nc` `ncat` `ss` `traceroute` `tracepath` | 09-network.md | 15〜18 | Z-NET-015 S-NET-009 S-NET-010 S-NET-015 |
| 1.09.3 | インターフェースの追加・起動・停止・削除、`ip route` でのデフォルトルート訂正 | 09-network.md | 8〜12・9 | S-NET-004 S-NET-005 S-NET-006 S-NET-016 S-NET-017 |
| 1.09.4 | `scp` `curl` `wget` `sha256sum` `md5sum` | 09-network.md | 20 | Z-NET-016 Z-NET-017 S-NET-012 S-NET-013 S-NET-014 |
| 1.10.1 | `useradd` `userdel` `usermod` `groupadd` `groupdel` `groupmod`、`passwd` `id` | 10-admin.md | 2〜4 | S-ADM-001 S-ADM-002 S-ADM-003 S-ADM-013 |
| 1.10.1 | `/etc/default/useradd` `/etc/login.defs` `/etc/skel/`、`/etc/passwd` `/etc/shadow` `/etc/group` | 10-admin.md | 1・5 | Z-ADM-001 Z-ADM-002 Z-ADM-003 Z-ADM-004 Z-ADM-014 |
| 1.10.2 | `crontab` `/var/spool/cron/` `/etc/crontab` `/etc/cron.{d,daily,hourly,monthly,weekly}/`、`/etc/cron.allow` `/etc/cron.deny` | 10-admin.md | 6 | Z-ADM-005 Z-ADM-006 Z-ADM-007 S-ADM-005 S-ADM-006 S-ADM-007 S-ADM-014 |
| 1.10.2 | `at` `atq` `atrm`、`/etc/at.allow` `/etc/at.deny` | 10-admin.md | 7 | Z-ADM-008 |
| 1.10.2 | `/etc/anacrontab` | 10-admin.md | 8・9 | Z-ADM-009 S-ADM-008 |
| 1.10.2 | systemd timer（`systemctl list-timers` `/etc/systemd/system/*.timer` `*.service`） | 10-admin.md | 10 | Z-ADM-010 S-ADM-009 |
| 1.10.3 | `LANG` `LC_ALL` `LC_*`、`locale` `localectl` | 10-admin.md | 12・13 | Z-ADM-011 Z-ADM-012 S-ADM-010 |
| 1.10.3 | 文字コード（ASCII・ISO-8859・Unicode・UTF-8・UTF-16・ISO-2022 系）、`iconv` | 10-admin.md | 14・15 | Z-ADM-013 S-ADM-011 S-ADM-012 |
| 1.11.1 | `date` `timedatectl`、`hwclock` | 11-services.md | 1〜3 | Z-SVC-001 S-SVC-001 |
| 1.11.1 | `/usr/share/zoneinfo/` `/etc/timezone` `/etc/localtime`、`TZ` `tzselect` | 11-services.md | 4・5 | Z-SVC-002 Z-SVC-003 S-SVC-002 S-SVC-003 |
| 1.11.1 | `chronyd` `chronyc` `chrony.conf`、`systemd-timesyncd` `/etc/systemd/timesyncd.conf` | 11-services.md | 6・7 | Z-SVC-004 Z-SVC-005 |
| 1.11.2 | `rsyslog.conf` `rsyslogd`、ファシリティ・優先度・アクション、`logger` | 11-services.md | 9・10 | Z-SVC-006 Z-SVC-007 S-SVC-004 S-SVC-005 |
| 1.11.2 | ログの送信と受信（中央のログサーバー） | 11-services.md | 11 | S-SVC-008 |
| 1.11.2 | `journalctl` `/etc/systemd/journald.conf` `/var/log/journal/`、`systemd-cat` | 11-services.md | 12・13 | Z-SVC-008 Z-SVC-010 S-SVC-006 S-SVC-009 |
| 1.11.2 | `logrotate` `/etc/logrotate.conf` `/etc/logrotate.d/` `/var/log/` | 11-services.md | 14 | Z-SVC-009 S-SVC-007 |
| 1.12.1 | シャドウパスワード（`/etc/passwd` `/etc/shadow`） | 12-security.md | 1 | Z-ADM-001 S-ADM-013 |
| 1.12.1 | `passwd` `usermod` `chage`、`/etc/login.defs` `/etc/nologin`、`TMOUT` | 12-security.md | 2〜4 | Z-SEC-001 Z-SEC-002 S-SEC-002 S-SEC-003 S-ADM-004 |
| 1.12.1 | `who` `w` `last`、`ulimit` | 12-security.md | 5・6 | Z-SEC-003 Z-SEC-004 S-SEC-011 |
| 1.12.1 | `visudo` `su` `sudo` `/etc/sudoers` `/etc/sudoers.d/` | 12-security.md | 7 | Z-SEC-005 S-SEC-001 S-SEC-004 |
| 1.12.2 | `ss` `nmap` `lsof` `fuser`、`systemctl` による停止 | 12-security.md | 9・10 | Z-SEC-006 Z-SEC-007 S-SEC-010 S-NET-010 |
| 1.12.2 | `firewalld` `firewall-cmd`（`--state` `--get-default-zone` `--list-all` `--add-service` `--remove-service` `--add-port` `--remove-port` `--permanent` `--reload`）、`ufw`（`status` `allow` `deny`） | 12-security.md | 11・12 | Z-SEC-008 Z-SEC-009 S-SEC-008 S-SEC-009 |
| 1.12.3 | 公開鍵暗号、`ssh-keygen` `ssh-agent` `ssh-add`、`rsa` `ecdsa` `ed25519` | 12-security.md | 14〜16 | Z-SEC-011 Z-SEC-013 S-SEC-006 S-SEC-005 |
| 1.12.3 | `/etc/ssh/ssh_config` `~/.ssh/config`、`~/.ssh/authorized_keys` `~/.ssh/known_hosts` `ssh-copy-id` | 12-security.md | 15・16 | Z-SEC-010 S-SEC-007 S-SEC-014 |
| 1.12.3 | SSH ポート転送 | 12-security.md | 17 | Z-SEC-012 S-SEC-013 |
| 1.12.3 | `gpg` `gpg-agent` `~/.gnupg/` | 12-security.md | 18 | Z-SEC-014 S-SEC-012 |
| 1.13.1 | 物理マシン・仮想マシン・コンテナの違い、ホスト型とハイパーバイザー型、KVM・VirtualBox・Xen | 13-virt-cloud.md | 1〜4 | Z-VIRT-001 Z-VIRT-002 Z-VIRT-003 Z-VIRT-004 |
| 1.13.1 | `systemd-detect-virt` `lscpu`、`docker container run` `docker container ls` | 13-virt-cloud.md | 5・6 | S-VIRT-001 S-VIRT-002 S-VIRT-003 S-VIRT-004 |
| 1.13.2 | 揮発性ストレージ・メンテナンス・再起動、リージョン選択 | 13-virt-cloud.md | 7 | Z-VIRT-006 S-VIRT-005 |
| 1.13.2 | 管理コンソールへのアクセス、多段階・多要素認証（MFA）、ワンタイムパスワード | 13-virt-cloud.md | 9 | Z-VIRT-005 S-VIRT-006 |
