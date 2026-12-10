---
title: ストレージ（ボリューム・PV と PVC・StorageClass と動的プロビジョニング）
order: 7
field: ストレージ
desc: ボリュームの種類・PersistentVolume と PersistentVolumeClaim・アクセスモード・回収ポリシー・StorageClass と動的プロビジョニング・ボリュームバインドモード・拡張・CSI
---

# ストレージ（ボリューム・PV と PVC・StorageClass と動的プロビジョニング）

「ストレージ」は公式カリキュラムで **10%**。項目は3つで、どれも手を動かす問題になりやすい。対象は Kubernetes v1.37。

| カリキュラムの項目（原文の言い換え） | 節 |
| --- | --- |
| StorageClass と動的ボリュームプロビジョニングを実装する | 5・6 |
| ボリュームの種類・アクセスモード・回収ポリシーを設定する | 1・3・4 |
| PersistentVolume と PersistentVolumeClaim を管理する | 2・3・7 |

---

## 1. Pod のボリュームの基本

コンテナーのファイルシステムは**コンテナーが消えると失われる**。ボリュームは、Pod の `spec.volumes` で宣言し、コンテナーの `volumeMounts` でマウントする。

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: vol-demo
spec:
  containers:
  - name: app
    image: busybox:1.37
    command: ["sh", "-c", "echo hello > /data/out.txt; sleep 3600"]
    volumeMounts:
    - name: scratch
      mountPath: /data
    - name: host-logs
      mountPath: /host-logs
      readOnly: true
  volumes:
  - name: scratch
    emptyDir:
      sizeLimit: 500Mi
  - name: host-logs
    hostPath:
      path: /var/log
      type: Directory
```

| 種類 | 寿命・特徴 | 用途 |
| --- | --- | --- |
| **emptyDir** | **Pod が存在する間**。Pod 内の複数コンテナーで共有。コンテナーの再起動では消えない。`medium: Memory` で tmpfs（メモリ上。メモリの上限に含まれる） | 一時領域・キャッシュ・サイドカーとの共有 |
| **hostPath** | ノードのファイルやディレクトリを Pod にマウント。データはノードに残る | ノードのログ・ソケットを読む。**セキュリティ上のリスクが大きく、避ける**（`local` PV を使う）。複数ノードでは Pod ごとに中身が違う |
| **configMap / secret / downwardAPI / projected** | 設定や機密、Pod の情報をファイルとして見せる（前の章） | 設定の注入 |
| **persistentVolumeClaim** | Pod より長く残る永続領域を、PVC 経由で使う | データの永続化 |
| **ephemeral（汎用の一時ボリューム）** | Pod と同じ寿命の PVC を自動で作る（`volumeClaimTemplate`） | Pod ごとの大きな一時領域 |
| **image** | OCI イメージの中身を読み取り専用でマウント（v1.36 で安定版） | モデル・設定ファイルの配布 |
| **nfs / iscsi / fc / csi** | 外部のストレージ | 共有ストレージ |

- `hostPath` の `type`：`""`（検査しない）・`Directory`・`DirectoryOrCreate`・`File`・`FileOrCreate`・`Socket` など。**`FileOrCreate` は親ディレクトリを作らない**。
- v1.37 では、**組み込み（in-tree）のクラウドディスクのドライバーは多くが削除済み**：`awsElasticBlockStore`・`azureDisk`（v1.27）、`cinder`（v1.26）、`gcePersistentDisk`（v1.28）、`azureFile`・`vsphereVolume`（v1.30）、`portworxVolume`（**v1.36**）など。これらは CSI ドライバーを入れて使う。現在 PV に使える組み込みは `csi`・`fc`・`hostPath`・`iscsi`・`local`・`nfs` と、非推奨の `flexVolume`。
- `emptyDir`／`hostPath` を使う Pod は**ノードを移ると中身を失う（または別物になる）**。永続化には PV を使う。

---

## 2. PersistentVolume と PersistentVolumeClaim

**PV（PersistentVolume）**はクラスターのストレージの実体（クラスター全体のリソース＝名前空間なし）。**PVC（PersistentVolumeClaim）**は、利用者の「これだけの容量とこのアクセス方法が欲しい」という**要求**（名前空間のリソース）。Pod は PVC を通して PV を使う。管理者がストレージを用意し、開発者が要求する、という役割分担。

```yaml
apiVersion: v1
kind: PersistentVolume
metadata:
  name: pv-nfs-1
