---
title: ワークロード（Deployment・ローリングアップデート・ConfigMap と Secret・プローブ・オートスケール）
order: 3
field: ワークロードとスケジューリング
desc: Deployment と ReplicaSet・ローリングアップデートとロールバック・プローブ・StatefulSet／DaemonSet／Job／CronJob・ConfigMap と Secret・HPA とインプレースのリサイズ・サイドカー・PodDisruptionBudget
---

# ワークロード（Deployment・ローリングアップデート・ConfigMap と Secret・プローブ・オートスケール）

「ワークロードとスケジューリング」は公式カリキュラムで **15%**。本章は前半（ワークロードの作り方）で、後半の「Pod の配置とリソース」は次章（04-scheduling）。対象は Kubernetes v1.37。

| カリキュラムの項目（原文の言い換え） | 節 |
| --- | --- |
| アプリケーションのデプロイ、ローリングアップデートとロールバックを理解する | 2・3 |
| ConfigMap と Secret でアプリを設定する | 5 |
| ワークロードのオートスケールを設定する | 6 |
| 堅牢で自己修復するデプロイを作る部品を理解する | 1・3・4・7・8 |
| Pod のアドミッションとスケジューリング（制限・ノードアフィニティなど） | 次章（04-scheduling） |

---

## 1. 操作の基本（実技で最初に覚えること）

```bash
alias k=kubectl                      # 試験環境では k と補完が設定済み
kubectl config use-context <名前>    # 各問の最初に指示される。必ず実行
kubectl run web --image=nginx:1.27 --port=80                        # Pod を1つ
kubectl create deployment web --image=nginx:1.27 --replicas=3       # Deployment
kubectl create deployment web --image=nginx:1.27 --dry-run=client -o yaml > web.yaml   # 雛形を作って編集
kubectl apply -f web.yaml
kubectl get deploy,rs,pod -o wide -l app=web
kubectl describe pod <pod>           # Events を最後まで読む
kubectl explain deployment.spec.strategy --recursive    # フィールドの定義を調べる
kubectl delete -f web.yaml --grace-period=0 --force      # 急いで消す（本番では避ける）
```

- **雛形は `--dry-run=client -o yaml`**。ゼロから YAML を書かない。`kubectl create <種類> --help` に雛形の作れる種類と例が載っている（v1.37 の `kubectl create` の種類：clusterrole・clusterrolebinding・configmap・cronjob・deployment・ingress・job・namespace・poddisruptionbudget・priorityclass・quota・role・rolebinding・secret・service・serviceaccount・token）。**Pod の雛形は `kubectl run`**。
- `-o yaml` の `status: {}` や `resources: {}` は不要だが、あっても適用できる。
- `kubectl explain` と `-o jsonpath`、`--sort-by`、`-l`（ラベル）・`--field-selector` で情報を絞る。
- 名前空間は `-n <名前空間>`、全名前空間は `-A`。

---

## 2. Deployment と ReplicaSet

**Deployment → ReplicaSet → Pod** の3階層。Deployment が「望む状態」と更新方法を持ち、更新のたびに新しい ReplicaSet を作って、古いものを縮小しながら新しいものを増やす。ReplicaSet は「Pod を N 個維持する」だけを担当する。

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: web
  labels:
    app: web
spec:
  replicas: 3
  revisionHistoryLimit: 10
  progressDeadlineSeconds: 600
  selector:
    matchLabels:
      app: web              # テンプレートのラベルと一致していること
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxSurge: 25%
      maxUnavailable: 25%
  template:
    metadata:
      labels:
        app: web
    spec:
      containers:
      - name: web
        image: nginx:1.27
        ports:
        - containerPort: 80
        resources:
          requests:
            cpu: 100m
            memory: 64Mi
          limits:
            memory: 128Mi
        readinessProbe:
          httpGet:
            path: /
            port: 80
          periodSeconds: 5
        livenessProbe:
          httpGet:
            path: /
            port: 80
          initialDelaySeconds: 10
          periodSeconds: 10
