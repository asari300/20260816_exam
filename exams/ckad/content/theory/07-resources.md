---
title: リソース要求と制限（requests・limits・QoS・LimitRange・ResourceQuota）
order: 7
field: アプリケーションの環境・構成・セキュリティ
desc: CPU とメモリの単位・requests と limits の効き方・QoS クラス・kubectl set resources・LimitRange の既定値と範囲・ResourceQuota の合計と個数・拒否されたときの読み方
---

# リソース要求と制限（requests・limits・QoS・LimitRange・ResourceQuota）

「アプリケーションの環境・構成・セキュリティ」は公式カリキュラムで **25%**。8 項目あり、本章・8 章・9 章・10 章に分けて扱う。本章は次の 2 項目。対象は Kubernetes v1.37。

| カリキュラムの項目（原文の言い換え） | 章・節 |
| --- | --- |
| requests・limits・quota を理解する | 本章 1〜5 |
| リソース要求を定義する | 本章 2・3 |
| ConfigMap を理解する／Secret を作って使う | 08-config |
| 認証・認可・アドミッション制御を理解する／ServiceAccount を理解する／リソースを拡張する機能（CRD・オペレーター）を見つけて使う | 09-access-extend |
| アプリケーションのセキュリティ（SecurityContext・Capabilities など）を理解する | 10-security-context |

---

## 1. requests と limits

| 項目 | 意味 | 効く場所 |
| --- | --- | --- |
| `requests` | **最低限確保したい量**。スケジューラーが配置の計算に使う | スケジューリング・CPU の取り分・QoS・**HPA の使用率の分母** |
| `limits` | **上限** | 実行時。**CPU は超えるとスロットリング（速度を抑える）、メモリは超えると OOM キル** |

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
        cpu: 250m              # 0.25 コア（1 = 1 コア = 1000m）
        memory: 128Mi
        ephemeral-storage: 1Gi
      limits:
        cpu: "1"
        memory: 256Mi
        ephemeral-storage: 2Gi
```

### 単位

| 資源 | 書き方 | 注意 |
| --- | --- | --- |
| CPU | `1`・`0.5`・`500m`（ミリコア） | 最小は `1m`（0.001）。それより細かくはできない |
| メモリ | `128Mi`（2 のべき乗）・`128M`（10 のべき乗）・`1Gi` | **大文字・小文字に注意**。`m` は「ミリ」なので、**`400m` のメモリは 0.4 バイト**。`400Mi` のつもりで書いて間違える |
| 一時ストレージ | `1Gi` | コンテナーの書き込み層・ログ・`emptyDir` が対象 |

### 動き方

- **CPU の limit を超えても止められず、速度が抑えられる（スロットリング）**。**メモリの limit を超えるとカーネルが強制終了**し、`OOMKilled` になる（終了コード 137）。コンテナーは `restartPolicy` に従って再起動され、繰り返せば `CrashLoopBackOff`。
- **requests の合計がノードの空き（Allocatable）を超える Pod は、どのノードにも置けず `Pending`**（Events に `Insufficient cpu`／`Insufficient memory`）。`limits` はノードの空きを超えてもよい（オーバーコミット）。
- **`limits` だけを書くと、`requests` は `limits` と同じ値**になる（`requests` を省略し、既定値の仕組みも無いとき）。
- **`requests` だけを書くと、limits は付かない**（上限なし）。
- Pod の値は**コンテナーごとの合計**（init コンテナーは、必要な最大値が効く）。
- **HPA は `requests` を分母にして使用率を計算する**。requests が無いと HPA は動かない（`<unknown>`）。

### 設定のしかた

```bash
kubectl set resources deployment/web -c web --requests=cpu=200m,memory=128Mi --limits=cpu=500m,memory=256Mi
kubectl set resources deployment/web --limits=memory=512Mi        # 全コンテナー（-c を省略）
kubectl get deploy web -o jsonpath='{.spec.template.spec.containers[0].resources}{"\n"}'
kubectl describe pod web-1 | grep -A6 "Limits:"
kubectl top pod web-1                                              # 実際の使用量（metrics-server）
kubectl describe node worker-1 | grep -A8 "Allocated resources"    # ノードの requests と limits の合計
```

- **`kubectl run` と `kubectl create deployment` には、requests／limits を付けるフラグが無い**（v1.37.4 の `--help` に無い）。雛形を `--dry-run=client -o yaml` で作って編集するか、作ったあとに `kubectl set resources`。
- `kubectl set resources` は Deployment・DaemonSet・StatefulSet・ReplicaSet などに使え、**テンプレートが変わるのでローリングアップデートが起きる**。
- 実行中の Pod の値は、v1.35 で安定版になった**インプレース・リサイズ**（`resize` サブリソース）で CPU・メモリを、再作成なしで変えられる。

---

## 2. QoS クラス

requests と limits の組み合わせで、Pod の **QoS クラス**が自動で決まる。ノードの資源が足りなくなったときの**追い出し（エビクション）の順**と、OOM のときの優先度に効く。

| QoS クラス | 条件 | 追い出される順 |
| --- | --- | --- |
| **Guaranteed** | **すべてのコンテナー**に CPU とメモリの requests と limits があり、**それぞれ requests = limits** | 最後 |
| **Burstable** | Guaranteed ではなく、少なくとも1つのコンテナーに CPU かメモリの request か limit がある | 中 |
| **BestEffort** | どのコンテナーにも requests も limits も無い | 最初 |

```bash
kubectl get pod web-1 -o jsonpath='{.status.qosClass}{"\n"}'
```

> **引っかけ**：Guaranteed には **CPU とメモリの両方**で request = limit が必要。メモリだけそろえても Burstable。`limits` だけを書いた Pod は requests が limits と同じになるので Guaranteed になる。

---

## 3. LimitRange：1つのコンテナーの範囲と既定値

名前空間の中の**個々のコンテナー・Pod・PVC**に、**既定値**と**最小・最大**を課す。

```yaml
apiVersion: v1
kind: LimitRange
metadata:
  name: cpu-mem-limits
  namespace: dev
