---
title: スケジューリングとリソース管理（requests/limits・アフィニティ・taint・優先度・静的 Pod）
order: 4
field: ワークロードとスケジューリング
desc: requests と limits と QoS・LimitRange と ResourceQuota・nodeSelector とノードアフィニティ・Pod 間アフィニティ・taint と toleration・トポロジー分散・PriorityClass と preemption・静的 Pod・複数スケジューラー・Pod Security Admission
---

# スケジューリングとリソース管理（requests/limits・アフィニティ・taint・優先度・静的 Pod）

「ワークロードとスケジューリング（15%）」の後半。公式カリキュラムの項目は「Pod のアドミッションとスケジューリング（制限・ノードアフィニティなど）を設定する」。対象は Kubernetes v1.37。

| カリキュラムの項目（原文の言い換え） | 節 |
| --- | --- |
| Pod のアドミッション（requests/limits・LimitRange・ResourceQuota・Pod Security） | 2・3・4・10 |
| Pod のスケジューリング（nodeSelector・アフィニティ・taint・分散・優先度） | 1・5・6・7・8・9 |

---

## 1. スケジューラーは何をするか

`kube-scheduler` は、**ノードがまだ決まっていない Pod**（`spec.nodeName` が空）を見つけ、次の2段階でノードを選び、`spec.nodeName` を書き込む（バインド）。

1. **フィルタリング**：条件を満たさないノードを落とす（リソース不足・nodeSelector／アフィニティ違反・taint を許容していない・ボリュームの制約など）。
2. **スコアリング**：残ったノードに点数を付け、最高点のノードを選ぶ。

- **配置の判断は `requests` で行う**（実際の使用量や `limits` ではない）。
- 条件を満たすノードが1つも無いと Pod は `Pending` のまま。`kubectl describe pod` の Events に `FailedScheduling` と理由（`0/3 nodes are available: 1 Insufficient cpu, 2 node(s) had untolerated taint ...`）が出る。
- 配置を決める手段（弱い順に整理）：①何も指定しない ②`nodeSelector` ③ノードアフィニティ／Pod 間アフィニティ ④taint と toleration ⑤トポロジー分散 ⑥`nodeName`（スケジューラーを経由しない直接指定）。
- 配置は**スケジュール時に一度決まるだけ**。ノードのラベルが後で変わっても、実行中の Pod は動かない（`IgnoredDuringExecution`）。

---

## 2. requests と limits

| 項目 | 意味 | 効く場所 |
| --- | --- | --- |
| `requests` | **最低限確保したい量**。スケジューラーが配置の計算に使う | スケジューリング、CPU の取り分（cgroup の重み）、QoS |
| `limits` | **上限** | 実行時（kubelet・ランタイム）。**CPU はスロットリング、メモリは超えると OOM キル** |

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: res-demo
spec:
  containers:
  - name: app
    image: nginx:1.27
    resources:
      requests:
        cpu: 250m          # 0.25 コア。1 = 1 コア（1000m）
        memory: 128Mi      # Mi/Gi は 2 のべき乗、M/G は 10 のべき乗
        ephemeral-storage: 1Gi
      limits:
        cpu: "1"
        memory: 256Mi