```

- **`spec.selector` は作成後に変更できない**。テンプレートの `metadata.labels` が `selector.matchLabels` を満たさないと作成が拒否される。
- **更新が起きるのは `spec.template` が変わったとき**（イメージ・環境変数・リソースなど）。`replicas` の変更だけでは新しい ReplicaSet は作られない。
- `maxSurge`（既定 25%）：望む数を**超えて**作ってよい Pod の数。割合は**切り上げ**。`maxUnavailable`（既定 25%）：更新中に**使えなくなってよい**Pod の数。割合は**切り下げ**。**両方を 0 にはできない**。
  - 例：replicas=4 の既定値なら、`maxSurge` は 1（4×25% 切り上げ）、`maxUnavailable` は 1。更新中は 3〜5 個。
- `strategy.type: Recreate`：**すべての旧 Pod を止めてから**新しい Pod を作る（短い停止が起きる。ボリュームを同時に使えないときなど）。
- `revisionHistoryLimit`（既定 **10**）：残す古い ReplicaSet の数。**0 にすると戻せなくなる**。
- `progressDeadlineSeconds`（既定 **600**）：この時間内に進まなければ `Progressing=False`（`ProgressDeadlineExceeded`）。コントローラーは**自動ではロールバックしない**（失敗を報告するだけ）。
- `minReadySeconds`：新しい Pod が Ready になってから「利用可能」と数えるまでの秒数（`progressDeadlineSeconds` より小さく）。

### 2.1 更新・確認・ロールバック

```bash
kubectl set image deployment/web web=nginx:1.27.3          # コンテナー名=イメージ
kubectl set resources deployment/web -c web --limits=memory=256Mi --requests=cpu=200m
kubectl set env deployment/web LOG_LEVEL=debug
kubectl edit deployment web                                  # 直接編集
kubectl annotate deployment/web kubernetes.io/change-cause="nginx を 1.27.3 に更新"   # 履歴の CHANGE-CAUSE
kubectl rollout status deployment/web                        # 完了まで待つ（終了コード 0 で成功）
kubectl rollout history deployment/web                       # リビジョン一覧
kubectl rollout history deployment/web --revision=2          # その内容
kubectl rollout undo deployment/web                          # 1つ前に戻す
kubectl rollout undo deployment/web --to-revision=1
kubectl rollout pause deployment/web                         # 一時停止（まとめて変更したいとき）
kubectl rollout resume deployment/web
kubectl rollout restart deployment/web                       # Pod を作り直す（テンプレートに再起動時刻の注釈を付ける）
kubectl scale deployment/web --replicas=5
```

- **`--record` は非推奨**（将来削除）。履歴の変更理由は注釈 `kubernetes.io/change-cause` に書く。
- `kubectl rollout undo` は**過去のリビジョンのテンプレートを新しいリビジョンとして適用**する（リビジョン番号は増える。`--to-revision` で選ぶ）。ロールバックの対象はテンプレート（レプリカ数は戻らない）。
- `kubectl rollout restart` は「ConfigMap を変えたが Pod が気づかない」ときの再読み込みにも使う（環境変数に取り込んでいる場合）。
- 更新が止まった（新しい Pod が Ready にならない）ときは、`kubectl rollout status` が待ち続ける。`kubectl get rs`（新旧の READY）・`kubectl describe deploy`・新しい Pod の `describe`/`logs` を見て、原因を直すか `rollout undo`。

> **引っかけ**：`kubectl delete pod` で Pod を消しても、ReplicaSet がすぐ作り直す。Deployment を止めたいなら `kubectl scale --replicas=0`（削除ではない）か Deployment ごと削除。

---

## 3. プローブ（自己修復の中心）

| プローブ | 失敗したら | 役割 | 使いどころ |
| --- | --- | --- | --- |
| **liveness**（生存） | **コンテナーを再起動**（`restartPolicy` に従う） | 「固まった」ことを検出 | デッドロックなど、自力で回復しないとき |
| **readiness**（準備完了） | **Service のエンドポイントから外す**（再起動はしない） | 「受け付けてよいか」 | 起動直後・一時的な過負荷・依存先の待ち |
| **startup**（起動） | 成功するまで他のプローブを**保留**。失敗が続くと再起動 | 遅い起動を待つ | 起動に時間のかかるアプリ |

- 方式は4つ：`httpGet`（200〜399 が成功）、`tcpSocket`（接続できれば成功）、`exec`（コマンドの終了コード 0 が成功）、`grpc`（gRPC ヘルスチェック）。
- 主な項目と既定値（v1.37 の API 定義で確認）：`initialDelaySeconds`（既定 0）、`periodSeconds`（既定 **10**）、`timeoutSeconds`（既定 **1**）、`failureThreshold`（既定 **3**）、`successThreshold`（既定 **1**。**liveness と startup は 1 でなければならない**）。
- **startup プローブが成功するまで liveness と readiness は動かない**。遅い起動なら `failureThreshold × periodSeconds` を起動に要する最長時間より長くする（例：`failureThreshold: 30`・`periodSeconds: 10` で最大 300 秒）。liveness の `initialDelaySeconds` を大きくするより安全。

```yaml
startupProbe:
  httpGet:
    path: /healthz
    port: 8080
  failureThreshold: 30
  periodSeconds: 10
