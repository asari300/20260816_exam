---
title: リソースの監視と保守（Azure Monitor・アラート・Network Watcher・Azure Backup・Site Recovery）
order: 5
field: リソースの監視と保守
desc: Azure Monitor のメトリックとログ・診断設定・Log Analytics ワークスペースとクエリ・アラートルールとアクショングループとアラート処理ルール・VM／ストレージ／ネットワークの Insights・Network Watcher と接続モニター・Recovery Services コンテナーと Backup コンテナー・バックアップポリシー・復元・Site Recovery とフェールオーバー・バックアップのレポートとアラート
---

# リソースの監視と保守（Azure Monitor・アラート・Network Watcher・Azure Backup・Site Recovery）

この分野は学習ガイドで **10〜15%**（このリポジトリの weight は中央値の 12.5%）。出題の中心は「**どのデータをどこに集めるか**（メトリックかログか、診断設定の宛先）」「**アラートの構成要素**（ルール・アクショングループ・処理ルール）」「**Azure Backup と Site Recovery の使い分け**」。

| 学習ガイドの項目（言い換え） | 節 |
| --- | --- |
| Azure Monitor のメトリックを解釈する | 2 |
| Azure Monitor のログの設定を構成する | 3・4 |
| Azure Monitor のログをクエリ・分析する | 5 |
| アラートルール・アクショングループ・アラート処理ルールを設定する | 6・7 |
| Insights（VM・ストレージ・ネットワーク）で監視を構成・解釈する | 8 |
| Network Watcher と接続モニターを使う | 9 |
| Recovery Services コンテナーを作成する | 10 |
| Backup コンテナーを作成する | 10 |
| バックアップポリシーを作成・構成する | 11 |
| Azure Backup でバックアップと復元を行う | 12 |
| Azure リソースに対して Site Recovery を構成する | 14 |
| Site Recovery でセカンダリリージョンへフェールオーバーする | 14 |
| バックアップのレポートとアラートを構成・解釈する | 13 |

---

## 1. Azure Monitor の全体像

| データの種類 | 内容 | 保存先 | 主な用途 |
| --- | --- | --- | --- |
| **メトリック** | 数値の**時系列**（1分ごとが基本）。軽量でほぼリアルタイム | メトリックのデータベース | グラフ・近い時間のアラート |
| **ログ** | 構造化・非構造化のイベント。**クエリで分析** | **Log Analytics ワークスペース** | 原因調査・傾向分析 |
| **アクティビティログ** | サブスクリプションの**管理操作**（コントロールプレーン）の記録 | プラットフォーム（90 日） | 「誰がいつ何を変えたか」 |
| **リソースログ** | リソースの**内部の動作**（データプレーンなど） | **診断設定を作って**送る | 詳細な診断 |

- **プラットフォームのメトリックとアクティビティログは、自動で収集される**。**リソースログは既定では収集されず、診断設定が要る**。
- VM の**ゲスト OS**（内部のメトリック・ログ）には、**Azure Monitor Agent（AMA）** と**データ収集規則（DCR）** が要る。

---

## 2. メトリック（タスク：メトリックを解釈する）

- **保持期間**：プラットフォームメトリックとカスタムメトリックは **93 日**。1つのメトリックチャートで照会できるのは**最大 30 日分**。
- **ディメンション**（名前と値のペア）で分割・フィルターできる。ディメンションの名前と値は**大文字小文字を区別しない**。
- **メトリックスエクスプローラー**でグラフを作る。〔補足：集計の種類（Sum・Avg・Min・Max・Count）と「粒度（time granularity）」の設定は、今回のページ調査では確認していない〕
- 例：VM の `Percentage CPU`、ストレージの `Transactions`・`Used capacity`。
- 近い期間の傾向と**アラート**にはメトリック、**詳細の調査**にはログ、と使い分ける。

> **引っかけ**：VM の**メモリ使用率**は、ホストが見える**プラットフォームメトリックには含まれない**。ゲスト OS の情報は **AMA ＋ DCR** で収集する。

---

## 3. 診断設定（タスク：ログの設定を構成する）

- **診断設定**で、リソースのリソースログとメトリックを**宛先**へ送る。

