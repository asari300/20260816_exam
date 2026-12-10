---
title: 1.11 重要なシステムサービス（システム時刻・タイムゾーン・chrony・rsyslog・journald・logrotate）
order: 11
field: 1.11 重要なシステムサービス
desc: date と timedatectl と hwclock・タイムゾーン（/usr/share/zoneinfo /etc/localtime /etc/timezone TZ tzselect）・chronyd と chronyc と chrony.conf・systemd-timesyncd・rsyslog（ファシリティ・優先度・アクション・リモート）・journalctl と journald.conf・logger と systemd-cat・logrotate
---

# 1.11 重要なシステムサービス

102試験の主題1.11（重要度の小計 **8**）。項目は 1.11.1「システム時刻の管理」（重要度3）と 1.11.2「システムのログ」（5）。
**システム時計とハードウェア時計とタイムゾーンの関係**、**chrony の設定と `chronyc` の読み方**、**rsyslog の「ファシリティ.優先度 アクション」の書式**、**`journalctl` の絞り込み**、**`logrotate` の指示語**が中心になる。

| 項目 | 内容 | 節 |
| --- | --- | --- |
| 1.11.1 | システムの日付と時刻の設定（`date` `timedatectl`） | 1・2 |
| 1.11.1 | ハードウェア時計（`hwclock`） | 3 |
| 1.11.1 | タイムゾーン（`/usr/share/zoneinfo/` `/etc/timezone` `/etc/localtime`、`TZ` `tzselect` `timedatectl`） | 4・5 |
| 1.11.1 | 時刻同期（`chronyd` `chronyc` `chrony.conf`、`systemd-timesyncd` `timedatectl` `/etc/systemd/timesyncd.conf`） | 6・7 |
| 1.11.2 | rsyslog の設定（`rsyslog.conf` `rsyslogd`）、ファシリティ・優先度・アクション | 9・10 |
| 1.11.2 | ログ出力を中央のサーバーへ送る／受ける | 11 |
| 1.11.2 | ジャーナルの問い合わせ・絞り込み・削除（`journalctl` `/etc/systemd/journald.conf` `/var/log/journal/`） | 12・13 |
| 1.11.2 | `logger` `systemd-cat` | 10・12 |
| 1.11.2 | ログのローテーション（`logrotate` `/etc/logrotate.conf` `/etc/logrotate.d/` `/var/log/`） | 14 |

実機の出力は **Debian 13 のコンテナ**（systemd が PID 1。`CAP_SYS_TIME` が無いため時刻は書き換えられない）で取り、RPM 系の既定値は **AlmaLinux 10.3 のコンテナ**で確かめた。**時計を書き換える操作（`date -s`、`timedatectl set-time`、`hwclock` の書き込み）は権限が無く実行できない**。その部分は man ページによる。

---

## 1. 2つの時計：システム時計とハードウェア時計

| | システム時計 | ハードウェア時計（RTC） |
| --- | --- | --- |
| 持ち主 | **カーネル** | **マザーボード**（電池で動く） |
| 動く間 | 実行中の時刻をカウント | 電源が切れても進む |
| 単位 | UTC を内部に持ち、表示のとき **タイムゾーン**を掛ける | **UTC か現地時間**かは設定による |
| 見る | `date`、`timedatectl` | `hwclock`、`timedatectl`（`RTC time`） |
| 流れ | 起動時に **RTC から読む**。NTP で補正。終了時に **RTC へ書き戻す**（`hwclock --systohc`、または `rtcsync`） | |

**ハードウェア時計は UTC で持つのが推奨**（Linux の標準）。Windows は現地時間を使うので、同じ機器で両方を動かすと時刻がずれる（`timedatectl set-local-rtc` と `RTC in local TZ` の項目）。

---

## 2. 時刻の表示と設定：`date`、`timedatectl`

```console
$ date
Thu Dec 10 17:43:36 UTC 2026
$ date -u
Thu Dec 10 17:43:36 UTC 2026
$ date '+%F %T %Z %z'
2026-12-10 17:43:36 UTC +0000
$ date +%s                              # UNIX 時間（1970-01-01 00:00 UTC からの秒数）
1796924616
$ date -d '2026-12-10 15:00 UTC' +%s
1796914800
$ date -d @1796900400 -u
Thu Dec 10 11:00:00 UTC 2026
$ date -d 'tomorrow' +%F
2026-12-11
$ date -d '2026-12-10 +90 days' +%F
2027-03-10
```

| オプション・書式 | 意味 |
| --- | --- |
| `date` | 現在時刻 |
| `-u` | UTC で表示 |
| `-d 文字列` | 指定した日時を表示（`now`、`tomorrow`、`2 weeks ago`、`@秒` など） |
| `-s 文字列` | **システム時計を設定**（root）。`date -s '2030-01-01 00:00:00'` |
| `+%F` `+%T` `+%Z` `+%z` | 日付（`2026-12-10`）、時刻、タイムゾーン略称、UTC からのずれ（`+0900`） |
| `+%s` | UNIX 時間 |
| `date MMDDhhmm[[CC]YY][.ss]` | 古い書式の設定（`date 121015042026`） |

```console
# date -s '2030-01-01 00:00:00'
date: cannot set date: Operation not permitted
Tue Jan  1 00:00:00 UTC 2030
```

権限が無い（コンテナに `CAP_SYS_TIME` が無い）と、**設定は失敗するが、メッセージの後に「設定しようとした時刻」が表示される**（実機）。**表示された時刻にはなっていない**。

### `timedatectl`

**systemd の時刻・タイムゾーンの設定コマンド**。`systemd-timedated` と通信する。

```console
$ timedatectl status
               Local time: Thu 2026-12-10 17:43:36 UTC
           Universal time: Thu 2026-12-10 17:43:36 UTC
                 RTC time: n/a
                Time zone: Etc/UTC (UTC, +0000)
System clock synchronized: yes
              NTP service: inactive
          RTC in local TZ: no
```

| 行 | 意味 |
| --- | --- |
| `Local time` / `Universal time` | 現地時間と UTC |
| `RTC time` | ハードウェア時計の時刻（コンテナでは `n/a`） |
| `Time zone` | 現在のタイムゾーン |
| `System clock synchronized` | **時刻が NTP などで同期しているか** |
| `NTP service` | **NTP の同期サービス（timesyncd など）が動いているか** |
| `RTC in local TZ` | **RTC が現地時間か**（`no` なら UTC） |

| サブコマンド | 内容 |
| --- | --- |
| `timedatectl`（`status`） | 状態の表示 |
| `timedatectl show` | 機械向けの表示（`Timezone=Asia/Tokyo` の形） |
| `set-time '2030-01-01 00:00:00'` | **時刻の設定**（RTC も更新） |
| `set-timezone Asia/Tokyo` | **タイムゾーンの設定** |
| `list-timezones` | 選べるタイムゾーン（実機で485個） |
| `set-ntp true` / `false` | NTP 同期の有効化／無効化（timesyncd を前提にする） |
| `set-local-rtc 0` / `1` | RTC を UTC／現地時間にする |
| `timesync-status` | systemd-timesyncd の状態 |

```console
# timedatectl set-time '2030-01-01 00:00:00'
Failed to set time: Access denied
```

> **引っかけ**：`timedatectl set-time` は **NTP が有効だと拒否される**（「NTP が時刻を管理している」）ことがある。手動で時刻を直す前に `set-ntp false`。
> **引っかけ**：**`date -s` はシステム時計だけ**。RTC は変わらない。再起動すると RTC の古い時刻に戻りうる。`timedatectl set-time` は **RTC も更新**する（`timedatectl(1)`）。

---

