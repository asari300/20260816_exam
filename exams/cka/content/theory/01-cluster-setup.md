---
title: クラスターの構築と運用（kubeadm・アップグレード・etcd・HA）
order: 1
field: クラスターのアーキテクチャ・インストール・構成
desc: コントロールプレーンとノードの構成要素・基盤の準備・kubeadm による構築・バージョンスキューとアップグレード・証明書・etcd のバックアップと復元・ノードの保守・HA コントロールプレーン
---

# クラスターの構築と運用（kubeadm・アップグレード・etcd・HA）

この分野は公式カリキュラムで **25%**。本章は「クラスターを作る・上げる・守る」を扱い、次章（RBAC・Helm・Kustomize・拡張インターフェース・CRD）と合わせて1分野になる。対象は **Kubernetes v1.37**（カリキュラム v1.37、試験環境も v1.37）。試験は端末での実技なので、概念・最小の設定・コマンド・確認方法の順に書く。

| カリキュラムの項目（原文の言い換え） | 節 |
| --- | --- |
| クラスターを作る基盤の準備 | 2・3 |
| kubeadm でクラスターを作成・管理する | 4・5 |
| クラスターのライフサイクルの管理 | 6・7・8・9・10 |
| 高可用なコントロールプレーンの構成 | 11 |
| Helm と Kustomize でクラスター部品を入れる／拡張インターフェース／CRD とオペレーター／RBAC | 次章（02-cluster-config） |

試験の使い方の前提：端末では `kubectl`（エイリアス `k`）・`kubeadm`・`etcdctl`・`etcdutl`・`crictl`・`systemctl`・`journalctl` を使う。**ノードに入るのは `ssh <ノード名>`、作業後は `exit` で戻る**。kubernetes.io のドキュメントは参照できるので、暗記より「どの手順をどの順で」と「どのファイルがどこにあるか」を身につける。

---

## 1. 構成要素の全体像

| 区分 | 要素 | 役割（要点） |
| --- | --- | --- |
| コントロールプレーン | kube-apiserver | すべての操作の入り口（REST）。認証・認可・アドミッションを通し、etcd に読み書きする唯一の窓口 |
| | etcd | クラスターの状態を持つ KV ストア。API サーバーだけが話しかける |
| | kube-scheduler | まだノードが決まっていない Pod に、ノードを割り当てる |
| | kube-controller-manager | Deployment・Node・Job などのコントローラーを1プロセスで動かし、望む状態に近づけ続ける |
| | cloud-controller-manager | クラウド連携（LB・ノード・ルート）。オンプレや kubeadm だけの環境では無い |
| 各ノード | kubelet | ノード上の Pod を実際に動かし、状態を API サーバーへ報告する。**Pod ではなく systemd のサービス** |
| | コンテナーランタイム | containerd や CRI-O。kubelet とは CRI（gRPC）で話す |
| | kube-proxy | Service の仮想 IP を各ノードのパケット転送ルールに変える（アドオンとして DaemonSet で動く） |
| アドオン | CoreDNS | クラスター内の DNS |
| | CNI プラグイン | Pod のネットワーク（Calico・Cilium・Flannel など） |

**kubeadm で作ったクラスターの特徴**（試験で出る環境はほぼこれ）：

- コントロールプレーンの4つ（kube-apiserver・etcd・kube-scheduler・kube-controller-manager）は**静的 Pod**。マニフェストは `/etc/kubernetes/manifests/` にあり、kubelet が直接起動する。ファイルを編集すると kubelet が Pod を作り直す。
- kubelet は systemd のサービス（`systemctl status kubelet`、ログは `journalctl -u kubelet`）。設定は `/var/lib/kubelet/config.yaml`、追加の引数は `/var/lib/kubelet/kubeadm-flags.env`。
- 証明書は `/etc/kubernetes/pki/`（etcd 用は `/etc/kubernetes/pki/etcd/`）。kubeconfig は `/etc/kubernetes/` の `admin.conf`・`super-admin.conf`・`controller-manager.conf`・`scheduler.conf`・`kubelet.conf`。
- kube-proxy と CoreDNS は `kube-system` の DaemonSet / Deployment として動く。

**ポート（コントロールプレーン）**：6443（API サーバー）、2379〜2380（etcd）、10250（kubelet API）、10259（kube-scheduler）、10257（kube-controller-manager）。**ワーカー**：10250（kubelet）、10256（kube-proxy）、30000〜32767（NodePort の既定範囲、TCP/UDP）。既定値は変更でき、変えたらそのポートを開ける。

