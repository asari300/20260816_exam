---
title: Service と Ingress（アプリへのアクセスの提供と、つながらないときの切り分け）
order: 11
field: サービスとネットワーク
desc: Service の selector と port と targetPort・ClusterIP／NodePort／LoadBalancer／ExternalName／ヘッドレス・kubectl expose と create service・EndpointSlice と DNS の名前・つながらないときの順序・Ingress のルールと pathType と TLS・kubectl create ingress
---

# Service と Ingress

「サービスとネットワーク」は公式カリキュラムで **20%**。3項目あり、本章は Service と Ingress の2項目、次章（12-networkpolicy）が NetworkPolicy。対象は Kubernetes v1.37。

| カリキュラムの項目（原文の言い換え） | 章・節 |
| --- | --- |
| NetworkPolicy の基本を理解する | 12-networkpolicy |
| Service でアプリへのアクセスを提供し、トラブルを調べる | 本章 1〜5 |
| Ingress のルールでアプリを外に公開する | 本章 6〜8 |

---

## 1. Service とは

**Service は、ラベルセレクターで選んだ Pod の集合に、安定した仮想 IP（ClusterIP）と DNS 名を与える**。Pod が増減・入れ替わっても、宛先は自動で追従する。

```yaml
apiVersion: v1
kind: Service
metadata:
  name: web
spec:
  selector:
    app: web              # このラベルを持つ Pod が宛先（同じ名前空間のみ）
  ports:
  - name: http
    port: 80              # Service が待ち受けるポート
    targetPort: 8080      # Pod 側のポート（番号、または Pod の ports[].name）
    protocol: TCP
```

- 宛先は **セレクターに合い、かつ Ready の Pod だけ**。readiness に失敗した Pod は宛先から外れる（5 章）。
- `targetPort` を省略すると `port` と同じ。**Pod の `ports[].name` を `targetPort` に書く**と、Pod ごとに番号が違っても使える。
- `ports` が複数なら、各ポートに `name` が必須。
- **`selector` は同じ名前空間の Pod だけ**を選ぶ。

### 作り方（実技ではコマンド）

```bash
kubectl expose deployment web --port=80 --target-port=8080             # Deployment のセレクターを引き継ぐ。既定は ClusterIP
kubectl expose deployment web --port=80 --type=NodePort --name=web-np
kubectl expose pod web-1 --port=80 --name=web-1-svc                    # Pod のラベルを使う
kubectl create service clusterip web --tcp=80:8080                     # セレクターは app=web（名前）に固定される
kubectl create service nodeport web --tcp=80:8080 --node-port=30080
kubectl create service clusterip db --clusterip=None --tcp=5432        # ヘッドレス
kubectl create service externalname ext --external-name=db.example.com
kubectl run web --image=nginx:1.27 --port=80 --expose                  # Pod と Service を同時に
```

- **`kubectl create service` は、セレクターを `app=<Service 名>` に固定する**（実機で `kubectl create service clusterip web --tcp=80:8080 --dry-run=client -o yaml` が `selector: app: web`・ポート名 `80-8080` を出す）。Pod のラベルが違うなら、`kubectl expose`（元のリソースのセレクターを使う）を使うか YAML を直す。
- `kubectl expose` は、対象のリソースが**事前に存在**していて、セレクター（ラベル）を持っていること。
- 雛形は `--dry-run=client -o yaml`。

---

## 2. Service のタイプ

| タイプ | どこから届くか | 用途 |
| --- | --- | --- |
| **ClusterIP**（既定） | クラスター内だけ | 内部のサービス |
| **NodePort** | **全ノードの IP:NodePort**（既定の範囲 **30000〜32767**） | 簡易な外部公開。ClusterIP も持つ |
| **LoadBalancer** | 外部のロードバランサーの IP（`EXTERNAL-IP`） | 本番の外部公開。NodePort も持つ。**実装（クラウドなど）が無いと `<pending>` のまま** |
| **ExternalName** | クラスター内の DNS 名 | **CNAME を返すだけ**（プロキシも仮想 IP も無い） |
| **ヘッドレス**（`clusterIP: None`） | クラスター内 | **仮想 IP を持たず**、DNS が Ready な Pod の IP を直接返す。StatefulSet・クライアント側の負荷分散 |