```

- **CPU の limit を超えると、止められずに速度が抑えられる（スロットリング）**。**メモリの limit を超えるとカーネルが OOM キル**し、コンテナーは `OOMKilled`（終了コード 137）で再起動される。
- `limits` だけを書くと、`requests` は `limits` と同じ値になる（requests を省略したとき）。
- **requests がノードの空きより大きい Pod は、どのノードにも置けず Pending**。`limits` はノードの空きを超えていてもよい（オーバーコミット）。
- `kubectl describe node <ノード>` の **Allocatable**（配置に使える量）と **Allocated resources**（すでに配置された requests と limits の合計）で空きを計算する。Allocatable は容量から、システム・kubelet 用の予約とエビクションの閾値を引いた値。
- `kubectl top node` / `kubectl top pod` は**実使用量**（metrics-server が必要）。requests の合計とは別物。
- 変更：`kubectl set resources deployment/web -c web --requests=cpu=200m --limits=memory=256Mi`。Pod 単体の変更は、v1.35 で安定版になった**インプレース・リサイズ**で CPU／メモリなら再作成不要（前章）。v1.34 からベータで既定有効の **Pod レベルの resources**（`spec.resources`）もあり、Pod 全体の合計を指定できる。

### 2.1 QoS クラス

requests と limits の組み合わせで Pod の QoS クラスが自動で決まり、**ノードが資源不足になったときのエビクションの順**と、OOM のときの優先度に効く。

| QoS クラス | 条件 | 追い出される順 |
| --- | --- | --- |
| **Guaranteed** | すべてのコンテナーに CPU とメモリの requests と limits があり、**それぞれ requests = limits** | 最後 |
| **Burstable** | Guaranteed ではなく、少なくとも1つのコンテナーに CPU かメモリの request か limit がある | 中 |
| **BestEffort** | どのコンテナーにも requests も limits も無い | 最初 |

確認：`kubectl get pod <pod> -o jsonpath='{.status.qosClass}'`。

> **引っかけ**：Guaranteed には **CPU とメモリの両方**で request = limit が要る。メモリだけそろえても Burstable。

---

## 3. LimitRange と ResourceQuota（名前空間の制限）

| オブジェクト | 範囲 | 何を決めるか |
| --- | --- | --- |
| **LimitRange** | 名前空間内の**個々のコンテナー／Pod／PVC** | requests/limits の**既定値**と**最小・最大**、limit/request の最大比 |
| **ResourceQuota** | 名前空間の**合計** | CPU・メモリ・ストレージの合計と、オブジェクトの個数（`pods`・`services`・`persistentvolumeclaims` など） |

```yaml
apiVersion: v1
kind: LimitRange
metadata:
  name: cpu-mem-limits
  namespace: dev
spec:
  limits:
  - type: Container
    default:                 # limits の既定値
      cpu: 500m
      memory: 256Mi
    defaultRequest:          # requests の既定値
      cpu: 100m
      memory: 128Mi
    max:
      cpu: "2"
      memory: 1Gi
    min:
      cpu: 50m
      memory: 32Mi
---
apiVersion: v1
kind: ResourceQuota
metadata:
  name: team-quota
  namespace: dev
spec:
  hard:
    requests.cpu: "4"
    requests.memory: 8Gi
    limits.cpu: "8"
    limits.memory: 16Gi
    pods: "20"
    persistentvolumeclaims: "5"
```

```bash
kubectl create quota team-quota --hard=cpu=2,memory=2Gi,pods=10 -n dev    # 雛形は --dry-run=client -o yaml
kubectl describe quota -n dev          # Used / Hard が見える
kubectl describe limitrange -n dev
```

- LimitRange は**Pod の作成時（アドミッション）に値を補い、範囲を検査**する。範囲を超えると `403 Forbidden` で作成が拒否される。**すでにある Pod には効かない**。
- ResourceQuota は、超える作成を `403 Forbidden` で拒否する。**CPU やメモリの quota があると、Pod は requests／limits を指定していなければ拒否される**（LimitRange の既定値を入れておくとそれを補える）。
- どちらも**名前空間のオブジェクト**。ResourceQuota は Pod の個数の上限を決められるが、**実行中の Pod を消さない**（作成だけを止める）。

> **引っかけ**：LimitRange は「1つのコンテナーの範囲と既定値」、ResourceQuota は「名前空間の合計」。

---

## 4. 手動のスケジューリング：`nodeName`

`spec.nodeName` を直接書くと、**スケジューラーを経由せず**そのノードに置かれる（kubelet が直接受け取る）。taint や requests の検査も通らない。スケジューラーが止まっているときの Pod の作成や、急ぎのときの手段。

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: pinned
spec:
  nodeName: worker-1
  containers:
  - name: app
    image: nginx:1.27
```

- すでに作られた Pod の `nodeName` は変更できない。変えるには Pod を作り直す（バインド操作は `pods/binding` サブリソースで行われる）。
- `nodeName` で指定したノードが存在しない・動いていないと Pod は動かない。

---

## 5. nodeSelector とノードアフィニティ

### 5.1 ノードのラベル

```bash
kubectl get nodes --show-labels
kubectl label node worker-1 disktype=ssd              # 付ける
kubectl label node worker-1 disktype-                 # 外す（末尾の -）
kubectl label node worker-1 disktype=nvme --overwrite # 上書き
```

自動で付くラベル：`kubernetes.io/hostname`・`kubernetes.io/os`・`kubernetes.io/arch`・`topology.kubernetes.io/zone`・`topology.kubernetes.io/region`・`node.kubernetes.io/instance-type`（クラウド）。コントロールプレーンには `node-role.kubernetes.io/control-plane`。

