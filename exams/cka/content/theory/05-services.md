---
title: サービスとネットワーク（Pod 間の通信・Service・EndpointSlice・kube-proxy・CoreDNS）
order: 5
field: サービスとネットワーク
desc: Kubernetes のネットワークモデル・Service の4種類（ClusterIP／NodePort／LoadBalancer／ExternalName）とヘッドレス・EndpointSlice・kube-proxy のモード・Pod と Service の DNS・CoreDNS の設定とデバッグ
---

# サービスとネットワーク（Pod 間の通信・Service・EndpointSlice・kube-proxy・CoreDNS）

「サービスとネットワーク」は公式カリキュラムで **20%**（PDF では "Servicing and Networking" と綴られているが、販売ページの "Services & Networking" の誤植と見なす）。本章は前半で、**Pod 間の接続・Service・DNS** を扱う。Ingress・Gateway API・NetworkPolicy は次章（06-ingress-policy）。対象は Kubernetes v1.37。

| カリキュラムの項目（原文の言い換え） | 節 |
| --- | --- |
| Pod 間の接続を理解する | 1 |
| ClusterIP・NodePort・LoadBalancer の Service タイプとエンドポイントを使う | 2・3・4 |
| CoreDNS を理解して使う | 6・7 |
| ネットワークポリシーを定義して適用する／Gateway API／Ingress | 次章（06-ingress-policy） |

---

## 1. Kubernetes のネットワークモデル

Kubernetes は、次の4つの規則が成り立つネットワークを前提にする（実装は CNI プラグインが提供する）。

| 通信 | 規則 |
| --- | --- |
| コンテナー ↔ 同じ Pod のコンテナー | **同じネットワーク名前空間を共有**する。互いに `localhost` で通信する（ポートは Pod 内で重複できない） |
| Pod ↔ Pod（同じノード・別のノード） | **NAT なし**で、Pod の IP アドレスで直接通信できる |
| ノード ↔ Pod | NAT なしで通信できる |
| Pod ↔ Service | Service の**仮想 IP**（ClusterIP）を介する。実体は kube-proxy が各ノードに作る転送ルール |

- **Pod の IP は Pod ごとに一意で、Pod が作り直されると変わる**。だから Pod を直接ではなく、Service 経由で参照する。
- アドレス空間は3つ：**ノードのネットワーク**・**Pod の CIDR**（CNI が割り当て。kubeadm の `--pod-network-cidr`）・**Service の CIDR**（kubeadm の既定は `10.96.0.0/12`＝`kubeadm init --service-cidr`。kube-apiserver 側のフラグは `--service-cluster-ip-range`）。互いに重ならないこと。
- Pod ネットワークは **CNI プラグイン**が作る。CNI が入っていない（または壊れた）ノードは `NotReady`、Pod は `ContainerCreating` のまま止まる。

```bash
kubectl get pods -o wide                       # Pod の IP とノード
kubectl exec -it <pod> -- sh                   # Pod の中から疎通を確認
kubectl exec <pod> -- wget -qO- -T 3 http://<別の Pod の IP>:80
kubectl run tmp --rm -it --restart=Never --image=busybox:1.37 -- sh     # 使い捨ての調査用 Pod
kubectl get nodes -o jsonpath='{range .items[*]}{.metadata.name}{"\t"}{.spec.podCIDR}{"\n"}{end}'   # ノードの Pod CIDR
```

---

## 2. Service の基本

**Service は、ラベルセレクターで選んだ Pod の集合に、安定した仮想 IP と DNS 名を与える**。Pod が増減・入れ替わっても、Service の宛先は自動で追従する。

```yaml
apiVersion: v1
kind: Service
metadata:
  name: web
spec:
  selector:
    app: web              # このラベルを持つ Pod が宛先
  ports:
  - name: http
    port: 80              # Service が待ち受けるポート
    targetPort: 8080      # Pod 側のポート（番号か、Pod で付けたポート名）
    protocol: TCP
```

