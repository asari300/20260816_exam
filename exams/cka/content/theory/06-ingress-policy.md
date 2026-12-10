---
title: 外部公開とアクセス制御（Ingress・Gateway API・NetworkPolicy）
order: 6
field: サービスとネットワーク
desc: Ingress と IngressClass・Ingress コントローラー・Gateway API（GatewayClass／Gateway／HTTPRoute／ReferenceGrant）・Ingress との比較・NetworkPolicy の書き方と検証
---

# 外部公開とアクセス制御（Ingress・Gateway API・NetworkPolicy）

「サービスとネットワーク（20%）」の後半。HTTP の外部公開（Ingress と Gateway API）と、Pod 間の通信制御（NetworkPolicy）。対象は Kubernetes v1.37、Gateway API は v1.7.0（手元で確認した最新）。

| カリキュラムの項目（原文の言い換え） | 節 |
| --- | --- |
| Ingress コントローラーと Ingress リソースの使い方を知る | 1・2 |
| Gateway API で Ingress のトラフィックを管理する | 3・4 |
| ネットワークポリシーを定義して適用する | 6・7 |
| Pod 間の接続／Service のタイプ／CoreDNS | 前章（05-services） |

---

## 1. Ingress と Ingress コントローラー

**Ingress は、クラスターの外から内への HTTP/HTTPS の経路を、ホスト名とパスで Service に振り分ける**ルールの宣言。**Ingress リソースだけでは何も起きない。ルールを実際に処理する Ingress コントローラー（nginx・Traefik・クラウドの LB コントローラーなど）が別に必要**で、Kubernetes 本体には含まれない。

- **Ingress API は凍結されている**（v1.37 のドキュメントの記載）。一般提供（GA）の API として安定性は保証され、削除の予定は無いが、**新しい機能追加は無い**。プロジェクトは新しく使うなら **Gateway API を推奨**している。
- 扱えるのは **HTTP/HTTPS（L7）** と TLS の終端。TCP/UDP の汎用公開は対象外（Service の NodePort／LoadBalancer か、Gateway API の TCPRoute など）。

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: web
  annotations:
    nginx.ingress.kubernetes.io/rewrite-target: /     # コントローラー固有の機能は注釈で書く（実装ごとに違う）
spec:
  ingressClassName: nginx            # どのコントローラーが扱うか（IngressClass の名前）
  tls:
  - hosts:
    - shop.example.com
    secretName: shop-tls             # type: kubernetes.io/tls の Secret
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
              name: http
  defaultBackend:                    # どのルールにも合わなかったとき
    service:
      name: fallback
      port:
        number: 80
```

- **`pathType` は必須**：
  - `Exact`：パスが完全一致（大文字小文字を区別。`/foo` は `/foo/` に合わない）。
  - `Prefix`：`/` で区切った前方一致（`/foo` は `/foo`・`/foo/`・`/foo/bar` に合う。`/foobar` には合わない）。
  - `ImplementationSpecific`：一致の判断はコントローラー任せ。
- `host` を省略すると**すべてのホスト**に適用。`host` には先頭のワイルドカード（`*.example.com`）も使える。
- `rules` を書かないなら `defaultBackend` が必須。`defaultBackend` が無い場合、どのルールにも合わない要求の扱いはコントローラー次第。
- `tls` の Secret は**Ingress と同じ名前空間**にある `kubernetes.io/tls` 型。
- `ingressClassName` で、複数のコントローラーのうちどれが担当するかを決める。クラスに `ingressclass.kubernetes.io/is-default-class: "true"` の注釈（IngressClass 側）があれば、**クラスを指定しない Ingress**の既定の担当になる。古い注釈 `kubernetes.io/ingress.class` は非推奨。**既定にした IngressClass が複数あると、`ingressClassName` の無い Ingress の作成は admission controller に拒否される**（既定は 1 つだけにする）。

```yaml
apiVersion: networking.k8s.io/v1
kind: IngressClass
metadata:
  name: nginx
spec:
  controller: k8s.io/ingress-nginx      # コントローラーの識別名（実装が決める）
