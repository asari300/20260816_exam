---
title: ConfigMap と Secret（作り方・環境変数とファイルでの使い方・更新の反映・Downward API）
order: 8
field: アプリケーションの環境・構成・セキュリティ
desc: ConfigMap と Secret の作成コマンドと YAML・環境変数／ファイル／コマンド引数としての利用・更新が反映される条件・Secret の型と取り扱い・Downward API・よくある障害
---

# ConfigMap と Secret

「アプリケーションの環境・構成・セキュリティ」（25%）のうち、ConfigMap と Secret の2項目。対象は Kubernetes v1.37。

| カリキュラムの項目（原文の言い換え） | 節 |
| --- | --- |
| ConfigMap を理解する | 1・2・4 |
| Secret を作って使う | 3・4・5 |

---

## 1. ConfigMap と Secret の違い

| 項目 | ConfigMap | Secret |
| --- | --- | --- |
| 用途 | 設定（機密でないもの） | 機密（パスワード・トークン・証明書・鍵） |
| 中身 | `data`（UTF-8 の文字列）・`binaryData`（バイナリ。base64） | `data`（**base64**）・`stringData`（平文で書ける。保存時に `data` に変換） |
| 保存 | 平文 | **base64 で符号化されるだけ**（暗号化ではない）。既定では etcd に**暗号化されずに**保存される。保存時暗号化（Encryption at Rest）と RBAC で守る |
| 上限 | 1 MiB | 1 MiB |
| 型 | なし | `Opaque`（既定）・`kubernetes.io/tls`・`kubernetes.io/dockerconfigjson`・`kubernetes.io/basic-auth`・`kubernetes.io/ssh-auth`・`kubernetes.io/service-account-token`・`bootstrap.kubernetes.io/token` |
| 不変化 | `immutable: true` | 同じ |

- キーに使える文字は英数字・`-`・`_`・`.`（ConfigMap）。名前は DNS サブドメインの形式。
- どちらも**名前空間のリソース**。**Pod は同じ名前空間のものしか参照できない**。
- **base64 は暗号ではない**。`kubectl get secret x -o yaml` で値を見られる人は、`base64 -d` で戻せる。

---

## 2. ConfigMap を作る・使う

### 作る

```bash
kubectl create configmap app-config --from-literal=LOG_LEVEL=info --from-literal=MODE=prod
kubectl create configmap app-config --from-file=app.properties                  # キーはファイル名、値はファイルの中身
kubectl create configmap app-config --from-file=conf=app.properties             # キー名を指定（キー=ファイル）
kubectl create configmap app-config --from-file=./conf-dir/                     # ディレクトリ内のすべてのファイル
kubectl create configmap app-config --from-env-file=app.env                     # KEY=VALUE の行を、それぞれ1つのキーに
kubectl create configmap app-config --from-literal=A=1 --dry-run=client -o yaml > cm.yaml
kubectl get configmap app-config -o yaml
kubectl describe configmap app-config
```

実機（kubectl v1.37.4）で確認した動作：

- **`--from-env-file` は `--from-file`・`--from-literal` と同時に使えない**（`error: from-env-file cannot be combined with from-file or from-literal`）。
- `--from-file=app.properties` のキーは `app.properties`、`--from-file=conf=app.properties` のキーは `conf`。ディレクトリを渡すと、**ファイルごとに1つのキー**。
- `--from-env-file=app.env`（`LOG_LEVEL=info` と `MODE=prod` の2行）は、キー `LOG_LEVEL` と `MODE` を作る。

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: app-config
data:
  LOG_LEVEL: info                 # 1行の値
  app.properties: |               # ファイルのような複数行の値
    mode=prod
    retries=3
```

### 使う：4通り

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: app
spec:
  containers:
  - name: app
    image: busybox:1.37
    command: ["sh", "-c", "echo $LOG_LEVEL $(cat /etc/app/app.properties); sleep 3600"]
    env:
    - name: LOG_LEVEL                  # ① 1つのキーを環境変数に（名前は変えられる）
      valueFrom:
        configMapKeyRef:
          name: app-config
          key: LOG_LEVEL
    envFrom:                           # ② 全キーを環境変数に
    - configMapRef:
        name: app-config
      prefix: CFG_                     # 任意：変数名の前に付ける
    volumeMounts:
    - name: cfg                        # ③ ファイルとしてマウント
      mountPath: /etc/app
      readOnly: true
  volumes:
  - name: cfg
    configMap:
      name: app-config
      items:                           # 任意：一部のキーだけ・ファイル名を変える
      - key: app.properties
        path: app.properties
```

