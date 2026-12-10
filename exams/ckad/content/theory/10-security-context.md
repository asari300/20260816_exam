---
title: アプリケーションのセキュリティ（SecurityContext・Capabilities・seccomp・Pod Security Admission）
order: 10
field: アプリケーションの環境・構成・セキュリティ
desc: Pod と コンテナーの securityContext の項目と優先順位・runAsUser／runAsNonRoot／fsGroup／readOnlyRootFilesystem／allowPrivilegeEscalation・Linux capabilities の add と drop・seccomp・Pod Security Standards と Pod Security Admission・restricted に通る書き方・確認のコマンド
---

# アプリケーションのセキュリティ（SecurityContext・Capabilities・Pod Security Admission）

「アプリケーションの環境・構成・セキュリティ」（25%）の最後の項目。コンテナーを**最小の権限で動かす**ための設定。対象は Kubernetes v1.37。

| カリキュラムの項目（原文の言い換え） | 節 |
| --- | --- |
| アプリケーションのセキュリティ（SecurityContext・Capabilities など）を理解する | 1〜6 |

---

## 1. securityContext の2つの場所

`securityContext` は **Pod 全体**（`spec.securityContext`）と **コンテナー単位**（`spec.containers[*].securityContext`）の2か所に書ける。**重なる項目はコンテナー側が優先**される。

| 項目 | Pod | コンテナー | 意味 |
| --- | :---: | :---: | --- |
| `runAsUser` | ○ | ○ | プロセスの UID |
| `runAsGroup` | ○ | ○ | プロセスの主グループ GID（省略すると 0＝root グループ） |
| `runAsNonRoot` | ○ | ○ | `true` なら UID 0 で動くコンテナーの**起動を拒否**する |
| `fsGroup` | ○ | | ボリュームのグループ所有者とグループ書き込み権（Pod のボリューム全体に効く） |
| `fsGroupChangePolicy` | ○ | | `OnRootMismatch` か `Always`（既定）。大きなボリュームの所有権の変更を省く |
| `supplementalGroups` | ○ | | 追加のグループ ID |
| `sysctls` | ○ | | カーネルパラメーター（安全なもののみ） |
| `seccompProfile` | ○ | ○ | システムコールの制限 |
| `seLinuxOptions` | ○ | ○ | SELinux のラベル |
| `privileged` | | ○ | 特権コンテナー（ほぼ root のホストと同等） |
| `allowPrivilegeEscalation` | | ○ | 親より多くの権限を得ることを許すか（setuid など） |
| `readOnlyRootFilesystem` | | ○ | ルートファイルシステムを読み取り専用に |
| `capabilities` | | ○ | `add`／`drop`（3 節） |

- **覚え方**：UID・GID・`runAsNonRoot`・seccomp は**両方**。`fsGroup`・`supplementalGroups`・`sysctls` は **Pod だけ**。`privileged`・`allowPrivilegeEscalation`・`readOnlyRootFilesystem`・`capabilities` は**コンテナーだけ**。
- コンテナーの設定は、**Pod のボリュームには影響しない**（ボリュームに効くのは Pod の `fsGroup` と `seLinuxOptions`）。
- 項目の一覧は、手元に実クラスターが無いので、OpenAPI 定義（`PodSecurityContext` と `SecurityContext`）と公式のページで確認した。

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: sec-demo
spec:
  securityContext:                  # Pod 全体
    runAsUser: 1000
    runAsGroup: 3000
    fsGroup: 2000                   # ボリュームのグループを 2000 に
    supplementalGroups: [4000]
  containers:
  - name: app
    image: busybox:1.37
    command: ["sh", "-c", "sleep 3600"]
    volumeMounts:
    - name: data
      mountPath: /data
    securityContext:                # このコンテナーだけ。Pod の設定を上書きする
      runAsUser: 2000
      allowPrivilegeEscalation: false
      readOnlyRootFilesystem: true
  volumes:
  - name: data
    emptyDir: {}
