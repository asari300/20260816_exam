---
title: NetworkPolicy（通信の許可ルールの書き方と確認）
order: 12
field: サービスとネットワーク
desc: NetworkPolicy の隔離の規則・全拒否と許可の書き方・podSelector と namespaceSelector の OR と AND・ports と endPort と ipBlock・DNS の egress・よくある課題の型（フロント→API→DB）・確認の手順
---

# NetworkPolicy

「サービスとネットワーク」（20%）の最後の項目。**Pod の通信を許可するルールをラベルで書く**。対象は Kubernetes v1.37。ここは YAML を**手で書く**場面が多く、**ハイフンとインデントで意味が変わる**ので、型を覚える。

| カリキュラムの項目（原文の言い換え） | 節 |
| --- | --- |
| NetworkPolicy の基本を理解する | 1〜6 |

---

## 1. 動き方の規則

- **既定では、名前空間のすべての Pod 間の通信が許可**されている（NetworkPolicy が無い間）。
- **ポリシーが選んだ Pod は「隔離」され、許可されたものだけが通る**（許可リスト方式）。**拒否のルールや順序は無い**。
- 隔離は **ingress（受信）と egress（送信）が別々**。ポリシーの `policyTypes` に `Ingress` があれば ingress が、`Egress` があれば egress が隔離される。
- **複数のポリシーが同じ Pod を選べば、許可は和集合**（足し算）。
- 通信が成立するには、**送信側の egress と受信側の ingress の両方**が許している必要がある（隔離されているほうだけ）。
- 許可された接続の**戻りの通信は自動で許可**される。
- **Pod が動いているノードとの通信は常に許可**される。**Pod 自身への通信も止められない**。
- **`policyTypes` を省略**すると、`Ingress` は常に含まれ、`egress` のルールがあれば `Egress` も含まれる。**egress だけ隔離したいなら `policyTypes: [Egress]` と明示**する。
- **NetworkPolicy を実際に強制するのは CNI プラグイン**。対応しない CNI では、作成できても**何も起きない**。
- 対象のプロトコルは TCP・UDP・SCTP。**`ports[].protocol` を省略すると TCP**（UDP の 53 番を許可したいなら `protocol: UDP` を明示する）。出典：OpenAPI の NetworkPolicyPort と https://kubernetes.io/docs/concepts/services-networking/network-policies/ 。

---

## 2. 全拒否と全許可

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny-all
  namespace: dev
spec:
  podSelector: {}            # 空 = その名前空間の全 Pod
  policyTypes:
  - Ingress
  - Egress
```

| やりたいこと | 書き方 |
| --- | --- |
| 受信を全拒否 | `podSelector: {}` ＋ `policyTypes: [Ingress]`（`ingress` は書かない） |
| 送信を全拒否 | `podSelector: {}` ＋ `policyTypes: [Egress]` |
| 受信を全許可 | `podSelector: {}` ＋ `ingress: [{}]`（空のルール） |
| 送信を全許可 | `podSelector: {}` ＋ `egress: [{}]` ＋ `policyTypes: [Egress]` |

- **`ingress: [{}]`（空のルール 1 つ）は全許可、`ingress` を書かないか `[]` は全拒否**。取り違えない。
- 定石：**全拒否のポリシーを入れ、必要な通信だけを別のポリシーで足す**。

---

## 3. 許可の書き方

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: db-policy
  namespace: dev
spec:
  podSelector:
    matchLabels:
      role: db                    # このポリシーが守る Pod（隔離される対象）
  policyTypes:
  - Ingress
  ingress:
  - from:
    - podSelector:                # ① 同じ名前空間の role=api の Pod
        matchLabels:
          role: api
    - namespaceSelector:          # ② OR：env=staging ラベルの名前空間の全 Pod
        matchLabels:
          env: staging
    - ipBlock:                    # ③ OR：この CIDR（except は除外）
        cidr: 172.17.0.0/16
        except:
        - 172.17.1.0/24
    ports:
    - protocol: TCP
      port: 5432
```

