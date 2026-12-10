---
title: 1.02 システムの起動とプロセス管理（起動の流れ・systemd・ジョブとシグナル）
order: 2
field: 1.02 起動とプロセス管理
desc: UEFI/BIOS から systemd までの起動の流れ・ブートターゲットと systemctl・ユニットの start/stop/enable/mask・ジョブ制御（& bg fg jobs）・nohup と tmux・ps top pstree pgrep・kill pkill killall とシグナル
---

# 1.02 システムの起動とプロセス管理

101試験の主題1.02（重要度の小計 **7**）。項目は 1.02.1「ブートプロセスとsystemd」（重要度3）と 1.02.2「プロセスの生成、監視、終了」（4）。
重要度の大半は **`systemctl` の使い分け**と **プロセスを見る・止める・残すコマンド**に集まる。実機で最も使う操作なので、コマンドを手で打てる状態にしておく。

| 項目 | 内容 | 節 |
| --- | --- | --- |
| 1.02.1 | UEFI/BIOS からブート完了までの手順 | 1 |
| 1.02.1 | ブートターゲット（`multi-user.target` `graphical.target`）の変更（`systemctl get-default` `set-default` `isolate`） | 2・3 |
| 1.02.1 | サービスやユニットの状態確認（`systemctl status` `is-active` `is-enabled`） | 4 |
| 1.02.1 | 実行状態の制御（`systemctl start` `stop` `restart`） | 5 |
| 1.02.1 | 自動起動と無効化（`systemctl enable` `disable` `mask` `unmask`） | 6 |
| 1.02.2 | フォアグラウンドとバックグラウンド（`&` `bg` `fg` `jobs`） | 9 |
| 1.02.2 | セッション切断後も継続（`nohup` `tmux`） | 10 |
| 1.02.2 | プロセスの監視（`top` `ps` `pstree` `uptime`）と検索（`pgrep`） | 11・12 |
| 1.02.2 | シグナルの送信（`kill` `pkill` `killall`） | 13 |

---

## 1. 起動の流れ

電源を入れてからログインできるまでを順に並べると、次のようになる。

| 段階 | 担当 | やること |
| --- | --- | --- |
| 1 | **ファームウェア**（UEFI または BIOS） | ハードウェアの自己診断。設定された順序で起動装置を探す |
| 2 | **ブートローダー**（多くは GRUB） | ディスクから **カーネル**と **initramfs** を読み込み、起動オプションを渡す |
| 3 | **カーネル** | ハードウェアを初期化し、initramfs を一時的なルートとして展開する |
| 4 | **initramfs** | 本物のルートファイルシステムをマウントするのに必要なドライバを用意し、ルートを切り替える |
| 5 | **systemd**（PID 1） | 最初のプロセスとして起動し、`default.target` に必要なユニットを並列に起動する |
| 6 | **ログインの受付** | `getty`（コンソール）、`sshd`、ディスプレイマネージャなどが動く |

`systemd` は「システムの起動後、最初に動くプロセス（PID 1）」で、`/sbin/init` からもたどれる。実際に確認できる（コンテナ内、PID 1 が systemd）。

```console
$ pstree -p 1
systemd(1)-+-dbus-daemon(39)
           |-sshd(51)
           |-systemd-journal(17)
```

`bootup(7)` には「`default.target` は通常 `graphical.target` か `multi-user.target` の別名で、GUI を使うか、テキストコンソールだけかに応じて決まる」と書かれている。

---

## 2. ターゲット：起動後の «到達点»

systemd の管理対象は **ユニット**（unit）で、種類は拡張子で分かる。

| 種類 | 拡張子 | 役割 |
| --- | --- | --- |
| サービス | `.service` | デーモンやコマンド（`sshd.service`） |
| ターゲット | `.target` | ユニットの束＝ **到達点**（`multi-user.target`） |
| タイマー | `.timer` | 時刻や間隔で別ユニットを起動（1.10.2） |
| ソケット | `.socket` | 接続を受けてサービスを起動 |
| マウント | `.mount` | ファイルシステムのマウント |