```

### 1.1 コマンドで作る

```bash
kubectl create ingress web --class=nginx \
  --rule="shop.example.com/api*=api:8080" \
  --rule="shop.example.com/*=web:80,tls=shop-tls"         # 末尾の * は Prefix、無ければ Exact
kubectl create ingress simple --rule="foo.com/bar=svc1:8080,tls=my-cert" --dry-run=client -o yaml
kubectl get ingress,ingressclass
kubectl describe ingress web                                # Rules と Backends（Endpoints が見える）、Events
```

- `--rule="host/path=サービス名:ポート"`。パスの末尾に `*` を付けると `pathType: Prefix`、付けないと `Exact`。`,tls=<Secret>` で TLS。
- **確認の定石**：`kubectl describe ingress` の `Backends` が `<error: services "xxx" not found>` になっていないか／宛先が `<none>` でないか。Service のポート名・番号が合っているか。
- Ingress コントローラーを入れるのは Helm か公開マニフェスト（前の章の Helm の節）。**どの実装を入れるかは問題文で指定される**。

---

## 2. Ingress がつながらないときの見方

| 症状 | 原因の候補 | 確認 |
| --- | --- | --- |
| `ADDRESS` が空のまま | コントローラーが無い・`ingressClassName` が合わない・LB が作れない | `kubectl get pods -A \| grep -i ingress`、`kubectl get ingressclass` |
| 404（コントローラーの既定ページ） | `host`・`path` が合わない、`pathType: Exact` の厳しさ | `describe ingress` のルール、リクエストの `Host` ヘッダー |
| 502／503 | バックエンドの Service に Ready な Pod が無い、ポート違い | `kubectl get endpointslices -l kubernetes.io/service-name=<svc>` |
| `<error: services "..." not found>` | バックエンドの Service 名の誤り、**別の名前空間を参照している**（Ingress は同じ名前空間の Service しか参照できない） | `kubectl get svc -n <ns>` |
| TLS の証明書が違う | Secret の名前・名前空間・型・ホスト名 | `kubectl get secret shop-tls -o yaml` |

---

## 3. Gateway API

Gateway API は、Ingress の後継として設計された**ロール指向・移植性・表現力のある**ネットワーク API。**Kubernetes 本体には組み込まれておらず、アドオン（CRD の集まり）として入れる**。実装（コントローラー）も別途必要。

### 3.1 リソースモデル

| リソース | 担当する人 | 内容 |
| --- | --- | --- |
| **GatewayClass** | インフラ提供者 | Gateway のひな形。**どのコントローラーが管理するか**（`controllerName`）を指す。クラスター全体のリソース |
| **Gateway** | クラスター運用者 | トラフィックの入口の実体（クラウド LB など）。**`listeners`**（ポート・プロトコル・ホスト名・TLS）を持つ。1つの GatewayClass に属する |
| **HTTPRoute** | アプリ開発者 | HTTP のルーティング規則。**`parentRefs` で Gateway に紐づく**。ホスト名・パス・ヘッダーなどの一致条件、フィルター、`backendRefs`（宛先の Service とウェイト） |
| **GRPCRoute** | アプリ開発者 | gRPC 用のルート |
| **ReferenceGrant** | 参照される側の名前空間の持ち主 | 名前空間をまたいだ参照を許可する |

v1.7.0 の標準チャンネルの `standard-install.yaml` には、GatewayClass・Gateway・HTTPRoute・GRPCRoute・ReferenceGrant のほか、BackendTLSPolicy・ListenerSet・TCPRoute・TLSRoute・UDPRoute の CRD も入っている（手元でファイルを開いて確認した）。**Kubernetes のドキュメントが「安定」と書くのは GatewayClass・Gateway・HTTPRoute・GRPCRoute**。

```text
GatewayClass ←(gatewayClassName)── Gateway ←(parentRefs)── HTTPRoute ──(backendRefs)→ Service → Pod
```

- 関係は**双方向の信頼**：Route は `parentRefs` で Gateway に紐づこうとし、Gateway は `listeners[].allowedRoutes` で、受け入れる Route（名前空間・種類）を絞る。**どちらかが拒めば紐づかない**。`allowedRoutes.namespaces.from` の既定は `Same`（同じ名前空間のみ）。`All`・`Selector` もある。

### 3.2 CRD の導入

Gateway API の CRD は**ほぼ全員が使う標準のものを、管理者が入れる**。公式の導入例（バージョン番号は使う版に置き換える）：

```bash
kubectl apply --server-side -f https://github.com/kubernetes-sigs/gateway-api/releases/download/v1.7.0/standard-install.yaml
kubectl get crd | grep gateway.networking.k8s.io
kubectl get gatewayclass          # 実装のコントローラーが入ると ACCEPTED が True になる
```

- **標準（standard）チャンネル**と**実験的（experimental）チャンネル**がある。標準は安定した機能だけで、CRD のアップグレードが簡単で安全。実装を入れるときは、その実装の指示に従う。
- 実装のコントローラーを入れる前は、GatewayClass や Gateway を作っても動かない（`Programmed` にならない）。
- 参照できる資料は gateway-api.sigs.k8s.io（CKA で参照可能）。

### 3.3 最小の構成

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: GatewayClass
metadata:
  name: example
spec:
  controllerName: example.com/gateway-controller     # 実装が決める識別名（ここは例）
---
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: web-gateway
  namespace: infra
spec:
  gatewayClassName: example
  listeners:
  - name: http
    protocol: HTTP
    port: 80
    allowedRoutes:
      namespaces:
        from: All
  - name: https
    protocol: HTTPS
    port: 443
    hostname: shop.example.com
    tls:
      mode: Terminate
      certificateRefs:
      - name: shop-tls
    allowedRoutes:
      namespaces:
        from: Selector
        selector:
          matchLabels:
            gateway-access: "true"
---
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: shop
  namespace: shop
spec:
  parentRefs:
  - name: web-gateway
    namespace: infra
    sectionName: http              # listener の名前（省略すると全 listener）
  hostnames:
  - shop.example.com
  rules:
  - matches:
    - path:
        type: PathPrefix
        value: /api
      headers:
      - name: X-Env
        value: canary
    backendRefs:
    - name: api-canary
      port: 8080
      weight: 10
    - name: api
      port: 8080
      weight: 90
  - matches:
    - path:
        type: PathPrefix
        value: /
    filters:
    - type: RequestHeaderModifier
      requestHeaderModifier:
        add:
        - name: X-Forwarded-Proto
          value: https
    backendRefs:
    - name: web
      port: 80
```

