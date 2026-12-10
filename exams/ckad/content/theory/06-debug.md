---
title: Kubernetes でのデバッグ（Pod の状態の読み方・exec／port-forward／debug・よくある障害の直し方）
order: 6
field: アプリケーションの観測と保守
desc: apply が失敗したときの読み方・Pod の STATUS と原因・describe と logs と events の順序・exec／cp／port-forward・エフェメラルコンテナーと Pod の複製・Deployment と Job の障害・設定と権限の障害
---

# Kubernetes でのデバッグ

「アプリケーションの観測と保守」（15%）の最後の項目。前章（05-observe）の道具（`get`・`describe`・`logs`・`top`・プローブ）を使って、**壊れた状態を直す**。対象は Kubernetes v1.37。Service や NetworkPolicy の障害は 11・12 章に詳しい。

| カリキュラムの項目（原文の言い換え） | 節 |
| --- | --- |
| Kubernetes でのデバッグ | 1〜8 |

---

## 1. 切り分けの順序

状態が変わったら、まず**3手**。毎回同じ。

```bash
kubectl get pod web-1 -o wide                    # STATUS・RESTARTS・どのノード・IP
kubectl describe pod web-1                       # State／Last State／Reason／Exit Code、Events（最後まで読む）
kubectl logs web-1 [-c コンテナー] [--previous]   # アプリの出力（落ちるなら --previous）
```

その先は **STATUS** で分かれる（次節）。それでも分からなければ、中に入る（`exec`）・外から確かめる（`port-forward`）・別のコンテナーで調べる（`debug`）。

### 手順の型

1. **どの階層か**を決める：Pod 自体（起動しない・落ちる）／ワークロード（Deployment が増えない・更新が止まる）／通信（Service・Ingress・NetworkPolicy）／設定・権限。
2. **Events**（`describe` の末尾、`kubectl get events --sort-by=.lastTimestamp`）を読む。ほとんどの原因はここに書いてある。
3. **1つだけ直して、もう一度確かめる**。複数を同時に変えない。
4. 名前空間とコンテキストを疑う：`kubectl config current-context`・`-n`。

---

## 2. `kubectl apply` が失敗するとき

| エラーの形 | 原因 | 対処 |
| --- | --- | --- |
| `error: error parsing x.yaml: error converting YAML to JSON` | YAML の書式（インデント・タブ・コロンの後の空白・クォート） | 行番号の周辺を見る。インデントは空白で |
| `unknown field "spec.template.spec.container"`（strict 検証） | 項目名の綴りの誤り（`containers`・`volumeMounts` など複数形・大文字小文字） | `kubectl explain <パス>` で正しい名前を確かめる |
| `missing required field "containers"` など | 必須項目の不足 | `kubectl explain` で必須を確認 |
| `no matches for kind "Deployment" in version "apps/v1beta1"` | 古い（配信停止の）apiVersion | 5 章 1 節 |
| `spec.selector: Invalid value ... selector does not match template labels` | Deployment の `selector` とテンプレートのラベルが不一致 | ラベルをそろえる |
| `field is immutable` | 作成後に変更できない項目（`selector`・Job の `template`・Pod の多くの項目など） | 削除して作り直す（`kubectl replace --force`）。Pod の項目は `kubectl get pod -o yaml` を直して作り直す |
| `Error from server (Forbidden): ... exceeded quota` | ResourceQuota の超過 | `kubectl describe quota -n 名前空間`（7 章） |
| `Error from server (NotFound): namespaces "x" not found` | 名前空間が無い | `kubectl create namespace x` |
| `Invalid value: "Web": a lowercase RFC 1123 ...` | 名前に大文字や `_` が使えない | 小文字・数字・`-`・`.` のみ |

- `kubectl apply` は既定で**スキーマ検証（`--validate=strict`）**をする。未知の項目はエラーになる（`--validate=false` や `ignore` は項目を黙って捨てる。**使わない**）。
- 実行前の確認：`kubectl apply -f x.yaml --dry-run=server`（サーバーの検証まで通す）・`kubectl diff -f x.yaml`（変更の差分）。
- 速く書く：雛形は `kubectl create/run ... --dry-run=client -o yaml`、項目は `kubectl explain`、公式のサンプルのコピー。