spec:
  limits:
  - type: Container
    default:                 # limits の既定値（書かなかったコンテナーに入る）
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
    maxLimitRequestRatio:    # limit ÷ request の上限
      cpu: "10"
```

```bash
kubectl describe limitrange -n dev           # 既定値と範囲を見る
kubectl get limitrange -n dev
kubectl get pod web-1 -n dev -o jsonpath='{.spec.containers[0].resources}{"\n"}'   # 既定値が入ったか
```

- **Pod の作成時（アドミッション）**に、書かなかった requests/limits の既定値を**補い**、範囲を検査する。範囲を超えると **`403 Forbidden`** で作成が拒否される。
- **すでにある Pod には効かない**。LimitRange を変えても、動いている Pod は変わらない。
- LimitRange があって CPU やメモリの範囲があるとき、Pod は requests または limits を持たなければ拒否されうる（既定値があれば補われる）。
- 1つの名前空間に複数の LimitRange があると、どの既定値が使われるかは決まっていない。

---

## 4. ResourceQuota：名前空間の合計

名前空間の**合計**（資源の量とオブジェクトの個数）を制限する。

```yaml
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
    count/deployments.apps: "10"
    requests.storage: 100Gi
```

```bash
kubectl create quota team-quota --hard=cpu=4,memory=8Gi,pods=20 -n dev     # 雛形は --dry-run=client -o yaml
kubectl describe quota -n dev            # Used と Hard
kubectl get quota -n dev
```

- 超える作成・更新は **`403 Forbidden`**（`exceeded quota: team-quota, requested: ..., used: ..., limited: ...`）で拒否される。**実行中のものを消さない**（作成だけを止める）。
- **`cpu`／`memory` の quota がある名前空間では、Pod に requests／limits が無いと作成が拒否される**。LimitRange の既定値を入れておくと補える。
- 書き方：`cpu`・`memory` は `requests.cpu` と同じ意味、`limits.cpu`・`limits.memory` は別に制限、`pods`（個数）、`count/<リソース>.<グループ>`（`count/deployments.apps`、コアグループは `count/configmaps`）、`requests.storage`（PVC の容量）、`persistentvolumeclaims`。
- **Deployment がクォータの超過で Pod を増やせない**ときは、Pod ではなく **ReplicaSet の Events** に `FailedCreate`（`exceeded quota`）が出る：`kubectl describe rs <名前>`。Deployment の `READY` が増えないのはこのパターン。

> **引っかけ**：LimitRange は「1つのコンテナーの範囲と既定値」、ResourceQuota は「名前空間の合計」。LimitRange はコンテナーの値を**補う**（既定値）。ResourceQuota は**数える**だけで補わない。

---

## 5. 拒否されたとき・足りないときの対処

| 症状 | 原因 | 対処 |
| --- | --- | --- |
| `Forbidden: exceeded quota` | ResourceQuota の合計を超える | 要求を下げる・不要なものを削除・管理者にクォータの増加を頼む。`kubectl describe quota` |
| `must specify limits.cpu,limits.memory` | クォータがある名前空間で requests／limits が無い | 値を書く（または LimitRange の既定値） |
| `maximum cpu usage per Container is 2, but limit is 4` | LimitRange の `max` を超える | limit を範囲内に下げる |
| `Pending`（`Insufficient memory`） | requests がどのノードの空きにも収まらない | requests を下げる・ノードを増やす（`kubectl describe node` の Allocatable と比べる） |
| `OOMKilled`（再起動を繰り返す） | メモリの limit を超えている | limit を上げる・アプリのメモリ使用を減らす。`kubectl describe pod` の `Last State` |
| アプリが遅い（CPU が頭打ち） | CPU の limit によるスロットリング | CPU の limit を上げる（または外す）。`kubectl top` |
| HPA が `<unknown>` | Pod に requests が無い・metrics-server が無い | requests を書く |

```bash
kubectl describe quota -n dev
kubectl describe rs -n dev -l app=web | tail -12          # FailedCreate の理由
kubectl describe node | grep -E "Allocatable|Allocated" -A6
```

---

## 6. まとめ：よく混同する点

| 比べるもの | 違い |
| --- | --- |
| `requests` と `limits` | 配置と取り分の基準（予約）／実行時の上限 |
| CPU の limit 超過とメモリの limit 超過 | 速度が抑えられる（スロットリング）／強制終了（OOMKilled） |
| `500m` と `500Mi` と `500M` | 0.5 コア／500 メビバイト／500 メガバイト（メモリの `m` は 0.001 バイト） |
| Guaranteed・Burstable・BestEffort | request = limit（CPU とメモリの両方）／一部／なし。追い出されにくい順 |
| LimitRange と ResourceQuota | 個々のコンテナー（既定値と範囲）／名前空間の合計（個数と量） |
| `kubectl top` と `describe node` の Allocated | 実使用量／requests の合計 |
| `kubectl set resources` と `kubectl edit` | コマンドで変更（テンプレートが変わり更新が起きる）／直接編集（同じく更新が起きる） |

---

## 7. 事実 → URL（v1.37）

| 事実 | URL |
| --- | --- |
| requests と limits の意味・CPU のスロットリング・メモリの OOM・単位（`m` と `Mi`・`400m` のメモリは 0.4 バイト）・limits だけのとき requests は limits と同じ | https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/ |
| QoS クラス（Guaranteed・Burstable・BestEffort の条件） | https://kubernetes.io/docs/concepts/workloads/pods/pod-qos/ |
| LimitRange（既定値・範囲・`maxLimitRequestRatio`・作成時だけの検査・403） | https://kubernetes.io/docs/concepts/policy/limit-range/ |
| ResourceQuota（合計・`count/` の書き方・403・requests／limits が必須になる・スコープ） | https://kubernetes.io/docs/concepts/policy/resource-quotas/ |
| `kubectl set resources`・`kubectl create quota` の書式、`kubectl run`／`create deployment` に requests／limits のフラグが無いこと | 手元の kubectl v1.37.4 の `--help` で確認 |
| インプレース・リサイズは v1.35 で安定版 | https://kubernetes.io/docs/tasks/configure-pod-container/resize-container-resources/ |
| CPU の割り当ての例・メモリの割り当ての例 | https://kubernetes.io/docs/tasks/configure-pod-container/assign-cpu-resource/ ・ https://kubernetes.io/docs/tasks/configure-pod-container/assign-memory-resource/ |

〔補足〕を付ける点は無い。