| 宛先 | 用途 |
| --- | --- |
| **Log Analytics ワークスペース** | クエリ・アラート・分析 |
| **ストレージアカウント** | 長期保存・アーカイブ |
| **Event Hubs** | 外部システム（SIEM など）への転送 |
| **パートナー ソリューション** | 外部の監視ツール |

- **1つのリソースに診断設定は最大 5 つ**。1つの設定には、**宛先の種類ごとに1つまで**。
- ストレージアカウントと Event Hubs は、リージョナルなリソースと**同じリージョン**にあること。Premium のストレージアカウントは宛先にできない。
- ログのカテゴリグループ：`allLogs`・`audit`。データが流れ始めるまで**約 90 分**かかることがある。
- **アクティビティログ**は、診断設定で Log Analytics などに送ると、90 日を超えて保持できる（最大 12 年）。

```bash
az monitor diagnostic-settings create --name diag1 --resource <リソースID> \
  --workspace <ワークスペースID> \
  --logs '[{"category":"AuditEvent","enabled":true}]' \
  --metrics '[{"category":"AllMetrics","enabled":true}]'
# アクティビティログ
az monitor diagnostic-settings subscription create ...
```

### 3.1 エージェントとデータ収集規則

- **Log Analytics エージェント（MMA／OMS）は 2024-08-31 に廃止**された。後継が **Azure Monitor Agent（AMA）** で、**データ収集規則（DCR）** で何を収集して**どこへ送るか**を定義し、**DCR の関連付け**で VM とひも付ける（Azure Policy で大規模に展開もできる）。
- 〔補足：Windows の診断拡張機能（WAD）の廃止日は、今回確認していない〕

> **引っかけ**：リソースログを Log Analytics で見たい → **診断設定を作る**のが先。作らなければ、そもそも収集されていない。
>
> **引っかけ**：診断設定の宛先に**ストレージアカウント**を選ぶなら、リソースと**同じリージョン**でないといけない。

---

## 4. Log Analytics ワークスペースと保持期間

- **既定の保持期間は全テーブルで 30 日**（`Usage` と `AzureActivity` と Application Insights のテーブルは **90 日**まで無料）。
- **対話型の保持（Analytics）は最大 730 日（2 年）**。**合計の保持（長期保持を含む）は最大 12 年（4,383 日）**。
- 設定：ワークスペース全体、またはテーブル単位。

```bash
az monitor log-analytics workspace create --resource-group rg-mon --workspace-name law1
az monitor log-analytics workspace update --resource-group rg-mon --workspace-name law1 --retention-time 90
az monitor log-analytics workspace table update --resource-group rg-mon --workspace-name law1 \
  --name Syslog --retention-time 30 --total-retention-time 730
```

### 4.1 テーブルのプラン

| プラン | 要点（ドキュメントの記載） |
| --- | --- |
| **Analytics** | 完全なアラートと Insights に対応 |
| **Basic** | **単純なログ検索アラート**のみ。対話型でクエリできるのは**固定の 30 日** |
| **Auxiliary／Lake** | アラート・エクスポート・復元は無し。クエリは遅い。保持の全期間でクエリ可 |

### 4.2 ワークスペースのアクセスモード

| モード | 見えるもの |
| --- | --- |
| **ワークスペースコンテキスト** | 権限のある**ワークスペース内のすべてのテーブル** |
| **リソースコンテキスト** | **自分がアクセス権を持つリソースのログだけ**（リソースのメニューの「ログ」から） |

アクセス制御の設定は「ワークスペースの権限を要求」または「リソースまたはワークスペースの権限を使用」。

---

## 5. ログのクエリ（タスク：Kusto 照会言語 KQL）

**KQL**（Kusto Query Language）は、**テーブル名から始めて `|` でつなぐ**。

```kusto
Heartbeat
| where TimeGenerated > ago(1h)
| summarize count() by Computer
| order by count_ desc
```

| 演算子 | 意味 |
| --- | --- |
| `where` | 行の絞り込み |
| `project` | 列の選択 |
| `extend` | 計算列の追加 |
| `summarize ... by` | 集計（`count()`・`avg()`・`max()`・`bin()` など） |
| `order by` | 並べ替え |
| `take`／`limit` | 件数の制限 |
| `render` | グラフ化 |
| `join` | テーブルの結合 |

