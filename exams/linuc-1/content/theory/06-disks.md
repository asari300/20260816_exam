---
title: 1.06 ディスクとファイルシステムの構築（ハードウェア・パーティション・マウント）
order: 6
field: 1.06 ディスクとファイルシステム
desc: lsmod と modprobe と lspci と lsusb・/proc と /sys と /dev・sysfs と udev と D-Bus・MBR と GPT と UEFI と ESP・fdisk gdisk parted・パーティション設計と LVM・mkfs とファイルシステムの種類・swap・mount と /etc/fstab・df du blkid lsblk
---

# 1.06 ディスクとファイルシステムの構築

101試験の主題1.06（重要度の小計 **9**）。項目は 1.06.1「ハードウェアの基礎知識と設定」（重要度3）、1.06.2「ハードディスクのレイアウトとパーティション」（3）、1.06.3「ファイルシステムの利用とマウント」（3）。
**「ディスクに何を作るか」を、下から順に積み上げる**流れで覚える。

```
ディスク（デバイス） → パーティションテーブル（MBR / GPT） → パーティション（または LVM の論理ボリューム）
                    → ファイルシステム（mkfs）            → マウント（mount、/etc/fstab）
```

出力例は Debian 13 のコンテナで取った。ディスクは **イメージファイル**（`truncate` で作った空のファイル）に対して作業している（実機のディスクを触らずに、`fdisk` `gdisk` `parted` `mkfs.*` `blkid` が使えるため）。マウントの例は一部、特別な権限のあるコンテナで取ったもの（節 14 に注記）。

| 項目 | 内容 | 節 |
| --- | --- | --- |
| 1.06.1 | 周辺機器（カーネルモジュール）の有効・無効（`modprobe` `insmod` `rmmod` `lsmod`） | 2 |
| 1.06.1 | 記憶装置の違い（HDD・SSD・光学ストレージ） | 3 |
| 1.06.1 | ハードウェア情報の取得（`lsusb` `lspci` `/sys/` `/proc/` `/dev/`） | 1・4 |
| 1.06.1 | USB デバイスが認識されてから通知されるまで（sysfs・udev・D-Bus） | 5 |
| 1.06.2 | パーティションテーブルの形式（MBR・GPT） | 6 |
| 1.06.2 | UEFI と起動に必要なパーティション（ESP） | 7 |
| 1.06.2 | `fdisk` `gdisk` `parted` | 8 |
| 1.06.2 | 用途に沿った割り当て（`/` `/var` `/home` `/boot` スワップ） | 9 |
| 1.06.2 | LVM の基本概念（物理ボリューム・論理ボリューム・動的拡張・縮小） | 10 |
| 1.06.3 | ファイルシステムの種類と特徴（ext4・XFS・VFAT・exFAT・Btrfs・tmpfs） | 11 |
| 1.06.3 | `mkfs`、スワップ（`fallocate` `dd` `mkswap` `swapon` `swapoff`） | 12・13 |
| 1.06.3 | `mount` `umount`、`/etc/fstab`、`df` `du`、`blkid` `lsblk`、UUID とラベル、`/media` | 14〜17 |

---

## 1. 「すべてがファイル」：`/dev`、`/proc`、`/sys`

Linux は、**ハードウェアの状態も、カーネルの情報も、ファイルとして見せる**。

| ディレクトリ | 中身 | 実体 |
| --- | --- | --- |
| **`/dev`** | **デバイスファイル**。`/dev/sda`（ディスク）、`/dev/null`、`/dev/tty` など | `udev` が起動時と抜き差し時に作る（`devtmpfs`） |
| **`/proc`** | **プロセスとカーネルの情報**。`/proc/cpuinfo` `/proc/meminfo` `/proc/modules` `/proc/mounts` `/proc/swaps` `/proc/filesystems` `/proc/partitions` | **仮想**（ディスク上には無い） |
| **`/sys`** | **デバイスとドライバの構造**（`sysfs`）。`/sys/block/` `/sys/class/` `/sys/bus/` | **仮想** |

```console
$ ls /sys | tr '\n' ' '
block bus class dev devices firmware fs kernel module power
$ ls /proc | grep -E '^(cpuinfo|meminfo|modules|partitions|swaps|filesystems|cmdline)$' | tr '\n' ' '
cmdline cpuinfo filesystems meminfo modules partitions swaps
$ head -3 /proc/meminfo
MemTotal:        8132480 kB
MemFree:          612372 kB
MemAvailable:    2981272 kB
$ cat /proc/swaps
Filename				Type		Size		Used		Priority
/dev/sdc                                partition	67108864	6179192		-2
```

`/dev` の `ls -l` の先頭文字で種類が分かる（`c` キャラクタ型、`b` ブロック型）。ディスクやパーティション（`/dev/sda1`）は **ブロック型**。

| 名前の規則 | 意味 |
| --- | --- |
| `/dev/sda` `/dev/sdb` | SCSI/SATA/USB 接続のディスク（検出順に a, b, c） |
| `/dev/sda1` `/dev/sda2` | その **パーティション**（番号） |
| `/dev/nvme0n1` / `/dev/nvme0n1p1` | NVMe SSD（`p` の後がパーティション番号） |
| `/dev/vda` | 仮想ディスク（virtio） |
| `/dev/mapper/...` | LVM などのデバイスマッパー |

---

## 2. カーネルモジュール：`lsmod`、`modprobe`、`insmod`、`rmmod`

**カーネルモジュール**は、必要なときに組み込む **ドライバなどの部品**（`.ko`）。

| コマンド | 動作 |
| --- | --- |
| `lsmod` | **読み込み済みのモジュール**の一覧（`/proc/modules` の整形版）。`Used by` は依存している数 |
| `modprobe モジュール名` | **依存するモジュールも含めて**自動で読み込む。モジュール名で指定 |
| `modprobe -r モジュール名` | 依存関係を見て **取り外す** |
| `insmod ファイル.ko` | **ファイルを指定して**読み込む。**依存は解決しない** |
| `rmmod モジュール名` | 取り外す |
| `modinfo モジュール名` | モジュールの情報（説明・パラメータ・依存） |

`insmod(8)` に「`insmod` は単純なプログラムで、**ふつうは依存関係を扱える `modprobe` を使う**」とある。`modprobe` は `/lib/modules/$(uname -r)/` を探す。

