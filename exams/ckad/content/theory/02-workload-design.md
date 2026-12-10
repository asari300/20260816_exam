---
title: ワークロードの選び方・マルチコンテナー Pod・ボリューム（Deployment／DaemonSet／Job／CronJob・init／サイドカー／アンバサダー／アダプター・emptyDir と PVC）
order: 2
field: アプリケーションの設計とビルド
desc: Pod／Deployment／StatefulSet／DaemonSet／Job／CronJob の選び方と雛形・マルチコンテナーの4パターンと起動順・emptyDir／PVC／一時ボリュームの使い分けとアプリ側の書き方
---

# ワークロードの選び方・マルチコンテナー Pod・ボリューム

「アプリケーションの設計とビルド」（20%）の残り3項目。前章（01-image-build）がイメージ、本章が「そのイメージをどんな形で動かすか」。対象は Kubernetes v1.37。

| カリキュラムの項目（原文の言い換え） | 節 |
| --- | --- |
| 適切なワークロードリソースを選んで使う（Deployment・DaemonSet・CronJob など） | 1〜3 |
| マルチコンテナー Pod の設計パターンを理解する（サイドカー・init など） | 4 |
| 永続ボリュームと一時ボリュームを使う | 5〜7 |

---

## 1. どのワークロードを選ぶか

| やりたいこと | 選ぶもの | 決め手 |
| --- | --- | --- |
| 動作確認・1回限りの試し | **Pod**（`kubectl run`） | 自己修復しない。ノードが落ちたら戻らない |
| ステートレスなアプリを N 個動かし続ける・更新する | **Deployment** | ローリングアップデートとロールバック。Pod は交換可能 |
| 名前・順序・Pod ごとのストレージが要る（DB など） | **StatefulSet** | `web-0` `web-1` の安定した名前。`volumeClaimTemplates`。**ヘッドレス Service が必須** |
| **各ノードに1つ**ずつ動かす（ログ収集・監視エージェント） | **DaemonSet** | `replicas` が無い。ノードが増えれば自動で増える |
| 1回だけ最後まで実行（バッチ・移行） | **Job** | 成功するまで再試行。完了したら終わる |
| 決まった時刻に繰り返し実行 | **CronJob** | スケジュールで Job を作る |

- **Pod を直接作らない**のが原則。Pod は自己修復せず、更新の仕組みもない。実技の問題文が「Pod を作れ」なら Pod、「N 個を維持」「更新できるように」なら Deployment。
- Deployment の中の Pod は **`restartPolicy: Always` だけ**（Pod の既定）。**Job と CronJob の Pod は `Never` か `OnFailure`**（`Always` は拒否される）。
- ReplicaSet は直接使わない（Deployment が管理する）。

---

## 2. 雛形をコマンドで作る（実技の最初の一手）

```bash
kubectl run web --image=nginx:1.27 --port=80 --dry-run=client -o yaml > pod.yaml
kubectl create deployment web --image=nginx:1.27 --replicas=3 --port=80 --dry-run=client -o yaml > deploy.yaml
kubectl create job pi --image=perl:5.40 --dry-run=client -o yaml -- perl -Mbignum=bpi -wle 'print bpi(100)' > job.yaml
kubectl create cronjob hello --image=busybox:1.37 --schedule="*/5 * * * *" --dry-run=client -o yaml -- date > cron.yaml
kubectl create job manual-1 --from=cronjob/hello        # CronJob から手動で1回実行
```

- **DaemonSet と StatefulSet には `kubectl create` の雛形が無い**。Deployment の雛形を作って、`kind: DaemonSet` に書き換え、`replicas`・`strategy`・`status` の行を消す（DaemonSet は `replicas` を持たない）。`kubectl explain daemonset.spec` で確認する。
- `--dry-run=client -o yaml` の出力は、そのままでは `kubectl apply` できる形（`status: {}` や `creationTimestamp: null` が付くが無害）。
- **`kubectl run` の `--` 以降は既定で `args`**。`command` にするなら `--command`。`kubectl create job`／`cronjob` の `--` 以降は `command`（v1.37.4 の雛形で確認）。

