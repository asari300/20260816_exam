---
title: 1.09 ネットワークの構成と利用（IPv4・ip・NetworkManager・名前解決・障害調査・ファイル取得）
order: 9
field: 1.09 ネットワークの構成と利用
desc: MAC と IP・ネットマスクと CIDR とサブネット化・プライベートアドレス・TCP UDP ICMP とポート番号・ip・NetworkManager（nmcli nmtui）・Netplan・ifupdown・iw・/etc/resolv.conf /etc/hosts /etc/nsswitch.conf・ping traceroute tracepath ss nc host dig・ip route・scp curl wget sha256sum md5sum
---

# 1.09 ネットワークの構成と利用

102試験の主題1.09（重要度の小計 **14**。102試験で最も重い）。項目は 1.09.1「インターネットプロトコルの基礎」（重要度3）、1.09.2「基本的なネットワーク構成」（4）、1.09.3「基本的なネットワークの問題解決」（4）、1.09.4「リモートシステムとのファイル転送と取得」（3）。
**IPv4 の計算**・**`ip` の読み書き**・**設定の仕組み（NetworkManager・Netplan・ifupdown）の見分け**・**名前解決の順序**・**「通じない」ときの切り分け**がこの主題の中心になる。

| 項目 | 内容 | 節 |
| --- | --- | --- |
| 1.09.1 | MAC アドレスと IP アドレスの役割の違い | 1 |
| 1.09.1 | ネットワークマスク・CIDR 表記法・サブネット化・パブリック/プライベート・ブロードキャスト | 2・3 |
| 1.09.1 | デフォルトゲートウェイ・ループバックアドレス | 3・4 |
| 1.09.1 | TCP・UDP・ICMP、ポート（22/SSH 25/SMTP 53/DNS 80/HTTP 123/NTP 443/HTTPS） | 5・6 |
| 1.09.2 | インターフェース名と `ip`（稼働状態・アドレス） | 7・8 |
| 1.09.2 | NetworkManager（`nmcli` `nmtui` `/etc/NetworkManager/`） | 10 |
| 1.09.2 | Netplan（`netplan apply` `/etc/netplan/`） | 11 |
| 1.09.2 | ifupdown（`ifup` `ifdown` `/etc/network/interfaces`） | 12 |
| 1.09.2 | 無線 LAN の確認（`iw`） | 13 |
| 1.09.2 | `/etc/resolv.conf` `/etc/hosts`（`/etc/nsswitch.conf` と併せて） | 14 |
| 1.09.3 | `host` `dig` `ping` `netcat`（`nc` `ncat`）`ss` `traceroute` `tracepath` | 15〜18 |
| 1.09.3 | インターフェースの追加・起動・停止・削除・再設定（`ip` `nmcli` `nmtui` `netplan` `ifup` `ifdown`）と切り分けの順序 | 8〜12・19 |
| 1.09.3 | ルーティングテーブルの参照・変更（`ip route`） | 9 |
| 1.09.4 | `scp`（SSH 経由のファイル転送）、`curl` `wget`（Web からの取得）、`sha256sum` `md5sum`（整合性の確認） | 20 |

この章の実機の出力は **Debian 13 のコンテナ**で取った。ネットワークは、**使い捨てのコンテナの中に作ったネットワーク名前空間**（`unshare -n`）に仮想インターフェース（dummy・veth）を作り、**文書用アドレス**（`192.0.2.0/24` と `198.51.100.0/24`、`example.com`。RFC 5737）で試している。ホストの実際のアドレスは1つも載せていない。AlmaLinux 10 は NetworkManager の既定の場所だけ確認した。

---

## 1. MAC アドレスと IP アドレス

| | MAC アドレス | IP アドレス（IPv4） |
| --- | --- | --- |
| 層 | データリンク層（イーサネット） | ネットワーク層 |
| 長さ | 48 ビット（`fa:90:08:ee:94:a3` のように 16 進で 6 組） | 32 ビット（`192.0.2.10` のように 10 進で 4 組） |
| 付く場所 | **NIC に付く**（工場で割り当て。仮想 NIC では乱数） | **インターフェースに設定する**（付け替えられる） |
| 届く範囲 | **同じネットワーク（ブロードキャストドメイン）の中だけ** | ルーターをまたいで世界中に届く |
| 役割 | 同じセグメント内で **次の機器を特定** | **最終的な宛先**を特定 |

通信は「IP で宛先を決め、**同じセグメント内の次の一手は MAC で送る**」という二段構えで進む。宛先が同じネットワーク内なら宛先の MAC を、**外ならデフォルトゲートウェイの MAC** を探して送る。IP アドレスから MAC アドレスを探す仕組みが **ARP**で、結果は `ip neigh` で見える。

```console
$ ip neigh
192.0.2.1 dev c0 lladdr 7e:b9:20:ff:61:31 REACHABLE
```

`192.0.2.1`（ゲートウェイ）の MAC を覚えている。誰もいないアドレスにゲートウェイを向けると、`192.0.2.2 dev c0 INCOMPLETE`（MAC が分からない）になる（節 9）。

---

## 2. IPv4 アドレスとネットマスク

IPv4 アドレスは **ネットワーク部**と **ホスト部**に分かれる。どこで分けるかを示すのが **ネットマスク**（サブネットマスク）。

| 表記 | 意味 |
| --- | --- |
| `255.255.255.0` | 10 進のネットマスク。**1 が続く部分がネットワーク部** |
| `/24`（**CIDR 表記**） | ネットワーク部が先頭の **24 ビット**。`192.0.2.10/24` のようにアドレスの後ろに付ける |

主なプレフィックス長（`ipaddress` モジュールで計算）。

| CIDR | ネットマスク | アドレス数 | 使えるホスト数 |
| --- | --- | ---: | ---: |
| `/8` | `255.0.0.0` | 16,777,216 | 16,777,214 |
| `/16` | `255.255.0.0` | 65,536 | 65,534 |
| `/20` | `255.255.240.0` | 4,096 | 4,094 |
| `/22` | `255.255.252.0` | 1,024 | 1,022 |
| `/24` | `255.255.255.0` | 256 | **254** |
| `/25` | `255.255.255.128` | 128 | 126 |
| `/26` | `255.255.255.192` | 64 | 62 |
| `/27` | `255.255.255.224` | 32 | 30 |
| `/28` | `255.255.255.240` | 16 | 14 |
| `/29` | `255.255.255.248` | 8 | 6 |
| `/30` | `255.255.255.252` | 4 | 2 |

**使えるホスト数 = 2 の（32 − プレフィックス長）乗 − 2**。引く 2 は **ネットワークアドレス**（ホスト部がすべて 0）と **ブロードキャストアドレス**（ホスト部がすべて 1）。

### 計算の型

アドレスとマスクの **AND** がネットワークアドレス。ホスト部をすべて 1 にしたものがブロードキャストアドレス。

| アドレス/長さ | ネットワークアドレス | ブロードキャスト | 使えるホストの範囲 |
| --- | --- | --- | --- |
| `192.0.2.10/24` | `192.0.2.0` | `192.0.2.255` | `192.0.2.1`〜`192.0.2.254` |
| `198.51.100.77/26` | `198.51.100.64` | `198.51.100.127` | `.65`〜`.126`（62台） |
| `203.0.113.130/25` | `203.0.113.128` | `203.0.113.255` | `.129`〜`.254`（126台） |
| `10.1.2.3/22` | `10.1.0.0` | `10.1.3.255` | `10.1.0.1`〜`10.1.3.254` |
| `172.16.5.9/20` | `172.16.0.0` | `172.16.15.255` | `172.16.0.1`〜`172.16.15.254` |

**途中のオクテットで切れる場合のコツ**：`/26` なら 4 番目のオクテットが **64 刻み**（`0, 64, 128, 192`）で区切られる。`77` は `64`〜`127` の中なので、ネットワークは `.64`、ブロードキャストは `.127`。`/22` は 3 番目のオクテットが **4 刻み**（`0, 4, 8, ...`）。

### サブネット化

1つのネットワークを **ホスト部の一部をネットワーク部に借りて**分割する。`192.0.2.0/24` を4つに分けると `/26`（借りるビットは 2）になる。

| サブネット | ネットワークアドレス | ホストの範囲 | ブロードキャスト |
| --- | --- | --- | --- |
| 1 | `192.0.2.0/26` | `.1`〜`.62` | `.63` |
| 2 | `192.0.2.64/26` | `.65`〜`.126` | `.127` |
| 3 | `192.0.2.128/26` | `.129`〜`.190` | `.191` |
| 4 | `192.0.2.192/26` | `.193`〜`.254` | `.255` |

