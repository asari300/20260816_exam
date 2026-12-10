# 範囲項目 → 理論書の節 → カード（101試験の範囲）

項目番号と主題の重要度は公式の範囲ページ（Version 11.0）による。本文は引用せず、項目の言い換え（扱うコマンド・ファイル名）だけを書く。
「カード」列は、カードを書く担当が埋める（カードIDを入れる）。空欄の項目は未カード化。

重要度：1.01=8、1.02=7、1.03=13、1.04=15、1.05=6、1.06=9、1.07=2（計60）

| 項目 | 内容（コマンド・ファイル） | 理論書 | 節 | カード |
| --- | --- | --- | --- | --- |
| 1.01.1 | SSH クライアントでのログインと切断（`ssh -i -p`、`logout` `exit` `^D`） | 01-environment.md | 1・2・3 |  |
| 1.01.1 | コンソール・シリアルコンソール経由のログインと切断（`login`） | 01-environment.md | 1 |  |
| 1.01.1 | パスワード認証と秘密鍵（公開鍵）認証の違い | 01-environment.md | 3 |  |
| 1.01.1 | シャットダウンと再起動（`shutdown` `reboot` `halt` `poweroff` `systemctl reboot/halt/poweroff`） | 01-environment.md | 4・5 |  |
| 1.01.2 | ディストリビューションの選択 | 01-environment.md | 6 |  |
| 1.01.2 | UEFI/BIOS の設定でブートメディアの優先順位を変える | 01-environment.md | 7 |  |
| 1.01.2 | インストーラーで決める項目（GUI/CLI・パッケージグループ・パーティション `/` と swap・言語とタイムゾーン・ネットワーク・ユーザー） | 01-environment.md | 8 |  |
| 1.01.2 | インストール後の確認（`uname` `lsblk`）、ホスト名（`/etc/hostname` `hostnamectl`） | 01-environment.md | 9・10 |  |
| 1.01.3 | ディスプレイマネージャ（GDM, SDDM）、Wayland コンポジタ（GNOME, KDE Plasma）、XWayland、環境変数（`WAYLAND_DISPLAY` `DISPLAY`） | 01-environment.md | 11〜15 |  |
| 1.02.1 | UEFI/BIOS からブート完了までの手順 | 02-boot-process.md | 1 |  |
| 1.02.1 | ブートターゲット（`multi-user.target` `graphical.target`）の変更（`systemctl get-default` `set-default` `isolate`） | 02-boot-process.md | 2・3 |  |
| 1.02.1 | サービスやユニットの状態確認（`systemctl status` `is-active` `is-enabled`） | 02-boot-process.md | 4 |  |
| 1.02.1 | 実行状態の制御（`systemctl start` `stop` `restart`） | 02-boot-process.md | 5 |  |
| 1.02.1 | 自動起動と無効化（`systemctl enable` `disable` `mask` `unmask`） | 02-boot-process.md | 6 |  |
| 1.02.2 | フォアグラウンドとバックグラウンド（`&` `bg` `fg` `jobs`） | 02-boot-process.md | 9 |  |
| 1.02.2 | セッション切断後も継続（`nohup` `tmux`） | 02-boot-process.md | 10 |  |
| 1.02.2 | プロセスの監視（`top` `ps` `pstree` `uptime`）と検索（`pgrep`） | 02-boot-process.md | 11・12 |  |
| 1.02.2 | シグナルの送信（`kill` `pkill` `killall`） | 02-boot-process.md | 13 |  |
| 1.03.1 | ファイル・スペシャルファイル・ディレクトリのアクセス権（`chmod` `ls`） | 03-files.md | 1・2 |  |
| 1.03.1 | SUID・SGID・スティッキービット | 03-files.md | 3 |  |
| 1.03.1 | ファイル作成マスク（`umask`） | 03-files.md | 4 |  |
| 1.03.1 | 所有者・所有グループの変更（`chown` `chgrp`） | 03-files.md | 5 |  |
| 1.03.2 | メタデータ（iノード番号・サイズ・タイムスタンプ・リンク数・所有者・アクセス権限） | 03-files.md | 6 |  |
| 1.03.2 | `ls` `file` `touch` `cp` `mv` `rm` `mkdir` `rmdir` `cd` `pwd`、再帰コピー、再帰削除（`rm` `find`） | 03-files.md | 7・8 |  |
| 1.03.2 | ワイルドカード（ファイル名のパターンマッチ） | 03-files.md | 9 |  |
| 1.03.2 | `find` による検索と実行 | 03-files.md | 10 |  |
| 1.03.2 | `tar` `gzip` `gunzip` `bzip2` `xz` | 03-files.md | 11 |  |
| 1.03.3 | `ln` `ln -s`、`ls -lFi` での識別、コピーとリンクの違い、バージョン切り替えへの利用 | 03-files.md | 12・13 |  |
| 1.03.4 | `find` `locate`（mlocate, plocate）`updatedb` `/etc/updatedb.conf` `type` `whereis` `which` | 03-files.md | 14 |  |
| 1.03.4 | FHS の主要ディレクトリ | 03-files.md | 15 |  |
| 1.04.1 | シェル変数と環境変数（`set` `unset` `export` `env` `echo`）、引用符、コマンド置換 | 04-commands.md | 2・3 |  |
| 1.04.1 | コマンド履歴（`history` `.bash_history`） | 04-commands.md | 5 |  |
| 1.04.1 | コマンドの呼び出し（`bash` `pwd` `.` 相対パス・絶対パス） | 04-commands.md | 4 |  |
| 1.04.1 | マニュアル（`man`） | 04-commands.md | 6 |  |
| 1.04.2 | `cat` `head` `less` `sed` `sort` `tail` `uniq` `wc` `hexdump` | 04-commands.md | 7 |  |
| 1.04.3 | リダイレクト（`<` `>` `>>` `2>&1`）、パイプ（`\|`）、`xargs`、`tee` | 04-commands.md | 8 |  |
| 1.04.4 | 正規表現、`sed` による置換、`grep` `grep -E` `grep -F` | 04-commands.md | 9・10 |  |
| 1.04.5 | vi（`i` `a` `ESC` `h j k l` `x dd yy p u` `:w :wq :q!` `/ ?`）、`EDITOR` `nano` `emacs` | 04-commands.md | 11・12 |  |
| 1.05.1 | リポジトリの管理と設定（`/etc/apt/sources.list` `sources.list.d/` `keyrings/`） | 05-packages.md | 2 |  |
| 1.05.1 | `apt` `apt-get` `apt-cache` `apt-file` による検索・インストール・更新・削除 | 05-packages.md | 3・4 |  |
| 1.05.1 | `dpkg` でローカルの .deb を扱う、`dpkg-reconfigure` | 05-packages.md | 5・6 |  |
| 1.05.2 | リポジトリの概念、追加・有効化、設定ファイル（`/etc/dnf/dnf.conf` `/etc/yum.repos.d/` `dnf config-manager` `epel-release`） | 05-packages.md | 8・9 |  |
| 1.05.2 | `dnf` による検索（ファイル・ライブラリから）・インストール・更新・情報取得 | 05-packages.md | 10 |  |
| 1.05.2 | `rpm` でローカルの .rpm を扱う、バージョン・状態・依存・整合性・署名の確認 | 05-packages.md | 11・12 |  |
| 1.05.2 | パッケージとファイルの対応（どのファイルを提供するか、どのパッケージから来たか） | 05-packages.md | 13 |  |
| 1.06.1 | 周辺機器（カーネルモジュール）の有効・無効（`modprobe` `insmod` `rmmod` `lsmod`） | 06-disks.md | 2 |  |
| 1.06.1 | 記憶装置の違い（HDD・SSD・光学ストレージ） | 06-disks.md | 3 |  |
| 1.06.1 | ハードウェア情報の取得（`lsusb` `lspci` `/sys/` `/proc/` `/dev/`） | 06-disks.md | 1・4 |  |
| 1.06.1 | USB デバイスが認識されてから通知されるまで（sysfs・udev・D-Bus） | 06-disks.md | 5 |  |
| 1.06.2 | パーティションテーブルの形式（MBR・GPT） | 06-disks.md | 6 |  |
| 1.06.2 | UEFI と起動に必要なパーティション（ESP） | 06-disks.md | 7 |  |
| 1.06.2 | `fdisk` `gdisk` `parted` | 06-disks.md | 8 |  |
| 1.06.2 | 用途に沿った割り当て（`/` `/var` `/home` `/boot` スワップ） | 06-disks.md | 9 |  |
| 1.06.2 | LVM の基本概念（物理ボリューム・論理ボリューム・動的拡張・縮小） | 06-disks.md | 10 |  |
| 1.06.3 | ファイルシステムの種類と特徴（ext4・XFS・VFAT・exFAT・Btrfs・tmpfs） | 06-disks.md | 11 |  |
| 1.06.3 | `mkfs`、スワップ（`fallocate` `dd` `mkswap` `swapon` `swapoff`） | 06-disks.md | 12・13 |  |
| 1.06.3 | `mount` `umount`、`/etc/fstab`、`df` `du`、`blkid` `lsblk`、UUID とラベル、`/media` | 06-disks.md | 14〜17 |  |
| 1.07.1 | オープンソースソフトウェア（OSS）の定義 | 07-oss.md | 1 |  |
| 1.07.1 | コピーレフトとパーミッシブ | 07-oss.md | 2 |  |
| 1.07.1 | 代表的なライセンス（GPL・LGPL・AGPL・MPL・Apache・BSD・MIT）の特徴 | 07-oss.md | 3〜5 |  |
| 1.07.1 | ライセンスの違いの判断、ライセンスの確認方法 | 07-oss.md | 6・7 |  |
| 1.07.1 | ディストリビューションとコミュニティ | 07-oss.md | 8 |  |