- 宛先は**Service のセレクターに合い、かつ Ready の Pod だけ**。Pod が readiness プローブに失敗すると宛先から外れる。
- `targetPort` を省略すると `port` と同じになる。Pod の `ports[].name` を指定すると、Pod ごとに別の番号でも使える。
- `ports` が複数ある場合は、各ポートに `name` が必須。
- **セレクターを書かない Service**もある（外部の DB を指すときなど）。その場合は EndpointSlice を手で作る（4 節）。

### 2.1 雛形の作り方

```bash
kubectl expose deployment web --port=80 --target-port=8080                  # Deployment のセレクターを引き継ぐ。タイプは既定 ClusterIP
kubectl expose deployment web --port=80 --type=NodePort --name=web-np
kubectl expose pod nginx --port=80 --name=nginx-svc
kubectl create service clusterip web --tcp=80:8080                          # セレクターは app=web になる
kubectl create service nodeport web --tcp=80:8080 --node-port=30080
kubectl create service clusterip db --clusterip=None --tcp=5432            # ヘッドレス
kubectl create service externalname ext --external-name=db.example.com
```

`kubectl create service nodeport web --tcp=80:8080 --node-port=30080 --dry-run=client -o yaml` の実際の出力（kubectl v1.37.4）は次のとおり。ポートの名前が自動で `80-8080` になり、セレクターは `app: web` になる。

```yaml
apiVersion: v1
kind: Service
metadata:
  labels:
    app: web
  name: web
spec:
  ports:
  - name: 80-8080
    nodePort: 30080
    port: 80
    protocol: TCP
    targetPort: 8080
  selector:
    app: web
  type: NodePort
status:
  loadBalancer: {}
```

> **引っかけ**：`kubectl create service` は**セレクターを `app=<名前>` で固定**する。Pod のラベルが違うなら、`kubectl expose`（元のリソースのセレクターを使う）か、YAML を編集する。`kubectl expose` は対象の Deployment などを API サーバーで引くので、事前に存在していること。

### 2.2 確認

```bash
kubectl get svc web -o wide                                     # CLUSTER-IP・PORT(S)・SELECTOR
kubectl describe svc web                                        # Endpoints（接続先 Pod の IP:ポート）
kubectl get endpointslices -l kubernetes.io/service-name=web    # 宛先の実体
kubectl get pods -l app=web -o wide                             # セレクターに合う Pod の一覧と照合
kubectl port-forward svc/web 8080:80                            # 手元から Service に接続して試す
```

**`Endpoints: <none>` は、セレクターに合う Ready の Pod が1つも無い**ということ。原因は、セレクターのタイプミス・Pod のラベル違い・名前空間の違い・Pod が Ready でない、のいずれか（トラブルシューティングの章）。

---

## 3. Service のタイプ

| タイプ | どこから届くか | 仕組み | 用途 |
| --- | --- | --- | --- |
| **ClusterIP**（既定） | クラスター内だけ | 仮想 IP（クラスターの Service CIDR から払い出す） | 内部サービス |
| **NodePort** | クラスターの**全ノードの IP:NodePort** | ClusterIP に加えて、全ノードで同じポート（既定 **30000〜32767**）を開く | 簡易な外部公開、LB の背後 |
| **LoadBalancer** | 外部のロードバランサーの IP | NodePort ＋ クラウド／実装が LB を作って外部 IP を割り当てる（`EXTERNAL-IP`） | 本番の外部公開 |
| **ExternalName** | クラスター内の DNS 名 | **CNAME を返すだけ**（プロキシも仮想 IP も無い） | 外部の名前に別名を付ける |
| **ヘッドレス**（`clusterIP: None`） | クラスター内 | **仮想 IP を持たず**、DNS が Pod の IP を直接返す | StatefulSet・クライアント側の負荷分散 |