### 最小の Deployment・DaemonSet

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: web
spec:
  replicas: 3
  selector:
    matchLabels:
      app: web              # テンプレートのラベルと必ず一致させる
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
---
apiVersion: apps/v1
kind: DaemonSet
metadata:
  name: node-agent
spec:
  selector:
    matchLabels:
      app: node-agent
  template:
    metadata:
      labels:
        app: node-agent
    spec:
      containers:
      - name: agent
        image: busybox:1.37
        command: ["sleep", "infinity"]
```

- `selector.matchLabels` と `template.metadata.labels` が合わないと作成が拒否される。**`selector` は作成後に変更できない**。
- DaemonSet がコントロールプレーンのノードにも置かれるには、その taint（`node-role.kubernetes.io/control-plane:NoSchedule`）への toleration が要る。

### StatefulSet の要点

```yaml
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: db
spec:
  serviceName: db            # 先に作っておくヘッドレス Service（clusterIP: None）の名前
  replicas: 2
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
```

- Pod ごとに PVC が作られる（`data-db-0`・`data-db-1`）。**StatefulSet を消しても PVC は残る**（既定）。Pod は昇順（0 から）に作られ、降順に消える。

---

## 3. Job と CronJob を使いこなす

```yaml
apiVersion: batch/v1
kind: Job
metadata:
  name: report
spec:
  completions: 3                  # 成功させたい Pod の数
  parallelism: 2                  # 同時に動かす数
  backoffLimit: 4                 # 失敗の再試行回数（既定 6）
  activeDeadlineSeconds: 300      # 全体の制限時間。超えると Job を失敗にして Pod を止める
  ttlSecondsAfterFinished: 600    # 完了後、この秒数で Job と Pod を自動削除
  template:
    spec:
      restartPolicy: Never        # Never か OnFailure（必須。省略は Always 扱いで拒否される）
      containers:
      - name: report
        image: busybox:1.37
        command: ["sh", "-c", "echo done"]
---
apiVersion: batch/v1
kind: CronJob
metadata:
  name: nightly
spec:
  schedule: "30 2 * * *"          # 分 時 日 月 曜日
  timeZone: Asia/Tokyo            # 省略するとコントローラーのある場所の時刻（通常は UTC）
  concurrencyPolicy: Forbid       # Allow（既定）/ Forbid / Replace
  startingDeadlineSeconds: 120
  successfulJobsHistoryLimit: 3   # 既定 3
  failedJobsHistoryLimit: 1       # 既定 1
  suspend: false
  jobTemplate:
    spec:
      template:
        spec:
          restartPolicy: OnFailure
          containers:
          - name: job
            image: busybox:1.37
            command: ["date"]
