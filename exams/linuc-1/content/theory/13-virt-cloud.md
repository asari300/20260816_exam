---
title: 1.13 仮想化とクラウド環境の基礎
order: 13
field: 1.13 仮想化とクラウド環境の基礎
desc: 物理マシン・仮想マシン・コンテナの違い・ホスト型とハイパーバイザー型・KVM VirtualBox Xen・systemd-detect-virt と lscpu・docker container run と docker container ls・パブリッククラウドの制約（揮発性ストレージ・メンテナンス・再起動・リージョン）・管理コンソールの認証と MFA・ワンタイムパスワード
---

# 1.13 仮想化とクラウド環境の基礎

102試験の主題1.13（重要度の小計 **5**）。項目は 1.13.1「仮想マシンとコンテナの基礎」（重要度2）と 1.13.2「クラウド環境の基礎」（3）。**コマンドの暗記は少なく、概念の区別が中心**になる。**「仮想マシンはゲスト OS ごと動かし、コンテナはホストのカーネルを共有する」**、**ホスト型とハイパーバイザー型の違い**、**`systemd-detect-virt` と `lscpu` で何が分かるか**、**`docker container run` と `docker container ls` の使い方**、**クラウドで揮発するもの・止まりうるもの・選ぶものと認証の考え方**を押さえる。

| 項目 | 内容 | 節 |
| --- | --- | --- |
| 1.13.1 | 物理マシン・仮想マシン・コンテナのアーキテクチャの違い | 1・2・4 |
| 1.13.1 | ホスト型・ハイパーバイザー型、`KVM` `VirtualBox` `Xen` | 3 |
| 1.13.1 | 実行環境の識別（`systemd-detect-virt` `lscpu`） | 5 |
| 1.13.1 | Docker の基本（`docker container run` `docker container ls`） | 6 |
| 1.13.2 | パブリッククラウドの制約（揮発性ストレージ、メンテナンス、再起動）、リージョン | 7 |
| 1.13.2 | 管理コンソールへのアクセス、多段階・多要素認証（MFA）、ワンタイムパスワード | 9 |

実機の出力は **Debian 13 のコンテナ**（podman で動かし、systemd が PID 1）と **podman 5.7.0**（Docker 互換のコマンド）で取った。**この環境には Docker 本体が無く、`docker` コマンドそのものは実行していない**。`docker container run` `docker container ls` の **書式とオプションは Docker の公式ドキュメント**（https://docs.docker.com/reference/cli/docker/container/run/ と `.../ls/`、2026-12-11 取得、User-Agent は `linuc-study-notes/1.0`）で確かめ、**出力の見え方は podman の実出力**で示す（列の見出しは同じ系統だが、完全に同一とは限らない）。クラウドの節は一般的な概念の説明で、**特定の事業者の仕様には立ち入らず、実機の確認も無い**。

---

## 1. 3つの動かし方の違い

| | 物理マシン | 仮想マシン（VM） | コンテナ |
| --- | --- | --- | --- |
| 仕組み | ハードウェアの上に **OS が直接**動く | **ハイパーバイザー**が仮想ハードウェアを作り、その上に **ゲスト OS ごと**動かす | **ホスト OS のカーネルを共有**し、プロセスを **隔離**して動かす |
| OS（カーネル） | 1つ | **VM ごとに別のカーネル** | **ホストと同じカーネル**（1つ） |
| 起動 | 遅い（ハードウェアの初期化から） | 遅め（OS の起動が要る） | **速い**（プロセスを起動するだけ） |
| 大きさ | | **大きい**（OS 全体のディスクイメージ） | **小さい**（アプリと必要なファイルだけ） |
| 隔離の強さ | 完全 | **強い**（ハードウェアレベルで分離） | **弱め**（カーネルが共通） |
| 別の OS | － | **動かせる**（Windows も） | **ホストと同じカーネルの OS だけ**（Linux 上では Linux） |
| 例 | | KVM、VirtualBox、Xen | Docker、Podman、LXC |

**核心の違い**：**VM は OS ごと**（カーネルが複数）、**コンテナはカーネルを共有**（カーネルが1つ）。

### コンテナはカーネルを共有する（実機）

コンテナの中で `uname -r` を打つと、**ホストと同じカーネルのバージョン**が出る（実機：ホストも、AlmaLinux 10 のコンテナも `6.18.58.1-microsoft-standard-WSL2`）。

```console
$ uname -r                          # ホスト
6.18.58.1-microsoft-standard-WSL2
$ podman container run --rm almalinux:10 uname -r
6.18.58.1-microsoft-standard-WSL2
$ podman container run --rm almalinux:10 sh -c 'cat /etc/os-release | head -2'
NAME="AlmaLinux"
VERSION="10.3 (Mauve Lion)"
```

**ユーザー空間（ディストリビューション）は別物（AlmaLinux）でも、カーネルはホストのもの**。コンテナの中の **`/proc/self/ns/`** には、**隔離のための名前空間**（`ipc` `mnt` `net` `pid` `user` `uts` `time`）が並ぶ（実機）。