```yaml
apiVersion: v1
kind: Service
metadata:
  name: web-nodeport
spec:
  type: NodePort
  selector:
    app: web
  ports:
  - port: 80
    targetPort: 8080
    nodePort: 30080          # 省略すると 30000〜32767 から自動で割り当て
---
apiVersion: v1
kind: Service
metadata:
  name: web-lb
spec:
  type: LoadBalancer
  selector:
    app: web
  ports:
  - port: 80
    targetPort: 8080
  externalTrafficPolicy: Local    # 送信元 IP を保つ（ノード上の Pod にだけ流す）
---
apiVersion: v1
kind: Service
metadata:
  name: db
spec:
  clusterIP: None                 # ヘッドレス
  selector:
    app: db
  ports:
  - port: 5432
---
apiVersion: v1
kind: Service
metadata:
  name: external-db
spec:
  type: ExternalName
  externalName: db.example.com
```

- **LoadBalancer は、実装（クラウドのコントローラーや MetalLB など）が無いと `EXTERNAL-IP` が `<pending>` のまま**。kubeadm だけの環境では自動では作られない。
- **NodePort の範囲は kube-apiserver の `--service-node-port-range`**（既定 30000〜32767）。範囲外は拒否される。NodePort は ClusterIP も持つ。
- `externalTrafficPolicy`：`Cluster`（既定）は他ノードにも転送（送信元 IP が変わる）、`Local` はそのノード上の Pod にだけ流し、**送信元 IP を保つ**が、Pod が無いノードでは失敗する。`internalTrafficPolicy: Local` はクラスター内の通信を同じノードの Pod に限る。
- `sessionAffinity: ClientIP` で、同じクライアントを同じ Pod に固定できる（既定の保持時間は 10800 秒＝3 時間）。
- **`externalIPs` は v1.36 で非推奨**。外部公開には LoadBalancer か Gateway API を使う。
- `trafficDistribution`（v1.33 で安定版）：同じゾーン／ノードのエンドポイントを優先するヒント。値は `PreferSameZone`・`PreferSameNode`、`PreferClose` は `PreferSameZone` の古い別名（非推奨）。

> **引っかけ**：ClusterIP の IP に `ping` が通らないのは正常。仮想 IP は ICMP に応答せず、**Service のポート宛ての TCP/UDP だけ**が転送される。

### 3.1 タイプの比較（取り違えやすい）

| 観点 | ClusterIP | NodePort | LoadBalancer |
| --- | --- | --- | --- |
| 外部から届く | いいえ | はい（ノード IP:ポート） | はい（外部 IP） |
| ClusterIP を持つか | はい | はい | はい |
| NodePort を持つか | いいえ | はい | 通常はい（`allocateLoadBalancerNodePorts` で省ける） |
| 追加で必要なもの | なし | ノードに外から届く経路・ファイアウォール | LB を作る実装 |
| 関係 | 基本 | ClusterIP を**含む** | NodePort を**含む**（入れ子の関係） |

---

## 4. EndpointSlice（宛先の実体）

Service の宛先（IP:ポートの一覧）を持つのが **EndpointSlice**（`discovery.k8s.io/v1`）。**EndpointSlice コントローラーが、セレクターに合う Pod から自動で作る**（Service 1つに複数のスライスができうる）。

- **旧 API の `Endpoints` は v1.33 で非推奨**。`kubectl get endpoints` はまだ動くが、確認は **`kubectl get endpointslices`** を使う。
- スライスには、各エンドポイントの `ready`・`serving`・`terminating` の条件、ノード名、ゾーンが載る。
- Service の名前はラベル `kubernetes.io/service-name` で結び付く。

セレクターの無い Service で、外部の宛先を手動で与える例：

```yaml
apiVersion: v1
kind: Service
metadata:
  name: legacy-db
spec:
  ports:
  - name: pg
    port: 5432
---
apiVersion: discovery.k8s.io/v1
kind: EndpointSlice
metadata:
  name: legacy-db-1
  labels:
    kubernetes.io/service-name: legacy-db
addressType: IPv4
ports:
- name: pg
  port: 5432
  protocol: TCP
endpoints:
- addresses:
  - 192.0.2.10
```

---

## 5. kube-proxy（Service を実現する）

kube-proxy は各ノードで動き（kubeadm では DaemonSet）、API サーバーから Service と EndpointSlice を監視して、**ClusterIP・NodePort 宛てのパケットを Pod に転送するルール**をノードに書く。**kube-proxy 自身がパケットを中継するわけではない**。