> **引っかけ**：`/24` の 254 ではなく **256 − 2 = 254** という式を覚える。**`/30` は 2 台**（ルーター同士の接続など）、`/31` と `/32` は特殊。
> **引っかけ**：ネットマスクは **1 が左から連続**していなければならない。`255.255.0.255` のような値は不正。`255.255.255.192` を見て `/26` と即答できるようにする（192 = 128 + 64 = 上位 2 ビット）。
> **引っかけ**：同じネットワークかどうかは **自分のマスクで両方のアドレスを AND して比べる**。同じなら直接通信し、違えばデフォルトゲートウェイに送る。

---

## 3. パブリックとプライベート、特別なアドレス

| 種類 | 範囲 | 意味 |
| --- | --- | --- |
| **プライベートアドレス**（RFC 1918） | `10.0.0.0/8`（`10.0.0.0`〜`10.255.255.255`）、`172.16.0.0/12`（`172.16.0.0`〜`172.31.255.255`）、`192.168.0.0/16` | 組織の内側で自由に使える。**インターネットにはそのまま出られない**（NAT で変換する） |
| **パブリック（グローバル）アドレス** | 上記・特殊用途以外 | インターネットで一意。割り当てを受けて使う |
| **ループバック** | `127.0.0.0/8`（普通は `127.0.0.1`、名前は `localhost`） | **自分自身**。外に出ない（RFC 1122：ホストの外に現れてはならない） |
| **リンクローカル** | `169.254.0.0/16`（RFC 3927） | DHCP が使えないときに自動で付く。**同じセグメント内だけ**で有効 |
| **文書用（TEST-NET）** | `192.0.2.0/24`、`198.51.100.0/24`、`203.0.113.0/24`（RFC 5737） | 説明や例に使う。実在の機器に割り当てない。**この教材の例はこれ** |
| **ブロードキャスト** | ホスト部がすべて 1（`192.0.2.255`）、`255.255.255.255` | **同じセグメントの全員**宛て。ルーターは越えない |

> **引っかけ**：`172.16.0.0/12` の範囲は **`172.16`〜`172.31`**。`172.32.x.x` は **パブリック**。`192.168.0.0/16` 以外の `192.x` もパブリック。
> **引っかけ**：`127.0.0.1` だけでなく **`127.0.0.0/8` 全体**がループバック。

### デフォルトゲートウェイ

宛先が自分のネットワークの外のとき、パケットを渡す先のルーターが **デフォルトゲートウェイ**。ルーティングテーブルでは **`default`**（`0.0.0.0/0`）の行になる。**ゲートウェイは自分と同じサブネットのアドレスでなければならない**。

```console
# ip route add default via 198.51.100.1
Error: Nexthop has invalid gateway.
```

自分が `192.0.2.10/24` なのに、サブネット外の `198.51.100.1` を指定した場合のエラー（実機）。**直接つながっていない相手は次の宛先にできない**。

---

## 4. 経路の実験に使った構成

節 9・16・17 の `ping` `ip route` `traceroute` は、次の3つのネットワーク名前空間で実際に動かした出力。

```text
client (192.0.2.10/24) --- router (192.0.2.1/24 と 198.51.100.1/24、転送あり) --- server (198.51.100.20/24)
```

---

## 5. TCP、UDP、ICMP

| | TCP | UDP | ICMP |
| --- | --- | --- | --- |
| 層 | トランスポート | トランスポート | **ネットワーク層**（IP の制御用） |
| 接続 | **接続型**（3 ウェイハンドシェイク） | **コネクションレス** | － |
| 信頼性 | 到達確認・再送・順序保証 | **無し**（落ちても再送しない） | 通知のみ |
| ポート | あり | あり | **無し**（種類とコードで区別） |
| 用途 | Web・SSH・メール | DNS の問い合わせ・NTP・ストリーミング | `ping`・到達不能の通知 |
| 速度・負荷 | 重い | 軽い | － |

- **TCP** の接続開始：**SYN → SYN/ACK → ACK**（3 ウェイハンドシェイク）。
- **ICMP** には **ポート番号がない**。`ping` は ICMP の Echo Request / Echo Reply を使う。**`ping` が通る＝そのサービスが動いている**ではない（ポートの話ではない）。
- 経路上でパケットが運べなくなったとき、ルーターは **ICMP エラー**（`Destination Net Unreachable`、`Time to live exceeded` など）を送り返す（節 17 の実機の出力）。

## 6. ポート番号

ポート番号は **TCP/UDP で 0〜65535**。サービスの窓口を示す。範囲は IANA の割り当て（RFC 6335）で **システムポート 0〜1023**（ウェルノウン）、**ユーザーポート 1024〜49151**、**ダイナミックポート 49152〜65535**。クライアントが使う一時的なポートは通常ダイナミックの範囲から選ばれる。

| ポート | サービス | プロトコル | 備考 |
| ---: | --- | --- | --- |
| **22** | **SSH**（安全なリモートログイン・`scp`・`sftp`） | TCP | |
| **25** | **SMTP**（メール配送） | TCP | 利用者のメール送信は `587`（submission） |
| **53** | **DNS**（名前解決） | **UDP と TCP** | 通常の問い合わせは UDP。大きい応答・ゾーン転送は TCP |
| **80** | **HTTP** | TCP | |
| **123** | **NTP**（時刻同期、1.11） | **UDP** | |
| **443** | **HTTPS** | TCP | `/etc/services` には HTTP/3 用に UDP の 443 もある |

```console
$ grep -E '^(ssh|smtp|domain|http|ntp|https)[[:space:]]' /etc/services
ssh		22/tcp				# SSH Remote Login Protocol
smtp		25/tcp		mail
domain		53/tcp				# Domain Name Server
domain		53/udp
http		80/tcp		www		# WorldWideWeb HTTP
ntp		123/udp				# Network Time Protocol
https		443/tcp				# http protocol over TLS/SSL
https		443/udp				# HTTP/3
```

`/etc/services` は **サービス名とポート番号の対応表**。`ss` や `nmap` がポート番号を名前で表示するときに引く（`-n` を付けると数字のまま）。

> **引っかけ**：DNS は **UDP だけではない**（53 は TCP も）。NTP は **UDP**。SMTP（25）は **メール配送**で、メールを読む POP3（110）・IMAP（143）とは別。

---

## 7. インターフェースの名前と状態

Linux のネットワークインターフェースには名前が付く。昔は `eth0` `wlan0` の連番、今の多くの配布物は **予測可能なインターフェース名**（systemd）で、**接続の位置や種類から決まる**。

| 接頭辞 | 種類 | 例 |
| --- | --- | --- |
| `en` | **Ethernet**（有線） | `enp0s3`（PCI の位置）、`ens33`（スロット番号）、`eno1`（オンボード） |
| `wl` | **無線 LAN** | `wlp2s0` |
| `ww` | 無線 WAN（携帯網） | `wwp0s20u4` |
| `lo` | **ループバック** | `lo` |

接頭辞は `systemd.net-naming-scheme(7)` の表（`en` Ethernet、`wl` WLAN、`ww` WWAN、`sl` SLIP）による。`enp0s3` は「Ethernet・PCI バス 0・スロット 3」と読む。仮想マシンやコンテナでは `eth0` のままの環境もある（この章の実験で使った名前は `eth0` `c0` など）。

> **引っかけ**：`eth0` が見えないからといって異常ではない。**`ip link` で実際の名前を確認する**。

### `ip link`：リンクの状態

```console
$ ip link show eth0
2: eth0: <BROADCAST,NOARP,UP,LOWER_UP> mtu 1500 qdisc noqueue state UNKNOWN mode DEFAULT group default qlen 1000
    link/ether 1a:0d:f4:2a:82:a4 brd ff:ff:ff:ff:ff:ff
```

| 表示 | 意味 |
| --- | --- |
| `UP`（フラグの中） | **管理上有効**（`ip link set eth0 up` で付く） |
| `LOWER_UP` | **物理的にリンクが上がっている**（ケーブルがつながっている） |
| `state UP` / `DOWN` | 実際の動作状態。**`UP` でも `LOWER_UP` が無ければケーブル抜け** |
| `link/ether` | MAC アドレス |
| `mtu 1500` | 1回に運べる最大のサイズ |
| `lo` の `state UNKNOWN` | ループバックは物理リンクがないので `UNKNOWN` と出る |

---

## 8. `ip` コマンド（`iproute2`）

`ip` は **`ifconfig` `route` `arp` の後継**で、インターフェース・アドレス・経路・ARP を1つのコマンドで扱う。

| 目的 | `ip`（現在） | 旧 net-tools（非推奨） |
| --- | --- | --- |
| アドレスの一覧 | `ip addr`（`ip a`） | `ifconfig` |
| リンクの状態 | `ip link` | `ifconfig` |
| アドレスを追加 | `ip addr add 192.0.2.10/24 dev eth0` | `ifconfig eth0 192.0.2.10 netmask 255.255.255.0` |
| 起動・停止 | `ip link set eth0 up` / `down` | `ifconfig eth0 up` / `down` |
| 経路の表示 | `ip route` | `route -n`、`netstat -r` |
| デフォルトルートの追加 | `ip route add default via 192.0.2.1` | `route add default gw 192.0.2.1` |
| ARP キャッシュ | `ip neigh` | `arp -a` |
| ソケットの一覧 | `ss` | `netstat` |