spec:
  capacity:
    storage: 5Gi
  volumeMode: Filesystem
  accessModes:
  - ReadWriteMany
  persistentVolumeReclaimPolicy: Retain
  storageClassName: manual
  nfs:
    server: 192.0.2.20
    path: /exports/data
---
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: data-claim
  namespace: dev
spec:
  accessModes:
  - ReadWriteMany
  resources:
    requests:
      storage: 3Gi
  storageClassName: manual
---
apiVersion: v1
kind: Pod
metadata:
  name: db
  namespace: dev
spec:
  containers:
  - name: db
    image: postgres:17
    volumeMounts:
    - name: data
      mountPath: /var/lib/postgresql/data
  volumes:
  - name: data
    persistentVolumeClaim:
      claimName: data-claim
```

### 2.1 バインド（PVC と PV の結び付け）

PVC は次の条件をすべて満たす PV にバインドされる（**1対1の関係**）。

1. **容量**：PV の容量が PVC の要求**以上**。（要求 3Gi → PV 5Gi にバインドされうる。残りの 2Gi は他に使えない）
2. **アクセスモード**：PVC の要求するモードを、PV が**含む**。
3. **`storageClassName` が一致**。
4. **`volumeMode`** が一致（既定は `Filesystem`）。
5. PVC に `selector`（ラベル）があれば、それにも合う（クラスと AND）。

- 合う PV が無いと、PVC は **`Pending`** のまま。`kubectl describe pvc` の Events に理由が出る（`no persistent volumes available for this claim and no storage class is set` など）。
- PV の **`claimRef`** で特定の PVC 専用に予約できる。
- バインドされた PV は他の PVC には使えない（**PV と PVC は1対1**）。**PVC は名前空間のリソースなので、Pod は同じ名前空間の PVC しか参照できない**。

### 2.2 PV のフェーズ

| フェーズ | 意味 |
| --- | --- |
| `Available` | まだどの PVC にもバインドされていない |
| `Bound` | PVC にバインド済み |
| `Released` | PVC は削除されたが、**まだ再利用できない**（前の利用者のデータが残っている） |
| `Failed` | 自動の回収に失敗 |

PVC のフェーズは `Pending`・`Bound`・`Lost`（PV が消えた）。

### 2.3 削除の保護

**使用中の PVC は、削除しても Pod が使い終わるまで `Terminating` のまま**消えない（「使用中ストレージ保護」）。**バインドされた PV も同様**。Pod を先に消せば PVC が消える。

```bash
kubectl get pv,pvc -A
kubectl describe pv pv-nfs-1
kubectl describe pvc data-claim -n dev       # Status・Volume（結びついた PV）・Events
kubectl get pvc data-claim -n dev -o jsonpath='{.spec.volumeName}'
kubectl delete pvc data-claim -n dev
```

---

## 3. アクセスモード

PV と PVC が**一致するかを判断するための宣言**（強制ではない）。

| モード | 省略 | 意味 |
| --- | --- | --- |
| `ReadWriteOnce` | RWO | **1つのノード**から読み書きできる。同じノード上なら複数の Pod が使える |
| `ReadOnlyMany` | ROX | **複数のノード**から読み取り専用 |
| `ReadWriteMany` | RWX | **複数のノード**から読み書き |
| `ReadWriteOncePod` | RWOP | **1つの Pod だけ**が読み書き（クラスター全体で1つ。**CSI ボリュームのみ**。v1.29 で安定版） |

- **アクセスモードは「何が使えるか」の宣言で、書き込み保護を強制しない**。ROX の PV が必ず読み取り専用になるわけではない（強制するのは RWOP のように制約のあるモードだけ）。
- **ボリュームは同時に1つのモードでしかマウントできない**。
- ストレージの種類で対応するモードが違う：ブロックストレージ（クラウドのディスクなど）は通常 RWO。共有ファイルシステム（NFS・CephFS など）は RWX に対応する。
- `volumeMode`：`Filesystem`（既定。ディレクトリとしてマウント。空のブロックデバイスなら先にファイルシステムを作る）／`Block`（生のブロックデバイス。コンテナーでは `volumeDevices` の `devicePath`）。

> **引っかけ**：RWO は「1 **Pod**」ではなく「1 **ノード**」。同じノードの複数の Pod は同じ RWO ボリュームを使える（別ノードに置かれた Pod は使えず、`Multi-Attach` エラーになる）。1 Pod に限るなら RWOP。

---

## 4. 回収ポリシー（`persistentVolumeReclaimPolicy`）

**PVC が削除されたあと、PV と中のデータをどうするか**。

| ポリシー | PVC を削除すると | データ | 備考 |
| --- | --- | --- | --- |
| **Retain** | PV は `Released` になる（PV オブジェクトは残る） | **残る** | 他の PVC には**自動では再利用されない**。手動で後始末する |
| **Delete** | PV オブジェクトと、**外部の実体（クラウドのディスクなど）も削除** | **消える** | **動的プロビジョニングの既定**（StorageClass の `reclaimPolicy` の既定が `Delete`）。PV を手で作った場合の既定は `Retain` |
| **Recycle** | `rm -rf` でデータを消して `Available` に戻す | 消える | **非推奨**。動的プロビジョニングを使う |

- **`Retain` の PV を再利用する手順**：①PVC を削除（PV は `Released`）→ ②（必要ならデータを手動で退避・削除）→ ③PV の **`spec.claimRef` を削除**（`kubectl edit pv`）→ PV が `Available` に戻る → ④新しい PVC がバインドできる。
- **動的に作られた PV の回収ポリシーを変える**（誤って Delete のままにしないため）：

```bash
kubectl patch pv <PV 名> -p '{"spec":{"persistentVolumeReclaimPolicy":"Retain"}}'
kubectl get pv                                     # RECLAIM POLICY 列で確認
```

- 回収ポリシーは **PV の設定**（PVC ではない）。動的プロビジョニングでは、StorageClass の `reclaimPolicy` が PV に引き継がれる。
- **PV を削除しても外部の実体は残る**（`Retain` のとき）。PV の削除保護のファイナライザー（HonorPVReclaimPolicy）は v1.33 で安定版になり、**PV の `Delete` ポリシーが、PVC より先に PV が消された場合でも守られる**〔補足：詳細は公式を確認〕。

### Retain と Delete の比較

| 観点 | Retain | Delete |
| --- | --- | --- |
| PVC を消した後の PV | `Released` で残る | PV も消える |
| 外部ストレージの実体 | 残る | 消える |
| データの救出 | できる | できない |
| 後始末 | 手動 | 自動 |
| 向く場面 | 重要なデータ・手動で作った PV | 使い捨て・動的プロビジョニングの既定 |

---

## 5. StorageClass と動的プロビジョニング

**StorageClass は、ストレージの「種類（クラス）」を定義**する。PVC がクラスを指定すると、**PV を事前に作らなくても、PVC に応じて PV と外部の実体を自動で作る**（動的プロビジョニング）。

```yaml
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: fast
  annotations:
    storageclass.kubernetes.io/is-default-class: "true"   # 既定のクラスにする（クラスターで1つ）
