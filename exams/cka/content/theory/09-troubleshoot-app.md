---
title: トラブルシューティング（アプリケーション・Pod・Service・ネットワーク）
order: 9
field: トラブルシューティング
desc: Pod の状態別の切り分け・describe と logs と events・Deployment のロールアウト障害・Service と Endpoints と DNS の疎通確認・NetworkPolicy と Ingress の障害・kubectl debug と port-forward
---

# トラブルシューティング（アプリケーション・Pod・Service・ネットワーク）

前章がクラスター側なら、この章は**アプリケーション側**。**ノードとコントロールプレーンが正常なこと**を前提に、Pod → Service → 外部公開の順に確認する。対象は Kubernetes v1.37。

| カリキュラムの項目（原文の言い換え） | 節 |
| --- | --- |
| アプリケーションの障害をトラブルシュートする | 1〜4 |
| サービスのネットワークをトラブルシュートする | 5〜7 |
| コンテナーの出力ストリームを監視・管理する | 1・2（前章 5 も） |
| ログ・リソース使用量の確認 | 前章（08-troubleshoot-cluster） |

---

## 1. Pod の障害の切り分け

最初の3手は毎回同じ。

```bash
kubectl get pod web-1 -o wide                  # STATUS・RESTARTS・どのノードか
kubectl describe pod web-1                     # State・Last State・Reason・Exit Code・Events（末尾）
kubectl logs web-1 [-c コンテナー] [--previous] # アプリの出力
```

`STATUS` の列は、コンテナーの状態や理由を要約したもの。**`describe` の `Events` が最も多くを語る**。

### 1.1 STATUS と原因

| STATUS | 意味 | 主な原因 | 確認と対処 |
| --- | --- | --- | --- |
| **Pending** | **スケジュールされていない**（ノードが決まっていない） | 資源不足（`Insufficient cpu/memory`）、nodeSelector／affinity に合うノードが無い、taint に tolerations が無い、PVC が未バインド、**スケジューラー停止** | `describe pod` の Events の `FailedScheduling`（`0/3 nodes are available: ...` の内訳）。04 章 |
| **ContainerCreating** | ノードに割り当て済みで、コンテナーを作成中 | イメージの取得中、**ボリュームのマウント失敗**（PVC・Secret・ConfigMap が無い）、CNI の障害（sandbox の作成失敗） | Events の `FailedMount`・`FailedCreatePodSandBox`。名前空間・名前の誤り |
| **ErrImagePull / ImagePullBackOff** | イメージを取得できない（`BackOff` は再試行の待ち） | イメージ名・タグの誤り、存在しない、**プライベートレジストリで `imagePullSecrets` が無い・誤り**、レジストリに届かない、レート制限 | Events の `Failed to pull image ...` に理由。`kubectl set image` で直す、Secret を作る（`kubectl create secret docker-registry`）。ノードで `crictl pull` を試す |
| **CrashLoopBackOff** | コンテナーが起動と終了を繰り返し、**再起動の待ちが指数的に伸びている** | アプリのエラー、設定（環境変数・ファイル）の誤り、**liveness プローブの失敗**、資源（OOM）、コマンドの誤り | `kubectl logs --previous`、`describe` の `Last State`／`Exit Code` |
| **Error / RunContainerError** | コンテナーの起動に失敗 | 実行ファイルが無い（`command` の誤り）、権限、マウントの誤り | Events・`describe` の `Reason`・`Message` |
| **CreateContainerConfigError** | コンテナーの設定を作れない | **参照する ConfigMap・Secret・キーが無い**（`configMapKeyRef`・`secretKeyRef`）、`runAsNonRoot` と root のイメージの不整合など | Events に `configmap "x" not found`、`couldn't find key ... in Secret`。作る、または名前を直す |
| **OOMKilled**（Reason） | コンテナーが **メモリの limit を超えて**カーネルに強制終了された | `limits.memory` が小さい、リーク | `describe` の `Last State: Terminated  Reason: OOMKilled`。limit を増やす。同じ Pod が再起動を繰り返せば CrashLoopBackOff に見える |
| **Init:0/1・Init:Error・Init:CrashLoopBackOff** | init コンテナーが終わっていない／失敗 | 依存する Service が無い（待機ループ）、設定の誤り | `kubectl logs web-1 -c <init コンテナー名>` |
| **Running だが READY が 0/1** | **readiness プローブが失敗している**（Service の宛先から外れる） | アプリが準備できていない、プローブのパス・ポートの誤り | Events の `Readiness probe failed`。`kubectl port-forward` で直接確認 |
| **Terminating のまま** | 削除が完了しない | ファイナライザー、**ノードが NotReady**（kubelet が応答しない）、終了処理の待ち（`terminationGracePeriodSeconds`） | `kubectl get pod -o yaml` の `metadata.finalizers`。ノードの状態。最終手段 `kubectl delete pod --force --grace-period=0`（**データの整合性に注意**） |
| **Completed** | 正常終了（Job の Pod など） | | 正常 |
| **Evicted**（Failed） | ノードの圧迫で追い出された | ノードの資源不足 | 前章 6 |
| **Unknown** | ノードと通信できず状態が不明 | ノード障害 | 前章 2 |

