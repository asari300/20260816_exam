---
title: デプロイの戦略（ローリングアップデート・ロールバック・ブルー／グリーン・カナリア）
order: 3
field: アプリケーションのデプロイ
desc: Deployment のローリングアップデートと maxSurge／maxUnavailable・rollout の操作とロールバック・失敗した更新の見分け方・ラベルと Service だけで作るブルー／グリーンとカナリア
---

# デプロイの戦略

「アプリケーションのデプロイ」は公式カリキュラムで **20%**。本章は前半の2項目、次章（04-helm-kustomize）が後半の2項目（Helm と Kustomize）。対象は Kubernetes v1.37。

| カリキュラムの項目（原文の言い換え） | 節 |
| --- | --- |
| Kubernetes の部品で一般的なデプロイ戦略（ブルー／グリーン・カナリア）を実現する | 5・6・7 |
| Deployment とローリングアップデートを理解する | 1〜4 |
| Helm で既存のパッケージをデプロイする | 次章 |
| Kustomize | 次章 |

---

## 1. 戦略の全体像

| 戦略 | 仕組み | 停止 | 向き・注意 |
| --- | --- | --- | --- |
| **ローリングアップデート** | 旧 Pod を少しずつ新 Pod に入れ替える（Deployment の既定） | なし | 多くのアプリ。**更新中は新旧が混在**する |
| **Recreate** | 旧 Pod を**すべて止めてから**新 Pod を作る | あり | 新旧が同時に動けない（スキーマの非互換・排他ボリューム） |
| **ブルー／グリーン** | 新旧を**別の Deployment**で完全に並べて立ち上げ、Service の向き先を一気に切り替える | なし | 切り替えと戻しが一瞬。**資源が2倍**必要 |
| **カナリア** | 新版を**少数だけ**動かして、一部の通信を流し、問題が無ければ広げる | なし | 影響を小さく確かめたい。割合は Pod 数の比で決まる |

- 組み込みなのはローリングと Recreate（Deployment の `strategy.type`）。**ブルー／グリーンとカナリアは、Deployment・ラベル・Service を組み合わせて作る**。専用のリソースは無い。
- 割合を細かく制御する（重み付けルーティングなど）のは Service ではなく Ingress コントローラー・Gateway API・サービスメッシュの機能。本教材の範囲は、**Service とラベルだけ**で作る形。

---

## 2. Deployment とローリングアップデート

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: web
  labels:
    app: web
spec:
  replicas: 4
  revisionHistoryLimit: 10
  progressDeadlineSeconds: 600
  minReadySeconds: 5
  selector:
    matchLabels:
      app: web
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxSurge: 1
      maxUnavailable: 0
  template:
    metadata:
      labels:
        app: web
    spec:
      containers:
      - name: web
        image: nginx:1.26
        ports:
        - containerPort: 80
        readinessProbe:
          httpGet:
            path: /
            port: 80
          periodSeconds: 5