```

| 項目 | 意味 |
| --- | --- |
| `completions` / `parallelism` | 成功させる総数と、同時に動かす数。どちらも省略した Job は「1つ成功すれば完了」 |
| `completionMode` | `NonIndexed`（既定）。`Indexed` にすると各 Pod に 0〜completions-1 の番号が付く |
| `backoffLimit` | 失敗の再試行回数（既定 6）。超えると Job は失敗 |
| `activeDeadlineSeconds` | Job 全体の制限時間。`backoffLimit` より優先して Job を失敗にする |
| `ttlSecondsAfterFinished` | 終了した Job を自動で消すまでの秒数（完了・失敗どちらも） |
| `restartPolicy`（Pod） | `Never`：失敗した Pod は残り、新しい Pod が作られる／`OnFailure`：同じ Pod 内でコンテナーを再起動 |
| `schedule` | cron 形式。`*/5 * * * *`（5分ごと）。`@hourly` `@daily` `@weekly` `@monthly` `@yearly` も使える |
| `concurrencyPolicy` | 前回がまだ動いているとき：`Allow`（並行して起動）／`Forbid`（今回を飛ばす）／`Replace`（前回を止めて入れ替える） |
| `startingDeadlineSeconds` | 予定の時刻に起動できなかったとき、何秒まで遅れて起動してよいか（未設定なら期限なし） |
| `suspend` | `true` で以降の実行を止める |

```bash
kubectl get jobs,cronjobs
kubectl logs job/report                         # Job の Pod のログ
kubectl get pods --selector=job-name=report     # Job の Pod
kubectl patch cronjob nightly -p '{"spec":{"suspend":true}}'     # 一時停止
kubectl create job test --from=cronjob/nightly   # すぐ動かして確かめる
kubectl describe job report                      # Events と Pods Statuses
```

- **Job が終わらない・失敗するとき**：`kubectl describe job`（`BackoffLimitExceeded`・`DeadlineExceeded`）→ `kubectl logs`（`Never` なら失敗した Pod が残る）。
- `restartPolicy: OnFailure` の Job では、同じ Pod が再起動されるので失敗の履歴は `RESTARTS` に出る。`Never` では Pod が増えていく。
- CronJob は 1 回の予定ごとに Job を作る。Pod を見るときは `kubectl get pods`。履歴の Job は `successfulJobsHistoryLimit`／`failedJobsHistoryLimit` の数だけ残る。
- 100 回以上の予定を取り逃すと、CronJob は `TooManyMissedTimes` の警告を出し、最新の1回だけ起動する。`startingDeadlineSeconds` を設定すると、数える期間がその秒数になる。
- `startingDeadlineSeconds` を 10 秒未満にすると、CronJob が起動しないことがある（コントローラーが 10 秒ごとに確認するため）。

---

## 4. マルチコンテナー Pod の設計パターン

**同じ Pod のコンテナーは、同じノードで動き、ネットワーク（IP とポート。`localhost` で互いに通信できる）を共有し、ボリュームを共有できる**。ファイルシステムとプロセスは別々。このため、**ポートが衝突する**2つのコンテナーは同じ Pod に置けない。

| パターン | 役割 | 起動の形 | 例 |
| --- | --- | --- | --- |
| **init コンテナー** | メインの前に1回実行する準備 | `initContainers`。**1つずつ順番に、完了してから**次へ | DB の待ち受け確認・設定ファイルの生成・権限の設定 |
| **サイドカー** | メインを補助し、同じ期間動き続ける | `initContainers` ＋ `restartPolicy: Always`（v1.33 で安定版） | ログの転送・ファイルの同期・プロキシ |
| **アンバサダー** | メインの代わりに外部へつなぐ（接続を代理する） | `containers` に追加（または上のサイドカー形式） | `localhost:6379` で受けて、書き込みと読み取りを別の Redis に振る |
| **アダプター** | メインの出力を、外が期待する形に変換する | `containers` に追加（またはサイドカー形式） | アプリごとに違う監視データを、共通の形式で公開する |

- サイドカー・アンバサダー・アダプターは**役割の名前**で、Kubernetes の別のリソースではない（どれも「複数のコンテナーを持つ Pod」）。アンバサダーとアダプターの定義は、kubernetes.io のブログ記事（2015 年）が出典。サイドカーの `restartPolicy: Always` は現在の API 機能。
- 前章の ENTRYPOINT と同様に、**コンテナーの名前を覚えておく**。ログや exec は `-c コンテナー名` で選ぶ。

### 組み合わせの例

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: multi
spec:
  initContainers:
  - name: prepare                    # init：完了してから次へ進む
    image: busybox:1.37
    command: ["sh", "-c", "echo 'ready' > /work/state"]
    volumeMounts:
    - name: work
      mountPath: /work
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
    - name: work
      mountPath: /work
      readOnly: true
  - name: metrics-adapter            # アダプター：メインのログを別の形で出す（ここでは中身は例）
    image: busybox:1.37
    command: ["sh", "-c", "while true; do wc -l < /var/log/app/app.log; sleep 10; done"]
    volumeMounts:
    - name: logs
      mountPath: /var/log/app
      readOnly: true
  volumes:
  - name: logs
    emptyDir: {}
  - name: work
    emptyDir: {}
```

```bash
kubectl get pod multi                            # STATUS が Init:0/1 → PodInitializing → Running、READY は 3/3
kubectl logs multi -c app                        # 複数コンテナーの Pod は -c で選ぶ
kubectl logs multi -c prepare                    # init コンテナーのログも -c
kubectl exec -it multi -c app -- sh
kubectl describe pod multi                       # 各コンテナーの State と Events
```