- ④ もう1つは、`command`／`args` の中で環境変数を `$(LOG_LEVEL)` の形で参照する（`env` で定義した変数が使える）。シェルを通す（`sh -c`）なら `$LOG_LEVEL`。
- **ボリュームに入れると、ConfigMap の各キーが `mountPath` の下のファイル**（ファイル名がキー名）になる。`items` で一部のキーだけにできる。`items` を省略すると全部のキー。
- **ボリュームの `mountPath` に既存のディレクトリを指定すると、その中身が隠れる**。1ファイルだけ置くなら `subPath`（ただし更新は反映されない）。
- **同じ名前の環境変数が複数あるときの優先**：`envFrom` を複数並べて同じキーがあれば、**後ろのソースが勝つ**。`env` で定義した同名の変数は、**`envFrom` より優先される**（公式の API リファレンスの `envFrom` の説明）。
- **環境変数の名前**は、v1.37 の公式の説明では「`=` 以外の印字可能な ASCII 文字」。それ以外の名前のキーは環境変数にならない（Pod は起動する）。

### 更新の反映

| 取り込み方 | ConfigMap を変えたとき |
| --- | --- |
| 環境変数（`env`・`envFrom`） | **反映されない**（Pod を作り直すまで古いまま） |
| ボリューム | **最終的に反映される**（kubelet の同期周期とキャッシュ分の遅れ。数十秒から1分程度） |
| ボリュームの `subPath` | **反映されない** |
| `immutable: true` | **変更できない**（作り直す） |

- 環境変数で取り込んでいるときの再読み込みは `kubectl rollout restart deployment/web`。
- ConfigMap の名前を `app-config-v2` のように**世代で分けて**、Deployment の参照を書き換える方法（Kustomize の `configMapGenerator` はこれを自動でする。4 章）。

---

## 3. Secret を作る・使う

### 作る

```bash
kubectl create secret generic db --from-literal=password='s3cr3t' --from-literal=user=app
kubectl create secret generic db --from-file=ca.crt=./ca.crt              # ファイルから（値は base64 される）
kubectl create secret generic db --from-env-file=db.env
kubectl create secret generic basic --from-literal=username=u --from-literal=password=p --type=kubernetes.io/basic-auth
kubectl create secret tls web-tls --cert=tls.crt --key=tls.key             # 型は kubernetes.io/tls。PEM を検査する
kubectl create secret docker-registry regcred --docker-server=registry.example.com --docker-username=u --docker-password=p
kubectl get secret db -o jsonpath='{.data.password}' | base64 -d           # 値を取り出す
kubectl get secret db -o yaml
```

- **`kubectl create secret` の種類は `generic`・`tls`・`docker-registry`**（`kubectl create secret --help`）。型を指定するのは `generic` の `--type`。
- `docker-registry` は型 `kubernetes.io/dockerconfigjson` の Secret を作る（キー `.dockerconfigjson`）。Pod の `imagePullSecrets` から使う（1 章 9 節）。
- `kubectl create secret tls` は PEM の形式を検査する（実機で、中身が PEM でないと `tls: failed to find any PEM data in certificate input` になることを確認）。
- 実機で `kubectl create secret generic db --from-literal=password=s3cr3t --dry-run=client -o yaml` は `data.password: czNjcjN0`（base64）を出す。

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: db
type: Opaque
stringData:                       # 平文で書ける。保存時に data（base64）に変換される
  password: s3cr3t
  user: app
# data:                           # data に書くときは base64 の値（echo -n 's3cr3t' | base64）
#   password: czNjcjN0
```

- **`echo -n`**（改行なし）で base64 する。改行が入ると値が変わる。
- `stringData` と `data` の両方に同じキーがあると、`stringData` が優先。

### 使う

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: app-secret
spec:
  containers:
  - name: app
    image: busybox:1.37
    command: ["sh", "-c", "sleep 3600"]
    env:
    - name: DB_PASSWORD                # ① 1つのキーを環境変数に
      valueFrom:
        secretKeyRef:
          name: db
          key: password
    envFrom:                           # ② 全キーを環境変数に
    - secretRef:
        name: db
    volumeMounts:
    - name: creds                      # ③ ファイルとしてマウント
      mountPath: /etc/creds
      readOnly: true
  volumes:
  - name: creds
    secret:
      secretName: db                   # ConfigMap は name、Secret は secretName
      defaultMode: 0400                # ファイルの権限（8進）。既定は 0644
```

