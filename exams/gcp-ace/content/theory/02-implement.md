---
title: クラウドソリューションの計画と実装（コンピュート・ストレージとデータ・ネットワーク・IaC）
order: 2
field: クラウドソリューションの計画と実装
desc: コンピュートの選択（Compute Engine・GKE・Cloud Run・Cloud Run functions）・VM の起動とディスク・マネージドインスタンスグループ・Spot VM・GKE の種類と配備・イベント駆動・データ製品とストレージ製品の選択・Cloud Storage のクラス・VPC とファイアウォール・VPN と Interconnect・ロードバランサー・Network Service Tiers・IaC
---

# クラウドソリューションの計画と実装（コンピュート・ストレージとデータ・ネットワーク・IaC）

この分野は試験ガイドで **約 30%** で、最も「どの製品をどう作るか」が問われる。判断の軸は3つ。**（1）管理を誰が持つか（自分か Google か）、（2）ワークロードの性質（常時／イベント／バッチ、ステートフルか）、（3）可用性の範囲（ゾーン・リージョン・グローバル）**。

| 試験ガイドの項目（言い換え） | 節 |
| --- | --- |
| 2.1 ワークロードに合ったコンピュートの選択（Compute Engine・GKE・Cloud Run・Cloud Run functions・Agent Runtime） | 1 |
| 2.1 コンピュートインスタンスの起動（可用性ポリシー・SSH 鍵） | 2 |
| 2.1 Compute Engine のストレージの選択（ゾーン PD・リージョン PD・Hyperdisk） | 3 |
| 2.1 インスタンステンプレートによる自動スケールのマネージドインスタンスグループ | 4 |
| 2.1 OS Login・VM Manager | 5 |
| 2.1 Spot VM・カスタムマシンタイプ | 6 |
| 2.1 kubectl の導入・GKE クラスタの構成（Autopilot・リージョン・プライベート）・コンテナの配備 | 7・8 |
| 2.1 サーバーレスへの配備とイベント処理（Pub/Sub・Cloud Storage の通知・Eventarc） | 9 |
| 2.1 GPU と TPU の使い分け | 10 |
| 2.2 データ製品の選択と配備（Cloud SQL・BigQuery・Firestore・Spanner・Bigtable・AlloyDB・Dataflow・Pub/Sub・Managed Service for Apache Kafka・Memorystore） | 11 |
| 2.2 ストレージ製品の選択（Cloud Storage・Filestore・NetApp Volumes・Managed Lustre）とストレージクラス | 12・13 |
| 2.2 データの読み込み・マルチリージョンの冗長性 | 14・15 |
| 2.3 VPC とサブネット（custom モード・Shared VPC・VPC Network Peering） | 16 |
| 2.3 VPC ファイアウォール規則・Cloud NGFW ポリシー・タグ／サービスアカウント | 17 |
| 2.3 ネットワーク接続（Cloud VPN・Peering・Interconnect）・ロードバランサー・Network Service Tiers | 18・19・20 |
| 2.4 IaC ツール・AI を使った計画と実装 | 21・22 |

---

## 1. コンピュートの選択（タスク2.1）

| 製品 | 管理の分担 | 向く用途 | 要点 |
| --- | --- | --- | --- |
| **Compute Engine**（VM） | OS・ミドルウェアは**利用者**。ホストは Google | 既存システムのそのまま移行・OS の細かい設定・特殊なソフト | 最も自由度が高く、管理も重い。IaaS |
| **GKE**（Kubernetes） | **Autopilot**ではノードも Google が管理。**Standard**ではノードは利用者 | 多数のコンテナ・マイクロサービス・Kubernetes の資産・ステートフルな構成 | クラスタ・Pod・Service を扱う |
| **Cloud Run** | **コンテナを渡すだけ**。サーバー管理なし | HTTP のサービス・API・ジョブ・コンテナ化済みのアプリ | リクエスト数に応じて自動スケール。**0 まで縮退できる**（最小インスタンスの既定は0） |
| **Cloud Run functions** | 関数のコードだけ | **イベントを受けて短い処理を実行**（Pub/Sub・Cloud Storage の変更など） | 関数単位。イベント駆動 |
| **App Engine**〔補足〕 | アプリのコードをプラットフォームに渡す | Web アプリ。試験ガイドの選択肢の例には挙がっていない | 古くからある PaaS |
| **Agent Runtime**（Gemini Enterprise Agent Platform 上） | AI エージェントの実行基盤 | AI エージェントを配備して動かす | 以前の名称は Vertex AI Agent Engine（ガイドの表記） |