```

- **更新が起きるのは `spec.template` が変わったときだけ**（イメージ・環境変数・リソース・ラベルなど）。`replicas` を変えても新しい ReplicaSet は作られない。更新のたびに**新しい ReplicaSet** が作られ、旧い ReplicaSet は縮小される。
- `maxSurge`（既定 25%）：望む数を**超えて**同時に作ってよい Pod の数。割合は**切り上げ**。`maxUnavailable`（既定 25%）：更新中に**足りなくなってよい**数。割合は**切り下げ**。**両方を 0 にはできない**。
  - 例（replicas=4）：`maxSurge: 25%`→1、`maxUnavailable: 25%`→1。更新中の Pod の数は 3〜5。
  - **`maxUnavailable: 0` ＋ `maxSurge: 1`**：数を減らさずに1つずつ入れ替える（資源に余裕が要る）。
  - **`maxSurge: 0` ＋ `maxUnavailable: 1`**：余分な Pod を作らず、1つ止めてから1つ作る。
- **readinessProbe が無いと、コンテナーが起動した時点で「準備完了」と数えられる**ので、まだ受け付けられない新 Pod に通信が流れる。ローリングアップデートを安全にするのは readiness プローブ（5 章）。`minReadySeconds` は、Ready になってから「利用可能」と数えるまでの待ち時間。
- `strategy.type: Recreate`：旧 Pod を全部止めてから新 Pod を作る。短い停止が起きる。`rollingUpdate` は書けない。
- `revisionHistoryLimit`（既定 10）：残す旧 ReplicaSet の数。**0 にするとロールバックできなくなる**。
- `progressDeadlineSeconds`（既定 600）：この時間、更新が進まないと `Progressing=False`（理由 `ProgressDeadlineExceeded`）になる。**自動ではロールバックしない**。

---

## 3. 更新・確認・ロールバックの操作

```bash
kubectl set image deployment/web web=nginx:1.27          # コンテナー名=イメージ（コンテナー名を間違えやすい）
kubectl set image deployment/web '*=nginx:1.27'          # すべてのコンテナーを同じイメージに
kubectl annotate deployment/web kubernetes.io/change-cause="nginx 1.27 へ更新"   # 履歴の CHANGE-CAUSE に出る
kubectl rollout status deployment/web                    # 完了まで待つ。成功は終了コード 0
kubectl rollout status deployment/web --timeout=60s      # 待つ時間を決める
kubectl rollout history deployment/web                   # リビジョンの一覧
kubectl rollout history deployment/web --revision=2      # そのリビジョンの Pod テンプレート
kubectl rollout undo deployment/web                      # 1つ前に戻す
kubectl rollout undo deployment/web --to-revision=1      # 指定のリビジョンへ
kubectl rollout pause deployment/web                     # 更新を一時停止（複数の変更をまとめたいとき）
kubectl rollout resume deployment/web
kubectl rollout restart deployment/web                   # Pod を作り直す
kubectl scale deployment/web --replicas=6
kubectl get rs -l app=web                                # 新旧の ReplicaSet（DESIRED・READY）
kubectl get deploy web -o wide
```

- **`--record` は非推奨**。変更理由は注釈 `kubernetes.io/change-cause`（`rollout history` の CHANGE-CAUSE 列）。
- **ロールバック（`undo`）は、過去のリビジョンの Pod テンプレートを新しいリビジョンとして適用する**。レプリカ数は戻らない（テンプレートだけ）。ロールバックしてもリビジョン番号は増える。
- **一時停止中の Deployment はロールバックできない**。`resume` してから。一時停止中にテンプレートを何度変更しても、`resume` するまで新しい ReplicaSet は作られない（変更をまとめて1回の更新にできる）。
- `rollout restart` は、テンプレートに再起動時刻の注釈を付けて、更新を起こす。ConfigMap を環境変数で取り込んでいて変更を反映したいときに使う（8 章）。
- `kubectl rollout` は Deployment のほか **DaemonSet・StatefulSet** の履歴・ロールバックにも使える。
- イメージ名を `kubectl edit deployment web` で直接書き換えても同じ（YAML を保存すると更新が始まる）。

### 失敗した更新を見分ける

| 見えるもの | 意味 | 見る場所・対処 |
| --- | --- | --- |
| `rollout status` が終わらない | 新 Pod が Ready にならない | `kubectl get rs`（新しい RS の READY が 0）→ 新 Pod の `describe`（Events）と `logs` |
| `Waiting for rollout to finish: 2 out of 4 new replicas have been updated...` が続く | 更新が進んでいる、または止まっている | 上と同じ。`maxUnavailable` により旧 Pod は残るので、**サービスは止まらないことが多い** |
| `error: deployment "web" exceeded its progress deadline`（終了コード 1） | `progressDeadlineSeconds` を超えた | 原因を直すか `rollout undo` |
| Pod の STATUS が `ImagePullBackOff` / `ErrImagePull` | イメージ名・タグの誤り、認証 | イメージ名を直す（`set image`）。直せば自動で再開 |
| 新 Pod が `Running` だが `0/1` | readiness の失敗 | プローブの設定・アプリのログ |

> **引っかけ**：存在しないタグに更新しても、**旧 Pod は（`maxUnavailable` の範囲で）残る**。新 Pod が Ready にならないので、更新が先へ進まないだけ。慌てて Pod を消さず、`rollout undo`。

---

## 4. 更新戦略の変更と、ロールバックの確認

```bash
kubectl patch deployment web -p '{"spec":{"strategy":{"type":"Recreate","rollingUpdate":null}}}'
kubectl patch deployment web -p '{"spec":{"strategy":{"rollingUpdate":{"maxSurge":"50%","maxUnavailable":0}}}}'
kubectl get deployment web -o jsonpath='{.spec.strategy}{"\n"}'
```

- **`Recreate` に変えるときは `rollingUpdate: null` も同時に指定する**。`rollingUpdate` は `type` が `RollingUpdate` のときだけ有効なフィールド（OpenAPI の説明）で、残したまま `Recreate` にすると API サーバーの検証で拒否される〔補足：拒否の挙動は実クラスターでは確認していない〕。
- 手順の型：更新 → `rollout status` → `get rs`・`get pods` で確認 → 問題があれば `rollout undo` → もう一度 `rollout status`。

---

## 5. ブルー／グリーン

**同じ構成の「blue（現行）」と「green（新）」を別の Deployment として並べ、Service の `selector` を書き換えて切り替える**。

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: app-blue
spec:
  replicas: 3
  selector:
    matchLabels:
      app: myapp
      color: blue
  template:
    metadata:
      labels:
        app: myapp
        color: blue
    spec:
      containers:
      - name: app
        image: nginx:1.26
        ports:
        - containerPort: 80
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: app-green
spec:
  replicas: 3
  selector:
    matchLabels:
      app: myapp
      color: green
  template:
    metadata:
      labels:
        app: myapp
        color: green
    spec:
      containers:
      - name: app
        image: nginx:1.27
        ports:
        - containerPort: 80
---
apiVersion: v1
kind: Service
metadata:
  name: myapp
spec:
  selector:
    app: myapp
    color: blue            # ここを green に書き換えて切り替える
  ports:
  - port: 80
    targetPort: 80
```