`ifconfig` `netstat` `route` は `net-tools` パッケージで、**標準では入っていない配布物が多い**（このコンテナでは `command not found`）。

### 表示

```console
$ ip -br a
lo               UNKNOWN        127.0.0.1/8 ::1/128
eth0             UNKNOWN        192.0.2.10/24 fe80::180d:f4ff:fe2a:82a4/64
$ ip -4 addr show dev eth0
2: eth0: <BROADCAST,NOARP,UP,LOWER_UP> mtu 1500 qdisc noqueue state UNKNOWN group default qlen 1000
    inet 192.0.2.10/24 scope global eth0
       valid_lft forever preferred_lft forever
```

| オプション | 意味 |
| --- | --- |
| `-br`（`-brief`） | 1行にまとめる |
| `-4` / `-6` | IPv4 / IPv6 だけ |
| `-s link show eth0` | 送受信のカウンタ（バイト・パケット・エラー・ドロップ） |
| `-c` | 色付き |

`fe80::...` は **IPv6 のリンクローカルアドレス**（IPv6 を有効にすると自動で付く）。

```console
$ ip -s link show eth0
2: eth0: <BROADCAST,NOARP,UP,LOWER_UP> mtu 1500 qdisc noqueue state UNKNOWN mode DEFAULT group default qlen 1000
    link/ether 1a:0d:f4:2a:82:a4 brd ff:ff:ff:ff:ff:ff
    RX:  bytes packets errors dropped  missed   mcast
             0       0      0       0       0       0
    TX:  bytes packets errors dropped carrier collsns
            70       1      0       0       0       0
```

### 変更：**再起動すると消える**

```console
# ip addr add 192.0.2.11/24 dev eth0         # アドレスを追加（複数持てる）
# ip -br a show eth0
eth0             UNKNOWN        192.0.2.10/24 192.0.2.11/24 fe80::180d:f4ff:fe2a:82a4/64
# ip addr del 192.0.2.11/24 dev eth0         # 削除
# ip link set eth0 down                      # 停止
# ip link set eth0 up                        # 起動
```

> **引っかけ**：**`ip` での変更は一時的**。再起動やネットワークサービスの再起動で消える。**永続化するのは NetworkManager・Netplan・ifupdown**（節 10〜12）。
> **引っかけ**：`ip addr add` は **アドレスを追加**する（置き換えない）。古いアドレスを消すには `ip addr del`。全消去は `ip addr flush dev eth0`。
> **引っかけ**：**`ip link set eth0 down` すると、そのインターフェースを通る経路（デフォルトルートを含む）も消える**。`up` に戻しても **デフォルトルートは戻らず**、直結のネットワークの経路だけが戻る（実機：`down` → `up` の後は `192.0.2.0/24 dev eth0` だけ）。

---

## 9. ルーティング：`ip route`

```console
$ ip route
192.0.2.0/24 dev c0 proto kernel scope link src 192.0.2.10
default via 192.0.2.1 dev c0
```

| 行 | 意味 |
| --- | --- |
| `192.0.2.0/24 dev c0 ... src 192.0.2.10` | **直結のネットワーク**。アドレスを付けると **カーネルが自動で作る**（`proto kernel`）。ゲートウェイを通さず直接送る |
| `default via 192.0.2.1 dev c0` | **それ以外はすべて `192.0.2.1` に渡す** |

選ばれる経路は **一番具体的な（プレフィックスが長い）もの**（最長一致）。`default` は `/0` で最も弱い。

| 操作 | コマンド |
| --- | --- |
| 追加 | `ip route add 203.0.113.0/24 via 192.0.2.254`、`ip route add default via 192.0.2.1` |
| **置き換え** | `ip route replace default via 192.0.2.254 dev eth0`（無ければ追加、あれば置換） |
| 削除 | `ip route del default`、`ip route del 203.0.113.0/24` |
| どの経路を使うか | `ip route get 203.0.113.5` |

```console
# ip route replace default via 192.0.2.254 dev eth0
# ip route get 203.0.113.5
203.0.113.5 via 192.0.2.254 dev eth0 src 192.0.2.10 uid 0
# ip route get 192.0.2.77
192.0.2.77 dev eth0 src 192.0.2.10 uid 0
```

`ip route get` は **実際にその宛先にどの経路・どの送信元アドレスが選ばれるか**を答える。経路の調査で最も確実。

### 間違ったデフォルトルートを直す

3つの典型。

| 症状 | 原因 | 直し方 |
| --- | --- | --- |
| `ping: connect: Network is unreachable` | **デフォルトルートが無い**（自分のネットワーク外へ出る経路がない） | `ip route add default via ゲートウェイ` |
| `Error: Nexthop has invalid gateway.` | ゲートウェイが **自分のサブネットに無い**（アドレスかマスクの誤り） | ゲートウェイか自分のアドレスを直す |
| ping が応答しない（`100% packet loss`）。`ip neigh` に **`INCOMPLETE`** | ゲートウェイのアドレスは正しい形だが、**そのアドレスに機器がいない**（アドレスの書き間違い） | `ip route replace default via 正しいゲートウェイ` |

```console
$ ip route replace default via 192.0.2.2         # 誰もいないアドレスを指定
$ ping -c2 -W1 198.51.100.20
--- 198.51.100.20 ping statistics ---
2 packets transmitted, 0 received, 100% packet loss, time 1026ms
$ ip neigh
192.0.2.1 dev c0 lladdr 7e:b9:20:ff:61:31 REACHABLE
192.0.2.2 dev c0 INCOMPLETE
$ ip route replace default via 192.0.2.1         # 直す
$ ping -c1 198.51.100.20
1 packets transmitted, 1 received, 0% packet loss, time 0ms
```

`default` を **複数**書くと `metric`（小さいほど優先）で選ばれる。**二重にデフォルトゲートウェイがあると、思わぬ側に出る**ので、直すときは `del` で消すか `replace` で置き換える。

`ping` の止め方は 3 つ。**`-c 回数`** は送る個数、**`-W 秒`** は **1 個ごとに応答を待つ時間**、**`-w 秒`** は **全体の期限**（個数にかかわらず、その秒数で終わる）。応答のない宛先に `ping -w 3 -c 100 -W 1 203.0.113.9` を実行すると、約 3 秒で終わった（実機、Debian 13）。

---

## 10. NetworkManager：`nmcli`、`nmtui`

**NetworkManager** は多くのデスクトップと RHEL 系のサーバーの標準の設定の仕組み。ネットワークの設定を **接続プロファイル**（connection）として保存し、**デバイス**（インターフェース）に適用する。

| 用語 | 意味 |
| --- | --- |
| **デバイス**（device） | 物理・仮想のインターフェース（`eth0`） |
| **接続**（connection / profile） | **設定の束**（アドレス・ゲートウェイ・DNS・自動接続）。1つのデバイスに複数の接続を作って切り替えられる |

| コマンド | 内容 |
| --- | --- |
| `nmcli general status` | NetworkManager の状態 |
| `nmcli device status` | **デバイス**の一覧と状態（`connected` `disconnected` `unmanaged`） |
| `nmcli connection show` | **接続プロファイル**の一覧 |
| `nmcli connection show 名前` | プロファイルの全項目 |
| `nmcli device show デバイス` | デバイスの実際のアドレス・ゲートウェイ・DNS |
| `nmcli connection add type ethernet ifname eth0 con-name 名前 ...` | プロファイルを作る |
| `nmcli connection modify 名前 項目 値` | 項目を変える |
| `nmcli connection up 名前` / `down 名前` | 有効化／無効化 |
| `nmcli connection delete 名前` | プロファイルを削除 |
| `nmcli device wifi list` | 見える無線 LAN の一覧 |
| `nmtui` | **メニュー式の画面**（ネットワークの接続の編集・有効化・ホスト名の設定） |

実機の出力（コンテナの中に NetworkManager 1.52.1 を起動し、dummy デバイスに接続を作った）。

```console
$ nmcli connection add type dummy ifname dm0 con-name lab ipv4.method manual ipv4.addresses 192.0.2.10/24 ipv4.gateway 192.0.2.1 ipv4.dns 192.0.2.53 ipv4.dns-search example.com ipv6.method disabled
Connection 'lab' (52419096-71f9-4a52-a705-583b6a8bce5d) successfully added.
$ nmcli connection show
NAME  UUID                                  TYPE      DEVICE
lab   52419096-71f9-4a52-a705-583b6a8bce5d  dummy     dm0
lo    fd3214f2-7e98-4a57-9107-6ba1d2583822  loopback  lo
$ nmcli device status
DEVICE  TYPE      STATE                   CONNECTION
dm0     dummy     connected               lab
lo      loopback  connected (externally)  lo
$ ip route
default via 192.0.2.1 dev dm0 proto static metric 550
192.0.2.0/24 dev dm0 proto kernel scope link src 192.0.2.10 metric 550
```