### 5.2 nodeSelector（最も単純）

```yaml
spec:
  nodeSelector:
    disktype: ssd          # 全部のラベルが一致するノードだけ（AND）
```

### 5.3 ノードアフィニティ

`nodeSelector` を表現力で上回る。**必須**と**好み**の2種類。

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: affinity-demo
spec:
  affinity:
    nodeAffinity:
      requiredDuringSchedulingIgnoredDuringExecution:      # 必須（満たさなければ Pending）
        nodeSelectorTerms:
        - matchExpressions:                                # 同じ term の式は AND
          - key: topology.kubernetes.io/zone
            operator: In
            values: ["zone-a", "zone-b"]
          - key: disktype
            operator: Exists
      preferredDuringSchedulingIgnoredDuringExecution:     # 好み（点数を足す）
      - weight: 80                                         # 1〜100
        preference:
          matchExpressions:
          - key: disktype
            operator: In
            values: ["ssd"]
  containers:
  - name: app
    image: nginx:1.27
```

- 演算子：`In`・`NotIn`・`Exists`・`DoesNotExist`・`Gt`・`Lt`（`Gt`/`Lt` は整数の値）。`NotIn`・`DoesNotExist` で「避ける」（ノードアンチアフィニティの代わり）を表す。
- **`nodeSelectorTerms` が複数あれば OR、1つの term の `matchExpressions` の中は AND**。
- `required...` と `nodeSelector` を両方書くと**両方を満たす**必要がある。
- 名前の後ろの `IgnoredDuringExecution` は、**配置後にラベルが変わっても Pod を追い出さない**という意味。

---

## 6. Pod 間アフィニティとアンチアフィニティ

「**他の Pod がいる（いない）場所**」に合わせて置く。範囲は **`topologyKey`**（ノードのラベル）で決まる。

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: cache
spec:
  replicas: 3
  selector:
    matchLabels:
      app: cache
  template:
    metadata:
      labels:
        app: cache
    spec:
      affinity:
        podAntiAffinity:
          requiredDuringSchedulingIgnoredDuringExecution:   # 同じ app=cache の Pod を同じノードに置かない
          - labelSelector:
              matchLabels:
                app: cache
            topologyKey: kubernetes.io/hostname
        podAffinity:
          preferredDuringSchedulingIgnoredDuringExecution:  # app=web が居るゾーンに寄せる
          - weight: 50
            podAffinityTerm:
              labelSelector:
                matchLabels:
                  app: web
              topologyKey: topology.kubernetes.io/zone
      containers:
      - name: cache
        image: redis:7
```

- `topologyKey: kubernetes.io/hostname` なら「ノード単位」、`topology.kubernetes.io/zone` なら「ゾーン単位」。**全ノードにそのラベルが必要**（無いと意図しない結果になる）。空の `topologyKey` は不可。
- `labelSelector` で対象の Pod を選ぶ。既定では**同じ名前空間**の Pod が対象。`namespaces` か `namespaceSelector` で広げる（空の `namespaceSelector: {}` は全名前空間）。
- **replicas がノード数を超える Deployment に必須の `podAntiAffinity` を書くと、超えた分は Pending になる**。

---

## 7. taint と toleration

**ノード側が「拒否」を宣言し（taint）、Pod 側が「許容」を宣言する（toleration）**。nodeSelector／アフィニティが「Pod がノードを選ぶ」のに対し、taint は「**ノードが Pod を選ぶ**」。

```bash
kubectl taint nodes worker-1 dedicated=gpu:NoSchedule        # 付ける（key=value:effect）
kubectl taint nodes worker-1 dedicated:NoSchedule-           # 外す（末尾の -）
kubectl taint nodes worker-1 dedicated-                      # 同じキーを全部外す
kubectl describe node worker-1 | grep -i taint
```

| effect | 意味 |
| --- | --- |
| `NoSchedule` | tolerate しない Pod を**新しく置かない**（既存の Pod は残る） |
| `PreferNoSchedule` | なるべく置かない（ソフト） |
| `NoExecute` | 置かない**うえに、既存の tolerate しない Pod も追い出す** |

```yaml
spec:
  tolerations:
  - key: dedicated
    operator: Equal             # key と value が一致
    value: gpu
    effect: NoSchedule
  - key: node.kubernetes.io/unreachable
    operator: Exists            # key だけ（value は何でも）。key も省略すると全 taint
    effect: NoExecute
    tolerationSeconds: 120      # NoExecute に限り、この秒数だけ居続けてよい
```