- **ConfigMap のボリュームは `configMap.name`、Secret のボリュームは `secret.secretName`**。取り違えやすい。
- **ボリュームのほうが安全**とされる（環境変数は `describe`・プロセスの環境・子プロセスやログに出やすい）。
- ボリュームの Secret は **tmpfs（メモリ上）に置かれ、ノードのディスクには書かれない**〔補足：この点は公式の Secret の記述では確認できていない〕。
- **更新の反映は ConfigMap と同じ**：ボリュームは最終的に反映、環境変数と `subPath` は反映されない。

### 型ごとの必須キー

| 型 | 必須のキー | 備考 |
| --- | --- | --- |
| `kubernetes.io/tls` | `tls.crt`・`tls.key` | Ingress の `tls` で使う。API サーバーは存在を検査する（値の中身は検査しない） |
| `kubernetes.io/dockerconfigjson` | `.dockerconfigjson` | `imagePullSecrets` 用 |
| `kubernetes.io/basic-auth` | `username`・`password` のどちらか（または両方） | |
| `kubernetes.io/ssh-auth` | `ssh-privatekey` | |
| `Opaque` | なし | 任意の名前・値 |

---

## 4. 実技の型と、よくある障害

| 症状 | 原因 | 確認と対処 |
| --- | --- | --- |
| Pod が `CreateContainerConfigError` | **参照する ConfigMap／Secret／キーが無い**（`configMapKeyRef`・`secretKeyRef`） | `kubectl describe pod` の Events（`configmap "x" not found`・`couldn't find key`）。作る・名前やキーを直す。`optional: true` なら無くても起動する |
| Pod が `ContainerCreating` のまま | **ボリュームの参照先**（ConfigMap・Secret）が無い | Events の `FailedMount`（`configmap "x" not found`） |
| ConfigMap を変えたのに反映されない | 環境変数は再起動まで／`subPath` は更新されない | `kubectl rollout restart`、ボリュームで取り込む |
| アプリが値を読めない | キー名の違い・環境変数の名前・マウント先のパス | `kubectl exec pod -- env`・`kubectl exec pod -- ls /etc/app` |
| 別の名前空間の ConfigMap を参照したい | **できない**（同じ名前空間のみ） | 同じ名前空間に作る |
| `base64: invalid input` | Secret の値の貼り付けの誤り・改行 | `echo -n` を使う |
| Secret の値が改行付き | `echo` で改行が入った | `echo -n 値 \| base64` で作り直す |

```bash
kubectl exec app -- env | sort | grep -E "LOG_LEVEL|DB_"
kubectl exec app -- cat /etc/app/app.properties
kubectl get pod app -o jsonpath='{.spec.containers[0].envFrom}{"\n"}'
kubectl set env deployment/web --from=configmap/app-config        # Deployment に環境変数を一括で追加
kubectl set env deployment/web --from=secret/db --prefix=DB_
kubectl set env deployment/web LOG_LEVEL=debug                    # 1つ設定
kubectl set env deployment/web --list                             # 設定済みの環境変数を見る
```

- **`kubectl set env` も Pod テンプレートを変えるので、ローリングアップデートが起きる**。

---

## 5. Downward API：Pod 自身の情報をコンテナーに渡す

Pod のメタデータやリソース設定を、環境変数やファイルとしてコンテナーに見せる。API を呼ばずに、自分の名前や IP を知れる。

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: who-am-i
  labels:
    app: demo
spec:
  containers:
  - name: app
    image: busybox:1.37
    command: ["sh", "-c", "echo $POD_NAME $POD_IP $NODE_NAME $MEM_LIMIT; cat /etc/podinfo/labels; sleep 3600"]
    env:
    - name: POD_NAME
      valueFrom:
        fieldRef:
          fieldPath: metadata.name
    - name: POD_IP
      valueFrom:
        fieldRef:
          fieldPath: status.podIP
    - name: NODE_NAME
      valueFrom:
        fieldRef:
          fieldPath: spec.nodeName
    - name: MEM_LIMIT
      valueFrom:
        resourceFieldRef:
          containerName: app
          resource: limits.memory
    resources:
      limits:
        memory: 128Mi
    volumeMounts:
    - name: podinfo
      mountPath: /etc/podinfo
  volumes:
  - name: podinfo
    downwardAPI:
      items:
      - path: labels
        fieldRef:
          fieldPath: metadata.labels
