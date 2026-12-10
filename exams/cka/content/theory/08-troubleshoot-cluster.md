---
title: トラブルシューティング（クラスター・ノード・コントロールプレーン・ログと監視）
order: 8
field: トラブルシューティング
desc: ノードとコントロールプレーンの障害の切り分け・kubelet と container runtime・静的 Pod のマニフェスト・証明書と kubeconfig・ノードの圧迫とエビクション・ログ・監視（metrics-server）
---

# トラブルシューティング（クラスター・ノード・コントロールプレーン・ログと監視）

「トラブルシューティング」は公式カリキュラムで最大の **30%**。この章は**クラスター側**（ノード・コントロールプレーン・ログと監視）、次の章は**アプリケーション側**（Pod・Service・ネットワーク）。対象は Kubernetes v1.37（kubeadm で作ったクラスターを前提）。

| カリキュラムの項目（原文の言い換え） | 節 |
| --- | --- |
| クラスターとノードのログを評価する | 5 |
| クラスターコンポーネントの障害をトラブルシュートする | 2・3・4 |
| クラスターとノードの障害を切り分ける〔ノードの異常〕 | 1・2・6 |
| リソース使用量を監視する | 7 |
| コンテナーの出力ストリームを管理する | 5（次章 1 も） |
| アプリケーション障害・サービスのネットワーク | 次章（09-troubleshoot-app） |

---

## 1. 切り分けの基本の順序

**外側から内側へ、症状が出ている層を特定する**。毎回この順で見る。

```bash
kubectl get nodes -o wide                        # ノードは Ready か、バージョン・IP・ランタイム
kubectl get pods -A -o wide | grep -v Running     # Running でない Pod（Completed も出る）
kubectl get events -A --sort-by=.lastTimestamp     # 直近のイベント（Warning に注目）
kubectl get --raw='/readyz?verbose'                # API サーバーの準備状況（個々のチェック）
kubectl cluster-info                               # API サーバーと CoreDNS のアドレス
kubectl cluster-info dump                          # 詳細（量が非常に多い）
```

| まず見るもの | 異常のときの方向 |
| --- | --- |
| `kubectl` がつながらない | API サーバー・kubeconfig・証明書・ネットワーク（3） |
| ノードが `NotReady` | kubelet・container runtime・ネットワーク・ノードの資源（2） |
| コントロールプレーンの Pod が `kube-system` で異常 | 静的 Pod のマニフェスト・証明書・etcd（3・4） |
| Pod が作られない／スケジュールされない | controller-manager・scheduler（3） |
| 特定の Pod だけ | 次章（アプリ側） |

> **`kubectl describe` と `kubectl events`**：`describe` の末尾の Events と、`kubectl events --for pod/<名前>`（v1.37 の kubectl で使える。`--types=Warning`・`--watch` も可）で、**なぜそうなったか**の第一手がかりが得られる。イベントは**既定で約1時間で消える**〔補足〕。

---

## 2. ノードの障害（`NotReady`）

ノードの状態は `kubectl describe node <名前>` の **Conditions** で見る。

| Condition | `True` のとき | 備考 |
| --- | --- | --- |
| `Ready` | 正常（`False`＝kubelet が異常と報告、`Unknown`＝**ノードコントローラーが一定時間ハートビートを受け取れない**） | |
| `MemoryPressure` | メモリ不足 | taint `node.kubernetes.io/memory-pressure` |
| `DiskPressure` | ディスク（nodefs／imagefs）不足 | taint `node.kubernetes.io/disk-pressure` |
| `PIDPressure` | プロセス数の枯渇 | taint `node.kubernetes.io/pid-pressure` |
| `NetworkUnavailable` | ノードのネットワークが未設定（CNI） | taint `node.kubernetes.io/network-unavailable` |