- **`CrashLoopBackOff` は「原因」ではなく「繰り返し落ちている」という状態**。原因は `logs --previous`・`Exit Code`・`describe` で調べる。再起動の待ち時間は指数的に伸び、コンテナーが十分長く動けば（例：10分）リセットされる。
- **終了コード**〔補足：一般的な慣習〕：`0` 正常、`1` などのアプリのエラー、**`137`＝SIGKILL（OOMKilled やプローブの強制終了）**、**`143`＝SIGTERM**。
- `restartPolicy`：**`Always`（既定。Deployment などはこれ）**・`OnFailure`・`Never`。**Job の Pod は `OnFailure`／`Never` のみ**。

### 1.2 よくある原因の例

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: web
spec:
  containers:
  - name: app
    image: nginx:1.27
    env:
    - name: DB_PASSWORD
      valueFrom:
        secretKeyRef:
          name: db-secret          # この Secret が無い／キーが違うと CreateContainerConfigError
          key: password
    resources:
      requests:
        memory: 64Mi
      limits:
        memory: 128Mi              # これを超えると OOMKilled
    livenessProbe:
      httpGet:
        path: /healthz             # 存在しないパスだと失敗し続け、再起動を繰り返す
        port: 80
      initialDelaySeconds: 5
    readinessProbe:
      httpGet:
        path: /
        port: 80