> **引っかけ**：「kubelet は kube-system の Pod」ではない。kubelet だけはコンテナーではなくホストのサービス。だから kubelet が落ちると `kubectl` では直せず、ノードに入って `systemctl` で直す。

---

## 2. 基盤の準備（インストール前の確認）

kubeadm のインストールガイドの前提条件。

- 対応する Linux（Debian 系・Red Hat 系の手順が公式にある）。**ノードごとにホスト名・MAC アドレス・`product_uuid` が一意**であること。
- 1台あたり RAM 2GB 以上、コントロールプレーンは CPU 2コア以上。全ノード間のネットワーク疎通。
- 必要なポートが開いていること（前節）。確認の例：`nc 127.0.0.1 6443 -zv -w 2`。
- **スワップ**：kubelet は既定でスワップを検出すると起動に失敗する。無効化するか、`failSwapOn: false` で許容する（許容しても Pod は既定ではスワップを使えず、使わせるには `swapBehavior` を既定の `NoSwap` 以外にする）。
  無効化は `sudo swapoff -a`（一時的）と、`/etc/fstab` などからスワップの行を消す（永続）。
- **IPv4 転送**：Linux は既定でインターフェース間の IPv4 転送をしない。CNI によっては管理者に設定を求める。

```bash
cat <<EOF | sudo tee /etc/sysctl.d/k8s.conf
net.ipv4.ip_forward = 1
EOF
sudo sysctl --system
sysctl net.ipv4.ip_forward        # → net.ipv4.ip_forward = 1
```

- **cgroup ドライバー**：init が systemd なら、kubelet とランタイムの**両方を `systemd`** にそろえる（cgroup v2 では特に推奨）。ランタイムが `RuntimeConfig` CRI RPC に対応していれば、kubelet はランタイムから**自動で検出**する。古い containerd 1.x は非対応で、kubelet 自身の設定 `cgroupDriver`（kubelet の既定は `cgroupfs`）にフォールバックする。containerd 側は `/etc/containerd/config.toml` の runc オプション `SystemdCgroup = true`。
- **cgroup v2**：v1.37 の kubelet は Linux で既定が cgroup v2 のみ（`failCgroupV1` が `true`）。cgroup v1 は v1.35 で非推奨になった。確認は `stat -fc %T /sys/fs/cgroup/`（`cgroup2fs` なら v2）。
- **コンテナーランタイム**：CRI に準拠するもの（containerd・CRI-O など）。**dockershim は v1.24 で削除済み**。containerd のソケットは `/run/containerd/containerd.sock`、CRI-O は `/var/run/crio/crio.sock`。Docker Engine を使うなら cri-dockerd が要る。
- `br_netfilter` や `overlay` カーネルモジュール：現行のランタイムのページには手順が無い。CNI によっては要求される（そのときは CNI の文書に従う）〔補足〕。

```toml
# /etc/containerd/config.toml の該当部分（runc で systemd cgroup を使う）
[plugins."io.containerd.grpc.v1.cri".containerd.runtimes.runc.options]
  SystemdCgroup = true
```

編集したら `sudo systemctl restart containerd`。

---

## 3. kubeadm・kubelet・kubectl のインストール

パッケージは Kubernetes プロジェクトが運営する **`pkgs.k8s.io`**。**マイナーバージョンごとにリポジトリが別**（URL に `v1.37` が入る）。旧リポジトリ `apt.kubernetes.io` / `yum.kubernetes.io` は 2023-09-13 に非推奨・凍結された。

```bash
# Debian / Ubuntu（v1.37 の例）
sudo apt-get update
sudo apt-get install -y apt-transport-https ca-certificates curl gpg
curl -fsSL https://pkgs.k8s.io/core:/stable:/v1.37/deb/Release.key | sudo gpg --dearmor -o /etc/apt/keyrings/kubernetes-apt-keyring.gpg
echo 'deb [signed-by=/etc/apt/keyrings/kubernetes-apt-keyring.gpg] https://pkgs.k8s.io/core:/stable:/v1.37/deb/ /' | sudo tee /etc/apt/sources.list.d/kubernetes.list
sudo apt-get update
sudo apt-get install -y kubelet kubeadm kubectl
sudo apt-mark hold kubelet kubeadm kubectl
sudo systemctl enable --now kubelet
```

- `apt-mark hold` は勝手に上がらないようにする固定。`kubelet` は `kubeadm init` の前は再起動を繰り返すのが正常（kubeadm が設定を渡すまで待っている）。
- Red Hat 系は `baseurl=https://pkgs.k8s.io/core:/stable:/v1.37/rpm/` を `/etc/yum.repos.d/kubernetes.repo` に書き、`exclude=kubelet kubeadm kubectl ...` を付けておく（通常の `dnf update` で上がらないようにするため）。インストール時だけ `--disableexcludes=kubernetes`（DNF5 は `--setopt=disable_excludes=kubernetes`）を付ける。