実際の有線 LAN では `type ethernet`（`ifname` はデバイス名）。`ipv4.method` は **`manual`**（静的）か **`auto`**（DHCP）。

| 項目 | 内容 |
| --- | --- |
| `ipv4.method manual` / `auto` | 静的／DHCP |
| `ipv4.addresses 192.0.2.10/24` | アドレスとプレフィックス長 |
| `ipv4.gateway` | デフォルトゲートウェイ |
| `ipv4.dns` `ipv4.dns-search` | DNS サーバー・検索ドメイン |
| `connection.autoconnect yes` | 起動時に自動接続 |

> **引っかけ**：**`nmcli connection modify` はプロファイル（ファイル）を書き換えるだけで、動いているインターフェースにはまだ反映されない**。`nmcli connection up 名前`（または再接続）で反映される。実機：`modify` の直後の `ip a` は `192.0.2.10/24` のまま、`up` の後に `192.0.2.99/24` になった。

> **引っかけ**：`nmcli device` と `nmcli connection` の違い。**device は実物、connection は設定**。`nmcli connection show` は、つながっていないプロファイルも出る。

### 保存される場所

NetworkManager のプロファイルは **`/etc/NetworkManager/system-connections/`** に `名前.nmconnection` というファイルで保存される（**keyfile** 形式。権限 `600`、root だけが読める）。

```ini
[connection]
id=lab
uuid=52419096-71f9-4a52-a705-583b6a8bce5d
type=dummy
interface-name=dm0

[ipv4]
address1=192.0.2.10/24
dns=192.0.2.53;
dns-search=example.com;
gateway=192.0.2.1
method=manual
```

| 場所 | 内容 |
| --- | --- |
| `/etc/NetworkManager/NetworkManager.conf` | NetworkManager 本体の設定 |
| `/etc/NetworkManager/conf.d/` | 設定の断片（上書き） |
| `/etc/NetworkManager/system-connections/` | **接続プロファイル**（keyfile） |

AlmaLinux 10 では `NetworkManager` パッケージを入れると、この3つの場所（`NetworkManager.conf`、`conf.d`、`system-connections`）が作られ、**旧形式の `/etc/sysconfig/network-scripts/`（ifcfg ファイル）は存在しなかった**。古い教材にある `ifcfg-eth0` の書き方は、RHEL 系の現行版では使わない。

---

## 11. Netplan（Ubuntu 系）：`netplan apply`、`/etc/netplan/`

**Netplan** は **YAML でネットワークを宣言**し、実際の設定は裏で **NetworkManager か systemd-networkd** が行う（`renderer`）。Ubuntu の標準。

```yaml
network:
  version: 2
  renderer: networkd          # または NetworkManager
  ethernets:
    eth0:
      addresses: [192.0.2.10/24]
      routes:
        - to: default
          via: 192.0.2.1
      nameservers:
        addresses: [192.0.2.53]
        search: [example.com]
```

設定ファイルは **`/etc/netplan/*.yaml`**（ファイル名の辞書順に読まれ、後のものが優先して統合される）。

| コマンド | 内容 |
| --- | --- |
| `netplan generate` | YAML から **下回りの設定ファイルを生成**する（反映はしない） |
| `netplan apply` | 生成して **反映**する |
| `netplan try` | 反映して、**確認が無ければ自動で元に戻す**（リモートで設定を変えて繋がらなくなるのを防ぐ） |
| `netplan get` | 統合された設定を表示 |

```console
# netplan generate
# cat /run/systemd/network/10-netplan-eth0.network
[Match]
Name=eth0

[Network]
LinkLocalAddressing=ipv6
Address=192.0.2.10/24
DNS=192.0.2.53
Domains=example.com

[Route]
Destination=0.0.0.0/0
Gateway=192.0.2.1
```

`renderer: networkd` なら `/run/systemd/network/` に systemd-networkd 用の `.network` ファイルができる（NetworkManager なら NetworkManager 用の設定ができる）。Netplan 自体は **設定を翻訳する層**で、通信を管理するのは下回り。

YAML の誤りと権限の警告（実機）。

```console
# netplan generate                     # addresses にリストでなく文字列を書いた
/etc/netplan/60-bad.yaml:5:18: Error in network definition: expected sequence
      addresses: 192.0.2.10/24
                 ^
# chmod 644 /etc/netplan/50-lab.yaml; netplan generate
** (generate:3631): WARNING **: 17:20:46.471: Permissions for /etc/netplan/50-lab.yaml are too open. Netplan configuration should NOT be accessible by others.
```

> **引っかけ**：YAML は **インデントが意味を持つ**（タブ不可・空白）。`addresses` は **リスト**（`[ ]` または `- `）。
> **引っかけ**：`/etc/netplan/*.yaml` は **`600`**（root だけ）にする。他人が読める権限だと警告が出る。
> **注意**：`netplan generate` の最後に `Failed to send reload request` と出たのは、このコンテナで systemd-networkd が動いていないため。`netplan apply` は実行していない（コンテナの通信を切るため）。実際の機器では `netplan try` で試すのが安全。

---

## 12. ifupdown（Debian 系の従来方式）：`ifup`、`ifdown`、`/etc/network/interfaces`

Debian の従来のネットワーク設定。**設定ファイルは `/etc/network/interfaces`**（と `/etc/network/interfaces.d/`）。

```console
# cat /etc/network/interfaces.d/eth0
auto eth0
iface eth0 inet static
    address 192.0.2.10/24
    gateway 192.0.2.1
# ifup eth0
# ip -br a show eth0
eth0             UNKNOWN        192.0.2.10/24 fe80::a40f:75ff:fe84:71d6/64
# ip route
default via 192.0.2.1 dev eth0 onlink
192.0.2.0/24 dev eth0 proto kernel scope link src 192.0.2.10
# ifdown eth0
# ip -br a show eth0
eth0             DOWN
```

| 記述 | 意味 |
| --- | --- |
| `auto eth0` | **起動時に自動で `ifup` する** |
| `allow-hotplug eth0` | デバイスが現れたときに `ifup`（ホットプラグ向け） |
| `iface eth0 inet static` | **静的**な IPv4 設定（`address` `gateway` を書く） |
| `iface eth0 inet dhcp` | **DHCP** で取得 |
| `ifup --no-act eth0` | **実行せず**に何をするか表示（実機：`ip addr add ...` `ip route add default via ...` が出た） |
| `ifquery eth0` | その設定の内容を表示 |

| コマンド | 内容 |
| --- | --- |
| `ifup インターフェース` | 設定ファイルの内容を適用して上げる |
| `ifdown インターフェース` | **設定した内容を外して**下げる |

> **引っかけ**：`ifup` は **`/etc/network/interfaces` に書かれたインターフェース**にしか使えない。書いていなければ `ifup: unknown interface eth9` のように失敗する（実機）。

---

## 13. 無線 LAN：`iw`

`iw` は **無線 LAN（nl80211）のデバイスの状態を見る**コマンド（古い `iwconfig` の後継）。接続の設定は NetworkManager（`nmcli device wifi connect`）や `wpa_supplicant` に任せ、`iw` は **状態の確認**に使う。

| コマンド | 内容 |
| --- | --- |
| `iw dev` | 無線インターフェースの一覧（名前・種類・チャンネルなど） |
| `iw dev wlan0 link` | **接続中のアクセスポイント**（SSID・周波数・信号強度・速度） |
| `iw dev wlan0 scan` | 周囲のアクセスポイントの探索（root が必要） |
| `iw dev wlan0 station dump` | 接続の統計 |
| `iw list` | 無線ハードウェアの能力 |
| `nmcli device wifi list` | NetworkManager から見たアクセスポイントの一覧 |

このコンテナには無線デバイスがないので、`iw dev` は何も出さない（`nmcli radio` は `WIFI-HW missing`）。**出力の例は取れていない**。コマンドの形は `iw(8)` による。

---

## 14. 名前解決：`/etc/hosts`、`/etc/resolv.conf`、`/etc/nsswitch.conf`

名前（`web.example.com`）から IP アドレスを引くことを **名前解決**という。クライアント側で関わるのは3つのファイル。

| ファイル | 役割 |
| --- | --- |
| **`/etc/nsswitch.conf`** | **どの情報源をどの順番で引くか**（`hosts: files dns`） |
| **`/etc/hosts`** | **ローカルの対応表**（`IPアドレス  名前  別名...`） |
| **`/etc/resolv.conf`** | **DNS サーバーの指定**（`nameserver`）と検索ドメイン（`search`） |

```console
$ grep ^hosts /etc/nsswitch.conf
hosts:          files dns
```

`hosts: files dns` は「**まず `files`（`/etc/hosts`）を引き、無ければ `dns`**」。既定では `/etc/hosts` が先。