```yaml
apiVersion: v1
kind: Service
metadata:
  name: web-np
spec:
  type: NodePort
  selector:
    app: web
  ports:
  - port: 80
    targetPort: 8080
    nodePort: 30080            # 省略すると 30000〜32767 から自動
---
apiVersion: v1
kind: Service
metadata:
  name: db
spec:
  clusterIP: None              # ヘッドレス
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

- **Service のポートの `protocol` に書けるのは `TCP`・`UDP`・`SCTP`**（省略すると `TCP`。Service の API の説明）。ClusterIP に `ping`（ICMP）が通るかどうかは、kube-proxy の動作に依存し、公式の文書に定めが無い〔補足〕。
- **NodePort は ClusterIP を含み、LoadBalancer は NodePort を含む**（入れ子）。
- `externalTrafficPolicy: Local` は、そのノード上の Pod にだけ流して送信元 IP を保つ（Pod が無いノードでは失敗する）。
- `sessionAffinity: ClientIP` で、同じクライアントを同じ Pod に固定できる。
- `externalIPs` は v1.36 で非推奨。

---

## 3. 確かめる

```bash
kubectl get svc web -o wide                                      # TYPE・CLUSTER-IP・PORT(S)・SELECTOR
kubectl describe svc web                                         # Selector・Port・TargetPort・Endpoints
kubectl get endpointslices -l kubernetes.io/service-name=web     # 宛先（Pod の IP:ポート）の実体
kubectl get pods -l app=web -o wide                              # セレクターに合う Pod の IP と突き合わせる
kubectl port-forward svc/web 8080:80                             # 手元から Service を試す（フォアグラウンド）
kubectl run tmp --image=busybox:1.37 --rm -it --restart=Never -- wget -qO- http://web:80     # クラスターの中から
kubectl run tmp --image=busybox:1.37 --rm -it --restart=Never -- nslookup web
```

- **`Endpoints: <none>`（`describe svc`）は、セレクターに合う Ready の Pod が1つも無い**ということ。
- **旧 API の `Endpoints` は v1.33 で非推奨**。`kubectl get endpoints` はまだ使えるが、確認は **EndpointSlice**（`kubectl get endpointslices`）。`kubectl describe svc` は宛先を表示する。
- EndpointSlice は、セレクターに合う Pod から自動で作られる。Service 1つにスライスが複数できることがある。

---

## 4. つながらないときの切り分け（Service）

Pod へ直接つながるのに、Service 経由だと失敗する、という形が多い。**上から順に**。

| ① 見るもの | 見方 | 異常のときの原因・対処 |
| --- | --- | --- |
| Pod は Running で Ready か | `kubectl get pods -l app=web`（READY 1/1） | Ready でないと宛先に入らない。readiness プローブ・ログを見る（5・6 章） |
| ② セレクターとラベル | `kubectl get svc web -o jsonpath='{.spec.selector}'` と `kubectl get pods --show-labels` | **綴りの違い・ラベルの付け忘れ**。Pod のラベルか Service の selector を直す。`kubectl get pods -l <selector>` で出るか |
| ③ 宛先が入っているか | `kubectl get endpointslices -l kubernetes.io/service-name=web`（または `describe svc` の Endpoints） | **空**：②か①。**名前空間が違う**可能性もある |
| ④ ポート | Service の `targetPort` と、コンテナーが**実際に待ち受けている**ポート | `targetPort` の誤り（Pod の `containerPort` は情報にすぎない）。名前付きポートの綴り。`kubectl exec pod -- netstat -ln`（または `ss`） |
| ⑤ Pod に直接 | `kubectl run tmp ... -- wget -qO- http://<Pod の IP>:<ポート>` | Pod に直接つながるが Service 経由でダメ → ②〜④。Pod に直接もダメ → アプリの問題（待ち受けアドレスが `127.0.0.1` だけ、など） |
| ⑥ Service の名前で | `... wget -qO- http://web:80`（同じ名前空間）／ `http://web.dev:80`（別の名前空間） | 名前が引けない → DNS（次節）。引けるのに届かない → ③④、NetworkPolicy（12 章） |
| ⑦ NetworkPolicy | `kubectl get networkpolicy -n dev` | 遮断されている（12 章） |
| ⑧ 外から（NodePort・LB） | `curl <ノード IP>:<NodePort>`・`kubectl get svc` の EXTERNAL-IP | ファイアウォール・LB の実装が無い（`<pending>`） |