| 隔離の仕組み | 意味 |
| --- | --- |
| **名前空間**（namespace） | **プロセスから「見えるもの」を分ける**（プロセス一覧 `pid`、ネットワーク `net`、ファイルシステム `mnt`、ホスト名 `uts`、ユーザー `user` など） |
| **cgroup**（control groups） | **使える資源（CPU・メモリ）を制限**する（実機：`podman run --memory=512m` が使った） |

> **引っかけ**：**コンテナは「軽い仮想マシン」ではない**。**別のカーネルを持たず、ホストのカーネルの機能で分離した「隔離されたプロセス」**。Linux 上のコンテナで **Windows のプログラムは動かない**。
> **引っかけ**：**コンテナの中の `uname -r` はホストのカーネル**。コンテナ内の `apt` や `dnf` でカーネルは更新できない（ホスト側のもの）。

---

## 2. 仮想化の構造：ホスト OS とゲスト OS

| 用語 | 意味 |
| --- | --- |
| **ホスト（ホスト OS）** | **仮想マシンやコンテナを動かす側**（物理マシンの OS） |
| **ゲスト（ゲスト OS）** | **仮想マシンの中で動く OS** |
| **ハイパーバイザー**（VMM） | **仮想マシンを作り、ハードウェアを分け与える**ソフトウェア |
| **仮想マシンイメージ** | VM のディスクの中身（ファイル） |
| **コンテナイメージ** | **コンテナの元になる読み取り専用の雛形**（アプリとライブラリ） |
| **コンテナ** | **イメージから起動した、隔離されたプロセス** |
| **コンテナランタイム／エンジン** | **コンテナを動かす・管理するソフト**（Docker、Podman など） |

---

## 3. 仮想マシンの2つの型と代表的な製品

| | **ホスト型** | **ハイパーバイザー型**（ベアメタル型） |
| --- | --- | --- |
| 構造 | **通常の OS（ホスト OS）の上に仮想化ソフトをアプリとして**入れ、その上にゲスト OS | **ハードウェアの上に直接ハイパーバイザー**を動かし、その上にゲスト OS |
| ホスト OS | **要る**（Windows・Linux・macOS など） | **要らない**（ハイパーバイザー自体が OS の役） |
| 性能 | ホスト OS を経由するので **劣りやすい** | **ホスト OS が無い分、効率が良い** |
| 用途 | **個人の PC、開発・検証** | **サーバーの本番、データセンター、クラウド** |
| 代表 | **Oracle VirtualBox**、VMware Workstation | **Xen**、**KVM**、VMware ESXi、Hyper-V |

```text
ホスト型                          ハイパーバイザー型
 ゲスト OS ゲスト OS               ゲスト OS ゲスト OS
 ┌─────────────────┐              ┌─────────────────┐
 │ 仮想化ソフト（アプリ）│              │ ハイパーバイザー  │
 ├─────────────────┤              ├─────────────────┤
 │ ホスト OS         │              │ ハードウェア      │
 ├─────────────────┤              └─────────────────┘
 │ ハードウェア      │
 └─────────────────┘
```

| 製品 | 型 | 補足 |
| --- | --- | --- |
| **KVM**（Kernel-based Virtual Machine） | **ハイパーバイザー型として扱われる** | **Linux カーネルの機能**（`kvm` モジュール）。**CPU の仮想化支援（Intel VT-x、AMD-V）が要る**。**QEMU と組み合わせて使う**ことが多い |
| **VirtualBox** | **ホスト型** | **Oracle VM VirtualBox**。Windows・macOS・Linux 上で動く |
| **Xen** | **ハイパーバイザー型** | **ハイパーバイザーが直接ハードウェアの上で動き、特権ドメイン（dom0）が管理** |

> **注意（KVM の分類）**：**KVM は Linux カーネルの一部**なので、「ホスト OS（Linux）の上で動く」と見てホスト型とする説明と、**カーネル自体がハイパーバイザーになる**ためハイパーバイザー型とする説明の両方がある。**試験の想定は「KVM と Xen はハイパーバイザー型、VirtualBox はホスト型」**が一般的だが、**出題範囲の公式ページに分類は書かれていない**（項目名は「ホスト型、ハイパーバイザー型」と「KVM, VirtualBox, Xen」が別々に挙がっているだけ）。**分類は未確認**。
> **引っかけ**：**VirtualBox や KVM を使うには、CPU の仮想化機能が有効であることが要る**（BIOS/UEFI の設定）。実機の `lscpu` の `Virtualization: AMD-V`（5節）が、その有無の見方になる。

---

## 4. コンテナ

**コンテナ型仮想化**は、**OS 全体を動かさず、アプリとその依存ファイルだけをまとめ、ホストのカーネル上で隔離して動かす**。