## 3. ハードウェア時計：`hwclock`

| オプション | 意味 |
| --- | --- |
| `hwclock`（`-r` `--show`） | **RTC を読んで表示**（常に現地時間で表示） |
| **`-w`**（`--systohc`） | **システム時計 → RTC** に書く |
| **`-s`**（`--hctosys`） | **RTC → システム時計** に書く |
| `-u`（`--utc`） / `-l`（`--localtime`） | RTC が UTC か現地時間かを指定 |
| `-a`（`--adjust`） | ドリフト（進み・遅れ）を補正 |

覚え方は **`w` = write to hardware**（`systohc`: system to hardware clock）、**`s` = set system**（`hctosys`: hardware clock to system）。`/etc/adjtime` に補正値と **RTC が UTC か現地時間か**が記録される。

このコンテナには `/dev/rtc*` が無く、**`hwclock` は実行できない**（`hwclock` は `util-linux-extra` に分かれている。Debian 13 の `command -v hwclock` は `/usr/sbin/hwclock`、`ls /dev/rtc*` は存在しない）。オプションは `hwclock(8)` による。

> **引っかけ**：**`-w` と `-s` の向きを取り違えない**。NTP でシステム時計を直した後に RTC へ反映するのは `hwclock -w`（`--systohc`）。

---

## 4. タイムゾーン

**タイムゾーン**は **UTC からの差と夏時間**の規則。データは `/usr/share/zoneinfo/`（tzdata パッケージ）にあり、**`/etc/localtime` がその1つを指す**。

```console
$ ls /usr/share/zoneinfo | head -12
Africa  America  Antarctica  Arctic  Asia  Atlantic  Australia  Etc  Europe  Factory  GMT  Indian
$ ls -l /etc/localtime
lrwxrwxrwx 1 root root 27 Nov 23 00:00 /etc/localtime -> /usr/share/zoneinfo/Etc/UTC
$ ls -l /usr/share/zoneinfo/Asia/Tokyo
-rw-r--r-- 1 root root 309 Oct 28 20:57 /usr/share/zoneinfo/Asia/Tokyo
```

| ファイル | 内容 |
| --- | --- |
| **`/usr/share/zoneinfo/`** | タイムゾーンのデータ（`地域/都市`の形：`Asia/Tokyo` `America/New_York` `Europe/London`） |
| **`/etc/localtime`** | **現在のタイムゾーン**。zoneinfo のファイルへの **シンボリックリンク**（またはコピー） |
| **`/etc/timezone`** | **Debian 系の古い慣習**：タイムゾーン名を書いたテキスト（`Asia/Tokyo`）。RPM 系には無い |

```console
# timedatectl set-timezone Asia/Tokyo
# date '+%F %T %Z'
2026-12-11 02:43:36 JST
# ls -l /etc/localtime
lrwxrwxrwx 1 root root 32 Dec 11 02:43 /etc/localtime -> ../usr/share/zoneinfo/Asia/Tokyo
# timedatectl show -p Timezone
Timezone=Asia/Tokyo
```

`timedatectl set-timezone` が **`/etc/localtime` のリンクを張り替えている**のが読み取れる。

> **引っかけ**：**Debian 13 のこのコンテナには `/etc/timezone` が無く**（`ls` で `No such file or directory`）、`timedatectl set-timezone` を実行しても **作られなかった**。`/etc/timezone` は **Debian の `dpkg-reconfigure tzdata` などが書く**古い慣習で、**systemd の `timedatectl` は `/etc/localtime` のリンクだけで決める**。教材によっては `/etc/timezone` が必須のように書いてあるが、**実体は `/etc/localtime`**。
> **引っかけ**：RPM 系は **`/etc/localtime`**（`/etc/timezone` は無い。AlmaLinux 10 の実機：`ls -l /etc/localtime` は `../usr/share/zoneinfo/UTC`、`/etc/timezone` は存在しない）。

---

## 5. `TZ` 変数と `tzselect`

**`TZ` 環境変数**で、**そのプロセスだけ**タイムゾーンを変えられる（システムの設定は変わらない）。

```console
$ for z in UTC Asia/Tokyo America/New_York Europe/London JST-9 EST5EDT; do printf '%s: ' $z; TZ=$z date '+%F %T %Z %z'; done
UTC: 2026-12-10 17:43:36 UTC +0000
Asia/Tokyo: 2026-12-11 02:43:36 JST +0900
America/New_York: 2026-12-10 12:43:36 EST -0500
Europe/London: 2026-12-10 17:43:36 GMT +0000
JST-9: 2026-12-11 02:43:36 JST +0900
EST5EDT: 2026-12-10 12:43:36 EST -0500
$ TZ=Nonexistent/Zone date '+%F %T %Z'
2026-12-10 17:43:36 Nonexistent
```

| 書き方 | 意味 |
| --- | --- |
| `TZ=Asia/Tokyo` | **zoneinfo の名前** |
| **`TZ=JST-9`** | **POSIX 形式**（名前 + UTC からの差）。**符号が直感と逆**：**`JST-9` は UTC より9時間進んでいる**（東経）。`EST5EDT` は UTC より5時間遅れ |
| 存在しない名前 | **エラーにならず UTC で動く**（略称だけがその文字列になる。実機：`Nonexistent`） |

> **引っかけ**：**`TZ` に存在しない名前を書いても `date` はエラーにならない**。**UTC のまま**で、略称だけが名前の先頭部分になる（実機：`TZ=Asia/Tokio date -d '2026-12-10 15:00 UTC' '+%F %T %Z'` は `2026-12-10 15:00:00 Asia`）。綴りを間違えても気づきにくいので、`TZ=Asia/Tokyo` のように `ls /usr/share/zoneinfo/Asia/` で確かめる。

> **引っかけ**：POSIX 形式の **符号は「UTC に足して現地時間にする値」ではなく、現地時間に足して UTC にする値**。`JST-9` が **+9時間**、`EST5` が **−5時間**。
> **引っかけ**：`TZ` の綴りを間違えても **エラーにならない**（UTC のまま動く）。スクリプトで気付きにくい。

**`tzselect`** は **対話式にタイムゾーンを選び、`TZ=...` の形を出力する**コマンド（地域 → 国 → 都市と質問される）。**設定そのものは変えない**。結果を使うには `~/.profile` に書くか `timedatectl set-timezone` を使う。

---

## 6. 時刻の同期：NTP と chrony

**NTP**（Network Time Protocol）は **ネットワーク経由で時刻を合わせる**プロトコル（**ポート 123/UDP**、1.09）。サーバーは階層構造で、**ストラタム**（stratum、層）の数字が小さいほど原子時計などの正確な時刻源に近い（`stratum 1` が最上位に近い）。公開サーバー群として **`pool.ntp.org`**（各ディストリビューションに専用名もある）。

Linux の NTP クライアントは主に2つ。

| | chrony | systemd-timesyncd |
| --- | --- | --- |
| 実体 | `chronyd`（デーモン）と **`chronyc`**（操作） | `systemd-timesyncd.service` |
| 機能 | **フル機能**（サーバーにもなれる、間欠接続に強い、細かい調整） | **簡易な SNTP クライアントだけ** |
| 設定 | **`chrony.conf`** | **`/etc/systemd/timesyncd.conf`** |
| 状態 | `chronyc sources` `tracking` | `timedatectl timesync-status` |
| RHEL 系 | **chrony が使われる**（AlmaLinux 10 の `chrony-4.8` と `/etc/chrony.conf` を確認。最小のコンテナには入っていなかった） | － |
| Debian 系 | `chrony` パッケージを入れる | `systemd-timesyncd` パッケージ（Debian 13 では独立したパッケージ） |