- **`targetPort` はコンテナーが実際に待ち受けるポート**。Service の `port` と取り違えない（`port: 80`・`targetPort: 8080`）。
- **アプリが `127.0.0.1` だけで待ち受けている**と、Pod の IP から届かない（Service 経由でも失敗）。`0.0.0.0` で待ち受ける。
- **同じ Pod 内のコンテナー間は `localhost`**（Service は不要）。

---

## 5. DNS：名前でつなぐ

クラスターの DNS（既定は CoreDNS）が、Service に名前を付ける。クラスタードメインの既定は `cluster.local`。

| 対象 | 名前 | 返すもの |
| --- | --- | --- |
| Service（ClusterIP） | `<service>.<namespace>.svc.cluster.local` | ClusterIP |
| ヘッドレス Service | 同じ名前 | Ready な Pod の IP の一覧 |
| StatefulSet の Pod | `<pod>.<service>.<namespace>.svc.cluster.local`（例 `db-0.db.dev.svc.cluster.local`） | その Pod の IP |
| ExternalName | `<service>.<namespace>.svc.cluster.local` | CNAME |

- **同じ名前空間なら短い名前**（`web`）。**別の名前空間なら `web.dev`**（または `web.dev.svc`、完全な形 `web.dev.svc.cluster.local`）。
- Pod の `/etc/resolv.conf` に `search <ns>.svc.cluster.local svc.cluster.local cluster.local` と `options ndots:5` が入るので、短い名前が引ける。
- Service ごとの環境変数（`WEB_SERVICE_HOST`・`WEB_SERVICE_PORT` など）も Pod に入る（**Pod より前に Service があった場合のみ**）。名前での接続が確実。

```bash
kubectl exec -it dnsutils -- nslookup web.dev           # dnsutils は公式の調査用 Pod（nslookup が入っている）
kubectl run tmp --image=busybox:1.37 --rm -it --restart=Never -- nslookup kubernetes.default
kubectl get pods -n kube-system -l k8s-app=kube-dns     # CoreDNS が動いているか
```

---

## 6. Ingress：HTTP の経路を Service に振り分ける

**Ingress は、クラスターの外から内への HTTP/HTTPS の経路を、ホスト名とパスで Service に振り分ける**ルールの宣言。**Ingress リソースだけでは何も起きず、ルールを処理する Ingress コントローラー（nginx・Traefik・クラウドの LB など）が別に必要**。

- **Ingress API は凍結されている**（v1.37 のドキュメント）。削除の予定は無いが、新機能は追加されない。新しく使うなら Gateway API が推奨されている（Gateway API は CKAD のカリキュラムに無い。CKA のカリキュラムにはある）。
- 扱えるのは **HTTP/HTTPS（L7）** と TLS の終端。それ以外のポートは Service の NodePort／LoadBalancer。

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: web
spec:
  ingressClassName: nginx            # どのコントローラーが扱うか（IngressClass の名前）
  tls:
  - hosts:
    - shop.example.com
    secretName: shop-tls             # kubernetes.io/tls の Secret（Ingress と同じ名前空間）
  rules:
  - host: shop.example.com
    http:
      paths:
      - path: /api
        pathType: Prefix
        backend:
          service:
            name: api
            port:
              number: 8080
      - path: /
        pathType: Prefix
        backend:
          service:
            name: web
            port:
              name: http             # Service のポートの名前でもよい
  defaultBackend:                    # どのルールにも合わなかったとき
    service:
      name: fallback
      port:
        number: 80