| 特徴 | 内容 |
| --- | --- |
| **軽くて速い** | カーネルを起動しない（実機：`podman container run` が 1 秒未満で `hello` を出した） |
| **イメージから作る** | **同じイメージから同じ環境を何度も再現**できる |
| **使い捨て向き** | **コンテナの中のデータは、コンテナを消すと消える**（揮発。下記） |
| **データは外に置く** | **ボリューム**（`-v`）で、ホストのディレクトリなどをマウントする |

**コンテナの中の書き込みは、コンテナを消すと失われる**（実機）。

```console
$ podman container run --rm almalinux:10 sh -c 'echo data > /tmp/x; ls /tmp/x'
/tmp/x
$ podman container run --rm almalinux:10 sh -c 'ls /tmp/x'
ls: cannot access '/tmp/x': No such file or directory
```

**2回目のコンテナには `/tmp/x` が無い**（別のコンテナなので）。**残したいデータは、ボリュームなど、コンテナの外に置く**。

| ツール | 内容 |
| --- | --- |
| **Docker** | **最も広く知られたコンテナのエンジン**。`docker` コマンド |
| Podman | **Docker 互換のコマンド**。デーモンを使わない（常駐する管理プロセスが無い） |
| LXC | Linux のコンテナの実装 |
| Kubernetes | **多数のコンテナを束ねて運用する**（オーケストレーション。LinuC では別の試験範囲） |

---

## 5. 実行環境の識別：`systemd-detect-virt`、`lscpu`

**今動いているシステムが、物理マシンか、仮想マシンか、コンテナかを確かめる**。

### `systemd-detect-virt`

| オプション | 意味 |
| --- | --- |
| （なし） | **検出した仮想化の技術名**を表示（何も検出しなければ `none`） |
| **`-c`**（`--container`） | **コンテナだけ**を検出 |
| **`-v`**（`--vm`） | **仮想マシンだけ**を検出 |
| `-q`（`--quiet`） | 何も出さず、**終了状態だけ**で答える |
| `--list` | **識別できる技術の一覧** |

**終了状態は、仮想化を検出したら 0、検出しなければ 0 以外**（`systemd-detect-virt(1)`）。

```console
$ systemd-detect-virt
wsl
$ systemd-detect-virt -c
wsl
$ systemd-detect-virt -v
microsoft
$ systemd-detect-virt --list | tr '\n' ' '
none kvm amazon qemu bochs xen uml vmware oracle microsoft zvm parallels bhyve qnx acrn powervm apple sre google vm-other systemd-nspawn lxc-libvirt lxc openvz docker podman rkt wsl proot pouch container-other
```

実機の環境（Windows 上の WSL2 の中で動く podman のコンテナ）では、`systemd-detect-virt` は **`wsl`** を返し（`-c` も `wsl`）、**`-v`（仮想マシンとしての検出）は `microsoft`**（Hyper-V）だった。**複数の仮想化が重なっていると、既定では一番内側だけを返す**（`systemd-detect-virt(1)`：`--vm` を付けると仮想マシンの層を調べられる）。

| 出力（ID） | 意味 |
| --- | --- |
| **`kvm`** | **KVM**（QEMU との組み合わせ） |
| `qemu` | **KVM 無しの QEMU** |
| **`oracle`** | **Oracle VM VirtualBox** |
| **`xen`** | **Xen**（domU） |
| `vmware` | VMware |
| `microsoft` | **Hyper-V** |
| **`docker`** | **Docker のコンテナ** |
| `podman` | **Podman のコンテナ** |
| `lxc` | LXC のコンテナ |
| `wsl` | **WSL**（Windows Subsystem for Linux。「コンテナとして扱う」と man に書かれている） |
| **`none`** | **仮想化を検出しない（物理マシン）** |

### `lscpu`

**CPU の情報を表示**。仮想化に関する行がある。

```console
$ lscpu | grep -E 'Architecture|CPU\(s\):|Hypervisor|Virtualization'
Architecture:                            x86_64
CPU(s):                                  16
Virtualization:                          AMD-V
Hypervisor vendor:                       Microsoft
Virtualization type:                     full
```

| 行 | 意味 |
| --- | --- |
| **`Virtualization`** | **この CPU が持つ仮想化支援機能**（**`VT-x`**（Intel）／**`AMD-V`**（AMD）） |
| **`Hypervisor vendor`** | **動いているハイパーバイザーの提供元**（仮想マシンの中でだけ出る。物理マシンでは出ない） |
| **`Virtualization type`** | **`full`**（完全仮想化）など。仮想マシンの中でだけ出る |
| `Flags` | **CPU の機能フラグ**。**`vmx`**（Intel VT-x）、**`svm`**（AMD-V）、**`hypervisor`**（**仮想マシンの中で動いている**ことを示すフラグ） |

```console
$ grep -o -w -E 'hypervisor|vmx|svm' /proc/cpuinfo | sort | uniq -c
     16 hypervisor
     16 svm
```

**`hypervisor` フラグが立っていれば、仮想マシンの中で動いている**（実機：16個の CPU すべてに `hypervisor` と `svm`）。