```

- **`fieldRef`** で取れるもの：`metadata.name`・`metadata.namespace`・`metadata.uid`・`metadata.labels['キー']`・`metadata.annotations['キー']`・`spec.nodeName`・`spec.serviceAccountName`・`status.podIP`・`status.hostIP`（`podIPs`・`hostIPs` もある）。`metadata.labels` 全体と `metadata.annotations` 全体は、**ボリュームでのみ**取れる。
- **`resourceFieldRef`** で取れるもの：`limits.cpu`・`requests.cpu`・`limits.memory`・`requests.memory`・`limits.ephemeral-storage`・`requests.ephemeral-storage`（hugepages も）。
- **ラベルと注釈を変えたとき**：ボリュームは更新されるが、環境変数は更新されない。

---

## 6. まとめ：よく混同する点

| 比べるもの | 違い |
| --- | --- |
| ConfigMap と Secret | 機密でない設定／機密（ただし base64 で暗号化ではない）。どちらも 1 MiB まで |
| `env` と `envFrom` | 1つのキーを名前を付けて／全キーをキー名のまま（`prefix` も可） |
| `configMapKeyRef` と `configMapRef` | 1キーの参照（`env` の中）／全キーの参照（`envFrom` の中）。Secret は `secretKeyRef`／`secretRef` |
| ボリュームの `configMap.name` と `secret.secretName` | 同じ「名前の指定」だが、フィールド名が違う |
| `data` と `stringData` | base64 の値／平文（保存時に `data` へ変換） |
| 環境変数とボリュームの更新 | 反映されない／最終的に反映（`subPath` は反映されない） |
| `--from-literal`・`--from-file`・`--from-env-file` | 1つの値／ファイル（キーはファイル名か指定）／`KEY=VALUE` の行。`--from-env-file` は他と併用不可 |
| `kubectl create secret` の3種類 | `generic`・`tls`・`docker-registry` |
| `immutable: true` | 変更も元に戻すこともできない（作り直す）。API サーバーの負荷が下がる |

---

## 7. 事実 → URL（v1.37）

| 事実 | URL |
| --- | --- |
| ConfigMap（`data`・`binaryData`・キーの文字・名前空間・1 MiB・利用の4通り・`items`・更新の反映と `subPath`・`immutable`） | https://kubernetes.io/docs/concepts/configuration/configmap/ |
| Secret（型の一覧・`stringData`・TLS・`docker-registry`・ボリュームと環境変数・`subPath` は更新されない・暗号化されずに保存・不変） | https://kubernetes.io/docs/concepts/configuration/secret/ |
| Secret の使い方（ボリューム・環境変数・`kubectl` での作成） | https://kubernetes.io/docs/tasks/inject-data-application/distribute-credentials-secure/ |
| ConfigMap を使った Pod の設定の手順 | https://kubernetes.io/docs/tasks/configure-pod-container/configure-pod-configmap/ |
| `envFrom` が複数あるとき後ろが優先・`env` の同名は `envFrom` より優先 | https://kubernetes.io/docs/reference/kubernetes-api/workload-resources/pod-v1/ （Container の `envFrom`） |
| 環境変数の定義（名前は `=` 以外の印字可能な ASCII）・`command`／`args` 中の `$(VAR)` | https://kubernetes.io/docs/tasks/inject-data-application/define-environment-variable-container/ ・ https://kubernetes.io/docs/tasks/inject-data-application/define-command-argument-container/ |
| Downward API（`fieldRef`・`resourceFieldRef` の一覧） | https://kubernetes.io/docs/concepts/workloads/pods/downward-api/ |
| `kubectl create configmap`／`secret`（`--from-env-file` の併用不可・`tls` の PEM 検査・`docker-registry` の出力）・`kubectl set env` | 手元の kubectl v1.37.4 を実行して確認（`--dry-run=client`） |
| ボリュームの `defaultMode` | https://kubernetes.io/docs/concepts/storage/volumes/ |

〔補足〕を付けた点（Secret ボリュームが tmpfs であること）はカードにしない。