livenessProbe:
  httpGet:
    path: /healthz
    port: 8080
  periodSeconds: 10
readinessProbe:
  tcpSocket:
    port: 8080
  periodSeconds: 5
```

- 症状から：Pod が `Running` なのに `READY 0/1` → readiness が失敗している。**再起動回数（RESTARTS）が増える** → liveness の失敗（`describe pod` の Events に `Liveness probe failed`）か、プロセス自体の異常終了。
- liveness を、外部依存（DB など）の確認にしない。依存先の障害で全 Pod が再起動を繰り返す。
- `restartPolicy`（Pod）：`Always`（既定。Deployment などはこれだけ）・`OnFailure`・`Never`。再起動の間隔は指数的に延びる（上限5分。`CrashLoopBackOff`）。
- 終了時：`terminationGracePeriodSeconds`（既定 30 秒）で SIGTERM → 待つ → SIGKILL。`lifecycle.preStop` フックで終了前の処理を入れる。

> **引っかけ**：readiness の失敗では Pod は**再起動されない**。失敗中は Service の宛先から外れるだけ。再起動するのは liveness（と startup）。

---

## 4. ほかのワークロード

| 種類 | 何をするか | 特徴 |
| --- | --- | --- |
| **ReplicaSet** | Pod を N 個維持 | 通常は Deployment 経由で使う。直接は作らない |
| **Deployment** | ステートレスなアプリの更新と維持 | ローリングアップデート・ロールバック |
| **StatefulSet** | ステートフルなアプリ | 安定した名前（`web-0` `web-1`…）と順序（昇順に作成・降順に削除）・安定したストレージ（`volumeClaimTemplates`）・**ヘッドレス Service が必須** |
| **DaemonSet** | **各ノードに1つ**（または条件に合うノードに） | ログ収集・CNI・kube-proxy・監視エージェント。新しいノードにも自動で配置 |
| **Job** | 完了まで実行（1回） | `completions`・`parallelism`・`backoffLimit`（既定 **6**）・`activeDeadlineSeconds`・`ttlSecondsAfterFinished`。Pod の `restartPolicy` は `Never` か `OnFailure`（`Always` は不可） |
| **CronJob** | スケジュールで Job を作る | `schedule`（cron 形式）・`concurrencyPolicy`（`Allow`〔既定〕/`Forbid`/`Replace`）・`successfulJobsHistoryLimit`（既定 3）・`failedJobsHistoryLimit`（既定 1）・`startingDeadlineSeconds`・`timeZone`・`suspend` |

```yaml
apiVersion: batch/v1
kind: Job
metadata:
  name: pi
spec:
  completions: 3
  parallelism: 2
  backoffLimit: 4
  activeDeadlineSeconds: 300
  ttlSecondsAfterFinished: 600
  template:
    spec:
      restartPolicy: Never
      containers:
      - name: pi
        image: perl:5.40
        command: ["perl", "-Mbignum=bpi", "-wle", "print bpi(2000)"]
---
apiVersion: batch/v1
kind: CronJob
metadata:
  name: hello
spec:
  schedule: "*/5 * * * *"
  timeZone: Asia/Tokyo
  concurrencyPolicy: Forbid
  startingDeadlineSeconds: 60
  successfulJobsHistoryLimit: 3
  failedJobsHistoryLimit: 1
  jobTemplate:
    spec:
      template:
        spec:
          restartPolicy: OnFailure
          containers:
          - name: hello
            image: busybox:1.37
            command: ["date"]
