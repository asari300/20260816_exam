---
title: API の廃止・プローブ・kubectl による監視・コンテナーのログ
order: 5
field: アプリケーションの観測と保守
desc: API の非推奨と廃止の規則・古い apiVersion の直し方・liveness／readiness／startup プローブの書き方と既定値・kubectl get／describe／events／top・コンテナーのログの読み方
---

# API の廃止・プローブ・kubectl による監視・コンテナーのログ

「アプリケーションの観測と保守」は公式カリキュラムで **15%**。本章が前半（API の廃止・プローブ・CLI での監視・ログ）、次章（06-debug）が最後の項目（デバッグ）。対象は Kubernetes v1.37。

| カリキュラムの項目（原文の言い換え。原文は "API depreciations" と綴る） | 節 |
| --- | --- |
| API の非推奨（deprecation）を理解する | 1 |
| プローブとヘルスチェックを実装する | 2 |
| 組み込みの CLI ツールでアプリケーションを監視する | 3 |
| コンテナーのログを使う | 4 |
| Kubernetes でのデバッグ | 次章（06-debug） |

---

## 1. API の非推奨と廃止

Kubernetes の API は進化し、古い版は**非推奨（deprecated）→ 配信停止（removed）**になる。古い `apiVersion` で書いたマニフェストは、新しいクラスターでは適用できなくなる。

### 規則の要点

| 段階 | 例 | 規則 |
| --- | --- | --- |
| alpha（`v1alpha1`） | | 予告なしに**どのリリースでも**削除されうる |
| beta（`v1beta1`） | | 導入から最長 9 か月または 3 マイナーリリース（長い方）で非推奨にし、非推奨から 9 か月または 3 リリース（長い方）で配信を止める |
| GA（`v1`） | `apps/v1` `batch/v1` | 非推奨にはできるが、**メジャーバージョンの中では削除されない**（現時点で GA の API を削除する予定は無い） |

### よく出る「古い → 新しい」

| リソース | 古い apiVersion（配信停止の版） | 現在 | 主な変更点 |
| --- | --- | --- | --- |
| Deployment・DaemonSet・StatefulSet・ReplicaSet | `extensions/v1beta1`・`apps/v1beta1`・`apps/v1beta2`（v1.16） | **`apps/v1`** | `spec.selector` が必須で、作成後は変更不可 |
| NetworkPolicy | `extensions/v1beta1`（v1.16） | **`networking.k8s.io/v1`** | |
| Ingress | `extensions/v1beta1`・`networking.k8s.io/v1beta1`（v1.22） | **`networking.k8s.io/v1`** | `spec.backend` → `spec.defaultBackend`・`serviceName` → `service.name`・`servicePort` → `service.port.number`／`.name`・**`pathType` が必須** |
| CronJob | `batch/v1beta1`（v1.25） | **`batch/v1`** | |
| PodDisruptionBudget | `policy/v1beta1`（v1.25） | **`policy/v1`** | 空の `selector: {}` が「全 Pod」に変わった |
| HorizontalPodAutoscaler | `autoscaling/v2beta1`（v1.25）・`v2beta2`（v1.26） | **`autoscaling/v2`** | `targetAverageUtilization` → `target.averageUtilization`＋`target.type: Utilization` |
| CustomResourceDefinition | `apiextensions.k8s.io/v1beta1`（v1.22） | **`apiextensions.k8s.io/v1`** | |
| PodSecurityPolicy | `policy/v1beta1`（v1.25 で削除） | **機能ごと廃止**（Pod Security Admission を使う） | |

- 上の「配信停止」は**そのバージョンのクラスターで古い apiVersion を書くと `no matches for kind ... in version ...` で失敗する**という意味。マニフェストを直す。
- 公式の一覧（Deprecated API Migration Guide）にあるのは**配信停止になった版**。「非推奨だがまだ動く」ものは、API サーバーの応答の警告（下記）で分かる。

### 見つける・直す