**ターゲット**は、昔の「ランレベル」にあたる。LinuC で押さえるのは次の2つ。

| ターゲット | 意味 | 旧ランレベル（参考） |
| --- | --- | --- |
| `multi-user.target` | **ネットワークありのテキストモード**（CLI）。サーバーの標準 | 3 |
| `graphical.target` | **GUI**（ディスプレイマネージャが動く）。`multi-user` の内容を含む | 5 |

ユニットファイルは次の場所にある。**管理者が置くもの・上書きするものは `/etc/systemd/system/`**、パッケージが置くものは `/usr/lib/systemd/system/`。同名があれば `/etc` が優先される（`systemd.unit(5)`）。これは Debian 系も RPM 系も同じ。

---

## 3. 既定のターゲットを見る・変える（`get-default`、`set-default`、`isolate`）

| コマンド | 動作 | 効くタイミング |
| --- | --- | --- |
| `systemctl get-default` | **次回起動時**の既定ターゲットを表示 | － |
| `systemctl set-default ターゲット` | 既定ターゲットを変える（`default.target` のシンボリックリンクを張り替える） | **次回の起動から** |
| `systemctl isolate ターゲット` | そのターゲットと依存先を起動し、**他は止める** | **今すぐ** |

```console
# systemctl get-default
graphical.target
# systemctl set-default multi-user.target
Created symlink '/etc/systemd/system/default.target' → '/usr/lib/systemd/system/multi-user.target'.
# systemctl get-default
multi-user.target
# systemctl set-default graphical.target
Removed '/etc/systemd/system/default.target'.
Created symlink '/etc/systemd/system/default.target' → '/usr/lib/systemd/system/graphical.target'.
```

`set-default` が **`/etc/systemd/system/default.target` というシンボリックリンクを作り直している**のがメッセージから読める。Debian ではパッケージ既定が `graphical.target` なので、何も設定していない状態の `get-default` は `graphical.target` になる。AlmaLinux 10 のコンテナ（Minimal 相当）では `multi-user.target` だった。

> **引っかけ**：`set-default` は **今動いている状態を変えない**。すぐ GUI を止めたいなら `isolate multi-user.target`。`isolate` は `systemctl(1)` に「危険な操作。現在使っているグラフィカル環境や端末を含め、新しいターゲットに無いプロセスを直ちに止める」と書かれている。**`isolate` では次回起動の既定は変わらない**。

---

## 4. 状態を確かめる（`status`、`is-active`、`is-enabled`）

| コマンド | 答え | 終了コード | スクリプトでの使いどころ |
| --- | --- | --- | --- |
| `systemctl status UNIT` | 詳細（状態・PID・メモリ・直近のログ） | 動作中は 0、停止中は **3** | 人が読む |
| `systemctl is-active UNIT` | `active` `inactive` `failed` など1語 | 動作中は 0、それ以外は非0（停止は **3**） | `if systemctl is-active -q sshd` |
| `systemctl is-enabled UNIT` | `enabled` `disabled` `masked` `static` など | 有効なら 0、無効は **非0**（実測では 1） | 自動起動の確認 |

実機の出力（`hello.service` はこの検証用に作ったテスト用ユニット）。

```console
# systemctl status hello.service --no-pager
○ hello.service - Hello demo
     Loaded: loaded (/etc/systemd/system/hello.service; disabled; preset: enabled)
     Active: inactive (dead)
# echo $?
3
# systemctl start hello.service
# systemctl status hello.service --no-pager
● hello.service - Hello demo
     Loaded: loaded (/etc/systemd/system/hello.service; disabled; preset: enabled)
     Active: active (running) since Thu 2026-12-10 13:43:46 UTC; 15ms ago
   Main PID: 756 ((sleep))
      Tasks: 1 (limit: 307)
     Memory: 1.7M (peak: 1.7M)
     CGroup: /system.slice/hello.service
             └─756 "(sleep)"
# systemctl is-active hello.service
active
```

`status` の `Loaded:` 行の3つ目の語（`disabled`）が **`is-enabled` の答え**、`Active:` 行が **`is-active` の答え**。**「今動いているか」と「次の起動で自動起動するか」は別々の状態**で、`start` しただけでは `enable` されない。