> **引っかけ**：**「サーバー管理をしたくない」「トラフィックが無いときは費用を 0 にしたい」** → Cloud Run（コンテナ）または Cloud Run functions（関数）。**「既存の VM をそのまま」** → Compute Engine。**「Kubernetes の API・マニフェストを使う、多数のコンテナを動かす」** → GKE。

> **引っかけ**：「コンテナをサーバーレスで」＝ Cloud Run。**GKE Autopilot はノード管理が不要でも、Kubernetes のクラスタという概念は残る**。クラスタを意識したくないなら Cloud Run。

---

## 2. Compute Engine のインスタンスを起動する（タスク2.1）

基本の形：

```
gcloud compute instances create VM_NAME \
    --zone=ZONE --machine-type=MACHINE_TYPE
```

- **ゾーンリソース**：VM は1つのゾーンに作る。
- **可用性ポリシー**：ホストのメンテナンス時にどうするか（ライブマイグレーションで移す／停止する）と、障害時に**自動で再起動するか**を設定する。通常の VM は既定でライブマイグレーションと自動再起動を使う〔補足：フラグ名は `--maintenance-policy`・`--restart-on-failure` で、ドキュメントの該当ページでは確認していない〕。
- **SSH 鍵の入れ方**は2通り：（1）メタデータにユーザーが鍵を登録する、（2）**OS Login** で IAM に任せる（5 節）。**OS Login を使う VM では、メタデータの SSH 鍵は使えない**。
- **サービスアカウント**を VM に付ける（付けた権限で VM 上のアプリが API を呼ぶ）。詳細は分野4。
- ネットワークタグ（ファイアウォールの対象指定に使う）、外部 IP の有無などもここで決める。

---

## 3. Compute Engine のストレージ（タスク2.1）

| 種類 | 永続か | 特徴 |
| --- | --- | --- |
| **Persistent Disk（ゾーン）** | **永続**（VM を停止・削除してもデータは残る設定にできる） | ネットワーク接続のブロックストレージ。**性能は容量に比例** |
| **Persistent Disk（リージョン）** | 永続 | **2つのゾーンに同期レプリケーション**され、ゾーン障害に備える |
| **Hyperdisk** | 永続 | **性能を容量と独立して設定**できる。公式は最高性能が要るなら Hyperdisk を推奨 |
| **Local SSD** | **永続ではない** | VM 内蔵で最も高速。**VM を停止・中断・再起動するとデータが失われる**。ブートディスクにできない |

> **引っかけ**：「VM が止まってもデータを残したい」→ Persistent Disk／Hyperdisk。**Local SSD は一時領域**（キャッシュ・スクラッチ向け）。

> **引っかけ**：「ゾーン障害でも継続したい」＝**リージョン PD**（2ゾーンにレプリケート）。ただし VM 自体は別ゾーンで起動し直す設計も要る。

---

## 4. インスタンステンプレートと自動スケールの MIG（タスク2.1）

**マネージドインスタンスグループ（MIG）**は、**同一のインスタンステンプレート**から作った VM の集まり。

- **インスタンステンプレート**：マシンタイプ・ブートディスクのイメージ・ネットワーク・サービスアカウント・メタデータ（起動スクリプト）を定義した、VM の「型」。**作成後は変更できない**ので、変えるなら新しいテンプレートを作って MIG に適用する〔補足〕。
- **MIG が提供するもの**：自動スケール、**自動修復**（ヘルスチェックに失敗した VM を作り直す）、ロードバランサーとの連携、ローリングアップデート、複数ゾーンへの分散（リージョン MIG）。
- **オートスケーラー**：MIG にだけ使える。**スケールのシグナルを最低1つ**持つ。

| シグナル | 内容 |
| --- | --- |
| 平均 CPU 使用率 | 有効にすると既定で付く |
| HTTP ロードバランシングの処理容量 | LB の利用率に応じる |
| Cloud Monitoring のメトリクス | 独自・Pub/Sub のキュー長など |
| スケジュール | 時間帯で最小台数を指定。**1つのグループに最大128件** |