```text
# /etc/hosts
127.0.0.1       localhost
192.0.2.99      web.example.com web
```

```text
# /etc/resolv.conf
search example.com
nameserver 192.0.2.53
nameserver 192.0.2.54
options timeout:1 attempts:2
```

| 指定 | 意味 |
| --- | --- |
| `nameserver アドレス` | 問い合わせる DNS サーバー（**最大3つ**、上から順に） |
| `search ドメイン...` | **ドット無しの名前**に補うドメイン（`web` → `web.example.com`） |
| `domain ドメイン` | 自分のドメイン（`search` が無いとき既定の検索に使う） |
| `options timeout:n attempts:n` | 応答待ち時間・再試行回数 |

> **引っかけ**：`/etc/resolv.conf` は **NetworkManager・systemd-resolved・DHCP クライアントが自動で書き換える**ことが多い。手で書いても再起動やネットワークの再接続で戻る。**変えたいなら NetworkManager のプロファイル（`ipv4.dns`）や Netplan の `nameservers` を直す**（節 10・11）。実機：NetworkManager の接続に `ipv4.dns 192.0.2.53` を入れると、そのとおり DNS として扱われた（`nmcli device show` に `IP4.DNS[1]: 192.0.2.53`）。
> **引っかけ**：systemd-resolved が動く環境では `/etc/resolv.conf` が **スタブ**（`127.0.0.53`）を指すシンボリックリンクになる（〔補足〕）。

### どのコマンドが `/etc/hosts` を見るか

**ここが最大の引っかけ**。名前解決を使うコマンドは2種類に分かれる。

| コマンド | `nsswitch.conf` と `/etc/hosts` | 動作 |
| --- | --- | --- |
| `ping` `ssh` `curl` `getent hosts` など**普通のプログラム** | **使う** | `/etc/hosts` → DNS の順（`nsswitch.conf` の設定どおり） |
| **`host` `dig`**（DNS の調査ツール） | **使わない** | **DNS サーバーにだけ**問い合わせる |

実機（`/etc/hosts` に `192.0.2.99 web.example.com web` を足したあと。DNS サーバーは `web.example.com` を `192.0.2.20` と答える設定）。

```console
$ getent hosts web.example.com
192.0.2.99      web.example.com web
$ ping -c1 -W1 web.example.com | head -1
PING web.example.com (192.0.2.99) 56(84) bytes of data.
$ host -t a web.example.com
web.example.com has address 192.0.2.20
$ dig +short web.example.com
192.0.2.20
```

`/etc/hosts` の `192.0.2.99` を返すのは `getent` と `ping`、DNS の `192.0.2.20` を返すのは `host` と `dig`。**同じ名前で答えが違う**とき、`/etc/hosts` の書き残しを疑う。

`nsswitch.conf` を `hosts: dns files` に変えると、**DNS が先**になって `getent hosts web.example.com` が `192.0.2.20` を返した（実機）。

`search` による補完：`/etc/resolv.conf` に `search example.com` があると、短い名前でも引ける。

```console
$ getent hosts web
192.0.2.20      web.example.com
```

> **引っかけ**：`nsswitch.conf` に **`hosts: files dns`** と書かれていても、**`/etc/hosts` に無い名前は DNS に回る**。逆に `/etc/hosts` に書いてある名前は **DNS に聞かない**。
> **引っかけ**：名前が引けないとき、`getent hosts 名前` の終了コードは **2**（見つからない）、`host` は **1**（`NXDOMAIN` は `not found: 3(NXDOMAIN)`）。DNS サーバーに届かないときは `getent` が **待たされたあと**終了コード 2 で終わる（`timeout` と `attempts` で長さが決まる）。

---

## 15. 名前解決の調査：`host`、`dig`、`getent`

| コマンド | 用途 | 出力 |
| --- | --- | --- |
| `host 名前` | 手軽な正引き・逆引き | 1行の読みやすい形 |
| `host -t mx example.com` | レコードの種類を指定 | |
| `dig 名前` | **詳細**（ヘッダ・各セクション・応答時間・問い合わせたサーバー） | 長い |
| `dig +short 名前` | **値だけ**を表示 | スクリプト向け |
| `dig @サーバー 名前 種類` | **特定の DNS サーバー**に問い合わせる | `/etc/resolv.conf` を使わない |
| `dig -x アドレス` | **逆引き**（アドレス → 名前） | |
| `getent hosts 名前` | **`nsswitch.conf` に従って**引く | `/etc/hosts` も含む |

```console
$ host -t a web.example.com
web.example.com has address 192.0.2.20
$ host 192.0.2.20
20.2.0.192.in-addr.arpa domain name pointer web.example.com.
$ host -t mx example.com
example.com mail is handled by 10 mail.example.com.
$ dig +short web.example.com
192.0.2.20
$ dig +short -x 192.0.2.20
web.example.com.
$ dig +short MX example.com
10 mail.example.com.
$ dig +short www.example.com            # CNAME は先に別名の先を答える
web.example.com.
$ dig @127.0.0.1 +noall +answer mail.example.com A
mail.example.com.	0	IN	A	192.0.2.25
```

`dig web.example.com` の主な部分（実機）。

```console
;; ->>HEADER<<- opcode: QUERY, status: NOERROR, id: 56312
;; flags: qr aa rd ra; QUERY: 1, ANSWER: 1, AUTHORITY: 0, ADDITIONAL: 1
;; QUESTION SECTION:
;web.example.com.		IN	A
;; ANSWER SECTION:
web.example.com.	0	IN	A	192.0.2.20
;; SERVER: 127.0.0.1#53(127.0.0.1) (UDP)
```

| 項目 | 意味 |
| --- | --- |
| `status: NOERROR` | 成功。`NXDOMAIN` は **その名前が存在しない** |
| `flags: qr aa rd ra` | `qr` 応答、`aa` 権威ある応答、`rd` 再帰を要求、`ra` 再帰が可能 |
| `ANSWER SECTION` | 答え（名前・TTL・クラス・種類・値） |
| `SERVER:` | **どの DNS サーバーが答えたか**（`/etc/resolv.conf` の `nameserver`） |

主なレコード：`A`（IPv4）、`AAAA`（IPv6）、`CNAME`（別名）、`MX`（メール配送先、**数字が小さいほど優先**）、`NS`（ネームサーバー）、`PTR`（逆引き）、`TXT`。

> **引っかけ**：**`dig @サーバー`** は `/etc/resolv.conf` を無視する。`resolv.conf` の DNS の故障を疑うときは、**`dig @別のDNS 名前`** で切り分ける。

---

## 16. 通信の確認：`ping`

`ping` は **ICMP Echo** で到達性と往復時間を調べる。

| オプション | 意味 |
| --- | --- |
| `-c 回数` | 回数で止める（付けないと **止まらない**） |
| `-W 秒` | 応答を待つ時間 |
| `-i 秒` | 送信間隔 |
| `-t TTL` | TTL を指定 |
| `-s バイト` | データのサイズ |
| `-4` / `-6` | IPv4 / IPv6 |

```console
$ ping -c2 198.51.100.20
--- 198.51.100.20 ping statistics ---
2 packets transmitted, 2 received, 0% packet loss, time 1021ms
rtt min/avg/max/mdev = 0.041/0.113/0.185/0.072 ms
```

エラーメッセージの読み方（すべて実機）。

| 表示 | 意味 | 疑う場所 |
| --- | --- | --- |
| `ping: connect: Network is unreachable` | **自分の経路表に宛先への経路が無い** | デフォルトルート |
| `From 192.0.2.1 icmp_seq=1 Destination Net Unreachable` | **途中のルーターが** 先へ進められない（その経路を持たない） | 相手側のルーター・経路 |
| `From 192.0.2.1 icmp_seq=1 Time to live exceeded` | TTL が途中で 0 になった（`-t 1` で意図的に起こした） | 経路が長い・ループ |
| エラーなしで `100% packet loss` | **応答が無い**。届かないか、相手が応答しない・フィルタされている | ゲートウェイの ARP（`ip neigh` の `INCOMPLETE`）、ファイアウォール |
| `Name or service not known` | **名前が引けない**（通信以前の問題） | DNS（節 14・15） |

> **引っかけ**：`100% packet loss` だけで「経路が無い」と決めない。**`ping` を遮断している機器**もある。`ping` が通らなくても `ssh` が通ることはある。逆に `ping` が通っても **目的のポートが閉じている**ことがある。

---

## 17. 経路の調査：`traceroute`、`tracepath`

宛先までに通る **ルーターを順に表示**する。TTL を 1、2、3 … と増やして送り、途中のルーターが返す「TTL 超過」から素性を知る。

