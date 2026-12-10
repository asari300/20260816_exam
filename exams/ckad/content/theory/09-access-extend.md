---
title: 認証・認可・アドミッション制御と ServiceAccount、CRD とオペレーターの利用
order: 9
field: アプリケーションの環境・構成・セキュリティ
desc: API サーバーのリクエストの3段階・認証の方式と 401／403・RBAC の最小の作り方と確認・アドミッション制御（変更用と検証用・既定のプラグイン）・ServiceAccount の作成と Pod での使い方・CRD とカスタムリソースを使う・オペレーターの入れ方
---

# 認証・認可・アドミッション制御と ServiceAccount、CRD とオペレーターの利用

「アプリケーションの環境・構成・セキュリティ」（25%）の3項目。**アプリ開発者の視点**：API を使う側として、権限を与え、確かめ、拡張されたリソースを使う。対象は Kubernetes v1.37。クラスター管理側の詳細（証明書の発行・ロールの設計など）は CKA の範囲。

| カリキュラムの項目（原文の言い換え） | 節 |
| --- | --- |
| 認証・認可・アドミッション制御を理解する | 1〜3 |
| ServiceAccount を理解する | 4 |
| Kubernetes を拡張するリソース（CRD・オペレーター）を見つけて使う | 5・6 |

---

## 1. API へのリクエストの3段階

API サーバーに届いたリクエストは、次の順に通る。

| 段階 | 問い | 失敗したときの HTTP |
| --- | --- | --- |
| **認証**（Authentication） | あなたは誰か | **401 Unauthorized** |
| **認可**（Authorization） | その操作を許されているか | **403 Forbidden** |
| **アドミッション制御**（Admission control） | 内容を検査する・書き換える | 拒否は 403 などで理由付き（`admission webhook ... denied the request` など） |

- **アドミッション制御は、作成・更新・削除に効く**。**読み取り（get・list・watch）には効かない**。
- `kubectl` の `error: You must be logged in to the server (Unauthorized)` は**認証**の失敗（kubeconfig の資格情報）。`Error from server (Forbidden): pods is forbidden: User "jane" cannot list resource "pods" ...` は**認可**の失敗。メッセージに**誰が・何を・どの名前空間で**が書いてあるので、そのまま RBAC に必要な権限になる。

---

## 2. 認証：誰かを決める

- Kubernetes は、クライアント証明書・ベアラートークン・認証プロキシなどのプラグインで認証する。結果は **ユーザー名・UID・グループ・追加情報**。値は認証側では意味を持たず、**認可側が解釈する**。
- **人間のユーザーは API オブジェクトではない**（`kubectl get users` は無い）。クライアント証明書の CN（ユーザー名）と O（グループ）、OIDC のトークンなどで決まる。
- **ServiceAccount は API オブジェクト**で、Pod 内のプロセスの ID。ユーザー名は `system:serviceaccount:<名前空間>:<名前>`。
- 主な方式：

| 方式 | 誰が使う | 備考 |
| --- | --- | --- |
| X.509 クライアント証明書 | 人・コンポーネント（kubeconfig の `client-certificate`） | CN がユーザー名、O がグループ |
| ServiceAccount のトークン | Pod 内のプロセス | 投影ボリュームで Pod に渡される。署名付きの JWT |
| OIDC などのトークン | 外部の ID プロバイダーと連携した人 | |
| ブートストラップ・トークン | ノードの参加 | |

- **匿名リクエスト**：他の方式で拒否されなかった認証情報なしのリクエストは、有効なら `system:anonymous`（グループ `system:unauthenticated`）として扱われる。RBAC では明示的な許可が無ければ何もできない。
- 自分が誰として認証されているか：`kubectl auth whoami`。自分の kubeconfig の確認：`kubectl config view --minify`。

---

## 3. 認可とアドミッション制御

### 認可（RBAC）を最小で作る

**認可モード**には `Node`・`RBAC`・`ABAC`・`Webhook`・`AlwaysAllow`・`AlwaysDeny` がある。通常は `Node` と `RBAC` を使う。

RBAC の考え方：**Role（何をしてよいか）＋ RoleBinding（誰に与えるか）**。権限は足し算だけで、拒否のルールは無い。