- **`READY n/m`** の m は「通常のコンテナーの数」。init は数えない。サイドカー（`restartPolicy: Always` の init）は **READY の数に含まれる**〔補足：サイドカーを数えるかどうかは、手元に実クラスターが無く実機では確認していない。READY の表示を見て判断する〕。
- init コンテナーが失敗すると、Pod の STATUS は `Init:Error`・`Init:CrashLoopBackOff` になる。`Init:N/M` は M 個のうち N 個が完了した状態。
- 通常の init コンテナーは**1つ終わるまで次へ進まない**。サイドカーは起動（`startupProbe` があればその成功）で次へ進み、メインより**先に起動し、後に終了**する。
- コンテナーどうしの**ファイルのやり取りは、共有ボリューム（`emptyDir`）**。ネットワークのやり取りは `localhost`。
- すべてのコンテナーに必要なもの：`name`（Pod 内で一意）と `image`。init コンテナーは `initContainers`、通常は `containers`。

> **引っかけ**：サイドカーを `containers` に並べても動くが、起動順と終了順は保証されない。順序が要るなら `initContainers` ＋ `restartPolicy: Always`。

---

## 5. ボリューム：一時と永続

コンテナーのファイルシステムは、コンテナーが再起動すると失われる。`spec.volumes` で宣言して `volumeMounts` で入れる。

| 種類 | 寿命 | 用途・特徴 |
| --- | --- | --- |
| **emptyDir** | **Pod が存在する間**。コンテナーの再起動では消えない | 一時領域・キャッシュ・コンテナー間の共有。`medium: Memory` で RAM 上（tmpfs。書いたファイルは**書いたコンテナーのメモリ上限に計上される**）。`sizeLimit` で上限 |
| **configMap / secret / downwardAPI / projected** | Pod の間 | 設定・機密・Pod の情報をファイルとして見せる（8 章） |
| **ephemeral（汎用の一時ボリューム）** | Pod と同じ。PVC が自動で作られ、Pod と一緒に消える | 大きな一時領域（スクラッチ）。PVC と同じ機能（クラス・容量・拡張）が使える |
| **persistentVolumeClaim** | **Pod より長く残る** | データの永続化 |
| **hostPath** | ノードに残る | ノードのファイルを読む。**セキュリティ上のリスクが大きく、避ける**。ノードごとに中身が違う |
| **image** | Pod の間 | OCI イメージの中身を読み取り専用でマウント（v1.36 で安定版） |

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: scratch
spec:
  containers:
  - name: app
    image: busybox:1.37
    command: ["sh", "-c", "echo data > /cache/x; sleep 3600"]
    volumeMounts:
    - name: cache
      mountPath: /cache
    - name: ram
      mountPath: /fast
  volumes:
  - name: cache
    emptyDir:
      sizeLimit: 500Mi
  - name: ram
    emptyDir:
      medium: Memory
      sizeLimit: 64Mi
```

- **emptyDir は、コンテナーがクラッシュしても残る**が、**Pod がノードから消える（削除・退去）と消える**。
- `volumeMounts` の `readOnly: true`・`subPath`（ボリュームの一部のディレクトリだけをマウント）・`mountPath` を使い分ける。**マウントするボリュームの `name` は `volumes` の名前と一致**させる。
- `volumes` に書いたのに `volumeMounts` で参照しない、またはその逆（名前の綴り違い）は、典型的な作成エラー（`spec.containers[0].volumeMounts[0].name: Not found: "名前"`）になる。

---

## 6. 永続ボリューム：PVC を使う（アプリ側の手順）

アプリ開発者が書くのは **PVC（要求）と Pod（利用）**。PV（実体）は管理者が用意するか、StorageClass による**動的プロビジョニング**で自動に作られる。

```yaml
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: app-data
spec:
  accessModes:
  - ReadWriteOnce
  resources:
    requests:
      storage: 1Gi
  # storageClassName: fast    # 省略すると既定の StorageClass。空文字 "" は「クラス無しの PV だけ」
