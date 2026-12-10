---
title: クラスターの構成（RBAC・Helm・Kustomize・拡張インターフェース・CRD とオペレーター）
order: 2
field: クラスターのアーキテクチャ・インストール・構成
desc: 認証と認可・Role と ClusterRole・RoleBinding・ServiceAccount・証明書でユーザーを作る手順・kubeconfig・Helm・Kustomize・CNI／CSI／CRI・CRD とオペレーター
---

# クラスターの構成（RBAC・Helm・Kustomize・拡張インターフェース・CRD とオペレーター）

「クラスターのアーキテクチャ・インストール・構成（25%）」の後半。前章が「クラスターを作る・上げる・守る」、本章は「誰に何を許すか」「部品をどう入れるか」「どこが差し替え可能か」。対象は Kubernetes v1.37。

| カリキュラムの項目（原文の言い換え） | 節 |
| --- | --- |
| ロールベースのアクセス制御（RBAC）を管理する | 1・2・3 |
| Helm と Kustomize でクラスターの部品を入れる | 5・6 |
| 拡張インターフェース（CNI・CSI・CRI など）を理解する | 7 |
| CRD を理解し、オペレーターを入れて設定する | 8 |

---

## 1. API へのアクセスの流れ

API サーバーに届いたリクエストは次の3段階を通る。

| 段階 | 問い | 結果 |
| --- | --- | --- |
| 認証（Authentication） | あなたは誰か | ユーザー名とグループが決まる（失敗は 401） |
| 認可（Authorization） | その操作を許されているか | RBAC など（失敗は 403） |
| アドミッション制御 | 内容を検査・書き換えるか | 変更用（Mutating）→検証用（Validating）の順 |

- **ユーザーは API オブジェクトではない**。「人」は証明書の CN（ユーザー名）と O（グループ）、OIDC のトークンなどで認証側が決める。`kubectl get users` は無い。
- **ServiceAccount は API オブジェクト**で、Pod が API にアクセスするときの ID。名前空間に属する。ユーザー名は `system:serviceaccount:<名前空間>:<名前>`、グループは `system:serviceaccounts` と `system:serviceaccounts:<名前空間>`。
- `system:` 接頭辞は Kubernetes 用に予約されている。独自のユーザー名・グループ名に使わない。
- Pod に ServiceAccount を指定しなければ、その名前空間の `default` ServiceAccount が使われる。**既定の RBAC は、`kube-system` 以外の ServiceAccount に何の権限も与えない**（API の探索用ロールを除く）。

---

## 2. RBAC の4つのオブジェクト

| オブジェクト | 範囲 | 役割 |
| --- | --- | --- |
| Role | 名前空間 | その名前空間の中の権限の集まり |
| ClusterRole | クラスター全体 | ①名前空間にないリソース（Node・PV など）②非リソース URL（`/healthz`）③全名前空間にまたがる権限、または複数の名前空間で使い回す権限の定義 |
| RoleBinding | 名前空間 | Role **または ClusterRole** を、その名前空間の中だけで主体に与える |
| ClusterRoleBinding | クラスター全体 | ClusterRole をクラスター全体で主体に与える |

- 権限は**足し算だけ**。`deny` のルールは無い。
- **RoleBinding が ClusterRole を参照すると、権限はその RoleBinding の名前空間の中に限られる**。共通のロール（`view` など）を使い回す標準の形。
- `roleRef`（どのロールを参照するか）は**作成後に変更できない**。変えるなら Binding を消して作り直す。
- 主体（subjects）は `User`・`Group`・`ServiceAccount` の3種類。ServiceAccount は名前空間も指定する。

### 2.1 ルールの書き方

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  namespace: dev
  name: pod-reader
rules:
- apiGroups: [""]                 # "" はコアグループ（Pod・Service・ConfigMap・Secret など）
  resources: ["pods", "pods/log"] # サブリソースは pods/log のように書く
  verbs: ["get", "list", "watch"]