```

- **`pathType` は必須**：
  - `Exact`：完全一致（`/foo` は `/foo/` に合わない。大文字小文字を区別）。
  - `Prefix`：`/` で区切った前方一致（`/foo` は `/foo`・`/foo/`・`/foo/bar` に合う。`/foobar` には合わない）。
  - `ImplementationSpecific`：コントローラーに任せる。
- **`backend` は Ingress と同じ名前空間の Service**。別の名前空間の Service は指定できない。
- `host` を省略すると全ホスト。`*.example.com` の先頭ワイルドカードも可。
- **複数のパスが合うとき**は、最も長いパスが優先される（同じ長さなら Exact が Prefix より優先）。https://kubernetes.io/docs/concepts/services-networking/ingress/ の「Multiple matches」で確認した。
- `rules` が無いなら `defaultBackend` が必須。
- **`ingressClassName`** で担当のコントローラーを決める。IngressClass に `ingressclass.kubernetes.io/is-default-class: "true"` を付けたものは、クラスを指定しない Ingress の既定の担当になる。**既定が複数あると、`ingressClassName` の無い Ingress は作成を拒否される**。古い注釈 `kubernetes.io/ingress.class` は非推奨。
- **コントローラー固有の機能（パスの書き換え・リダイレクトなど）は注釈**で書く。実装ごとに違うので、**問題文が指定したコントローラーのドキュメント**を見る（例：`nginx.ingress.kubernetes.io/rewrite-target: /`）。

### コマンドで作る

```bash
kubectl create ingress web --class=nginx \
  --rule="shop.example.com/api*=api:8080" \
  --rule="shop.example.com/*=web:80,tls=shop-tls"      # 末尾の * は Prefix、無ければ Exact
kubectl create ingress simple --rule="foo.com/bar=svc1:8080" --dry-run=client -o yaml
kubectl create ingress annotated --class=nginx --rule="foo.com/bar=svc:8080" --annotation nginx.ingress.kubernetes.io/rewrite-target=/
kubectl get ingress,ingressclass
kubectl describe ingress web                           # Rules・Backends（Endpoints が見える）・Events
```

実機（kubectl v1.37.4）で、上の `kubectl create ingress web ...` が、`/api` を `pathType: Prefix`（`api:8080`）、`/` を `Prefix`（`web:80`）、`tls` に `shop-tls` を持つ Ingress を出すことを確認した。**`--rule` の末尾の `*` で `Prefix`、無いと `Exact`**。`tls=<Secret>` は TLS の Secret 名。

### Ingress がつながらないとき

| 症状 | 原因の候補 | 確認 |
| --- | --- | --- |
| `ADDRESS` が空のまま | コントローラーが無い・`ingressClassName` が合わない・LB が作れない | `kubectl get pods -A \| grep -i ingress`・`kubectl get ingressclass` |
| 404（コントローラーの既定ページ） | `host`・`path` が合わない・`Exact` が厳しい | `describe ingress` のルール・リクエストの `Host` ヘッダー（`curl -H "Host: shop.example.com" http://<IP>/`） |
| 502／503 | バックエンドの Service に Ready な Pod が無い・ポート違い | `kubectl get endpointslices -l kubernetes.io/service-name=<svc>` |
| `describe` の `<error: services "x" not found>` | Service 名の誤り・**別の名前空間**を参照 | `kubectl get svc -n <ns>` |
| TLS の証明書が違う | Secret の名前・名前空間・型（`kubernetes.io/tls`）・ホスト名 | `kubectl get secret shop-tls -o yaml` |