```

### 確認のしかた（`id` と `ps`）

```bash
kubectl exec sec-demo -- id                         # uid=2000 gid=3000 groups=2000,3000,4000
kubectl exec sec-demo -- ps                         # プロセスの USER 列
kubectl exec sec-demo -- ls -ld /data               # グループが 2000（fsGroup）
kubectl exec sec-demo -- touch /x                   # readOnlyRootFilesystem なら "Read-only file system"
kubectl exec sec-demo -- touch /data/ok             # ボリュームには書ける
kubectl exec sec-demo -- grep Cap /proc/1/status    # capabilities のビット
```

公式の例では、Pod が `runAsUser: 1000`・`runAsGroup: 3000`・`fsGroup: 2000` のとき、`id` は `uid=1000 gid=3000 groups=2000,3000,4000`（`supplementalGroups` に 4000 を入れた場合）、`/data/demo` のグループは 2000。コンテナー側で `runAsUser: 2000` を書くとそちらが効く。**`runAsGroup` を書かないと gid は 0（root）のまま**。

---

## 2. root を避ける・書き込みを絞る

| 設定 | 効果 | 注意 |
| --- | --- | --- |
| `runAsNonRoot: true` | kubelet が、**UID 0 で動くイメージの起動を拒否する** | イメージの `USER` が root（または未設定）で、`runAsUser` も無いと、起動に失敗する（`CreateContainerConfigError`）。`runAsUser: 1000` を一緒に書くと通る |
| `runAsUser: 1000` | 指定の UID で動かす | イメージが想定する UID と合わないと、書き込めないことがある |
| `allowPrivilegeEscalation: false` | プロセスが親より多くの権限を得られない（`no_new_privs`） | `privileged: true` か `CAP_SYS_ADMIN` を持つときは常に true になる |
| `readOnlyRootFilesystem: true` | ルートファイルシステムへの書き込みを禁止 | アプリが `/tmp` などに書くなら、**そこに `emptyDir` をマウント**する |
| `privileged: true` | ホストのほぼ全デバイスにアクセスでき、capabilities も全部 | 原則使わない |

```yaml
# 読み取り専用のルートに、書き込みが要る場所だけ emptyDir
spec:
  containers:
  - name: app
    image: nginx:1.27
    securityContext:
      readOnlyRootFilesystem: true
    volumeMounts:
    - name: tmp
      mountPath: /tmp
    - name: cache
      mountPath: /var/cache/nginx
    - name: run
      mountPath: /var/run
  volumes:
  - name: tmp
    emptyDir: {}
  - name: cache
    emptyDir: {}
  - name: run
    emptyDir: {}
```

- `runAsNonRoot` は **UID を数字で確認できるイメージ**でないと検査できない〔補足：`USER app` のような名前だけの指定では起動を拒否される、というのは kubelet の実装で知られているが、公式ドキュメントの本文では確認できていない〕。イメージには `USER 1000` のように数字で書く（1 章）。
- `fsGroup` を使うと、**そのボリューム（`emptyDir`・PVC など）がグループ書き込み可**になり、`runAsUser` が root でないコンテナーでも書ける。ただし `secret`・`configMap`・`emptyDir` のような一時ボリュームには `fsGroupChangePolicy` は効かない。

> **引っかけ**：`runAsNonRoot: true` は「非 root にして動かす」設定ではなく、「root で動くなら**起動を拒否する**」検査。UID を指定するのは `runAsUser` で、両方を書くのが普通。

---

## 3. Linux capabilities

**capability** は、root の特権を細かく分けたもの（`NET_ADMIN`・`SYS_TIME`・`NET_BIND_SERVICE`・`CHOWN`・`SYS_ADMIN` など）。コンテナーは既定で、**ランタイムが決めた一部の capability** を持つ。`securityContext.capabilities` で **追加（`add`）・削除（`drop`）**する。**コンテナー単位の設定**（Pod 全体には書けない）。

```yaml
securityContext:
  capabilities:
    drop: ["ALL"]                   # すべて削除
    add: ["NET_BIND_SERVICE"]       # 必要なものだけ戻す（1024 未満のポートで待ち受け）
```

- **名前は `CAP_` を付けずに**書く（`CAP_NET_ADMIN` なら `NET_ADMIN`）。公式の例：`add: ["NET_ADMIN", "SYS_TIME"]`。
- **最小権限の定石は `drop: ["ALL"]` ＋ 必要なものだけ `add`**。
- 確認：コンテナーの中で `grep Cap /proc/1/status`（`CapEff`＝有効な capability のビットマスク）。公式の例では、既定と `add` を比べるとビット 12（`CAP_NET_ADMIN`）と 25（`CAP_SYS_TIME`）が増える。
- `privileged: true` は、全 capability と全デバイスへのアクセスを与える。`allowPrivilegeEscalation: false` と組み合わせて、権限の上昇を止める。

---

## 4. seccomp（システムコールの制限）

```yaml
securityContext:
  seccompProfile:
    type: RuntimeDefault            # ランタイムの既定のプロファイル
    # type: Localhost                # ノード上のファイル（localhostProfile でパスを指定）
    # type: Unconfined               # 制限なし（避ける）