provisioner: ebs.csi.aws.com            # プロビジョナー（CSI ドライバー名。ここは例）
parameters:
  type: gp3                              # プロビジョナー固有の設定
reclaimPolicy: Delete                    # 省略時も Delete。Retain にもできる
allowVolumeExpansion: true               # PVC の拡張を許可
volumeBindingMode: WaitForFirstConsumer  # 省略時は Immediate
mountOptions:
- noatime
```

```yaml
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: app-data
spec:
  accessModes:
  - ReadWriteOnce
  storageClassName: fast                 # クラスを指定。省略すると既定のクラス
  resources:
    requests:
      storage: 10Gi
```

| 項目 | 内容 |
| --- | --- |
| `provisioner` | 誰が PV を作るか。CSI ドライバーの名前（`<名前>.csi.<ベンダー>`）。`kubernetes.io/no-provisioner` は**動的プロビジョニングしない**（ローカルボリューム用） |
| `parameters` | プロビジョナー固有（ディスクの種類など。最大 512 個） |
| `reclaimPolicy` | 作られた PV の回収ポリシー（`Delete` が既定、`Retain` も可） |
| `allowVolumeExpansion` | `true` で、PVC の `resources.requests.storage` を増やして拡張できる |
| `volumeBindingMode` | **`Immediate`**（既定）：PVC を作った時点で PV を作ってバインド。**`WaitForFirstConsumer`**：**その PVC を使う Pod がスケジュールされるまで待つ** |
| `mountOptions` | PV に引き継がれるマウントオプション |

- **既定のクラス**：アノテーション `storageclass.kubernetes.io/is-default-class: "true"`。`storageClassName` を**書かなかった** PVC は既定のクラスで作られる（`DefaultStorageClass` アドミッションが有効なとき）。既定が複数あると最も新しいものが使われる。
- **`storageClassName: ""`（空文字）を明示**すると「クラス無しの PV にだけバインド」＝**既定のクラスを使わない**。**書かないのと空文字は別物**。
- **`WaitForFirstConsumer`** が必要な理由：ゾーンがあるストレージで、`Immediate` だと Pod の配置先と違うゾーンにボリュームが作られ、Pod が置けなくなる。Pod の制約（nodeSelector・アフィニティ・taint）を考慮してから作る。`local` ボリュームにも使う。**このモードの PVC は、Pod が使い始めるまで `Pending` のままで、これは正常**。
- **PV を手で作る静的な方式でも StorageClass を使える**：`storageClassName: manual` のように名前を合わせるだけ（プロビジョナーは不要）。
- クラスの `provisioner` などは**作成後に変更できない**ものが多い（作り直す）。

```yaml
# ローカルボリューム用の StorageClass と PV（動的プロビジョニングは無い）
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: local-storage
provisioner: kubernetes.io/no-provisioner
volumeBindingMode: WaitForFirstConsumer
---
apiVersion: v1
kind: PersistentVolume
metadata:
  name: local-pv-1