```bash
kubectl apply -f old.yaml          # 非推奨の API を使うと、警告が出る:  Warning: ... is deprecated in v1.x+, unavailable in v1.y+; use ... instead
kubectl apply -f old.yaml --warnings-as-errors      # 警告をエラーにする（検査向け）
kubectl api-versions               # このクラスターが配信する group/version の一覧
kubectl api-resources              # リソースの種類・短縮名・apiVersion・名前空間の要否・kind
kubectl api-resources --api-group=apps
kubectl explain deployment                         # 現在の apiVersion と項目
kubectl explain deployment.spec.strategy --recursive
kubectl explain hpa --api-version=autoscaling/v2   # 版を指定して見る
```

- **現在の apiVersion は `kubectl api-resources`（APIVERSION 列）か `kubectl explain <種類>`（`GROUP:` と `VERSION:`）で確かめる**。公式ドキュメントのサンプルをコピーするのが確実。
- 古い YAML の直し方：①`apiVersion` を新しいものに ②その版で変わった項目を直す（上の「主な変更点」）③`kubectl apply --dry-run=server` で検査（サーバーの検証を通るので、受け付けられない版や項目が分かる）。
- 変換用の `kubectl convert` は **kubectl に入っていない**（別途プラグインのインストールが必要）。実機の kubectl v1.37.4 で `unknown command "convert"` になることを確認した。公式は `kubectl convert -f <file> --output-version <group>/<version>` を紹介するが、既定値が最適とは限らないので結果を確認する。
- 監視する側の手段（管理者向け）：API サーバーのメトリクス `apiserver_requested_deprecated_apis`、監査ログの注釈。

> **引っかけ**：`apiVersion` の古いものは**エラーが出るまで気づかない**ことが多い。ドキュメントやブログの古いサンプル（`extensions/v1beta1` の Ingress、`apps/v1beta1` の Deployment）をそのまま使わない。

---

## 2. プローブとヘルスチェック

kubelet がコンテナーに定期的に問い合わせて、その結果で動作を変える。

| プローブ | 失敗したら | 問うこと | 使いどころ |
| --- | --- | --- | --- |
| **liveness**（生存） | **コンテナーを再起動**（`restartPolicy` に従う） | 固まっていないか | デッドロックなど、自力で戻らない異常 |
| **readiness**（準備完了） | **Service の宛先から外す**（再起動しない） | 通信を受けてよいか | 起動直後・一時的な過負荷・依存先の待ち。**コンテナーの全期間で動き続ける** |
| **startup**（起動） | 失敗が続くとコンテナーを再起動。**成功するまで liveness と readiness は動かない** | 起動が終わったか | 起動が遅いアプリ |

### 方式（どれか1つ）

| 方式 | 成功の条件 | 例 |
| --- | --- | --- |
| `httpGet` | HTTP の応答が **200〜399** | `path: /healthz`・`port: 8080`（`httpHeaders` も指定可） |
| `tcpSocket` | TCP で接続できる | `port: 3306` |
| `exec` | コマンドの**終了コードが 0** | `command: ["cat", "/tmp/healthy"]` |
| `grpc` | gRPC のヘルスチェックプロトコルで SERVING | `port: 2379`（名前付きポートは使えない） |

### 項目と既定値（v1.37 の API 定義で確認）

| 項目 | 既定 | 意味 |
| --- | --- | --- |
| `initialDelaySeconds` | 0 | 起動してから最初のプローブまでの待ち |
| `periodSeconds` | **10** | 実行の間隔 |
| `timeoutSeconds` | **1** | 応答を待つ秒数 |
| `failureThreshold` | **3** | 連続して何回失敗したら「失敗」と判定するか |
| `successThreshold` | **1** | 連続して何回成功したら「成功」に戻るか（**liveness と startup は 1 のみ**） |

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: probed
spec:
  containers:
  - name: web
    image: nginx:1.27
    ports:
    - name: http
      containerPort: 80
    startupProbe:                 # 起動を最大 30 × 5 = 150 秒待つ
      httpGet:
        path: /
        port: http                # 名前付きポートも使える（grpc は不可）
      failureThreshold: 30
      periodSeconds: 5
    livenessProbe:
      httpGet:
        path: /
        port: http
      periodSeconds: 10
      failureThreshold: 3
    readinessProbe:
      tcpSocket:
        port: 80
      periodSeconds: 5
---
apiVersion: v1
kind: Pod
metadata:
  name: exec-probe