```

- Pod かコンテナーに書ける（コンテナーが優先）。**Pod Security Standards の `restricted` では、`RuntimeDefault` か `Localhost` の明示が必須**（`Unconfined` や、書かないことは不可）。
- AppArmor・SELinux の設定も `securityContext` にある（`appArmorProfile`・`seLinuxOptions`）。

---

## 5. Pod Security Standards と Pod Security Admission

**Pod Security Standards（PSS）**は、Pod が守るべき3つのレベル。**Pod Security Admission（PSA）**は、それを**名前空間のラベル**で強制する組み込みのアドミッション（`PodSecurity`、v1.37 で既定で有効）。

| レベル | 内容 | 主な制限 |
| --- | --- | --- |
| `privileged` | 制限なし | |
| `baseline` | 既知の特権昇格を防ぐ最小限 | `privileged` の禁止・`hostNetwork`／`hostPID`／`hostIPC` の禁止・`hostPath` の禁止・危険な capability の追加の禁止 など |
| `restricted` | 現在のハードニングのベストプラクティス | baseline に加えて **`runAsNonRoot: true`**・**`allowPrivilegeEscalation: false`**・**capabilities は `drop: ["ALL"]`（`NET_BIND_SERVICE` のみ追加可）**・**seccomp の明示**・ボリュームの種類の制限・`runAsUser` は 0 以外 |

| モード | 違反したとき |
| --- | --- |
| `enforce` | Pod を**拒否** |
| `audit` | 監査ログに注釈を付けるが許可 |
| `warn` | ユーザーに警告を出すが許可 |

```bash
kubectl label namespace dev pod-security.kubernetes.io/enforce=restricted
kubectl label namespace dev pod-security.kubernetes.io/warn=restricted pod-security.kubernetes.io/audit=restricted
kubectl label namespace dev pod-security.kubernetes.io/enforce-                 # ラベルを外す
kubectl get namespace dev --show-labels
kubectl apply -f pod.yaml --dry-run=server                                      # 拒否や警告を事前に確認
```

- ラベルは **`pod-security.kubernetes.io/<モード>: <レベル>`**。版を固定するなら `pod-security.kubernetes.io/<モード>-version: v1.37`。
- **`enforce` は Pod にだけ効く**。Deployment などのオブジェクトの作成は通り、**ReplicaSet が Pod を作るときに拒否される**（Deployment の `READY` が増えない。`kubectl describe rs` の Events に `FailedCreate`・`violates PodSecurity`）。`audit` と `warn` は Deployment などにも適用される（作成時に警告が出る）。
- PodSecurityPolicy は **v1.25 で削除**済み（PSA に置き換わった）。

### restricted に通る Pod

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: restricted-ok
spec:
  securityContext:
    runAsNonRoot: true
    seccompProfile:
      type: RuntimeDefault
  containers:
  - name: app
    image: busybox:1.37
    command: ["sleep", "3600"]
    securityContext:
      runAsUser: 1000
      allowPrivilegeEscalation: false
      capabilities:
        drop: ["ALL"]
```

- この4点（`runAsNonRoot`・`seccompProfile`・`allowPrivilegeEscalation: false`・`capabilities.drop: ["ALL"]`）が、restricted を通す最小の形。`runAsNonRoot` と seccomp は Pod とコンテナーのどちらに書いてもよい（コンテナー側が未設定で Pod 側が合っていればよい）。
- 拒否のメッセージは、足りない項目を全部列挙する：`violates PodSecurity "restricted:latest": allowPrivilegeEscalation != false (container "app" must set securityContext.allowPrivilegeEscalation=false), unrestricted capabilities (...), runAsNonRoot != true (...), seccompProfile (...)`。**メッセージの括弧の中に直し方が書いてある**ので、その順に足す。

---

## 6. よくある障害と対処