spec:
  capacity:
    storage: 100Gi
  volumeMode: Filesystem
  accessModes:
  - ReadWriteOnce
  persistentVolumeReclaimPolicy: Retain
  storageClassName: local-storage
  local:
    path: /mnt/disks/ssd1
  nodeAffinity:
    required:
      nodeSelectorTerms:
      - matchExpressions:
        - key: kubernetes.io/hostname
          operator: In
          values: ["worker-1"]
```

- `local` PV は**必ず `nodeAffinity` を持つ**。Pod はそのノードに配置される。ノードが落ちるとボリュームは使えなくなる。

### 5.1 コマンド

```bash
kubectl get storageclass                      # (default) の印が既定のクラス
kubectl describe storageclass fast
kubectl patch storageclass fast -p '{"metadata":{"annotations":{"storageclass.kubernetes.io/is-default-class":"true"}}}'
kubectl patch storageclass old -p '{"metadata":{"annotations":{"storageclass.kubernetes.io/is-default-class":"false"}}}'
kubectl get pvc -o wide
kubectl get events --sort-by=.lastTimestamp -n <ns>
```

---

## 6. CSI（Container Storage Interface）

- ストレージベンダーが**Kubernetes 本体を変えずに**ドライバーを提供するための標準インターフェース。動的プロビジョニング・アタッチ・マウント・拡張・スナップショットなどを担う。
- 構成〔補足〕：①**コントローラー**（Deployment）：外部プロビジョナー（external-provisioner）・アタッチャー・リサイザー・スナップショッターなどのサイドカーを含む ②**ノードプラグイン**（DaemonSet）：各ノードでマウントを行う。
- 確認：`kubectl get csidrivers`、`kubectl get csinodes`、`kubectl get pods -n kube-system | grep csi`。
- StorageClass の `provisioner` は CSI ドライバー名。**ドライバーが入っていないと PVC は `Pending` のまま**（Events に `waiting for a volume to be created, either by external provisioner "..." or manually`）。
- ReadWriteOncePod は CSI のボリュームのみ対応。

---

## 7. ボリュームの拡張

1. StorageClass が **`allowVolumeExpansion: true`**。
2. PVC の `spec.resources.requests.storage` を**増やす**（通常の縮小はできない〔補足〕。拡張に失敗したときに小さい値で再要求して回復する手順は公式に別にある）。

```bash
kubectl patch pvc app-data -p '{"spec":{"resources":{"requests":{"storage":"20Gi"}}}}'
kubectl get pvc app-data                                    # CAPACITY が増える
kubectl describe pvc app-data                               # Conditions: FileSystemResizePending など
```

- 新しい PV は作られず、**既存のボリュームがリサイズ**される。ファイルシステムの拡張は、**Pod がそのボリュームを使っているとき**（起動時、または対応する場合はオンライン）に行われる。
- 使用中の PVC の拡張は v1.24 で安定版。CSI のボリューム拡張も v1.24 で安定版で、ドライバーが対応している必要がある。
- ファイルシステムのリサイズは **XFS・Ext3・Ext4** のみ。
- **PV の容量を直接書き換えて PVC も合わせると、リサイズが起きない**（制御プレーンが「手動で拡張済み」と判断する）。

---

## 8. StatefulSet とストレージ

StatefulSet の **`volumeClaimTemplates`** は、Pod ごとに PVC を自動作成する（`<テンプレート名>-<StatefulSet 名>-<序数>`、例 `data-db-0`）。Pod が作り直されても**同じ PVC につながる**。

- 既定では、**StatefulSet を削除・縮小しても PVC は残る**（`persistentVolumeClaimRetentionPolicy` の `whenDeleted`・`whenScaled` の既定が `Retain`。`Delete` にもできる）。
- クラスは `volumeClaimTemplates[].spec.storageClassName` で指定（省略は既定のクラス）。

---

## 9. 実技の型と切り分け

| やりたいこと | 型 |
| --- | --- |
| 指定の容量・モードの PV を作る | PV の YAML（`capacity`・`accessModes`・`hostPath` か `local` か `nfs`・`storageClassName`・`persistentVolumeReclaimPolicy`） |
| PVC を作ってバインドさせる | PV と PVC の `storageClassName`・モード・容量を合わせる |
| Pod から使う | `volumes[].persistentVolumeClaim.claimName` ＋ `volumeMounts` |
| 動的に作らせる | StorageClass を作り、PVC の `storageClassName` に指定 |
| 既定のクラスを設定 | `kubectl patch storageclass ... is-default-class` |
| データを守る | PV の回収ポリシーを `Retain` に `kubectl patch` |

**PVC が Pending のとき**

| 原因 | 確認と対処 |
| --- | --- |
| 合う PV が無い（容量・モード・クラスが不一致） | `kubectl get pv` と `describe pvc`。クラス名・モード・容量を見比べる |
| `storageClassName` の誤字・存在しないクラス | `kubectl get sc` |
| `WaitForFirstConsumer`（Pod が無いだけ） | 正常。Pod を作ると進む |
| プロビジョナー（CSI ドライバー）が動いていない | `kubectl get pods -A \| grep csi`、ドライバーのログ |
| 既定のクラスが無いのにクラス未指定 | クラスを指定するか、既定を設定 |
| 名前空間の違い（PVC は Pod と同じ名前空間） | `-n` を確認 |
| ResourceQuota の `requests.storage` や `persistentvolumeclaims` の上限 | `kubectl describe quota -n <ns>` |

**Pod が `ContainerCreating` のまま止まる**：`describe pod` の Events の `FailedMount`／`FailedAttachVolume`（PVC が未バインド・`Multi-Attach`〔RWO を別ノードで使用中〕・NFS サーバーに届かない・マウントするパスや権限の誤り）。

---

## 10. まとめ：よく混同する点

| 比べるもの | 違い |
| --- | --- |
| PV と PVC | ストレージの実体（クラスター全体）／要求（名前空間）。1対1 |
| emptyDir と PVC | Pod の寿命／Pod より長い |
| RWO と RWOP | 1ノード／1 Pod |
| Retain と Delete | PV とデータを残す／消す。動的プロビジョニングの既定は Delete |
| `Released` と `Available` | 再利用不可（データが残る）／再利用できる（`claimRef` を消すと戻る） |
| `Immediate` と `WaitForFirstConsumer` | 即座にバインド／Pod の配置が決まるまで待つ |
| `storageClassName` を書かない／`""` | 既定のクラス／クラス無しの PV だけ |
| 静的プロビジョニングと動的 | PV を手で作る／StorageClass が自動で作る |
| hostPath と local | ノードのパスを直接／nodeAffinity でノードを知っている PV（hostPath の代わりに推奨） |

---

## 11. 事実 → URL（v1.37）

| 事実 | URL |
| --- | --- |
| PV と PVC（バインド・フェーズ・アクセスモード・回収ポリシー・拡張・使用中ストレージ保護・`storageClassName` の扱い・削除済みの in-tree ドライバー） | https://kubernetes.io/docs/concepts/storage/persistent-volumes/ |
| StorageClass（`provisioner`・`reclaimPolicy` の既定 `Delete`・`volumeBindingMode`・`allowVolumeExpansion`・`kubernetes.io/no-provisioner`・既定のクラス） | https://kubernetes.io/docs/concepts/storage/storage-classes/ |
| ボリュームの種類（emptyDir・hostPath の type・local・image・削除された種類） | https://kubernetes.io/docs/concepts/storage/volumes/ ・ https://kubernetes.io/docs/reference/storage/volume-types/ |
| 回収ポリシーの変更（`kubectl patch pv`） | https://kubernetes.io/docs/tasks/administer-cluster/change-pv-reclaim-policy/ |
| 動的プロビジョニング | https://kubernetes.io/docs/concepts/storage/dynamic-provisioning/ |
| ReadWriteOncePod は v1.29 で安定版・CSI のみ | https://kubernetes.io/docs/concepts/storage/persistent-volumes/#access-modes |
| image ボリュームは v1.36 で安定版、HonorPVReclaimPolicy は v1.33 で安定版 | https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/ |
| StatefulSet の `persistentVolumeClaimRetentionPolicy` の既定 `Retain` | v1.37.4 の OpenAPI 定義（`apps.v1.StatefulSetPersistentVolumeClaimRetentionPolicy`）、解説 https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/ |

〔補足〕を付けた点（HonorPVReclaimPolicy の詳細）はカードにしない。CSI の構成（サイドカーの名前など）は一般知識で、公式の CSI ドキュメント（kubernetes-csi.github.io）で確認すること〔補足〕。