- **初期化期間**（旧称クールダウン）の既定は **60 秒**。起動直後の VM の指標をスケール判断に使わない時間。
- 最小・最大台数を決めてコストと可用性を制御する。**CPU・LB・Monitoring のシグナルでは 0 台にはできない**。

> **引っかけ**：「アプリが起動に時間がかかるのに増減を繰り返す」→ **初期化期間を実際の起動時間に合わせる**、スケールイン制御を設定する。

> **引っかけ**：**MIG と非マネージドのインスタンスグループ**（バラバラの VM の束）は別物。自動スケールと自動修復は**マネージド**のみ。

---

## 5. OS Login と VM Manager（タスク2.1）

**OS Login**：**IAM で SSH の権限を管理**する。鍵の登録・配布が不要で、Linux ユーザーが Google の ID にひも付く。ログインのたびに IAM の権限を確認するので、**権限を外せば即アクセス不可**になる。

| ロール | 内容 |
| --- | --- |
| `roles/compute.osLogin` | ログインできるが **sudo は不可** |
| `roles/compute.osAdminLogin` | ログインでき、**sudo も可** |

- インスタンス・フォルダ・組織のレベルで付与できる。**2段階認証（2FA）を要求する**こともできる。
- 有効化は、プロジェクトまたはインスタンスのメタデータ `enable-oslogin` を `TRUE` にする〔補足：メタデータ名は該当ページで確認していない〕。

**VM Manager**〔補足：ガイドは構成する対象として名前を挙げるのみ〕は、VM 群の **OS パッチ管理・インベントリ・構成管理**をまとめて行う機能群。VM 上のエージェント（OS Config エージェント）が前提で、OS パッチの適用を計画・自動化するときに使う。

---

## 6. Spot VM とカスタムマシンタイプ（タスク2.1）

### Spot VM

**余剰の容量を安く使うが、Google が必要に応じて停止（プリエンプト）できる**VM。

```
gcloud compute instances create VM_NAME \
    --provisioning-model=SPOT \
    --instance-termination-action=STOP|DELETE
```

- **終了時の動作（termination action）**：既定は **STOP**。`DELETE` なら VM を削除。
- **プリエンプションの通知**：0 秒（既定）または 120 秒を設定できる。
- **最大実行時間の制限は既定では無い**。
- **ライブマイグレーションも自動再起動もできない**。
- 向く用途：**中断してよいバッチ・耐障害な分散処理・CI**。向かない用途：停止できないサービス・状態を持つ単一 VM。

> **引っかけ**：「Spot VM は 24 時間で必ず止まる」は誤り（旧 Preemptible VM の制約）。**Spot VM には既定の最大実行時間が無い**。

### カスタムマシンタイプ

事前定義のマシンタイプに合わないとき、**vCPU とメモリの量を指定して作る**。必要な分だけ払うので、過剰な構成を避けられる〔補足：指定のフラグは `--custom-cpu`・`--custom-memory`〕。

---

## 7. GKE のクラスタと kubectl（タスク2.1）

### kubectl

- `kubectl` は Kubernetes のクラスタを操作する CLI。Google Cloud CLI の追加コンポーネントとして入れられる〔補足：`gcloud components install kubectl`〕。
- **クラスタへの接続情報を取得**（kubeconfig に認証情報を書く）：

```
gcloud container clusters get-credentials CLUSTER_NAME \
    --location=LOCATION --project=PROJECT_ID
```

### Autopilot と Standard

| | **Autopilot** | **Standard** |
| --- | --- | --- |
| ノード管理 | **Google が管理**。ノードを作る必要がない | 利用者がノードプールを管理 |
| 課金 | 汎用の Pod は **Pod 単位**（要求したリソース） | ノード単位 |
| 作成 | `gcloud container clusters create-auto` | `gcloud container clusters create` |
| 自由度 | 制約がある（ノードへの直接操作は不可） | 高い（特殊なハード・ノードの設定など） |

```
gcloud container clusters create-auto CLUSTER_NAME \
    --location=REGION --project=PROJECT_ID
```

- 新しい Autopilot クラスタは**リージョンクラスタ**で、公開 IP を持つ構成が既定。
- **ゾーンクラスタ**：コントロールプレーンが1ゾーンだけ。**リージョンクラスタ**：コントロールプレーンとノードを複数のゾーンに分散し、**ゾーン障害に強い**〔補足〕。本番はリージョンが基本。
- **プライベートクラスタ**：ノードが**内部 IP のみ**を持ち、インターネットから直接到達できない。外へ出る通信は Cloud NAT などで構成する。
- Autopilot の Pod は、**リソース要求（requests）で課金とスケジュールが決まる**ので、requests を適切に書く（分野3）。