---

## 3. Pod の STATUS と原因

`describe` の **Events** が最も多くを語る。

| STATUS | 意味 | 主な原因 | 確認と対処 |
| --- | --- | --- | --- |
| **Pending** | **スケジュールされていない**（ノードが決まっていない） | 資源不足（`Insufficient cpu/memory`）・`nodeSelector` に合うノードが無い・taint・**PVC が未バインド**・クォータ | Events の `FailedScheduling`（`0/3 nodes are available: ...` の内訳）。requests を下げる・PVC を直す |
| **ContainerCreating** | ノードに割り当て済みで、コンテナーを作成中 | イメージの取得中・**ボリュームのマウントの失敗**（PVC・Secret・ConfigMap が無い）・CNI の障害 | Events の `FailedMount`・`FailedCreatePodSandBox`。名前と名前空間 |
| **ErrImagePull / ImagePullBackOff** | イメージを取得できない（`BackOff` は再試行の待ち） | **イメージ名・タグの誤り**・存在しない・プライベートレジストリの認証（`imagePullSecrets`）が無い・誤り | Events の `Failed to pull image`。`kubectl set image`（または YAML を直す）／`kubectl create secret docker-registry` |
| **CrashLoopBackOff** | 起動と終了を繰り返し、再起動の待ちが**指数的に伸びている**（上限 5 分） | アプリのエラー・設定（環境変数・ファイル）の誤り・**liveness の失敗**・OOM・`command` の誤り | `kubectl logs --previous`・`describe` の `Last State`／`Exit Code` |
| **Error / RunContainerError** | コンテナーの起動に失敗 | 実行ファイルが無い（`command` の誤り）・マウントの誤り・権限 | Events・`describe` の `Reason`／`Message` |
| **CreateContainerConfigError** | コンテナーの設定を作れない | **参照する ConfigMap・Secret・キーが無い**（`configMapKeyRef`・`secretKeyRef`）・`runAsNonRoot` と root のイメージの不整合 | Events に `configmap "x" not found`・`couldn't find key`。作る、名前やキーを直す |
| **OOMKilled**（Reason） | **メモリの limit を超えて**強制終了された | `limits.memory` が小さい・メモリのリーク | `describe` の `Last State: Terminated  Reason: OOMKilled`。limit を上げる（7 章） |
| **Init:0/1・Init:Error・Init:CrashLoopBackOff** | init コンテナーが終わっていない／失敗 | 待っている依存先が無い・設定の誤り | `kubectl logs web-1 -c <init コンテナー>` |
| **Running で READY が 0/1** | **readiness プローブが失敗**（Service の宛先から外れている） | アプリが準備できていない・プローブの `path`／`port` の誤り | Events の `Readiness probe failed`。`port-forward` で直接確認 |
| **Terminating のまま** | 削除が終わらない | ファイナライザー・ノードの障害・終了処理の待ち（`terminationGracePeriodSeconds`） | `kubectl get pod -o yaml` の `metadata.finalizers`。最終手段 `kubectl delete pod --force --grace-period=0` |
| **Completed** | 正常終了（Job の Pod など） | | 正常 |
| **Evicted** | ノードの圧迫で追い出された | ノードの資源不足 | 管理者へ。`requests` の設定を見直す |

- **`CrashLoopBackOff` は原因ではなく「繰り返し落ちている」という状態**。原因は `logs --previous`・`Exit Code`・`describe`。
- **`Exit Code`**〔補足：一般的な慣習〕：`0` 正常、`1` などはアプリのエラー、`137` は SIGKILL（OOMKilled やプローブによる強制終了）、`143` は SIGTERM。
- **liveness が原因の再起動**は、Events に `Liveness probe failed` と `Container ... failed liveness probe, will be restarted` が出る。
- `Pending` と `ContainerCreating` の違い：前者は**まだノードが決まっていない**（スケジューラーの問題）、後者は**ノードでの準備中**（kubelet・ボリューム・イメージ）。