`is-enabled` が返す語の意味。

| 出力 | 意味 | 終了コード |
| --- | --- | --- |
| `enabled` | 自動起動する（`.wants/` などのリンクがある） | 0 |
| `disabled` | 自動起動しない | 非0（実測 1） |
| `static` | 単独では有効化できない。他のユニットから呼ばれて動く（`[Install]` 節が無い） | 0 |
| `masked` | **起動できない**ように封じてある | 非0（実測 1） |
| `not-found` | そのユニットが無い | 非0（実測 4） |

```console
# systemctl is-enabled ssh.service
enabled
# systemctl is-enabled systemd-journald.service
static
# systemctl is-enabled nosuch.service
not-found
```

---

## 5. 動かす・止める（`start`、`stop`、`restart`）

| コマンド | 動作 | 使いどころ |
| --- | --- | --- |
| `systemctl start UNIT` | 起動する | 止まっているサービスを動かす |
| `systemctl stop UNIT` | 停止する | メンテナンスの前 |
| `systemctl restart UNIT` | 停止してから起動し直す | 設定変更を反映させる。**接続が一度切れる** |

これらは **今の状態だけ**を変える。再起動すると元に戻る。`reload`（設定の再読み込み、プロセスは落とさない）や `try-restart` もある。

---

## 6. 自動起動を決める（`enable`、`disable`、`mask`、`unmask`）

| コマンド | 動作 | メッセージ（実出力） |
| --- | --- | --- |
| `systemctl enable UNIT` | 次回起動から自動起動する。**すぐには起動しない** | `Created symlink '/etc/systemd/system/multi-user.target.wants/hello.service' → ...` |
| `systemctl disable UNIT` | 自動起動をやめる。**動作中のものは止まらない** | `Removed '/etc/systemd/system/multi-user.target.wants/hello.service'.` |
| `systemctl mask UNIT` | `/dev/null` へのリンクにして、**手動でも起動できなくする** | `Created symlink '/etc/systemd/system/ssh.service' → '/dev/null'.` |
| `systemctl unmask UNIT` | mask を解く | `Removed '/etc/systemd/system/ssh.service'.` |
| `enable --now` / `disable --now` | **有効化と同時に起動／無効化と同時に停止** | － |

`enable` が **`[Install]` 節の `WantedBy=` に従って、指定ターゲットの `.wants/` ディレクトリにシンボリックリンクを作るだけ**であることが、メッセージから分かる。

```console
# systemctl enable --now hello.service
Created symlink '/etc/systemd/system/multi-user.target.wants/hello.service' → '/etc/systemd/system/hello.service'.
# systemctl is-active hello
active
# systemctl disable --now hello.service
Removed '/etc/systemd/system/multi-user.target.wants/hello.service'.
# systemctl is-active hello
inactive
```

`mask` すると、手動での `start` も拒否される。

```console
# systemctl mask ssh.service
Created symlink '/etc/systemd/system/ssh.service' → '/dev/null'.
# systemctl start ssh.service
Failed to start ssh.service: Unit ssh.service is masked.
# systemctl is-enabled ssh.service
masked
# systemctl unmask ssh.service
Removed '/etc/systemd/system/ssh.service'.
```

> **引っかけ**：`disable` は `mask` より弱い。`disable` したサービスは、**他のサービスの依存関係や手動の `start` では動いてしまう**。「絶対に動かしたくない」なら `mask`。
>
> **引っかけ**：`mask` は `/etc/systemd/system/` に `/dev/null` へのリンクを作る操作なので、**同名のユニットファイルが `/etc/systemd/system/` に既にあると失敗する**（実機で `File '/etc/systemd/system/hello.service' already exists`）。パッケージが `/usr/lib/systemd/system/` に置いたユニットは問題なく mask できる。
>
> **引っかけ**：`enable` と `start` は別物。`enable` だけでは、**次の起動まで動かない**。`disable` だけでは、**今動いているものは止まらない**。

---

## 7. Debian 系と RPM 系の違い