> **引っかけ**：「ノードの管理・パッチ・サイズを考えたくない Kubernetes」→ **Autopilot**。「GPU の特殊な構成・DaemonSet の特権的な利用」など細かい制御 → Standard。

---

## 8. コンテナアプリを GKE に配備する（タスク2.1）

流れ：（1）イメージを作って **Artifact Registry** に置く → （2）クラスタに `kubectl` で接続 → （3）**Deployment** のマニフェストを適用 → （4）**Service** で公開。

```
kubectl apply -f deployment.yaml
kubectl expose deployment NAME --type=LoadBalancer --port=80
kubectl get pods
```

- **Deployment**：Pod の数と更新を管理（ステートレス向き）。**Service**：Pod への安定した入口（ClusterIP／LoadBalancer など）。**StatefulSet**：順序と永続ストレージを持つステートフル向け。
- GKE が Artifact Registry からイメージを取れるように、**ノードのサービスアカウント**に読み取りの権限を付ける（分野3）。

---

## 9. サーバーレスへの配備とイベント処理（タスク2.1）

### Cloud Run

```
gcloud run deploy SERVICE --image IMAGE_URL --region REGION
gcloud run deploy SERVICE --source .
```

- イメージ（`--image`）、または**ソースコードから**（`--source`、省略時もソースから配備を試みる）配備する。
- **設定を変えるたびに新しい revision（リビジョン）が作られる**。リビジョンは不変。
- 公開するかは `--allow-unauthenticated`（`allUsers` に Cloud Run Invoker を付与）か `--no-allow-unauthenticated`。**既定は認証が要る**〔補足：既定の細かな動作はドキュメントでは「両方省略すると選択を求められる」〕。
- リクエストあたりの**同時実行数の既定は 80**。

### Cloud Run functions

- **関数のコードを書き、トリガー（HTTP やイベント）を指定**して配備する。2世代目の関数は Cloud Run 上で動く〔補足〕。以前の名称は Cloud Functions〔補足〕。

### Google Cloud のイベントを処理する

| イベントの出どころ | 仕組み |
| --- | --- |
| **Pub/Sub のメッセージ** | トピックにメッセージが来たら関数／サービスを起動 |
| **Cloud Storage のオブジェクト変更** | バケットの変更通知（作成・削除など）をトリガーにする |
| **Eventarc** | イベントをソースから宛先へ**ルーティングするマネージドサービス**。ソースは Google Cloud のサービス（Cloud Audit Logs 経由）・直接の発行者・サードパーティ。宛先は Cloud Run・GKE・Workflows。イベントは **CloudEvents 形式**で届く |

> **引っかけ**：「バケットに画像が置かれたらサムネイルを作る」→ **Cloud Storage のイベント → Cloud Run functions**（または Eventarc 経由で Cloud Run）。ポーリングする VM を常駐させるのは過剰。

---

## 10. GPU と TPU（タスク2.1）

| | GPU | TPU |
| --- | --- | --- |
| 位置づけ | 汎用の並列計算。**画像処理・学習・推論・HPC** | Google 設計の **機械学習専用**アクセラレータ |
| 向く用途 | 幅広い ML フレームワーク・グラフィックス・科学計算 | 大規模な行列演算中心の ML（対応するフレームワークが前提） |

- 判断の型：**グラフィックスや汎用の計算 → GPU**。**大規模な ML の学習／推論で TPU 対応のワークロード → TPU**。
- GPU は VM（対応するマシンタイプ）や GKE のノードにアタッチして使う（分野3）。GPU を付けた VM は**ライブマイグレーションできない**ことが多く、メンテナンス時は停止になる〔補足〕。

---

## 11. データ製品の選択（タスク2.2）