spec:
  containers:
  - name: app
    image: busybox:1.37
    command: ["sh", "-c", "touch /tmp/healthy; sleep 30; rm -f /tmp/healthy; sleep 600"]
    livenessProbe:
      exec:
        command: ["cat", "/tmp/healthy"]
      initialDelaySeconds: 5
      periodSeconds: 5
```

- **startup プローブが成功するまで、liveness と readiness は始まらない**。遅い起動のアプリは、liveness の `initialDelaySeconds` を大きくするより startup プローブ（`failureThreshold × periodSeconds` が最大の待ち時間）が安全。
- **liveness と readiness は互いに待たない**。readiness の前に待ちたいなら `initialDelaySeconds` か startup プローブ。
- **`timeoutSeconds` の既定は 1 秒**。応答の遅いエンドポイントは、これを延ばさないと失敗が続く。
- **liveness を、外部の依存先（DB など）の確認にしない**。依存先が落ちると全 Pod が再起動を繰り返す。依存先の確認は readiness に。
- 向きの違い：liveness の失敗 → `RESTARTS` が増える。readiness の失敗 → `READY 0/1`（再起動しない）、Service の Endpoints から外れる。

```bash
kubectl get pod probed                         # READY と RESTARTS
kubectl describe pod probed                    # Events に Liveness probe failed / Readiness probe failed / Startup probe failed
kubectl get endpointslices -l kubernetes.io/service-name=web     # Ready な Pod の IP だけが入る
kubectl get pod probed -o jsonpath='{.status.containerStatuses[0].ready}{"\n"}'
kubectl logs probed --previous                 # 再起動前のコンテナーのログ
```

### 終了のしかた

- Pod の終了：`terminationGracePeriodSeconds`（既定 **30**）の間に SIGTERM → 待つ → SIGKILL。`lifecycle.preStop`（終了の直前に実行）で後始末を入れられる。
- `restartPolicy`：`Always`（既定）・`OnFailure`・`Never`。再起動の間隔は指数的に延びる（上限 5 分。`CrashLoopBackOff`）。

> **引っかけ**：readiness の失敗では Pod は**再起動されない**。再起動するのは liveness（と startup の失敗）。`READY 0/1` の `Running` Pod が再起動を繰り返さないのは、readiness の失敗だから。

---

## 3. kubectl による監視

### 状態を見る

```bash
kubectl get pods                               # STATUS・READY・RESTARTS・AGE
kubectl get pods -o wide                       # IP とノード
kubectl get pods -w                            # 変化を追い続ける（-w は watch）
kubectl get pods -l app=web --show-labels
kubectl get pods --field-selector=status.phase=Running
kubectl get pods --sort-by=.status.startTime
kubectl get all                                # 名前空間の主要なリソースをまとめて（`all` に入らない種類もある）
kubectl get deploy,rs,pod,svc -l app=web
kubectl describe pod web-1                     # State・Last State・Reason・Exit Code・Events（末尾が最も大事）
kubectl get pod web-1 -o yaml                  # 実際の spec と status
kubectl get pod web-1 -o jsonpath='{.status.phase}{"\n"}'
kubectl get pods -o custom-columns=NAME:.metadata.name,NODE:.spec.nodeName,STATUS:.status.phase
kubectl get events --sort-by=.lastTimestamp    # イベントを時系列で
kubectl events --for pod/web-1                 # そのオブジェクトのイベントだけ
kubectl events --types=Warning                 # 警告だけ
```

- **Pod の `Status` 列は要約**（`Running`・`CrashLoopBackOff`・`ImagePullBackOff` など）。本来の Pod の段階（`status.phase`）は `Pending`・`Running`・`Succeeded`・`Failed`・`Unknown` の5つ。
- `describe` の **Conditions**（`PodScheduled`・`Initialized`・`ContainersReady`・`Ready`）で、どの段階で止まっているかが分かる。
- イベントは**一定時間で消える**（API サーバーの `--event-ttl` の既定は **1 時間**）。起きた直後に見る。
- 名前空間を忘れずに：`-n 名前空間`、全名前空間は `-A`。問題文の最初の `kubectl config use-context` も忘れない。

### 使用量を見る：`kubectl top`

```bash
kubectl top pods                               # Pod の CPU（m = ミリコア）とメモリ
kubectl top pods -A --sort-by=memory           # 全名前空間で、メモリの多い順（cpu でも）
kubectl top pod web-1 --containers             # コンテナーごと
kubectl top pods -l app=web --no-headers       # ラベルで絞り、見出しを消す
kubectl top nodes                              # ノード
```

- **`kubectl top` は metrics-server（Metrics API）が必要**。無いと `error: Metrics API not available`。
- 値は**実際の使用量**。`requests`（予約）や `limits`（上限）とは別物（`kubectl describe node` の Allocated resources は requests の合計）。
- 起動直後の Pod は値が出ない（収集が追いつくまで少し待つ）。
- 限度に対する割合を知りたいときは、`kubectl get pod -o yaml` の `resources` と `top` を見比べる。

### 状態を表すフィールドの読み方

```bash
kubectl get pod web-1 -o jsonpath='{.status.containerStatuses[0].restartCount}{"\n"}'
kubectl get pod web-1 -o jsonpath='{.status.containerStatuses[0].lastState.terminated.reason}{"\n"}'   # OOMKilled など
kubectl get pod web-1 -o jsonpath='{.status.conditions[?(@.type=="Ready")].status}{"\n"}'
kubectl get deploy web -o jsonpath='{.status.availableReplicas}/{.spec.replicas}{"\n"}'
kubectl rollout status deploy/web              # 更新の進行
kubectl wait --for=condition=Ready pod/web-1 --timeout=60s    # 条件を待つ（スクリプト向け）
```

---

## 4. コンテナーのログ

コンテナーのログとして扱われるのは、**標準出力（stdout）と標準エラー（stderr）に書かれたもの**。ファイルに書くアプリは、サイドカーで標準出力に流すか、ログ用のイメージ設定で標準出力へ向ける。

```bash
kubectl logs web-1                            # 単一コンテナーの Pod
kubectl logs web-1 -c sidecar                 # コンテナーを指定（-c）。init コンテナーも -c
kubectl logs web-1 --all-containers --prefix  # 全コンテナー（init を含む）、行頭にコンテナー名
kubectl logs web-1 --previous                 # 1つ前のインスタンス（再起動して消えたクラッシュ直前のログ）。-p
kubectl logs web-1 -f                         # 流し続ける（-f は follow）
kubectl logs web-1 --tail=50 --since=10m --timestamps
kubectl logs -l app=web --tail=20 --max-log-requests=10     # ラベルで複数 Pod（同時取得の既定は 5）
kubectl logs deploy/web                       # Deployment の（いずれかの）Pod
kubectl logs job/report                       # Job の Pod
kubectl logs web-1 > web-1.log                # ファイルに保存（問題文の指定先に）
```

- **クラッシュを繰り返す Pod は `--previous`**。現在のコンテナーは起動直後でログが空のことが多い。
- 複数コンテナーの Pod で `-c` を付けないと、既定のコンテナー（`kubectl.kubernetes.io/default-container` 注釈があればそれ）か、選択を促すメッセージが出る。`Defaulted container "app" out of: app, sidecar` の表示に気づく。
- 複数コンテナーの Pod の既定のコンテナーは、注釈 `kubectl.kubernetes.io/default-container` で決められる（公式の注釈の一覧にある）。
- `kubectl logs deploy/web` は**1つの Pod のログだけ**。全 Pod が要るなら `-l app=web`。
- **ログの回転は kubelet が行う**（`containerLogMaxSize` 既定 10Mi・`containerLogMaxFiles` 既定 5）。`kubectl logs` が読めるのは最新のファイルだけ。
- 終了理由：

```bash
kubectl get pod web-1 -o jsonpath='{.status.containerStatuses[0].lastState.terminated}{"\n"}'   # reason と exitCode
```

  `terminationMessagePath`（既定 `/dev/termination-log`）に書いた内容は `describe` の `Message` に出る。`terminationMessagePolicy: FallbackToLogsOnError` にすると、そのファイルが無いときログの末尾を使う。
- ログ収集の定石（クラスター全体）は、DaemonSet のエージェントか、Pod のサイドカー。アプリの開発では「標準出力に書く」ことが基本。

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: logger
spec:
  containers:
  - name: app
    image: busybox:1.37
    command: ["sh", "-c", "while true; do echo \"$(date) hello\"; sleep 5; done"]
    terminationMessagePolicy: FallbackToLogsOnError
```