| 書き方 | 意味 |
| --- | --- |
| `from`／`to` に **`- podSelector` と `- namespaceSelector` を別々の要素**で並べる | **OR**（どちらかに合えばよい） |
| **同じ要素の中に** `namespaceSelector` と `podSelector` を書く（ハイフンは1つ） | **AND**（その名前空間の、そのラベルの Pod） |
| `podSelector` だけ | **ポリシーと同じ名前空間**の Pod |
| `namespaceSelector: {}` | 全名前空間の全 Pod |
| `namespaceSelector` だけ | その名前空間の**全 Pod** |
| `ipBlock` | CIDR で指定。`except` で除外。**クラスター外の宛先・送信元向け**（Pod の IP には通常使わない） |
| `ports` を省略 | 全ポート |
| `from`／`to` を省略して `ports` だけ | **どこからでも**（どこへでも）そのポート |
| `ingress` 内の `from` と `ports` | **AND**（送信元に合い、かつポートに合う）。`ingress` の要素が複数あれば OR |
| `ports` の `endPort` | ポートの範囲（`port: 32000`・`endPort: 32768`） |

```yaml
# AND：dev 名前空間（ラベル付き）の role=api の Pod だけ
  ingress:
  - from:
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: dev
      podSelector:                # ← ハイフンが無い = 同じ要素 = AND
        matchLabels:
          role: api
```

- **名前空間を選ぶには、名前空間のラベルを使う**。全名前空間には、不変のラベル **`kubernetes.io/metadata.name: <名前空間の名前>`** が自動で付いているので、名前で指定できる。
- **`from` の中のハイフンの有無で OR／AND が変わる**。インデントとハイフンの位置を必ず確認する。
- ポートは**受信側の Pod が待ち受けるポート**（Service の `port` ではなく `targetPort` 側）と考える〔補足：Service の IP の書き換えと NetworkPolicy の適用順序は、公式が「実装によって異なる」と書いている。ポートが Pod 側になるという点は公式に明記が無く、一般的な実装の動作〕。

---

## 4. egress と DNS

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: api-egress
  namespace: dev
spec:
  podSelector:
    matchLabels:
      role: api
  policyTypes:
  - Egress
  egress:
  - to:
    - podSelector:
        matchLabels:
          role: db
    ports:
    - protocol: TCP
      port: 5432
  - to:                           # DNS（名前解決）を許可
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: kube-system
      podSelector:
        matchLabels:
          k8s-app: kube-dns
    ports:
    - protocol: UDP
      port: 53
    - protocol: TCP
      port: 53