> **引っかけ**：`apt-mark hold`（`exclude=`）は**事故防止**のため。アップグレードのときは `apt-mark unhold` → install → `apt-mark hold` の順に外して戻す（7 節）。

---

## 4. kubeadm でクラスターを作る

### 4.1 コントロールプレーン（init）

```bash
sudo kubeadm init \
  --pod-network-cidr=10.244.0.0/16 \
  --control-plane-endpoint=k8s-api.example.com:6443 \
  --kubernetes-version=v1.37.4
```

- 既定の動作：事前チェック → 証明書 → kubeconfig → 静的 Pod のマニフェスト → etcd → kubelet の起動待ち → ブートストラップトークン → アドオン（CoreDNS・kube-proxy）。
- `--pod-network-cidr` は CNI が要求する場合に指定する（CNI の YAML 側の値と**そろえる**）。サービス CIDR の既定は `10.96.0.0/12`、DNS ドメインは `cluster.local`。
- **`--control-plane-endpoint` は後から付けにくい**。あとで HA にするなら最初に指定しておく（ロードバランサーの DNS 名を入れる）。
- 完了後、通常ユーザーで kubectl を使う設定：

```bash
mkdir -p $HOME/.kube
sudo cp -i /etc/kubernetes/admin.conf $HOME/.kube/config
sudo chown $(id -u):$(id -g) $HOME/.kube/config
```

- `admin.conf` の証明書は `O = kubeadm:cluster-admins`。このグループが cluster-admin に束縛されている。`super-admin.conf` は `O = system:masters` で、**認可（RBAC）を迂回する緊急用**。別の場所へ退避しておく。
- **CNI を入れるまで CoreDNS は Pending、ノードは NotReady のまま**。CNI を入れて初めて Ready になる（CNI は各プロジェクトの YAML か Helm で入れる。`kubectl apply -f <CNI の YAML>`）。
- コントロールプレーンノードには taint `node-role.kubernetes.io/control-plane:NoSchedule` が付く。単一ノードで一般の Pod も動かしたいときだけ `kubectl taint nodes --all node-role.kubernetes.io/control-plane-`（末尾の `-` が削除）。

kubeadm の既定の設定は `kubeadm config print init-defaults` で出せる（kubeadm v1.37.4 の実出力、抜粋）。

```yaml
apiVersion: kubeadm.k8s.io/v1beta4
bootstrapTokens:
- groups:
  - system:bootstrappers:kubeadm:default-node-token
  token: abcdef.0123456789abcdef
  ttl: 24h0m0s
  usages:
  - signing
  - authentication
kind: InitConfiguration
localAPIEndpoint:
  advertiseAddress: 1.2.3.4
  bindPort: 6443
nodeRegistration:
  criSocket: unix:///var/run/containerd/containerd.sock
  imagePullPolicy: IfNotPresent
  name: node
  taints: null
---
apiServer: {}
apiVersion: kubeadm.k8s.io/v1beta4
caCertificateValidityPeriod: 87600h0m0s
certificateValidityPeriod: 8760h0m0s
certificatesDir: /etc/kubernetes/pki
clusterName: kubernetes
etcd:
  local:
    dataDir: /var/lib/etcd
imageRepository: registry.k8s.io
kind: ClusterConfiguration
kubernetesVersion: 1.37.0
networking:
  dnsDomain: cluster.local
  serviceSubnet: 10.96.0.0/12
```

設定ファイルを使う場合は `kubeadm init --config kubeadm.yaml`。API バージョンは **`kubeadm.k8s.io/v1beta4`**。最小の例（`kubeadm config validate` で検証済み）：

```yaml
apiVersion: kubeadm.k8s.io/v1beta4
kind: ClusterConfiguration
kubernetesVersion: v1.37.4
controlPlaneEndpoint: "k8s-api.example.com:6443"
networking:
  podSubnet: 10.244.0.0/16
  serviceSubnet: 10.96.0.0/12
```

> **引っかけ**：`kubeadm init --config` と `--certificate-key` は同時に使えない。証明書キーは設定ファイル側（`InitConfiguration` の `certificateKey`）に書くか、コマンドラインフラグだけで通す。

### 4.2 ワーカーの参加（join）

```bash
# コントロールプレーンで、参加用コマンドを出す（トークンの既定の有効期間は24時間）
kubeadm token create --print-join-command
kubeadm token list

# ワーカーで実行（root）
sudo kubeadm join k8s-api.example.com:6443 --token <token> \
  --discovery-token-ca-cert-hash sha256:<hash>
```

