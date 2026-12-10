---
title: Helm と Kustomize（既存パッケージのデプロイと、環境ごとの差分の重ね方）
order: 4
field: アプリケーションのデプロイ
desc: Helm のチャート・リリース・リポジトリ・values・install／upgrade／rollback／uninstall・template と lint・Kustomize の base と overlay・images／replicas／patches／generators・Helm との使い分け
---

# Helm と Kustomize

「アプリケーションのデプロイ」（20%）の後半2項目。前章が Kubernetes 本体の仕組み（Deployment・Service）、本章は**マニフェストの束を扱う道具**。対象は Kubernetes v1.37。

| カリキュラムの項目（原文の言い換え） | 節 |
| --- | --- |
| Helm で既存のパッケージをデプロイする | 1〜3 |
| Kustomize | 4〜6 |

> 試験中に参照できる資料に **helm.sh/docs** が含まれる。コマンドは `helm <コマンド> --help` でも確認できる。Kustomize は `kubectl` に内蔵で、`kubectl kustomize` と `kubectl apply -k` が使える。
> 本章の Helm は **v4.3.3**、Kustomize は kubectl v1.37.4 内蔵の **v5.8.1**（と単体の v5.8.3）を手元で実行して確認した。

---

## 1. Helm の用語

| 用語 | 意味 |
| --- | --- |
| **チャート** | マニフェストのテンプレートと既定値をまとめたパッケージ（`Chart.yaml`・`values.yaml`・`templates/`・`charts/`） |
| **リポジトリ** | チャートの置き場（`index.yaml` を持つ HTTP サーバー）。OCI レジストリに置くこともある |
| **リリース** | チャートをクラスターに入れた**実体**（名前を持つ）。同じチャートを別の名前で何度も入れられる |
| **values** | チャートの設定値。`values.yaml` が既定で、`-f` や `--set` で上書きする |
| **リビジョン** | リリースの変更履歴の番号（install で 1、upgrade・rollback のたびに増える） |

- **名前空間ごとにリリースが管理される**。同じ名前でも名前空間が違えば別のリリース。`-n 名前空間` を付け忘れると、別の名前空間のリリースが見えない。

---

## 2. 既存のパッケージを入れる：基本の流れ

```bash
helm repo add bitnami https://charts.bitnami.com/bitnami      # リポジトリを登録（名前 URL）
helm repo update                                              # 一覧を更新
helm repo list
helm search repo nginx                                        # 登録済みのリポジトリから探す
helm search repo nginx --versions                             # 全バージョン
helm show values bitnami/nginx                                # 既定の values を読む（show chart / readme / all も）

helm install web bitnami/nginx -n dev --create-namespace --set replicaCount=2    # リリース名 チャート
helm install web bitnami/nginx -f my-values.yaml --version 18.2.0                # values ファイルとバージョン
helm install web ./mychart                                    # ローカルのディレクトリのチャート
helm install web oci://registry.example.com/charts/nginx --version 1.2.3         # OCI レジストリ
helm install --generate-name bitnami/nginx                    # 名前を自動で付ける

helm list -n dev                                              # リリース一覧（-A で全名前空間）
helm status web -n dev                                        # 状態と NOTES
helm get values web -n dev                                    # 指定した値（-a で既定を含む全部）
helm get manifest web -n dev                                  # 実際に入れたマニフェスト
helm history web -n dev                                       # リビジョン
```

（上のリポジトリ名・チャート名は書式の例。チャートのバージョンはその時点のものを `helm search repo` で確認する。）

- **`helm install` の第1引数がリリース名、第2引数がチャート**（`リポジトリ名/チャート名`、パス、OCI の URL のいずれか）。
- `--create-namespace` を付けなければ、無い名前空間には入れられない。
- チャートの中身は **ローカルで確認できる**（クラスター不要）：`helm template`・`helm lint`・`helm install --dry-run=client`・`helm show`・`helm pull --untar`。

```bash
helm template web ./mychart --set replicaCount=3 --set image.tag=1.27   # レンダリングした YAML を出力
helm template web ./mychart -s templates/deployment.yaml                  # 1つのテンプレートだけ（-s は --show-only）
helm template web ./mychart | kubectl apply -f -                          # 出力をそのまま kubectl で適用もできる
helm install web ./mychart --dry-run=client                               # クラスターに触れずに模擬実行
helm lint ./mychart                                                       # チャートの検査
helm create mychart                                                       # チャートの雛形を作る
helm package ./mychart                                                    # mychart-0.1.0.tgz を作る
```