- よく使うテーブル：`Heartbeat`（エージェントの生存）、`Perf`（パフォーマンスカウンター）、`Syslog`・`Event`（OS ログ）、`AzureActivity`（アクティビティログ）、`AzureDiagnostics`・リソース固有のテーブル（診断設定の宛先）。
- 〔補足：KQL の演算子の一覧と上のテーブル名は、標準的な知識で、今回のドキュメントページでは確認していない。試験では「`where` で絞り、`summarize` で集計する」程度の読解が中心〕
- クエリは **Log Analytics ワークスペースの「ログ」**、またはリソースのメニューの「ログ」から実行する。クエリから**アラートルール**も作れる（6 節）。

---

## 6. アラート（タスク：アラートルールを設定する）

### 6.1 アラートの種類

| 種類 | 何を見るか | 状態 |
| --- | --- | --- |
| **メトリックアラート** | メトリックのしきい値（**動的しきい値**も可） | 〔補足：ステートフルかどうかは「自動解決」の設定に依る。ドキュメント間で記述が揺れており、**明示的に設定**する〕 |
| **ログ検索アラート** | ログのクエリ結果 | **ステートフルにもステートレスにも**できる |
| **アクティビティログアラート**（Service Health・Resource Health を含む） | サブスクリプションの管理操作、サービス正常性 | **ステートレス**（自動解決しない） |
| スマート検出・Prometheus | アプリの異常検出・Prometheus のメトリック | — |

- ルールの構成：**スコープ**（対象）＋**条件**（シグナルと閾値）＋**アクション**（アクショングループ）＋**詳細**（**重大度**：0（重大）〜4（詳細）、ルール名）。
- **評価の頻度**と**ルックバック（集計期間）**：例「1分ごとに評価し、過去5分を見る」。
- **複数リソース**を1ルールで監視できる（**同じ種類・同じリージョン**のリソース。VM のゲストメトリックなどは非対応）。
- 上限：メトリックアラートルール 5,000／サブスクリプション、アクティビティログアラートルール 100／サブスクリプション。

```bash
az monitor metrics alert create --name cpu-high --resource-group rg-mon --scopes <VMのリソースID> \
  --condition "avg Percentage CPU > 90" --window-size 5m --evaluation-frequency 1m \
  --severity 2 --action <アクショングループのID>
```

> **引っかけ**：アクティビティログアラートは「リソースが**削除された**」「VM が**再起動された**」のような**管理操作**を検知する。CPU のしきい値のような**数値**はメトリックアラート。
>
> **引っかけ**：重大度は **0 が最も重大、4 が最も軽い**。

---

## 7. アクショングループとアラート処理ルール（タスク）

### 7.1 アクショングループ

アラートが発生したときに**誰に通知し、何を実行するか**の再利用可能な定義。

| 分類 | 種類 |
| --- | --- |
| **通知** | メール、メール（Azure Resource Manager ロール宛）、**SMS**、Azure アプリのプッシュ、**音声** |
| **アクション** | **Automation Runbook**、**Azure Functions**、**Logic Apps**、**Webhook**、**セキュアな Webhook**（Entra ID が要る）、**ITSM**、**Event Hubs** |

- **1つのアラートルールに最大 5 つ**のアクショングループ（**同時に実行**）。**短い名前は 12 文字まで**。
- アクショングループは**グローバル**なサービス（作成時にグローバル／リージョナルの処理を選ぶ）。**Service Health アラートのアクショングループはグローバル**にする。
- 通知の頻度制限（運用）：**SMS は 5 分に 1 回、音声は 5 分に 1 回、メールは 1 アドレスあたり時間に 100 通**（リージョンごと）。Webhook の再試行は最大 5 回。

```bash
az monitor action-group create --name ag-ops --resource-group rg-mon --short-name agops \
  --action email admin admin@contoso.com
```

### 7.2 アラート処理ルール

- 旧称は**アクションルール**（リソースタイプは `Microsoft.AlertsManagement/actionRules`）。**アラートが発生した後**の処理を**スコープ単位で一括変更**する。
- できること：**アクショングループを追加**する、**通知を抑制**する（メンテナンス時間帯など）。
- 構成：**スコープ**（リソース・リソースグループ・サブスクリプション）＋**フィルター**（AND で結合。重大度など）＋**スケジュール**（常時／期間／繰り返し）。