起動と systemd の範囲では、2系統でほとんど違いが無い。

| 項目 | Debian 系 | RPM 系 |
| --- | --- | --- |
| `systemctl` の使い方 | 同じ | 同じ |
| ユニットの置き場所 | `/usr/lib/systemd/system/`（パッケージ）、`/etc/systemd/system/`（管理者） | 同じ |
| インストール直後の既定ターゲット | GUI を入れると `graphical.target`（パッケージの既定も `graphical`） | **Minimal Install やコンテナは `multi-user.target`**、`Server with GUI` は `graphical.target` |
| パッケージのインストール直後にサービスが動くか | **インストール時に起動・有効化する**パッケージが多い（Debian のパッケージ設定の流儀）。コンテナの公式イメージなどでは `policy-rc.d` が起動を抑止する（実機で `policy-rc.d denied execution of stop` と表示された） | **systemd のプリセット**（`systemctl preset`）に従う。RHEL 系の既定は「無効」が基本なので、**`systemctl enable --now` が要る**ことが多い |

最後の行は、Debian 系の `apt install nginx` 直後に nginx が動いている一方、RPM 系の `dnf install nginx` 直後は止まっていることが多い、という体感の違いに当たる。一般則であって例外はあるので、**サービスを入れたら `systemctl status` で状態を確認する**習慣をつけておく。

---

## 8. プロセスとは

動いているプログラムの実体を **プロセス**といい、**PID**（プロセスID）で識別する。親子関係があり、すべての祖先が PID 1（`systemd`）。子を作ることを fork と呼ぶ。

| 状態（`ps` の STAT 列の頭文字） | 意味 |
| --- | --- |
| `R` | 実行中、または実行待ち |
| `S` | 待機中（入力や時間を待っている）。大半はこれ |
| `D` | 割り込めない待機（ディスク I/O 待ちなど） |
| `T` | **停止中**（`Ctrl+Z` や `SIGSTOP`） |
| `Z` | ゾンビ（終了したが、親が終了状態を回収していない） |

STAT の2文字目以降にも意味がある（`s` セッションリーダー、`+` フォアグラウンドのプロセスグループ、`<` 優先度が高い、`N` 低い、など）。

---

## 9. ジョブ制御：`&`、`jobs`、`bg`、`fg`

**ジョブ**は「今のシェルが管理しているプロセス（グループ）」。シェルごとに番号（`%1` `%2`）が付く。

| 操作 | 動作 |
| --- | --- |
| `コマンド &` | **バックグラウンド**で起動（プロンプトがすぐ戻る） |
| `Ctrl+Z` | フォアグラウンドのジョブを **一時停止（SIGTSTP）** |
| `jobs`（`-l` で PID も） | ジョブ一覧と状態（Running / Stopped） |
| `bg %番号` | 停止中のジョブを **バックグラウンドで再開** |
| `fg %番号` | ジョブを **フォアグラウンドに戻す** |
| `kill %番号` | ジョブにシグナルを送る |

実際に端末（擬似端末）で動かした記録。

```console
$ sleep 300 &
[1] 997
$ sleep 301 &
[2] 998
$ jobs
[1]-  Running                 sleep 300 &
[2]+  Running                 sleep 301 &
$ kill -STOP %1
$ jobs
[1]+  Stopped                 sleep 300
[2]-  Running                 sleep 301 &
$ bg %1
[1]+ sleep 300 &
$ jobs -l
[1]-   997 Running                 sleep 300 &
[2]+   998 Running                 sleep 301 &
$ fg %2
sleep 301
^Z
[2]+  Stopped                 sleep 301
$ jobs
[1]-  Running                 sleep 300 &
[2]+  Stopped                 sleep 301
$ kill %1 %2
$ jobs
[1]-  Terminated              sleep 300
[2]+  Terminated              sleep 301
```

`jobs` の表示にある `+` と `-` は、**`+` が「カレントジョブ」（`%+`、番号なしの `fg` `bg` の対象）、`-` が「その1つ前」**。