| 症状 | 原因 | 対処 |
| --- | --- | --- |
| `CreateContainerConfigError`（`container has runAsNonRoot and image will run as root`） | `runAsNonRoot: true` なのにイメージが root で動く | `runAsUser: 1000` を足す、またはイメージを非 root にする〔補足：メッセージの正確な文言は実機で確認していない〕 |
| 書き込めない（`Permission denied`） | UID とファイルの所有者が合わない・ボリュームのグループ | `fsGroup` を指定する・`runAsUser` を見直す。`kubectl exec pod -- id` と `ls -ld` |
| `Read-only file system` | `readOnlyRootFilesystem: true` | 書き込む場所に `emptyDir` をマウントする |
| `Operation not permitted`（ポートの待ち受け・`ping` など） | capability を落とした | 必要なものを `add`（1024 未満のポートは `NET_BIND_SERVICE`） |
| Pod が `forbidden: violates PodSecurity` で拒否される | 名前空間の PSA（`enforce`）の違反 | メッセージのとおりに `securityContext` を直す。名前空間のラベル：`kubectl get ns --show-labels` |
| Deployment の `READY` が 0 のまま | PSA の `enforce` が ReplicaSet の Pod 作成を拒否 | `kubectl describe rs`（`FailedCreate`） |
| 権限が高すぎる Pod を作りたい | `privileged` や `hostNetwork` は baseline でも拒否される | 名前空間のレベルを下げる、または管理者に頼む（実技では問題文の指示に従う） |

---

## 7. まとめ：よく混同する点

| 比べるもの | 違い |
| --- | --- |
| Pod の `securityContext` とコンテナーの `securityContext` | 全コンテナーに効く（ボリュームにも）／そのコンテナーだけ（重なる項目はこちらが優先） |
| `runAsUser` と `runAsNonRoot` | UID を指定する／root で動くなら起動を拒否する検査 |
| `fsGroup` と `runAsGroup` | ボリュームのグループ所有者／プロセスの主グループ |
| `allowPrivilegeEscalation` と `privileged` | 権限の上昇を許すか／特権コンテナーか |
| capabilities の `add` と `drop` | 追加／削除（`ALL` で全部。`CAP_` は付けない） |
| `readOnlyRootFilesystem` と `readOnly` のマウント | ルートファイルシステム全体を読み取り専用／1つのボリュームのマウントを読み取り専用 |
| PSS（レベル）と PSA（強制の仕組み） | privileged・baseline・restricted／名前空間のラベルで強制する |
| `enforce`・`audit`・`warn` | 拒否／監査ログに記録／警告（許可） |
| PodSecurityPolicy と PSA | 削除済み（v1.25）／現在の仕組み |

---

## 8. 事実 → URL（v1.37）

| 事実 | URL |
| --- | --- |
| securityContext（Pod とコンテナーの項目・優先順位・`runAsUser`・`runAsGroup`・`fsGroup`・`supplementalGroups`・`capabilities` の `add`／`drop`・`CAP_` を付けない・`seccompProfile`・`CapEff` の確認） | https://kubernetes.io/docs/tasks/configure-pod-container/security-context/ |
| `PodSecurityContext` と `SecurityContext` の項目・`runAsNonRoot` の検査・`allowPrivilegeEscalation`・`readOnlyRootFilesystem`・`fsGroupChangePolicy` の既定 | v1.37.4 の OpenAPI 定義（`core.v1.PodSecurityContext`・`core.v1.SecurityContext`） |
| Pod Security Standards（baseline と restricted の制限・capabilities は `drop: ALL` と `NET_BIND_SERVICE` のみ・seccomp の明示） | https://kubernetes.io/docs/concepts/security/pod-security-standards/ |
| Pod Security Admission（ラベル・3つのモード・`enforce` は Pod にだけ効く・`-version` ラベル） | https://kubernetes.io/docs/concepts/security/pod-security-admission/ |
| 名前空間にラベルで PSS を強制する手順 | https://kubernetes.io/docs/tasks/configure-pod-container/enforce-standards-namespace-labels/ |
| PodSecurityPolicy は v1.25 で削除 | https://kubernetes.io/docs/reference/using-api/deprecation-guide/ |
| `PodSecurity` は既定で有効なアドミッションプラグイン | https://kubernetes.io/docs/reference/access-authn-authz/admission-controllers/ |

〔補足〕を付けた点（非数値の `USER` と `runAsNonRoot`・`CreateContainerConfigError` のメッセージの文言）はカードにしない。