- ノードが到達不能になると、`Ready` が `Unknown` になり、taint **`node.kubernetes.io/unreachable`**（NoExecute と NoSchedule）が付く。`Ready=False` なら `node.kubernetes.io/not-ready`。
- **既定では、`Unknown` にしてから5分待って、Pod の API 経由のエビクションを始める**（Pod に既定で付く tolerationSeconds=300 の考え方と同じ）。ノードの状態を確認する周期は既定で5秒（`--node-monitor-period`）。
- 通常のドレインや停止の状態を示す「ノードのライフサイクルコンディション」（`DrainInProgress`・`Drained`・`MaintenancePlanned` など）が、v1.37 のドキュメントにある〔補足：機能の成熟度は公式で確認〕。

### 2.1 `NotReady` の見方（kubelet から）

```bash
kubectl describe node worker-1                    # Conditions・Taints・Events・容量と割り当て
ssh worker-1                                      # ここから先は対象のノード上で
systemctl status kubelet                          # active (running) か
journalctl -u kubelet --no-pager -n 100           # 直近のログ（-f で追跡、--since "10 min ago"）
systemctl status containerd                       # コンテナーランタイム
crictl ps -a                                      # コンテナーの一覧（停止中も）
```

| 症状（journalctl -u kubelet） | 原因の候補 | 対処 |
| --- | --- | --- |
| kubelet が起動していない（`inactive`／`failed`） | 停止・設定の誤り | `systemctl enable --now kubelet`、`systemctl restart kubelet`。ログで原因を確認 |
| 起動直後に終了を繰り返す | `/var/lib/kubelet/config.yaml` の書式エラー、`cgroupDriver` の不一致、`--config` や kubeconfig のパスの誤り | ログのエラー行。ユニットのドロップイン（`/usr/lib/systemd/system/kubelet.service.d/10-kubeadm.conf` など）を確認 |
| container runtime に接続できない | containerd が停止、ソケットのパス違い | `systemctl status containerd`、`/run/containerd/containerd.sock` の存在、kubelet の `containerRuntimeEndpoint` |
| API サーバーに接続できない | `/etc/kubernetes/kubelet.conf` の `server:` の誤り、ネットワーク、証明書 | kubeconfig を確認、`curl -k https://<apiserver>:6443/healthz` |
| 証明書エラー（`x509: certificate has expired`） | kubelet のクライアント証明書の自動ローテーションの失敗 | 公式の手順（下）で kubelet.conf を作り直す |
| `swap` が有効でエラー | kubelet は既定でスワップがあると起動しない | `swapoff -a` と `/etc/fstab` の修正（`failSwapOn` の設定でも変わる） |
| CNI が未設定（`NetworkPluginNotReady`／`cni plugin not initialized`） | ネットワークアドオンが無い・壊れている | `/etc/cni/net.d/`、`/opt/cni/bin/`、CNI の Pod |

- **kubelet の設定の場所（kubeadm）**：`/var/lib/kubelet/config.yaml`（KubeletConfiguration）・`/var/lib/kubelet/kubeadm-flags.env`（起動フラグ）・`/etc/kubernetes/kubelet.conf`（API サーバーへの接続用 kubeconfig）。設定を直したら **`systemctl daemon-reload`（ユニットを変えたとき）と `systemctl restart kubelet`**。
- kubelet のクライアント証明書のローテーションに失敗したときの公式の復旧：①`/etc/kubernetes/kubelet.conf` と `/var/lib/kubelet/pki/kubelet-client*` を退避・削除 ②コントロールプレーンのノードで `kubeadm kubeconfig user --org system:nodes --client-name system:node:$NODE > kubelet.conf` ③それを失敗したノードの `/etc/kubernetes/kubelet.conf` に置く ④`systemctl restart kubelet`。
- ノードの `Ready` が戻らず調査が長引くとき：`kubectl drain` で退避、`kubectl delete node` ののち `kubeadm reset` と再 join。

### 2.2 ノードへ入れないとき

```bash
kubectl debug node/worker-1 -it --image=busybox   # ホストの名前空間で動く Pod を作る。ホストのファイルシステムは /host
# 中で：ls /host/var/log、 cat /host/var/log/kubelet.log（systemd のノードでは journal が主）
kubectl delete pod node-debugger-worker-1-xxxxx    # 終わったら片付ける（自動では消えない）〔補足〕
```

---

## 3. コントロールプレーンの障害