**そのほかの手がかり**。

| 手がかり | 実機の結果 |
| --- | --- |
| **`/run/.containerenv`** | **podman のコンテナの中にある**（Docker では **`/.dockerenv`**）。実機：`/run/.containerenv` があり、`/.dockerenv` は無い |
| **`hostnamectl`** の `Chassis` `Virtualization` | `Chassis: container`、`Virtualization: wsl` |
| `/proc/1/cgroup` | コンテナではプロセス1の cgroup が `0::/init.scope` など（実機）。**本物のホストと見分けにくいことがある** |
| `/dev/kvm` | **KVM が使える**環境で存在する（実機：この環境には無い） |

> **引っかけ**：**`lscpu` の `Virtualization`（VT-x / AMD-V）は「CPU が仮想化支援機能を持つ」**ことで、**「いま仮想マシンの中にいる」ことではない**。**仮想マシンの中にいるかは `Hypervisor vendor` の有無と、`hypervisor` フラグ、`systemd-detect-virt`**。
> **引っかけ**：**`systemd-detect-virt` は `-c` と `-v` で見分けが変わる**。**「コンテナだけ」「仮想マシンだけ」**。何も指定しなければ内側（コンテナ）が優先して表示される。
> **引っかけ**：**`systemd-detect-virt` が `none` なら物理マシン**（ただし、ハイパーバイザーが隠している場合は検出できない）。

---

## 6. Docker の基本：`docker container run`、`docker container ls`

**Docker のコマンドは `docker オブジェクト 動作` の形**（`docker container run`、`docker image pull`、`docker network ls`）。**古い短縮形も使える**（`docker run`、`docker ps` は `docker container run`、`docker container ls` と同じ）（公式ドキュメントの Aliases）。

### `docker container run`

**イメージからコンテナを作って起動する**（イメージが無ければ取得する）。

| オプション | 意味 |
| --- | --- |
| **`-d`**（`--detach`） | **バックグラウンドで実行**し、コンテナ ID を表示 |
| **`--rm`** | **終了したらコンテナを自動で削除** |
| **`--name 名前`** | **コンテナに名前を付ける** |
| **`-i`**（`--interactive`） | 標準入力を開いたままにする |
| **`-t`**（`--tty`） | 疑似端末を割り当てる（**`-it` で対話シェル**） |
| **`-p ホスト:コンテナ`**（`--publish`） | **ポートを公開** |
| **`-e 名前=値`**（`--env`） | 環境変数 |
| **`-v ホスト:コンテナ`**（`--volume`） | **ボリューム／ディレクトリをマウント** |
| `--memory`（`-m`） | メモリの上限（cgroup） |

書式：`docker container run [オプション] イメージ [コマンド [引数]]`。

実機（podman。docker の同じオプションの動き）。

```console
$ podman container run --rm almalinux:10 sh -c 'echo hello from container; hostname'
hello from container
dcb99a3966ed
$ podman container run -d --name demo almalinux:10 sleep 300
402dcf46877d8f115e973404ee30d78d19a2da64b32703333b330a6647c967d7
$ podman container exec demo cat /etc/hostname
402dcf46877d
$ podman container run --rm almalinux:10 sh -c 'exit 3'; echo "exit status of container: $?"
exit status of container: 3
```

- **ホスト名は、既定ではコンテナ ID の先頭12桁**（`hostname` が `dcb99a3966ed`）。
- **`-d` は長い ID を1行で返す**。
- **コンテナの終了状態は、`run` コマンドの終了状態として返る**（`exit 3` が `3`）。

### `docker container ls`

**コンテナの一覧**（既定は **起動中のものだけ**）。**短縮形は `docker ps`**。

| オプション | 意味 |
| --- | --- |
| （なし） | **起動中のコンテナ** |
| **`-a`**（`--all`） | **停止したものも含む** |
| **`-q`**（`--quiet`） | **ID だけ** |
| `-f`（`--filter`） | 絞り込み（`-f status=exited`、`-f name=demo`） |
| `--format` | 出力の形式 |

```console
$ podman container ls
CONTAINER ID  IMAGE                           COMMAND     CREATED                 STATUS            PORTS       NAMES
402dcf46877d  docker.io/library/almalinux:10  sleep 300   Less than a second ago  Up 1 second                   demo
$ podman container stop -t 1 demo
$ podman container ls -a --format '{{.Names}} {{.Status}}'
demo Exited (137) 1 second ago
$ podman container rm demo
```

| 列 | 意味 |
| --- | --- |
| `CONTAINER ID` | コンテナの ID（先頭12桁） |
| `IMAGE` | 元のイメージ |
| `COMMAND` | 実行しているコマンド |
| `STATUS` | `Up ...`（起動中）、`Exited (終了状態) ...`（停止） |
| `PORTS` | 公開しているポート |
| `NAMES` | コンテナ名 |

`stop` で `Exited (137)` になったのは、**`SIGTERM` で止まらずタイムアウトして `SIGKILL`（128 + 9 = 137）で終了した**ため（実機：`sleep` は `SIGTERM` を無視する PID 1 だったため警告も出た）。