### chrony の設定ファイル

| | Debian 13 | AlmaLinux 10 |
| --- | --- | --- |
| 主設定 | **`/etc/chrony/chrony.conf`** | **`/etc/chrony.conf`** |
| 追加の断片 | `/etc/chrony/conf.d/`、`/etc/chrony/sources.d/` | （`confdir` で指定） |
| 既定の時刻源 | `pool 2.debian.pool.ntp.org iburst` | `pool 2.almalinux.pool.ntp.org iburst` |

```text
# AlmaLinux 10 の /etc/chrony.conf（コメントを除いたもの）
pool 2.almalinux.pool.ntp.org iburst
sourcedir /run/chrony-dhcp
driftfile /var/lib/chrony/drift
makestep 1.0 3
rtcsync
ntsdumpdir /var/lib/chrony
logdir /var/log/chrony
```

| 指示 | 意味 |
| --- | --- |
| **`server ホスト [iburst]`** | **1台の時刻源**を指定 |
| **`pool 名前 [iburst]`** | **複数のサーバーを持つ名前**（DNS が複数のアドレスを返す）。時刻源が複数同時に選ばれる |
| `iburst` | 起動直後に **短い間隔で4回問い合わせて素早く同期**する |
| **`makestep 1.0 3`** | **ずれが 1.0 秒を超えたら、最初の 3 回の更新に限り時刻を一気に進める（step）**。それ以外は **少しずつ（slew）** 近づける |
| **`rtcsync`** | カーネルが **11分ごとに RTC へ書き戻す**（`hwclock -w` の自動化） |
| `driftfile` | **時計の進み・遅れ（ドリフト）の記録**の保存先 |
| `allow` `bindaddress` | **自分が NTP サーバーになる**ときの許可・待ち受け |
| `local stratum 10` | 外部の時刻源が無くても **自分を時刻源にする**（孤立した LAN 向け） |

**step と slew の違い**：時刻を **一気に変える（step）** と、実行中のプログラムが **時間が飛んで混乱する**。通常は **周波数を少し変えて徐々に合わせる（slew）**。大きくずれた起動直後だけ step を許す、というのが `makestep`。

### `chronyc`

実機で、**chronyd を2つ起動して（片方が時刻源、もう片方がクライアント。どちらも `127.0.0.1` で、`-x`＝システム時計を触らない）** 出力を取った。

```console
$ chronyc sources -v
  .-- Source mode  '^' = server, '=' = peer, '#' = local clock.
 / .- Source state '*' = current best, '+' = combined, '-' = not combined,
| /             'x' = may be in error, '~' = too variable, '?' = unusable.
||                                                 .- xxxx [ yyyy ] +/- zzzz
||      Reachability register (octal) -.           |  xxxx = adjusted offset,
||      Log2(Polling interval) --.      |          |  yyyy = measured offset,
||                                \     |          |  zzzz = estimated error.
||                                 |    |           \
MS Name/IP address         Stratum Poll Reach LastRx Last sample
===============================================================================
^* localhost                     8   0   377     1   +730ns[+1098ns] +/- 5854ns
```

| 列 | 意味 |
| --- | --- |
| **`M`** | 時刻源の種類。**`^` サーバー**、`=` ピア、`#` ローカルの時計 |
| **`S`** | 状態。**`*` 現在の同期先**（最良）、`+` 併用中の候補、`-` 併用していない候補、`x` 誤りの可能性、`~` ばらつきが大きい、**`?` 使えない** |
| `Stratum` | その時刻源のストラタム |
| `Poll` | 問い合わせ間隔（2のべき乗の秒数） |
| **`Reach`** | **到達性（8進数）**：直近8回の応答の成否。**`377` が全部成功**、`0` は1度も応答なし |
| `LastRx` | 最後に応答を受けてからの秒数 |
| `Last sample` | **オフセット**（自分の時計と時刻源のずれ）と推定誤差 |

```console
$ chronyc tracking
Reference ID    : 7F000001 (localhost)
Stratum         : 9
Ref time (UTC)  : Thu Dec 10 17:44:00 2026
System time     : 0.000003940 seconds fast of NTP time
Last offset     : +0.000000368 seconds
RMS offset      : 0.000001174 seconds
Frequency       : 0.006 ppm slow
Leap status     : Normal
```

| コマンド | 内容 |
| --- | --- |
| `chronyc sources`（`-v`） | **時刻源の一覧と状態** |
| `chronyc sourcestats` | 時刻源ごとの統計（標本数・周波数の誤差・オフセット） |
| **`chronyc tracking`** | **自分の同期の状態**（参照元・ストラタム・システム時計のずれ） |
| `chronyc makestep` | **今すぐ時刻を step で合わせる** |
| `chronyc activity` | 時刻源の上がり下がりの数 |
| `chronyc -n` | **名前を引かない**（IP アドレスのまま） |

`Stratum : 9` は **時刻源（stratum 8）より1大きい**。**自分は時刻源の下の階層に入る**。`System time ... seconds fast of NTP time` が自分の時計のずれ。

> **引っかけ**：**`chronyc sources` の `Reach` が `0` のまま**なら、時刻源に届いていない（ファイアウォールで UDP 123 が塞がっている、名前が引けない）。**`S` 列が `?`** なら使えない。**同期していれば `*` が1つ付く**。
> **引っかけ**：`chronyc` は **別の chronyd に接続できる**（`-h ホスト -p ポート`）。実機では接続の取り違えを避けるため、2つのデーモンに別々のコマンドポートを使った。**サーバー側の `chronyc clients` は `501 Not authorised`**（ローカルソケット以外からは操作が制限される）。

### 古い `ntpd` と `ntpdate`

**〔補足〕** `ntpd` `ntpdate` `ntpq` と `/etc/ntp.conf` は **旧来の NTP 実装**で、LPIC-1 に載る。LinuC 11.0 の項目は chrony と systemd-timesyncd。

---

## 7. systemd-timesyncd

**軽量な NTP クライアント**。**`timedatectl set-ntp true`** で有効になる。設定は **`/etc/systemd/timesyncd.conf`**（または `timesyncd.conf.d/`）の `[Time]`。

```ini
[Time]
NTP=0.pool.ntp.org 1.pool.ntp.org
FallbackNTP=ntp.example.com
```

| 設定 | 意味 |
| --- | --- |
| `NTP=` | 使う時刻源（空白区切り） |
| `FallbackNTP=` | `NTP=` が空で、DHCP から得られないときの予備 |
| `RootDistanceMaxSec=` | 受け入れる時刻源の最大の距離 |
| `PollIntervalMinSec=` `PollIntervalMaxSec=` | 問い合わせ間隔 |

```console
$ timedatectl timesync-status       # 状態（NTP サーバー、ストラタム、オフセットなど）
```

Debian 13 のコンテナに `systemd-timesyncd` を入れると、`/etc/systemd/timesyncd.conf` は **`[Time]` の見出しだけ**の設定（すべて既定値）だった。**サービスは `ConditionVirtualization=!container` と `ConditionCapability=CAP_SYS_TIME` のため、コンテナでは起動しない**（実機：`systemctl cat systemd-timesyncd`）。**起動した状態の出力は取れていない**。

| | chrony | systemd-timesyncd |
| --- | --- | --- |
| 他の機器に時刻を配れるか | **配れる** | **配れない**（クライアントのみ） |
| 精度・柔軟さ | **高い** | 簡易（SNTP） |
| 同時に動かせるか | **どちらか一方**（競合を避けるため、`chrony` を入れると timesyncd は止まる） | |

---

## 8. 判断の型（時刻）