```console
$ traceroute -n -w1 -m4 198.51.100.20
traceroute to 198.51.100.20 (198.51.100.20), 4 hops max, 60 byte packets
 1  192.0.2.1  0.153 ms  0.013 ms  0.013 ms
 2  198.51.100.20  0.024 ms  0.022 ms  0.019 ms
$ tracepath -n -m4 198.51.100.20
 1?: [LOCALHOST]                      pmtu 1500
 1:  192.0.2.1                                             0.023ms
 1:  192.0.2.1                                             0.010ms
 2:  198.51.100.20                                         0.052ms reached
     Resume: pmtu 1500 hops 2 back 2
```

| | `traceroute` | `tracepath` |
| --- | --- | --- |
| 既定のプローブ | **UDP**（遠い、使われなさそうなポート 33434 〜） | UDP |
| 他の方式 | `-I`（ICMP）、`-T`（TCP SYN） | － |
| **特徴** | 3回ずつ測定し、各ホップの往復時間を出す | **経路の MTU（`pmtu`）**を調べる。**root 不要** |
| `-n` | **名前解決しない**（速い） | 同様 |

`* * *` は「そのホップから応答が無い」（ファイアウォールで落とされているなど）。**途中で止まったホップの次が問題**とは限らない。

---

## 18. ソケットとポートの確認：`ss`、`nc`

### `ss`（socket statistics）

`netstat` の後継で、**待ち受け中のポートと接続**を見る。

| オプション | 意味 |
| --- | --- |
| `-t` / `-u` | TCP / UDP |
| `-l` | **待ち受け中**（LISTEN）だけ |
| `-a` | すべて |
| `-n` | **名前に直さない**（数字のまま。速い） |
| `-p` | **プロセス**を表示（自分のプロセス以外は root が必要） |
| `-s` | 統計 |
| `-4` / `-6` | IPv4 / IPv6 |

```console
# ss -tulnp
Netid State  Recv-Q Send-Q Local Address:Port Peer Address:PortProcess
udp   UNCONN 0      0          127.0.0.1:9100      0.0.0.0:*    users:(("nc",pid=3493,fd=3))
tcp   LISTEN 0      1          127.0.0.1:9000      0.0.0.0:*    users:(("nc",pid=3491,fd=3))
```

| 列 | 意味 |
| --- | --- |
| `State` | TCP の状態（`LISTEN` 待ち受け、`ESTAB` 接続中、`TIME-WAIT` など）。UDP は `UNCONN` |
| `Local Address:Port` | 自分の側。**`127.0.0.1:9000` は自分だけ**、**`0.0.0.0:22` は全アドレスで待ち受け** |
| `Peer Address:Port` | 相手の側（待ち受けは `0.0.0.0:*`） |

> **引っかけ**：`127.0.0.1:ポート` で待ち受けているサービスは **外から接続できない**（ループバック限定）。外から届かない原因の1つ（`ss -tln` で `Local Address` を見る）。

### `nc`（netcat）

TCP・UDP の **接続や待ち受けを手で行う万能ツール**。ポートが開いているかの確認に使う。

| 用途 | コマンド |
| --- | --- |
| ポートが開いているか調べる | `nc -zv ホスト ポート`（`-z` はデータを送らず接続だけ、`-v` で結果を表示） |
| 範囲を調べる | `nc -zv ホスト 8999-9001` |
| 待ち受ける | `nc -l -p ポート`（OpenBSD 版は `nc -l ポート`） |
| UDP | `nc -u ...` |
| データを送る | `echo hello \| nc ホスト ポート` |

```console
$ nc -zv 127.0.0.1 9000
Connection to 127.0.0.1 9000 port [tcp/*] succeeded!
$ nc -zv -w1 127.0.0.1 9001
nc: connect to 127.0.0.1 port 9001 (tcp) failed: Connection refused
$ echo $?
1
```

| 結果 | 意味 |
| --- | --- |
| `succeeded!` | **接続できた＝そのポートで待ち受けている** |
| `Connection refused` | **ホストには届いたが、そのポートで待ち受けていない**（サービスが止まっている） |
| 何も返らず時間切れ（`timed out`） | **途中で捨てられている**（ファイアウォールなど）。`refused` と区別する |

`nc` と `ncat` は別物（`nc` は OpenBSD 版や traditional 版、`ncat` は nmap 付属）。この環境の `nc` は OpenBSD 版（Debian）で、**オプションが版によって違う**（`-N`、`-p` など）。**接続できるか調べる用途は `nc -zv` が共通**。

> **引っかけ**：**`Connection refused`**（拒否された＝サーバーまで届いている）と **`timed out`**（届かない・捨てられている）で、原因の場所が違う。

---

## 19. 切り分けの順序（まとめ）

「つながらない」ときは **下の層から上の層へ**確認する。

| 順 | 確認 | コマンド | 失敗なら |
| ---: | --- | --- | --- |
| 1 | リンクが上がっているか | `ip link`（`state UP` `LOWER_UP`） | ケーブル・`ip link set up`・NetworkManager の接続 |
| 2 | アドレスが付いているか | `ip -br a` | 設定（DHCP・静的） |
| 3 | 自分のネットワークの機器に届くか | `ping` 同じセグメントの機器 | マスク・VLAN・`ip neigh` |
| 4 | **デフォルトゲートウェイ**に届くか | `ping ゲートウェイ`、`ip route` | デフォルトルート（節 9） |
| 5 | 外のアドレスに届くか | `ping 8.8.8.8` のような **IP アドレス** | ルーター・経路（`traceroute`） |
| 6 | **名前が引けるか** | `getent hosts 名前`、`dig 名前` | `/etc/resolv.conf`・DNS（節 14） |
| 7 | **ポートが開いているか** | `nc -zv ホスト ポート`、`ss -tln`（相手側） | サービスの停止・ファイアウォール |

**IP アドレスには届くが名前では届かない**なら DNS、**名前も引けるがポートに届かない**ならサービスかファイアウォール、という分け方。

---

## 20. ファイルの転送と取得

### `scp`：SSH 経由のコピー

```console
$ scp -P 2222 /tmp/up.txt user@127.0.0.1:/tmp/up2.txt
$ scp lab:/tmp/up2.txt /tmp/down.txt                       # ~/.ssh/config の Host lab を使う
$ scp -r -P 2222 /tmp/dd user@127.0.0.1:/tmp/dd2           # ディレクトリごと
```

`-r` を付けないとディレクトリは送れず、`scp: local "/tmp/site" is not a regular file` と出る（末尾に `/` を付けても、`-p` を付けても同じ）。

| 点 | 内容 |
| --- | --- |
| 書式 | `scp 転送元 転送先`。リモート側は **`ユーザー@ホスト:パス`** |
| **`-P`（大文字）** | **ポート番号**。**`ssh` は小文字 `-p`**。取り違えやすい |
| `-r` | ディレクトリを再帰的に |
| `-i 鍵` | 秘密鍵を指定 |
| `-p`（小文字） | 時刻と権限を保つ |
| 認証 | **SSH と同じ**（パスワードか鍵）。通信は暗号化される |

> **引っかけ**：`ssh -p 2222` と **`scp -P 2222`**。大文字・小文字が逆。
> **注意**：現在の OpenSSH（9.0 以降）の `scp` は内部で **SFTP プロトコル**を使う。古い方式が必要なときは `-O`（`scp(1)`）。この環境の OpenSSH は 10.0。

`sftp`（対話式）と `rsync -e ssh`（差分転送）も SSH 経由で使える。項目のコマンドは `scp`。

### `curl` と `wget`：Web からの取得

| | `curl` | `wget` |
| --- | --- | --- |
| 既定の動作 | **標準出力に出す** | **ファイルに保存する** |
| 保存 | `-o 名前`（名前を指定）、**`-O`**（URL のファイル名で保存） | 既定。`-O 名前` で名前を指定 |
| ヘッダだけ | **`-I`** | `--spider`（取得せず存在を確認） |
| リダイレクトに従う | **`-L`**（付けないと従わない） | 既定で従う |
| 静かに | `-s`（`-S` と併用でエラーは出す） | `-q` |
| 失敗を終了コードに | **`-f`**（HTTP 4xx/5xx で失敗扱い） | 既定（HTTP エラーは非0） |
| 途中から再開 | `-C -` | **`-c`** |
| 向いている用途 | API・ヘッダの確認・スクリプト | **単純なダウンロード・再帰取得** |

```console
$ curl -s http://127.0.0.1:8000/index.txt
sample file
$ curl -sI http://127.0.0.1:8000/index.txt | head -2
HTTP/1.0 200 OK
Server: SimpleHTTP/0.6 Python/3.13.5
$ curl -s -o saved.txt http://127.0.0.1:8000/index.txt        # 名前を指定して保存
$ curl -sO http://127.0.0.1:8000/big.txt                      # URL のファイル名で保存
$ curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8000/nope
404
$ curl -sf http://127.0.0.1:8000/nope; echo "rc=$?"
rc=22
$ curl -s http://127.0.0.1:8001/; echo "rc=$?"                # 待ち受けていないポート
rc=7
$ wget -q http://127.0.0.1:8000/index.txt -O wget.txt; echo "rc=$?"
rc=0
$ wget --spider -q http://127.0.0.1:8000/index.txt; echo "rc=$?"
rc=0
```