```console
$ lsmod | head -4
Module                  Size  Used by
xt_connmark            12288  6
xt_conntrack           12288  4
xt_MASQUERADE          16384  0
$ insmod /nonexistent.ko
insmod: ERROR: could not load module /nonexistent.ko: No such file or directory
$ rmmod nosuchmod
rmmod: ERROR: Module nosuchmod is not currently loaded
$ modprobe dummy
modprobe: FATAL: Module dummy not found in directory /lib/modules/6.18.58.1-microsoft-standard-WSL2
```

最後の例は、このコンテナのカーネル（WSL2）にはモジュールの一式が無いための失敗。実機では `/lib/modules/カーネル版/` に `.ko` が並ぶ。

起動時に読み込ませたいモジュールは `/etc/modules-load.d/*.conf`、読み込ませたくないモジュール（ブラックリスト）やオプションは `/etc/modprobe.d/*.conf` に書く。

> **引っかけ**：**モジュールを組み込む・外す操作は root が必要**。`lsmod` と `modinfo` は一般ユーザーでも使える。
>
> **引っかけ**：`insmod` はファイル名（パス）、`modprobe` と `rmmod` は **モジュール名**で指定する。`modprobe` は `-` と `_` を区別しない。

---

## 3. 記憶装置の違い

| 種類 | 仕組み | 特徴 |
| --- | --- | --- |
| **HDD** | 回転する円盤と磁気ヘッド | **安い・大容量**。機械的に動くので遅く、衝撃に弱い |
| **SSD** | フラッシュメモリ | **速い・静か**。書き込み回数に寿命がある。`fstrim` で未使用領域をディスクに伝える |
| **光学ストレージ** | CD・DVD・Blu-ray | 読み取りが中心。**インストールメディア**に使う。`/dev/sr0` |

ディスクが回転式かは、`/sys/block/デバイス/queue/rotational`（回転式なら `1`、SSD は `0`）で確認できる。

---

## 4. ハードウェア情報を取る：`lspci`、`lsusb`

| コマンド | 意味 | 主なオプション |
| --- | --- | --- |
| **`lspci`** | **PCI**（内蔵カード・NIC・GPU・ストレージコントローラ）の一覧 | `-k` 使用中のドライバ、`-v` 詳細、`-nn` ID も数値で |
| **`lsusb`** | **USB** デバイスの一覧 | `-t` ツリー表示、`-v` 詳細 |

```console
$ lspci | head -3
069d:00:00.0 System peripheral: Red Hat, Inc. Virtio 1.0 file system (rev 01)
5582:00:00.0 SCSI storage controller: Red Hat, Inc. Virtio 1.0 console (rev 01)
b925:00:00.0 3D controller: Microsoft Corporation Basic Render Driver
```

上は WSL2 の仮想環境の出力（形式の例）。実機では `00:02.0 VGA compatible controller: Intel ...` のように「バス:スロット.機能　種類: 製品名」が並ぶ。

| 追加の情報源 | 内容 |
| --- | --- |
| `/proc/cpuinfo` | CPU の情報 |
| `/proc/meminfo` | メモリの情報 |
| `lscpu` | CPU の整理された情報 |
| `lsblk` | ブロックデバイス（ディスク）の構成 |
| `dmesg` | カーネルのメッセージ（デバイスを認識した記録など） |

---

## 5. USB を挿してから使えるまで：sysfs、udev、D-Bus

USB メモリを挿したあとの流れ（概略）。

| 順 | 担当 | 何が起きるか |
| --- | --- | --- |
| 1 | **カーネル** | デバイスを検出し、ドライバを紐づけて、**`/sys` にデバイスの情報（sysfs）を作る** |
| 2 | **カーネル → udev** | **uevent（イベント）** をユーザー空間のデーモン（`systemd-udevd`）に送る |
| 3 | **udev** | ルール（`/usr/lib/udev/rules.d/` と `/etc/udev/rules.d/`）に従って、**`/dev` にデバイスファイルを作り**、権限・名前（シンボリックリンク）を整える |
| 4 | **D-Bus** | システムやデスクトップのほかのプログラムに **「デバイスが追加された」と通知**する。デスクトップ環境が受け取って自動マウントなどを行う |

`udev(7)` に「udev は、**デバイスイベントをシステムソフトウェアに供給し、デバイスノードの権限を管理し、`/dev` にシンボリックリンクを作る**。カーネルは検出順で予測できない名前を付けるが、udev が意味のある名前を付ける」とある。

```console
$ udevadm info --query=property --name=/dev/null | head -4
DEVPATH=/devices/virtual/mem/null
DEVNAME=/dev/null
DEVMODE=0666
MAJOR=1
$ ls /usr/lib/udev/rules.d | head -3
50-firmware.rules
50-udev-default.rules
```

**D-Bus** は、プロセス同士がメッセージをやり取りするための仕組み（システムバスとセッションバス）。`busctl --system list`（実機で確認）で、systemd や logind がバスに登録されているのが見える。

> **引っかけ**：`/dev` のデバイスファイルは **udev が作る**（手で `mknod` で作るのは古いやり方）。自分のルールを足すなら `/etc/udev/rules.d/`（`/usr/lib/udev/rules.d/` はパッケージのもの）。

---

## 6. パーティションテーブルの形式：MBR と GPT

ディスクを **領域（パーティション）に分ける**ための、先頭にある管理情報が **パーティションテーブル**。

| | **MBR**（DOS 形式） | **GPT**（GUID パーティションテーブル） |
| --- | --- | --- |
| 登場 | 古い（BIOS 時代） | 新しい（UEFI と組み合わせる） |
| **パーティション数** | **基本パーティション最大4つ**（それ以上は **拡張パーティション**の中に **論理パーティション**） | **既定で128**（それ以上も可能） |
| ディスク容量の上限 | **2 TiB**（32ビットのセクタ番号 × 512バイト） | 8 ZiB 級（実質無制限。64ビットのセクタ番号から計算） |
| 識別 | パーティションごとの **タイプ ID**（`83` Linux、`82` swap、`ef` ESP、`8e` LVM） | **GUID**（ディスクとパーティションそれぞれ）と名前 |
| 保護 | 無し | **先頭と末尾の2か所**に同じテーブルを持つ（バックアップ） |
| 起動 | BIOS（MBR のブートコード） | UEFI（ESP）。BIOS でも使えるが特別な設定が要る |

実際の出力。MBR では、4つの基本パーティションの枠があり、**拡張パーティション**の中に論理パーティション（番号 5〜）が作られる。