| モード | 仕組み | v1.37 での状態 |
| --- | --- | --- |
| `iptables`（Linux の既定） | netfilter の iptables ルール。Pod はランダムに近い選択 | **v1.37 の既定** |
| `ipvs` | カーネルの IPVS。多数の Service で高速 | **v1.35 で非推奨**。v1.40 から既定で無効（`KubeProxyIPVS` フィーチャーゲートが既定 false になり、再び有効にもできる）、v1.43 で削除予定（公式ドキュメントと KEP-5495 の計画） |
| `nftables` | nftables ルール | 利用できる。将来の既定の候補（今後の版で既定が `nftables` に変わる予定と明記） |
| `kernelspace` | Windows 用 | — |

- 設定は `kube-system` の ConfigMap **`kube-proxy`**（`config.conf` の `mode`）。変更後は kube-proxy の DaemonSet を再起動：`kubectl -n kube-system rollout restart ds kube-proxy`。
- `kubectl -n kube-system logs ds/kube-proxy` のログに使用中のモードが出る〔補足〕。
- ノードで `sudo iptables-save | grep <サービス名>`（iptables モード）でルールを確認できる。
- kube-proxy が動かない・落ちていると、**ClusterIP 宛ての通信が通らない**（Pod の IP 直接なら通る）。切り分けに使える事実。
- kube-proxy を持たない CNI（Cilium の置き換えモードなど）もある〔補足〕。

---

## 6. DNS：Service と Pod の名前

クラスターの DNS（既定は **CoreDNS**）が、Service と Pod に名前を付ける。クラスタードメインの既定は `cluster.local`。

| 対象 | 名前 | 返すもの |
| --- | --- | --- |
| Service（ClusterIP） | `<service>.<namespace>.svc.cluster.local` | ClusterIP |
| ヘッドレス Service | 同じ名前 | **Ready な Pod の IP の一覧** |
| StatefulSet の Pod（ヘッドレス経由） | `<pod>.<service>.<namespace>.svc.cluster.local`（例 `db-0.db.dev.svc.cluster.local`） | その Pod の IP |
| Pod（IP から） | `<IP のドットをハイフンに>.<namespace>.pod.cluster.local`（例 `10-244-1-5.dev.pod.cluster.local`） | Pod の IP |
| ExternalName Service | `<service>.<namespace>.svc.cluster.local` | CNAME |
| SRV レコード | `_<ポート名>._<プロトコル>.<service>.<namespace>.svc.cluster.local` | ポート番号とホスト名 |

- **同じ名前空間の中なら短い名前**（`web`）で届く。**別の名前空間なら `web.dev`**（または `web.dev.svc`）まで書く。
- Pod の `/etc/resolv.conf`（kubelet が作る）には、ネームサーバー（**`kube-dns` Service の ClusterIP**）と、`search <ns>.svc.cluster.local svc.cluster.local cluster.local` と `options ndots:5` が入る。**ドットが5個未満の名前は、search ドメインを順に付けて試す**ため、短い名前が引ける（外部の名前の解決が遅くなる原因にもなる）。
- Pod の `dnsPolicy`：

| `dnsPolicy` | 動作 |
| --- | --- |
| `ClusterFirst`（**既定**） | クラスターのドメインに合わない問い合わせは、ノード由来の上流へ転送 |
| `Default` | **ノードの `resolv.conf` を継承**（名前に反して既定ではない） |
| `ClusterFirstWithHostNet` | `hostNetwork: true` の Pod で、クラスター DNS を使いたいとき（`hostNetwork` の Pod が `ClusterFirst` のままだと `Default` と同じ動きになる） |
| `None` | Kubernetes は DNS を設定しない。`dnsConfig` で全部を指定 |

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: custom-dns
spec:
  dnsPolicy: None
  dnsConfig:
    nameservers:
    - 192.0.2.53              # 最大 3 つ
    searches:
    - ns1.svc.cluster.local
    options:
    - name: ndots
      value: "2"
  containers:
  - name: app
    image: busybox:1.37
    command: ["sleep", "3600"]