> **引っかけ**：ジョブ番号（`[1]`、`%1`）は **そのシェルの中だけの番号**。別の端末で `fg %1` しても同じジョブにはならない。PID はシステム全体で一意。

---

## 10. ログアウトしても残す：`nohup` と `tmux`

端末を閉じたり SSH が切れたりすると、シェルは **SIGHUP**（ハングアップ）を子に送り、普通のプロセスは終了する。残したいときの方法は2つ。

| 方法 | 仕組み | 向いている場面 |
| --- | --- | --- |
| `nohup コマンド &` | **SIGHUP を無視**して起動する。標準出力が端末なら `nohup.out` に出力を追記する | 長い処理を1つ放っておく |
| `tmux` | 端末のセッションそのものをサーバー側に保持。切断しても中身が動き続け、**あとで再接続**できる | 対話的な作業、複数ウィンドウ |

`nohup` の実際の出力。**標準出力が端末のとき**だけ `nohup.out` ができる。

```console
$ nohup sleep 502 &
[1] 1055
nohup: ignoring input and appending output to 'nohup.out'
$ ls -l nohup.out
-rw------- 1 root root 0 Dec 10 13:46 nohup.out
```

出力を自分でリダイレクトしておけば `nohup.out` は作られず、メッセージも出ない（標準出力が端末でないので）。

```console
$ nohup sleep 501 > out.log 2>&1 &
```

`tmux` の基本操作。

| 操作 | コマンドまたはキー |
| --- | --- |
| 新しいセッション | `tmux new -s 名前`（`tmux` だけでも可） |
| **デタッチ**（離れる。中身は動き続ける） | **`Ctrl+b` を押してから `d`**（プレフィックスキーは既定で `Ctrl+b`） |
| セッション一覧 | `tmux ls` |
| **アタッチ**（戻る） | `tmux attach -t 名前`（`tmux a`） |
| セッションを終了 | `tmux kill-session -t 名前`、またはシェルで `exit` |

```console
$ tmux new-session -d -s work "sleep 600"
$ tmux ls
work: 1 windows (created Thu Dec 10 13:46:34 2026)
$ tmux kill-session -t work
$ tmux ls
no server running on /tmp/tmux-0/default
```

> **引っかけ**：`nohup` は **ジョブ制御の代わりではない**。`&` を付けなければフォアグラウンドで動く。また `nohup` したプロセスは、`SIGHUP` は無視するが **`SIGTERM` や `SIGKILL` では終了する**（実機で `kill -HUP` に耐え、`killall` で終了した）。

---

## 11. プロセスを見る：`ps`、`pstree`、`top`、`uptime`

### `ps`：スナップショット

`ps` の書式には、**UNIX 形式**（ハイフン付き `-ef`）と **BSD 形式**（ハイフンなし `aux`）の2系統があり、混ぜて書いてもほぼ同じ情報が出る。

| 形式 | 例 | 意味 |
| --- | --- | --- |
| UNIX | `ps -ef` | 全プロセスを、親PID（PPID）付きで表示 |
| BSD | `ps aux` | 全ユーザーの全プロセスを、CPU・メモリ使用率付きで表示 |
| 列の指定 | `ps -eo pid,ppid,stat,ni,comm` | 必要な列だけを選ぶ |
| ユーザー指定 | `ps -u ユーザー` | そのユーザーのプロセス |

```console
$ ps -ef | head -4
UID          PID    PPID  C STIME TTY          TIME CMD
root           1       0  2 13:42 ?        00:00:01 /sbin/init
root          16       1  0 13:42 ?        00:00:00 /usr/lib/systemd/systemd-journald
message+      42       1  0 13:42 ?        00:00:00 /usr/bin/dbus-daemon --system ...
$ ps -eo pid,ppid,stat,ni,comm | head -4
    PID    PPID STAT  NI COMMAND
      1       0 Ss     0 systemd
     17       1 Ss     0 systemd-journal
     39       1 Ss     0 dbus-daemon
```

`TTY` が `?` のものは、端末を持たない（デーモン）。

### `pstree`：親子関係

```console
$ pstree -p
systemd(1)-+-atd(46)
           |-dbus-daemon(42)
           |-sshd(609)
           |-systemd-journal(16)
           `-systemd-logind(43)