| オブジェクト | 範囲 | 役割 |
| --- | --- | --- |
| Role | 名前空間 | その名前空間の権限の集まり |
| ClusterRole | クラスター全体 | 名前空間を持たないリソース・全名前空間の権限・使い回すロール |
| RoleBinding | 名前空間 | Role **または ClusterRole** を、**その名前空間の中だけ**で主体に与える |
| ClusterRoleBinding | クラスター全体 | ClusterRole をクラスター全体で与える |

```bash
kubectl create role pod-reader -n dev --verb=get,list,watch --resource=pods            # Role
kubectl create rolebinding read-pods -n dev --role=pod-reader --serviceaccount=dev:app-sa   # ServiceAccount に与える（名前空間:名前）
kubectl create rolebinding read-pods-user -n dev --role=pod-reader --user=jane --group=devs
kubectl create rolebinding view-dev -n dev --clusterrole=view --serviceaccount=dev:app-sa   # 既定の ClusterRole を名前空間内だけで
kubectl auth can-i list pods -n dev --as=system:serviceaccount:dev:app-sa    # 与えた後に確かめる
kubectl auth can-i delete pods -n dev --as=system:serviceaccount:dev:app-sa  # no（与えていない）
kubectl auth can-i --list -n dev --as=system:serviceaccount:dev:app-sa       # できることの一覧
```

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: pod-reader
  namespace: dev