kubeadm のクラスターでは、**kube-apiserver・kube-controller-manager・kube-scheduler・etcd は静的 Pod**（kubelet が `/etc/kubernetes/manifests/` のマニフェストから直接起動）。`kubectl` が使えなくても、**ノード上の `crictl` とログで調べる**。

```bash
ls /etc/kubernetes/manifests/                      # etcd.yaml kube-apiserver.yaml kube-controller-manager.yaml kube-scheduler.yaml
crictl ps -a | grep -E "kube-apiserver|etcd|scheduler|controller"   # 状態（Running/Exited）
crictl logs <コンテナー ID>                         # 直前の失敗の原因がここに出る（--tail 50）
journalctl -u kubelet --no-pager | grep -i "manifests\|static" | tail   # マニフェストの読み込みエラー
ls /var/log/pods/ /var/log/containers/             # kubectl が使えなくてもログのファイルが読める
```

### 3.1 症状から見る

| 症状 | 原因として疑う箇所 | 確認 |
| --- | --- | --- |
| **`kubectl` が `connection refused`／タイムアウト** | kube-apiserver が止まっている、kubeconfig の `server:` の誤り、ポート 6443 | `crictl ps -a`、`crictl logs`、`ss -tlnp \| grep 6443`、`kubectl config view` の server |
| `The connection to the server ... was refused` | 上と同じ。**マニフェストの誤字で kube-apiserver が起動できない**ことが多い | `/etc/kubernetes/manifests/kube-apiserver.yaml` の引数・パス・イメージ |
| `Unable to connect ... x509: certificate ...` | 証明書の期限切れ・CA の不一致、`KUBECONFIG` が古い | `kubeadm certs check-expiration`、`unset KUBECONFIG`、`/etc/kubernetes/admin.conf` を使う |
| `Pod` を作っても **`Pending` のまま・Events に何も出ない** | **kube-scheduler が止まっている**（スケジューラーが `FailedScheduling` すら出さない） | `kubectl -n kube-system get pods`、scheduler のログ |
| Deployment を作っても **ReplicaSet や Pod が増えない**、`kubectl scale` が反映されない | **kube-controller-manager が止まっている** | `kubectl -n kube-system get pods`、controller-manager のログ |
| API サーバーが起動しない、`etcd` に接続できない | **etcd が止まっている**・証明書・`--etcd-servers` の誤り | `crictl logs`（etcd）、`etcdctl endpoint health` |
| ノードが全部 `NotReady`／Pod が消える | controller-manager のノード管理、ネットワーク、API 側 | |
| 既存のワークロードは動くが、変更ができない | API サーバーや etcd 等の障害（Pod 自体は kubelet が動かしている） | |

- **コントロールプレーンが止まっても、既存の Pod とサービスは動き続ける**（API に依存しないもの）。止まるのは**変更・スケジューリング・自己修復**。

### 3.2 静的 Pod のマニフェストの誤りを直す

kubelet は `staticPodPath`（既定 `/etc/kubernetes/manifests`）を監視し、**ファイルを直せば自動で Pod が作り直される**。`kubectl` から削除や編集はできない（ミラー Pod が見えるだけ）。

よくある誤り：

| 誤りの例 | 症状 |
| --- | --- |
| `kube-apiserver.yaml` の `--etcd-servers`・`--etcd-cafile` などのパスや、`--client-ca-file`・`--tls-cert-file` のパスの誤り | apiserver が `Exited`。`crictl logs` に `no such file or directory` |
| `volumes` の `hostPath` と `volumeMounts` の不一致（証明書のディレクトリ） | 同上 |
| `image:` のタグの誤り（存在しないイメージ） | `crictl ps -a` に出ない。`journalctl -u kubelet` に pull の失敗 |
| 引数の綴り間違い（`--service-cluster-ip-range` など）、YAML のインデント | 起動しない、kubelet が `can't decode` を出す |
| `kube-scheduler.yaml` の `--kubeconfig` のパスの誤り | scheduler が起動しない（Pod が Pending のまま） |
| `command` のコンポーネント名の誤り（`kube-schedulr` など） | コンテナーが `CreateContainerError` |
| `etcd.yaml` の `--data-dir` と、`hostPath` のデータディレクトリの不一致 | etcd の状態が消えたように見える／起動しない |