```

- **liveness の失敗はコンテナーの再起動**、**readiness の失敗は Service の宛先から外すだけ**（再起動しない）。起動が遅いアプリには startupProbe（03 章）。
- **イメージの `latest` やタグの無指定**は `imagePullPolicy: Always` になり、レジストリへの到達が必要。タグを指定すると `IfNotPresent`。

### 1.3 実行中の Pod の調べ方

```bash
kubectl exec -it web-1 -- sh                          # 中に入る（-c でコンテナーを指定）
kubectl exec web-1 -- cat /etc/config/app.conf        # 設定ファイルの中身
kubectl exec web-1 -- env | sort                      # 環境変数
kubectl port-forward pod/web-1 8080:80                # ローカルの 8080 から Pod の 80 へ（Service も可：svc/web 8080:80）
kubectl cp web-1:/var/log/app.log ./app.log           # ファイルを取り出す（tar が必要）
kubectl get pod web-1 -o yaml                         # 実際の spec と status（ノードで補完された値）
kubectl get pod web-1 -o jsonpath='{.status.containerStatuses[*].lastState}'
kubectl get pods -o custom-columns=NAME:.metadata.name,NODE:.spec.nodeName,STATUS:.status.phase
kubectl get pods --sort-by=.status.startTime
```

- シェルの無い軽量イメージ（distroless など）では、**エフェメラルコンテナー**を追加して調べる：

```bash
kubectl debug -it web-1 --image=busybox:1.37 --target=app      # 既存コンテナーのプロセス名前空間を共有して調べる
kubectl debug web-1 -it --image=busybox:1.37 --copy-to=web-debug --container=app -- sh   # Pod を複製して、コマンドを変えて起動
kubectl debug web-1 --copy-to=web-debug --set-image=app=nginx:1.27-debian   # 複製してイメージを差し替え
```

- 追加には `pods/ephemeralcontainers` サブリソースの **update** 権限が必要（`patch` だけでは足りない）。**エフェメラルコンテナーは後から削除できず、再起動もされない**〔補足：詳細は公式〕。
- 起動直後に落ちるコンテナーは、`--copy-to` でコマンドを `sleep` などに変えた複製を作ると中を調べられる。

---

## 2. ワークロードのレベル（Deployment・ReplicaSet・Job）

| 症状 | 原因 | 確認と対処 |
| --- | --- | --- |
| Deployment の `READY` が増えない | Pod の障害（上の表）／**ReplicaSet が Pod を作れない**（ResourceQuota の超過・LimitRange・SA が無い・アドミッションの拒否） | `kubectl describe rs <名前>` の Events（`FailedCreate`）。`kubectl get events` |
| ロールアウトが止まる | 新しい Pod が Ready にならない（イメージ・プローブ・資源）、`maxUnavailable` の制約 | `kubectl rollout status deploy/web`、`kubectl get rs`、`kubectl describe deploy web`（`Progressing`・`Available` の理由、**`ProgressDeadlineExceeded`**） |
| 更新後に動かなくなった | 新しい版に不具合 | **`kubectl rollout undo deploy/web`**（`--to-revision=N`）、`kubectl rollout history deploy/web` |
| 変更が反映されない | Pod テンプレート以外（replicas など）の変更ではロールアウトされない／ConfigMap を変えても Pod は自動で再起動しない | `kubectl rollout restart deploy/web` |
| Pod が作られない（クォータ） | **ResourceQuota の超過**、または Pod に requests/limits が無くて拒否される（クォータがある名前空間では必要） | `kubectl describe quota -n <ns>`、`kubectl describe rs` |
| 値が拒否される | **LimitRange** の最大・最小・既定値 | `kubectl describe limitrange -n <ns>` |
| Job が終わらない／失敗 | `backoffLimit`（既定 6）、`activeDeadlineSeconds`、Pod の失敗 | `kubectl describe job`、`kubectl logs job/<名前>`、`kubectl get pods -l job-name=<名前>` |
| CronJob が動かない | `schedule` の書式、`suspend: true`、`startingDeadlineSeconds`、時刻はコントローラー（既定 UTC） | `kubectl describe cronjob`、`kubectl get jobs` |
| StatefulSet が進まない | 前の Pod が Ready でない（順序付き）、PVC が未バインド、`volumeClaimTemplates` | `kubectl describe sts`、`kubectl get pvc` |
| DaemonSet が一部のノードにいない | taint に toleration が無い、nodeSelector、資源 | `kubectl describe ds`、ノードの taints |
| HPA が動かない | metrics-server が無い、Pod に **requests が無い**、`<unknown>` | `kubectl describe hpa`、前章 7 |

```bash
kubectl rollout status deploy/web --timeout=60s
kubectl rollout history deploy/web --revision=2
kubectl rollout undo deploy/web --to-revision=1
kubectl get rs -l app=web
kubectl set image deploy/web nginx=nginx:1.27   # イメージの修正（コンテナー名=イメージ）
kubectl describe deploy web | sed -n '/Conditions/,/Events/p'
```

- **複数の `kubectl get pods` で状態が変わる**ときは `-w`（watch）で追う。

---

## 3. 設定とアクセス権の障害

| 症状 | 原因 | 確認と対処 |
| --- | --- | --- |
| `Error from server (Forbidden): ... cannot list resource` | **RBAC の権限不足** | `kubectl auth can-i list pods --as=system:serviceaccount:<ns>:<sa> -n <ns>`、Role／RoleBinding の `subjects`・`namespace`（02 章） |
| Pod 内のアプリが API で 403 | ServiceAccount に権限が無い／`serviceAccountName` の誤り | `kubectl get pod -o jsonpath='{.spec.serviceAccountName}'`、RoleBinding |
| Pod 内からの API 呼び出しが 401 | トークンの失効・`automountServiceAccountToken: false` | トークンのマウントを確認 |
| ConfigMap を変えたのに反映されない | **環境変数**は Pod の再起動まで反映されない。**ボリュームのマウント**は遅れて（数十秒〜）反映されるが、**`subPath` のマウントは反映されない** | `kubectl rollout restart`、subPath を避ける |
| Secret／ConfigMap が見つからない | 名前空間の違い（Pod と同じ名前空間のみ）、綴り | `kubectl get cm,secret -n <ns>` |
| 想定の名前空間・クラスターで操作していない | `kubectl config current-context` と `-n` | `kubectl config view --minify`、`kubectl config set-context --current --namespace=<ns>` |

---

## 4. Service の疎通を調べる順序

**Service に届かないとき、外側から順に層を確認する**。公式の Service デバッグ手順に沿う。

```text
①Pod は動いているか → ②Service は存在し、selector は合うか → ③EndpointSlice に Pod の IP があるか
→ ④Pod の IP とポートに直接届くか → ⑤DNS で名前が引けるか → ⑥ClusterIP で届くか → ⑦kube-proxy / NetworkPolicy
```

```bash
# ①②③
kubectl get pods -l app=web -o wide                       # Pod が Running かつ READY か
kubectl get svc web -o yaml                               # selector・port・targetPort
kubectl get endpointslices -l kubernetes.io/service-name=web    # ENDPOINTS が <none> なら selector の不一致か Ready な Pod が無い
kubectl get pods --show-labels                            # Pod のラベルと Service の selector を見比べる
# ④ Pod に直接
kubectl run tmp --rm -it --restart=Never --image=busybox:1.37 -- wget -qO- -T 3 http://10.244.0.5:8080
# ⑤⑥ クラスター内から
kubectl run tmp --rm -it --restart=Never --image=busybox:1.37 -- nslookup web.default.svc.cluster.local
kubectl run tmp --rm -it --restart=Never --image=busybox:1.37 -- wget -qO- -T 3 http://web.default:80
```

| 症状 | 原因 | 対処 |
| --- | --- | --- |
| **`ENDPOINTS` が `<none>`** | Service の `selector` が Pod のラベルと不一致（綴り・`app` と `run` など）、Pod が **Ready でない**（readiness 失敗）、Pod が別の名前空間 | ラベルを合わせる。readiness を直す。**selector の無い Service は EndpointSlice を作らない** |
| 接続拒否（connection refused） | **`targetPort` がコンテナーの実際の待ち受けポートと違う**、アプリが `127.0.0.1` だけで待っている | `targetPort`、アプリのバインド先（`0.0.0.0`）を確認 |
| タイムアウト | **NetworkPolicy** が拒否、kube-proxy・CNI の障害、ノード間の通信 | 6、前章 4 |
| `Service` は動くが **外から**届かない | Service のタイプ（ClusterIP は外から不可）、NodePort の範囲（30000–32767）とファイアウォール、LoadBalancer の `EXTERNAL-IP` が `<pending>` | `kubectl get svc` の TYPE と PORT(S) |
| 名前が引けない（`nslookup` が失敗） | CoreDNS の障害、別の名前空間（`web` ではなく `web.<ns>`）、Pod の `dnsPolicy` | 05 章の DNS の手順。`kubectl -n kube-system get pods -l k8s-app=kube-dns`、ログ |
| **Pod 自身が Service 経由で自分に届かない** | ヘアピン（hairpin）の問題（kubelet の `hairpin-mode`・CNI） | 公式の「Pod fails to reach itself via the Service IP」の項 |
| Headless Service でクラスター IP が無い | 仕様（`clusterIP: None`）。DNS が Pod の IP を直接返す | 05 章 |

- **`port`・`targetPort`・`nodePort` の取り違えが多い**：`port`（Service のポート）→ `targetPort`（Pod のポート）。`targetPort` は名前（Pod の `containerPort` の `name`）でも指定できる。
- Service が **Pod にだけ届かず、Pod の IP には届く**なら kube-proxy（iptables／nftables のルール）を疑う。ClusterIP に届くのに特定の Pod だけ外れるなら readiness。

---

## 5. DNS の障害

```bash
kubectl apply -f https://k8s.io/examples/admin/dns/dnsutils.yaml     # 公式のデバッグ用 Pod
kubectl exec -it dnsutils -- nslookup kubernetes.default
kubectl exec -it dnsutils -- cat /etc/resolv.conf                   # nameserver がクラスターの DNS の ClusterIP か、search に <ns>.svc.cluster.local があるか、ndots:5
kubectl -n kube-system get pods -l k8s-app=kube-dns
kubectl -n kube-system logs -l k8s-app=kube-dns --tail=30
kubectl -n kube-system get svc kube-dns                              # ClusterIP（Pod の resolv.conf の nameserver と一致するはず）
kubectl -n kube-system get configmap coredns -o yaml                 # Corefile（forward の先など）
```

| 症状 | 原因 | 対処 |
| --- | --- | --- |
| クラスター内の名前（`svc.cluster.local`）が引けない | CoreDNS が停止、Service `kube-dns` に Endpoints が無い、NetworkPolicy が DNS（53）を塞ぐ | CoreDNS の Pod とログ。**egress の NetworkPolicy で 53/UDP・TCP を許可** |
| 外部の名前（`example.com`）が引けない | CoreDNS の `forward` の先（`/etc/resolv.conf` から継承）に届かない | Corefile の `forward . /etc/resolv.conf`、ノードの resolv.conf |
| CoreDNS が `CrashLoopBackOff` | Corefile の誤り、**ループ検出**（`loop` プラグイン。ノードの resolv.conf がローカルのリゾルバー 127.0.0.53 を指す） | CoreDNS のログに `Loop ... detected`。kubelet の `resolvConf` を実際の DNS を指すファイルに変える〔補足〕 |
| 名前解決が遅い・不安定 | `ndots:5` による多数の検索、DNS の負荷 | FQDN の末尾に `.` を付ける、`dnsConfig` の `options` |

---

## 6. NetworkPolicy による遮断

通信が通らないとき、**NetworkPolicy を疑う順序**：

1. `kubectl get networkpolicy -A`（対象の名前空間にあるか）
2. `kubectl describe networkpolicy <名前>`：`PodSelector` が対象の Pod に当たるか、`Allowing ingress traffic` の内容。
3. 送り側の egress と、受け側の ingress の**両方**が許可しているか（どちらかの側に隔離のポリシーがあるとき）。
4. **名前空間のラベル**で選んでいるなら、`kubectl get ns --show-labels`（`kubernetes.io/metadata.name` は自動で付く）。
5. DNS（53）を egress で許可しているか。

```bash
kubectl get pods -n prod --show-labels
kubectl exec -n prod client -- wget -qO- -T 3 http://db:5432     # タイムアウトなら遮断の疑い
kubectl delete networkpolicy default-deny-all -n prod              # 切り分けのため一時的に外して試す（元に戻す前提）
```

- 拒否は**接続拒否ではなくタイムアウト**として現れることが多い。`connection refused` なら、ポリシーではなく宛先のアプリ・ポートを疑う。
- **CNI が NetworkPolicy に対応していない**と、ポリシーは作成できても効かない（逆に「効いていない」ときの原因）。06 章。

---

## 7. Ingress・Gateway の障害

| 症状 | 見る場所 |
| --- | --- |
| Ingress の `ADDRESS` が空 | Ingress コントローラーの有無、`ingressClassName` |
| 404（コントローラーの既定ページ） | `host`・`path`・`pathType`、リクエストの `Host` ヘッダー（`curl -H "Host: shop.example.com" http://<IP>/`） |
| 502／503 | バックエンドの Service の EndpointSlice、ポート |
| Gateway が `Programmed` にならない／HTTPRoute が `Accepted` でない | GatewayClass とコントローラー、`parentRefs`、`allowedRoutes`、`ResolvedRefs`（ReferenceGrant）。`kubectl describe gateway`／`httproute` |