### 関連の基本コマンド

| コマンド | 意味 |
| --- | --- |
| `docker image pull イメージ` / `docker image ls` | イメージの取得／一覧 |
| `docker container stop` / `start` / `restart` | 停止／起動／再起動 |
| `docker container rm` | **コンテナの削除**（停止中のものを） |
| `docker container exec -it 名前 sh` | **起動中のコンテナの中でコマンドを実行** |
| `docker container logs` | コンテナの標準出力の記録 |
| `docker container inspect` | 詳細（JSON） |

> **引っかけ**：**`docker container ls` は起動中だけ。停止したものも見るのは `-a`**。
> **引っかけ**：**`docker container run` は毎回「新しいコンテナ」を作る**。**止めたコンテナを再び動かすのは `docker container start`**（`run` するとデータの無い新しいコンテナになる。実機：2回目の `ls /tmp/x` が失敗）。
> **引っかけ**：**`--rm` を付けないと、終了したコンテナが `-a` に残り続ける**。
> **引っかけ**：**`-p 8080:80` は「ホストの 8080 → コンテナの 80」**（左がホスト側）。**公開すると外から届くので、ファイアウォールの設定（1.12.2）も要る**。この教材の実機では**ポートを公開した実行はしていない**（`docker container run` のドキュメントの書式による）。
> **引っかけ**：**Docker を使うには、Docker のデーモン（`dockerd`）が動いていて、利用者が `docker` グループなどにいるか root である必要がある**（一般的な説明。**この教材では Docker を動かしていないので未確認**）。Podman はデーモン無しで一般ユーザーが動かせる（実機：一般ユーザーで `podman` を実行）。

---

## 7. パブリッククラウドの特徴と、オンプレミスとの違い

**パブリッククラウド**は、**事業者が持つ設備（サーバー・ストレージ・ネットワーク）を、インターネット経由で、必要な分だけ借りて使う**サービス。**オンプレミス**は **自分で設備を持つ**運用。

| | オンプレミス | パブリッククラウド |
| --- | --- | --- |
| 設備 | **自分が購入・設置** | **事業者が所有**。利用者は借りる |
| 初期費用 | **大きい**（購入） | **小さい**（使った分だけ払う） |
| 増減 | **時間がかかる**（調達・設置） | **速い**（数分で増減できる） |
| 物理的な管理 | **自分で**（電源・空調・故障対応） | **事業者が**（利用者は触れない） |
| 責任範囲 | **全部自分** | **事業者と分担**（物理や仮想化基盤は事業者、OS 以上は利用者が多い） |
| 場所 | 自分の拠点 | **事業者のデータセンター**（国・地域を選ぶ） |

### 制約：揮発性ストレージ、メンテナンス、再起動

**クラウド上の Linux を運用するときに前提にすること**。

| 制約 | 内容 | 対策の考え方 |
| --- | --- | --- |
| **揮発性ストレージ** | **インスタンス（仮想マシン）に付随する一時的なディスクは、停止や再作成で中身が消える**ことがある（**事業者ごとに名前と挙動が違う**） | **消えて困るデータは、永続的なストレージ（ブロックストレージ、オブジェクトストレージ）に置く**。**一時ディスクはキャッシュや作業領域だけ** |
| **メンテナンス** | **事業者側の設備の保守で、仮想マシンが再起動・移動・停止されることがある** | **複数台で冗長化**し、1台止まっても動くようにする。**メンテナンスの通知を確認**する |
| **再起動** | **障害やメンテナンスで予告のない再起動が起こりうる** | **再起動しても自動で復帰する**よう設定する（`systemctl enable` で起動時に立ち上げる、設定をすべて永続化する） |
| **IP アドレスの変化** | 停止・再起動で **パブリック IP が変わる**ことがある（固定の IP を別途割り当てる仕組みがある） | 名前（DNS）や固定 IP を使う |
| **性能の共有** | 同じ設備を **ほかの利用者と共有**するため、性能が変動しうる | 余裕を持つ。負荷を監視する |
| **利用の継続費用** | **動いている間は課金される** | 不要な資源は停止・削除する |

> **引っかけ**：**「クラウドにあるから消えない」わけではない**。**消える可能性があるストレージと、残るストレージを区別する**。
> **引っかけ**：**ゲスト OS の中でできること（`reboot`、パッケージの更新）と、事業者が管理するもの（物理ホストの再起動、ハイパーバイザーの更新）は別**。

### リージョンの選択

**リージョン**は **事業者のデータセンターがある地理的な地域**（東京、大阪、バージニア、フランクフルトなど）。**どのリージョンに置くかが運用に影響する**。