- `--discovery-token-ca-cert-hash` は**クラスターの CA の公開鍵のハッシュ**。参加するノードが、なりすましのコントロールプレーンに繋がっていないことを確かめる。
- トークンは `--ttl 0` で無期限にもできるが、避ける。期限切れなら `kubeadm token create --print-join-command` で作り直す。
- 参加が終われば `kubectl get nodes -o wide` で Ready を確認。ワーカーは役割ラベルが無く ROLES 列が `<none>` と出るのが普通。
- ノード名・CRI のソケットは `kubeadm join --node-name` / `--cri-socket`、または設定ファイル `JoinConfiguration` の `nodeRegistration` で指定する。

### 4.3 確認コマンド

```bash
kubectl get nodes -o wide
kubectl get pods -n kube-system -o wide
kubectl get --raw='/readyz?verbose'           # API サーバーの各チェック（/livez・/healthz もある）
sudo crictl ps                                # kubectl が使えないときの代替（ノード上）
```

> **引っかけ**：`kubectl get componentstatuses`（`cs`）は古い確認方法。API サーバーの状態は `/livez`・`/readyz` で見る（`cs` が非推奨になった時期はドキュメントで確認できていない〔補足〕）。

---

## 5. 設定の場所と編集のしかた

| 変えたいもの | どこを直すか | 反映 |
| --- | --- | --- |
| コントロールプレーンのコンポーネントの引数 | `/etc/kubernetes/manifests/<コンポーネント>.yaml`（静的 Pod） | 保存すると kubelet が自動で再作成 |
| kubelet の設定 | `/var/lib/kubelet/config.yaml`（`KubeletConfiguration`） | `sudo systemctl restart kubelet` |
| kubelet の追加フラグ | `/var/lib/kubelet/kubeadm-flags.env` | 同上 |
| クラスター全体の kubeadm 設定の保存先 | `kube-system` の ConfigMap `kubeadm-config`（ClusterConfiguration）と `kubelet-config` | アップグレードやノード追加の元になる |
| kube-proxy の設定 | `kube-system` の ConfigMap `kube-proxy` | `kubectl -n kube-system rollout restart ds kube-proxy` |

- 静的 Pod は `kubectl delete pod` しても kubelet がすぐ作り直す（API 上の写し＝ミラー Pod を消すだけ）。**止めたいときはマニフェストを別の場所へ移す**。
- マニフェストに構文ミスを入れるとコンポーネントが起動しない（トラブルシューティングの章）。**編集前に `cp` で退避**する癖をつける。

---

## 6. バージョンスキューとアップグレード方針

**バージョンスキューのポリシー**（kube-apiserver が v1.37 のとき）：

| 部品 | 許される範囲 |
| --- | --- |
| kubelet | apiserver より**新しくてはいけない**。最大**3マイナー古い**まで（v1.25 未満のみ2） |
| kube-proxy | apiserver より新しくてはいけない。3マイナー古いまで。同じノードの kubelet との差も3マイナーまで |
| kube-controller-manager / kube-scheduler / cloud-controller-manager | apiserver より新しくてはいけない |
| kubectl | apiserver から**±1マイナー**（新旧どちらも） |

HA で kube-apiserver のバージョンが混在している間は、この許容範囲がさらに狭まる。

**アップグレードの原則**：

- **マイナーバージョンは飛ばせない**（v1.35 → v1.37 は不可。v1.36 を経由）。パッチ（v1.37.x → v1.37.y）は何度飛んでもよい。
- 順序は**コントロールプレーン（最初の1台 → 残り）→ ワーカー**。コントロールプレーンは1台ずつ。
- kubelet をマイナーで上げるときは、そのノードを**先に drain**。**in-place のマイナー kubelet アップグレードはサポート外**（drain して上げる）。
- アップグレードで全コンテナーが再起動する（コンテナー仕様のハッシュが変わるため）。
- 前提：コントロールプレーンと etcd が静的 Pod（または外部 etcd）。スワップは無効。

---

## 7. kubeadm によるアップグレードの手順

### 7.1 最初のコントロールプレーンノード