- **Ingress は Service の前段**。Ingress が動かないときも、まず Service が単独で届くか（4 節）を確かめる。

---

## 7. 速い型

| 目的 | コマンド |
| --- | --- |
| Deployment を内部公開 | `kubectl expose deployment web --port=80 --target-port=8080` |
| NodePort で外へ | `kubectl expose deployment web --type=NodePort --port=80` |
| Service の宛先を確認 | `kubectl get endpointslices -l kubernetes.io/service-name=web` |
| クラスター内から届くか | `kubectl run tmp --image=busybox:1.37 --rm -it --restart=Never -- wget -qO- http://web` |
| 手元から試す | `kubectl port-forward svc/web 8080:80` |
| ホスト名とパスで公開 | `kubectl create ingress ... --rule="host/path*=svc:port"` |
| Ingress の状態 | `kubectl describe ingress web`（Backends と Events） |

---

## 8. まとめ：よく混同する点

| 比べるもの | 違い |
| --- | --- |
| `port` と `targetPort` | Service が待ち受けるポート／Pod（コンテナー）のポート |
| `containerPort` と `targetPort` | Pod の記載（公開はしない）／Service が実際に転送する先 |
| ClusterIP・NodePort・LoadBalancer | 内部／全ノードのポート（ClusterIP を含む）／外部 LB（NodePort を含む） |
| ExternalName とヘッドレス | CNAME を返す／仮想 IP なしで Pod の IP を返す |
| `kubectl expose` と `kubectl create service` | 対象のセレクターを引き継ぐ／セレクターを `app=<名前>` に固定する |
| Endpoints と EndpointSlice | v1.33 で非推奨の旧 API／現在の宛先の実体 |
| Service と Ingress | L4 の安定した宛先（IP・DNS）／L7（HTTP）の経路制御（コントローラーが必要） |
| Ingress の `Exact` と `Prefix` | 完全一致／`/` 区切りの前方一致 |
| Ingress のルールと `defaultBackend` | ホストとパスの一致／どれにも合わないとき |
| 短い名前と `名前.名前空間` | 同じ名前空間／別の名前空間 |

---

## 9. 事実 → URL（v1.37）

| 事実 | URL |
| --- | --- |
| Service（`selector`・`port`／`targetPort`・名前付きポート・タイプ・NodePort の範囲・ExternalName・ヘッドレス・`externalTrafficPolicy`・`sessionAffinity`・`externalIPs` の非推奨） | https://kubernetes.io/docs/concepts/services-networking/service/ |
| Service のポートの `protocol`（`TCP`・`UDP`・`SCTP`・既定は `TCP`） | https://kubernetes.io/docs/reference/kubernetes-api/service-resources/service-v1/ （手元の v1.37.4 の OpenAPI の説明で確認） |
| EndpointSlice（Endpoints は v1.33 で非推奨・`kubernetes.io/service-name` ラベル） | https://kubernetes.io/docs/concepts/services-networking/endpoint-slices/ |
| DNS の名前（`<svc>.<ns>.svc.cluster.local`・ヘッドレス・`search`・`ndots`） | https://kubernetes.io/docs/concepts/services-networking/dns-pod-service/ |
| Service の調査手順 | https://kubernetes.io/docs/tasks/debug/debug-application/debug-service/ |
| Ingress（API の凍結・`pathType` と一致の規則・`defaultBackend`・`tls`・`ingressClassName`・既定の IngressClass が複数だと拒否・コントローラーが必要） | https://kubernetes.io/docs/concepts/services-networking/ingress/ |
| Ingress コントローラーの一覧 | https://kubernetes.io/docs/concepts/services-networking/ingress-controllers/ |
| `kubectl create ingress`（`--rule` の書式・`*` で Prefix）・`create service`・`expose` の出力 | 手元の kubectl v1.37.4 の `--help` と `--dry-run=client` で確認 |

〔補足〕を付ける点は無い（複数のパスが合うときの優先順位は公式の「Multiple matches」で確認済み）。