```

| 項目 | 内容 |
| --- | --- |
| `apiGroups` | `""`（コア）、`apps`（Deployment・StatefulSet・DaemonSet）、`batch`（Job・CronJob）、`networking.k8s.io`（Ingress・NetworkPolicy）、`rbac.authorization.k8s.io` など |
| `resources` | 複数形の小文字（`pods`・`deployments`）。サブリソースは `pods/log`・`pods/exec`・`deployments/scale`。`*` で全部 |
| `verbs` | `get` `list` `watch` `create` `update` `patch` `delete` `deletecollection`（`*` で全部） |
| `resourceNames` | 名前を指定して絞る（`get` `update` `delete` などで有効）。**トップレベルの `create` と `deletecollection` は名前で絞れない**。`list` `watch` は、クライアントが `metadata.name` のフィールドセレクターを付けたときだけ通る |
| `nonResourceURLs` | ClusterRole だけ。`/healthz` `/logs/*` など |

> **引っかけ**：`deployments` は `apiGroups: [""]` ではなく **`["apps"]`**。グループを間違えるとルールが当たらず、`Forbidden` になる。`kubectl api-resources` の `APIVERSION` 列でグループが分かる。

### 2.2 Binding

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  namespace: dev
  name: read-pods
subjects:
- kind: User
  name: jane
  apiGroup: rbac.authorization.k8s.io
- kind: ServiceAccount
  name: app-sa
  namespace: dev
roleRef:
  kind: Role
  name: pod-reader
  apiGroup: rbac.authorization.k8s.io
```

ClusterRole と ClusterRoleBinding の最小例（Node の読み取りと、ClusterRoleBinding でグループに付与）：

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: node-reader
rules:
- apiGroups: [""]
  resources: ["nodes"]
  verbs: ["get", "list", "watch"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRoleBinding
metadata:
  name: read-nodes
subjects:
- kind: Group
  name: ops
  apiGroup: rbac.authorization.k8s.io
roleRef:
  kind: ClusterRole
  name: node-reader
  apiGroup: rbac.authorization.k8s.io
```

### 2.3 コマンドで作る（実技ではこちらが速い）

```bash
kubectl create role pod-reader --verb=get --verb=list --verb=watch --resource=pods -n dev
kubectl create role foo --verb=get,list,watch --resource=replicasets.apps          # グループ付きの指定
kubectl create role foo --verb=get,list --resource=pods,pods/status                 # サブリソース
kubectl create role pod-reader --verb=get --resource=pods --resource-name=web-0     # 名前で絞る
kubectl create clusterrole node-reader --verb=get,list,watch --resource=nodes
kubectl create clusterrole foo --verb=get --non-resource-url=/logs/*

kubectl create rolebinding read-pods --role=pod-reader --user=jane -n dev
kubectl create rolebinding bob-admin --clusterrole=admin --user=bob -n acme         # ClusterRole を名前空間内だけで付与
kubectl create rolebinding myapp-view --clusterrole=view --serviceaccount=acme:myapp -n acme
kubectl create clusterrolebinding read-nodes --clusterrole=node-reader --group=ops
```

- ServiceAccount の指定は **`--serviceaccount=<名前空間>:<名前>`**（`--user` ではない）。
- 作る前に雛形を見るなら `--dry-run=client -o yaml`（`kubectl create role` はリソースの種類の確認のため API サーバーに問い合わせる）。

### 2.4 確認：`kubectl auth can-i`

```bash
kubectl auth can-i create deployments -n dev                         # 自分の権限
kubectl auth can-i list secrets -n dev --as jane                     # jane として
kubectl auth can-i get pods -n dev --as system:serviceaccount:dev:app-sa    # ServiceAccount として
kubectl auth can-i --list -n dev --as jane                           # できることの一覧
kubectl auth whoami                                                  # 自分が誰として認証されているか
```

`yes` / `no` が返る。`--as` の利用自体にも権限（`impersonate`）が要るが、cluster-admin なら使える。**付与した後は必ず `can-i --as` で確かめる**のが検証の定番。

### 2.5 既定のロール

| ClusterRole | 内容 |
| --- | --- |
| `cluster-admin` | すべてのリソースにすべての操作。**ClusterRoleBinding で付けると全体、RoleBinding で付けるとその名前空間全体** |
| `admin` | 名前空間内の読み書き（Role・RoleBinding の作成を含む）。ResourceQuota と名前空間自体は書けない |
| `edit` | 名前空間内の多くのリソースの読み書き（Secret も読める）。Role・RoleBinding は見られず変更できない |
| `view` | 名前空間内の読み取り（Role・RoleBinding と Secret は見えない） |

- `system:` で始まるものはコンポーネント用（`system:node`・`system:kube-scheduler` など）。手で変えない。
- **集約ClusterRole**：`aggregationRule` に `clusterRoleSelectors` を書くと、ラベルが合う ClusterRole のルールが自動で合成される。`admin` / `edit` / `view` にカスタムリソースの権限を足すには、`rbac.authorization.k8s.io/aggregate-to-admin: "true"`（`-edit`、`-view`）ラベルを付けた ClusterRole を作る。

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: widget-viewer
  labels:
    rbac.authorization.k8s.io/aggregate-to-view: "true"
rules:
- apiGroups: ["example.com"]
  resources: ["widgets"]
  verbs: ["get", "list", "watch"]
```

- **権限昇格の防止**：Role・Binding を作る・更新するには、そのロールに含まれる権限を自分が持っているか、`escalate`／`bind` 動詞を持っている必要がある。

### 2.6 ServiceAccount とトークン

```bash
kubectl create serviceaccount app-sa -n dev
kubectl create token app-sa -n dev                      # 期限付きのトークンを発行（TokenRequest API）
kubectl create token app-sa -n dev --duration=1h
```

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: api-client
  namespace: dev
spec:
  serviceAccountName: app-sa
  automountServiceAccountToken: true     # false にするとトークンをマウントしない
  containers:
  - name: c
    image: busybox:1.37
    command: ["sleep", "3600"]
```

- **v1.24 以降、ServiceAccount を作っても Secret ベースのトークンは自動作成されない**。Pod には、期限付きで Pod に束縛された**投影トークン**（`projected` ボリューム）が自動でマウントされる（`/var/run/secrets/kubernetes.io/serviceaccount/`）。
- 長期トークンが要るときだけ、`type: kubernetes.io/service-account-token` の Secret を手で作る（安全でないので避ける）。
- ServiceAccount への権限付与の優先順位（安全な順）：アプリ専用の ServiceAccount に付ける → 名前空間の `default` に付けない → 広いグループには付けない。

### 2.7 証明書でユーザーを作る（CSR）

「人」を作る定番の実技。流れは **秘密鍵 → CSR → CertificateSigningRequest を作成 → 承認 → 証明書を取り出す → kubeconfig に登録 → Role/RoleBinding**。

```bash
openssl genrsa -out myuser.key 2048
openssl req -new -key myuser.key -out myuser.csr -subj "/CN=myuser"       # CN がユーザー名、O=グループ
cat myuser.csr | base64 | tr -d "\n"                                      # 下の request に貼る
```

```yaml
apiVersion: certificates.k8s.io/v1
kind: CertificateSigningRequest
metadata:
  name: myuser
spec:
  request: LS0tLS1CRUdJTiBDRVJUSUZJQ0FURSBSRVFVRVNULS0tLS0K   # base64 した CSR（ここは例）
  signerName: kubernetes.io/kube-apiserver-client
  expirationSeconds: 86400
  usages:
  - client auth
```

```bash
kubectl apply -f csr.yaml
kubectl get csr                                    # CONDITION は Pending
kubectl certificate approve myuser                 # 却下は deny
kubectl get csr myuser -o jsonpath='{.status.certificate}' | base64 -d > myuser.crt

kubectl config set-credentials myuser --client-key=myuser.key --client-certificate=myuser.crt --embed-certs=true
kubectl config set-context myuser --cluster=kubernetes --user=myuser
kubectl --context myuser auth whoami
kubectl create role developer --verb=create --verb=get --verb=list --verb=update --verb=delete --resource=pods
kubectl create rolebinding developer-binding-myuser --role=developer --user=myuser
```

- クライアント証明書用のサイナーは **`kubernetes.io/kube-apiserver-client`**、`usages` は **`client auth`**。
- `expirationSeconds` は証明書の有効期間を指定するもの（v1.22 以降）。**10 分より短くはできない**。

---

## 3. kubeconfig の操作

kubeconfig は `clusters`（接続先と CA）・`users`（資格情報）・`contexts`（クラスター＋ユーザー＋名前空間の組）・`current-context` を持つ。場所は既定で `~/.kube/config`、`KUBECONFIG` 環境変数または `--kubeconfig` で変えられる（`KUBECONFIG` は `:` 区切りで複数をマージ）。

```bash
kubectl config view                                  # マージ後の内容（--raw で証明書の中身も）
kubectl config get-contexts
kubectl config current-context
kubectl config use-context myuser
kubectl config set-context --current --namespace=dev      # 今のコンテキストの既定名前空間を変える
kubectl config set-cluster / set-credentials / set-context   # 追加
```

試験の実技では「**各問題の最初に指示される `kubectl config use-context <名前>` を必ず実行**」するのが基本。**別のクラスターで作業すると、正しくても得点にならない**。

---

## 4. 認可の確認でよく使う観点

| 症状 | 見る場所 |
| --- | --- |
| `Error from server (Forbidden): pods is forbidden: User "jane" cannot list resource "pods" in API group "" in the namespace "dev"` | メッセージが **誰・何の動詞・どのリソース・どのグループ・どの名前空間**かを示す。その組を `kubectl auth can-i ... --as` で再現し、Role / Binding のどれが足りないか探す |
| 名前空間は合っているのに効かない | Binding の `namespace` が Role の名前空間と一致しているか。RoleBinding は**自分の名前空間の中**でしか効かない |
| ServiceAccount に付けたつもりが効かない | `subjects` の `kind: ServiceAccount` に **`namespace` が必要**。`apiGroup` は書かない（`User`・`Group` だけ `rbac.authorization.k8s.io`） |
| 名前で絞ったら `list` や `create` ができない | `create` は名前で絞れない。`list` `watch` は `--field-selector=metadata.name=<名前>` を付けないと認可されない |

---

## 5. Helm（パッケージマネージャー）

**用語**：チャート（テンプレート＋既定値のパッケージ）、リリース（チャートをクラスターに入れた実体）、リポジトリ（チャートの置き場）、values（設定値）、リビジョン（リリースの履歴の番号）。リリースの情報は、リリースの名前空間に Secret として保存される（〔補足〕：既定のストレージ）。

> 公式の許可資料に helm.sh/docs が含まれるので、コマンドは `helm <コマンド> --help` と公式ドキュメントで確認できる。本章は **Helm v4.3.3**（手元で実行して確認）の出力に基づく。Helm 3 でも次の基本コマンドは同じ。

```bash
helm repo add metrics-server https://kubernetes-sigs.github.io/metrics-server/
helm repo update
helm search repo metrics-server                         # リポジトリ内のチャートを探す
helm show values metrics-server/metrics-server          # 既定の values を見る（show chart / readme / all も）
helm pull metrics-server/metrics-server --untar         # チャートを展開してダウンロード

helm template ms metrics-server/metrics-server -n kube-system --set 'args={--kubelet-insecure-tls}'   # ローカルでレンダリング（クラスター不要）
helm install ms metrics-server/metrics-server -n kube-system --create-namespace --set 'args={--kubelet-insecure-tls}'
helm install ms metrics-server/metrics-server -f my-values.yaml --version 3.14.0
helm list -A                                            # 全名前空間のリリース
helm status ms -n kube-system
helm get values ms -n kube-system                       # 指定した values（--all で既定込み）
helm upgrade ms metrics-server/metrics-server -n kube-system --set replicas=2
helm upgrade --install ms metrics-server/metrics-server -n kube-system   # 無ければ install、あれば upgrade
helm history ms -n kube-system                          # リビジョンの履歴
helm rollback ms 1 -n kube-system                       # リビジョン1 に戻す（新しいリビジョンとして記録される）
helm uninstall ms -n kube-system
helm lint ./mychart                                     # チャートの検査
helm create mychart                                     # 雛形の作成
```

実際に `helm template` したときの先頭の出力（チャート metrics-server 3.14.0 / アプリ 0.9.0、9つのオブジェクトが出る）は、通常の Kubernetes マニフェストの連なり。

- **`--set` が `-f` より優先**。複数の `-f` は後ろが優先。リスト値は `--set 'args={a,b}'`。文字列にしたい数値は `--set-string`。
- **名前空間は `-n`**。`--create-namespace` を付けなければ、無い名前空間には入れられない。**同じ名前でも名前空間が違えば別のリリース**。
- `helm upgrade` は**値を引き継がない**（既定）。前回の値を残すなら `--reuse-values`、または毎回 `-f` を付ける。`helm upgrade --install` が実技の定番。
- **Helm v4 の変更点**（手元の v4.3.3 のヘルプで確認）：`--atomic` は非推奨で **`--rollback-on-failure`**、`--force` は非推奨で **`--force-replace`**（旧名も動くが警告が出る）。`--wait` は引数なしで使うと `watcher` 方式（リソースの状態を監視）になる。リソースの適用は既定でサーバーサイド適用（`--server-side` の既定が true）。試験環境の Helm のバージョンは確認できていない〔補足〕ので、`helm --help` で手元の版に合わせる。
- 失敗したリリースが残って `cannot re-use a name that is still in use` になったら、`helm uninstall` するか `helm upgrade --install` を使う。

> **引っかけ**：`helm rollback` は**戻す操作が新しいリビジョンになる**（`history` に行が増える）。`helm uninstall` は既定でリビジョン履歴も消す。

---

## 6. Kustomize（YAML を書き換えずに重ねる）

**`kubectl` に内蔵**（`kubectl kustomize <ディレクトリ>` で出力、`kubectl apply -k <ディレクトリ>` で適用）。独立した `kustomize` コマンドも同じ形式を使う。手元で確認した版は kubectl v1.37.4 の内蔵 Kustomize v5.8.1 と、単体の v5.8.3（同じ入力から同じ出力）。

構成：**base（共通のマニフェスト）＋ overlay（環境ごとの上書き）**。各ディレクトリに `kustomization.yaml` を置く。

```text
base/                       overlays/prod/
  deployment.yaml             kustomization.yaml   ← resources: ../../base を参照
  service.yaml
  kustomization.yaml         ← resources: [deployment.yaml, service.yaml]
```

```yaml
# base/kustomization.yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
resources:
- deployment.yaml
- service.yaml
```

```yaml
# overlays/prod/kustomization.yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
namespace: prod
namePrefix: prod-
labels:
- pairs:
    env: prod
  includeSelectors: true
resources:
- ../../base
images:
- name: nginx
  newTag: "1.27.3"
replicas:
- name: web
  count: 3
configMapGenerator:
- name: web-config
  literals:
  - LOG_LEVEL=info
patches:
- target:
    kind: Deployment
    name: web
  patch: |-
    - op: add
      path: /spec/template/spec/containers/0/resources
      value:
        limits:
          memory: 256Mi
```

`kustomize build overlays/prod`（= `kubectl kustomize overlays/prod`）の実際の出力（base は `web` という名前の Deployment と Service、イメージ `nginx:1.27`、レプリカ 1）：

```text
apiVersion: v1
data:
  LOG_LEVEL: info
kind: ConfigMap
metadata:
  labels:
    env: prod
  name: prod-web-config-hf678c7m2b
  namespace: prod
---
apiVersion: v1
kind: Service
metadata:
  labels:
    env: prod
  name: prod-web
  namespace: prod
spec:
  ports:
  - port: 80
    targetPort: 80
  selector:
    app: web
    env: prod
---
apiVersion: apps/v1
kind: Deployment
metadata:
  labels:
    env: prod
  name: prod-web
  namespace: prod
spec:
  replicas: 3
  selector:
    matchLabels:
      app: web
      env: prod
  template:
    metadata:
      labels:
        app: web
        env: prod
    spec:
      containers:
      - image: nginx:1.27.3
        name: web
        ports:
        - containerPort: 80
        resources:
          limits:
            memory: 256Mi
```

読み取れること：`namePrefix` で Deployment と Service の名前に `prod-` が付き、`namespace` が全部に入る。`labels` の `includeSelectors: true` で**セレクターとテンプレートのラベルにも**`env: prod` が入る（Service の selector も追従）。`configMapGenerator` が作る ConfigMap の名前には**内容のハッシュ**（`-hf678c7m2b`）が付き、参照する側の名前も自動で書き換わる（内容が変わると名前が変わり、Pod が更新される）。

| 機能 | 書き方 | 用途 |
| --- | --- | --- |
| 名前・名前空間・ラベルの一括変更 | `namePrefix` `nameSuffix` `namespace` `labels` `commonAnnotations` | 環境ごとの区別 |
| イメージ・レプリカ数 | `images`（`newName` / `newTag`）、`replicas` | タグの差し替え |
| ConfigMap / Secret の生成 | `configMapGenerator` `secretGenerator`（リテラル・ファイル） | ハッシュ付きの名前で変更を Pod に伝える |
| パッチ | `patches`（`path:` または `patch:` のインライン。JSON 6902 でも戦略的マージでも書ける。`target` で対象を選ぶ） | 一部だけ上書き |

> **引っかけ**：`kubectl apply -k <ディレクトリ>` は**ディレクトリ**を渡す（`-f` ではない）。`kubectl apply -f kustomization.yaml` ではない。適用前の確認は `kubectl kustomize <ディレクトリ>`。
>
> **引っかけ**：古い資料の `bases:`・`commonLabels:`・`patchesStrategicMerge:` は非推奨。現行は `resources:`・`labels:`・`patches:`（`kustomize edit fix` で書き換えられる〔補足〕）。

### Helm と Kustomize の使い分け

| 観点 | Helm | Kustomize |
| --- | --- | --- |
| 仕組み | テンプレート（Go テンプレート）＋ values | 素の YAML に重ねる（テンプレート無し） |
| 配布 | チャートのリポジトリ・OCI レジストリ | Git のディレクトリ |
| 状態 | リリースの履歴を持ち、`rollback` できる | 履歴を持たない（適用するだけ） |
| 向く場面 | 第三者のソフトを入れる（CNI・Ingress コントローラー・metrics-server） | 自分のマニフェストの環境差分 |

「Helm と Kustomize でクラスターの部品を入れる」という項目の意味は、**チャートで入れる（`helm install`）か、公開されたマニフェストのディレクトリを `kubectl apply -k` で入れる**こと。

---

## 7. 拡張インターフェース（CNI・CSI・CRI など）

Kubernetes 本体は、ネットワーク・ストレージ・コンテナー実行の中身を持たず、**標準のインターフェース**を通して差し替える。

| インターフェース | 差し替える部品 | 誰が呼ぶ | 代表例 |
| --- | --- | --- | --- |
| **CRI**（Container Runtime Interface） | コンテナーの実行 | kubelet → ランタイム（gRPC、ソケット経由） | containerd・CRI-O |
| **CNI**（Container Network Interface） | Pod のネットワーク | ランタイム → CNI プラグイン（実行ファイルと設定） | Calico・Cilium・Flannel |
| **CSI**（Container Storage Interface） | ストレージ | kubelet・external-provisioner など → CSI ドライバー（gRPC） | 各クラウドのディスク、NFS、Ceph |
| デバイスプラグイン | GPU などのハードウェア | kubelet | ベンダーのプラグイン |

- **CRI**：kubelet は CRI でランタイムに「Pod のサンドボックスを作る」「コンテナーを起動する」を依頼する。ソケットは containerd の `/run/containerd/containerd.sock`。調査には `crictl`（`/etc/crictl.yaml` の `runtime-endpoint` に上のソケットを書くか、`--runtime-endpoint` を付ける）。**v1.24 で dockershim は削除**。
- **CNI**：Pod ネットワークの実装は **CNI プラグインが必須**で、無いと Pod は ContainerCreating のまま、ノードは NotReady になる。プラグインの設定は `/etc/cni/net.d/`、実行ファイルは `/opt/cni/bin/`（既定の場所〔補足〕）。**v1.24 で kubelet の `--network-plugin` `--cni-bin-dir` は削除され、CNI の管理はランタイムの役目**。CNI は **v0.4.0 以降**の仕様に準拠する必要があり、**v1.0.0 準拠が推奨**。
- **CNI の機能**：Pod への IP 割り当て、Pod 間の到達性、（実装によっては）NetworkPolicy の強制。**NetworkPolicy を作っても、対応する CNI でないと何も起きない**（ネットワークポリシーの章）。
- **CSI**：ストレージのベンダーが Kubernetes 本体を変更せずにドライバーを提供できる仕組み。StorageClass の `provisioner` に CSI ドライバー名（例 `ebs.csi.aws.com`）を書く。`kubectl get csidrivers`、`kubectl get csinodes`。
- **CRI/CNI/CSI の見分け方**：コンテナーを**動かす**のが CRI、Pod を**つなぐ**のが CNI、データを**保存する**のが CSI。

---

## 8. CRD とオペレーター

### 8.1 CRD（CustomResourceDefinition）

組み込み以外のリソースの種類を、API サーバーに**コードの変更なしで追加**する仕組み。CRD を作ると、API サーバーが新しい REST エンドポイントを提供し、`kubectl` でそのまま操作できる。

```yaml
apiVersion: apiextensions.k8s.io/v1
kind: CustomResourceDefinition
metadata:
  name: widgets.example.com          # 名前は「<plural>.<group>」でなければならない
spec:
  group: example.com
  scope: Namespaced                  # Namespaced か Cluster
  names:
    plural: widgets
    singular: widget
    kind: Widget
    shortNames:
    - wd
  versions:
  - name: v1
    served: true                     # この版を API で提供する
    storage: true                    # etcd に保存する版（ちょうど1つが true）
    schema:
      openAPIV3Schema:
        type: object
        properties:
          spec:
            type: object
            properties:
              size:
                type: integer
                minimum: 1
              color:
                type: string
            required: ["size"]
```

カスタムリソース（CR）：

```yaml
# skip-check: カスタムリソース。スキーマは上の CRD が持つ（API サーバーに適用して初めて検証される）
apiVersion: example.com/v1
kind: Widget
metadata:
  name: w1
spec:
  size: 3
  color: blue
```

- `v1` の CRD では**構造化スキーマ（structural schema）が必須**。スキーマに無いフィールドは**刈り取り（pruning）**で捨てられる。捨てたくない部分だけ `x-kubernetes-preserve-unknown-fields: true`。
- CRD を消すと、**そのカスタムリソースもすべて消える**。
- 確認：`kubectl get crd`、`kubectl api-resources | grep example.com`、`kubectl explain widget.spec`、`kubectl get widgets -A`。短縮名が使える（`kubectl get wd`）。
- RBAC は `apiGroups: ["example.com"]`、`resources: ["widgets"]` で書く（2.5 節の集約ClusterRole の例）。

### 8.2 オペレーター

**オペレーターとは、カスタムリソースを見張って望む状態に近づける「コントローラー」＋その CRD**。人間の運用者の知識（デプロイ・バックアップ・アップグレード・フェイルオーバー）をコードにしたもの。Kubernetes の制御ループと同じ考え方。

```text
利用者が CR（例：Database）を作る → オペレーターの Pod（Deployment で動く）が検知
→ StatefulSet・Service・Secret などを作る／維持する → CR の status に結果を書く
```

試験の実技の型：

1. **オペレーターを入れる**：配布元の手順に従い、`helm install`（チャート）か `kubectl apply -f`／`kubectl apply -k`（マニフェスト）。**CRD がオペレーターより先に入る**ことが多い。
2. **入ったことを確かめる**：`kubectl get crd`、オペレーターの Deployment（`kubectl get deploy -n <名前空間>`）、ログ（`kubectl logs deploy/<名前>`）。
3. **CR を作る**：`kubectl apply -f cr.yaml`。`kubectl get <kind> -o yaml` の `status` を見て、期待したオブジェクト（Pod・Service など）が増えたか確認。
4. **設定を変える**：CR の `spec` を編集すると、オペレーターが差分を反映する（直接 Pod を編集しない。戻される）。

> **引っかけ**：CRD は「リソースの種類の定義」、CR は「その実体」。**CRD だけを入れても何も動かない**（動かすのはオペレーター＝コントローラー）。

---

## 9. まとめ：よく混同する点

| 比べるもの | 違い |
| --- | --- |
| Role と ClusterRole | Role は名前空間内だけ。ClusterRole は名前空間を持たないリソース・非リソース URL・全名前空間をカバーできる |
| RoleBinding と ClusterRoleBinding | RoleBinding は Role／ClusterRole を**その名前空間だけ**に付与。ClusterRoleBinding は全体 |
| RoleBinding + ClusterRole | 名前空間内に閉じた権限（共通ロールの使い回し） |
| `User` と `ServiceAccount` | User は API オブジェクトではない（証明書やトークンで決まる）。ServiceAccount は名前空間内の API オブジェクトで Pod が使う |
| Helm と Kustomize | テンプレート＋リリース管理と、素の YAML の上書き |
| `helm upgrade` と `helm rollback` | 値の変更・版の更新と、過去のリビジョンへの復帰（新しいリビジョンとして記録） |
| `helm template` と `helm install` | 前者はローカルで展開するだけ。後者はクラスターに入れる |
| CRD・CR・オペレーター | 種類の定義／実体／実体を見張って動くコントローラー |
| CRI・CNI・CSI | 実行／ネットワーク／ストレージ |

---

## 10. 事実 → URL

| 事実 | URL |
| --- | --- |
| RBAC のオブジェクト・動詞・既定ロール・集約ロール・`roleRef` の不変性・`kubectl create role` の例・ServiceAccount の既定の権限 | https://kubernetes.io/docs/reference/access-authn-authz/rbac/ |
| ServiceAccount・`kubectl create token`・v1.24 以降は Secret を自動作成しない・投影トークン | https://kubernetes.io/docs/reference/access-authn-authz/service-accounts-admin/ |
| 証明書でユーザーを作る手順（CSR・`signerName`・`certificate approve`・`set-credentials`） | https://kubernetes.io/docs/tasks/tls/certificate-issue-client-csr/ |
| CSR の API・`expirationSeconds`（v1.22 以降、最短 10 分） | https://kubernetes.io/docs/reference/access-authn-authz/certificate-signing-requests/ ・ https://kubernetes.io/docs/tasks/tls/certificate-issue-client-csr/ |
| kubeconfig の操作 | https://kubernetes.io/docs/tasks/access-application-cluster/configure-access-multiple-clusters/ |
| Kustomize（`kubectl apply -k`・`kubectl kustomize`） | https://kubernetes.io/docs/tasks/manage-kubernetes-objects/kustomization/ |
| CRI のソケット・containerd・CRI-O | https://kubernetes.io/docs/setup/production-environment/container-runtimes/ |
| CNI の要件（v0.4.0 以降・v1.0.0 推奨）・v1.24 での kubelet のフラグ削除 | https://kubernetes.io/docs/concepts/extend-kubernetes/compute-storage-net/network-plugins/ |
| CRD（構造化スキーマ・`scope`・`served`/`storage`・刈り取り） | https://kubernetes.io/docs/tasks/extend-kubernetes/custom-resources/custom-resource-definitions/ |
| オペレーターパターン | https://kubernetes.io/docs/concepts/extend-kubernetes/operator/ |
| カスタムリソース | https://kubernetes.io/docs/concepts/extend-kubernetes/api-extension/custom-resources/ |
| Helm のコマンドとフラグ（`--atomic` → `--rollback-on-failure` など）、metrics-server チャート 3.14.0 | 手元で helm v4.3.3（公開の sha256 を確認）を実行して確認。公式ドキュメント https://helm.sh/docs/ |
| `kustomize build` の出力 | 手元で kustomize v5.8.3 と kubectl v1.37.4 を実行して確認 |
| kubeadm のインストール手順で CNI を別途入れる | https://kubernetes.io/docs/setup/production-environment/tools/kubeadm/create-cluster-kubeadm/ |

〔補足〕を付けた点（Helm のリリース保存先、試験環境の Helm のバージョン、CNI の既定ディレクトリ、`kustomize edit fix`）は、カードにしない。