```

雛形はコマンドで作る（実機の `kubectl create job pi --image=perl:5.40 --dry-run=client -o yaml -- perl ...` は `restartPolicy: Never`、`kubectl create cronjob ... --schedule="*/5 * * * *"` は `restartPolicy: OnFailure` を出す）。

```bash
kubectl create job pi --image=perl:5.40 -- perl -Mbignum=bpi -wle 'print bpi(2000)'
kubectl create cronjob hello --image=busybox:1.37 --schedule="*/5 * * * *" -- date
kubectl create job manual-run --from=cronjob/hello          # CronJob から手動で Job を1回作る
kubectl logs job/pi
kubectl get jobs,cronjobs
```

StatefulSet と DaemonSet の最小形：

```yaml
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: db
spec:
  serviceName: db            # 既存のヘッドレス Service（clusterIP: None）の名前
  replicas: 3
  selector:
    matchLabels:
      app: db
  template:
    metadata:
      labels:
        app: db
    spec:
      containers:
      - name: db
        image: postgres:17
        volumeMounts:
        - name: data
          mountPath: /var/lib/postgresql/data
  volumeClaimTemplates:
  - metadata:
      name: data
    spec:
      accessModes: ["ReadWriteOnce"]
      resources:
        requests:
          storage: 1Gi
---
apiVersion: apps/v1
kind: DaemonSet
metadata:
  name: node-agent
  namespace: kube-system
spec:
  selector:
    matchLabels:
      app: node-agent
  template:
    metadata:
      labels:
        app: node-agent
    spec:
      tolerations:
      - key: node-role.kubernetes.io/control-plane
        operator: Exists
        effect: NoSchedule
      containers:
      - name: agent
        image: busybox:1.37
        command: ["sleep", "infinity"]
```

- StatefulSet の `volumeClaimTemplates` は Pod ごとに PVC を作る（`data-db-0` など）。**StatefulSet を削除しても PVC は残る**（既定）。
- DaemonSet は `replicas` を持たない。コントロールプレーンにも置くなら **toleration** が要る（taint `node-role.kubernetes.io/control-plane:NoSchedule`）。
- Job の雛形では**`restartPolicy` を必ず書く**（Pod の既定の `Always` は Job で拒否される）。

---

## 5. ConfigMap と Secret

| 項目 | ConfigMap | Secret |
| --- | --- | --- |
| 用途 | 設定（機密でないもの） | 機密（パスワード・トークン・証明書） |
| 上限 | 1 MiB | 1 MiB |
| 保存 | 平文 | **base64 でエンコードされるだけ**（暗号化ではない）。既定では etcd に**暗号化されずに**保存される。**保存時暗号化（Encryption at Rest）**を有効にし、RBAC で読み取りを絞る |
| 型 | なし | `Opaque`（既定）・`kubernetes.io/tls`・`kubernetes.io/dockerconfigjson`・`kubernetes.io/basic-auth`・`kubernetes.io/ssh-auth`・`kubernetes.io/service-account-token`・`bootstrap.kubernetes.io/token` |
| 不変化 | `immutable: true` | 同じ |

```bash
kubectl create configmap app-config --from-literal=LOG_LEVEL=info --from-file=app.properties
kubectl create secret generic db --from-literal=password='s3cr3t' --from-file=ca.crt
kubectl create secret tls web-tls --cert=tls.crt --key=tls.key
kubectl create secret docker-registry regcred --docker-server=registry.example.com --docker-username=u --docker-password=p
kubectl get secret db -o jsonpath='{.data.password}' | base64 -d      # 値を取り出す
```

実機の `kubectl create secret generic db --from-literal=password=s3cr3t --dry-run=client -o yaml` は `data.password: czNjcjN0`（base64 された値）を出す。YAML に平文で書くなら `stringData`（保存時に自動で `data` に変換される）。

利用のしかたは3通り。

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: app-config
data:
  LOG_LEVEL: info
  app.properties: |
    mode=prod
---
apiVersion: v1
kind: Secret
metadata:
  name: db
type: Opaque
stringData:
  password: s3cr3t
---
apiVersion: v1
kind: Pod
metadata:
  name: app
spec:
  containers:
  - name: app
    image: busybox:1.37
    command: ["sleep", "3600"]
    env:
    - name: LOG_LEVEL                # ① 1つのキーを環境変数に
      valueFrom:
        configMapKeyRef:
          name: app-config
          key: LOG_LEVEL
    - name: DB_PASSWORD
      valueFrom:
        secretKeyRef:
          name: db
          key: password
    envFrom:                         # ② 全キーを環境変数に
    - configMapRef:
        name: app-config
    volumeMounts:
    - name: cfg                      # ③ ファイルとしてマウント
      mountPath: /etc/app
      readOnly: true
  volumes:
  - name: cfg
    configMap:
      name: app-config
```