```

- **egress を隔離すると、DNS（クラスターの DNS への 53 番、UDP と TCP）も止まる**。名前で他の Service に接続するなら、DNS の許可を足す。
- 他の名前空間の Pod に届くには、**自分の egress と相手の ingress の両方**が要る（それぞれが隔離されているとき）。
- DNS の Pod のラベルは、クラスターの実装で違うことがある（上の `k8s-app: kube-dns` は一般的な例）。`kubectl get pods -n kube-system --show-labels` で確かめる。

---

## 5. 課題の型（フロント → API → DB）

「frontend は api にだけ、api は db にだけ届き、それ以外は拒否する」というときの組み立て。

1. **全拒否**を入れる（`podSelector: {}`・`policyTypes: [Ingress, Egress]`）。
2. **db**：`podSelector: role=db`、ingress の `from` に `role=api`、`ports` に 5432。
3. **api**：ingress の `from` に `role=frontend`、`ports` に 8080。egress は db（5432）と DNS。
4. **frontend**：egress は api（8080）と DNS。外から受けるなら ingress を足す。
5. Pod の**ラベルが一致しているか**を `kubectl get pods --show-labels` で確かめる。

```bash
kubectl get networkpolicy -n dev
kubectl describe networkpolicy db-policy -n dev                  # PodSelector・Allowing ingress traffic が読める
kubectl get pods -n dev --show-labels                            # セレクターに合うか
kubectl exec -n dev frontend -- wget -qO- -T 3 http://api:8080   # 疎通（-T 3 は3秒でタイムアウト）
kubectl exec -n dev frontend -- wget -qO- -T 3 http://db:5432    # 拒否されるはず（タイムアウト）
kubectl run probe --rm -it --restart=Never --image=busybox:1.37 -n other -- wget -qO- -T 3 http://api.dev:8080
kubectl label pod client role=api -n dev --overwrite             # ラベルを付け替えて許可・拒否を試す
```

- **拒否は「接続拒否」ではなくタイムアウト**として見えることが多い（パケットが捨てられる）。`-T` で短い待ち時間を付ける。
- 通らないときは、**① ポリシーの `podSelector` が対象の Pod に当たっているか ② 相手の ingress と自分の egress ③ DNS の egress ④ ラベルの綴りと名前空間のラベル ⑤ ポート番号**の順に確認。
- 反映に少し時間がかかることがある（CNI の処理待ち）。

---

## 6. できないこと

- 明示的な**拒否**のルール（許可の足し算のみ）
- Service の**名前**での指定（Pod か名前空間のラベル、または IP で指定する）
- TLS 関連・L7（HTTP のパスなど）の制御・ログ記録・全名前空間への既定のポリシー
- Pod 自身（localhost）やその Pod の動くノードからの通信の遮断

---

## 7. よくある間違い

| 間違い | 結果 | 直し方 |
| --- | --- | --- |
| `from` の `- namespaceSelector` と `- podSelector` を別々のハイフンにした | OR になり、意図より広く許可される | 同じ要素にまとめて AND にする |
| `ingress: [{}]` と `ingress: []` の取り違え | 全許可と全拒否が逆になる | 空のルール＝全許可、書かない＝全拒否 |
| `policyTypes` に `Egress` を書かない | egress が隔離されない（ルールを書いても効かない） | `policyTypes` に `Egress` を足す |
| egress を隔離して DNS を許可していない | 名前が引けず、IP でしか届かない | DNS の 53（UDP/TCP）を許可 |
| 受信側だけ許可して、隔離された送信側の egress を許可していない | タイムアウト | 双方のポリシーを確認 |
| 対象の Pod のラベルと `podSelector` が合っていない | ポリシーが何も選ばず、効かない | `kubectl get pods --show-labels` |
| 名前空間にラベルが無いのに `namespaceSelector` で指定 | 何にも合わない | `kubernetes.io/metadata.name` を使う、または名前空間にラベルを付ける |
| CNI が NetworkPolicy に対応していない | 作成できるのに効かない | 対応する CNI を使う（実技では問題文の環境に従う） |
| ポリシーの `namespace` を忘れた | `default` 名前空間に作られる | `-n` か `metadata.namespace` |

---

## 8. まとめ：よく混同する点

| 比べるもの | 違い |
| --- | --- |
| ポリシーの `podSelector` と `from` の `podSelector` | 守る対象の Pod／許可する相手の Pod |
| ingress と egress | 受信／送信（別々に隔離される） |
| 別々のハイフンと同じ要素 | OR／AND |
| `ingress: [{}]` と `ingress` なし | 全許可／全拒否 |
| ポリシーの数 | 足し算（和集合）。拒否の優先順位は無い |
| `ipBlock` と `podSelector` | CIDR（主にクラスター外）／ラベル（Pod） |
| ポートの範囲 | `port` ＋ `endPort` |
| NetworkPolicy と RBAC | Pod 間の通信の許可／API への操作の許可 |

---

## 9. 事実 → URL（v1.37）

| 事実 | URL |
| --- | --- |
| 隔離（ingress と egress は別）・許可の足し算・戻りの通信・ノードとの通信・`policyTypes` の既定・CNI が強制する・できないこと | https://kubernetes.io/docs/concepts/services-networking/network-policies/ |
| `from`／`to` の OR と AND・`ipBlock`・`ports`・`endPort`・全拒否と全許可の例・egress の全拒否は DNS も止める | https://kubernetes.io/docs/concepts/services-networking/network-policies/ |
| 名前空間の不変のラベル `kubernetes.io/metadata.name` | https://kubernetes.io/docs/concepts/overview/working-with-objects/namespaces/ |
| NetworkPolicy の宣言の手順 | https://kubernetes.io/docs/tasks/administer-cluster/declare-network-policy/ |

〔補足〕を付けた点（Service の IP の書き換えと NetworkPolicy の適用順序）はカードにしない。クラスターが無いため、ポリシーの実際の遮断は確認していない（YAML は OpenAPI で検証）。