```bash
vi /etc/kubernetes/manifests/kube-apiserver.yaml     # 直したら保存。kubelet が自動で再起動する（数十秒かかる）
watch crictl ps -a                                    # Running になるまで見る
```

- **修正前にバックアップ**：`cp /etc/kubernetes/manifests/kube-apiserver.yaml /tmp/` のように、**マニフェストのディレクトリの外**に置く（ディレクトリ内に置くと、別の静的 Pod として読み込まれる）。
- 静的 Pod は `kubectl delete pod` しても kubelet がすぐ再作成する。

### 3.3 etcd のトラブル

```bash
# etcd の Pod の中、または証明書を指定して手元から
ETCDCTL_API=3 etcdctl --endpoints=https://127.0.0.1:2379 \
  --cacert=/etc/kubernetes/pki/etcd/ca.crt \
  --cert=/etc/kubernetes/pki/etcd/server.crt \
  --key=/etc/kubernetes/pki/etcd/server.key \
  endpoint health
etcdctl ... endpoint status -w table                  # 前章どおり、リーダー・DB サイズ・RAFT index
etcdctl ... member list -w table
```

- `etcd` が起動しない：`crictl logs` で `permission denied`・`no space left`・証明書のパス・`--data-dir` を見る。データが壊れたら **スナップショットから復元**（01 章の etcd バックアップ／復元）。
- 復元後は `etcd.yaml` の `--data-dir` と `hostPath` を新しいディレクトリに合わせる。

### 3.4 証明書の期限と kubeconfig

```bash
kubeadm certs check-expiration                          # 各証明書の期限（RESIDUAL TIME）。CA は 10 年、その他は 1 年
kubeadm certs renew all                                 # すべて更新（その後、静的 Pod の再起動が必要）
openssl x509 -in /etc/kubernetes/pki/apiserver.crt -noout -dates -subject -ext subjectAltName
kubectl config view --minify                            # 現在の context の cluster・user・server
kubectl config get-contexts
export KUBECONFIG=/etc/kubernetes/admin.conf
```

- `kubeadm certs renew` の後は、**コントロールプレーンの静的 Pod を再起動**（マニフェストを一度外に移して戻す、または kubelet を再起動）して新しい証明書を読ませる。
- 証明書の SAN にアクセス先の IP・ホスト名が無いと `x509: certificate is valid for ..., not <アドレス>`。
- `x509: certificate signed by unknown authority`：kubeconfig の CA が違う（古い kubeconfig、`KUBECONFIG` の環境変数）。

---

## 4. アドオンの障害（CoreDNS・kube-proxy・CNI）

| コンポーネント | 異常の症状 | 確認 |
| --- | --- | --- |
| **CNI** | ノードが `NotReady`、Pod が `ContainerCreating` のまま（`failed to set up sandbox container ... network`）、Pod 間通信ができない | CNI の DaemonSet（`kube-system` など）、`/etc/cni/net.d/`、kubelet ログ |
| **CoreDNS** | 名前解決の失敗（`could not resolve host`）。**CNI を入れる前は `Pending` が正常** | `kubectl -n kube-system get pods -l k8s-app=kube-dns`、ログ、`dnsutils` での `nslookup`（05 章） |
| **kube-proxy** | Service の ClusterIP／NodePort に届かない（Pod の IP には届く） | `kubectl -n kube-system get ds kube-proxy`、ログ、`iptables-save \| grep <サービス名>`（05 章） |
| **metrics-server** | `kubectl top` が `Metrics API not available` | 7 |

- kubeadm で `kubeadm init` 直後に CoreDNS が `Pending` なのは**正常**。ネットワークアドオン（CNI）を入れてから動き出す。
- CNI のあとも Pod が `RunContainerError`／`CrashLoopBackOff` のときは、ネットワークアドオン自体が壊れている可能性（RBAC の不足やバージョン）。
- `kube-proxy` が無い／別の実装で置き換えられている（Cilium など）クラスターもある〔補足〕。

---

## 5. ログ

### 5.1 どこに何があるか