| `curl` の終了コード | 意味 |
| ---: | --- |
| 0 | 成功 |
| 7 | **接続できない**（`Connection refused` など） |
| 22 | `-f` を付けたとき **HTTP 400 以上** |

> **引っかけ**：**`curl` は既定で画面に出す**、**`wget` は既定でファイルに保存**。`curl URL > file` と `curl -o file URL`、`curl -O URL` の違い。
> **引っかけ**：`curl` は **HTTP エラー（404）でも終了コード 0**（`-f` を付けると 22）。スクリプトでは `-f`（と `-sS`）を付ける。
> **引っかけ**：`wget` は既定で、同名のファイルがあると上書きせず **`index.txt.1`** のような別名で保存する（実機で確認）。終了コードは、HTTP エラー（404）が **8**、接続できない（`Connection refused`）が **4**（実機）。

### `sha256sum` と `md5sum`：整合性の確認

ダウンロードしたファイルが **壊れていない・差し替えられていない**ことを、**ハッシュ値**で確かめる。

```console
$ printf 'hello\n' > h.txt
$ sha256sum h.txt
5891b5b522d5df086d0ff0b110fbd9d21bb4fc7163af34d08286a2e846f6be03  h.txt
$ md5sum h.txt
b1946ac92492d2347c6235b4d2611184  h.txt
$ sha256sum h.txt big.txt > SHA256SUMS                       # 配布側が作る一覧
$ sha256sum -c SHA256SUMS                                    # 利用者が検証
h.txt: OK
big.txt: OK
$ echo x >> h.txt; sha256sum -c SHA256SUMS
h.txt: FAILED
big.txt: OK
sha256sum: WARNING: 1 computed checksum did NOT match
$ echo $?
1
```

| 点 | 内容 |
| --- | --- |
| `sha256sum ファイル` | SHA-256 のハッシュ（**64桁**の16進数） |
| `md5sum ファイル` | MD5 のハッシュ（**32桁**） |
| **`-c 一覧`** | 一覧と **実際のファイルを突き合わせる**。`OK` / `FAILED`。**1つでも不一致なら終了コード 1** |
| 一覧の形式 | **`ハッシュ値`＋空白2つ＋`ファイル名`** |
| 強さ | **SHA-256 を使う**。MD5 は **衝突が作れる**ので、**改ざんの検出には使わない**（誤りの検出なら可） |

> **引っかけ**：**ハッシュが一致しても、一覧そのものが偽物なら意味がない**。ハッシュの値を **ダウンロード元とは別の安全な経路**（公式サイトの HTTPS、署名付き一覧）で取る。署名の検証は GnuPG（1.12.3）。
> **引っかけ**：一覧のファイル名は **作ったときのパス**。別のディレクトリから `-c` するとファイルが見つからず失敗する。

---

## 21. Debian 系と RPM 系の違い（この章）

| | Debian 系 | RPM 系（RHEL・AlmaLinux） |
| --- | --- | --- |
| 標準の設定の仕組み | サーバーは **ifupdown**（`/etc/network/interfaces`）が従来。デスクトップは NetworkManager。**Ubuntu は Netplan** | **NetworkManager**（`nmcli` `nmtui`、keyfile） |
| 設定の保存先 | `/etc/network/interfaces`、`/etc/netplan/*.yaml`、`/etc/NetworkManager/system-connections/` | **`/etc/NetworkManager/system-connections/`**。旧形式の `ifcfg-*`（`/etc/sysconfig/network-scripts/`）は AlmaLinux 10 に無い |
| `ifup` `ifdown` | `ifupdown` パッケージ（Debian） | 標準では使わない（NetworkManager の `nmcli connection up/down`） |
| `ip` `ss` | `iproute2` | `iproute` |
| `dig` `host` | `bind9-dnsutils` | `bind-utils` |
| `nc` | `netcat-openbsd`（`netcat-traditional` もある）、`ncat`（`nmap` 付属） | `nmap-ncat`（AlmaLinux 10 では `/usr/bin/nc` が alternatives 経由で `ncat` を指す） |
| `traceroute` | `traceroute`（`tracepath` は `iputils-tracepath`） | `traceroute`（`tracepath` は `iputils`） |
| 入れ方 | 最小インストールでは入らないものが多い。`apt install` で足す（1.05） | 同じ。`dnf install` で足す |

> **引っかけ**：「ネットワークの設定ファイル」を聞かれたら、**配布物と仕組みの組み合わせ**で答える。`/etc/network/interfaces` は **Debian の ifupdown**、`/etc/netplan/` は **Netplan**、`/etc/NetworkManager/` は **NetworkManager**。

---

## 22. 判断の型（まとめ）

| 状況 | まず疑う答え |
| --- | --- |
| `/24` のホスト数 | **254**（2の8乗 − 2） |
| `255.255.255.192` は | **`/26`**（64アドレス・62ホスト） |
| `172.32.0.1` はプライベートか | **いいえ**（プライベートは `172.16`〜`172.31`） |
| DNS のポート | **53**（UDP と TCP） |
| NTP のポート | **123/UDP** |
| 外に出られない・`Network is unreachable` | **デフォルトルート**が無い |
| `Nexthop has invalid gateway` | ゲートウェイが自分のサブネット外 |
| `ip` で付けたアドレスが再起動で消えた | 一時的。NetworkManager・Netplan・ifupdown に書く |
| `nmcli connection modify` したのに変わらない | `nmcli connection up` が要る |
| `host` と `ping` で答える IP が違う | `/etc/hosts` の記載。`host` `dig` は `/etc/hosts` を見ない |
| `/etc/resolv.conf` を直したのに戻る | NetworkManager などが書き換え。プロファイルを直す |
| 名前は引けるがつながらない | ポート・ファイアウォール。`nc -zv`、`ss -tln` |
| `Connection refused` と `timed out` | 前者は届いたが閉じている、後者は途中で捨てられている |
| どのポートで待ち受けているか | `ss -tulnp`（`-p` の全表示は root） |
| ディレクトリごと SSH で送る | `scp -r`（ポートは **`-P`**） |
| ダウンロードの改ざん確認 | `sha256sum -c`。MD5 は強度が足りない |
| `curl` で 404 を失敗扱いにしたい | `curl -f`（終了コード 22） |

---

## 〔補足〕LPIC-1（102-500）のみで問われる点、旧版にしかない点（カードにしない）

LinuC 11.0 の項目の一覧に無い、または名前だけ挙がる。LinuC 11.0 の学習ではカードにしない。

- **LPIC-1 109.1**：IPv4 と IPv6 の主な違い、IPv6 の基本、**`/etc/services`**、ポート `20` `21` `23` `110` `139` `143` `161` `162` `389` `465` `514` `636` `993` `995`（LinuC 11.0 の項目に挙がるのは 22・25・53・80・123・443）。
- **LPIC-1 109.2**：`hostnamectl`、`/etc/hostname`（1.01 で扱った）、**systemd-networkd** の存在。
- **LPIC-1 109.3**：**`ifconfig`・`netstat`・`route`（旧 net-tools）** の知識、`ping6`・`traceroute6`・`tracepath6`、`hostname`。LinuC 11.0 は `ip` と `ss` 側。
- **LPIC-1 109.4**：`getent`（本文は使ったが LinuC の項目名には無い）、**systemd-resolved** の存在（`/etc/resolv.conf` が `127.0.0.53` を指すスタブになる。`resolvectl` で確認）。
- 旧い教材にあるもの：`/etc/sysconfig/network-scripts/ifcfg-*`（RHEL 系の旧形式。この教材の AlmaLinux 10 では無かった）、`ifconfig`（`net-tools`）の読み方。
- LPIC-1 の目標の出典：https://wiki.lpi.org/wiki/LPIC-1_Objectives_V5.0（2026-12-11 取得、User-Agent は `linuc-study-notes/1.0`。項目名と用語だけを参照した）。

---

## 事実 → 根拠