- **`GatewayClass` はクラスター全体**、Gateway と HTTPRoute は名前空間のリソース。
- HTTPRoute の**一致条件**（`matches`）：`path`（`Exact`・`PathPrefix`・`RegularExpression`）、`headers`、`queryParams`、`method`。1つの `matches` の中の条件は **AND**、`matches` の要素どうしは **OR**。
- **`backendRefs` の `weight` で、トラフィックを比率で分割**できる（カナリアなど。Ingress では実装依存の注釈が必要だった）。
- `filters`：`RequestHeaderModifier`・`ResponseHeaderModifier`・`RequestRedirect`・`URLRewrite`・`RequestMirror` など。リダイレクトの例：

```yaml
rules:
- filters:
  - type: RequestRedirect
    requestRedirect:
      scheme: https
      statusCode: 301
```

- **`parentRefs` と `hostnames`**：Gateway の listener の `hostname` と Route の `hostnames` の**交わり**が実際に受け付けるホスト名になる。
- 確認：`kubectl get gateway,httproute -A`、`kubectl describe gateway web-gateway -n infra`（`Conditions`：`Accepted`・`Programmed`、listener ごとの `AttachedRoutes`）、`kubectl describe httproute shop -n shop`（`Parents` の `Accepted`・`ResolvedRefs`）。

### 3.4 名前空間をまたぐ参照と ReferenceGrant