| 対象 | 見る場所 |
| --- | --- |
| コンテナー（アプリ） | `kubectl logs`。ノード上では `/var/log/pods/<名前空間>_<Pod 名>_<UID>/<コンテナー名>/` と `/var/log/containers/` のリンク |
| 静的 Pod（コントロールプレーン） | `kubectl logs -n kube-system <Pod 名>`、API が使えなければ `crictl logs`、`/var/log/pods/` |
| kubelet・containerd | **systemd のノードでは `journalctl -u kubelet`／`-u containerd`**（ログファイルではない） |
| イベント | `kubectl get events`、`kubectl events` |
| 監査ログ | API サーバーの `--audit-log-path` と `--audit-policy-file` で有効化 |

- systemd を使わないノードでは、kubelet や kube-proxy のログは `/var/log` の `.log` ファイルに出る（ドキュメントにある場所：`/var/log/kubelet.log`・`/var/log/kube-proxy.log`・`/var/log/kube-apiserver.log` など。**kubeadm の systemd 環境では journal が主**）。
- **コンテナーのログの回転は kubelet が行う**：`containerLogMaxSize`（既定 **10Mi**）と `containerLogMaxFiles`（既定 **5**）。`kubectl logs` で読めるのは**最新のファイルだけ**。
- コンテナーのログは、**標準出力と標準エラーに書かれたもの**のみが対象。ファイルに書くアプリは、サイドカーで標準出力に流す。

### 5.2 `kubectl logs` のオプション

```bash
kubectl logs web-1                            # 単一コンテナーの Pod
kubectl logs web-1 -c sidecar                 # コンテナーを指定
kubectl logs web-1 --all-containers --prefix  # 全コンテナー（init を含む）、行頭にコンテナー名
kubectl logs web-1 --previous                 # 1つ前のインスタンス（再起動して消えたクラッシュ直前のログ）。-p
kubectl logs web-1 -f --tail=50 --since=10m --timestamps
kubectl logs -l app=web --max-log-requests=10 --tail=20   # ラベルで複数 Pod（既定の同時取得は 5）
kubectl logs deploy/web                       # Deployment の（いずれかの）Pod
kubectl logs web-1 --limit-bytes=1024         # 先頭 1KiB だけ
```

> **クラッシュを繰り返す Pod は `--previous`**。現在のコンテナーは起動直後でログが空のことが多い。

- 終了理由は `kubectl get pod web-1 -o jsonpath='{.status.containerStatuses[0].lastState.terminated}'`（`reason`・`exitCode`）。`terminationMessagePath`（既定 `/dev/termination-log`）に書いた内容も `describe` に出る。`terminationMessagePolicy: FallbackToLogsOnError` で、ログの最後を終了メッセージに使える。

### 5.3 crictl

kubectl が使えないとき・ノード側の確認で使う CRI のクライアント。`/etc/crictl.yaml` に `runtime-endpoint: unix:///var/run/containerd/containerd.sock` を書くと毎回指定しなくてよい（未設定だと既知のソケットを順に試す）。

| コマンド | 用途 |
| --- | --- |
| `crictl pods`（`--name`・`--label`） | Pod サンドボックスの一覧 |
| `crictl ps -a` | コンテナーの一覧（停止中を含む） |
| `crictl logs <ID>` | コンテナーのログ（`--tail`） |
| `crictl images` | イメージの一覧 |
| `crictl inspect <ID>` / `crictl inspectp <Pod ID>` | 詳細 |
| `crictl exec -it <ID> sh` | コンテナーの中でコマンド |
| `crictl stats` | 資源の使用量 |

- `crictl` は**ノード上**で、通常 root で使う。Docker の `docker ps` の代わり（dockershim は削除済みで、containerd や CRI-O を使う）。

---

## 6. ノードの資源不足とエビクション

kubelet は、ノードの資源が閾値を下回ると、**Pod を終了させて資源を回復**する（ノード圧迫によるエビクション）。API 経由のエビクション（drain・PDB の対象）とは別物。