| 事実 | 根拠 |
| --- | --- |
| プライベートアドレスの3つの範囲 | RFC 1918（https://www.rfc-editor.org/rfc/rfc1918.txt、2026-12-11 取得。`10.0.0.0 - 10.255.255.255`、`172.16.0.0 - 172.31.255.255`、`192.168.0.0 - 192.168.255.255`） |
| 文書用アドレス `192.0.2.0/24` `198.51.100.0/24` `203.0.113.0/24` | RFC 5737（同上の rfc-editor.org。TEST-NET-1/2/3） |
| リンクローカル `169.254/16` | RFC 3927（同上） |
| ループバック `127/8` は「ホストの外に現れてはならない」 | RFC 1122（同上。`Internal host loopback address.  Addresses of this form MUST NOT appear outside a host.`）。`127.0.0.1/8` は `ip a` の実出力 |
| ポートの範囲（システム 0〜1023 など） | RFC 6335（同上。System Ports 0 through 1023） |
| ポート 22・25・53（UDP/TCP）・80・123（UDP）・443（TCP/UDP） | `/etc/services` の実出力（Debian 13）。LinuC の範囲の記載（22/SSH 25/SMTP 53/DNS 80/HTTP 123/NTP 443/HTTPS） |
| ネットマスク・ホスト数・ブロードキャスト・サブネットの表 | Python の `ipaddress` モジュールの計算（`ip_interface(...).network`） |
| `ip` の出力、`ip addr add/del`、`ip link set up/down`、`ip route add/del/replace/get`、`ip -s link` | 実出力（Debian 13、iproute2 6.15.0、`unshare -n` の中の dummy インターフェース） |
| ゲートウェイがサブネット外だと `Nexthop has invalid gateway` | 実出力 |
| `down` → `up` でデフォルトルートが戻らない | 実出力 |
| デフォルトルートが無いと `Network is unreachable`（ping の終了コード 2） | 実出力（client・router・server の3つの名前空間） |
| ゲートウェイに機器がいないと `ip neigh` が `INCOMPLETE`、ping が 100% 損失 | 実出力（同上） |
| `Destination Net Unreachable`、`Time to live exceeded` | 実出力（ルーターの片側を `down`、`ping -t 1`） |
| `traceroute` のホップ表示、`tracepath` の `pmtu` | 実出力。`traceroute(8)`（既定は UDP、`-I` ICMP、`-T` TCP SYN）、`tracepath(8)` |
| インターフェース名の接頭辞（`en` `wl` `ww`） | `systemd.net-naming-scheme(7)` の表。`enp0s3` の読み方は同 man の `prefix[Pdomain]sslot` の記法に基づく説明（実機の `enp0s3` は確認していない） |
| `ifconfig` `netstat` `route` が標準では入っていない | 実出力（`command not found`、Debian 13 の最小構成） |
| NetworkManager の `nmcli` の出力、プロファイルの keyfile、`modify` の直後は未反映で `up` で反映 | 実出力（NetworkManager 1.52.1、`unshare -n` の中の dummy デバイス。keyfile は `/etc/NetworkManager/system-connections/lab.nmconnection`） |
| AlmaLinux 10 の NetworkManager の場所と、`/etc/sysconfig/network-scripts` が無いこと | 実出力（AlmaLinux 10.3 のコンテナに NetworkManager 1.58.0 を入れて `ls`）。「RHEL 系の標準が NetworkManager」であることは Red Hat の文書で確認していない（docs.redhat.com に接続できなかった） |
| `nmtui` は NetworkManager の TUI | `nmtui(1)` の NAME |
| Netplan の `generate`（systemd-networkd 用 `.network` の生成）、`get`、YAML の誤りの表示、権限の警告 | 実出力（netplan.io 1.1.2）。`apply` と `try` の動作は実行しておらず、本文は `netplan(8)` の説明による |
| ifupdown の `ifup` `ifdown` `ifup --no-act` `ifquery` | 実出力（ifupdown 0.8.44） |
| `iw` と `nmcli device wifi` | 無線デバイスの無い環境のため、出力は取れていない。`iw dev` が何も出さない・`nmcli radio` が `WIFI-HW missing` は実出力。コマンドの形は `iw(8)`・`nmcli(1)` |
| `host` `dig` は `/etc/hosts` を見ず、`getent` `ping` は見る。`nsswitch.conf` の順序で結果が変わる | 実出力（dnsmasq 2.91 をコンテナ内で DNS サーバーにして確認） |
| `search` による短い名前の補完 | 実出力 |
| `getent` の終了コード 2、`host` の NXDOMAIN と終了コード 1、DNS 不達で `dig` が `timed out` | 実出力 |
| `dig` の出力の読み方（`status` `flags` `ANSWER SECTION` `SERVER`） | 実出力（BIND dig 9.20.30）。`flags` の意味は一般的な説明で、`dig(1)` の本文では確認していない |
| `ss -tulnp` の見方、`nc -zv`、`Connection refused`、UDP の待ち受け、`ss` の `-p` | 実出力（OpenBSD netcat 1.229）。`timed out` の例は実行していない（本文は一般的な説明） |
| `nc`（OpenBSD 版）と `ncat`（nmap 付属）は別の実装でオプションが違う | `nc -h` と `ncat --version` の実出力（Debian 13 に両方入れた） |
| RPM 系のパッケージ名（`iproute`（`ip`）`bind-utils`（`dig`）`nmap-ncat`（`ncat`）`iputils`（`tracepath`）`traceroute` `curl` `wget`） | 実出力（AlmaLinux 10.3：`dnf provides` で各コマンドの所属パッケージを確認） |
| RPM 系で `nc` が `ncat`（`nmap-ncat`）を指すこと | 実出力（AlmaLinux 10.3、再確認 2026-12-11）：`/usr/bin/nc -> /etc/alternatives/nc`、`nmap-ncat-7.92-5.el10` が提供 |
| `scp` の `-P` と `ssh` の `-p`、`-r`、SFTP プロトコルを使う（`-O` で旧方式） | 実出力（`scp -P 2222`）。`scp(1)` |
| `curl` の `-s -o -O -I -f`、終了コード 7 と 22、`wget` の `-q -O --spider` | 実出力（curl・wget は Debian 13、サーバーは `python3 -m http.server`） |
| `wget` が同名のファイルで `.1` を付ける。`wget` の終了コードは 404 で 8、接続拒否で 4 | 実出力（Debian 13、再確認 2026-12-11。`python3 -m http.server` に対して 2 回取得すると `index.txt.1` ができた） |
| **再確認 2026-12-11**：`nameserver` は最大 3 つ（`MAXNS`）、`search` が複数あれば最後のものだけ使う | `resolv.conf(5)`（Debian 13 の man ページ。27〜29 行・57〜58 行） |
| **再確認**：`sha256sum` の出力は「ハッシュ + 空白 2 つ + ファイル名」（`-b` だと空白 + `*`）。壊れた一覧では `no properly formatted checksum lines found`（rc 1） | 実出力（Debian 13、`od -c` で確認） |
| **再確認**：`curl` は 404 でも終了コード 0、接続拒否で 7。`curl -I` は HTTP/1.0 200 OK を返す | 実出力（Debian 13） |
| **再確認**：`traceroute` の既定は UDP で、最初のプローブの宛先ポートは 33434。`scp -O` は旧 SCP プロトコル | `traceroute(8)`、`scp(1)`（Debian 13 の man ページ） |
| **再確認**：`ping -W` は応答を待つ秒数、`-w` は全体の期限。`ss -l` は待ち受けだけ、`-a` は両方 | `ping(8)`、`ss(8)`（Debian 13 の man ページ） |
| **再確認**：`nc -zv` は成功で `succeeded!`、閉じたポートで `Connection refused`（rc 1）。`/etc/services` に ftp 21・telnet 23・pop3 110・imap 143・submission 587 | 実出力（Debian 13、名前空間内の `nc`、`grep /etc/services`） |
| `sha256sum -c`、`md5sum` の出力と終了コード | 実出力 |
| **再確認 2026-12-11**：存在しないゲートウェイ（直結ネットワーク外）へ `ip route add default via 198.51.100.1` は `Error: Nexthop has invalid gateway.`（rc 2）、経路が無い宛先への `ping` は `Network is unreachable`（rc 2）、`ip route replace default via …` で既定経路を差し替え、`ip route del default` で消える、`ip addr flush dev` でアドレスが消える。`ifup eth9`（`/etc/network/interfaces` に無い）は `ifup: unknown interface eth9`。`ip route get 203.0.113.5` は使う経路と送信元アドレスを表示 | 実出力（Debian 13、`unshare -Urn` の名前空間内の dummy インターフェース） |
| **カード検証 2026-12-11**：`scp /tmp/site root@127.0.0.1:/tmp/dest/`（`-r` なし）→ `local "/tmp/site" is not a regular file`、`scp -r` ではツリーごと送れた。`dig -x 192.0.2.10 +short`（ループバックの dnsmasq）は `www.example.test.`、`dig 192.0.2.10 +short` と `dig PTR 192.0.2.10 +short` は空、`dig -p 127.0.0.1 …` は `Couldn't parse port number`。`nmcli connection start/enable/activate` は `argument '…' not understood`、`connection up` は受理（NetworkManager が動いていないので、その後は `Could not create NMClient object`）。`ip route add default dev 192.0.2.254` は `Cannot find device`、`route` は `command not found`（net-tools なし） | 実出力（Debian 13、AlmaLinux 10.3。ネットワーク名前空間のダミーインターフェース） |
| LPIC-1 102-500 の 109.1〜109.4 の用語 | https://wiki.lpi.org/wiki/LPIC-1_Objectives_V5.0（2026-12-11 取得、User-Agent は `linuc-study-notes/1.0`） |