| 状況 | まず疑う答え |
| --- | --- |
| 今の時刻とタイムゾーンを見る | `timedatectl`、`date` |
| タイムゾーンを変える | `timedatectl set-timezone`（`/etc/localtime` のリンクを張り替える） |
| 1つのコマンドだけ別のタイムゾーンで | `TZ=Asia/Tokyo date` |
| `TZ=JST-9` は | **UTC+9**（符号が逆に見える） |
| システム時計 → RTC | `hwclock -w`（`--systohc`） |
| RTC → システム時計 | `hwclock -s`（`--hctosys`） |
| 同期できているか | `timedatectl`（`System clock synchronized`）、`chronyc tracking` |
| 時刻源の一覧と状態 | `chronyc sources`（`*` が同期先、`Reach 377`） |
| 大きなずれを今すぐ直す | `chronyc makestep` |
| 起動直後だけ step を許す | `makestep 1.0 3`（chrony.conf） |
| chrony の設定のパス | Debian は `/etc/chrony/chrony.conf`、RPM は `/etc/chrony.conf` |
| NTP のポート | 123/UDP |

---

## 9. ログの全体像：rsyslog と systemd-journald

| | rsyslog | systemd-journald |
| --- | --- | --- |
| 形式 | **テキストファイル**（`/var/log/syslog` など） | **バイナリ**（`journalctl` で読む） |
| 設定 | **`/etc/rsyslog.conf`**、`/etc/rsyslog.d/*.conf` | **`/etc/systemd/journald.conf`** |
| 保存先 | **`/var/log/`** | **`/var/log/journal/`**（永続）か **`/run/log/journal/`**（メモリ上） |
| 強み | **ファイルへの振り分け・遠隔の転送・受信** | **サービス単位・優先度・起動単位・時刻での絞り込み**、構造化されたフィールド |

**両方が同時に動き、互いにつながる**。Debian 13 では `/usr/lib/systemd/journald.conf.d/syslog.conf` に **`ForwardToSyslog=yes`** があり、**journald が受けたメッセージを rsyslog へ渡す**（実機）。`logger` で書いたメッセージが **ジャーナルにも `/var/log/syslog` にも**入る。

```console
$ logger -p user.notice -t demo 'hello from logger'
$ journalctl -t demo --no-pager | tail -1
Dec 10 17:50:04 host demo[7375]: hello from logger
$ grep -l 'hello from logger' /var/log/*
/var/log/syslog
/var/log/user.log
```

`user.notice` は Debian の `rsyslog.conf` の **`*.*;auth,authpriv.none -/var/log/syslog`** と **`user.* -/var/log/user.log`** の両方に合うので、2つのファイルに入った。

RPM 系（AlmaLinux 10）の `rsyslog.conf` は **`imjournal`**（**ジャーナルから rsyslog が読む**）を使い、**`imuxsock` は無効**（`SysSock.Use="off"`）。**つながり方が逆**（Debian は journald が rsyslog へ渡す、RPM 系は rsyslog がジャーナルを読む）。

---

## 10. rsyslog の設定：ファシリティ、優先度、アクション

### 書式：`セレクタ  アクション`

```text
# /etc/rsyslog.conf（Debian 13 の抜粋）
auth,authpriv.*			/var/log/auth.log
*.*;auth,authpriv.none		-/var/log/syslog
kern.*				-/var/log/kern.log
mail.*				-/var/log/mail.log
*.emerg				:omusrmsg:*
```

**セレクタ = `ファシリティ.優先度`**。**アクション = 書き込み先**。

### ファシリティ（メッセージの発生源の種類）

| 名前 | 番号 | 意味 |
| --- | ---: | --- |
| `kern` | 0 | カーネル |
| **`user`** | 1 | 一般のユーザープロセス（`logger` の既定） |
| `mail` | 2 | メール |
| `daemon` | 3 | システムデーモン |
| **`auth`**（`security`） | 4 | 認証（login・su） |
| `syslog` | 5 | syslog 自身 |
| `lpr` | 6 | 印刷 |
| `news` | 7 | ニュース |
| `uucp` | 8 | UUCP |
| **`cron`** | 9 | 定期実行（cron） |
| **`authpriv`** | 10 | **機微な認証情報**（`/var/log/auth.log` `/var/log/secure`） |
| `ftp` | 11 | FTP |
| **`local0`〜`local7`** | 16〜23 | **自由に使える**（独自のアプリケーション用） |

（番号は RFC 5424 の Table 1。**`auth` は 4 と 10 の2種類がある**が、`rsyslog.conf` の `auth` は **`authpriv` とは別のファシリティ**として書き分ける。）

### 優先度（重大度。数が小さいほど重大）

| 番号 | 名前 | 意味 |
| ---: | --- | --- |
| 0 | **`emerg`** | システムが使えない |
| 1 | `alert` | 直ちに対処が必要 |
| 2 | `crit` | 重大な状態 |
| 3 | **`err`** | エラー |
| 4 | **`warning`** | 警告 |
| 5 | **`notice`** | 通常だが注意が必要 |
| 6 | **`info`** | 情報 |
| 7 | **`debug`** | デバッグ |

（RFC 5424 の Table 2。`error` `warn` `panic` は古い別名で `err` `warning` `emerg`。）

**優先度の指定は「その優先度 **以上**（より重大なもの）」**。`mail.err` は `err` `crit` `alert` `emerg` が対象。

| セレクタ | 意味 |
| --- | --- |
| `mail.*` | `mail` のすべて |
| `*.err` | **すべてのファシリティの `err` 以上** |
| `*.*;auth,authpriv.none` | すべて **ただし `auth` と `authpriv` を除く**（`none` は「その優先度に該当なし」＝除外） |
| `kern.=crit` | `kern` の **ちょうど `crit` だけ**（`=`） |
| `local2.*;local2.!err` | `local2` のすべて **ただし `err` 以上を除く**（`!`） |
| `auth,authpriv.*` | **カンマで複数のファシリティ**をまとめる |
| `mail.info;mail.!err` | **`;` で条件を区切る**（後ろの条件が除外） |

実機（`/etc/rsyslog.d/50-demo.conf` を作り、`logger -p local0.debug` から `crit` までを送った）。

```text
local0.*              /var/log/demo-all.log
local0.err            /var/log/demo-err.log
local1.=warning       /var/log/demo-eq-warning.log
local2.*;local2.!err  /var/log/demo-l2-noerr.log
```

```console
# for p in debug info notice warning err crit; do logger -p local0.$p -t t0 "local0 $p"; done
# cat /var/log/demo-all.log      # local0 の6件すべて
t0: local0 debug / info / notice / warning / err / crit
# cat /var/log/demo-err.log      # err 以上だけ（err と crit）
t0: local0 err
t0: local0 crit
# for p in info warning err; do logger -p local1.$p -t t1 "local1 $p"; logger -p local2.$p -t t2 "local2 $p"; done
# cat /var/log/demo-eq-warning.log          # = は「ちょうど」
t1: local1 warning
# cat /var/log/demo-l2-noerr.log            # !err は err 以上を除く
t2: local2 info
t2: local2 warning
```

設定の文法の検査は **`rsyslogd -N1`**。反映は **`systemctl restart rsyslog`**。

### アクション

| アクション | 意味 |
| --- | --- |
| `/var/log/syslog` | **ファイルへ追記** |
| **`-/var/log/syslog`**（先頭の `-`） | **同期書き込みをしない**（性能のため。古い書式で、今の rsyslog では実質無視される） |
| `:omusrmsg:*` | **ログイン中の全ユーザーの端末**に出す（`*.emerg`） |
| **`@ホスト:ポート`** | **UDP で遠隔へ送る** |
| **`@@ホスト:ポート`** | **TCP で遠隔へ送る** |
| `~` | **捨てる** |