| 既定のハード閾値（Linux） | 対応する Condition |
| --- | --- |
| `memory.available < 100Mi` | `MemoryPressure` |
| `nodefs.available < 10%` | `DiskPressure` |
| `imagefs.available < 15%` | `DiskPressure` |
| `nodefs.inodesFree < 5%` | `DiskPressure` |

- ハード閾値を下回ると、猶予なしで Pod を終了する。**ソフト閾値**（`evictionSoft` と `evictionSoftGracePeriod`）は猶予期間つき。
- 圧迫中のノードには taint が付き、新しい Pod が配置されにくくなる。エビクションされた Pod は `Failed`（理由 `Evicted`）で残る（`kubectl delete pod` で整理）。
- **どの Pod から追い出すか**は、requests を超えて使っている度合い・Pod の優先度・QoS を考慮する（BestEffort や requests 超過の Burstable から）。
- メモリの限界を超えたコンテナーは **OOMKilled**（`exitCode: 137`）：ノードの圧迫とは別に、コンテナーの `limits.memory` による。次章の表を参照。
- ディスクが埋まる主因：ログ（`/var/log/pods`）、イメージ（`crictl images`／`crictl rmi --prune`）、`emptyDir`、コンテナーの書き込み層。

```bash
kubectl describe node worker-1 | grep -A8 "Conditions\|Allocated resources"
kubectl get pods -A --field-selector=status.phase=Failed      # Evicted の Pod
df -h /var/lib/kubelet /var/lib/containerd                    # ノード上で
```

---

## 7. リソース使用量の監視

- **Metrics Server** が、kubelet から CPU とメモリの使用量を集めて **Metrics API**（`metrics.k8s.io`）に出す。**`kubectl top` と HPA の元データ**。**kubeadm は既定では入れない**ので、導入が必要（公式のマニフェストか Helm）。
- Metrics Server は**短期の現在値だけ**を持つ監視用ではなく、履歴・アラートは Prometheus などの別のものを使う。

```bash
kubectl top nodes                                   # ノードの CPU（コア数 m）・メモリ
kubectl top pods -A --sort-by=memory                # Pod の使用量（--sort-by=cpu|memory）
kubectl top pod web-1 --containers                  # コンテナーごと
kubectl get apiservice v1beta1.metrics.k8s.io       # AVAILABLE が True か
kubectl get --raw "/apis/metrics.k8s.io/v1/nodes"   # Metrics API を直接
```

| 症状 | 原因 | 対処 |
| --- | --- | --- |
| `error: Metrics API not available` | metrics-server が無い・動いていない・APIService が Available でない | `kubectl -n kube-system get deploy metrics-server`、`describe apiservice v1beta1.metrics.k8s.io` |
| metrics-server のログに `x509: certificate signed by unknown authority`（`x509: cannot validate certificate for <IP>`） | **kubeadm の kubelet は自己署名の提供用証明書**を使う | 検証用は `--kubelet-insecure-tls`（**本番は非推奨**）。正規にはkubelet の提供用証明書を CSR で署名（`serverTLSBootstrap: true`） |
| 値が `<unknown>` | 起動直後でまだ収集されていない、HPA の対象に requests が無い | 少し待つ。requests を設定 |

> **`kubectl top` の値は、`kubectl describe node` の `Allocated resources`（requests の合計）とは別物**：前者は**実際の使用量**、後者は**予約量**。

---

## 8. 症状 → 見る場所 → 原因 → 対処（クラスター側の早見表）