| 製品 | 種類 | 向く用途 |
| --- | --- | --- |
| **Cloud SQL** | **リレーショナル**（MySQL・PostgreSQL・SQL Server のマネージド） | 一般的な業務アプリ。従来の RDB の移行 |
| **AlloyDB for PostgreSQL** | リレーショナル（PostgreSQL 互換） | **要求の厳しいトランザクション**向け |
| **Spanner** | リレーショナル（**グローバルにスケール**） | ミッションクリティカルで、**水平スケールと強い整合性**が要る |
| **Bigtable** | **NoSQL ワイドカラム** | 数 TB〜PB の大量データ・低遅延・時系列・IoT |
| **Firestore** | **NoSQL ドキュメント** | モバイル／Web アプリのバックエンド |
| **BigQuery** | **データウェアハウス**（分析） | 大規模な SQL 分析・BI・ML。**トランザクション処理には不向き** |
| **Memorystore** | **インメモリ**（Redis・Valkey・Memcached など） | キャッシュ・セッション・低遅延 |
| **Pub/Sub** | **メッセージング** | 非同期のイベント配信・疎結合 |
| **Dataflow** | データ処理（**Apache Beam** のストリーム／バッチ） | ETL・ストリーム処理 |
| **Managed Service for Apache Kafka** | Kafka のマネージド | 既存の Kafka アプリの移行 |

> **引っかけ**：（1）**分析（集計・全表スキャン）は BigQuery、トランザクションは Cloud SQL／Spanner**。（2）**リージョンをまたぐ一貫したトランザクションが必須で RDB** → Spanner。（3）**キーでの高速な大量の読み書き・時系列** → Bigtable（SQL の結合は苦手）。（4）**モバイルアプリのドキュメント** → Firestore。（5）**キャッシュ** → Memorystore。

> **引っかけ**：Cloud SQL の**高可用性（HA）構成はリージョン構成**で、主系とスタンバイを別ゾーンに置き、**同期レプリケーション**で自動フェイルオーバーする。**スタンバイは読み取りに使えない**。読み取りの負荷分散は**リードレプリカ**（別のインスタンス）。HA とリードレプリカは別物。

---

## 12. ストレージ製品の選択（タスク2.2）

| 製品 | 種類 | 向く用途 |
| --- | --- | --- |
| **Cloud Storage** | **オブジェクト**ストレージ | 画像・動画・バックアップ・データレイク。HTTP で扱う |
| **Filestore** | **ファイル**（NFS）共有 | 複数の VM／コンテナが同じファイルシステムをマウント |
| **NetApp Volumes** | マネージドの NetApp 系ファイルストレージ | NetApp の機能を使う既存のファイル共有〔補足〕 |
| **Managed Lustre** | 並列ファイルシステム | **HPC・AI の学習**など高スループットが必要な処理〔補足〕 |
| **Persistent Disk／Hyperdisk** | ブロック | VM のディスク（3 節） |

---

## 13. Cloud Storage のストレージクラス（タスク2.2）

| クラス | **最小保管期間** | アクセスの目安 |
| --- | --- | --- |
| **Standard** | なし | 頻繁にアクセス（ホットデータ） |
| **Nearline** | **30 日** | 平均して月に1回以下 |
| **Coldline** | **90 日** | 四半期に1回以下 |
| **Archive** | **365 日** | 年に1回未満 |

- **最小保管期間より早く削除・変更しても、残りの期間分が課金される**（早期削除）。
- **Autoclass**：バケットで有効にすると、**アクセスの状況に応じてオブジェクトのクラスを自動で移す**。
- ロケーションの種類：**リージョン／デュアルリージョン／マルチリージョン**（14 節）。
- コマンド：`gcloud storage buckets create gs://BUCKET --location=LOCATION`、クラスの指定は `--default-storage-class`〔補足：フラグ名はリファレンスで確認していない〕。

> **引っかけ**：「アクセス頻度が不明・変動する」→ **Autoclass**。「年1回あるかないかの監査ログを長期保管」→ **Archive**。ただし Archive も**取り出しは即時**（ミリ秒でアクセスできる）〔補足〕。

---

## 14. データの読み込み（タスク2.2）

| 方法 | 使いどころ |
| --- | --- |
| **コマンドラインでのアップロード** | `gcloud storage cp ./local gs://BUCKET/`（旧来は `gsutil cp`）。少量・手動 |
| **Cloud Storage から読み込む** | BigQuery のロードジョブ・Cloud SQL のインポート・Dataflow など。**まず Cloud Storage に置いてから**取り込む形が基本 |
| **Storage Transfer Service** | **大量・定期・他クラウド（S3 など）やオンプレからの転送**を、マネージドで行う〔補足〕 |