rules:
- apiGroups: [""]                    # コアグループは空文字
  resources: ["pods", "pods/log"]    # サブリソースは resource/sub
  verbs: ["get", "list", "watch"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: read-pods
  namespace: dev
subjects:
- kind: ServiceAccount
  name: app-sa
  namespace: dev                     # ServiceAccount は名前空間も書く
roleRef:
  kind: Role                         # Role か ClusterRole
  name: pod-reader
  apiGroup: rbac.authorization.k8s.io
```

- **動詞（verbs）**：`get`・`list`・`watch`・`create`・`update`・`patch`・`delete`・`deletecollection`。`apiGroups` は Deployment なら `apps`、Job なら `batch`、Ingress と NetworkPolicy は `networking.k8s.io`、Pod・Service・ConfigMap・Secret はコア（`""`）。
- **`roleRef` は作成後に変更できない**（作り直す）。
- **既定のロール**（ClusterRole）：`view`（読み取り。Secret と Role は読めない）・`edit`（読み書き。Role と RoleBinding は見ることも変更することもできない。Secret は読める）・`admin`（名前空間内の管理。Role も作れる）・`cluster-admin`（すべて）。
- RoleBinding が ClusterRole を参照すると、権限は**その RoleBinding の名前空間に限られる**。
- 失敗の読み方：`Forbidden` のメッセージの `User "..."`（誰）・`cannot <動詞> resource "<リソース>"`・`in the namespace "..."`・`in API group "..."` から、必要な Role を作る。
- Pod の設定（`kubectl create`）の雛形を `--dry-run=client -o yaml` で作れる。

### アドミッション制御

認可の後、**オブジェクトが保存される前**に、内容を**変更**（mutating）または**検証**（validating）する仕組み。**変更用が先、検証用が後**。どちらかが拒否すると、リクエスト全体が拒否される。

| 種類 | 役割 | 例 |
| --- | --- | --- |
| 変更用（Mutating） | 内容を書き換える | `ServiceAccount`（既定の ServiceAccount を入れる）・`DefaultStorageClass`・`DefaultIngressClass`・`LimitRanger`（requests/limits の既定値を補う）・`DefaultTolerationSeconds` |
| 検証用（Validating） | 条件に合わなければ拒否する | `ResourceQuota`・`PodSecurity`（Pod Security Admission）・`LimitRanger`（範囲の検査）・`NamespaceLifecycle` |
| 拡張点 | 管理者が独自のルールを足す | **admission webhook**（`ValidatingAdmissionWebhook`・`MutatingAdmissionWebhook`：外部の HTTP サービスを呼ぶ）、**ValidatingAdmissionPolicy**（CEL 式で宣言する検証）、MutatingAdmissionPolicy（CEL 式による変更） |

- アドミッションのプラグインは **kube-apiserver に組み込まれていて、クラスター管理者だけが設定できる**（`--enable-admission-plugins`・`--disable-admission-plugins`）。開発者は設定しない。開発者が出会うのは、**拒否のメッセージ**と、**値が補われていた**（既定値が入った）という現象。
- v1.37 で既定で有効なもの：`CertificateApproval`・`CertificateSigning`・`CertificateSubjectRestriction`・`DefaultIngressClass`・`DefaultStorageClass`・`DefaultTolerationSeconds`・`LimitRanger`・`MutatingAdmissionPolicy`・`MutatingAdmissionWebhook`・`NamespaceLifecycle`・`PersistentVolumeClaimResize`・`PodSecurity`・`Priority`・`ResourceQuota`・`RuntimeClass`・`ServiceAccount`・`StorageObjectInUseProtection`・`TaintNodesByCondition`・`ValidatingAdmissionPolicy`・`ValidatingAdmissionWebhook`（公式の説明にある一覧）。
- **ResourceQuota・LimitRange・Pod Security Admission は、開発者が直接出会うアドミッション**（7 章・10 章）。「Pod の作成が `forbidden` で拒否される」「書いていない requests が入っている」は、アドミッション制御の働き。

```bash
kubectl apply -f pod.yaml
# Error from server (Forbidden): error when creating "pod.yaml": pods "x" is forbidden: exceeded quota: ...        ← ResourceQuota
# Error from server (Forbidden): ... violates PodSecurity "restricted:latest": ...                                ← Pod Security Admission
# Error from server (Forbidden): ... admission webhook "x.example.com" denied the request: ...                    ← 独自の webhook
kubectl get pod web -n dev -o jsonpath='{.spec.containers[0].resources}{"\n"}'   # LimitRange が補った値が見える
```

> **引っかけ**：401 は「誰か分からない」（認証の失敗）、403 は「誰かは分かったが許されない」（認可の失敗、またはアドミッションの拒否）。RBAC に**拒否のルールは無い**ので、許可を足すか足さないかだけ。

---

## 4. ServiceAccount

**ServiceAccount**（SA）は、Pod 内のプロセスが API サーバーに対して名乗る ID。名前空間に属する。

```bash
kubectl create serviceaccount app-sa -n dev
kubectl get serviceaccount -n dev
kubectl create token app-sa -n dev                      # 期限付きのトークンを発行（TokenRequest API）
kubectl create token app-sa -n dev --duration=1h
kubectl set serviceaccount deployment/web app-sa -n dev  # Deployment の Pod に SA を付ける
kubectl patch serviceaccount default -n dev -p '{"automountServiceAccountToken": false}'
```

```yaml
apiVersion: v1
kind: ServiceAccount
metadata:
  name: app-sa
  namespace: dev
automountServiceAccountToken: false       # SA の既定：トークンを Pod に入れない（Pod 側で上書き可）
---
apiVersion: v1
kind: Pod
metadata:
  name: api-client
  namespace: dev
spec:
  serviceAccountName: app-sa              # 省略すると、その名前空間の default
  automountServiceAccountToken: true      # Pod 側の指定が SA の指定より優先
  containers:
  - name: c
    image: busybox:1.37
    command: ["sleep", "3600"]
```

- **`serviceAccountName` を省略すると、その名前空間の `default` ServiceAccount** が使われる。`default` は、**API の探索用の権限以外は何も持たない**（RBAC が有効なとき）。名前空間を作ると自動で作られ、消しても作り直される。
- **v1.22 以降、Pod には短期間で自動更新される投影トークン**（TokenRequest で発行。`projected` ボリューム）が `/var/run/secrets/kubernetes.io/serviceaccount/` にマウントされる（`token`・`ca.crt`・`namespace`）。**v1.24 以降、SA を作っても Secret のトークンは自動作成されない**。
- **API を使わない Pod は `automountServiceAccountToken: false`** にして、トークンを入れない（漏れたときの被害を減らす）。SA と Pod の両方に書けて、**Pod の指定が優先**。
- **Pod の `serviceAccountName` は、作成後に変更できない**（Deployment ならテンプレートを変えて更新する）。
- 権限の付け方：**アプリ専用の SA を作る → 必要最小限の Role を作る → RoleBinding で SA に結ぶ**（3節）。`default` に権限を付けない。
- `imagePullSecrets` を SA に付けると、その SA を使う全 Pod に効く（1 章 9 節）。

### Pod の中から API を呼ぶ

```bash
# Pod の中で（curl が使える場合）
SA=/var/run/secrets/kubernetes.io/serviceaccount
TOKEN=$(cat $SA/token)
NS=$(cat $SA/namespace)
curl --cacert $SA/ca.crt -H "Authorization: Bearer $TOKEN" https://kubernetes.default.svc/api/v1/namespaces/$NS/pods
```

- API サーバーには、Pod から `kubernetes.default.svc` という名前でつながる。403 になるなら、SA に権限が無い（RBAC を足す）。401 ならトークンの問題（`automountServiceAccountToken: false` で入っていない、など）。

---

## 5. CRD：Kubernetes を拡張するリソースを使う

**CRD（CustomResourceDefinition）**は、API サーバーに**新しいリソースの種類を追加**する。CRD を入れると、その種類（**カスタムリソース、CR**）が `kubectl` で普通のリソースのように扱える。

| 用語 | 意味 |
| --- | --- |
| CRD | 新しい種類の**定義**（名前・スコープ・スキーマ）。クラスター全体のリソース |
| CR（カスタムリソース） | その種類の**実体**（YAML で書いて `kubectl apply`） |
| コントローラー／オペレーター | CR を見張って、望む状態に近づけるプログラム（無いと CR は「データ」でしかない） |

### 使う側の手順（開発者）

```bash
kubectl get crd                                       # どんな種類が追加されているか
kubectl get crd widgets.example.com -o yaml           # 定義（スキーマ・スコープ・バージョン・短縮名）
kubectl api-resources | grep example.com              # 種類・短縮名・名前空間の要否・kind
kubectl explain widget                                # フィールドの説明（CRD のスキーマから）
kubectl explain widget.spec
kubectl apply -f widget.yaml                          # CR を作る
kubectl get widgets -n dev                            # 一覧（短縮名 wd でもよい）
kubectl get widget w1 -n dev -o yaml
kubectl describe widget w1 -n dev
kubectl delete widget w1 -n dev
```

```yaml
apiVersion: apiextensions.k8s.io/v1
kind: CustomResourceDefinition
metadata:
  name: widgets.example.com          # 名前は <plural>.<group>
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
    additionalPrinterColumns:        # kubectl get の列
    - name: Size
      type: integer
      jsonPath: .spec.size
```

```yaml
# skip-check: カスタムリソース。スキーマは上の CRD が持つ（API サーバーに適用して初めて検証される）
apiVersion: example.com/v1
kind: Widget
metadata:
  name: w1
  namespace: dev
spec:
  size: 3
  color: blue
```

- CR の `apiVersion` は **`<group>/<version>`**（CRD の `spec.group` と `versions[].name`）、`kind` は CRD の `names.kind`。**CRD が先、CR が後**（CRD が無いと `no matches for kind "Widget"`）。
- CR は**スキーマで検証される**。`size` が 0 や文字列だと `The Widget "w1" is invalid: spec.size: ...` で拒否される。`required` の項目が無くても拒否。
- **スキーマに無いフィールドは、保存時に切り捨てられる（刈り取り）**。
- **CRD を削除すると、そのカスタムリソースもすべて消える**。
- **スコープ**：`Namespaced` なら `-n` が要る。`Cluster` なら名前空間なし。
- RBAC では、`apiGroups: ["example.com"]`・`resources: ["widgets"]` で CR の権限を書く（組み込みの `view`・`edit` に足すには集約ロールを使う〔管理者の仕事〕）。

---

## 6. オペレーター

**オペレーター**は、**CR を見張るコントローラー**（＋ CRD）。人間の運用者の手順（デプロイ・バックアップ・アップグレード・フェイルオーバー）をコードにしたもの。Kubernetes の「望む状態に近づけ続ける」制御ループと同じ考え方。

```text
利用者が CR（例：Database）を作る → オペレーターの Pod（Deployment で動く）が検知
→ StatefulSet・Service・Secret などを作る／維持する → CR の status に結果を書く
```

### 入れて使う（開発者の手順）

1. **配布元の手順に従って入れる**：Helm（`helm install ...`）か、マニフェスト（`kubectl apply -f ...`／`kubectl apply -k ...`）。**CRD が先に入る**。ready-made のオペレーターは OperatorHub.io などで探せる。
2. **入ったことを確かめる**：`kubectl get crd`・`kubectl get deploy -n <オペレーターの名前空間>`・`kubectl logs deploy/<名前> -n <名前空間>`。
3. **CR を作る**：`kubectl explain <kind>.spec` で項目を調べ、YAML を書いて `kubectl apply -f`。
4. **結果を見る**：`kubectl get <kind> -o yaml` の `status`、オペレーターが作った Pod・Service（`kubectl get all`）。
5. **設定を変える**：CR の `spec` を編集する（オペレーターが作った Pod を直接編集しても、戻される）。

> **引っかけ**：CRD は「種類の定義」、CR は「実体」、オペレーターは「CR を実現する動くコード」。**CRD だけ入れても何も動かない**。CRD を消すと CR も消える。

---

## 7. まとめ：よく混同する点

| 比べるもの | 違い |
| --- | --- |
| 401 と 403 | 認証の失敗（誰か分からない）／認可の失敗かアドミッションの拒否（許されない） |
| 認証・認可・アドミッション | 誰か／許されているか／内容の検査と書き換え（作成・更新・削除のみ） |
| 変更用と検証用のアドミッション | 値を書き換える（先）／条件で拒否する（後） |
| Role と ClusterRole | 名前空間／クラスター全体（RoleBinding で名前空間内に限って使える） |
| RoleBinding と ClusterRoleBinding | 名前空間内だけ／クラスター全体 |
| ユーザーと ServiceAccount | API オブジェクトではない（証明書など）／名前空間のオブジェクト（Pod の ID） |
| `default` ServiceAccount と専用の SA | 権限なし（探索用のみ）／必要な権限だけを結ぶ |
| `automountServiceAccountToken`（SA と Pod） | Pod の指定が優先。`false` でトークンを入れない |
| CRD・CR・オペレーター | 種類の定義／実体／CR を実現するコントローラー |
| `kubectl auth can-i` と `--as` | 自分／他者（ServiceAccount は `system:serviceaccount:名前空間:名前`）の権限の確認 |

---

## 8. 事実 → URL（v1.37）

| 事実 | URL |
| --- | --- |
| API アクセスの3段階（認証・認可・アドミッション）、アドミッションは読み取りに効かない・変更用が先で検証用が後 | https://kubernetes.io/docs/concepts/security/controlling-access/ ・ https://kubernetes.io/docs/reference/access-authn-authz/admission-controllers/ |
| 認証（方式・ユーザーは API オブジェクトでない・匿名リクエスト・`kubectl auth whoami`） | https://kubernetes.io/docs/reference/access-authn-authz/authentication/ |
| 認可モード（`Node`・`RBAC`・`ABAC`・`Webhook`・`AlwaysAllow`・`AlwaysDeny`） | https://kubernetes.io/docs/reference/access-authn-authz/authorization/ |
| RBAC（Role・ClusterRole・Binding・`roleRef` の不変・既定のロール・`kubectl create role／rolebinding`・`auth can-i`） | https://kubernetes.io/docs/reference/access-authn-authz/rbac/ |
| アドミッション制御（4つの拡張点・既定で有効なプラグイン・`--enable-admission-plugins`・LimitRanger・ResourceQuota・PodSecurity） | https://kubernetes.io/docs/reference/access-authn-authz/admission-controllers/ ・ https://kubernetes.io/docs/reference/access-authn-authz/extensible-admission-controllers/ |
| ServiceAccount（`default`・投影トークン・`automountServiceAccountToken`・`kubectl create token`） | https://kubernetes.io/docs/concepts/security/service-accounts/ ・ https://kubernetes.io/docs/tasks/configure-pod-container/configure-service-account/ |
| Pod から API を呼ぶ（`kubernetes.default.svc`・`token`・`ca.crt`・`namespace`） | https://kubernetes.io/docs/tasks/run-application/access-api-from-pod/ |
| CRD（`served`・`storage`・構造化スキーマ・刈り取り・スコープ・`additionalPrinterColumns`） | https://kubernetes.io/docs/tasks/extend-kubernetes/custom-resources/custom-resource-definitions/ ・ https://kubernetes.io/docs/concepts/extend-kubernetes/api-extension/custom-resources/ |
| オペレーターパターン・OperatorHub.io | https://kubernetes.io/docs/concepts/extend-kubernetes/operator/ |
| `kubectl create role`／`rolebinding`／`serviceaccount`／`token`・`kubectl set serviceaccount` | 手元の kubectl v1.37.4 の `--help` で確認 |

〔補足〕を付ける点は無い。一覧の既定のアドミッション・プラグインは公式ページの記述（v1.37）による。ほかの版では変わりうるので、設問に版を明記する。