詳細は 06 章。

---

## 8. 症状 → 見る場所 → 原因 → 対処（アプリ側の早見表）

| 症状 | 見る場所 | 原因 | 対処 |
| --- | --- | --- | --- |
| Pod が `Pending` | `describe pod` の Events | 資源・taint・nodeSelector・PVC | 要求を下げる／toleration を足す／PVC を直す |
| `ImagePullBackOff` | `describe pod` の Events | イメージ名・タグ・認証 | `kubectl set image`、`imagePullSecrets` |
| `CrashLoopBackOff` | `kubectl logs --previous`、`Exit Code` | アプリのエラー・設定・liveness・OOM | 設定の修正、limit の見直し、プローブの修正 |
| `CreateContainerConfigError` | Events | ConfigMap・Secret・キーが無い | 作る／名前を直す |
| `READY 0/1` で Running | Events の `Readiness probe failed` | readiness の誤り | プローブのパス・ポートを直す |
| Service に届かない（`ENDPOINTS <none>`） | `get endpointslices`、ラベル | selector の不一致・Pod が Ready でない | selector とラベルを合わせる |
| Service に届かない（タイムアウト） | NetworkPolicy・kube-proxy・CNI | 遮断・転送の不具合 | ポリシーを直す |
| 名前が引けない | `nslookup`、CoreDNS | DNS の障害・egress が 53 を塞ぐ | CoreDNS を直す、egress を許可 |
| `Forbidden` | `kubectl auth can-i --as` | RBAC | Role／RoleBinding を直す |
| ロールアウトが終わらない | `rollout status`、`describe deploy`、`get rs` | 新しい Pod が Ready にならない | 原因を直す、`rollout undo` |
| 反映されない | `kubectl get -o yaml` | 環境変数は再起動まで／subPath／別の名前空間 | `rollout restart` |