```console
$ fdisk -l mbr.img
Disklabel type: dos
Disk identifier: 0xbc1eb36b

Device     Boot  Start    End Sectors Size Id Type
mbr.img1          2048 104447  102400  50M 83 Linux
mbr.img2        104448 206847  102400  50M 82 Linux swap / Solaris
mbr.img3        206848 409599  202752  99M  5 Extended
mbr.img5        208896 249855   40960  20M 83 Linux
```

3番目が `Extended`（`Id 5`）で、その内側に論理パーティション `mbr.img5` がある（**論理は 5 番から**）。基本パーティションが3つ埋まった状態で、4つ目の枠を拡張に使って論理を作った。

GPT では、パーティションの種類が名前で出る。

```console
$ fdisk -l gpt.img
Disklabel type: gpt
Disk identifier: 36BDBE28-2312-4DFB-95B5-043D36131827

Device      Start    End Sectors Size Type
gpt.img1     2048 133119  131072  64M EFI System
gpt.img2   133120 264191  131072  64M Linux swap
gpt.img3   264192 407551  143360  70M Linux filesystem
```

`Disk identifier` が **GUID**（`36BDBE28-...`）の形になっているのが GPT。GPT の各パーティションのタイプも GUID で、`sfdisk -d` で見える。

```console
$ sfdisk -d gpt.img
label: gpt
label-id: 36BDBE28-2312-4DFB-95B5-043D36131827
...
gpt.img1 : start=        2048, size=      131072, type=C12A7328-F81F-11D2-BA4B-00A0C93EC93B, uuid=...
gpt.img3 : start=      264192, size=      143360, type=0FC63DAF-8483-4772-8E79-3D69D8477DE4, uuid=...
```

`C12A7328-...` が **EFI System（ESP）**、`0FC63DAF-...` が **Linux filesystem**。

> **引っかけ**：MBR で **論理パーティションを作るには、先に拡張パーティションが要る**。拡張自体はデータを持たない入れ物。
>
> **引っかけ**：2 TiB を超えるディスクは **GPT**。MBR のままでは 2 TiB を超える部分を使えない。

---

## 7. UEFI と ESP

| | BIOS | **UEFI** |
| --- | --- | --- |
| 起動の入口 | ディスク先頭の MBR のブートコード | **ESP（EFI System Partition）** の中にある **EFI アプリケーション**（`.efi`） |
| パーティション形式 | MBR が多い | **GPT** が多い |
| 設定の保存 | ほぼ無し | **NVRAM に起動項目**を持つ |

**ESP は UEFI が読む専用のパーティション**で、**FAT32（VFAT）** で作り、ブートローダー（`.efi`）を置く。GPT では `EFI System`（`ef00`）のタイプを付け、通常 `/boot/efi` にマウントされる。`parted` では `esp` フラグ（`boot` と同義）で示される。

```console
$ parted -s p.img mklabel gpt mkpart ESP fat32 1MiB 33MiB set 1 esp on mkpart root ext4 33MiB 100%
$ parted -s p.img print
Partition Table: gpt
Number  Start   End     Size    File system  Name  Flags
 1      1049kB  34.6MB  33.6MB               ESP   boot, esp
 2      34.6MB  105MB   70.2MB               root
```

> **引っかけ**：UEFI でインストールするとき、**ESP が無いと起動できない**。ESP は **FAT32 でフォーマット**する（ext4 ではない）。

---

## 8. パーティション管理ツール：`fdisk`、`gdisk`、`parted`

| コマンド | 対応する形式 | 特徴 |
| --- | --- | --- |
| **`fdisk`** | **MBR と GPT**（`fdisk(8)` に「GPT, MBR, Sun, SGI and BSD partition tables を理解する」） | **対話式**。**`w` で書き込むまで変更は反映されない** |
| **`gdisk`** | **GPT** 専用（MBR を GPT に変換もできる） | `fdisk` に近い対話式 |
| **`parted`** | MBR・GPT 両方 | **コマンドを与えて即時に書き込む**（`-s` で非対話）。サイズ変更・コピーもできる |

`fdisk` の主なコマンド。

| キー | 動作 |
| --- | --- |
| `m` | ヘルプ |
| `p` | 現在のテーブルを表示 |
| `n` | 新しいパーティションを作る |
| `d` | 削除 |
| `t` | **タイプ（ID）を変える** |
| `o` / `g` | **MBR（DOS）の空のテーブル**を作る / **GPT の空のテーブル**を作る |
| **`w`** | **書き込んで終了** |
| `q` | **書き込まずに終了** |

`fdisk` は **`w` を押すまで何も書かれない**。やり直したいなら `q`。`parted` はコマンドを実行した瞬間に書かれる。

```console
$ truncate -s 200M mbr.img
$ printf 'o\nn\np\n1\n\n+50M\nn\np\n2\n\n+50M\nt\n2\n82\nn\ne\n3\n\n\nn\n\n+20M\np\nw\n' | fdisk mbr.img
...
Created a new partition 3 of type 'Extended' and of size 99 MiB.
Adding logical partition 5
Created a new partition 5 of type 'Linux' and of size 20 MiB.
...
The partition table has been altered.
$ gdisk -l gpt.img
Number  Start (sector)    End (sector)  Size       Code  Name
   1            2048          133119   64.0 MiB    EF00
   2          133120          264191   64.0 MiB    8200
   3          264192          407551   70.0 MiB    8300
$ parted -s p.img rm 2
$ parted -s p.img print | tail -3
Number  Start   End     Size    File system  Name  Flags
 1      1049kB  34.6MB  33.6MB               ESP   boot, esp
```

`gdisk` のタイプコード：`EF00` ESP、`8200` Linux swap、`8300` Linux ファイルシステム、`8E00` Linux LVM。

> **引っかけ**：**パーティションを作っただけではファイルシステムは作られない**。次に `mkfs`（節 12）が要る。`parted` の `mkpart ... ext4` に書くファイルシステム名は **目印**で、実際には `mkfs` しない。
>
> **引っかけ**：実行中のシステムでパーティションテーブルを変えたあと、カーネルが最新に気づかないことがある。`partprobe` で再読み込みさせる（再起動でも可）。

---

## 9. 用途に沿ったパーティションの割り当て

| マウントポイント | 役割 | 分ける理由 |
| --- | --- | --- |
| **`/`（ルート）** | OS の本体。**必須** | － |
| **`/boot`** | カーネル・initramfs・ブートローダー | **ブートローダーが読める単純なファイルシステム**に置く。暗号化や LVM を `/` に使う場合に別にする（UEFI では ESP が `/boot/efi`） |
| **`/home`** | ユーザーのデータ | **OS を入れ直してもデータを残せる**。ユーザーが容量を使い切って OS を止めることを避ける |
| **`/var`** | ログ・メール・DB・キャッシュ（増え続ける） | **ログが膨張して `/` を埋め尽くす**のを防ぐ。サーバーで分ける |
| **スワップ** | 物理メモリが足りないときの退避先 | パーティションまたはファイル。メモリ量・用途で決める |
| `/tmp` | 一時ファイル | `tmpfs` にすることもある |