```bash
# ① マイナーを上げるときだけ、リポジトリを切り替える
#    /etc/apt/sources.list.d/kubernetes.list の v1.36 を v1.37 に書き換えて apt-get update
# ② 入れられる版を調べる
sudo apt update && sudo apt-cache madison kubeadm
# ③ kubeadm だけ先に上げる
sudo apt-mark unhold kubeadm && \
sudo apt-get update && sudo apt-get install -y kubeadm='1.37.x-*' && \
sudo apt-mark hold kubeadm
kubeadm version
# ④ 計画を見る（上げられる版・設定の状態。何も変更しない）
sudo kubeadm upgrade plan
# ⑤ 適用（etcd と静的 Pod が置き換わる。証明書も既定で更新される）
sudo kubeadm upgrade apply v1.37.x
# ⑥ ノードを drain（DaemonSet は無視）
kubectl drain <node> --ignore-daemonsets
# ⑦ kubelet と kubectl を上げて再起動
sudo apt-mark unhold kubelet kubectl && \
sudo apt-get update && sudo apt-get install -y kubelet='1.37.x-*' kubectl='1.37.x-*' && \
sudo apt-mark hold kubelet kubectl
sudo systemctl daemon-reload
sudo systemctl restart kubelet
# ⑧ 戻す
kubectl uncordon <node>
```

- `x` は実際のパッチ番号に置き換える。RHEL 系の版の調べ方は `dnf list --showduplicates kubeadm --disableexcludes=kubernetes`。
- `kubeadm upgrade apply` は、そのノードで管理する証明書も更新する（`--certificate-renewal=false` で止められる）。etcd も既定で更新する（`--etcd-upgrade` の既定は true）。
- CNI プラグインが独自のアップグレード手順を持つ場合は手動で上げる（DaemonSet 型なら追加のコントロールプレーンでは不要）。
- 失敗して戻らなかったら `kubeadm upgrade` をもう一度流せる（冪等）。状態が悪いときは `sudo kubeadm upgrade apply --force`。上書き前の退避が `/etc/kubernetes/tmp/` の `kubeadm-backup-etcd-*` と `kubeadm-backup-manifests-*` にある。
- 終わったら `systemctl status kubelet` か `journalctl -xeu kubelet` で kubelet が再起動したことを確かめる。

### 7.2 残りのコントロールプレーンノード

最初の1台と同じだが、**`kubeadm upgrade plan` と CNI の更新は不要**で、`apply` の代わりに次を使う。

```bash
sudo kubeadm upgrade node
```

v1.28 以降、kubeadm はコントロールプレーンの全インスタンスが上がってから CoreDNS と kube-proxy を更新する。だから**コントロールプレーンは1台ずつ順に**上げる。

### 7.3 ワーカーノード

```bash
# ワーカーに ssh して
sudo apt-mark unhold kubeadm kubectl && \
sudo apt-get update && sudo apt-get install -y kubeadm='1.37.x-*' kubectl='1.37.x-*' && \
sudo apt-mark hold kubeadm kubectl
sudo kubeadm upgrade node                     # ワーカーでは kubelet の設定を更新する
# コントロールプレーン側（kubectl が使える所）で
kubectl drain <node> --ignore-daemonsets
# ワーカーで
sudo apt-mark unhold kubelet && \
sudo apt-get update && sudo apt-get install -y kubelet='1.37.x-*' && \
sudo apt-mark hold kubelet
sudo systemctl daemon-reload && sudo systemctl restart kubelet
# コントロールプレーン側で
kubectl uncordon <node>
kubectl get nodes                             # VERSION 列が上がり Ready であること
```

> **引っかけ**：ワーカーでは `kubeadm upgrade apply` ではなく **`kubeadm upgrade node`**。`apply` は最初のコントロールプレーンだけ。

> **引っかけ**：`kubectl drain` は DaemonSet の Pod を退避できず、`--ignore-daemonsets` が無いとエラーで止まる。emptyDir を使う Pod があると `--delete-emptydir-data` も要る。ReplicaSet などに管理されない素の Pod は `--force` が要る（消えて戻らない）。

---

## 8. ノードの保守と取り外し

| やりたいこと | コマンド | 動作 |
| --- | --- | --- |
| 新しい Pod を置かせない | `kubectl cordon <node>` | `SchedulingDisabled`（既存 Pod はそのまま） |
| 置かせない＋既存を退避 | `kubectl drain <node> --ignore-daemonsets [--delete-emptydir-data]` | cordon してから Pod を追い出す（PodDisruptionBudget を尊重する） |
| 戻す | `kubectl uncordon <node>` | 再び配置対象 |
| クラスターから外す | `kubectl drain` → `kubectl delete node <node>` → 外したノード上で `sudo kubeadm reset` | `kubeadm reset` は `kubeadm init/join` が行った変更を戻す。CNI の設定（`/etc/cni/net.d`）は手動で消す |

- drain は Eviction API を使うので、**PodDisruptionBudget** で最小稼働数を守っている Pod は、守れないあいだ退避が待たされる（`kubectl get pdb`）。
- drain が止まったように見えたら、PDB・`emptyDir`・素の Pod・DaemonSet を疑う。