実機で確認した動作（v4.3.3）：`helm create mychart` が `Chart.yaml`・`values.yaml`・`templates/`（`deployment.yaml`・`service.yaml`・`ingress.yaml`・`hpa.yaml`・`serviceaccount.yaml` など）を作る。`helm template web mychart --set replicaCount=3 --set image.tag=1.27` の出力は `replicas: 3` と `image: "nginx:1.27"`、`--set service.type=NodePort` で Service が `type: NodePort` になる。

---

## 3. 更新・ロールバック・削除と values の扱い

```bash
helm upgrade web bitnami/nginx -n dev --set replicaCount=3        # 設定を変えて更新（リビジョン 2）
helm upgrade --install web bitnami/nginx -n dev -f my-values.yaml # 無ければ install、あれば upgrade
helm upgrade web bitnami/nginx -n dev --reuse-values --set replicaCount=4   # 前回の values を残して一部だけ変える
helm history web -n dev                                           # REVISION・STATUS・DESCRIPTION
helm rollback web 1 -n dev                                        # リビジョン 1 の内容に戻す（新しいリビジョン 3 になる）
helm uninstall web -n dev                                         # リリースを削除（履歴も消える）
helm uninstall web -n dev --keep-history                          # 履歴を残す
helm list -n dev --failed                                         # 失敗したリリース（--pending・--uninstalled も）
```

- **values の優先順位（強い順）**：`--set`（と `--set-string`・`--set-file`） ＞ `-f`（複数あれば後ろが強い） ＞ チャートの `values.yaml`。
- `--set` の書き方：`a.b=1`（入れ子）・`list={a,b}`（リスト）・`a.b\.c=1`（キーにドットを含む）。**数字に見える文字列を文字列にしたいときは `--set-string`**。複雑なものは `-f` のファイルにする。
- **`helm upgrade` は、既定では前回の `--set` を引き継がない**。チャートの `values.yaml` ＋今回指定した分になる。前回の値を残したいなら `--reuse-values`、または毎回同じ `-f` を付ける。実技では `-f` を毎回付けるのが安全。
- **`helm rollback` は新しいリビジョンを作る**（`history` に行が増える。戻る先のリビジョンの内容を再適用する）。
- **失敗時の自動巻き戻し**：Helm v4 は `--rollback-on-failure`（v3 では `--atomic`）。`--wait` で、リソースが Ready になるまで待つ。`--timeout` の既定は 5 分。
- `helm uninstall` が名前を解放する。**`cannot re-use a name that is still in use`** は同じ名前のリリースが残っているとき。`helm list --failed`（`--pending` も）で探して `uninstall` するか、`helm upgrade --install` にする。
- **Kubernetes のマニフェストを直接 `kubectl edit` した変更は、次の `helm upgrade` で上書きされる**。変更は values かチャート側で行う。

### 典型的な実技の型

1. 指定のリポジトリを `helm repo add`（URL は問題文に書いてある）→ `helm repo update`
2. `helm search repo ...` でチャートと版を確認
3. `helm show values ...` で、設定したい項目のキーを確認
4. `helm install リリース名 チャート -n 名前空間 --create-namespace --set キー=値`（または `-f`）
5. `helm list -n 名前空間`・`kubectl get all -n 名前空間` で確認

> **引っかけ**：`helm install` と `kubectl apply` は別物。`helm rollback` は Kubernetes の `kubectl rollout undo` とは別の仕組み（Helm はリリースの履歴を自分で持つ）。`helm uninstall` は既定で履歴も消すので、戻せなくなる。

---

## 4. Kustomize：YAML を書き換えずに重ねる

**`kubectl` に内蔵**。`kubectl kustomize <ディレクトリ>` で出力、`kubectl apply -k <ディレクトリ>` で適用する（**`-k` はディレクトリを渡す**。`-f` ではない）。`kubectl diff -k`・`kubectl delete -k`・`kubectl get -k` も使える。

構成：**base（共通のマニフェスト）＋ overlay（環境ごとの上書き）**。各ディレクトリに **`kustomization.yaml`**（ファイル名は固定）を置く。

```text
base/
  deployment.yaml
  service.yaml
  kustomization.yaml          ← resources: [deployment.yaml, service.yaml]
overlays/
  prod/
    kustomization.yaml        ← resources: [../../base] ＋ 上書き
    resources-patch.yaml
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
resources:
- ../../base
images:
- name: nginx
  newTag: "1.27"
replicas:
- name: web
  count: 3
configMapGenerator:
- name: web-config
  literals:
  - LOG_LEVEL=info
patches:
- path: resources-patch.yaml
```

```yaml
# overlays/prod/resources-patch.yaml  （戦略的マージのパッチ。対象は apiVersion・kind・name で決まる）
apiVersion: apps/v1
kind: Deployment
metadata:
  name: web
spec:
  template:
    spec:
      containers:
      - name: web
        resources:
          limits:
            memory: 256Mi
```