- **環境変数は更新されない**（Pod を作り直すまで古いまま）。**ボリュームは、ConfigMap／Secret が更新されると最終的に反映される**（kubelet の同期周期とキャッシュ分の遅れがある）。ただし **`subPath` でマウントしたものは更新されない**。
- 参照先の ConfigMap や Secret が無いと、Pod は `CreateContainerConfigError`（環境変数）または `ContainerCreating` のまま止まる（ボリューム）。`optional: true` を付ければ無くても起動する。
- `immutable: true` にすると、**変更も元に戻すこともできない**（作り直すだけ）。更新の監視が不要になり API サーバーの負荷が下がる。
- Secret の値を見られるのは、その Secret を `get` できる権限を持つ者と、同じ名前空間で Pod を作れる者（Pod にマウントできるため）。RBAC で絞る。

> **引っかけ**：「Secret は base64 だから安全」ではない。base64 は符号化で、誰でも戻せる。

---

## 6. ワークロードのオートスケール

### 6.1 HorizontalPodAutoscaler（HPA）

Pod の**数**を、メトリクスに応じて増減する。対象は Deployment・StatefulSet など（`scale` サブリソースを持つもの）。

```bash
kubectl autoscale deployment web --min=2 --max=10 --cpu=60%       # CPU 使用率（要求値に対する割合）の目標
kubectl get hpa
kubectl describe hpa web          # Conditions と Events を見る
kubectl top pod                   # 使用量（metrics-server が必要）
```

`--cpu=60%` は「**要求（requests）の 60%**」を目標に平均使用率を追う。`--cpu=500m` のように割合でない値は平均値を目標にする。メモリは `--memory=70%`。旧名の `--cpu-percent` は非推奨（kubectl v1.37.4 のバイナリが `Flag --cpu-percent has been deprecated, Use --cpu with percentage or resource quantity format` と表示する）。

```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: web
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: web
  minReplicas: 2
  maxReplicas: 10
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 60
  behavior:
    scaleDown:
      stabilizationWindowSeconds: 300
      policies:
      - type: Percent
        value: 10
        periodSeconds: 60
    scaleUp:
      tolerance: "0.05"
```

- **アルゴリズム**：`desiredReplicas = ceil[currentReplicas × (現在のメトリクス値 ÷ 目標値)]`。比が 1 に近い（既定の**許容誤差 0.1＝10%** 以内）ときは何もしない。
  例：2 Pod で平均 CPU 使用率が 120%、目標 60% → `ceil(2 × 120/60) = 4`。
- **前提**：①**metrics-server**（Resource Metrics API を提供するアドオン）が入っていること。無いと HPA は `unknown` で動かない。②**対象の Pod に `requests` が設定されていること**（使用率は requests に対する割合）。③対象の Deployment の `replicas` は、HPA を使うなら**マニフェストから外す**のが定石（`apply` のたびに上書きされるのを避ける）。
- **スケールダウンの安定化期間は既定 300 秒**（急な縮小を避けるため）。`behavior.scaleDown/scaleUp` の `policies`（`Pods` か `Percent`）と `selectPolicy`（`Max` が既定／`Min`／`Disabled`）で速度を調整できる。
- **許容誤差（`tolerance`）を HPA 単位で設定できる機能は v1.37 で安定版**（HPAConfigurableTolerance）。何も書かなければクラスター全体の既定（0.1。kube-controller-manager の `--horizontal-pod-autoscaler-tolerance`）。
- **0 レプリカへのスケール**（`minReplicas: 0`、HPAScaleToZero）は v1.37 でベータ（既定で有効）〔補足：対象のメトリクスの種類に制約がある。詳細は公式を確認〕。
- 複数のメトリクスを書いたら、**それぞれが出した値のうち最大**を採用する。コンテナー単位のメトリクス（`ContainerResource`）は v1.30 で安定版。

### 6.2 VPA とインプレース・リサイズ