> **引っかけ**：「**計画メンテナンスの間だけ**、特定のリソースグループの通知を止めたい。ルールは消したくない」→ **アラート処理ルール**（抑制＋スケジュール）。ルールそのものは「アラートルール」で、処理ルールとは別。

---

## 8. Insights（タスク：VM・ストレージ・ネットワーク）

| Insights | 内容 |
| --- | --- |
| **VM insights** | VM のパフォーマンスと正常性。**AMA ＋ DCR** で構成する（ドキュメントは、**Dependency Agent と Map の機能を 2028-06-30 に廃止**と案内している。新規に導入しない） |
| **ストレージ insights** | ストレージアカウントの容量・可用性・パフォーマンス・エラー〔補足：今回のページ調査では確認していない〕 |
| **Network Insights** | **ネットワークの正常性とメトリック**・**接続**・**トラフィック**の3領域。トポロジビュー |
| Container insights／Application Insights | コンテナー（AKS など）／アプリケーションの監視（ここでは名前だけ） |

---

## 9. Network Watcher と接続モニター（タスク）

ネットワークの診断ツール群は 04-network の 6 節にまとめた。ここでは**接続モニター（Connection monitor）** を整理する。

| 項目 | 内容（ドキュメントの記載） |
| --- | --- |
| 検査の種類 | **TCP・ICMP・HTTP** |
| 構造 | **テストグループ**＝**ソース＋宛先＋テスト構成** |
| ソースに必要なもの | **Network Watcher 拡張機能**（Azure VM・スケールセット・Azure Arc 対応のオンプレミスのホスト）。**宛先は拡張機能が不要** |
| 上限 | 1 つの接続モニターあたり**テストグループ 20**・**テスト構成 20**・**ソースと宛先 各 100**。リージョン・サブスクリプションあたり**接続モニター 100** |
| 旧機能 | **接続モニター（クラシック）は廃止され、利用不可** |

- 接続モニターは「**継続的に**接続性・遅延・損失を測る」。**IP flow verify** や**接続のトラブルシューティング**は「**その場の一回限りの確認**」。

> **引っかけ**：「**24 時間、オンプレミスと VM の間の遅延を継続して監視**したい」→ **接続モニター**。「今この瞬間、なぜ届かないか」→ 接続のトラブルシューティング／IP flow verify。

---

## 10. コンテナー：Recovery Services コンテナーと Backup コンテナー（タスク）

| 観点 | **Recovery Services コンテナー** | **Backup コンテナー** |
| --- | --- | --- |
| 対象のワークロード | **Azure VM・VM 内の SQL Server／SAP HANA・Azure Files**、**オンプレミス**（MARS・MABS・DPM）。**Site Recovery** も使う | **Azure Blob・PostgreSQL・Azure Disks・AKS・Cosmos DB** など、新しいワークロード |
| ID | — | システム割り当て・ユーザー割り当てのマネージド ID |

- コンテナーは、**バックアップするデータソースと同じリージョン**に作る（VM とコンテナーは同じリージョン。同じテナントなら別サブスクリプションも可）。
- **ストレージの冗長性**：**GRS（既定）**／LRS／ZRS。**最初のバックアップを構成すると変更できなくなる**。
- **クロスリージョン復元（CRR）** には **GRS** が必要。いったん有効にして保護を始めると取り消せず、利用可能になるまで最大 48 時間かかることがある。
- **論理的な削除（ソフトデリート）** は**既定で強制**（公開リージョンのすべて、両方のコンテナー）。**既定の保持は追加で 14 日**（最大 180 日まで延長可）。最初の 14 日は課金されない。
- **不変（イミュータブル）コンテナー**にもできる（取り消せない構成にもできる）。
- **アーカイブ層**：VM では**月次・年次の復旧ポイント**のみ。標準層で 3 か月以上たち、**保持が 6 か月以上残る**もの。ZRS のコンテナーでは未対応。

```bash
az backup vault create --resource-group rg-bk --name rsv1 --location japaneast
az backup vault backup-properties set --resource-group rg-bk --name rsv1 --backup-storage-redundancy LocallyRedundant
```