| 症状 | 見る場所 | 原因 | 対処 |
| --- | --- | --- | --- |
| `kubectl` が応答しない | `crictl ps -a`、`crictl logs`、`ss -tlnp` | kube-apiserver 停止（マニフェストの誤り・etcd 接続・証明書） | `/etc/kubernetes/manifests/kube-apiserver.yaml` を直す |
| ノードが `NotReady` | `describe node`、`journalctl -u kubelet`、`systemctl status containerd` | kubelet 停止・設定の誤り・runtime 停止・CNI・証明書 | 起動・設定修正・再起動 |
| Pod が `Pending` でイベントなし | `kubectl -n kube-system get pods`、scheduler のログ | kube-scheduler 停止 | `kube-scheduler.yaml` を直す |
| ReplicaSet が Pod を作らない | controller-manager のログ | kube-controller-manager 停止 | `kube-controller-manager.yaml` を直す |
| 証明書エラー | `kubeadm certs check-expiration`、`kubectl config view` | 期限切れ・CA 不一致・SAN 不足 | `kubeadm certs renew`、kubeconfig の入れ替え |
| etcd 異常 | `etcdctl endpoint health`、`crictl logs`（etcd） | 証明書パス・ディスク・データ破損 | 修正または snapshot から復元 |
| `kubectl top` が失敗 | `get apiservice`、metrics-server のログ | metrics-server 無し／x509 | 導入、`--kubelet-insecure-tls`（検証） |
| ノードのディスクが満杯 | `df -h`、`crictl images` | ログ・イメージ・`emptyDir` | 不要物の整理、ログの回転設定 |
| `Evicted` の Pod | `describe pod` の理由 | ノード圧迫 | 原因の資源を回復。Pod の requests を見直す |
| Pod が `ContainerCreating`（network） | kubelet ログ、`/etc/cni/net.d` | CNI の障害 | CNI の Pod を直す |

---

## 9. 事実 → URL（v1.37）

| 事実 | URL |
| --- | --- |
| クラスターのデバッグ（ノードの一覧・`describe node`・ログの場所・障害のシナリオ・`kubectl cluster-info dump`） | https://kubernetes.io/docs/tasks/debug/debug-cluster/ |
| kubeadm のトラブルシューティング（`kubeadm init` が止まる・`crictl` の使用・CoreDNS が `Pending`・TLS 証明書エラー・kubelet の証明書ローテーション失敗の復旧手順・metrics-server と自己署名証明書） | https://kubernetes.io/docs/setup/production-environment/tools/kubeadm/troubleshooting-kubeadm/ |
| `crictl` の設定（`/etc/crictl.yaml`・`runtime-endpoint`）とコマンド | https://kubernetes.io/docs/tasks/debug/debug-cluster/crictl/ |
| `kubectl debug node/<名前>`（ホストが `/host`） | https://kubernetes.io/docs/tasks/debug/debug-cluster/kubectl-node-debug/ |
| ノードの状態と Conditions・ノードコントローラーの待ち時間（5分）・監視周期（5秒） | https://kubernetes.io/docs/concepts/architecture/nodes/ |
| taint `node.kubernetes.io/not-ready`・`unreachable`・`memory-pressure` など | https://kubernetes.io/docs/concepts/scheduling-eviction/taint-and-toleration/ |
| ノード圧迫によるエビクション（既定の閾値） | https://kubernetes.io/docs/concepts/scheduling-eviction/node-pressure-eviction/ |
| ノードのライフサイクルコンディション | https://kubernetes.io/docs/reference/node/node-lifecycle-conditions/ |
| ログの回転（`containerLogMaxSize` 既定 10Mi・`containerLogMaxFiles` 既定 5）・`/var/log/pods`・`kubectl logs --previous` | https://kubernetes.io/docs/concepts/cluster-administration/logging/ |
| システムコンポーネントのログ（systemd では journald） | https://kubernetes.io/docs/concepts/cluster-administration/system-logs/ |
| リソースメトリクスパイプライン（Metrics API・metrics-server・`kubectl top`） | https://kubernetes.io/docs/tasks/debug/debug-cluster/resource-metrics-pipeline/ |
| `kubectl logs`・`events`・`debug`・`top` のオプション | 手元の kubectl v1.37.4 の `--help` で確認 |
| `kubeadm certs check-expiration`・`renew` | 01 章で kubeadm v1.37 の `--help` と公式を確認 |

〔補足〕を付けた点（イベントの保持期間、`kubectl debug node` の Pod の後始末、ノードのライフサイクルコンディションの成熟度、kube-proxy の置き換え）は、カードにしない。**コンポーネントが止まったときの「何が起きるか」の整理**（scheduler 停止で Pending、controller-manager 停止でレプリカが増えない）は、各コンポーネントの役割（01 章）からの帰結で、公式のドキュメントの「障害のシナリオ」と整合する。