---

## 9. 証明書

kubeadm が作る**リーフ（葉）証明書の有効期間は1年**、CA は10年（kubeadm v1.37 の既定は `certificateValidityPeriod: 8760h`・`caCertificateValidityPeriod: 87600h`）。`kubeadm upgrade` が毎回更新するので、1年以内にアップグレードしていれば切れない。

```bash
sudo kubeadm certs check-expiration         # 各証明書の期限・残り日数・CA の期限を表で表示
sudo kubeadm certs renew all                # すべて更新（個別なら apiserver, etcd-server など）
# 更新後、コントロールプレーンの静的 Pod を再起動して新しい証明書を読ませる
```

- 更新対象は API サーバー・API サーバーの kubelet クライアント・etcd 各種・front-proxy・`admin.conf` `controller-manager.conf` `scheduler.conf` `super-admin.conf` に埋め込まれた証明書。**kubelet の証明書は kubelet が自動更新**する（ローテーション）〔補足〕。
- **`kubeadm certs renew` は CA 自体は更新しない**。CA は期限が長い。
- 更新した `admin.conf` を使う側は `~/.kube/config` を作り直す。
- 証明書の内容は `openssl x509 -in /etc/kubernetes/pki/apiserver.crt -noout -text`（SAN・期限・発行者）で読める。

---

## 10. etcd のバックアップと復元

etcd にはクラスターの全オブジェクトが入っているので、**バックアップは etcd のスナップショット**。kubeadm では etcd も静的 Pod。実技では**ホスト上で `etcdctl` を直接叩く**のが基本。

### 10.1 必要な情報の見つけ方

etcd の静的 Pod のマニフェストに、エンドポイントと証明書のパスが載っている。

```bash
sudo grep -E "listen-client-urls|--cert-file|--key-file|--trusted-ca-file|--data-dir" /etc/kubernetes/manifests/etcd.yaml
# kubeadm の既定: https://127.0.0.1:2379、/etc/kubernetes/pki/etcd/{ca.crt,server.crt,server.key}、/var/lib/etcd
```

### 10.2 スナップショットの作成と確認

```bash
sudo ETCDCTL_API=3 etcdctl \
  --endpoints=https://127.0.0.1:2379 \
  --cacert=/etc/kubernetes/pki/etcd/ca.crt \
  --cert=/etc/kubernetes/pki/etcd/server.crt \
  --key=/etc/kubernetes/pki/etcd/server.key \
  snapshot save /opt/backup/etcd-snapshot.db

sudo etcdutl --write-out=table snapshot status /opt/backup/etcd-snapshot.db
```

- **認証に必要なのは `--cacert` `--cert` `--key`**（と `--endpoints`）。足りないと接続拒否や権限エラー。
- `snapshot status` は `etcdutl` を使う（`etcdctl snapshot status` は非推奨）。表にはハッシュ・リビジョン・キー数・サイズが出る。

### 10.3 復元

```bash
# ① 復元先は新しいディレクトリにする（etcdutl が作る）
sudo etcdutl --data-dir /var/lib/etcd-restore snapshot restore /opt/backup/etcd-snapshot.db
# ② etcd の静的 Pod が新しいディレクトリを見るようにする
sudo vi /etc/kubernetes/manifests/etcd.yaml
#   volumes: の name: etcd-data の hostPath.path を /var/lib/etcd-restore に変える
# ③ kubelet が etcd Pod を作り直すのを待つ（数十秒）。必要なら
sudo systemctl restart kubelet
# ④ 確認
kubectl get nodes
kubectl get pods -A
```

- 復元は **`etcdutl snapshot restore`**。**`etcdctl snapshot restore` と `etcdctl snapshot status` は非推奨とされ、etcd v3.7.4 の `etcdctl` では `snapshot` の下に `save` しか無い**（`etcdctl snapshot --help` で確認）。kubeadm v1.37 の既定の etcd イメージは `3.7.0-0`（`kubeadm config images list` の出力）。古い資料の `etcdctl snapshot restore` は手元の版で通らないことがある。
- 公式の手順は「すべての API サーバーを止める → すべての etcd を復元 → API サーバーを再開」。復元のあいだ重要コンポーネントはリーダーロックを失って再起動する。
- 復元先を元と**同じ**ディレクトリにするなら、元のディレクトリを消し、etcd を止めてから復元する。違う場所にするなら上のように hostPath を変える。kubeadm が管理するクラスターでは、`kubeadm-config` の `etcd.local.dataDir` も新しい場所に直す（直さないと次の `kubeadm upgrade` が元のディレクトリの etcd マニフェストを書く）。