```

`-p` で PID を表示する。

### `top`：リアルタイム監視

`top` は一定間隔で更新し続ける。主な画面項目は、1行目（`uptime` と同じ）、`Tasks`（プロセス数の内訳）、`%Cpu(s)`、`MiB Mem` `MiB Swap`、そして一覧（`PID USER PR NI VIRT RES SHR S %CPU %MEM TIME+ COMMAND`）。**バッチモード**にするとスクリプトでも使える。

```console
$ top -b -n 1 | head -4
top - 13:46:34 up 3 days,  8:08,  1 user,  load average: 1.06, 1.27, 0.97
Tasks:  15 total,   1 running,  13 sleeping,   1 stopped,   0 zombie
%Cpu(s):  3.0 us,  1.8 sy,  0.0 ni, 94.1 id,  0.0 wa,  0.0 hi,  1.2 si,  0.0 st
MiB Mem :   7941.9 total,    169.9 free,   4781.4 used,   4123.9 buff/cache
```

| `top` の対話キー | 動作 |
| --- | --- |
| `q` | 終了 |
| `k` | PID を指定して **シグナルを送る** |
| `r` | PID を指定して **nice 値を変える**（renice） |
| `M` / `P` | メモリ順／CPU 順に並べ替え |
| `h` | ヘルプ |

### `uptime`：稼働時間と負荷

```console
$ uptime
 13:43:59 up 3 days,  8:05,  0 users,  load average: 1.73, 1.39, 0.94