- **toleration は「その taint のあるノードに置いてよい」という許可であって、「そこに置け」ではない**。特定のノードに専用で置きたいなら、**taint と toleration（排他）＋ ノードアフィニティ／nodeSelector（誘導）**を組み合わせる。
- 自動で付く taint：`node.kubernetes.io/not-ready`・`unreachable`・`memory-pressure`・`disk-pressure`・`pid-pressure`・`network-unavailable`・`unschedulable`。ノードが `NotReady` になると、`not-ready:NoExecute` が付き、既定では Pod が **300 秒**（`tolerationSeconds`）後に追い出される（API サーバーの admission が各 Pod に自動で付ける toleration）。
- コントロールプレーンノードの `node-role.kubernetes.io/control-plane:NoSchedule` は、DaemonSet（kube-proxy など）が toleration で通り抜けている。
- `Gt`/`Lt` の toleration 演算子は v1.37 ではアルファ（既定で無効）なので、`Equal` と `Exists` だけを使う。

### 取り違えやすい比較：taint と affinity

| 観点 | taint / toleration | nodeSelector / ノードアフィニティ |
| --- | --- | --- |
| 誰が決めるか | **ノード**が拒否し、Pod が許可を持つ | **Pod** が行き先を選ぶ |
| 何もしなかった Pod | taint のあるノードに**置かれない** | どのノードにも置かれうる |
| 追い出し | `NoExecute` で既存 Pod も追い出せる | 配置後は追い出さない（`IgnoredDuringExecution`） |
| 用途 | ノードの専用化・保守・障害時の自動退避 | Pod を特定の種類のノードへ誘導 |
| 「Pod がそのノードに置かれる」ことの保証 | **しない**（許可するだけ） | `required` なら、条件に合うノードにだけ置く |

---

## 8. トポロジー分散制約（ゾーンやノードに均等に）

アンチアフィニティより柔軟に、**ドメイン（ノード・ゾーンなど）間の Pod 数の偏りを制限**する。

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: web
spec:
  replicas: 6
  selector:
    matchLabels:
      app: web
  template:
    metadata:
      labels:
        app: web
    spec:
      topologySpreadConstraints:
      - maxSkew: 1                              # ドメイン間の Pod 数の差の上限
        topologyKey: topology.kubernetes.io/zone
        whenUnsatisfiable: DoNotSchedule        # または ScheduleAnyway（努力目標）
        labelSelector:
          matchLabels:
            app: web
      containers:
      - name: web
        image: nginx:1.27
```

- `maxSkew`：最も多いドメインと最も少ないドメインの Pod 数の差の許容値（1 以上）。
- **`whenUnsatisfiable` は必須項目**（`maxSkew`・`topologyKey` と並ぶ3つの必須。API 定義の `required`）。`DoNotSchedule` は満たせないと Pending、`ScheduleAnyway` は偏りが少ない方を優先して置く。
- `labelSelector` は Pod 自身のラベルに合わせる。複数の制約は **AND**。

---

## 9. 優先度と preemption、静的 Pod、複数のスケジューラー

### 9.1 PriorityClass と preemption

```yaml
apiVersion: scheduling.k8s.io/v1
kind: PriorityClass
metadata:
  name: high-priority