> **引っかけ**：バックアップは `etcdctl`（ネットワーク経由で etcd に話すので証明書が要る）、復元と検査は `etcdutl`（ファイルを直接扱う）。

---

## 11. 高可用（HA）なコントロールプレーン

### 11.1 2つのトポロジー

| 観点 | スタック型 etcd（kubeadm の既定） | 外部 etcd |
| --- | --- | --- |
| etcd の置き場所 | 各コントロールプレーンノードに同居 | コントロールプレーンとは別のホスト |
| 最低台数 | コントロールプレーン **3** | コントロールプレーン 3 ＋ etcd 3（**合計6**） |
| 長所 | 構成が簡単・管理しやすい | etcd と API サーバーの障害が連動しない |
| 短所 | 1台落ちると apiserver と etcd の両方を失う（連動障害） | ホストが2倍必要 |

どちらも、**API サーバーの前にロードバランサー**を置き、ワーカーと kubectl はその仮想アドレス（`--control-plane-endpoint`）に接続する。kube-scheduler と kube-controller-manager は**リーダー選出**で1つだけが動く〔補足〕（残りはスタンバイ）。API サーバーは全台が同時に処理する。

### 11.2 etcd のクォーラム（過半数）

n メンバーで必要な過半数は `⌊n/2⌋+1`。

| メンバー数 | 過半数 | 許容できる障害 |
| ---: | ---: | ---: |
| 1 | 1 | 0 |
| 2 | 2 | 0 |
| 3 | 2 | 1 |
| 4 | 3 | 1 |
| 5 | 3 | 2 |
| 7 | 4 | 3 |

**奇数にする**のが定石（偶数にしても許容数は増えない）。過半数を失うと etcd は書き込みを受け付けられない。メンバーを入れ替えるときは**先に壊れたメンバーを外し（`etcdctl member remove`）、後で新しいメンバーを追加**（`member add`）。

### 11.3 kubeadm で作る手順（スタック型）

```bash
# 最初のコントロールプレーン
sudo kubeadm init --control-plane-endpoint "LB_DNS:6443" --upload-certs --pod-network-cidr=10.244.0.0/16
# 出力に「control-plane 用」と「worker 用」の join コマンドが出る

# 追加のコントロールプレーン（--control-plane と --certificate-key が付く）
sudo kubeadm join LB_DNS:6443 --token <token> \
  --discovery-token-ca-cert-hash sha256:<hash> \
  --control-plane --certificate-key <key>
```

- `--upload-certs` は、コントロールプレーンで共有する証明書を **`kubeadm-certs` Secret に暗号化して一時アップロード**する。**2時間で消える**。期限が切れたら `sudo kubeadm init phase upload-certs --upload-certs` で作り直し、新しい `--certificate-key` を使う（`kubeadm certs certificate-key` で鍵だけ生成もできる）。
- `--upload-certs` を使わないなら、`/etc/kubernetes/pki` の証明書とキーを手でコピーする。
- 単一のコントロールプレーンで作ったクラスターを後から HA にするのは難しい（`--control-plane-endpoint` を最初に指定しておく理由）。
- 外部 etcd を使うときは、`ClusterConfiguration` の `etcd.external`（`endpoints`・`caFile`・`certFile`・`keyFile`）に書く。

確認と運用：

```bash
kubectl get nodes
kubectl -n kube-system get pods -l component=etcd -o wide
sudo ETCDCTL_API=3 etcdctl --endpoints=https://127.0.0.1:2379 \
  --cacert=/etc/kubernetes/pki/etcd/ca.crt --cert=/etc/kubernetes/pki/etcd/server.crt --key=/etc/kubernetes/pki/etcd/server.key \
  member list -w table
```

`endpoint health --cluster` を付けると全メンバーの健康を一度に見られる（フラグは `etcdctl endpoint health --help` で確認）。

> **引っかけ**：「コントロールプレーンを3台にすれば、2台まで落ちても動く」は誤り。3台が許容できるのは**1台**（過半数が2）。

---

## 12. まとめ：よく混同する点

| 比べるもの | 違い |
| --- | --- |
| `kubeadm upgrade apply` と `upgrade node` | `apply` は最初のコントロールプレーンだけ。それ以外（残りのコントロールプレーン・ワーカー）は `node` |
| cordon と drain | cordon は「置かない」だけ。drain は cordon に加えて既存 Pod を退避 |
| `etcdctl snapshot save` と `etcdutl snapshot restore` | 保存はネットワーク越しに etcd へ（証明書が要る）。復元はファイルに対して |
| スタック型と外部 etcd | スタックは同居（最少3台）、外部は別ホスト（最少3＋3台） |
| 静的 Pod と DaemonSet | 静的 Pod は kubelet が直接起動（API サーバー無しで動く）。DaemonSet は API サーバー経由でスケジュールされる |
| `admin.conf` と `super-admin.conf` | 前者は cluster-admin グループ（RBAC に従う）。後者は `system:masters`（RBAC を迂回する緊急用） |