> **引っかけ**：**スワップ領域には `mount` しない**（マウントポイントが無い）。`swapon` で有効化する。ファイルシステムではなく、**スワップ領域の形式**で初期化する（`mkswap`）。

---

## 10. LVM（論理ボリュームマネージャ）の基本

ディスクのパーティションを直接使うと、**サイズの変更が難しい**。LVM は、複数のディスクを **«容量の池»にまとめて、そこから自由な大きさで切り出す**仕組み。

| 用語 | 略称 | 意味 | 作るコマンド |
| --- | --- | --- | --- |
| **物理ボリューム**（Physical Volume） | PV | LVM が使う **ディスクまたはパーティション** | `pvcreate /dev/sdb1` |
| **ボリュームグループ**（Volume Group） | VG | **1つ以上の PV を束ねた容量の池** | `vgcreate vg0 /dev/sdb1 /dev/sdc1` |
| **論理ボリューム**（Logical Volume） | LV | VG から切り出した **仮想的なパーティション**。ここに `mkfs` する | `lvcreate -L 10G -n data vg0` |

`lvm(8)` に「LV は、システムやアプリケーションが使える仮想のブロックデバイスで、データは VG 内の1つ以上の PV に格納される」とある。LV は `/dev/vg0/data` や `/dev/mapper/vg0-data` として見える。

**動的な拡張・縮小**が LVM の特長。

| 操作 | コマンド | 注意 |
| --- | --- | --- |
| **LV を拡張** | `lvextend -L +5G /dev/vg0/data` | **ファイルシステムも広げる必要がある**（`-r`（`--resizefs`）を付ければ同時に行う） |
| ファイルシステムの拡張 | ext4：`resize2fs`、XFS：`xfs_growfs` | ext4 は **マウント中でも拡張可** |
| **LV を縮小** | `lvreduce` | **先にファイルシステムを縮小**してから LV を縮める。**XFS は縮小できない**（`xfs_growfs` は拡張専用） |
| VG に PV を追加 | `vgextend vg0 /dev/sdd1` | 空きを増やす |

`resize2fs(8)` に「ext2/3/4 は、マウントしていないときは **拡大も縮小も**、マウント中は **拡大だけ**（カーネルとファイルシステムが対応していれば）」とある。

> **引っかけ**：**縮小は順序が大事**。「ファイルシステムを縮める → LV を縮める」。逆にするとデータが壊れる。拡張は逆で「LV を広げる → ファイルシステムを広げる」。
>
> **引っかけ**：`pvcreate` `vgcreate` `lvcreate` は **作る順序**もこのとおり（PV → VG → LV）。この教材の検証環境では LVM を実際には動かせない（ブロックデバイスが使えない）ので、`lvm(8)` `lvextend(8)` `resize2fs(8)` `xfs_growfs(8)` の説明に基づく。

---

## 11. ファイルシステムの種類と特徴

| 種類 | 特徴 | 用途 |
| --- | --- | --- |
| **ext4** | **ジャーナリング**（異常終了後の復旧が速い）。Linux で最も一般的。拡張・（オフラインでの）縮小が可能 | Debian 系の既定、汎用 |
| **XFS** | **ジャーナリング**。**大容量・高並列に強い**。**拡張のみ（縮小不可）** | **RHEL 系のインストーラーの既定** |
| **Btrfs** | **コピーオンライト**。**スナップショット・サブボリューム・データのチェックサム**・複数デバイス | スナップショットが欲しい用途 |
| **VFAT**（FAT32） | **Windows 互換**。**パーミッションの概念が無い**。**ESP に使う**。1ファイル 4 GiB までの制限 | **UEFI の ESP**、小型のリムーバブルメディア |
| **exFAT** | FAT32 を拡張。**大きなファイルも扱える**。パーミッションは無い | 大容量の USB メモリ・SD カード |
| **tmpfs** | **メモリ上**に作るファイルシステム。**再起動で消える**。高速 | `/tmp`、`/run`、`/dev/shm` |

`tmpfs(5)` に「tmpfs は、**内容が仮想メモリに置かれる**ファイルシステムで、ファイルアクセスは極めて速い」とある。

> **引っかけ**：**VFAT や exFAT には Linux のパーミッション・所有者が無い**。`chmod` `chown` は効かない（マウントオプションで見かけを決める）。
>
> **引っかけ**：「ジャーナリング」は、**書き込みを先に記録（ジャーナル）してから反映する**ことで、突然の停電でも整合性を保つ仕組み。**データを守るバックアップの代わりではない**。

---

## 12. ファイルシステムを作る：`mkfs`

`mkfs [-t 種類] デバイス` が共通の入口で、実体は **`mkfs.ext4` `mkfs.xfs` `mkfs.vfat` `mkfs.btrfs` `mkfs.exfat`** など種類ごとのコマンド。

```console
$ ls /usr/sbin/mkfs*
/usr/sbin/mkfs        /usr/sbin/mkfs.ext2   /usr/sbin/mkfs.msdos  /usr/sbin/mkfs.xfs
/usr/sbin/mkfs.btrfs  /usr/sbin/mkfs.ext3   /usr/sbin/mkfs.vfat
/usr/sbin/mkfs.exfat  /usr/sbin/mkfs.ext4   /usr/sbin/mkfs.fat
$ ls -l /usr/sbin/mkfs.ext4
lrwxrwxrwx 1 root root 6 Jul 12 18:11 /usr/sbin/mkfs.ext4 -> mke2fs
```

| ファイルシステム | コマンドとラベルの指定 |
| --- | --- |
| ext4 | `mkfs.ext4 -L ラベル デバイス`（`mke2fs -t ext4` と同じ） |
| XFS | `mkfs.xfs -L ラベル デバイス`（**既存のファイルシステムがあると `-f` が要る**） |
| Btrfs | `mkfs.btrfs -L ラベル デバイス` |
| VFAT | `mkfs.vfat -n ラベル デバイス` |
| exFAT | `mkfs.exfat -L ラベル デバイス` |

作ったあとは **`blkid`** で確認できる。