> **引っかけ**：**`@` が UDP、`@@` が TCP**（`@` が1つ多いと信頼性が高い、と覚える）。
> **引っかけ**：`mail.err` は **`err` だけではなく `err` より重大なもの全部**。ちょうど1つだけにするのは `=`。
> **引っかけ**：**`*.*;auth,authpriv.none`** の `none` は **「優先度が無し」ではなく「そのファシリティを除く」**という書き方。
> **引っかけ**：`rsyslog.conf` の `auth,authpriv.*` は **`/var/log/auth.log`（Debian）**、RPM 系は **`/var/log/secure`**。ファイル名が違う（AlmaLinux 10 の実機：`authpriv.* → /var/log/secure`、メインは `/var/log/messages`）。

### Debian 系と RPM 系のログファイル

| 内容 | Debian 13 | AlmaLinux 10 |
| --- | --- | --- |
| 全般 | `/var/log/syslog` | **`/var/log/messages`** |
| 認証 | `/var/log/auth.log` | **`/var/log/secure`** |
| cron | `/var/log/cron.log` | `/var/log/cron` |
| メール | `/var/log/mail.log` | `/var/log/maillog` |
| カーネル | `/var/log/kern.log` | （`messages` に入る） |

### `logger` でテストする

| オプション | 意味 |
| --- | --- |
| `logger メッセージ` | `user.notice` で送る |
| **`-p ファシリティ.優先度`** | 指定（`local0.err`） |
| **`-t タグ`** | **タグ**（プログラム名の欄に出る） |
| `-i` | PID を付ける |

---

## 11. ログを遠隔のサーバーへ送る・受ける

**クライアント（送る側）**：`rsyslog.conf` にアクションを書く。

```text
*.*   @@loghost.example.com:514          # TCP で全部を送る
local3.*   @loghost.example.com:514      # UDP で local3 だけ
```

**サーバー（受ける側）**：**受信のモジュールを読み込み、ポートを開く**。

```text
module(load="imtcp")
input(type="imtcp" port="514")
# 受けたものをホスト別のファイルに分けたい場合の例
template(name="PerHost" type="string" string="/var/log/remote/%HOSTNAME%.log")
```

| 項目 | 内容 |
| --- | --- |
| 受信モジュール | **`imudp`**（UDP）、**`imtcp`**（TCP） |
| ポート | **514**（UDP の標準。TCP も慣習で 514 が多い） |
| ファイアウォール | 受け側で **514/tcp または udp を許す**（1.12.2） |

実機では **同じホストの中で**、`local3.* @@127.0.0.1:10514`（送る）と `module(load="imtcp")` + `input(type="imtcp" port="10514" address="127.0.0.1" ruleset="remote")`（受ける）を設定し、ループバックだけで往復させた。`logger -p local3.info -t t3 "to-remote"` が受信側のファイルに入った。

```console
# ss -tlnp | grep 10514
LISTEN 0      25         127.0.0.1:10514      0.0.0.0:*    users:(("rsyslogd",pid=7388,fd=...
# cat /var/log/remote-in.log
2026-12-10T17:50:13+00:00 9f624c2ae431 t3: to-remote
```

> **引っかけ**：**UDP は届かなくても気付かない**（確認応答が無い）。**確実に送るなら `@@`（TCP）**。
> **引っかけ**：**受ける側でモジュールとポートを設定し、ファイアウォールも開ける**。3つのどれが欠けても届かない。切り分けは `ss -tlnp`（待ち受けているか）→ `nc -zv`（届くか）。
> **注意**：実機の実験は **ループバックの中だけ**で、**別のホストへの送信は試していない**。書式は `rsyslog` の設定の構文による。

---

## 12. systemd のジャーナル：`journalctl`

**systemd-journald** は **カーネルのメッセージ・サービスの標準出力と標準エラー・syslog 経由のメッセージ**などを **1か所**に集める。**`journalctl`** で読む。

| オプション | 意味 |
| --- | --- |
| `journalctl` | **全部**（古いものから）。ページャで開く |
| **`-u ユニット`** | **ユニット（サービス）**で絞る（`-u sshd`、`-u cron`） |
| **`-p 優先度`** | **その優先度以上**（`-p err`）。範囲は `-p warning..err` |
| **`-b`** | **今回の起動**（`-b -1` は前回） |
| **`-k`** | **カーネルのメッセージ**だけ（`dmesg` 相当） |
| **`--since` `--until`** | **期間**（`--since "5 minutes ago"`、`--since '2026-12-10 17:50:00'`） |
| `-n 件数` | **最後の n 件**（既定 10） |
| **`-f`** | **追いかけて表示**（`tail -f` 相当） |
| `-r` | **新しい順** |
| `-t タグ` | **`SYSLOG_IDENTIFIER`**（`logger -t` のタグ） |
| `-o 形式` | 出力形式（`short` `short-iso` `verbose` `json`） |
| `--no-pager` | ページャを使わない |
| `FIELD=値` | **フィールドで絞る**（`_SYSTEMD_UNIT=cron.service`、`_UID=1000`、`_PID=`、`_COMM=`） |
| `-F フィールド` | そのフィールドの **値の一覧** |
| `--list-boots` | 記録されている起動の一覧 |
| `--disk-usage` | **ジャーナルのディスク使用量** |

```console
$ journalctl -t mytag --no-pager
Dec 10 17:50:41 host mytag[7450]: cat message at warning
Dec 10 17:50:41 host mytag[7452]: error from systemd-cat
Dec 10 17:50:41 host mytag[7454]: logger message
$ journalctl -t mytag -p err --no-pager        # err 以上だけ
Dec 10 17:50:41 host mytag[7452]: error from systemd-cat
$ journalctl -t mytag -p warning..err --no-pager | tail -2
Dec 10 17:50:41 host mytag[7450]: cat message at warning
Dec 10 17:50:41 host mytag[7452]: error from systemd-cat
$ journalctl -t mytag -n1 -o short-iso --no-pager
2026-12-10T17:50:41+00:00 host mytag[7454]: logger message
$ journalctl --list-boots --no-pager
IDX BOOT ID                          FIRST ENTRY                 LAST ENTRY
  0 c676e296a0ce4043a725c11915af4ad5 Thu 2026-12-10 17:03:06 UTC Thu 2026-12-10 17:50:41 UTC
$ journalctl _SYSTEMD_UNIT=cron.service --no-pager -n1
Dec 10 17:37:01 host CRON[5818]: pam_unix(cron:session): session closed for user root
```

`-o verbose` では各メッセージが持つ **構造化フィールド**が見える（実機）。

```console
$ journalctl -t mytag -n1 -o verbose --no-pager | grep -E '^ +(PRIORITY|SYSLOG_FACILITY|SYSLOG_IDENTIFIER|MESSAGE|_COMM|_UID|_TRANSPORT)='
    PRIORITY=6
    _UID=0
    _TRANSPORT=syslog
    SYSLOG_FACILITY=1
    _COMM=logger
    SYSLOG_IDENTIFIER=mytag
    MESSAGE=logger message
```

### `systemd-cat` と `logger`

| コマンド | 内容 |
| --- | --- |
| `logger -p user.err -t tag メッセージ` | syslog 経由で送る（ジャーナルと rsyslog の両方に入る） |
| **`systemd-cat -t tag -p warning コマンド`** | **コマンドの標準出力をジャーナルへ**（`-p` は優先度の名前。**ファシリティは指定しない**） |

```console
$ echo 'cat message at warning' | systemd-cat -t mytag -p warning
$ systemd-cat -t mytag -p err echo 'error from systemd-cat'
```

### 絞り込みの型