| 観点 | 内容 |
| --- | --- |
| **遅延（レイテンシ）** | **利用者に近いリージョンほど通信が速い** |
| **法律・規制（データの所在地）** | **個人情報などは、国外に置けない・置くと別の法律の対象になる**ことがある（**国内外の制約**）。**国内のリージョンを選ぶ必要がある場合がある** |
| **サービスの提供範囲** | **すべてのサービスが全リージョンにあるとは限らない** |
| **料金** | リージョンによって **単価が違う** |
| **災害対策** | **複数のリージョンに分けて置く**と、1つの地域の災害に強い |

> **引っかけ**：**リージョンを後で変えるのは、データの移行が要り簡単ではない**。**最初に、遅延・法規制・サービスの有無で選ぶ**。
> **注意**：具体的な事業者ごとの用語（アベイラビリティゾーンの数、ストレージ製品の名前、課金の細則）は事業者ごとに違い、**この教材は一般的な考え方だけを書き、事業者の仕様は確認していない**。

---

## 8. 判断の型（仮想化とクラウドの構造）

| 状況 | まず疑う答え |
| --- | --- |
| OS ごと動かす／カーネルを共有する | 仮想マシン／コンテナ |
| 別のカーネル（Windows など）を動かしたい | **仮想マシン**（コンテナは同じカーネルだけ） |
| 軽く速く、使い捨てたい | コンテナ |
| 通常の OS の上にアプリとして入れる仮想化 | **ホスト型**（VirtualBox） |
| ハードウェアの上で直接動く仮想化 | **ハイパーバイザー型**（Xen、KVM） |
| Linux カーネル内蔵の仮想化 | KVM（CPU の仮想化支援が要る） |
| いま仮想マシンの中か、コンテナの中か | `systemd-detect-virt`（`-c` `-v`）、`lscpu`（`Hypervisor vendor`） |
| CPU が仮想化支援機能を持つか | `lscpu` の `Virtualization`（VT-x / AMD-V）、`/proc/cpuinfo` の `vmx` `svm` |
| コンテナの中のデータを残したい | ボリューム（`-v`）で外に置く |
| コンテナを起動 | `docker container run`（`-d` `--rm` `--name` `-it` `-p` `-v`） |
| コンテナの一覧 | `docker container ls`（停止も含むなら `-a`） |
| 消えて困るデータ | 永続ストレージに置く（インスタンスの一時ディスクは消える） |
| メンテナンスや再起動でも止めたくない | 冗長化、起動時の自動起動、設定の永続化 |
| 国内に置く必要 | リージョンの選択（法規制） |

---

## 9. クラウドへのアクセスと認証：管理コンソール、MFA、ワンタイムパスワード

### アクセスの経路

**クラウドの管理には2つの経路**がある。

| 経路 | 内容 | 認証 |
| --- | --- | --- |
| **管理コンソール**（Web の管理画面） | **インターネット経由でブラウザからアクセス**し、資源の作成・削除・設定を行う | **アカウント（ID とパスワード）と、多要素認証** |
| **Linux インスタンスへのログイン** | **SSH**（公開鍵認証）で、作った仮想マシンに入る | **SSH 鍵**（1.12.3） |

**管理コンソールは、インターネットから誰でも到達できる**ので、**認証が破られると、資源の削除・作成や課金の不正利用など被害が大きい**。**認証を強くする**のが基本。

### 多要素認証（MFA）、多段階認証

| 用語 | 意味 |
| --- | --- |
| **認証の要素** | **知識**（パスワード）、**所持**（スマートフォン、セキュリティキー）、**生体**（指紋・顔） |
| **多要素認証（MFA）** | **異なる種類の要素を2つ以上**組み合わせる（パスワード + スマートフォンのコード） |
| **多段階認証** | **認証を複数の段階**に分けて行う（**同じ種類の要素を重ねても多段階**だが、多要素ではない） |
| **ワンタイムパスワード（OTP）** | **1回だけ有効な使い捨てのパスワード** |

> **引っかけ**：**「多段階」と「多要素」は同じではない**。**パスワードを2回入れる（どちらも知識）は多段階だが多要素ではない**。**多要素は「種類の違う要素」の組み合わせ**。

### ワンタイムパスワード：HOTP と TOTP

| 方式 | 規格 | 仕組み |
| --- | --- | --- |
| **HOTP**（HMAC-based One-Time Password） | RFC 4226 | **使うたびに増えるカウンター**から作る |
| **TOTP**（Time-based One-Time Password） | **RFC 6238** | **現在の時刻**から作る。**既定は30秒ごとに変わる**（`X = 30 seconds`） |

**スマートフォンの認証アプリが出す6桁のコードは TOTP**。**サーバーと端末が、同じ秘密の鍵と同じ時刻を持つ**ので、**同じコードを独立に計算でき**、**通信してコードを受け渡す必要がない**。

実機で、RFC 6238 の **テストベクタ**（秘密鍵 `12345678901234567890`、SHA-1、8桁）を **Python の標準ライブラリ（`hmac`）で計算**した。

```console
$ python3 -c '...'                 # time / 30 を8バイトにして HMAC-SHA1 を取り、動的切り詰め
time=59          -> 94287082
time=1111111109  -> 07081804
time=1234567890  -> 89005924
time=2000000000  -> 69279037
```