---
apiVersion: v1
kind: Pod
metadata:
  name: writer
spec:
  containers:
  - name: app
    image: busybox:1.37
    command: ["sh", "-c", "date >> /data/log.txt; sleep 3600"]
    volumeMounts:
    - name: data
      mountPath: /data
  volumes:
  - name: data
    persistentVolumeClaim:
      claimName: app-data
```

```bash
kubectl get pvc,pv                       # STATUS が Bound になるのを見る
kubectl describe pvc app-data            # Pending のときは Events に理由
kubectl get storageclass                 # (default) の付いたものが既定
kubectl exec writer -- cat /data/log.txt
kubectl delete pod writer && kubectl apply -f pod.yaml   # Pod を作り直しても中身が残る
```

- **`kubectl create pvc` は無い**。YAML を書く（`kubectl explain pvc.spec` で項目を確認）。公式ドキュメントのサンプルをコピーして直すのが速い。
- PVC は **Pod と同じ名前空間**のものだけを参照できる。
- **Pending のまま**：StorageClass が無い／既定が無い・容量やアクセスモードに合う PV が無い・`volumeBindingMode: WaitForFirstConsumer`（Pod が起動するまで待つのは正常）。`describe pvc` の Events を読む。
- **`storageClassName` を書かない**と既定のクラスが使われる。**`""`（空文字）を書く**と既定を使わず、クラス無しの PV だけを探す。**別物**。
- アクセスモード：`ReadWriteOnce`（1つの**ノード**から読み書き。同じノードの複数 Pod は使える）・`ReadOnlyMany`・`ReadWriteMany`・`ReadWriteOncePod`（1つの **Pod** だけ）。
- **PVC の削除後の PV の扱いは、PV の回収ポリシー**（`Delete`：動的プロビジョニングの既定、`Retain`：データを残す）。データを失いたくないなら、削除する前に確認する。
- 使用中の PVC を削除しても、Pod が使い終わるまで `Terminating` のまま消えない。

### Deployment と PVC の組み合わせの落とし穴

- **レプリカが複数なら、ReadWriteOnce の PVC を1つ共有できるとは限らない**（別のノードに置かれた Pod は使えない）。レプリカごとに別のボリュームが要るなら StatefulSet の `volumeClaimTemplates`。
- ローリングアップデートで、旧 Pod と新 Pod が同時に動くと、`ReadWriteOnce` のボリュームを別ノードで取り合うことがある。この組み合わせでは `strategy.type: Recreate`（旧 Pod を全部止めてから新しい Pod を作る）にする。

```yaml
# 汎用の一時ボリューム：Pod と同じ寿命の PVC を自動で作る
apiVersion: v1
kind: Pod
metadata:
  name: scratch-pod
spec:
  containers:
  - name: app
    image: busybox:1.37
    command: ["sleep", "3600"]
    volumeMounts:
    - name: scratch
      mountPath: /scratch
  volumes:
  - name: scratch
    ephemeral:
      volumeClaimTemplate:
        spec:
          accessModes: ["ReadWriteOnce"]
          resources:
            requests:
              storage: 1Gi