〔補足：`backup-properties set` の引数の詳細は、今回確認していない（コマンド名のみ確認）。マルチユーザー承認（Resource Guard）の詳細も未確認〕

> **引っかけ**：コンテナーの**ストレージ冗長性は、最初のバックアップの後に変えられない**。GRS 既定のまま、LRS に変えるなら**保護を始める前**。
>
> **引っかけ**：**VM とコンテナーは同じリージョン**でないといけない（バックアップするリソースが別リージョンなら、そのリージョンにコンテナーを作る）。

---

## 11. バックアップポリシー（タスク）

### 11.1 Azure VM のポリシー

| 観点 | Standard ポリシー | Enhanced ポリシー |
| --- | --- | --- |
| 頻度 | **1日1回**（最短 RPO 24 時間） | **時間単位**：4・6・8・12・24 時間ごと（最短 RPO 4 時間） |
| インスタントリストアのスナップショット保持 | 既定 **2 日**（範囲 1〜5 日。週次ポリシーは 5 日固定） | 既定 **7 日**（範囲 1〜30 日。1日のバックアップ回数が増えると上限は縮む） |
| 必須の対象 | — | **Ultra Disk・Premium SSD v2**・エージェントレスのクラッシュ整合バックアップ |

- **保持**：日次は **7〜9,999 日**（最短 7 日）。年次は最大 99 年。**GFS（日・週・月・年）** の保持を設定できる。既定は**スナップショット層 7 日**、**コンテナー（vault）で 180 日**。Enhanced の既定：日 180・週 12 週・月 60 か月・年 10 年。
- 上限：**保護対象あたり復旧ポイント 9,999**、**ポリシーあたり VM は 100 台までがベストプラクティス**。VM 拡張機能のバックアップは**最大1日1回**。
- 月次・年次のスケジュールは、VM 拡張機能では直接サポートされない（日次・週次の点を保持して作る）。

### 11.2 仕組み

- **VM 拡張機能**：Windows は `VMSnapshot`、Linux は `VMSnapshotLinux`。**最初のバックアップ時**（VM が実行中なら）に自動でインストールされる。
- **Windows は VSS** でアプリケーション整合のスナップショットを作る。**停止中の VM は**クラッシュ整合のみ。
- **最初のバックアップは完全（フル）、以降は増分**。

> **引っかけ**：「**1日に複数回**バックアップしたい」→ **Enhanced ポリシー**。Standard は1日1回。

---

## 12. バックアップと復元（タスク）

### 12.1 バックアップの有効化と実行

```bash
az backup protection enable-for-vm --resource-group rg-bk --vault-name rsv1 --vm vm1 --policy-name DefaultPolicy
az backup protection backup-now --resource-group rg-bk --vault-name rsv1 --container-name vm1 --item-name vm1 \
  --backup-management-type AzureIaaSVM --retain-until 31-12-2027
az backup job list --resource-group rg-bk --vault-name rsv1 --output table
```

- `--retain-until` の日付の書式は **dd-mm-yyyy**。ポータルのオンデマンドバックアップは既定で 30 日保持。
- 保護の停止・コンテナーの削除：`az backup protection disable`、`az backup vault delete`。論理的な削除が効く。**Site Recovery の複製アイテムは先に無効化**する。

### 12.2 復元の選択肢（Azure VM）

| 復元 | 内容 |
| --- | --- |
| **新しい VM を作成** | 新しい VM として復元（同じリージョン） |
| **ディスクの復元** | ディスクだけをストレージアカウントへ復元 → テンプレートで VM を作る |
| **既存のディスクを置き換え** | 既存の VM のディスクを置き換える（**VM が存在すること**） |
| **クロスリージョン復元** | セカンダリリージョンへ復元（GRS ＋ CRR。コンテナー層の復旧ポイントから） |
| クロスサブスクリプション／クロスゾーン | 別のサブスクリプション／ゾーンへ |
| **ファイルの回復** | 復旧ポイントから**必要なファイルだけ**を取り出す |

```bash
az backup restore restore-disks --resource-group rg-bk --vault-name rsv1 --container-name vm1 --item-name vm1 \
  --storage-account strestore001 --rp-name <復旧ポイント名> --target-resource-group rg-restore
```