value: 1000000
globalDefault: false
description: 重要なワークロード用
preemptionPolicy: PreemptLowerPriority
```

```bash
kubectl create priorityclass high-priority --value=1000000 --description="重要なワークロード用"
kubectl get priorityclass
```

Pod は `spec.priorityClassName: high-priority` で使う。

- 値は 32 ビット整数で、**ユーザー定義は 10 億（1,000,000,000）以下**。大きいほど優先。組み込みの `system-cluster-critical`（2000000000）と `system-node-critical`（2000001000）はそれより大きい。
- **`globalDefault: true` にできるのはクラスターで1つだけ**。指定が無い Pod の優先度は 0。
- **preemption（横取り）**：高優先度の Pod が置けないとき、スケジューラーが**低優先度の Pod を追い出して**場所を作る。`preemptionPolicy: Never` なら、待ち行列で先に並ぶだけで他の Pod は追い出さない。
- 優先度とは別に、ノードの資源不足時のエビクションは主に QoS クラスと使用量で決まる（2.1 節）。

### 9.2 静的 Pod（Static Pod）

**kubelet が API サーバーを介さず、ノードのディレクトリのマニフェストから直接起動する Pod**。コントロールプレーンのコンポーネントを kubeadm が動かす仕組み。

- ディレクトリは kubelet の設定ファイル `/var/lib/kubelet/config.yaml` の **`staticPodPath`**（kubeadm の既定は `/etc/kubernetes/manifests`）。`staticPodURL` で URL からも取れる。
- 置いた・消した・直したが**自動で反映**される。kubelet が API サーバーに**ミラー Pod**（読み取り専用の写し）を作り、名前は **`<Pod名>-<ノード名>`**（例 `static-web-my-node1`）。
- **`kubectl delete pod` ではミラー Pod が消えるだけで、また作られる**。消すにはマニフェストのファイルを消す。
- Deployment などのコントローラーでは管理されず、ConfigMap・Secret・ServiceAccount を参照できない（API オブジェクトに依存する機能は使えない〔補足〕）。

```bash
# 実技の型：「ノード worker-1 に静的 Pod を作れ」
ssh worker-1
sudo grep staticPodPath /var/lib/kubelet/config.yaml            # ディレクトリを確認
sudo mkdir -p /etc/kubernetes/manifests
sudo tee /etc/kubernetes/manifests/static-web.yaml <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: static-web
spec:
  containers:
  - name: web
    image: nginx:1.27
    ports:
    - containerPort: 80