| やりたいこと | コマンド |
| --- | --- |
| `sshd` の直近のログ | `journalctl -u sshd -n 50` |
| 今回の起動後のエラー以上 | `journalctl -b -p err` |
| 昨日から今まで | `journalctl --since yesterday` |
| ある時間帯 | `journalctl --since '2026-12-10 17:50:00' --until '2026-12-10 17:51:00'` |
| 追いかける | `journalctl -fu nginx` |
| カーネルの警告以上 | `journalctl -k -p warning` |

> **引っかけ**：**`journalctl -p err` は `err` だけではなく、`err` 以上（`crit` `alert` `emerg`）**。rsyslog と同じ考え方。
> **引っかけ**：`journalctl` は **権限が無いと自分のログしか見えない**。システム全体を見るには root、または `systemd-journal` か `adm` グループ。
> **引っかけ**：`journalctl -u` は **ユニットの名前**で、プロセス名やタグではない。タグ（プロセスの識別名）は **`-t`**。

---

## 13. ジャーナルの保存と削除：`journald.conf`、`/var/log/journal/`

| 設定（`[Journal]`） | 意味 |
| --- | --- |
| **`Storage=`** | **`volatile`**（メモリ上のみ：`/run/log/journal/`）、**`persistent`**（ディスク：`/var/log/journal/`）、**`auto`**（**`/var/log/journal/` が存在すれば永続、無ければ揮発**）、`none` |
| `SystemMaxUse=` | 永続ジャーナルが使う **ディスクの上限** |
| `RuntimeMaxUse=` | 揮発ジャーナルが使うメモリ上の上限 |
| `MaxRetentionSec=` | **保存する期間** |
| `Compress=` | 圧縮 |
| `ForwardToSyslog=` | syslog へ渡す |

**永続化するには**：`/var/log/journal/` を作る（`mkdir -p /var/log/journal`、`systemd-tmpfiles --create --prefix /var/log/journal`）か、`journald.conf` に **`Storage=persistent`** を書いて `systemctl restart systemd-journald`（`journald.conf(5)`：`auto` は **ディレクトリの有無が決める**）。

| | Debian 13 | AlmaLinux 10 |
| --- | --- | --- |
| `/var/log/journal/` | **ある**（実機：`/var/log/journal/<マシンID>/`） | **無い**（最小のコンテナで確認。**揮発ジャーナル**になる） |
| `/etc/systemd/journald.conf` | あり（`[Journal]` の見出しだけ） | **無い**。同じ内容の既定ファイルは `/usr/lib/systemd/journald.conf`（実機、再確認 2026-12-11） |

```console
# ls /var/log/journal
1d42f4c486924bd38c4c9ecd1ff34c2a            # マシンID（/etc/machine-id）のディレクトリ
# journalctl --disk-usage
Archived and active journals take up 40M in the file system.
```

### 古いログを消す

| コマンド | 意味 |
| --- | --- |
| **`journalctl --vacuum-time=2weeks`** | **2週間より古い**アーカイブを削除 |
| **`journalctl --vacuum-size=500M`** | 合計が **500M 以下**になるまで古い方から削除 |
| `journalctl --vacuum-files=5` | アーカイブのファイル数を5つまでに |
| `journalctl --rotate` | **今のファイルを閉じてアーカイブにする**（`--vacuum` の前に必要なことがある） |
| `journalctl --verify` | 整合性の検査 |
| **`journalctl --flush`** | 揮発（`/run`）のデータを **永続（`/var`）へ移す** |

```console
# journalctl --rotate
# journalctl --vacuum-time=1s
Deleted archived journal /var/log/journal/1d42f4.../user-1001@...journal (1.4M).
Vacuuming done, freed 8.4M of archived journals from /var/log/journal/1d42f4c486924bd38c4c9ecd1ff34c2a.
# journalctl --verify | tail -2
PASS: /var/log/journal/1d42f4c486924bd38c4c9ecd1ff34c2a/user-1003.journal
PASS: /var/log/journal/1d42f4c486924bd38c4c9ecd1ff34c2a/system.journal
```

> **引っかけ**：**`--vacuum-*` が消すのは「アーカイブ済み（閉じた）ファイル」だけ**。**今書き込み中のファイルは消えない**ので、`--rotate` してから使う。実機：`--vacuum-time=1s` で8.4Mが消えたが、`--disk-usage` は `40M` のまま（アクティブなファイルが残っているため）。
> **引っかけ**：`Storage=auto` で **`/var/log/journal` が無いと再起動でログが消える**。「前回の起動のログ」（`journalctl -b -1`）が空になる原因の定番。

### 救出用のシステムから読む

ディスクを別のシステムに接続して調べるときは、**ジャーナルのディレクトリやファイルを指定**する。

```console
# journalctl -D /var/log/journal/<マシンID> -t rescue -n1 --no-pager
Dec 10 17:51:03 host rescue[7557]: message for -D test
# journalctl --file /var/log/journal/<マシンID>/system.journal -t rescue -n1 --no-pager
Dec 10 17:51:03 host rescue[7557]: message for -D test
# journalctl --root=/mnt/rescue -u sshd          # 別のルートの /var/log/journal を読む
```

| オプション | 意味 |
| --- | --- |
| **`-D ディレクトリ`**（`--directory`） | **ジャーナルのディレクトリ**を指定 |
| **`--file ファイル`** | **ジャーナルのファイル**を指定 |
| `--root=ディレクトリ` | **別のルートファイルシステム**の下のジャーナルを探す（`--root=/` は現在のシステム。実機で確認。別のルートの例は未実行） |

---

## 14. ログのローテーション：`logrotate`

ログは増え続けるので、**一定の周期やサイズで古いファイルを退避・圧縮・削除**する。**`logrotate`** がそれを行い、**毎日1回** cron またはタイマーから呼ばれる。

| 場所 | 内容 |
| --- | --- |
| **`/etc/logrotate.conf`** | **全体の既定**（`weekly` `rotate 4` `create`）と `include /etc/logrotate.d` |
| **`/etc/logrotate.d/`** | **サービスごとの設定**（パッケージが置く。`rsyslog` `apt` `dpkg` など） |
| `/var/lib/logrotate/status`（Debian）、`/var/lib/logrotate/logrotate.status`（RPM） | **前回いつ回したか**の記録 |
| **`/var/log/`** | 対象のログ |

実行のきっかけ（実機）：**Debian 13 は `logrotate.timer`（`OnCalendar=daily`、`systemctl is-enabled` が `enabled`）**で、`/etc/cron.daily/logrotate` も残っている。**AlmaLinux 10 の `logrotate` パッケージは `logrotate.timer` と `logrotate.service` を持ち**（`/etc/cron.daily` には何も置かれない）、状態ファイルは Debian・RPM とも `/var/lib/logrotate/logrotate.status`（実機、再確認 2026-12-11）。

```text
# /etc/logrotate.d/rsyslog（Debian 13）
/var/log/syslog
/var/log/mail.log
/var/log/kern.log
/var/log/auth.log
/var/log/user.log
/var/log/cron.log
{
	rotate 4
	weekly
	missingok
	notifempty
	compress
	delaycompress
	sharedscripts
	postrotate
		/usr/lib/rsyslog/rsyslog-rotate
	endscript
}
```

### 主な指示語（`logrotate(8)`）