> **引っかけ**：数 TB の S3 のデータを定期的に Cloud Storage へ → コマンドを手で叩くのではなく **Storage Transfer Service**。

---

## 15. マルチリージョンの冗長性（タスク2.2）

- **Cloud Storage**：マルチリージョンまたはデュアルリージョンのバケットは、**複数のリージョンに冗長に保持**する（リージョンの障害に強い）。**場所はバケット作成時に決める**。
- **Cloud SQL**：HA は**同一リージョン内の別ゾーン**。**リージョンの障害に備えるなら、別リージョンのリードレプリカ**（昇格して使う）や、バックアップのコピー。
- **Spanner**：マルチリージョン構成にすると、リージョン障害を超えて可用性を保てる。
- **BigQuery**：データセットの場所（リージョン／マルチリージョン）を作成時に選ぶ。
- **スナップショット**はグローバルリソースで、マルチリージョンの保存場所を選べる（分野3）。
- 基本方針：**可用性の範囲（ゾーン→リージョン→マルチリージョン）が広がるほど、コストと遅延が増える**。要件の範囲に合わせる。

---

## 16. VPC とサブネット（タスク2.3）

- **VPC ネットワークはグローバル**、**サブネットはリージョン**。1つのサブネットは複数のゾーンにまたがれる。
- **auto モード**：各リージョンにサブネットが自動で作られる。**custom モード**：最初はサブネットが無い。本番は custom が基本。
- **サブネットの最初の2つと最後の2つの IPv4 アドレスは予約**（計4つ）。

```
gcloud compute networks create NETWORK --subnet-mode=custom
gcloud compute networks subnets create SUBNET \
    --network=NETWORK --range=10.1.2.0/24 --region=REGION
```

### 複数プロジェクトの接続

| | **Shared VPC** | **VPC Network Peering** |
| --- | --- | --- |
| 構成 | **ホストプロジェクト**の VPC を**サービスプロジェクト**が共有 | 2つの VPC を**対等に**接続 |
| 前提 | **同じ組織**内 | **別プロジェクト・別組織**でも可 |
| 管理 | ネットワークは**ホストで一元管理**。Shared VPC 管理者が接続 | **双方が**ピアリングを設定する |
| IP 範囲 | 1つのネットワークなので重ならない | **サブネットの IP 範囲が重なってはならない** |
| 推移的か | – | **推移的ではない**（A–B、B–C があっても A と C は通じない） |

- Shared VPC：サービスプロジェクトは**ただ1つのホストにだけ**接続できる。サブネット単位で `compute.networkUser` を付ければ、使えるサブネットを限定できる。
- Peering は**内部 IP でのやり取り**で、性能は同一ネットワーク内に近い。

> **引っかけ**：「ネットワークを部門のセキュリティ担当が一元管理し、各プロジェクトが使うだけ」→ **Shared VPC**。「別会社の VPC と内部 IP で接続したい」→ **Peering**（IP が重ならないこと）。

---

## 17. ファイアウォール規則と Cloud NGFW ポリシー（タスク2.3）

### VPC ファイアウォール規則

- **暗黙のルール**：**ingress は拒否、egress は許可**（すべての VPC に存在し、削除できない）。
- **優先度**：**0〜65535、既定 1000。数値が小さいほど優先**。
- **ステートフル**：許可した接続の戻りの通信は自動で許可される。
- **ターゲット**：省略すると VPC の全インスタンス。**ネットワークタグ**または**サービスアカウント**で指定できる。**ターゲットのサービスアカウントとネットワークタグを、同じ規則で一緒には使えない**。
- 規則の要素：**方向（ingress／egress）・アクション（allow／deny）・優先度・ターゲット・ソースまたは宛先・プロトコルとポート**。
- `default` ネットワークの事前設定の規則（優先度 65534）：`default-allow-internal`・`default-allow-ssh`（TCP 22）・`default-allow-rdp`（TCP 3389）・`default-allow-icmp`。

```
gcloud compute firewall-rules create RULE_NAME --network=NETWORK \
    --direction=INGRESS --action=ALLOW --rules=tcp:80,tcp:443 \
    --source-ranges=0.0.0.0/0 --target-tags=web --priority=1000
```
〔補足：このコマンドのフラグはリファレンスで逐一は確認していない。ドキュメントの規則の要素と対応する名前〕