Route が**別の名前空間の Service**を `backendRefs` に書く、Gateway が**別の名前空間の Secret**（TLS 証明書）を `certificateRefs` に書く、といった参照は、**参照される側の名前空間に ReferenceGrant が無いと拒否**される（`ResolvedRefs: False`、理由 `RefNotPermitted`）。

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: ReferenceGrant
metadata:
  name: allow-shop-routes
  namespace: backend                 # 参照される側の名前空間に作る
spec:
  from:
  - group: gateway.networking.k8s.io
    kind: HTTPRoute
    namespace: shop                  # この名前空間の HTTPRoute から
  to:
  - group: ""
    kind: Service                    # backend 名前空間の Service への参照を許す
```

> **引っかけ**：ReferenceGrant は**参照される側**（`to` の持ち主）の名前空間に作る。参照する側に作っても効かない。

---

## 4. Ingress と Gateway API の比較

| 観点 | Ingress | Gateway API |
| --- | --- | --- |
| 状態 | GA だが**凍結**（新機能なし） | 現行の推奨。標準チャンネルの主要な種類は v1 |
| 組み込みか | 本体の API（`networking.k8s.io/v1`） | **CRD を別に入れる**（`gateway.networking.k8s.io`） |
| コントローラー | 必要（別途） | 必要（別途。GatewayClass が結び付ける） |
| リソースの分担 | 1つの Ingress に入口とルールが同居 | **Gateway（入口）と Route（ルール）に分離**。ロール別に権限を分けられる |
| プロトコル | HTTP/HTTPS | HTTP・HTTPS・gRPC・TLS・TCP・UDP（Route の種類ごと） |
| 高度な機能 | **実装固有の注釈**に依存 | ヘッダー一致・重み付き分割・リダイレクト・書き換えなどが**仕様に含まれる** |
| 名前空間をまたぐ | 不可（同じ名前空間の Service のみ） | `allowedRoutes`＋`ReferenceGrant` で明示的に許可 |
| 試験の注意 | 古いマニフェストの読み書き | 新しい項目。CRD の存在確認から |

移行：Ingress の定義から Gateway API へ変換するツール **ingress2gateway** がある（Gateway API プロジェクトが案内）。

---

## 5. 外部公開の選び方

| 目的 | 手段 |
| --- | --- |
| クラスター内だけ | ClusterIP |
| 簡易に外から（開発・検証） | NodePort（`ノード IP:30000〜32767`） |
| L4 で外から（TCP/UDP） | LoadBalancer（Service） |
| ホスト名・パスで HTTP を振り分け | Ingress または Gateway API |
| カナリア・ヘッダー一致・チーム別の権限 | Gateway API |

---

## 6. NetworkPolicy

**Pod の通信を許可するルールを、ラベルで宣言する**（L3/L4）。**既定では全 Pod 間のすべての通信が許可**されており、NetworkPolicy を適用すると、**その Pod に関して許可されたものだけが通る**（許可リスト方式）。

> **前提**：**NetworkPolicy を強制するのは CNI プラグイン**。対応していない CNI では、作成はできても**何も起きない**。対応する CNI の例は Calico・Cilium・Antrea・kube-router など（Flannel 単体は対応しない〔補足〕）。

### 6.1 動き方の規則

- **ポリシーが1つも選んでいない Pod は、全通信が許可**（非隔離）。
- **Ingress 用のポリシーが選んだ Pod は、ingress が隔離**され、「いずれかのポリシーの `ingress` が許す通信」だけ受け付ける。Egress も同様（`policyTypes` に `Egress` があるとき）。
- **ポリシーは足し算**：複数が同じ Pod を選べば、許可は**和集合**。拒否のルールも順序も無い。
- 通信が成立するには、**送信側の egress と受信側の ingress の両方**が許可している必要がある。
- 許可された通信の**戻りのパケットは自動で許可**（接続追跡）。
- **Pod が動いているノード自身との通信は常に許可**される（ノードからの kubelet のプローブなど）。
- `policyTypes` を省略すると、**`Ingress` は常に含まれ、`egress` ルールがあれば `Egress` も含まれる**。「egress だけ隔離」したいなら `policyTypes: [Egress]` と明示する。

### 6.2 全拒否（default deny）

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny-all
  namespace: prod
spec:
  podSelector: {}            # 空 = その名前空間の全 Pod
  policyTypes:
  - Ingress
  - Egress
```