```console
$ mkfs.ext4 -q -L data ext4.img; mkfs.xfs -q -L data xfs.img; mkfs.vfat -n DATA vfat.img
$ blkid ext4.img xfs.img vfat.img exfat.img
ext4.img: LABEL="data" UUID="2f8d9683-bdaa-404c-bb6b-62fc5f49272e" BLOCK_SIZE="1024" TYPE="ext4"
xfs.img: LABEL="data" UUID="521c4d4a-d167-4200-b111-069869c19070" BLOCK_SIZE="512" TYPE="xfs"
vfat.img: SEC_TYPE="msdos" LABEL_FATBOOT="DATA" LABEL="DATA" UUID="EB38-696F" BLOCK_SIZE="512" TYPE="vfat"
exfat.img: LABEL="DATA" UUID="7F1A-BEB3" BLOCK_SIZE="512" TYPE="exfat"
```

**ext4 / XFS / Btrfs の UUID は長い形式（8-4-4-4-12）、VFAT / exFAT は短い形式（`EB38-696F`）**。

```console
$ mkfs.ext4 -q ext4.img; mkfs.xfs ext4.img
mkfs.xfs: ext4.img appears to contain an existing filesystem (ext4).
mkfs.xfs: Use the -f option to force overwrite.
```

> **引っかけ**：`mkfs` **だけ**（`-t` を付けない）の既定は **ext2**（`mkfs(8)` に「デフォルトのファイルシステムの種類（現在は ext2）」とある）。ext4 にしたいなら `mkfs.ext4` か `mkfs -t ext4`。
>
> **引っかけ**：`mkfs` は **デバイスの中身を消す**。対象を間違えるとデータを失う。事前に `lsblk` `blkid` で確認する。

---

## 13. スワップ：`mkswap`、`swapon`、`swapoff`、`fallocate`、`dd`

スワップ領域は **パーティション**でも **ファイル**でも作れる。手順は **「領域を用意する → `mkswap` → `swapon`」**。

| 手順 | パーティションの場合 | ファイルの場合 |
| --- | --- | --- |
| 領域を用意 | `fdisk` でパーティション（タイプ `82` / `Linux swap`） | **`fallocate -l 1G /swapfile`**（または `dd if=/dev/zero of=/swapfile bs=1M count=1024`） |
| 権限 | － | **`chmod 600 /swapfile`**（所有者のみ） |
| 初期化 | `mkswap /dev/sdb2` | `mkswap /swapfile` |
| 有効化 | `swapon /dev/sdb2` | `swapon /swapfile` |
| 無効化 | `swapoff /dev/sdb2` | `swapoff /swapfile` |
| 確認 | `swapon --show`、`free`、`/proc/swaps` | 同じ |
| 起動時に有効化 | `/etc/fstab` に書く | 同じ |

```console
$ dd if=/dev/zero of=swapfile bs=1M count=64 status=none
$ chmod 600 swapfile
$ mkswap swapfile
Setting up swapspace version 1, size = 64 MiB (67104768 bytes)
no label, UUID=c8086af0-6e12-4c79-b5cc-bdeba6c7308a
$ blkid swapfile
swapfile: UUID="c8086af0-6e12-4c79-b5cc-bdeba6c7308a" TYPE="swap"
$ fallocate -l 64M swapfile2; chmod 600 swapfile2; mkswap swapfile2 | head -1
Setting up swapspace version 1, size = 64 MiB (67104768 bytes)
```

`dd` と `fallocate` の違い。

| | `dd if=/dev/zero ...` | `fallocate -l サイズ` |
| --- | --- | --- |
| 動作 | **実際にゼロを書き込む**（時間がかかる） | **領域を一括で確保**する（即座に終わる） |
| 穴あきファイル | できない | できない |

**`cp` や `truncate` で作った穴あき（sparse）ファイルは、`swapon` に拒否される**（`swapon(8)` に「Files with holes ... will be rejected by swapon」）。

```console
$ ls -ls z.img z2.img | awk '{print $1,$6,$10}'
3072 3145728 z.img
0 3145728 z2.img
```

`dd` で書いた `z.img` はディスクを 3072 KiB 使い、`seek` だけで作った `z2.img` は **サイズは同じ 3 MiB でディスク使用量が 0**（穴あき）。

`swapon` と `swapoff` は **root の権限が必要**。権限の無い環境では次のように失敗する（検証用コンテナでの実出力）。

```console
$ swapon swapfile2
swapon: /tmp/l6/swapfile2: swapon failed: Operation not permitted
$ chmod 644 swapfile2; swapon swapfile2
swapon: /tmp/l6/swapfile2: insecure permissions 0644, 0600 suggested.
```

**`0600` 以外の権限だとスワップファイルは警告される**（`insecure permissions 0644, 0600 suggested`）。

> **引っかけ**：**スワップファイルの権限は `600`**。他人に読まれると、メモリの内容（パスワードなど）が漏れる。
>
> **引っかけ**：`swapon` は **ファイルシステムではなく、スワップ領域の初期化後**に使う。`mkfs` ではなく **`mkswap`**。

---

## 14. マウントとアンマウント：`mount`、`umount`

**マウント**は、**ファイルシステムをディレクトリ（マウントポイント）に接続する**操作。接続すると、そのディレクトリの下がファイルシステムの中身になる。

| コマンド | 動作 |
| --- | --- |
| `mount` | **現在のマウントの一覧**（引数なし） |
| `mount デバイス ディレクトリ` | マウント。種類は自動判別（`-t 種類` で指定可） |
| `mount -o オプション デバイス ディレクトリ` | オプション付き |
| `mount -o remount,ro ディレクトリ` | **マウントしたまま**オプションを変える（読み取り専用に変更など） |
| `mount --bind 元 先` | **ディレクトリを別の場所にも見せる**（バインドマウント） |
| `mount UUID=... ディレクトリ` / `mount LABEL=... ディレクトリ` | UUID やラベルで指定 |
| `mount -a` | `/etc/fstab` の **すべて**（`noauto` を除く）をマウント |
| `umount ディレクトリ（またはデバイス）` | **アンマウント** |
| `findmnt` | マウントを **ツリーで**表示 |

| `-o` のオプション | 意味 |
| --- | --- |
| `ro` / `rw` | 読み取り専用 / 読み書き |
| `noexec` | 実行ファイルの実行を禁止 |
| `nosuid` | SUID を無効にする |
| `loop` | **ファイルをブロックデバイスとして**マウント（ISO イメージなど） |
| `noatime` `relatime` | アクセス時刻の更新方法 |
| `defaults` | 標準の組み合わせ（`rw,suid,dev,exec,auto,nouser,async`） |