| 指示語 | 意味 |
| --- | --- |
| **`daily` `weekly` `monthly`** | **周期** |
| **`size 1k`** | **サイズが超えたら**回す（周期と併用できない） |
| **`rotate 4`** | **世代を4つ**残す（古いものから削除） |
| **`compress`** | 古いログを **gzip で圧縮** |
| **`delaycompress`** | **圧縮を次の回まで遅らせる**（直前の世代は未圧縮） |
| **`missingok`** | **ファイルが無くてもエラーにしない** |
| **`notifempty`** | **空なら回さない** |
| **`create 0640 root root`** | 回した後に **新しいログを作る**（権限と所有者を指定） |
| **`copytruncate`** | **元のファイルをコピーして中身を空にする**（作り直さない。**書き込み中のプロセスが再オープンしなくてよい**が、**コピーの間のメッセージが失われうる**） |
| **`postrotate` … `endscript`** | **回した後に実行するコマンド**（サービスにログの再オープンを促す） |
| `sharedscripts` | 複数のログに対して **スクリプトを1回だけ**実行 |
| `dateext` | 世代の番号でなく **日付**を付ける |
| `maxage 日数` | その日数より古い世代を削除 |

実機（`size 1k` `rotate 3` `compress` `delaycompress`、1500バイトを足しては `logrotate` を実行）。

```console
after round 1:
app.log app.log.1
after round 2:
app.log app.log.1 app.log.2.gz
after round 3:
app.log app.log.1 app.log.2.gz app.log.3.gz
after round 4:
app.log app.log.1 app.log.2.gz app.log.3.gz            # rotate 3 なので増えない
```

- 世代は **新しい順に `.1` `.2` `.3`**。`delaycompress` により **`.1` は未圧縮**、**`.2` 以降が `.gz`**。
- **`rotate 3`** なので **4つ目の世代は削除される**（`.4` は無い）。
- **`-d`（デバッグ）** は **実行せずに何をするかだけ表示**（`logrotate: in debug mode does nothing`）。**`-f`** は **周期やサイズの条件を無視して強制的に回す**。**`-v`** は詳細表示。**`-s ファイル`** は状態ファイルの指定。

```console
# logrotate -d -s /tmp/lr/state lr.conf | head -3
warning: logrotate in debug mode does nothing except printing debug messages!  Consider using verbose mode (-v) instead if this is not what you want.
# logrotate -v -s /tmp/lr/state lr.conf 2>&1 | grep 'size threshold'
  log does not need rotating (log size is below the 'size' threshold)
```

```console
# rm logs/app.log; logrotate -s state lr.conf; echo $?          # missingok あり
0
# sed -i '/missingok/d' lr.conf; logrotate -s state lr.conf; echo $?
error: stat of /tmp/lr/logs/app.log failed: No such file or directory
1
```

> **引っかけ**：**`create` は「回した後に空の新しいファイルを作る」**。作らないと、**書き込むプロセスは古い（名前が変わった）ファイルに書き続ける**。**`copytruncate`** はその代わりの方法。
> **引っかけ**：**`dateext` と同じ日に複数回 `-f` で回すと** `already exists, skipping rotation`（実機）。同名の世代ができるため。
> **引っかけ**：**`rotate N` の N は「残す世代の数」**。`rotate 0` は **世代を残さずに削除**。
> **引っかけ**：`logrotate` は **常駐しない**。**cron か timer から呼ばれて回す**。設定を直しても **次の実行まで反映されない**（確認は `logrotate -d`、すぐ回すなら `-f`）。

---

## 15. 判断の型（ログ）

| 状況 | まず疑う答え |
| --- | --- |
| 認証のログを見たい | Debian は `/var/log/auth.log`、RPM は `/var/log/secure`（`authpriv`） |
| ユニット（サービス）のログ | `journalctl -u 名前` |
| エラー以上だけ | `journalctl -p err`、`rsyslog` の `*.err` |
| ちょうどその優先度だけ | rsyslog の `=`（`kern.=crit`） |
| 全部のファシリティ ただし認証を除く | `*.*;auth,authpriv.none` |
| 遠隔へ送る・UDP と TCP | `@` と `@@` |
| 遠隔のログを受ける | `imudp` `imtcp` とポート 514、ファイアウォール |
| ジャーナルが再起動で消える | `/var/log/journal` が無い（`Storage=auto`）。作るか `Storage=persistent` |
| ジャーナルが大きい | `journalctl --disk-usage`、`--vacuum-time` `--vacuum-size`、`SystemMaxUse=` |
| 別のディスクのジャーナルを読む | `journalctl -D ディレクトリ` / `--file` / `--root` |
| 自分のスクリプトからログへ | `logger -t タグ -p 優先度`、`systemd-cat` |
| ログが増え続ける | `logrotate`（`/etc/logrotate.d/`）。`rotate` `compress` `size` |
| 回した後に新しいファイルが無い | `create` を付ける。書き込み元の再オープンは `postrotate` |
| 設定を試したい | `logrotate -d`（何もしない）、`-f`（強制） |

---

## 〔補足〕LPIC-1（102-500）のみで問われる点、旧版にしかない点（カードにしない）

- **LPIC-1 108.1**：**`ntpd` `ntpdate` `ntpq`、`/etc/ntp.conf`**、`pool.ntp.org` の知識（LinuC 11.0 の項目は chrony と systemd-timesyncd）。
- **LPIC-1 108.2**：**syslog と syslog-ng の存在**、ジャーナルの救出（`-D` など。LinuC 11.0 の項目に明示は無いが本文で扱った）。
- **LPIC-1 108.3（MTA）と 108.4（印刷）**：`~/.forward` `newaliases` `mail` `mailq` `postfix` `sendmail` `exim`、CUPS（`/etc/cups/` `lpr` `lprm` `lpq`）。**LinuC 11.0 の範囲には無い**。
- **LPIC-1 107.3**（LinuC では 1.10.3）：`tzselect`、`TZ`、`timedatectl` はここでも挙がる。
- 出典：https://wiki.lpi.org/wiki/LPIC-1_Objectives_V5.0（2026-12-11 取得、User-Agent は `linuc-study-notes/1.0`。項目名と用語だけを参照）。

---

## 事実 → 根拠