### 壊れた Pod と直し方の例

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: broken
spec:
  containers:
  - name: app
    image: nginx:1.27
    env:
    - name: DB_PASSWORD
      valueFrom:
        secretKeyRef:
          name: db-secret            # この Secret が無い／キーが違うと CreateContainerConfigError
          key: password
    resources:
      limits:
        memory: 16Mi                 # 小さすぎると OOMKilled
    livenessProbe:
      httpGet:
        path: /healthz               # 存在しないパスだと失敗し続け、再起動を繰り返す
        port: 80
```

```bash
kubectl describe pod broken | tail -15         # Events: secret "db-secret" not found
kubectl create secret generic db-secret --from-literal=password=pw    # 無い Secret を作る
kubectl get pod broken -w                      # 直ると自動で進む（Pod を作り直さなくてよいことが多い）
```

- 多くの Pod の仕様は**作成後に変更できない**。Pod の更新で変えられるのは、`spec.containers[*].image`・`spec.initContainers[*].image`・`spec.activeDeadlineSeconds`・`spec.terminationGracePeriodSeconds`・`spec.tolerations`（追加のみ）・`spec.schedulingGates` だけ（リソースのリサイズは `resize` サブリソース）。変えられなければ、削除して直した YAML で作り直す（`kubectl replace --force -f pod.yaml`）。Deployment 配下ならテンプレートを直せばよい。

---

## 4. 中に入る・外から確かめる

```bash
kubectl exec -it web-1 -- sh                        # 中に入る（複数コンテナーなら -c）
kubectl exec web-1 -- cat /etc/config/app.conf      # 設定ファイルの中身
kubectl exec web-1 -- env | sort                    # 環境変数
kubectl exec web-1 -- ls -l /data                   # ボリュームの中身
kubectl port-forward pod/web-1 8080:80              # ローカルの 8080 から Pod の 80 へ（別の端末で curl localhost:8080）
kubectl port-forward svc/web 8080:80                # Service 経由（Service の宛先の Pod のうち1つ）
kubectl port-forward deploy/web 8080:80
kubectl cp web-1:/var/log/app.log ./app.log         # ファイルを取り出す（コンテナー内に tar が必要）
kubectl cp ./local.txt web-1:/tmp/local.txt
kubectl run tmp --image=busybox:1.37 --rm -it --restart=Never -- sh      # 一時の調査用 Pod（終了で自動削除）
kubectl run tmp --image=curlimages/curl --rm -it --restart=Never -- curl -s http://web.dev.svc.cluster.local
```

- **`port-forward` はフォアグラウンドで動き続ける**。別の端末で確かめるか、`&` でバックグラウンドにする。Service への `port-forward` は、特定の Pod に固定される（負荷分散はしない）。
- **一時の調査用 Pod** は、クラスター内の DNS と Service への到達を確かめる定番。`--rm -it --restart=Never` を付ければ、終了で消える。名前空間に注意（別の名前空間の Service は `名前.名前空間` で呼ぶ）。
- 入れるシェルが無いコンテナー（distroless など）には、次の `debug` を使う。

### `kubectl debug`

```bash
# エフェメラルコンテナーを追加（既存の Pod を作り直さない）
kubectl debug -it web-1 --image=busybox:1.37 --target=app
# Pod を複製して調べる（元の Pod は触らない）
kubectl debug web-1 -it --copy-to=web-debug --image=busybox:1.37            # 調査用のコンテナーを追加した複製
kubectl debug web-1 -it --copy-to=web-debug --container=app -- sh           # 複製して、コマンドを sh に変える（起動直後に落ちる Pod の調査）
kubectl debug web-1 --copy-to=web-debug --set-image='*=busybox:1.37'        # 複製して、イメージを差し替える
kubectl debug node/worker-1 -it --image=busybox:1.37                        # ノードの調査（ノードの / は /host）
```

- **エフェメラルコンテナー**は、動いている Pod に**後から**足す調査用のコンテナー（再起動されず、後から消せない）。`--target=<コンテナー名>` を付けると、そのコンテナーのプロセスが見える（ランタイムが対応している場合）。
- 追加には、**`pods/ephemeralcontainers` サブリソースへの権限**（`update` か `patch`）が必要。**Pod 本体への `patch` 権限だけでは追加できない**。このサブリソースは既定の `admin`・`edit` ClusterRole に含まれない。
- `--profile`（`general`・`baseline`・`restricted`・`netadmin`・`sysadmin`・`legacy`）で、調査用コンテナーの `securityContext` を選ぶ。既定は `legacy`（今後非推奨の予定）。
- **起動直後に落ちるコンテナー**：`--copy-to` で `command` を `sleep` などに変えた複製を作って、中に入って手で起動してみる。

---

## 5. ワークロードの障害（Deployment・Job・CronJob）

| 症状 | 原因 | 確認と対処 |
| --- | --- | --- |
| Deployment の `READY` が増えない | Pod の障害（上の表）／**ReplicaSet が Pod を作れない**（ResourceQuota の超過・LimitRange・ServiceAccount が無い・アドミッションの拒否） | `kubectl describe rs <名前>` の Events（`FailedCreate`） |
| 更新が止まる | 新しい Pod が Ready にならない | `kubectl rollout status`・`kubectl get rs`・新しい Pod の `describe`／`logs` |
| 更新後に動かない | 新しい版に不具合 | `kubectl rollout undo deploy/web`（3 章） |
| ConfigMap を変えたが反映されない | **環境変数**は Pod の再起動まで反映されない。**ボリューム**は遅れて反映（`subPath` は反映されない） | `kubectl rollout restart deploy/web` |
| Job が終わらない・失敗 | `backoffLimit`（既定 6）・`activeDeadlineSeconds`・Pod の失敗 | `kubectl describe job`・`kubectl logs job/名前`・`kubectl get pods -l job-name=名前` |
| CronJob が動かない | `schedule` の書式・`suspend: true`・`startingDeadlineSeconds`・時刻はコントローラーの時刻（既定は UTC。`timeZone` で指定） | `kubectl describe cronjob`・`kubectl get jobs` |
| DaemonSet が一部のノードにいない | taint に toleration が無い・`nodeSelector` | `kubectl describe ds` |
| StatefulSet が進まない | 前の Pod が Ready でない（順序）・PVC が未バインド | `kubectl describe sts`・`kubectl get pvc` |

---

## 6. 設定とアクセス権の障害

| 症状 | 原因 | 確認と対処 |
| --- | --- | --- |
| `Error from server (Forbidden): ... cannot list resource "pods"` | **RBAC の権限不足** | `kubectl auth can-i list pods -n dev --as=system:serviceaccount:dev:app`（9 章） |
| Pod 内のアプリが API で 403 | ServiceAccount に権限が無い／`serviceAccountName` の誤り | `kubectl get pod -o jsonpath='{.spec.serviceAccountName}'`・RoleBinding の `subjects` |
| Secret／ConfigMap が見つからない | **名前空間の違い**（Pod と同じ名前空間のものしか使えない）・綴り | `kubectl get cm,secret -n 名前空間` |
| 環境変数が空・値が違う | キー名の誤り・`envFrom` の重複・Secret の値の base64 の誤り | `kubectl exec pod -- env`・`kubectl get secret x -o jsonpath='{.data.key}' \| base64 -d` |
| 想定の名前空間・クラスターで操作していない | コンテキストと `-n` | `kubectl config current-context`・`kubectl config view --minify`・`kubectl config set-context --current --namespace=名前空間` |
| root で動かない／書き込めない | `securityContext`（`runAsNonRoot`・`readOnlyRootFilesystem`・`runAsUser`）とイメージの不整合 | `kubectl exec pod -- id`・10 章 |

---

## 7. 通信の障害（概要）

通信は**外側から順に**確かめる（詳しくは 11・12 章）。

1. Pod は Ready か：`kubectl get pods -o wide`（READY 1/1）
2. Service が Pod を選んでいるか：`kubectl get endpointslices -l kubernetes.io/service-name=名前`（宛先が空なら selector のラベルが合っていない、または Pod が Ready でない）
3. ポートは合っているか：Service の `targetPort` と、コンテナーが実際に待ち受けているポート
4. クラスター内から届くか：`kubectl run tmp --image=busybox:1.37 --rm -it --restart=Never -- wget -qO- http://名前:ポート`
5. DNS：`nslookup 名前`（同じ名前空間は短い名前、別は `名前.名前空間`）
6. NetworkPolicy が遮断していないか：`kubectl get networkpolicy`（12 章）
7. 外から：Ingress・Ingress コントローラー（11 章）