- **VerticalPodAutoscaler（VPA）**は Pod の requests/limits を自動で調整する別プロジェクトのアドオン。標準のコンポーネントではない（HPA と違い、クラスターに入っているとは限らない）。
- **Pod のインプレース・リサイズ（`InPlacePodVerticalScaling`）は v1.35 で安定版**。**CPU とメモリの requests/limits を、Pod を作り直さずに変更**できる。変更は Pod の **`resize` サブリソース**に対して行う（kubectl は v1.32 以上）。

```bash
kubectl patch pod web-abc --subresource resize --patch \
  '{"spec":{"containers":[{"name":"web","resources":{"requests":{"cpu":"400m"},"limits":{"cpu":"400m"}}}]}}'
kubectl get pod web-abc -o jsonpath='{.status.containerStatuses[0].resources}'     # 実際に反映された値
kubectl get pod web-abc -o yaml | grep -A3 PodResize                               # PodResizePending / PodResizeInProgress
```

  - コンテナーごとの `resizePolicy`（`resourceName: cpu|memory`、`restartPolicy: NotRequired`〔既定・再起動しない〕または `RestartContainer`）で、再起動の要否を決める。Pod の `restartPolicy` が `Never` なら `NotRequired` だけ。
  - 状態は Pod の条件で分かる：`PodResizePending`（理由は `Infeasible`＝そのノードでは不可能／`Deferred`＝今は無理だが後で可能かも）、`PodResizeInProgress`。
  - 変えられるのは CPU とメモリのみ。**Pod の QoS クラスは変わらない**〔補足〕。

---

## 7. サイドカーとコンテナーの起動順

- **init コンテナー**（`initContainers`）：メインのコンテナーより**前に、1つずつ順番に**実行され、**完了（終了コード 0）してから**次へ進む。DB の待ち受け確認や設定の準備に使う。1つでも失敗すると、`restartPolicy` に従って再試行する。
- **サイドカーコンテナー**：`initContainers` の中に書き、**`restartPolicy: Always`** を付ける。**v1.33 で安定版**。メインのコンテナーより先に起動し、Pod が終わるまで動き続け、**メインより後に終了**する（ログ転送・プロキシなど）。サイドカーが起動（`startupProbe` があればそれが成功）すれば、次の init コンテナーに進む。

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: app-with-sidecar
spec:
  initContainers:
  - name: wait-db                    # 通常の init：完了するまで次に進まない
    image: busybox:1.37
    command: ["sh", "-c", "until nslookup db; do sleep 2; done"]
  - name: log-shipper                # サイドカー：restartPolicy: Always
    image: busybox:1.37
    restartPolicy: Always
    command: ["sh", "-c", "tail -F /var/log/app/app.log"]
    volumeMounts:
    - name: logs
      mountPath: /var/log/app
  containers:
  - name: app
    image: busybox:1.37
    command: ["sh", "-c", "while true; do date >> /var/log/app/app.log; sleep 5; done"]
    volumeMounts:
    - name: logs
      mountPath: /var/log/app
  volumes:
  - name: logs
    emptyDir: {}
```

> **引っかけ**：古い資料の「サイドカーは `containers` に2つ並べる」は、起動順・終了順を保証しない。現在の方式は `initContainers` ＋ `restartPolicy: Always`。

---

## 8. 可用性を守る：PodDisruptionBudget（PDB）

**自発的な中断**（drain・アップグレード・スケールダウン）のときに、同時に落ちてよい Pod の数を制限する。**Pod がクラッシュする**といった非自発的な中断は制限しない。

```yaml
apiVersion: policy/v1
kind: PodDisruptionBudget
metadata:
  name: web-pdb
spec:
  minAvailable: 2          # または maxUnavailable（どちらか一方）
  selector:
    matchLabels:
      app: web