メモリ上の `tmpfs` でマウントの一連の流れを示す（検証用コンテナで取得。権限は節末の注記）。

```console
# mount -t tmpfs -o size=8m,mode=755 tmpfs /mnt/t1
# df -h /mnt/t1 | tail -1
tmpfs           8.0M  4.0K  8.0M   1% /mnt/t1
# findmnt /mnt/t1
TARGET  SOURCE FSTYPE OPTIONS
/mnt/t1 tmpfs  tmpfs  rw,relatime,size=8192k,mode=755,uid=1000,gid=1000
# mount --bind /mnt/t1 /mnt/t2; ls /mnt/t2
f
# mount -o remount,ro /mnt/t1
# touch /mnt/t1/h
touch: cannot touch '/mnt/t1/h': Read-only file system
# umount /mnt/t1; umount /mnt/t2
```

`remount,ro` したあとの書き込みは `Read-only file system` で拒否された。

**アンマウントできない原因は大半が「使用中」**（`target is busy`）。そのディレクトリを **カレントにしているシェル**や、**開いているプロセス**がいる。`lsof` や `fuser`（1.12.2）で調べる。

> **注記（検証環境）**：上の `mount` の実行は、**マウントに必要な権限（`CAP_SYS_ADMIN`）を与えたコンテナ**で行った。ブロックデバイスやループデバイスは使えないので、**ext4 などのイメージを実際にマウントする出力は取れていない**（`mount -o loop` は `failed to setup loop device`）。ext4 などのマウントの書式は `mount(8)` による。

> **引っかけ**：マウントすると、**そのディレクトリに元からあったファイルは見えなくなる**（消えるのではなく隠れる。アンマウントすると戻る）。
>
> **引っかけ**：`umount` のスペルは **`umount`**（`unmount` ではない）。
>
> **引っかけ**：`mount` は **再起動で消える**。永続化は `/etc/fstab`。

---

## 15. 起動時のマウントを決める：`/etc/fstab`

システム起動時に **何をどこにどうマウントするか**は `/etc/fstab`（テキスト）に書く。**1行1エントリ、6つのフィールド**。

| # | フィールド | 内容 | 例 |
| --- | --- | --- | --- |
| 1 | デバイス | `UUID=...`、`LABEL=...`、`/dev/sda2`、LV など | `UUID=2f8d9683-...` |
| 2 | マウントポイント | ディレクトリ。スワップは `none` か `swap` | `/home` |
| 3 | 種類 | `ext4` `xfs` `vfat` `swap` `tmpfs` など | `ext4` |
| 4 | オプション | `defaults`、`noauto`、`nofail`、`ro` など（カンマ区切り） | `defaults,noatime` |
| 5 | **dump** | `dump(8)` でバックアップ対象にするか（0 か 1）。ほぼ **0** | `0` |
| 6 | **fsck の順序** | **`/` は 1、他は 2、チェックしない場合は 0** | `2` |

```
# <デバイス>                               <マウントポイント> <種類> <オプション> <dump> <fsck>
UUID=2f8d9683-bdaa-404c-bb6b-62fc5f49272e  /                  ext4   defaults      0      1
UUID=EB38-696F                             /boot/efi          vfat   umask=0077    0      1
UUID=c8086af0-6e12-4c79-b5cc-bdeba6c7308a  none               swap   sw            0      0
/dev/vg0/data                              /data              xfs    defaults      0      0
```

（設定ファイルの書式の例。UUID は本章の実験で作ったもの）

`fstab(5)` による各フィールドの説明：第6フィールドは「`fsck(8)` がブート時にチェックする順序を決める。**ルートファイルシステムは 1、ほかは 2**。省略すると 0（チェックしない）」。

| オプション | 意味 |
| --- | --- |
| `defaults` | 標準の組み合わせ |
| **`noauto`** | **起動時に自動でマウントしない**（`mount -a` でも対象外。**明示的に `mount` したときだけ**） |
| **`nofail`** | **デバイスが無くてもエラーにしない**（外付けディスクなどで、起動が止まらないように） |
| **`user`** | **一般ユーザーがマウントできる**。マウントした本人だけがアンマウントできる（`noexec,nosuid,nodev` も暗黙に付く） |
| **`users`** | **誰でも**マウントとアンマウントができる |
| `ro` | 読み取り専用 |
| `x-systemd.automount` | アクセスされたときにマウント |

`mount(8)` に、`user` は「一般ユーザーがマウントできる。マウントしたユーザー名が記録され、同じユーザーがアンマウントできる」、`users` は「誰でもマウント・アンマウントできる」、`noauto` は「明示的にしかマウントされない（`-a` では対象外）」、`nofail` は「デバイスが存在しなくてもエラーを報告しない」とある。

> **引っかけ**：デバイス名（`/dev/sdb1`）は **接続順で変わる**ことがある。**UUID かラベルで書く**のが安全。
>
> **引っかけ**：**`/etc/fstab` を誤ると起動に失敗する**（緊急モードに落ちる）。編集したら **`mount -a` で先に試す**（問題があればその場でエラーが出る）。外付けの任意接続は `nofail` を付ける。
>
> **引っかけ**：`fstab` の第6フィールドの `0` は **チェックしない**。ルートは `1`。

---

## 16. 使用状況を調べる：`df`、`du`、`lsblk`、`blkid`

| コマンド | 調べるもの | 主なオプション |
| --- | --- | --- |
| **`df`** | **ファイルシステムごとの容量**（全体・使用中・空き・使用率・マウント先） | `-h` 人が読む単位、`-T` 種類も、`-i` **iノードの使用状況** |
| **`du`** | **ディレクトリ（ファイル）が使っている量** | `-h` 人が読む単位、`-s` 合計だけ、`--max-depth=N` 深さ、`--apparent-size` 見かけのサイズ、`-c`/`--total` 合計の行を足す、`-x` 別のファイルシステムを数えない |
| `lsblk` | ブロックデバイスの構成（ツリー） | `-f` ファイルシステム情報、`-o NAME,SIZE,UUID...` |
| `blkid` | デバイスの **UUID・ラベル・種類** | |