RFC 6238 の付録の表に載っている値（`59` → `94287082`）と一致した（実機）。**同じ30秒の枠の中では同じコードになる**ので、**サーバーと端末の時計が大きくずれると、認証に失敗する**。**時刻同期（1.11.1 の chrony）が認証にも関わる**。

> **引っかけ**：**TOTP は時刻に依存する**。**時計が合っていないとコードが通らない**（時刻同期の大切さ）。**タイムゾーンは関係しない**（計算に使うのは UNIX 時間）。
> **引っかけ**：**ワンタイムパスワードは「使い捨て」**で、**盗まれても次の枠では使えない**。**しかしフィッシング（偽サイトに入力させる）で、その場で悪用される危険は残る**。
> **引っかけ**：**管理コンソールのルート相当のアカウントは特に MFA を必須にする**。**日常の作業は権限を絞った別のアカウントで行う**（最小権限）。

---

## 10. 判断の型（クラウドの認証）

| 状況 | まず疑う答え |
| --- | --- |
| 管理画面に入る経路 | インターネット経由のブラウザ（管理コンソール） |
| 管理画面の不正利用を防ぎたい | MFA（パスワード + ワンタイムパスワードなど） |
| スマートフォンのアプリの6桁のコード | TOTP（既定30秒、時刻に依存） |
| コードが通らない | **時刻のずれ**を疑う（時刻同期） |
| 同じ種類の要素を重ねる | 多段階であって多要素ではない |
| Linux インスタンスにログイン | SSH の公開鍵認証（1.12.3） |

---

## 〔補足〕LPIC-1（102-500）のみで問われる点、旧版にしかない点（カードにしない）

- **LPIC-1 V5.0 の対応する項目は 102.6「Linux as a virtualization guest」**（LPIC-1 では **101-500 の側**に入る。LinuC 11.0 ではこの内容が **102 の 1.13** に入るので、試験の区切りが違う）。重要度は 1。項目に挙がる用語は **Virtual machine、Linux container、Application container、Guest drivers、SSH host keys、D-Bus machine id**、そして **cloud-init を知っていること**。
- このうち **ゲストドライバー、クローンやテンプレートで変える固有の値（SSH ホスト鍵、D-Bus のマシン ID）、cloud-init、IaaS の構成要素（コンピューティングインスタンス、ブロックストレージ、ネットワーク）** は **LinuC 11.0 の 1.13 の項目に挙がっていない**。**カードにしない**。
- **仮想化の細かい方式**（完全仮想化・準仮想化、`virtio`、`libvirt`、`virsh`）や **Kubernetes** も 1.13 の項目に無い。
- 出典：https://wiki.lpi.org/wiki/LPIC-1_Objectives_V5.0（2026-12-11 取得、User-Agent は `linuc-study-notes/1.0`。項目名と用語だけを参照）。

---

## 事実 → 根拠