EOF
exit
kubectl get pod -A | grep static-web        # static-web-worker-1 が現れる
```

> **引っかけ**：静的 Pod はスケジューラーを使わない。`kubectl get pod -n kube-system` の `etcd-<ノード名>`・`kube-apiserver-<ノード名>`・`kube-scheduler-<ノード名>`・`kube-controller-manager-<ノード名>` は静的 Pod のミラー。

### 9.3 複数のスケジューラー

追加のスケジューラーは、**別名の `KubeSchedulerProfile`**（`schedulerName`）をもつ kube-scheduler を、別の Deployment や静的 Pod として動かす。使う Pod は `spec.schedulerName: my-scheduler` を書く。

- 既定のスケジューラー名は **`default-scheduler`**。`schedulerName` を省略した Pod はこれが扱う。
- 追加のスケジューラーを同じ名前で複数動かす場合は**リーダー選出**（`leaderElection.leaderElect: true`、`resourceName`／`resourceNamespace` を別にする）で1つだけが働く。
- 指定したスケジューラーが存在しないと、Pod は `Pending` のまま（`describe` の Events に何も出ない：どのスケジューラーも拾わない）。

---

## 10. Pod のアドミッション：Pod Security Admission（PSA）

名前空間のラベルで、Pod が満たすべき**Pod Security Standards**（3つのレベル）を強制する組み込みのアドミッションコントローラー。

| レベル | 内容 |
| --- | --- |
| `privileged` | 制限なし |
| `baseline` | 既知の特権昇格を防ぐ最小限の制限（hostNetwork・特権コンテナーなどを禁止） |
| `restricted` | 現在のハードニングのベストプラクティス（非 root・特権昇格禁止・capabilities の削除・seccomp など） |

| モード | 違反したとき |
| --- | --- |
| `enforce` | Pod を**拒否** |
| `audit` | 監査ログに注釈を付けるが許可 |
| `warn` | ユーザーに警告を出すが許可 |

```bash
kubectl label namespace dev pod-security.kubernetes.io/enforce=baseline pod-security.kubernetes.io/warn=restricted
kubectl label namespace dev pod-security.kubernetes.io/enforce-
```

- ラベルは `pod-security.kubernetes.io/<モード>: <レベル>`（版を固定するなら `…/<モード>-version: v1.37`）。
- `enforce` は **Pod** に対して効く。Deployment などの上位のオブジェクトの作成は通るが、Pod を作るときに拒否される（`kubectl get events`・`describe rs` で見る）。`audit` と `warn` は上位のオブジェクトにも適用される。
- PodSecurityPolicy は **v1.25 で削除済み**。

---

## 11. 実技のチェックリスト

| やりたいこと | 型 |
| --- | --- |
| Pod が Pending | `kubectl describe pod` の `FailedScheduling` の理由 → requests・taint・ラベル・PVC・アンチアフィニティのどれか |
| 特定のノードに置く | `kubectl label node` ＋ `nodeSelector`／ノードアフィニティ。急ぎなら `nodeName` |
| ノードを専用にする | `kubectl taint` ＋ Pod に toleration ＋ ノードのラベルで誘導 |
| ノードを空にする | `kubectl cordon` → `kubectl drain --ignore-daemonsets` |
| 重要な Pod を優先 | PriorityClass と `priorityClassName` |
| 名前空間の使用量を制限 | ResourceQuota（合計）と LimitRange（既定値と範囲） |
| 全ノードに1つずつ | DaemonSet（コントロールプレーンにも置くなら toleration） |
| ノードにマニフェストを置いて起動 | 静的 Pod（`staticPodPath`） |

---

## 12. まとめ：よく混同する点

| 比べるもの | 違い |
| --- | --- |
| requests と limits | 最低限の確保（配置の基準）と上限（超えると CPU は抑制、メモリは OOM キル） |
| LimitRange と ResourceQuota | 1つのコンテナーの範囲と既定値／名前空間の合計 |
| nodeSelector とノードアフィニティ | 等値のみ・AND のみ／演算子・必須と好み・OR の term |
| ノードアフィニティと Pod 間アフィニティ | ノードのラベルで選ぶ／他の Pod のいる場所で選ぶ（`topologyKey`） |
| `NoSchedule` と `NoExecute` | 新規を置かない／既存も追い出す |
| `required...` と `preferred...` | 満たさなければ Pending／点数が上がるだけ |
| 静的 Pod と DaemonSet | kubelet が直接（API サーバー不要・ミラー Pod）／API サーバー経由でスケジュール |
| `nodeName` とスケジューラー経由 | スケジューラーを飛ばして直接／フィルタ・スコアを通す |
| QoS クラスと PriorityClass | 資源不足時のエビクション順（自動）／スケジューリングの優先と preemption（宣言） |

---

## 13. 事実 → URL（v1.37）

| 事実 | URL |
| --- | --- |
| requests と limits（CPU はスロットリング、メモリは OOM キル）、`Allocatable` | https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/ |
| QoS クラスの条件（Guaranteed／Burstable／BestEffort）、Pod レベルの resources | https://kubernetes.io/docs/concepts/workloads/pods/pod-qos/ |
| Pod レベルの resources は v1.34 からベータ（既定有効） | https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/ |
| LimitRange | https://kubernetes.io/docs/concepts/policy/limit-range/ |
| ResourceQuota（超過は 403・CPU／メモリの quota があると requests／limits の指定が要る） | https://kubernetes.io/docs/concepts/policy/resource-quotas/ |
| nodeSelector・ノードアフィニティ（演算子・weight 1〜100）・Pod 間アフィニティ（`topologyKey`・`namespaceSelector`）・`nodeName` | https://kubernetes.io/docs/concepts/scheduling-eviction/assign-pod-node/ |
| taint と toleration（effect・`tolerationSeconds`・自動で付く taint・300 秒の既定）、`Gt`/`Lt` はアルファ | https://kubernetes.io/docs/concepts/scheduling-eviction/taint-and-toleration/ |
| トポロジー分散制約（`maxSkew`・`whenUnsatisfiable`。3項目は必須） | https://kubernetes.io/docs/concepts/scheduling-eviction/topology-spread-constraints/ 、必須の項目は v1.37.4 の OpenAPI（`core.v1.TopologySpreadConstraint` の `required`） |
| PriorityClass と preemption（上限 10 億、組み込みの値、`globalDefault`、`preemptionPolicy`） | https://kubernetes.io/docs/concepts/scheduling-eviction/pod-priority-preemption/ |
| 静的 Pod（`staticPodPath`・`staticPodURL`・ミラー Pod の名前） | https://kubernetes.io/docs/tasks/configure-pod-container/static-pod/ |
| 複数のスケジューラー（`schedulerName`・リーダー選出） | https://kubernetes.io/docs/tasks/extend-kubernetes/configure-multiple-schedulers/ |
| kube-scheduler（フィルタとスコア） | https://kubernetes.io/docs/concepts/scheduling-eviction/kube-scheduler/ |
| Pod Security Admission（モードとラベル） | https://kubernetes.io/docs/concepts/security/pod-security-admission/ |
| `kubectl create quota`・`priorityclass`・`taint` の出力と書式 | 手元で kubectl v1.37.4 を実行して確認 |

〔補足〕を付けた点（静的 Pod が参照できないオブジェクトの範囲）はカードにしない。