---

## 9. 試験で時間を守るための型

1. **まず `kubectl get`、次に `describe`、最後に `logs`**。Events を最初に読む。
2. 原因の特定に時間をかけすぎない。**`kubectl get pod -o yaml` の spec と問題の記述を見比べる**。
3. 修正は **`kubectl edit`**（または `kubectl set image`・`kubectl patch`）で。**Pod の多くのフィールドは変更できない**（不変）ので、`kubectl get pod web -o yaml > pod.yaml` →編集→ `kubectl replace --force -f pod.yaml`（削除して作り直す）。Deployment は Pod テンプレートを編集すれば再作成される。
4. 直したら**必ず確認**：`kubectl get pods`、`kubectl rollout status`、`kubectl get endpointslices`、`curl`／`wget`。
5. ノードのコマンドが必要な問題は、指定のホストへ `ssh` して（試験の指示に従う）、作業後に**元のホストに戻る**。

---

## 10. まとめ：よく混同する点

| 比べるもの | 違い |
| --- | --- |
| `Pending` と `ContainerCreating` | スケジュール前／ノードに割り当て済みで作成中 |
| liveness と readiness | 失敗でコンテナーを再起動／失敗で Service から外すだけ |
| `CrashLoopBackOff` と `OOMKilled` | 落ちて待っている状態／メモリ超過で強制終了された理由（結果として前者になる） |
| `logs` と `logs --previous` | 現在のコンテナー／前のインスタンス（クラッシュ直前） |
| `port`・`targetPort`・`nodePort` | Service のポート／Pod のポート／ノードのポート |
| `ENDPOINTS <none>` の原因 | selector の不一致・Pod が Ready でない |
| タイムアウトと接続拒否 | 通信が捨てられた（NetworkPolicy など）／宛先で拒否（ポートやアプリ） |
| `rollout undo` と `rollout restart` | 前の版に戻す／同じ版で Pod を作り直す |
| `kubectl exec` と `kubectl debug` | 既存のコンテナーの中／エフェメラルコンテナーやコピーで調べる |
| `top`（使用量）と `describe node`（requests の合計） | 実使用量／予約量 |