```

```bash
kubectl create poddisruptionbudget web-pdb --selector=app=web --min-available=2
kubectl get pdb              # ALLOWED DISRUPTIONS が 0 だと drain が待たされる
```

自己修復を支える部品の整理：

| 目的 | 部品 |
| --- | --- |
| Pod の数を維持 | ReplicaSet（Deployment）・StatefulSet・DaemonSet |
| 固まったコンテナーを再起動 | liveness プローブ・`restartPolicy` |
| 準備できていない Pod に通信させない | readiness プローブ |
| 遅い起動を待つ | startup プローブ |
| 更新を安全に進める | ローリングアップデートの `maxSurge`/`maxUnavailable`・`minReadySeconds`・`progressDeadlineSeconds` |
| 保守で落ちる数を制限 | PodDisruptionBudget |
| 負荷に応じて数を変える | HPA |
| 1か所に集中させない | トポロジー分散制約・Pod 間アンチアフィニティ（次章） |

---

## 9. まとめ：よく混同する点

| 比べるもの | 違い |
| --- | --- |
| liveness / readiness / startup | 失敗時、再起動／宛先から外す／他のプローブを保留（失敗が続くと再起動） |
| `maxSurge` と `maxUnavailable` | 望む数より**多く**作れる数（切り上げ）と、**少なくなってよい**数（切り下げ） |
| `rollout undo` と `scale` | undo はテンプレートを過去の版へ。scale はレプリカ数だけ |
| 環境変数とボリュームでの ConfigMap | 環境変数は更新されない。ボリュームは最終的に反映（`subPath` は反映されない） |
| ConfigMap と Secret | 用途の区別と、Secret の型・取り扱い。どちらも 1 MiB まで。Secret は暗号化ではなく base64 |
| Job と CronJob | 1回の実行と、スケジュールで Job を作る |
| StatefulSet と Deployment | 安定した名前・順序・個別の PVC か、交換可能な Pod か |
| init コンテナーとサイドカー | 完了して次へ進むものと、`restartPolicy: Always` で動き続けるもの |
| HPA と VPA | 数を変える（標準）と、サイズを変える（別プロジェクト）。インプレース・リサイズは Pod を作り直さずにサイズを変える仕組み（標準） |

---

## 10. 事実 → URL（v1.37）

| 事実 | URL |
| --- | --- |
| Deployment（`maxSurge`/`maxUnavailable` の既定 25% と丸め方、`revisionHistoryLimit` 既定 10、`progressDeadlineSeconds` 既定 600、`change-cause`、`--record` の非推奨、ロールバック） | https://kubernetes.io/docs/concepts/workloads/controllers/deployment/ |
| プローブの種類・書き方・startup プローブ | https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/ |
| プローブの既定値（`periodSeconds` 10・`timeoutSeconds` 1・`failureThreshold` 3・`successThreshold` 1） | v1.37.4 の OpenAPI 定義（https://github.com/kubernetes/kubernetes/blob/v1.37.4/api/openapi-spec/swagger.json の `core.v1.Probe`）を確認 |
| Job の `backoffLimit` 既定 6、CronJob の `concurrencyPolicy` と履歴の既定 | 同 OpenAPI（`batch.v1.JobSpec` `batch.v1.CronJobSpec`）。解説 https://kubernetes.io/docs/concepts/workloads/controllers/job/ ・ https://kubernetes.io/docs/concepts/workloads/controllers/cron-jobs/ |
| ConfigMap（1 MiB・immutable・ボリュームの更新・`subPath` は更新されない） | https://kubernetes.io/docs/concepts/configuration/configmap/ |
| Secret（型・1 MiB・既定では暗号化されずに保存・保存時暗号化） | https://kubernetes.io/docs/concepts/configuration/secret/ |
| HPA（アルゴリズム・許容誤差 10%・安定化 300 秒・metrics-server・`behavior`） | https://kubernetes.io/docs/concepts/workloads/autoscaling/horizontal-pod-autoscale/ |
| HPAConfigurableTolerance は v1.37 で安定版、HPAScaleToZero は v1.37 でベータ | https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/ |
| インプレース・リサイズ（v1.35 で安定版・`resize` サブリソース・`resizePolicy`・`PodResizePending`） | https://kubernetes.io/docs/tasks/configure-pod-container/resize-container-resources/ |
| サイドカー（v1.33 で安定版・`initContainers` ＋ `restartPolicy: Always`） | https://kubernetes.io/docs/concepts/workloads/pods/sidecar-containers/ |
| init コンテナー | https://kubernetes.io/docs/concepts/workloads/pods/init-containers/ |
| PodDisruptionBudget | https://kubernetes.io/docs/concepts/workloads/pods/disruptions/ |
| `kubectl create` の種類・`kubectl autoscale`・`kubectl rollout`・`kubectl create job/cronjob/secret` の出力 | 手元で kubectl v1.37.4（公開の sha256 を確認）を実行して確認 |

〔補足〕を付けた点（HPA のスケールゼロの制約、リサイズで QoS クラスが変わらないこと）はカードにしない。