```bash
kubectl get deploy -l app=myapp
kubectl get endpointslices -l kubernetes.io/service-name=myapp      # 今の宛先（Pod の IP）
kubectl get pods -l app=myapp,color=green -o wide                   # green の Pod の IP と比べる

# 切り替え（green の Ready を確認してから）
kubectl patch service myapp -p '{"spec":{"selector":{"app":"myapp","color":"green"}}}'
kubectl set selector service myapp 'app=myapp,color=green'          # 同じ結果（Service にだけ使える）

# 戻す
kubectl patch service myapp -p '{"spec":{"selector":{"app":"myapp","color":"blue"}}}'

# 完了後
kubectl delete deployment app-blue
```

- **`selector` の書き換えは、`patch` ではキーごとの置き換えになる**：`{"selector":{"color":"green"}}` と書くと、**`app` は残り `color` が green に変わる**（マップはマージされる）。全部を指定し直したいなら全キーを書くか、`kubectl set selector`（古い selector を上書きする）。
- 切り替える前に、green が**すべて Ready**であること（`kubectl rollout status deployment/app-green`）と、`kubectl port-forward` や一時 Pod からの `curl` で動作を確認しておく。
- **利点**：切り替えが1回の操作で、戻しも1回。**欠点**：資源が一時的に2倍。DB のスキーマなど、新旧が同じデータを共有する場合は互換性が要る。
- Deployment 名とラベルの値（`color`）を一致させておく。Service の selector が **Pod のラベル**を見ていること（Deployment のラベルではない）。

---

## 6. カナリア

**安定版と新版を別の Deployment で動かし、両方の Pod が入る共通のラベルで Service を作る**。新版の Pod 数を少なくして、通信の一部だけを新版に流す。

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: web-stable
spec:
  replicas: 9
  selector:
    matchLabels:
      app: web
      track: stable
  template:
    metadata:
      labels:
        app: web              # Service はこのラベルだけで選ぶ
        track: stable
    spec:
      containers:
      - name: web
        image: nginx:1.26
        ports:
        - containerPort: 80
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: web-canary
spec:
  replicas: 1                 # 全体の 10 個中 1 個 → 約 10%
  selector:
    matchLabels:
      app: web
      track: canary
  template:
    metadata:
      labels:
        app: web
        track: canary
    spec:
      containers:
      - name: web
        image: nginx:1.27
        ports:
        - containerPort: 80
---
apiVersion: v1
kind: Service
metadata:
  name: web
spec:
  selector:
    app: web                  # track は書かない → 両方に届く
  ports:
  - port: 80
    targetPort: 80