`ingress`／`egress` を書かなければ「何も許可しない」。ここから**必要な通信だけを別のポリシーで足す**のが定石。

### 6.3 許可の書き方

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: db-policy
  namespace: prod
spec:
  podSelector:
    matchLabels:
      role: db                    # このポリシーが守る Pod
  policyTypes:
  - Ingress
  - Egress
  ingress:
  - from:
    - podSelector:                # ①同じ名前空間の role=api の Pod
        matchLabels:
          role: api
    - namespaceSelector:          # ② OR：env=staging ラベルの名前空間の全 Pod
        matchLabels:
          env: staging
    - ipBlock:                    # ③ OR：この CIDR（除外つき）
        cidr: 172.17.0.0/16
        except:
        - 172.17.1.0/24
    ports:
    - protocol: TCP
      port: 5432
  egress:
  - to:
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: kube-system
      podSelector:                # ここは AND：kube-system 名前空間かつ k8s-app=kube-dns の Pod
        matchLabels:
          k8s-app: kube-dns
    ports:
    - protocol: UDP
      port: 53
    - protocol: TCP
      port: 53
```

| 書き方 | 意味 |
| --- | --- |
| `from` に **`- podSelector` と `- namespaceSelector` を別々の要素**で並べる | **OR**（どちらかに合えばよい） |
| **同じ要素の中に** `namespaceSelector` と `podSelector` を書く | **AND**（その名前空間の、そのラベルの Pod） |
| `podSelector` だけ | **ポリシーと同じ名前空間**の Pod |
| `namespaceSelector: {}` | 全名前空間の全 Pod |
| `ipBlock` | CIDR で指定（クラスター外の通信。Pod の IP には通常使わない）。`except` で除外 |
| `ports` を省略 | 全ポート |
| `from`／`to` を省略して `ports` だけ | **どこからでも**そのポートを許可 |
| `ingress: [{}]` | **すべて許可**（空のルール）。`ingress: []` や未記載（隔離）は**すべて拒否** |
| `endPort` | ポートの範囲（`port: 32000`・`endPort: 32768`。CNI が対応していること） |

- 名前空間をラベルで選ぶには、名前空間にラベルが要る。**コントロールプレーンが全名前空間に不変のラベル `kubernetes.io/metadata.name: <名前>` を付けている**ので、名前で指定したいときはこれを使える。
- **Egress を隔離すると DNS（kube-dns への 53 番、UDP と TCP）も止まる**。名前解決が必要なら、必ず許可を足す（上の例）。
- 他の名前空間のサービスに到達するには、**相手側の ingress と、自分の egress の両方**の許可が要る（どちらかが隔離されているとき）。
- **`hostNetwork` の Pod への動作は未定義**（CNI 次第）。

> **引っかけ**：`from` の `- namespaceSelector` と `- podSelector` を**ハイフンで2つに分ける**のと**1つにまとめる**のとで、OR と AND が変わる。インデントとハイフンの位置を必ず確認。

### 6.4 検証の手順

```bash
kubectl get networkpolicy -n prod
kubectl describe networkpolicy db-policy -n prod            # Allowing ingress traffic の内容が読める
kubectl label pod client role=api -n prod --overwrite        # ラベルを付け替えて許可・拒否を試す
kubectl exec -n prod client -- wget -qO- -T 3 http://db:5432   # 疎通（-T 3 は 3 秒でタイムアウト）
kubectl run probe --rm -it --restart=Never --image=busybox:1.37 -n other -- wget -qO- -T 3 http://db.prod:5432
kubectl get pods -n prod --show-labels                       # セレクターに合うか確認
```

- **拒否は「接続拒否」ではなくタイムアウト**として見えることが多い（パケットが捨てられるため）。`-T` で短い待ち時間を付ける。
- 通らないときは、①ポリシーの `podSelector` が対象の Pod に当たっているか ②相手側の ingress と自分側の egress ③DNS の egress、を順に確認する。

---

## 7. まとめ：よく混同する点

| 比べるもの | 違い |
| --- | --- |
| Ingress リソースと Ingress コントローラー | ルールの宣言／それを実行するソフト。コントローラーが無ければ何も起きない |
| `Exact` と `Prefix` | 完全一致／`/` 区切りの前方一致 |
| Gateway と HTTPRoute | 入口（listener）／ルーティング規則。HTTPRoute が `parentRefs` で Gateway に紐づく |
| GatewayClass と Gateway | コントローラーの指定（ひな形）／入口の実体 |
| ReferenceGrant の置き場所 | **参照される側**の名前空間 |
| NetworkPolicy の既定 | 何も選ばれなければ全許可。選ばれたら許可リストだけ |
| `from` の OR と AND | 要素を分ける＝OR、同じ要素に入れる＝AND |
| ingress の隔離と egress の隔離 | 受信だけ制限／送信も制限（DNS を忘れずに） |
| NetworkPolicy と Service | NetworkPolicy は **Pod の IP とラベル**で効く（Service の仮想 IP は転送後の Pod に対して判定される〔補足〕） |

---

## 8. 事実 → URL（v1.37 / Gateway API v1.7.0）

| 事実 | URL |
| --- | --- |
| Ingress（API の凍結・`pathType`・`ingressClassName`・`defaultBackend`・TLS） | https://kubernetes.io/docs/concepts/services-networking/ingress/ |
| Ingress コントローラーが別途必要・実装の例 | https://kubernetes.io/docs/concepts/services-networking/ingress-controllers/ |
| Gateway API の概要（4つの安定した種類・ロール指向・CRD はアドオン） | https://kubernetes.io/docs/concepts/services-networking/gateway/ |
| Gateway API の導入コマンド（`kubectl apply --server-side -f .../standard-install.yaml`）、標準と実験的のチャンネル | https://gateway-api.sigs.k8s.io/guides/ ・ https://github.com/kubernetes-sigs/gateway-api （v1.7.0 のタグの README に `kubectl apply --server-side -f .../standard-install.yaml` の例がある） |
| Gateway・HTTPRoute の書き方（`parentRefs`・`backendRefs` の `weight`・`allowedRoutes`）と ReferenceGrant | https://gateway-api.sigs.k8s.io/reference/api-types/gateway/ ・ https://gateway-api.sigs.k8s.io/reference/api-types/httproute/ ・ https://gateway-api.sigs.k8s.io/reference/api-types/referencegrant/（ページはリポジトリの `site/content/en/reference/api-types/` に対応） |
| Ingress から Gateway API への移行・ingress2gateway | https://gateway-api.sigs.k8s.io/guides/getting-started/migrating-from-ingress/ |
| NetworkPolicy（足し算・隔離・`policyTypes` の既定・`endPort`・`kubernetes.io/metadata.name`・ノードとの通信は常に許可・`hostNetwork` は未定義） | https://kubernetes.io/docs/concepts/services-networking/network-policies/ |
| NetworkPolicy を強制する CNI の例 | https://kubernetes.io/docs/tasks/administer-cluster/network-policy-provider/ |
| マニフェストのスキーマ検査（Gateway・HTTPRoute・ReferenceGrant） | Gateway API v1.7.0 の `standard-swagger.json`（リリースの添付ファイル）で検査 |
| `kubectl create ingress` の書式 | 手元で kubectl v1.37.4 の `--help` と `--dry-run=client` を実行して確認 |

〔補足〕を付けた点（Flannel 単体が NetworkPolicy に非対応であること、Service の仮想 IP と NetworkPolicy の関係）はカードにしない。Gateway API の各リソースの細部は gateway-api.sigs.k8s.io を確認すること（本章は v1.7.0 のスキーマと README で確認した範囲）。