| 事実 | 根拠 |
| --- | --- |
| コンテナ内の `uname -r` がホストと同じ | 実出力（ホストと AlmaLinux 10 のコンテナ） |
| コンテナの名前空間（`/proc/self/ns/`）、cgroup での資源制限 | 実出力（`ls -l /proc/self/ns`、`--memory=512m`）。cgroup の仕組みの説明は一般的な説明 |
| コンテナ内の書き込みが別のコンテナに残らない | 実出力（podman） |
| VM は OS ごと、コンテナはカーネルを共有、という比較表 | 一般的な説明（実機の `uname -r` が裏づけ。「隔離の強さ」「起動の速さ」「イメージの大きさ」は一般的な比較で**数値の確認はしていない**） |
| ホスト型とハイパーバイザー型の定義、VirtualBox がホスト型、Xen がハイパーバイザー型 | 一般的な説明。**確認していない** |
| KVM が Linux カーネルの機能で CPU の仮想化支援を要する | 一般的な説明。実機で `/dev/kvm` は存在しなかった。**KVM の型の分類は未確認**（出題範囲の公式ページに分類の記載なし） |
| `systemd-detect-virt` の出力と識別できる技術の一覧、`-c` `-v` `-q`、終了状態 | 実出力（`systemd-detect-virt` と `--list`）。`man systemd-detect-virt`（表と「innermost」の説明、`--vm`、WSL を「container として扱う」） |
| 実機で `wsl`（`-v` は `microsoft`）と出たこと | 実出力 |
| `lscpu` の `Virtualization` `Hypervisor vendor` `Virtualization type`、`/proc/cpuinfo` の `hypervisor` `svm` | 実出力（AMD-V の環境）。**Intel VT-x（`vmx`）の環境は未確認** |
| `/run/.containerenv`（podman）と `/.dockerenv`（Docker） | 実出力（podman 側）。Docker 側の `/.dockerenv` は**一般的な説明で未確認** |
| `docker container run` の `-d` `--rm` `--name` `-i` `-t` `-p` `-e` `-v` | Docker 公式ドキュメント（https://docs.docker.com/reference/cli/docker/container/run/、2026-12-11 取得、User-Agent は `linuc-study-notes/1.0`）。**Docker 自体は未実行**。podman で `-d` `--rm` `--name` `--memory` と `container exec` `stop` `rm` を実行 |
| `docker container ls` の `-a` `-q` `-f` `--format`、別名 `docker ps` `docker container list` `docker container ps` | Docker 公式ドキュメント（`.../container/ls/`）。podman の `container ls` の出力が実出力 |
| コンテナの終了状態が `run` の終了状態になる、`stop` のタイムアウトで `Exited (137)` | 実出力（podman 5.7.0） |
| `-p ホスト:コンテナ` の向き | Docker 公式ドキュメントの `--publish` の説明。**ポートを公開した実行はしていない** |
| Docker に `dockerd` と権限（`docker` グループ）が要ること | 一般的な説明。**未確認** |
| パブリッククラウドの特徴・揮発性ストレージ・メンテナンス・再起動・リージョン | 一般的な説明。**実機の確認なし。特定の事業者の仕様も未確認** |
| 管理コンソールのアクセス経路、MFA、多段階と多要素の違い | 一般的な説明。**未確認** |
| TOTP の既定が30秒、HOTP と TOTP の関係 | RFC 6238（https://www.rfc-editor.org/rfc/rfc6238.txt、2026-12-11 取得、User-Agent は `linuc-study-notes/1.0`）の「X = 30 seconds」の記述 |
| TOTP のテストベクタの一致（`59` → `94287082`） | 実出力（Python の `hmac`）。RFC 6238 の付録の表と一致 |
| HOTP が RFC 4226 | RFC 6238 の本文の参照。**RFC 4226 本体は未取得** |
| **再確認 2026-12-11**：`systemd-detect-virt` は検出すれば終了状態 0、しなければ 0 以外（man の EXIT STATUS）。複数の層があると一番内側だけ（`--vm` で VM の層）。`-q` は出力しない。`--list` は 31 行。`lscpu` の `Virtualization` `Hypervisor vendor` `Virtualization type`、`/proc/cpuinfo` の `hypervisor`（16 個）と `svm`、`/run/.containerenv` があり `/.dockerenv` が無い（podman 側） | 実出力と `systemd-detect-virt(1)`（Debian 13 のコンテナ） |
| **再確認**：`docker container ls` の別名は `docker container list`・`docker container ps`・`docker ps`、`-a, --all` は「既定は起動中だけ」。`docker container run` の `-d, --detach` は「バックグラウンドで実行しコンテナ ID を表示」、`--rm` は「終了時に自動削除」、`-p, --publish` は「コンテナのポートをホストへ公開」 | Docker 公式ドキュメント（https://docs.docker.com/reference/cli/docker/container/ls/ と `.../run/`、2026-12-11 に再取得、User-Agent は `linuc-study-notes/1.0`、HTTP 200） |
| **再確認**：TOTP のテストベクタ（秘密鍵 `12345678901234567890`、SHA-1、30 秒、8 桁）が 59 → 94287082、1111111109 → 07081804、1234567890 → 89005924、2000000000 → 69279037。6 桁に切るなら 59 → 287082 | 実出力（Python の `hmac`、Debian 13） |
| **再確認 2026-12-11**：VirtualBox のマニュアルは自らを `hosted hypervisor, sometimes referred to as a type 2 hypervisor` と書き、type 1 は直接ハードウェアで動くと対比する。Wikipedia は Type-1 に Hyper-V・Xen・VMware ESXi、Type-2 に VirtualBox を挙げる。AWS EC2 のドキュメント：インスタンスストアのデータは再起動では残り、停止・休止・終了では残らない（暗号的に消去される）、起動時にしか付けられず他のインスタンスへ付け替えられない。Docker のドキュメント：`-p 8080:80` はホストの 8080 をコンテナの TCP 80 へ割り当て、`-P` は公開済み（EXPOSE 済み）のポートを乱数のホストポートに割り当てる | https://www.virtualbox.org/manual/topics/Introduction.html 、https://en.wikipedia.org/wiki/Hypervisor 、https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/instance-store-lifetime.html 、https://docs.docker.com/engine/network/port-publishing/（いずれも 2026-12-11 取得、User-Agent は `linuc-study-notes/1.0`） |
| **カード検証 2026-12-11**：`oathtool --totp` に同じ秘密と同じ時刻（UTC）を渡すと、`TZ=Asia/Tokyo` でも `TZ=America/New_York` でも同じ 6 桁（444488）。50 秒後の時刻では別の値（779868） | 実出力（Debian 13、oathtool） |
| LPIC-1 の対応項目が 102.6（重要度1）で、挙がる用語 | https://wiki.lpi.org/wiki/LPIC-1_Objectives_V5.0（2026-12-11 取得、User-Agent は `linuc-study-notes/1.0`）。項目名と用語だけを参照 |