```

```bash
kubectl get pods -l app=web --show-labels
kubectl get deployments -l app=web
# 割合を上げる（新版を増やし、安定版を減らす）
kubectl scale deployment web-canary --replicas=5
kubectl scale deployment web-stable --replicas=5
# 昇格：安定版のイメージを新版に更新し、カナリアを消す
kubectl set image deployment/web-stable web=nginx:1.27
kubectl rollout status deployment/web-stable
kubectl delete deployment web-canary
# 失敗：カナリアだけを消せばよい
kubectl delete deployment web-canary
```

- **通信の割合は、Pod の数の比に近くなる**（Service は Pod 数に応じて分散する。接続ごとのおおよその割合。厳密な割合ではない）。1 : 9 なら新版は約 10%。10% より小さくしたければ、安定版の数を増やす。
- 公式のカナリアの説明も、「共通のラベル（例：`app`）で1つの Service が両方を選び、`track`（`stable` か `canary`）で区別し、レプリカ数で割合を決める」形。
- **Service の selector に `track` を入れない**こと。入れると片方にしか届かない。
- Deployment の `selector` と `template` のラベルは、**2つの Deployment で重ならないように**（`track` を selector に含める）。重なると、片方の ReplicaSet が他方の Pod を数えてしまう。
- 公式は、StatefulSet のカナリアは追加の仕組みが要る（コア機能の範囲外）としている。

---

## 7. 比較：どれを選ぶか

| 状況 | 選ぶもの |
| --- | --- |
| 通常の更新・停止したくない | ローリングアップデート |
| 新旧が同時に動くと壊れる（排他ボリューム・スキーマ） | Recreate（または、ブルー／グリーンで切り替える） |
| 切り替えと戻しを一瞬で、事前に新版を完全に確認したい | ブルー／グリーン |
| 少数の実トラフィックで新版を確かめたい | カナリア |
| 更新中の数を厳密に保ちたい | `maxUnavailable: 0`（＋ `maxSurge`） |
| 更新の途中でテンプレートを何度も変えたい | `rollout pause` → 変更 → `rollout resume` |

---

## 8. まとめ：よく混同する点

| 比べるもの | 違い |
| --- | --- |
| `maxSurge` と `maxUnavailable` | 望む数より**多く**作れる数（切り上げ）／**少なく**なってよい数（切り下げ）。両方 0 は不可 |
| `rollout undo` と `scale` | テンプレートを過去の版へ／レプリカ数だけ |
| `rollout restart` と `rollout undo` | 同じテンプレートで Pod を作り直す／過去のテンプレートへ戻す |
| `rollout pause` と `scale --replicas=0` | 更新を保留する／Pod を0にする |
| ローリングと Recreate | 停止なし（新旧が混在）／停止あり（混在しない） |
| ブルー／グリーンとカナリア | 全量を一括で切り替える／一部だけに流して広げる |
| Service の selector と Deployment の selector | 通信の宛先を選ぶ／その Deployment が管理する Pod を選ぶ |
| `revisionHistoryLimit: 0` | 古い ReplicaSet を残さない＝ロールバック不可 |

---

## 9. 事実 → URL（v1.37）

| 事実 | URL |
| --- | --- |
| Deployment（`maxSurge`／`maxUnavailable` の既定と丸め方・両方 0 は不可・`Recreate`・更新は `.spec.template` の変更でのみ起きる・`revisionHistoryLimit` 既定 10・`progressDeadlineSeconds` 既定 600・`minReadySeconds`・`kubectl rollout status` の終了コード・一時停止中はロールバック不可・`change-cause`） | https://kubernetes.io/docs/concepts/workloads/controllers/deployment/ |
| カナリアの作り方（共通ラベルと `track`・レプリカ数で割合・StatefulSet は範囲外）・更新戦略の比較表 | https://kubernetes.io/docs/concepts/workloads/management/ ・ https://kubernetes.io/docs/tutorials/stateless-application/canary-deployment/ |
| Service の selector | https://kubernetes.io/docs/concepts/services-networking/service/ |
| `kubectl set image`（`*=` の指定）・`set selector`（Service のみ）・`rollout status --timeout`・`rollout history --revision`・`rollout undo --to-revision` | 手元の kubectl v1.37.4 の `--help` で確認 |
| ブルー／グリーンという名前の定義 | kubernetes.io のドキュメントに専用のページは無い〔補足〕。ここでの手順は、Service の `selector` を書き換えるという公式の Service の機能の組み合わせ |

〔補足〕を付けた点（ブルー／グリーンの定義・Recreate への変更時の拒否）はカードにしない。割合は「Pod 数の比に近くなる」と書いたが、接続単位の分散なので厳密な割合ではない（公式は「approximately 25%」と書く）。