---

## 5. 速く切り分ける早見表

| 知りたいこと | コマンド |
| --- | --- |
| 今の状態と再起動回数 | `kubectl get pods` |
| なぜ Pending／起動しないか | `kubectl describe pod`（Events の末尾） |
| アプリが何を出力したか | `kubectl logs`（落ちるなら `--previous`） |
| 直前の終了理由と終了コード | `describe` の `Last State`、または jsonpath の `lastState.terminated` |
| 資源の使用量 | `kubectl top pods`（metrics-server が必要） |
| Service の宛先に入っているか | `kubectl get endpointslices -l kubernetes.io/service-name=名前` |
| 名前空間の最近の出来事 | `kubectl get events --sort-by=.lastTimestamp` |
| 使うべき apiVersion | `kubectl explain 種類`／`kubectl api-resources` |

---

## 6. まとめ：よく混同する点

| 比べるもの | 違い |
| --- | --- |
| liveness / readiness / startup | 失敗時：再起動／宛先から外す／他のプローブを保留（失敗が続くと再起動） |
| `periodSeconds` / `timeoutSeconds` / `failureThreshold` | 間隔／1回の待ち／連続失敗の回数（既定 10 秒・1 秒・3 回） |
| `initialDelaySeconds` と startup プローブ | 固定の待ち／起動を確認できるまで待つ |
| `kubectl logs` と `kubectl logs --previous` | 今のコンテナー／直前に終わったコンテナー（再起動した後の調査用） |
| `kubectl top` と `describe node` の Allocated | 実使用量／requests の合計（予約量） |
| `status.phase` と STATUS 列 | 5つの段階／理由を含む要約（`CrashLoopBackOff` など） |
| 非推奨と配信停止 | 警告が出るがまだ使える／そのバージョンのクラスターで使えない |
| `--dry-run=client` と `=server` | クライアントだけで整形／サーバーの検証を通す（API の版の不一致や拒否が分かる） |