---

## 11. 事実 → URL（v1.37）

| 事実 | URL |
| --- | --- |
| Pod のデバッグ（`Pending`・`Waiting`・`Terminating`・クラッシュ） | https://kubernetes.io/docs/tasks/debug/debug-application/debug-pods/ |
| 実行中の Pod のデバッグ（`kubectl exec`・エフェメラルコンテナー・`kubectl debug --copy-to`・`pods/ephemeralcontainers` は update 権限） | https://kubernetes.io/docs/tasks/debug/debug-application/debug-running-pod/ |
| Service のデバッグ（EndpointSlice・DNS・ClusterIP・kube-proxy・ヘアピン） | https://kubernetes.io/docs/tasks/debug/debug-application/debug-service/ |
| DNS の名前解決のデバッグ（dnsutils・resolv.conf・CoreDNS のログ） | https://kubernetes.io/docs/tasks/administer-cluster/dns-debugging-resolution/ |
| Pod のライフサイクル・`CrashLoopBackOff`・`restartPolicy` の既定 `Always` | https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/ |
| 資源の limit とメモリの OOM kill・`FailedScheduling`（`insufficient cpu`） | https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/ |
| init コンテナーのデバッグ | https://kubernetes.io/docs/tasks/debug/debug-application/debug-init-containers/ |
| 終了メッセージ（`terminationMessagePath`・`terminationMessagePolicy`） | https://kubernetes.io/docs/tasks/debug/debug-application/determine-reason-pod-failure/ |
| `kubectl` の `logs`・`debug`・`port-forward`・`rollout`・`events` のオプション | 手元の kubectl v1.37.4 の `--help` で確認 |
| NetworkPolicy・Ingress・Gateway | 06 章の事実の一覧 |

〔補足〕を付けた点（終了コードの慣習、CoreDNS のループ検出の対処、エフェメラルコンテナーの制約の詳細）はカードにしない。**カードにしてよい**のは、状態の名前と意味、コマンドとオプション、「`ENDPOINTS` が `<none>` なら selector」のような、上の公式ページにある切り分けの手順。
