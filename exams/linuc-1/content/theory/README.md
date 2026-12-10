# LinuC レベル1 Version 11.0 101・102試験 学習教材（Markdown版）

公式のシラバス（試験ガイド）に沿って作成した理論とオリジナル問題。

HTML版は `../../../../site/linuc-1/index.html`、Ankiデッキは `../../../../dist/linuc-1/` にある。

## 目次

- [公式集](00-formulas.md)
- [1.01 Linux環境の利用とインストール（接続・停止・インストール・デスクトップ）](01-environment.md) — SSH とコンソールでの接続と切断・shutdown と systemctl による停止と再起動・インストールで決める項目・uname と lsblk と hostnamectl・Wayland と XWayland と GDM・SDDM
- [1.02 システムの起動とプロセス管理（起動の流れ・systemd・ジョブとシグナル）](02-boot-process.md) — UEFI/BIOS から systemd までの起動の流れ・ブートターゲットと systemctl・ユニットの start/stop/enable/mask・ジョブ制御（& bg fg jobs）・nohup と tmux・ps top pstree pgrep・kill pkill killall とシグナル
- [1.03 ファイル・ディレクトリの操作と管理（パーミッション・基本操作・リンク・FHS）](03-files.md) — chmod と umask と SUID・SGID・スティッキービット・chown と chgrp・ファイルのメタデータ・cp mv rm とワイルドカード・find・tar と gzip bzip2 xz・ハードリンクとシンボリックリンク・FHS と locate whereis which type
- [1.04 GNUとUnixのコマンド（コマンドライン・フィルタ・リダイレクト・正規表現・vi）](04-commands.md) — 変数と環境変数・クォートとコマンド置換・履歴・man・cat head tail less sed sort uniq wc hexdump・リダイレクトとパイプ・xargs と tee・grep と正規表現・vi の基本操作と EDITOR
- [1.05 リポジトリとパッケージ管理（apt・dpkg と dnf・rpm）](05-packages.md) — Debian 系の apt と dpkg・sources と keyrings・RPM 系の dnf と rpm・リポジトリの追加と有効化・EPEL・パッケージとファイルの対応の調べ方・整合性と署名の確認
- [1.06 ディスクとファイルシステムの構築（ハードウェア・パーティション・マウント）](06-disks.md) — lsmod と modprobe と lspci と lsusb・/proc と /sys と /dev・sysfs と udev と D-Bus・MBR と GPT と UEFI と ESP・fdisk gdisk parted・パーティション設計と LVM・mkfs とファイルシステムの種類・swap・mount と /etc/fstab・df du blkid lsblk
- [1.07 オープンソースの文化（オープンソースの定義とライセンス）](07-oss.md) — オープンソースの定義（OSD）・コピーレフトとパーミッシブ・GPL LGPL AGPL MPL Apache BSD MIT・ライセンスの違いの判断・ディストリビューションとコミュニティ
- [1.08 シェルとスクリプト（起動ファイル・alias・PATH・Bash スクリプトの書き方）](08-shell.md) — ログインシェルと非ログインシェルの起動ファイル・source と . ・コマンドリスト（; && ||）・alias・PATH・シェルスクリプト（shebang・実行権・引数 $# $* $@ $0 shift・終了ステータス・if case for while trap・関数）・bash -v -x
- [1.09 ネットワークの構成と利用（IPv4・ip・NetworkManager・名前解決・障害調査・ファイル取得）](09-network.md) — MAC と IP・ネットマスクと CIDR とサブネット化・プライベートアドレス・TCP UDP ICMP とポート番号・ip・NetworkManager（nmcli nmtui）・Netplan・ifupdown・iw・/etc/resolv.conf /etc/hosts /etc/nsswitch.conf・ping traceroute tracepath ss nc host dig・ip route・scp curl wget sha256sum md5sum
- [1.10 システム管理（アカウント管理・ジョブスケジューリング・ローカライゼーション）](10-admin.md) — useradd usermod userdel groupadd groupmod groupdel passwd chage id・/etc/passwd /etc/shadow /etc/group・/etc/default/useradd /etc/login.defs /etc/skel・crontab cron anacron at atq atrm・systemd timer・LANG LC_ALL LC_* locale localectl・ASCII ISO-8859 Unicode UTF-8 UTF-16 ISO-2022・iconv
- [1.11 重要なシステムサービス（システム時刻・タイムゾーン・chrony・rsyslog・journald・logrotate）](11-services.md) — date と timedatectl と hwclock・タイムゾーン（/usr/share/zoneinfo /etc/localtime /etc/timezone TZ tzselect）・chronyd と chronyc と chrony.conf・systemd-timesyncd・rsyslog（ファシリティ・優先度・アクション・リモート）・journalctl と journald.conf・logger と systemd-cat・logrotate
- [1.12 セキュリティ（ローカル・ネットワークサービス・暗号化と公開鍵認証）](12-security.md) — shadow パスワードと passwd/chage/usermod・login.defs と /etc/nologin・TMOUT・who/w/last・ulimit・su/sudo/visudo・ss/nmap/lsof/fuser・firewalld と ufw・公開鍵暗号・ssh-keygen/ssh-agent/ssh-add・ssh_config・authorized_keys/known_hosts・ポート転送・GnuPG
- [1.13 仮想化とクラウド環境の基礎](13-virt-cloud.md) — 物理マシン・仮想マシン・コンテナの違い・ホスト型とハイパーバイザー型・KVM VirtualBox Xen・systemd-detect-virt と lscpu・docker container run と docker container ls・パブリッククラウドの制約（揮発性ストレージ・メンテナンス・再起動・リージョン）・管理コンソールの認証と MFA・ワンタイムパスワード

## 出典

`../../sources/SOURCES.md` を参照。生成物は個人の学習用。