〔補足：ファイルの回復（スクリプトのダウンロードと実行）、MARS エージェントによるオンプレミスのファイル・フォルダーのバックアップと MABS の詳細は、今回確認していない〕

> **引っかけ**：復元時に「**ディスクの復元**」を選ぶと VM は作られない。ディスクと、VM を作るテンプレートが指定のストレージアカウントに出る。

---

## 13. バックアップのレポートとアラート（タスク）

- **Backup レポート**：**Log Analytics ＋ Azure Monitor ブック**で作る。そのため、**コンテナーの診断設定を Log Analytics ワークスペースに送る**必要がある。ワークスペースは別のリージョン・サブスクリプションでもよい。ワークスペースの既定の保持は 30 日。
- **集中管理の画面**：ドキュメントでは、Backup センターと Business Continuity Center は「**Resiliency**」に統合されたと案内している。アラート・ジョブ・セキュリティ・使用状況は、Resiliency と各コンテナーの「概要」に出る。
- **組み込みの Azure Monitor アラート**：**バックアップの失敗・復元の失敗・バックアップデータの削除・論理的な削除の無効化**などで**既定で発火**する。**通知の送り先**はアラート処理ルールとアクショングループで構成する。
- **クラシックのアラート**は旧方式。**組み込みの Azure Monitor アラートへの移行**が推奨されている。〔補足：クラシックアラートの廃止日は記載が確認できなかった〕
- ジョブの監視：`az backup job list`。

> **引っかけ**：「バックアップのレポートで**空のデータ**になる」→ コンテナーの**診断設定が Log Analytics に送られているか**を確認する。

---

## 14. Azure Site Recovery（タスク：構成とフェールオーバー）

**Azure Backup は「過去の時点のデータへ戻す」**、**Site Recovery は「障害時に別の場所で業務を継続する」** ための仕組みで、目的が違う（どちらかが他方を置き換えない）。

| 観点 | Azure Backup | Azure Site Recovery |
| --- | --- | --- |
| 目的 | **データの保護と復元**（誤削除・破損・ランサムウェア） | **災害対策（DR）**。**業務の継続**（RTO・RPO の短縮） |
| 仕組み | 定期的な**復旧ポイント**を保存 | VM を**継続的に複製**し、障害時に**フェールオーバー** |
| 復旧する先 | 同じ場所、または別の場所へ | **セカンダリリージョン／サイトで VM を起動** |
| 典型の質問 | 「先週の状態に戻したい」 | 「リージョン障害時に 1 時間以内に再開したい」 |

### 14.1 Azure から Azure（Azure VM のリージョン間の複製）

- 複製は**ターゲットリージョン**へ。**Recovery Services コンテナーはソースリージョン以外**に置く（ターゲットリージョンでなければならない、とは書かれていない）。
- **Mobility サービス拡張機能**が、複製の有効化時に**自動でインストール**される。ソースリージョンに**キャッシュ用のストレージアカウント**が要る。
- **複製ポリシーの既定**：復旧ポイントの保持は **1 日（24 時間）**、**アプリケーション整合スナップショットの頻度は既定で 0 時間（無効）**、**クラッシュ整合の復旧ポイントは 5 分ごと**。
- ターゲットのリソースは、名前に `asr` の接尾辞が付いて作られる。ネットワークのマッピングは自動で作られる。**複製グループ**で複数 VM の整合性を取れるが、性能に影響する。
- 対象：**Azure VM・VMware VM・オンプレミス VM・物理サーバー**など。

### 14.2 フェールオーバーの流れ

1. **テスト フェイルオーバー（DR ドリル）**：**本番に影響しない**よう、**非運用のネットワーク**で実施し、終わったら**テスト フェイルオーバーのクリーンアップ**。
2. **フェールオーバー**：実際の障害時に、復旧ポイントを選んでターゲットで VM を起動。
3. **確認してコミット（Commit）**：VM を確認してから**コミット**する。
4. **再保護（Re-protect）**：元のリージョンへ**逆方向に複製**を開始する（フェールバックの準備）。
5. **フェールバック**：元のリージョンへ戻す。

- **復旧計画（Recovery plan）**：複数の VM を**順序**（グループ・手順・スクリプト）付きでまとめて**フェールオーバー**する。〔補足：今回ページ未確認〕