| 事実 | 根拠 |
| --- | --- |
| `date` の書式・`-d` `-u` `+%s`、`date -s` が権限不足で失敗しメッセージの後に時刻が表示される | 実出力（Debian 13）。`date(1)`（`-s` `-d` `-u` の説明） |
| `timedatectl status` の各行、`set-timezone` が `/etc/localtime` のリンクを張り替える、`list-timezones` が485行 | 実出力。`timedatectl(1)` |
| `timedatectl set-time` は権限不足で `Access denied` | 実出力。NTP 有効時に拒否されること、RTC も更新することは `timedatectl(1)` による（NTP 有効時の拒否は未確認） |
| `hwclock` の `-r` `-w` `-s` `-u` `-l` `-a` の意味 | `hwclock(8)`（util-linux-extra）。**実行はできていない**（`/dev/rtc*` が無い） |
| `/etc/timezone` が Debian 13 のコンテナに無く、`timedatectl set-timezone` でも作られない | 実出力（`ls`、`cat`）。AlmaLinux 10 にも無い（実出力） |
| `/etc/localtime` は zoneinfo へのシンボリックリンク | 実出力（Debian 13 は `Etc/UTC`、AlmaLinux 10 は `UTC`） |
| `TZ` の POSIX 形式 `JST-9` が UTC+9、存在しない名前は UTC のまま | 実出力 |
| `tzselect` は質問に答えると `TZ='...'` を出力する | 実出力（Debian 13。回答を自動入力して実行。設定は変えない）。対話の流れ（地域→国→都市）は `tzselect(8)` による |
| chrony の出力（`sources -v` `tracking` `sourcestats` `activity`）、`Reach 377`、`Stratum` が時刻源より1大きい | 実出力（chrony 4.6.1。同じコンテナ内で `chronyd -x` を2つ起動し、片方が `local stratum 8` のサーバー、片方がクライアント）。`chronyc clients` が `501 Not authorised` は実出力 |
| Debian と AlmaLinux の chrony 設定のパスと既定の `pool` | 実出力（Debian 13 の `/etc/chrony/chrony.conf`、AlmaLinux 10.3 の `/etc/chrony.conf`。chrony 4.8） |
| `makestep 1.0 3`、`rtcsync`、`iburst`、`driftfile` の意味 | `chrony.conf(5)`。**`makestep` と `rtcsync` が実際に時計を動かすことは確認していない**（コンテナに権限が無い） |
| systemd-timesyncd の設定ファイルと `[Time]`、`NTP=` `FallbackNTP=` | 実出力（Debian 13 に `systemd-timesyncd` を入れた）。`timesyncd.conf(5)`。**コンテナでは起動条件を満たさず動かせなかった**（`systemctl cat` の `ConditionVirtualization=!container`） |
| chrony と systemd-timesyncd は同時に動かさない | 一般的な説明。確認していない（カードに使わない） |
| ファシリティの番号 0〜23、優先度の番号 0〜7 | RFC 5424 の Table 1・2（https://www.rfc-editor.org/rfc/rfc5424.txt、2026-12-11 取得） |
| ファシリティ名の一覧と別名（`security` `error` `warn` `panic`） | `logger(1)`（FACILITIES AND LEVELS） |
| rsyslog のセレクタ（`.*` `.err` `.=` `.!` `.none` `;` `,`）の動作 | 実出力（rsyslog 8.2504 をコンテナで動かし、`local0`〜`local2` に `logger` で送って確認）。**`local1.!=warning` という書き方は期待したファイルを作らなかった**ため本文に載せていない |
| `@` が UDP、`@@` が TCP、`imtcp` で受信 | 実出力（ループバックで `@@127.0.0.1:10514` と `imtcp` の往復）。UDP（`@`、`imudp`）は実行していない（`rsyslog` の書式による） |
| `-` を付けると同期書き込みをしない | `rsyslog.conf` の man（Debian 13）：「既定ではファイルは書くたびには同期されない。同期を有効にした場合に、特定のファイルだけ無効にするにはパスの前に `-` を付ける」。本文の「今は実質無視」は、既定で同期しないという意味 |
| `:omusrmsg:*` | Debian 13 の `rsyslog.conf` の実出力。動作は未確認 |
| Debian 13 の `ForwardToSyslog=yes` と、`logger` が journald と `/var/log/syslog` 両方に入る | 実出力（`/usr/lib/systemd/journald.conf.d/syslog.conf`、`grep -l`） |
| AlmaLinux 10 の rsyslog が `imjournal` を使い `imuxsock` は無効 | 実出力（`/etc/rsyslog.conf`、rsyslog 8.2604） |
| ログファイル名の違い（`syslog` / `messages`、`auth.log` / `secure`、`cron.log` / `cron`、`mail.log` / `maillog`） | 実出力（両方の `rsyslog.conf`） |
| `journalctl` の `-u` `-p` `-t` `-b` `-n` `-o` `--since` `--until` `--list-boots` `--disk-usage` `FIELD=値` `-F` | 実出力（systemd 257）。`-k` は実行したがコンテナでは出力が空（`-- No entries --`）。`-f` は実行していない |
| `--vacuum-time` `--rotate` `--verify` の出力、アクティブなファイルは消えない | 実出力 |
| `-D` `--file` `--root=/` でジャーナルを読む | 実出力（同一システム内のディレクトリ・ファイルを指定）。別のルートを `--root` で読む使い方は未実行（`journalctl(1)`） |
| `Storage=` の `auto` は `/var/log/journal` の有無で決まる | `journald.conf(5)`（Storage=）。Debian 13 は実際に `/var/log/journal` が存在し永続になっていた（実出力） |
| AlmaLinux 10 のコンテナに `/var/log/journal` も `journald.conf` も無い | 実出力（最小のコンテナ。実際の AlmaLinux 10 の機器で永続かどうかは**未確認**） |
| `logrotate` の `rotate` `compress` `delaycompress` `missingok` `notifempty` `create` `postrotate` `size` と、世代の番号付け・`-d` `-f` `-v` | 実出力（logrotate 3.22.0） |
| `copytruncate` の長所短所 | `logrotate(8)` の記述。実行は未確認 |
| `dateext` で同日に2回回すと `already exists, skipping rotation` | 実出力 |
| Debian 13 で `logrotate.timer` が `enabled`（`OnCalendar=daily`）、`/etc/cron.daily/logrotate` もある | 実出力 |
| RPM 系で `logrotate` が cron.daily から動く | 一般的な説明。**確認していない**（AlmaLinux 10 のコンテナで `/etc/cron.daily/logrotate` の有無は見ていない） |
| AlmaLinux 10 の `/etc/logrotate.conf`（`weekly` `rotate 4` `create` `dateext` `include /etc/logrotate.d`）と `/etc/logrotate.d/` の内容 | 実出力（logrotate 3.22.0） |
| logrotate の状態ファイルの場所（Debian `/var/lib/logrotate/status`、RPM `/var/lib/logrotate/logrotate.status`） | Debian は `logrotate(8)` の man ページ（再確認 2026-12-11、`/var/lib/logrotate/status`）。RPM 側は下の AlmaLinux の確認行 |
| **再確認 2026-12-11**：`chrony.conf(5)`（chrony 4.6.1 の deb）：`makestep threshold limit` は「更新が `limit` 回までの間だけ、ずれが `threshold` を超えたら step」、`rtcsync` は「Linux ではカーネルが 11 分ごとにシステム時計を RTC へ書く」。`journalctl(1)`：`-n` の既定は 10、`-k` は `-b` を含意して `_TRANSPORT=kernel`、`-t` は `SYSLOG_IDENTIFIER`。`systemd-cat(1)`：`-p` に `emerg`〜`debug` か 0〜7。`logger(1)`：`-p` は `facility.level`、`-t` はタグ。`hwclock(8)`：`--hctosys` は RTC から時計、`--systohc` は時計から RTC。`logrotate(8)`：`-d` は何も変更せず状態ファイルも更新しない、`-f` は強制 | man ページ（Debian 13、chrony は deb を展開して読んだ） |
| **再確認 2026-12-11**：rsyslog の `local1.=warning` は warning ちょうどだけ、`local2.err` は err 以上（err と crit）が書かれ、info は書かれない。Debian の `/etc/rsyslog.conf` は `*.*;auth,authpriv.none -/var/log/syslog` と `auth,authpriv.* /var/log/auth.log`。`journalctl -p err` は err 以上（err と crit）、`-p warning..err` は範囲指定。`journalctl -u` はユニット名、`-t` は識別子で別物。`journalctl --vacuum-size=1M` は現在使用中のものを消さず、アーカイブ済みだけが対象（`freed 0B`）。`logrotate`（`size 1k` `rotate 3` `compress` `delaycompress`）を 4 回回すと `app.log.1`・`.2.gz`・`.3.gz` までで、4 回目に古いものが消える。`create` を付けないと元のログファイルは作り直されない（付けると空のファイルが残る）。cron の `%` は改行の意味になり、`date +%T` は `date +` に切れる（`\%` で防ぐ）。`chronyd -x -U` と自前の設定で `chronyc sources` が `^? 192.0.2.1`（到達不可、Reach 0） | 実出力（Debian 13） |
| LPIC-1 102-500 の 108.1〜108.4 の用語 | https://wiki.lpi.org/wiki/LPIC-1_Objectives_V5.0（2026-12-11 取得、User-Agent は `linuc-study-notes/1.0`） |