```console
$ df -hT /tmp | head -3
Filesystem     Type   Size  Used Avail Use% Mounted on
tmpfs          tmpfs  3.9G  144M  3.8G   4% /tmp
$ df -i /tmp | head -2
Filesystem      Inodes IUsed   IFree IUse% Mounted on
tmpfs          1016560   155 1016405    1% /tmp
$ du -sh /usr/bin
67M	/usr/bin
$ du -h --max-depth=1 /etc 2>/dev/null | sort -h | tail -3
624K	/etc/ssh
664K	/etc/ssl
3.0M	/etc
$ du -sh /tmp/l6/ext4.img; du -sh --apparent-size /tmp/l6/ext4.img
452K	/tmp/l6/ext4.img
300M	/tmp/l6/ext4.img
```

`df` は **ファイルシステム側の集計**、`du` は **ファイルを実際に数えて足した値**で、一致しないことがある（開いたまま削除されたファイルは `df` には効くが `du` には出ない）。

最後の例は、**同じファイルでも `du` の既定は実際に使っているディスク量（452K）、`--apparent-size` は見かけのサイズ（300M）**になる。`truncate` で作ったイメージは穴あきなので、2つの値が大きく違う。

> **引っかけ**：**`df` の空きが十分でもファイルを作れない**ことがある。**iノードが枯渇**している場合で、`df -i` で確認する。小さなファイルを大量に作るディレクトリで起きる。
>
> **引っかけ**：`df` は **ファイルシステム**単位、`du` は **ディレクトリ**単位。「どのディレクトリが容量を食っているか」は `du -h --max-depth=1 | sort -h`。

---

## 17. UUID とラベル、リムーバブルメディア：`/media`

デバイス名（`/dev/sdb1`）は接続順で変わりうる。**ファイルシステムそのものに付く識別子**で指定すると確実。

| 識別子 | 内容 | 確認 |
| --- | --- | --- |
| **UUID** | ファイルシステムの作成時に付く**一意の ID** | `blkid`、`lsblk -f`、`/dev/disk/by-uuid/` |
| **ラベル** | 人が付ける名前 | `blkid`、`/dev/disk/by-label/`。変更は `e2label`（ext）、`xfs_admin -L`（XFS） |

```console
$ blkid ext4.img
ext4.img: LABEL="data" UUID="2f8d9683-bdaa-404c-bb6b-62fc5f49272e" BLOCK_SIZE="1024" TYPE="ext4"
```

`mount UUID=2f8d9683-... /data`、`mount LABEL=data /data`、`/etc/fstab` の第1フィールドにも使える。

**リムーバブルメディア**（USB メモリ・SD・DVD）は、デスクトップ環境では **自動マウント**される（`/media/ユーザー名/ラベル` など）。サーバー（CLI）で **一般ユーザーが手でマウントできるようにする**には、`/etc/fstab` に **`user`**（または `users`）と **`noauto`** を付けた行を足す。

```
/dev/sdb1   /media/usb   vfat   noauto,user,umask=0000   0   0
```

（書式の例）これで一般ユーザーが `mount /media/usb` でき、`umount /media/usb` もできる。

> **引っかけ**：**`/media` は «リムーバブルメディアの自動マウント先»、`/mnt` は «管理者の一時的なマウント先»**（FHS、1.03.4）。
>
> **引っかけ**：**ラベルは重複しうる**（同じラベルのデバイスが2つあると、どちらが選ばれるか不定）。UUID は一意。

---

## 18. Debian 系と RPM 系の違い（この章）

| 項目 | Debian 系 | RPM 系 |
| --- | --- | --- |
| ファイルシステムの既定（インストーラー） | **ext4**（Debian のインストーラーの既定。この環境では確認していない） | **XFS**（AlmaLinux 10 のインストーラー Anaconda の設定ファイル `/etc/anaconda/profile.d/rhel.conf` に `file_system_type = xfs`。実機。RHEL 本体の文書は未確認） |
| パーティションツール | `fdisk` `gdisk` `parted`（`gdisk` は別パッケージ） | `fdisk` `parted`。**AlmaLinux 10 の BaseOS・AppStream・CRB・Extras のどれにも `gdisk`（`gptfdisk`）は無かった**（実機：`dnf provides '*/sbin/gdisk'`、`dnf repoquery gdisk gptfdisk`、`dnf search gptfdisk gdisk` がすべて `No matches found`）。**RPM 系で GPT を扱うなら `parted` か `fdisk`**（`fdisk` は GPT 対応） |
| `lsblk` `blkid` `mount` `df` `du` `mkswap` `swapon` | 同じ（util-linux） | 同じ |
| LVM | `lvm2` | `lvm2`（RHEL 系のインストーラーは既定で LVM を使うことが多い） |
| `/etc/fstab` | 同じ書式 | 同じ書式 |
| 最小インストールの `fstab` | コンテナでは空に近い（`# UNCONFIGURED FSTAB FOR BASE SYSTEM`） | コンテナでは存在しない |

---

## 19. 判断の型（まとめ）

| 状況 | まず疑う答え |
| --- | --- |
| ドライバを依存込みで入れたい | `modprobe`（`insmod` は依存を解決しない） |
| 2 TiB を超えるディスク | GPT |
| 基本パーティションを5つ以上 | MBR なら **拡張＋論理**、または GPT |
| UEFI で起動する | ESP（FAT32）が要る |
| パーティションを作ったのに使えない | `mkfs` をしていない |
| `fdisk` の変更を取り消したい | `w` の前に `q` |
| スワップファイルを作る | `fallocate` → `chmod 600` → `mkswap` → `swapon` |
| LV を縮小 | ファイルシステム → LV の順（XFS は縮小不可） |
| `/home` の容量不足 | 別パーティション・LVM で拡張 |
| 起動時に自動でマウント | `/etc/fstab` |
| 外付けが無くても起動させたい | `nofail` |
| 一般ユーザーにマウントを許す | `user`（`noauto` と併用） |
| 空きがあるのに作れない | `df -i`（iノード枯渇） |
| UUID を調べる | `blkid` / `lsblk -f` |

---

## 〔補足〕LPIC-1（101-500）のみで問われる点（カードにしない）

- **ファイルシステムの整合性の維持**：`fsck`、`e2fsck`、`tune2fs`、`xfs_repair`、`xfs_fsr`、`xfs_db`、`mke2fs`（LinuC 11.0 の 1.06 には項目が無い）。
- **ブートマネージャのインストール**（GRUB の `grub-install`、`/boot/grub/grub.cfg`）。
- **ファイルシステムのチェック順序**（`fstab` の第6フィールド）は LinuC でも読めればよいが、`fsck` のコマンド操作は LPIC 側。
- **`ldd` `ldconfig`**（共有ライブラリ）は 1.05 の〔補足〕。

---

## 事実 → 根拠