---

## 8. まとめ：よく混同する点

| 比べるもの | 違い |
| --- | --- |
| Pending と ContainerCreating | ノードが決まっていない（スケジューラー・資源・PVC）／ノードで準備中（イメージ・ボリューム） |
| ImagePullBackOff と CrashLoopBackOff | イメージを取得できない／起動した後に落ちる |
| CreateContainerConfigError と CrashLoopBackOff | 参照先の ConfigMap・Secret が無くて**起動できない**／起動したが**アプリが落ちる** |
| `READY 0/1` と `RESTARTS` の増加 | readiness の失敗／liveness の失敗かアプリの異常終了 |
| `logs` と `logs --previous` | 現在のコンテナー／直前に終わったコンテナー |
| `exec` と `debug` | 既存のコンテナーに入る（シェルが要る）／別のコンテナーを足す・Pod を複製する |
| エフェメラルコンテナーと `--copy-to` | 動いている Pod に足す（消せない）／元を触らない複製 |
| `port-forward` と `kubectl run tmp` | 手元から Pod・Service へ／クラスターの中から確かめる |
| `--dry-run=client` と `=server` | 手元で整形／サーバーの検証まで |

---

## 9. 事実 → URL（v1.37）

| 事実 | URL |
| --- | --- |
| Pod のデバッグの順序（`describe`・Pending・Waiting・クラッシュ） | https://kubernetes.io/docs/tasks/debug/debug-application/debug-pods/ |
| `kubectl describe`・ログ・`exec`・エフェメラルコンテナー（`pods/ephemeralcontainers` サブリソースへの `update`／`patch` 権限。Pod 本体の `patch` だけでは足りない・既定の `admin`／`edit` には含まれない）・Pod の複製（`--copy-to`・`--set-image`）・ノードの調査・`--profile`（`legacy` が既定） | https://kubernetes.io/docs/tasks/debug/debug-application/debug-running-pod/ ・既定の `admin`／`edit` に `pods/ephemeralcontainers` が無いことは、ブートストラップの RBAC の定義（v1.37.4）https://github.com/kubernetes/kubernetes/blob/v1.37.4/plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go で確認（`edit` の Pod の書き込みは `pods`・`pods/attach`・`pods/proxy`・`pods/exec`・`pods/portforward` だけ。`ephemeralcontainers` の語は定義に出てこない） |
| init コンテナーの STATUS（`Init:N/M`・`Init:Error`・`Init:CrashLoopBackOff`） | https://kubernetes.io/docs/tasks/debug/debug-application/debug-init-containers/ |
| 終了メッセージ | https://kubernetes.io/docs/tasks/debug/debug-application/determine-reason-pod-failure/ |
| コンテナーへのシェル（`kubectl exec`） | https://kubernetes.io/docs/tasks/debug/debug-application/get-shell-running-container/ |
| Service のデバッグ | https://kubernetes.io/docs/tasks/debug/debug-application/debug-service/ |
| `kubectl apply --validate` の既定（strict）・`kubectl run --rm -it --restart=Never`・`port-forward`・`cp`・`debug` | 手元の kubectl v1.37.4 の `--help` で確認 |
| 一部の項目が作成後に変更できない（Deployment の `selector` など） | https://kubernetes.io/docs/concepts/workloads/controllers/deployment/ |

〔補足〕を付けた点（終了コードの意味は一般的な慣習）はカードにしない。Pod の更新できる項目は公式の Pod のページ（https://kubernetes.io/docs/concepts/workloads/pods/）の記述による。