### Cloud NGFW のポリシー

- **ポリシーの種類**：**階層型**（組織・フォルダに付けて多数の VPC に適用）、**グローバルネットワークポリシー**、**リージョンネットワークポリシー**。VPC ファイアウォール規則と併用できる。
- **タグ**：従来の**ネットワークタグ**はインスタンスの名前付けにすぎず、誰でも付け替えられる。**セキュアタグ**（リソースマネージャのタグ）は **IAM で付与を制御できる**ので、ポリシーの対象に使うと安全〔補足：ガイドは「セキュアタグ」とサービスアカウントをルールで使うことを挙げる〕。
- **サービスアカウント**をターゲットにすると、VM ではなく**その ID を持つ VM** に規則が効く。

> **引っかけ**：「ネットワークタグを付けるだけで通信が通る」の危険性 → **誰でもタグを付けられるので、厳密にはセキュアタグかサービスアカウント**。

> **引っかけ**：「特定の VM だけ外部からの SSH を許す」→ 優先度の小さい許可規則を作る。**優先度が同じなら deny が allow に勝つ**〔補足〕。

---

## 18. ネットワーク接続（タスク2.3）

| 方式 | 経路 | 特徴 |
| --- | --- | --- |
| **Cloud VPN** | **公衆インターネット上の暗号化トンネル** | 手軽・低コスト。**HA VPN** は最大 99.99% の SLA（構成による）。BGP（Cloud Router）で動的ルーティング。**Classic VPN** は静的ルーティングのみで 99.9% |
| **Dedicated Interconnect** | **専用の物理接続**（公衆インターネットを通らない） | 高帯域・低遅延。コロケーション施設で Google に接続 |
| **Partner Interconnect** | **サービスプロバイダー経由**（インターネットを通らない） | 施設に出向けないとき。VLAN アタッチメントは 50 Mbps〜50 Gbps |
| **VPC Network Peering** | 内部 IP で Google Cloud の VPC 同士 | 16 節 |

> **引っかけ**：「オンプレとの接続で**インターネットを通したくない**・帯域を確保したい」→ **Interconnect**。「**すぐに、安く、暗号化して**つなぎたい」→ Cloud VPN。HA VPN は**インターフェースが2つ**で、2本のトンネルで冗長にして初めて SLA の対象になる。

---

## 19. ロードバランサーの選択（タスク2.3）

大きく **Application Load Balancer（L7・HTTP/HTTPS）** と **Network Load Balancer（L4）**。Network は**プロキシ型**と**パススルー型**に分かれる。

| 種類 | 層 | プロトコル | 範囲 | 要点 |
| --- | --- | --- | --- | --- |
| **外部 Application LB（グローバル）** | L7 | HTTP/HTTPS | **複数リージョンのバックエンド** | Premium Tier。URL マップでパスやホストによる振り分け。世界中のユーザー向け Web |
| 外部 Application LB（リージョン） | L7 | HTTP/HTTPS | 1リージョン | Premium または Standard |
| **内部 Application LB** | L7 | HTTP/HTTPS | リージョン（クロスリージョン版もある） | VPC 内部のマイクロサービス |
| **プロキシ型 Network LB** | L4 | **TCP**（SSL オフロードあり／なし） | グローバル／リージョン | TCP を終端する |
| **パススルー型 Network LB（外部）** | L4 | **TCP・UDP・ESP・GRE・ICMP** | リージョン | **クライアントの送信元 IP をそのまま保持**。UDP が必要ならこれ |
| **パススルー型 Network LB（内部）** | L4 | 複数の IP プロトコル | リージョン | 内部向け L4 |

- **判断の型**：HTTP(S) で**パスやヘッダーによる振り分け・CDN・WAF（Cloud Armor）** → Application。**UDP・非 HTTP のプロトコル・送信元 IP の保持・DSR** → パススルー Network。**TCP のプロキシ・SSL 終端** → プロキシ Network。
- バックエンドは**インスタンスグループ・NEG**など。ヘルスチェックで正常なバックエンドにだけ送る。

> **引っかけ**：「HTTPS のサイトを世界中に、単一の IP アドレスで」→ **グローバル外部 Application LB（Premium Tier）**。「ゲームの UDP」→ パススルー Network LB。

---

## 20. Network Service Tiers（タスク2.3）