---

## 13. 事実 → URL（v1.37 のドキュメントで確認）

| 事実 | URL |
| --- | --- |
| 前提（RAM 2GB・CPU 2・一意なホスト名／MAC／product_uuid・ポート・スワップは既定で kubelet が失敗） | https://kubernetes.io/docs/setup/production-environment/tools/kubeadm/install-kubeadm/ |
| パッケージは `pkgs.k8s.io`（マイナーごとのリポジトリ）、`apt-mark hold`、旧リポジトリ `apt.kubernetes.io` は 2023-09-13 に凍結 | https://kubernetes.io/docs/tasks/administer-cluster/kubeadm/change-package-repository/ |
| ポートと用途 | https://kubernetes.io/docs/reference/networking/ports-and-protocols/ |
| `net.ipv4.ip_forward`、cgroup ドライバー（systemd 推奨・自動検出）、containerd の `SystemdCgroup = true`、ソケットのパス、dockershim の削除 | https://kubernetes.io/docs/setup/production-environment/container-runtimes/ |
| cgroup v1 は v1.35 で非推奨 | https://kubernetes.io/docs/concepts/architecture/cgroups/ |
| kubeadm init / join、`admin.conf` は `kubeadm:cluster-admins`・`super-admin.conf` は `system:masters`、control-plane taint の削除 | https://kubernetes.io/docs/setup/production-environment/tools/kubeadm/create-cluster-kubeadm/ |
| kubelet の設定ファイル `/var/lib/kubelet/config.yaml`、`kubeadm-flags.env` | https://kubernetes.io/docs/setup/production-environment/tools/kubeadm/kubelet-integration/ |
| `kubeadm-config` / `kubelet-config` ConfigMap | https://kubernetes.io/docs/tasks/administer-cluster/kubeadm/kubeadm-reconfigure/ |
| バージョンスキュー（kubelet 3マイナー、kubectl ±1 など） | https://kubernetes.io/releases/version-skew-policy/ |
| アップグレードの手順（マイナーは飛ばせない・`plan`・`apply`・`node`・drain・`FailCgroupV1`・アドオンは最後に更新・冪等・バックアップ先） | https://kubernetes.io/docs/tasks/administer-cluster/kubeadm/kubeadm-upgrade/ |
| ワーカーのアップグレード（`kubeadm upgrade node`） | https://kubernetes.io/docs/tasks/administer-cluster/kubeadm/upgrading-linux-nodes/ |
| 証明書の期限（1年）・`check-expiration`・`renew all` | https://kubernetes.io/docs/tasks/administer-cluster/kubeadm/kubeadm-certs/ |
| etcd のバックアップ・復元（`etcdutl`、`etcdctl` の復元は非推奨） | https://kubernetes.io/docs/tasks/administer-cluster/configure-upgrade-etcd/ |
| drain と PodDisruptionBudget | https://kubernetes.io/docs/tasks/administer-cluster/safely-drain-node/ |
| `kubeadm reset` と CNI 設定の掃除 | https://kubernetes.io/docs/reference/setup-tools/kubeadm/kubeadm-reset/ |
| HA のトポロジー（スタック型は最低3台、外部 etcd は 3＋3） | https://kubernetes.io/docs/setup/production-environment/tools/kubeadm/ha-topology/ |
| HA の手順（`--control-plane-endpoint`・`--upload-certs`・証明書は2時間） | https://kubernetes.io/docs/setup/production-environment/tools/kubeadm/high-availability/ |
| etcd の過半数と許容障害の表 | https://etcd.io/docs/v3.6/faq/ |
| kubeadm v1beta4 の既定値・`kubeadm config validate`・`kubeadm config images list`（etcd 3.7.0-0）・`etcdctl snapshot` に `save` だけ | 手元で kubeadm v1.37.4・etcd v3.7.4 のバイナリ（公開の sha256 を確認）を実行して確認 |

〔補足〕を付けた点（`br_netfilter`・`overlay`、`ComponentStatus` の非推奨の時期、kubelet 証明書の自動ローテーション、スケジューラーとコントローラーマネージャーのリーダー選出）は、ここでは根拠が足りない。カードにはしない。