```

| 項目 | 意味 |
| --- | --- |
| `13:43:59` | 現在時刻 |
| `up 3 days, 8:05` | 起動してからの経過時間 |
| `0 users` | ログイン中のユーザー数 |
| `load average: 1.73, 1.39, 0.94` | **直近 1分・5分・15分の平均負荷**（実行中・実行待ちに加えて、ディスク I/O などを待つ割り込めない待機（`D`）のプロセスも数えた数の平均。`uptime(1)`） |

> **引っかけ**：ロードアベレージの目安は、**CPU コア数と比べる**。4コアで 4.0 なら飽和の入り口、1コアで 4.0 なら4倍の待ち。数字だけで判断しない。

---

## 12. プロセスを探す：`pgrep`

`pgrep` は、**名前などの条件に合うプロセスの PID を出力する**。`ps | grep` と違い、`grep` 自身を拾わない。

| オプション | 意味 | 例 |
| --- | --- | --- |
| （なし） | 名前（プロセス名）に部分一致する PID | `pgrep sshd` |
| `-l` | PID とプロセス名 | `pgrep -l sleep` |
| `-a` | PID とコマンドライン全体 | `pgrep -a sleep` |
| `-x` | **名前が完全一致**するものだけ | `pgrep -x sleep` |
| `-f` | **コマンドライン全体**に対して照合 | `pgrep -f "sleep 800"` |
| `-u ユーザー` | そのユーザーのプロセスだけ | `pgrep -u root -l sleep` |
| `-c` | 一致した数を表示 | `pgrep -c sleep` |

```console
$ sleep 800 &
$ pgrep -u root -l sleep
1044 sleep
$ pgrep -f "sleep 800" -a
1044 sleep 800
$ pgrep -c sleep
2
```

> **引っかけ**：`pgrep -f` は **自分自身のコマンドライン（`bash -c 'pgrep -f ...'` など）にも一致しうる**。シェルを `-c` で起動して検索パターンを渡す場面では、パターンを含む親シェルを拾って、意図しない相手に `kill` を送ってしまうことがある（実機で検証中に実際に起きた）。

---

## 13. シグナルを送る：`kill`、`pkill`、`killall`

**シグナル**は、プロセスに送る «合図»。`kill` コマンドは名前に反して、**シグナルを送るコマンド**で、既定は SIGTERM（終了してくださいという依頼）。

| 番号 | 名前 | 意味 | 無視・捕捉できるか |
| --- | --- | --- | --- |
| 1 | `SIGHUP` | 端末の切断。デーモンには **設定の再読み込み**を促す用途も | できる |
| 2 | `SIGINT` | `Ctrl+C`。中断 | できる |
| 3 | `SIGQUIT` | `Ctrl+\`。終了（コアダンプ） | できる |
| 9 | `SIGKILL` | **強制終了**。プロセスは後始末できない | **できない** |
| 15 | `SIGTERM` | **終了の依頼**。`kill` の既定。後始末ができる | できる |
| 18 | `SIGCONT` | 停止中のプロセスを再開 | － |
| 19 | `SIGSTOP` | 停止（`Ctrl+Z` は SIGTSTP＝20、こちらは捕捉できない） | **できない** |

```console
$ kill -l 15 9 1 2 18 19 3
TERM
KILL
HUP
INT
CONT
STOP
QUIT
```

`kill -l 番号` で名前、`kill -l 名前` で番号がわかる。

| コマンド | 指定の仕方 | 例 |
| --- | --- | --- |
| `kill [-シグナル] PID...` | **PID** で指定 | `kill 1234`、`kill -9 1234`、`kill -KILL 1234` |
| `pkill [-シグナル] パターン` | **名前（パターン）** で指定。`-f` `-u` `-x` は `pgrep` と同じ | `pkill -x sleep`、`pkill -u user` |
| `killall [-シグナル] 名前` | **名前に完全一致**する全プロセス（`psmisc` パッケージ） | `killall sleep` |

シグナルを省略すると **SIGTERM（15）**。まず `kill PID`（15）で終了を依頼し、応じないときだけ `kill -9 PID` にする。

> **引っかけ**：`kill -9` は最後の手段。**後始末（一時ファイルの削除、ロックの解除、データの書き戻し）が行われない**ので、データが壊れうる。
>
> **引っかけ**：**停止中（`T`）のプロセスは SIGTERM に反応しない**（シグナルは保留される）。実機でも、`Ctrl+Z` で止めた `sleep` は `killall sleep` のあとも残った。`kill -CONT` で再開するか、`kill -9` で消す。
>
> **引っかけ**：`killall` は Linux では **名前が完全一致するプロセスをすべて**終わらせる（Solaris の `killall` は「全プロセスを終了」でまったく別物）。`pkill` は **部分一致（正規表現）**が既定で、`-x` を付けたときだけ完全一致。

---

## 14. 判断の型（まとめ）

| 状況 | まず疑う答え |
| --- | --- |
| 次回から GUI なしで起動したい | `systemctl set-default multi-user.target` |
| 今すぐ GUI を止めたい | `systemctl isolate multi-user.target`（既定は変わらない） |
| 起動もしたいし、次回も自動起動したい | `systemctl enable --now` |
| 絶対に動かしたくない | `systemctl mask` |
| サービスが動いているか1語で知りたい | `systemctl is-active` |
| 自動起動するか知りたい | `systemctl is-enabled` |
| ジョブを一時停止して後ろで再開 | `Ctrl+Z` → `bg` |
| SSH が切れても処理を続けたい | `nohup ... &` または `tmux` |
| プロセス名から PID だけ欲しい | `pgrep -x 名前` |
| 名前で全部止めたい | `killall 名前` / `pkill -x 名前` |
| `kill` で死なない | 停止中でないか確認 → `kill -9`（最後に） |

---

## 〔補足〕LPIC-1（101-500）のみで問われる点（カードにしない）

- **ブートローダー**：GRUB（`grub-install`、`grub-mkconfig`、`/boot/grub/grub.cfg`）、カーネルへのパラメータ渡し。LinuC の項目名には無い。
- **起動ログの確認**：`dmesg`、`journalctl -b`。
- **SysV init**：`/etc/inittab`、`/etc/init.d/`、`telinit`、`runlevel`、`wall`。
- **プロセスの優先度**：`nice`、`renice`（`top` の `r` キーも同じ操作）。LinuC は 1.02.2 に優先度の項目が無い。
- **`free`**（メモリ使用量）、**`watch`**（コマンドの定期実行）、**`screen`**（`tmux` と同種）。

---

## 事実 → 根拠

| 事実 | 根拠 |
| --- | --- |
| 起動時、systemd は `default.target` の依存先を起動する。`default.target` は通常 `graphical.target` か `multi-user.target` の別名 | `bootup(7)`（Debian 13） |
| `systemctl set-default` は `/etc/systemd/system/default.target` のシンボリックリンクを作る | 実出力（Debian 13、systemd 257）。`systemctl(1)` |
| Debian 13 の既定は `graphical.target`、AlmaLinux 10 のコンテナは `multi-user.target` | `ls -l /usr/lib/systemd/system/default.target`、`systemctl get-default` の実出力（Debian 13 / AlmaLinux 10.3） |
| `isolate` は新しいターゲットに無いプロセスを直ちに止める | `systemctl(1)` の `isolate` の項 |
| `status` は停止中 3、`is-active` は inactive で 3、`is-enabled` は disabled で 0 以外（実測 1）、`not-found` は 4 | 実出力の `echo $?`。`systemctl(1)` の `is-enabled` の表は disabled・masked を「> 0」とし、終了コードの表（LSB）は 3＝not active、4＝no such unit。 |
| `static` は `[Install]` 節が無く、単独では有効化できない | `systemctl(1)` の `is-enabled` の表（実出力 `systemd-journald.service`） |
| `enable` は `[Install]` に従ってシンボリックリンクを作る。起動はしない。`--now` で同時起動 | `systemctl(1)` の `enable` の項、実出力 |
| `mask` は `/dev/null` へのリンクを作り手動起動も禁止する。同名ファイルが `/etc/systemd/system/` にあると失敗する | `systemctl(1)` の `mask` の項。実出力（`Failed to mask unit: File ... already exists`） |
| `jobs` `bg` `fg` `&` `Ctrl+Z` の動作 | 擬似端末で取得した実出力（bash 5.2、Debian 13）。`bash(1)` の JOB CONTROL |
| ジョブ制御は制御端末が無いと使えない（`no job control`） | 擬似端末なしの実行でのエラー出力（実出力） |
| `nohup` は標準出力が端末のときだけ `nohup.out` を作る | `nohup(1)`、擬似端末での実出力 |
| `tmux` のプレフィックスは `C-b`、デタッチは `C-b d` | `tmux(1)` |
| `ps` の UNIX 形式と BSD 形式、`-eo` による列指定 | `ps(1)`、実出力 |
| `top` の `k` `r` キーと `-b -n 1` | `top(1)` |
| `uptime` のロードアベレージは直近 1・5・15分。数えるのは実行可能＋割り込めない待機（`D`）のプロセス | `uptime(1)`、実出力（再確認で追記。初稿は「実行中・実行待ち」だけだった） |
| `pgrep` の `-l -a -x -f -u -c` | `pgrep(1)`、実出力 |
| `kill` の既定は SIGTERM。SIGKILL と SIGSTOP は捕捉できない | `kill(1)`、`signal(7)`、`kill -l` の実出力 |
| 停止中のプロセスは SIGTERM に反応せず残った | 実出力（`killall sleep` のあと停止中の PID が残った）、`signal(7)` |
| `killall` は完全一致、`pkill` は既定で部分一致（`-x` で完全一致） | `killall(1)`（psmisc）、`pkill(1)` |
| 〔再確認 2026-12-11〕シグナル番号（`kill -l`：CONT=18、STOP=19、TSTP=20、TERM=15）、`is-active` / `status` が停止中で 3、`is-enabled` の表、`pgrep` の `-x -f -a -l -c`、`nohup` の `nohup.out`、`killall` の一致、`ps` の STAT、`jobs` の `+` `-`、停止中のプロセスは SIGTERM を保留して SIGCONT で終了する | Debian 13 の man ページ（systemctl uptime nohup killall pkill pgrep ps bash）と、使い捨てコンテナでの実行（`kill -STOP` → `kill -TERM` → `ps` は `T` のまま → `kill -CONT` で消えた）。誤りは `uptime` の説明（`D` 状態も数える）と、`is-enabled` の終了コードが man では「> 0」である点の2件 |