---

## 7. 事実 → URL（v1.37）

| 事実 | URL |
| --- | --- |
| 非推奨ポリシー（alpha・beta・GA の規則、GA は削除されない） | https://kubernetes.io/docs/reference/using-api/deprecation-policy/ |
| 配信停止になった API の一覧と移行先（Deployment・NetworkPolicy は v1.16、Ingress・CRD は v1.22、CronJob・PDB・HPA v2beta1 は v1.25、HPA v2beta2 は v1.26）・`kubectl convert` は別途インストール・`apiserver_requested_deprecated_apis`・クライアントの警告 | https://kubernetes.io/docs/reference/using-api/deprecation-guide/ ・ https://kubernetes.io/blog/2020/09/03/warnings/ |
| プローブの種類・方式（`httpGet` の 200〜399・`exec`・`tcpSocket`・`grpc`・名前付きポート）・readiness は全期間・liveness と readiness は互いに待たない・startup プローブ | https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/ |
| プローブの既定値（`periodSeconds` 10・`timeoutSeconds` 1・`failureThreshold` 3・`successThreshold` 1）・`terminationGracePeriodSeconds` 30・`terminationMessagePath`・`terminationMessagePolicy` | v1.37.4 の OpenAPI 定義（`core.v1.Probe`・`core.v1.Container`・`core.v1.PodSpec`） |
| `--event-ttl` の既定は 1 時間 | https://kubernetes.io/docs/reference/command-line-tools-reference/kube-apiserver/ |
| 注釈 `kubectl.kubernetes.io/default-container` | https://kubernetes.io/docs/reference/labels-annotations-taints/ |
| ログ（標準出力と標準エラー・ログの回転の既定） | https://kubernetes.io/docs/concepts/cluster-administration/logging/ |
| `kubectl logs`・`get`・`events`・`top`・`explain`・`api-resources`・`api-versions`・`wait` のフラグ、`kubectl convert` が無いこと | 手元の kubectl v1.37.4 の `--help` と実行で確認 |
| `kubectl top`（Metrics API・metrics-server） | https://kubernetes.io/docs/tasks/debug/debug-cluster/resource-metrics-pipeline/ |

`kubectl get all` に入る種類の範囲と、`Defaulted container ...` のメッセージの文言は、公式ドキュメントで確認していない（カードにしない）。