`kubectl kustomize overlays/prod` の実際の出力（base は `web` という名前の Deployment〔レプリカ 1・イメージ `nginx:1.26`〕と Service）：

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
  template:
    metadata:
      labels:
        app: web
    spec:
      containers:
      - image: nginx:1.27
        name: web
        ports:
        - containerPort: 80
        resources:
          limits:
            memory: 256Mi
```

読み取れること：

- `namePrefix` で Deployment・Service に `prod-` が付き、`namespace` が全体に入る。**名前を変えても、Service の `selector` やラベルは壊れない**（Pod のラベル `app: web` は変わらない）。
- **`labels` の `pairs` は、既定ではオブジェクトの `metadata.labels` にだけ付く**。セレクターや Pod テンプレートのラベルにも付けたいときは `includeSelectors: true`（出力でも、上は selector と template に `env: prod` が入っていない）。古い `commonLabels` はセレクターにも付けた（非推奨）。
- `images` は、**名前が `nginx` のイメージをすべて**新しいタグに替える（Deployment を直接編集しない）。`newName` でイメージ自体を替える、`digest` で固定もできる。
- `replicas` は、名前で指定した Deployment などのレプリカ数を上書きする。
- **`configMapGenerator` が作る ConfigMap には内容のハッシュ**（`-hf678c7m2b`）が付き、参照する側の名前も自動で書き換わる。内容を変えると名前が変わり、Pod が更新される。ハッシュを付けたくなければ `generatorOptions: {disableNameSuffixHash: true}`。
- `patches` の書き方は2通り：`path:`（ファイル）と `patch:`（インライン）。戦略的マージ（上）と JSON Patch のどちらでも書ける。`target:`（`kind`・`name`・`labelSelector` など）で対象を絞る。

| 機能 | 書き方 | 用途 |
| --- | --- | --- |
| 名前・名前空間・注釈 | `namePrefix` `nameSuffix` `namespace` `commonAnnotations` | 環境ごとの区別 |
| ラベル | `labels`（`pairs`・`includeSelectors`） | オブジェクトにラベルを付ける |
| イメージ | `images`（`name`・`newName`・`newTag`・`digest`） | タグの差し替え |
| レプリカ | `replicas`（`name`・`count`） | 数の上書き |
| ConfigMap／Secret の生成 | `configMapGenerator` `secretGenerator`（`literals`・`files`・`envs`） | ハッシュ付きの名前で変更を Pod に伝える |
| パッチ | `patches`（`path:` または `patch:`＋`target:`） | 一部だけ上書き |
| 取り込み | `resources`（ファイル・ディレクトリ・URL） | base の取り込み |

```bash
kubectl kustomize overlays/prod                  # 出力を確認（クラスターに触れない）
kubectl apply -k overlays/prod                   # 適用
kubectl diff -k overlays/prod                    # 適用したときの差分
kubectl get -k overlays/prod                     # 作られたものを見る
kubectl delete -k overlays/prod                  # まとめて削除
# 単体の kustomize コマンドが無くても、kustomization.yaml を手で直せば済む。ある場合は：
kustomize edit set image nginx=nginx:1.28        # images を書き換える
kustomize edit set replicas web=5
kustomize edit set namespace stage
```

実機で、`kustomize edit set image nginx=nginx:1.28` が `images:` に `newName: nginx`・`newTag: "1.28"` を書き、`set replicas web=5`・`set namespace stage` で出力が `replicas: 5`・`namespace: stage` になることを確認した。

> **引っかけ**：`kubectl apply -f overlays/prod` ではなく **`-k`**。ディレクトリに `kustomization.yaml` が無いと失敗する。
>
> **引っかけ**：古い資料の `bases:`・`commonLabels:`・`patchesStrategicMerge:` は非推奨。現行は `resources:`・`labels:`・`patches:`（`kustomize edit fix` で書き換えられる〔補足〕）。

---

## 5. Helm と Kustomize の使い分け

| 観点 | Helm | Kustomize |
| --- | --- | --- |
| 仕組み | テンプレート（Go テンプレート）＋ values | 素の YAML に重ねる（テンプレート無し） |
| 配布 | チャートのリポジトリ・OCI レジストリ | Git のディレクトリ |
| 状態 | **リリースの履歴を持ち**、`rollback` できる | 履歴を持たない（適用するだけ） |
| 設定の変え方 | `--set`・`-f` で values を渡す | `images`・`replicas`・`patches` で重ねる |
| 向く場面 | **第三者が作ったパッケージ**を入れる | 自分のマニフェストの環境差分 |
| 確認 | `helm template`・`helm lint`・`--dry-run` | `kubectl kustomize`・`kubectl diff -k` |

- 問題文が「リポジトリ／チャート／リリース」と言えば Helm、「ディレクトリ／overlay／`kustomization.yaml`」なら Kustomize。
- 両方を組み合わせることもできる：`helm template ... > all.yaml` を Kustomize の `resources` に入れて、パッチを重ねる。

---

## 6. 速く確かめる

| 目的 | コマンド |
| --- | --- |
| チャートが入れるものを事前に見る | `helm template`／`helm install --dry-run=client` |
| 入れたリリースが実際に作ったもの | `helm get manifest リリース -n 名前空間` |
| どの values が効いているか | `helm get values リリース -n 名前空間 -a` |
| Pod が動いているか | `kubectl get pods -n 名前空間 -l app.kubernetes.io/instance=リリース名`（多くのチャートが付けるラベル） |
| Kustomize の出力を保存 | `kubectl kustomize overlays/prod > all.yaml` |
| Kustomize の適用前の差分 | `kubectl diff -k overlays/prod` |

- Helm のチャートのラベルは**チャートごとに違う**（`app.kubernetes.io/instance` を付けるものが多いが、保証はない）。確実なのは `helm get manifest` で見ること。

---

## 7. まとめ：よく混同する点

| 比べるもの | 違い |
| --- | --- |
| チャートとリリース | パッケージ／それを入れた実体（名前を持つ） |
| `helm install` の2つの引数 | リリース名・チャート（順序を取り違えない） |
| `--set` と `-f` | `--set` が優先。`-f` は複数なら後ろが強い |
| `helm upgrade` と `--reuse-values` | 既定は前回の `--set` を引き継がない／引き継ぐ |
| `helm rollback` と `helm uninstall` | 新しいリビジョンとして戻す／履歴ごと消す（`--keep-history` で残す） |
| `helm template` と `helm install --dry-run` | クラスターに触れずに出力／模擬実行（`=client`） |
| `kubectl apply -f` と `-k` | ファイル／`kustomization.yaml` のあるディレクトリ |
| Kustomize の `labels` と `commonLabels` | セレクターには既定で付かない（`includeSelectors`）／付く（非推奨） |
| base と overlay | 共通のマニフェスト／環境ごとの上書き（`resources` で base を参照） |

---

## 8. 事実 → URL（v1.37）

| 事実 | URL |
| --- | --- |
| Helm の概念（チャート・リポジトリ・リリース・リビジョン）・`helm install`／`upgrade`／`rollback`／`uninstall`／`template`／`lint`／`repo`／`search`／`show`／`get` の使い方 | https://helm.sh/docs/ |
| values の優先順位（チャートの `values.yaml` ＜ `-f` のファイル ＜ `--set`）・複数の `-f`／`--set` は右が優先 | https://helm.sh/docs/chart_template_guide/values_files/ ・ `helm install --help` |
| `helm upgrade` の `--reuse-values`／`--reset-values` | https://helm.sh/docs/helm/helm_upgrade/ |
| Helm v4.3.3 のコマンドとフラグ（`--rollback-on-failure`・`--dry-run=client`・`--reuse-values`・`--keep-history`・`--set-string`・`helm list` の状態フラグ・`--generate-name`・OCI の `--version`）、`helm create` が作るファイル、`helm template` の出力 | 手元で helm v4.3.3 を実行して確認（クラスター不要の `template`・`lint`・`install --dry-run=client`・`package`・`repo add`・`search repo` を実行） |
| Kustomize（`kubectl apply -k`・`kubectl kustomize`・`resources`・`namePrefix`・`namespace`・`images`・`replicas`・generators・`patches`・ハッシュ付きの名前・`labels` の `includeSelectors`） | https://kubernetes.io/docs/tasks/manage-kubernetes-objects/kustomization/ |
| `kubectl kustomize` の出力・`kustomize edit set image`／`replicas`／`namespace` の動作 | 手元で kubectl v1.37.4（内蔵 Kustomize v5.8.1）と kustomize v5.8.3 を実行して確認 |
| `kubectl apply|diff|delete|get` に `-k` がある | 手元の kubectl v1.37.4 の `--help` で確認 |
| 試験中に参照できる資料に helm.sh/docs が含まれる | https://docs.linuxfoundation.org/tc-docs/certification/certification-resources-allowed |

〔補足〕を付けた点（`kustomize edit fix` による書き換え・試験環境の Helm のバージョン）はカードにしない。`helm upgrade` が前回の `--set` を引き継がないことは、公式（helm.sh/docs）の `--reuse-values` の説明と手元のヘルプの記述による。Helm v3 と v4 でフラグの名前が違うもの（`--atomic` と `--rollback-on-failure`・`--force` と `--force-replace`）は、カードの設問に版を明記する。