```

- 自動で作られる PVC の名前は **`<Pod 名>-<ボリューム名>`**（上の例は `scratch-pod-scratch`）。Pod が削除されると、その PVC も消える。

---

## 7. どれを選ぶか（ボリューム）

| 要件 | 選ぶもの |
| --- | --- |
| コンテナー間で一時的にファイルを渡す | `emptyDir` |
| 速い一時領域（メモリ上でよい） | `emptyDir` ＋ `medium: Memory`（容量はメモリの上限に含まれる） |
| Pod を作り直してもデータを残す | PVC（`persistentVolumeClaim`） |
| 大きな一時領域を、ストレージクラスの機能つきで | 汎用の一時ボリューム（`ephemeral`） |
| 設定ファイルをファイルとして見せる | `configMap`／`secret` |
| Pod ごとに別の永続ストレージ | StatefulSet の `volumeClaimTemplates` |
| ノードのファイルを読む（ログ収集など） | `hostPath`（読み取り専用で。避けられるなら避ける） |

---

## 8. まとめ：よく混同する点

| 比べるもの | 違い |
| --- | --- |
| Deployment と StatefulSet | 交換可能な Pod／安定した名前・順序・Pod ごとの PVC |
| Deployment と DaemonSet | N 個を維持／各ノードに1つ |
| Job と CronJob | 1回の実行／スケジュールで Job を作る |
| Job の `Never` と `OnFailure` | 失敗した Pod が残る（新しい Pod を作る）／同じ Pod でコンテナーを再起動 |
| `completions` と `parallelism` | 成功させる総数／同時実行数 |
| `concurrencyPolicy` の3値 | 並行／今回を飛ばす／前回を止めて入れ替え |
| init コンテナーとサイドカー | 完了して次へ進む／`restartPolicy: Always` で動き続ける |
| サイドカー・アンバサダー・アダプター | 補助／外への接続の代理／出力の変換（役割の名前） |
| `emptyDir` と PVC | Pod の間だけ／Pod より長く |
| `storageClassName` を省略と `""` | 既定のクラスを使う／クラス無しの PV だけ |
| ReadWriteOnce と ReadWriteOncePod | 1つのノードから／1つの Pod だけ |
| `kubectl run` の `--` と `--command` | 既定は `args`／`--command` で `command` |

---

## 9. 事実 → URL（v1.37）

| 事実 | URL |
| --- | --- |
| Deployment の更新と `selector`・ロールバック | https://kubernetes.io/docs/concepts/workloads/controllers/deployment/ |
| DaemonSet・StatefulSet（`volumeClaimTemplates`・ヘッドレス Service・PVC は残る） | https://kubernetes.io/docs/concepts/workloads/controllers/daemonset/ ・ https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/ |
| Job（`completions`・`parallelism`・`backoffLimit` 既定 6・`activeDeadlineSeconds`・`ttlSecondsAfterFinished`・`completionMode`・`restartPolicy` は `Never`／`OnFailure`） | https://kubernetes.io/docs/concepts/workloads/controllers/job/ |
| CronJob（`schedule` の書式とマクロ・`timeZone`・`concurrencyPolicy`・`startingDeadlineSeconds`・100 回の取り逃がし・履歴の既定） | https://kubernetes.io/docs/concepts/workloads/controllers/cron-jobs/ |
| Pod 内のコンテナーはネットワーク名前空間を共有し `localhost` で通信できる | https://kubernetes.io/docs/concepts/workloads/pods/ |
| init コンテナーの動作と `Init:N/M` などの STATUS | https://kubernetes.io/docs/concepts/workloads/pods/init-containers/ ・ https://kubernetes.io/docs/tasks/debug/debug-application/debug-init-containers/ |
| サイドカー（`initContainers` ＋ `restartPolicy: Always`・v1.33 で安定版） | https://kubernetes.io/docs/concepts/workloads/pods/sidecar-containers/ |
| サイドカー・アンバサダー・アダプターの定義と例 | https://kubernetes.io/blog/2015/06/the-distributed-system-toolkit-patterns/ |
| `emptyDir`（`medium: Memory`・`sizeLimit`・クラッシュで消えない）・`hostPath`・`image` ボリューム・`subPath` | https://kubernetes.io/docs/concepts/storage/volumes/ |
| 汎用の一時ボリューム（`ephemeral.volumeClaimTemplate`・PVC の名前は Pod 名とボリューム名をハイフンでつなぐ・Pod の削除で PVC も消える） | https://kubernetes.io/docs/concepts/storage/ephemeral-volumes/ |
| PV と PVC（バインド・アクセスモード・回収ポリシー・使用中の保護・StorageClass の指定） | https://kubernetes.io/docs/concepts/storage/persistent-volumes/ |
| `kubectl create job`／`cronjob` の `--from`・雛形（`restartPolicy`）・`kubectl run --command` | 手元の kubectl v1.37.4 の `--help` と `--dry-run=client` で確認 |

〔補足〕を付けた点（サイドカーが READY に数えられるか）はカードにしない。