```

名前の引き方の確認：

```bash
kubectl apply -f https://k8s.io/examples/admin/dns/dnsutils.yaml     # 公式の調査用 Pod（イメージは agnhost:2.39。nslookup が入っている）
kubectl exec -it dnsutils -- nslookup kubernetes.default
kubectl exec -it dnsutils -- cat /etc/resolv.conf
kubectl exec -it dnsutils -- nslookup web.dev
```

---

## 7. CoreDNS

CoreDNS は `kube-system` の **Deployment**（kubeadm は既定で 2 レプリカ〔補足〕）で、**`kube-dns` という名前の Service**（ClusterIP は Service CIDR の 10 番目のアドレス。既定なら `10.96.0.10`〔補足〕）の背後で動く。Pod のラベルは `k8s-app=kube-dns`。**Service の名前が `kube-dns` なのは歴史的な理由で、実体は CoreDNS**。

設定は ConfigMap **`coredns`**（`kube-system`）の `Corefile`：

```text
.:53 {
    errors
    health {
        lameduck 5s
    }
    ready
    kubernetes cluster.local in-addr.arpa ip6.arpa {
        pods insecure
        fallthrough in-addr.arpa ip6.arpa
        ttl 30
    }
    prometheus :9153
    forward . /etc/resolv.conf
    cache 30
    loop
    reload
    loadbalance
}
```

| プラグイン | 役割 |
| --- | --- |
| `kubernetes` | **クラスターのドメイン（`cluster.local`）の名前**を、API サーバーの情報から答える。`pods insecure` は Pod の IP 形式の名前を、確認なしで返す |
| `forward . /etc/resolv.conf` | クラスター外の名前を、**ノードの `/etc/resolv.conf` のネームサーバー**へ転送（別のアドレスにも変えられる） |
| `cache 30` | 回答を 30 秒キャッシュ |
| `loop` | 転送のループを検出して CoreDNS を止める |
| `reload` | ConfigMap の変更を自動で再読み込み（数分かかることがある） |
| `health`（8080）・`ready`（8181）・`prometheus`（9153） | ヘルスチェックと準備確認・メトリクス |
| `errors`・`loadbalance` | エラーのログ・A/AAAA のラウンドロビン |

**特定のドメインだけ別の DNS に転送する（スタブドメイン）**：Corefile にサーバーブロックを足す。

```text
consul.local:53 {
    errors
    cache 30
    forward . 10.150.0.1
}
```

**上流のネームサーバーを変える**：`forward . 172.16.0.1` のように書き換える。

```bash
kubectl -n kube-system get configmap coredns -o yaml            # 現在の設定
kubectl -n kube-system edit configmap coredns                   # 編集（reload が拾う。反映が遅ければ Deployment を再起動）
kubectl -n kube-system rollout restart deployment coredns
```

> **引っかけ**：CoreDNS は、スタブドメインやネームサーバーに **FQDN（`ns.foo.com`）を使えない**（IP アドレスで書く）。

### 7.1 DNS の切り分け手順（上から順に）

1. **Pod の `/etc/resolv.conf`** の `nameserver` が `kube-dns` Service の ClusterIP と一致するか。
2. **CoreDNS の Pod が Running か**：`kubectl get pods -n kube-system -l k8s-app=kube-dns`。
3. **ログ**：`kubectl logs -n kube-system -l k8s-app=kube-dns`（`loop` の検出や `SERVFAIL`・転送先への接続失敗が出る）。
4. **Service があるか**：`kubectl get svc -n kube-system`（`kube-dns`）。
5. **エンドポイントが公開されているか**：`kubectl get endpointslice -l kubernetes.io/service-name=kube-dns -n kube-system`。
6. **Corefile の `kubernetes` プラグイン**が有効か。`kubectl describe clusterrole system:coredns` で、CoreDNS の ServiceAccount が Service・EndpointSlice・Namespace を読める権限を持つか。
7. **名前空間が合っているか**：別の名前空間の Service は `<service>.<namespace>` で引く。
8. CNI が壊れていて **Pod から CoreDNS に届かない**場合（`nslookup` がタイムアウトする）は、CoreDNS ではなくネットワークの問題。Pod の IP 同士で疎通するかを確かめる。

- **ループ**：ノードの `/etc/resolv.conf` が `127.0.0.53`（systemd-resolved）を指していると、CoreDNS が自分自身へ転送してループし、`loop` プラグインが CoreDNS を止める。対処は、kubelet の `--resolv-conf` で実際の上流が書かれたファイル（`/run/systemd/resolve/resolv.conf`）を指すか、Corefile の `forward` に直接アドレスを書く。
- DNS を落とすと**ほぼ全部の通信が名前で失敗する**ので、試験の障害問題では早めに疑う。

---

## 8. まとめ：よく混同する点

| 比べるもの | 違い |
| --- | --- |
| `port`・`targetPort`・`nodePort` | Service が待ち受ける／Pod が待ち受ける／全ノードで開く（30000〜32767） |
| ClusterIP と ヘッドレス | 仮想 IP を持つ／持たず DNS が Pod の IP を直接返す |
| ExternalName と他の Service | セレクターもプロキシも無い。CNAME を返すだけ |
| Endpoints と EndpointSlice | 旧 API（v1.33 で非推奨）／現行 API |
| kube-proxy と CNI | Service の転送ルールを作る／Pod 間の通信を作る |
| `kube-dns` と CoreDNS | Service の名前（歴史的）／その背後のソフトウェア |
| `ClusterFirst` と `Default` | クラスター DNS 優先（既定）／ノードの resolv.conf を継承 |
| 短い名前と FQDN | 同じ名前空間は短い名前でよい。別の名前空間は `<svc>.<ns>` 以上 |

---

## 9. 事実 → URL（v1.37）

| 事実 | URL |
| --- | --- |
| Service のタイプ・NodePort の範囲 30000〜32767（`--service-node-port-range`）・ExternalName・ヘッドレス・`externalTrafficPolicy`・`externalIPs` は v1.36 で非推奨・Endpoints は v1.33 で非推奨・`trafficDistribution` | https://kubernetes.io/docs/concepts/services-networking/service/ |
| kube-proxy のモード（v1.37 の既定は `iptables`、`ipvs` は v1.35 で非推奨）・セッションアフィニティの既定 10800 秒 | https://kubernetes.io/docs/reference/networking/virtual-ips/ 、ipvs の廃止日程は https://github.com/kubernetes/enhancements/blob/master/keps/sig-network/5495-deprecate-ipvs-mode-in-kube-proxy/README.md |
| EndpointSlice | https://kubernetes.io/docs/concepts/services-networking/endpoint-slices/ |
| Service と Pod の DNS 名・`dnsPolicy`・`dnsConfig`・`ndots:5` | https://kubernetes.io/docs/concepts/services-networking/dns-pod-service/ |
| DNS の切り分け手順（`dnsutils`・`k8s-app=kube-dns`・`system:coredns` の権限・ループ） | https://kubernetes.io/docs/tasks/administer-cluster/dns-debugging-resolution/ |
| Corefile の例とスタブドメイン・上流ネームサーバー・FQDN 不可 | https://kubernetes.io/docs/tasks/administer-cluster/dns-custom-nameservers/ |
| CoreDNS の概要 | https://kubernetes.io/docs/tasks/administer-cluster/coredns/ |
| kubeadm の Service CIDR の既定 `10.96.0.0/12`（`--service-cidr`） | https://kubernetes.io/docs/setup/production-environment/tools/kubeadm/kubelet-integration/ |
| ネットワークモデル（Pod 間 NAT なし） | https://kubernetes.io/docs/concepts/services-networking/ |
| ServiceTrafficDistribution は v1.33 で安定版 | https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/ |
| `kubectl create service`・`kubectl expose` の書式と出力 | 手元で kubectl v1.37.4 を実行して確認 |

〔補足〕を付けた点（kubeadm の CoreDNS の既定レプリカ数・`kube-dns` の ClusterIP が 10 番目になること・kube-proxy を持たない CNI）は本章の根拠が足りない。カードにしない。