| 事実 | 根拠 |
| --- | --- |
| `/proc` と `/sys` は仮想で、`/proc/cpuinfo` `meminfo` `modules` `partitions` `swaps` `filesystems` がある | 実出力（Debian 13 コンテナ）。`proc(5)`、`sysfs(5)` |
| `insmod` は依存を解決せず、通常は `modprobe` を使う | `insmod(8)`（`Most users will want to use modprobe instead, which is more clever and can handle module dependencies`）、`modprobe(8)` |
| `lsmod` `insmod` `rmmod` `modprobe` のエラー出力 | 実出力（WSL2 カーネルのコンテナ。モジュールが無いため `modprobe` は失敗） |
| `lspci` `lsusb` の `-k` `-nn` `-t` `-v` | `lspci(8)`、`lsusb(8)` |
| udev が `/dev` を作り、権限とシンボリックリンクを整える。カーネルの名前は予測できない | `udev(7)` |
| MBR の基本パーティション4つ、拡張・論理の構造、GPT の GUID | `fdisk -l` と `sfdisk -d` の実出力。`fdisk(8)` |
| MBR の容量上限 2 TiB | 32ビットのセクタ番号 × 512 バイト = 2^32 × 512 = 2 TiB（計算）。**この環境では実機での確認は無し** |
| `fdisk` は GPT/MBR/Sun/SGI/BSD を理解する。`w` で書き込む | `fdisk(8)`、実出力 |
| `gdisk` は GPT の編集ツールで MBR から GPT に変換できる | `gdisk(8)` |
| `parted` は MBR と GPT を扱い、`-s` でコマンドを即時実行する | `parted(8)`、実出力（`parted -s p.img ...`） |
| ESP は GPT で `EFI System`（`C12A7328-...`、`gdisk` では `EF00`）、`parted` では `boot, esp` フラグ | `sfdisk -d`・`gdisk -l`・`parted print` の実出力 |
| LVM の PV・VG・LV の関係 | `lvm(8)`（`Physical Volume (PV)`、`Volume Group`、`Logical Volume (LV)`） |
| `lvextend -r`（`--resizefs`）、ext2/3/4 は縮小・拡大とも可（マウント中は拡大のみ）、`xfs_growfs` は拡張専用 | `lvextend(8)`、`resize2fs(8)`、`xfs_growfs(8)`（`xfs_growfs expands an existing XFS filesystem`）。**LVM の実行はこの環境では不可。man ページによる** |
| ext4・XFS・Btrfs・VFAT・exFAT の mkfs とラベル・UUID 形式 | `mkfs.ext4 / mkfs.xfs / mkfs.btrfs / mkfs.vfat / mkfs.exfat` と `blkid` の実出力 |
| XFS が RHEL 系の既定 | AlmaLinux 10 の `anaconda-core` パッケージ（40.22.3.57）の `/etc/anaconda/profile.d/rhel.conf` の `file_system_type = xfs`（実出力。AlmaLinux は RHEL の再構築で、**Red Hat の公式文書は 403 で取得できず未確認**） |
| ext4 が Debian 系の既定、FAT32 の 4 GiB 制限、Btrfs のスナップショット | 一般的な記載。**この環境では確認していない（インストーラーを動かしていない）** |
| AlmaLinux 10 のリポジトリに `gdisk` が無い | 実出力（`dnf repolist --all` で BaseOS・AppStream・CRB・Extras が有効な状態で検索。2026-12-11） |
| tmpfs はメモリ上のファイルシステム | `tmpfs(5)`（`contents reside in virtual memory`） |
| `mkfs` の既定は ext2 | `mkfs(8)`（`default filesystem type (currently ext2) is used`）、`mkfs(8)` の SYNOPSIS |
| `mkswap` は領域を初期化し、権限は 0600 が推奨。穴あきファイルは `swapon` に拒否される | `mkswap(8)`、`swapon(8)`（Files with holes）、実出力（`insecure permissions 0644, 0600 suggested`） |
| `swapon` は権限が無いと失敗する | 実出力（`swapon failed: Operation not permitted`） |
| `dd` はゼロを書き、`seek` だけだと穴あきになる（`ls -s` のブロック数が 0） | 実出力（`z.img` 3072 と `z2.img` 0） |
| `tmpfs` のマウント・`--bind`・`remount,ro` の動作 | 実出力。**`CAP_SYS_ADMIN` を与えたコンテナで取得した**（権限が無いコンテナでは実行不可）。`mount(8)` |
| `mount -o loop` は検証環境で失敗する | 実出力（`failed to setup loop device for ext4.img`）。ext4 のイメージのマウントは **実行できていない** |
| `fstab` の6フィールド、fsck の順序（ルートは 1、他は 2、省略は 0） | `fstab(5)` |
| `user` `users` `noauto` `nofail` の意味 | `mount(8)` のファイルシステム独立のマウントオプション |
| `df -i` は iノードの使用状況、`du --apparent-size` は見かけのサイズ | `df(1)`、`du(1)`、実出力 |
| `blkid` は UUID・ラベル・種類を表示する。`lsblk` の利用を推奨 | `blkid(8)` |
| GPT の既定のパーティション数 128 | `gdisk(8)`（`The default partition table size is 128 entries`）。`fdisk(8)` にも「パーティション数は多くのツールで 128 に制限される」とある |
| GPT の 8 ZiB 級の上限 | 64 ビットのセクタ番号 × 512 バイトからの**計算**（\(2^{64} \times 512\) バイト = 8 ZiB）。**UEFI 仕様書の記載は未確認**（試験では「実質無制限」の程度で足りる） |
| リムーバブルメディアの自動マウント先（`/media/ユーザー名/ラベル`）、SSD の `fstrim`、HDD/SSD の一般的な特徴 | 一般的な説明。`fstrim(8)` の存在のみ確認。**自動マウントの挙動はデスクトップ環境に依存し、この環境では確認していない** |
| 〔再確認 2026-12-11〕`mkfs` の既定 ext2、`mount` の `user` `users` は `noexec,nosuid,nodev` を伴う・`noauto` は `-a` の対象外・`nofail`・`defaults` の中身、`fstab` の第5・第6フィールド、`lvextend -r`、`resize2fs` の拡大と縮小の条件、`xfs_growfs` は拡張専用、`mkfs.xfs -f`、`modprobe` は `-` と `_` を区別しない、`fdisk` の `o` `g` `t` `w` `q` | Debian 13 の man ページと `fdisk` の実行。誤りは見つからなかった（FAT32 の 4 GiB は「4 GiB 未満」が正確だが未確認のまま） |