> **引っかけ**：「**ランサムウェアで暗号化された**ので昨日の状態に戻したい」→ **Azure Backup**。Site Recovery は変更を**そのまま複製する**ため、破損もそのまま複製される。
>
> **引っかけ**：フェールオーバー後は「**コミット**」してから**再保護**。コミットすると、ほかの復旧ポイントを選べなくなる。〔補足：コミット後に復旧ポイントが選べなくなる点は一般的な説明で、今回のページでは確認していない〕

---

## 15. 判断の型（まとめ）

| 状況 | 答え |
| --- | --- |
| VM の CPU が 90% を超えたら通知 | メトリックアラート＋アクショングループ |
| VM が削除されたら通知 | アクティビティログアラート |
| ログのクエリ結果で通知 | ログ検索アラート |
| リソースログを Log Analytics で分析 | 診断設定（宛先：ワークスペース） |
| ゲスト OS のパフォーマンス・ログを集める | AMA ＋ データ収集規則 |
| メンテナンス中は通知を止めたい | アラート処理ルール（抑制＋スケジュール） |
| 継続的な接続性の監視 | 接続モニター |
| 1日に複数回の VM バックアップ | Enhanced のバックアップポリシー |
| 別リージョンでの復元 | GRS コンテナー＋クロスリージョン復元 |
| リージョン障害時に VM を別リージョンで起動 | Site Recovery |
| 誤削除・破損・ランサムウェアからの復元 | Azure Backup |

---

## 出典（確認した事実の URL）

すべて learn.microsoft.com/en-us/azure/ 配下。取得日 2026-12-10。

| 事実 | URL（パス） |
| --- | --- |
| データの種類・メトリックの保持（93 日） | azure-monitor/fundamentals/data-platform ／ azure-monitor/metrics/data-platform-metrics |
| アクティビティログ（90 日） | azure-monitor/platform/activity-log |
| 診断設定（宛先・5 つまで・制約） | azure-monitor/data-collection/diagnostic-settings |
| Log Analytics エージェントの廃止・AMA と DCR | azure-monitor/agents/azure-monitor-agent-migration |
| ログの保持（30 日・730 日・12 年）・テーブルのプラン | azure-monitor/logs/data-retention-configure ／ data-platform-logs |
| ワークスペースのアクセスモード | azure-monitor/logs/manage-access |
| アラートの種類・作成・処理ルール | azure-monitor/alerts/alerts-types ／ alerts-overview ／ alerts-create-metric-alert-rule ／ alerts-processing-rules |
| アクショングループ | azure-monitor/alerts/action-groups |
| 上限（アラート・通知の頻度） | azure-monitor/service-limits |
| 重大度と CLI | cli/azure/monitor/metrics/alert |
| VM insights の Dependency Agent 廃止 | azure-monitor/vm/vminsights-dependency-agent-maintenance |
| Network Insights・接続モニター・Network Watcher のツール | network-watcher/network-insights-overview ／ connection-monitor-overview ／ network-watcher-overview |
| Recovery Services コンテナーと Backup コンテナー | backup/backup-azure-recovery-services-vault-overview ／ backup-vault-overview ／ backup-create-rs-vault |
| 論理的な削除（既定で強制・14 日）・アーカイブ層 | backup/secure-by-default ／ archive-tier-support |
| VM のバックアップポリシー・保持・上限・拡張機能・復元 | backup/backup-azure-vms-enhanced-policy ／ backup-instant-restore-capability ／ backup-azure-vm-backup-faq ／ backup-support-matrix-iaas ／ backup-azure-vms-introduction ／ quick-backup-vm-cli ／ tutorial-restore-disk ／ backup-azure-arm-restore-vms |
| バックアップのレポートとアラート・Resiliency | backup/configure-reports ／ backup-azure-monitoring-alerts ／ backup-azure-monitoring-built-in-monitor ／ business-continuity-center/business-continuity-center-overview |
| Site Recovery（アーキテクチャ・既定の複製ポリシー・フェールオーバー・DR ドリル） | site-recovery/site-recovery-overview ／ azure-to-azure-architecture ／ azure-to-azure-tutorial-enable-replication ／ azure-to-azure-tutorial-failover-failback ／ azure-to-azure-tutorial-dr-drill |