| | **Premium Tier**（既定） | **Standard Tier** |
| --- | --- | --- |
| 経路 | ユーザーに**最も近い Google のエッジ（PoP）で Google のネットワークに入る** | **インターネット経由**で届く（ISP・トランジットに依存） |
| 範囲 | グローバル | **リージョン単位のみ** |
| グローバル LB | 使える | **使えない**（グローバル外部 Application／プロキシ Network LB は非対応） |
| 方針 | 性能・信頼性 | **コスト優先** |

> **引っかけ**：「コストを抑えたい、単一リージョンで、遅延は重要でない」→ Standard Tier。「世界中のユーザー・グローバル LB」→ Premium。**迷ったら Premium（既定）**。

---

## 21. Infrastructure as Code（タスク2.4）

| ツール | 位置づけ |
| --- | --- |
| **Terraform** | 宣言的な IaC の標準的ツール。複数クラウドに対応。状態（state）を管理し、`plan` で差分を確認して `apply` する |
| **Config Connector** | **Kubernetes のカスタムリソースとして** Google Cloud のリソースを宣言・管理する（GKE 上で動かす） |
| **Helm** | **Kubernetes のアプリのパッケージ管理**（チャート）。Google Cloud のリソースそのものを作るツールではない |
| **Fabric FAST** | Google Cloud の**組織の土台**（階層・ネットワーク・セキュリティ）を Terraform で構築するためのフレームワーク〔補足：ガイドは名前のみ〕 |

- IaC の利点：**再現性・レビュー・差分の追跡・環境の複製**。Console の手作業よりも本番で推奨される。

> **引っかけ**：「Kubernetes のアプリを再利用可能な形で配布したい」→ Helm。「Google Cloud のリソース（バケット・DB）を Kubernetes のマニフェストで管理したい」→ Config Connector。

---

## 22. AI を使った計画と実装（タスク2.4）

ガイドが挙げる名称は、**Gemini CLI**・**Google Antigravity**・**Gemini Cloud Assist**・**Application Design Center**。

- いずれも、**設計・コード・構成の作成と調査を AI が支援する**ツールとして位置づける〔補足：具体的な機能はプロダクトの更新で変わりやすく、試験ガイドは名称のみ列挙〕。
- 試験で問われるのは「どのツールの機能を暗記するか」より、**AI が出力した構成やコマンドを人が確認して実行する**という運用の基本（最小権限・差分の確認・IaC への取り込み）。
- Application Design Center は、アプリのアーキテクチャを設計し、IaC（Terraform）として出力する流れで使う〔補足〕。

---

## 23. 判断の型（まとめ）

| 状況 | まず疑う答え |
| --- | --- |
| 既存 VM をそのまま移行 | **Compute Engine** |
| サーバー管理なしでコンテナの Web/API | **Cloud Run** |
| イベントを受けて短い処理 | **Cloud Run functions**（トリガーは Pub/Sub・Cloud Storage・Eventarc） |
| Kubernetes を使いたいがノード管理は嫌 | **GKE Autopilot** |
| 中断してよいバッチを安く | **Spot VM** |
| VM の負荷で台数を増減 | **MIG＋オートスケーラー（インスタンステンプレート）** |
| VM が止まってもデータを残す／ゾーン障害対応 | Persistent Disk／**リージョン PD** |
| SSH の権限を IAM で管理 | **OS Login** |
| 大規模な SQL 分析 | **BigQuery** |
| グローバルな RDB・強い整合性 | **Spanner** |
| 大量の時系列・低遅延 | **Bigtable** |
| モバイル用ドキュメント DB | **Firestore** |
| キャッシュ | **Memorystore** |
| 長期に年1回未満の保管 | **Cloud Storage Archive**（アクセス不明は Autoclass） |
| S3 から Cloud Storage へ定期転送 | **Storage Transfer Service** |
| ネットワークを中央管理し、プロジェクトが利用 | **Shared VPC** |
| 別プロジェクト／別組織の VPC と接続 | **VPC Network Peering**（IP 重複不可・非推移的） |
| オンプレとインターネット経由せず接続 | **Interconnect** |
| 手軽・安価・暗号化の接続 | **Cloud VPN（HA VPN）** |
| グローバルな HTTPS | **グローバル外部 Application LB（Premium）** |
| UDP・送信元 IP の保持 | **パススルー型 Network LB** |
| リソースをコードで再現 | **Terraform** |
