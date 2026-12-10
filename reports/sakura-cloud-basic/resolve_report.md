# 再解答検証レポート（手順4-b）

- 対象: さくらのクラウド検定 ベーシック ベーシック
- 対象 125 問 / 再解答済 125 問
- **一致 117 問（93.6%）／不一致 0 問**
- 内訳: 四肢択一 117/125／四肢択二 0/0

## 裁定済み（8 問）

| ID | 原稿の正答 | 再解答 | 理由 |
| --- | --- | --- | --- |
| S-COMP-003 | [2] | [3] | リソースの上限のページに、サーバ1台あたりのディスク数は3個、NIC 数は10個で、クラウド基盤システムの制約のため上限値は変更できないと記載されている（https://manual.sakura.ad.jp/cloud/payment/resource-limit.html）。 |
| S-NETDB-002 | [1] | [4] | パケットフィルタは、いずれの条件にもマッチしなかったパケットは Allow となり NIC に着信する。全拒否にするには、ルールリストの末尾に送信元を空欄にした Deny のルールを追加する（https://manual.sakura.ad.jp/cloud/network/packet-filter.html）。 |
| S-DESIGN-010 | [4] | [2] | イベントログの検索で指定できる期間は最大1年間と記載されている（https://manual.sakura.ad.jp/cloud/controlpanel/eventlog/eventlog.html）。 |
| S-COST-001 | [1] | [3] | 従量課金は、「時間割＋日割」の合計と月額を比べて金額の少ない方を採用する。合計が月額を上回った月は月額が採用される（https://manual.sakura.ad.jp/cloud/payment/server-charge.html）。 |
| S-COST-005 | [3] | [1] | クーポンの適用はプロジェクト単位で、適用後の解除も対象プロジェクトの変更もできないと記載されている（https://manual.sakura.ad.jp/cloud/payment/coupon.html）。 |
| S-COST-010 | [3] | [2] | Terraform プロバイダは、新規の利用には v3（sacloud/sakura）を推奨している。v2（sacloud/sakuracloud）はメンテナンス段階で新規リソースは追加されず、v2 と v3 は互換性が無い（https://manual.sakura.ad.jp/cloud/tool/terraform/index.html）。 |
| S-COST-011 | [3] | [1] | ルータ＋スイッチのプリフィックスは時間割・日割の設定が無い月額料金のみの商品で、作成の度に月額料金が発生する（https://manual.sakura.ad.jp/cloud/payment/server-charge.html、https://manual.sakura.ad.jp/cloud/network/switch/index.html）。 |
| S-COST-017 | [4] | [2] | 割引パスポートによる割引対象のサーバは、月末の締め時点で請求額の大きいものから、利用権購入個数だけが自動的に決まる。プランとゾーンが購入時の条件と一致している必要がある（https://manual.sakura.ad.jp/cloud/payment/passport.html）。 |

不一致なし。作成した問題と再解答が全問で一致した。


## 穴埋め

- 対象 125 問 / 再解答済 125 問
- **一致 132/142 か所（93.0%）／未解決の不一致 0 か所／裁定済み 10 か所**

未解決の不一致なし。

### 裁定済み（再解答の側が誤っていた空欄）

| ID | 分野 | 箇所 | 原稿の答え | 再解答 | 裁定の理由 |
| --- | --- | --- | --- | --- | --- |
| Z-SVC-006 | さくらインターネットのサービス | 空欄1 | プレミアムプラン | ギャランティプラン | ハウジングのインターネット回線は、スタンダードプラン（回線共有型・ベストエフォート）とプレミアムプラン（帯域保証型・専用回線）の2種類。公式ページに「ギャランティプラン」の記載は無い（https://datacenter.sakura.ad.jp/housing/）。 |
| Z-COMP-008 | さくらのクラウドの構成要素と設計（コンピューティングとストレージ） | 空欄1 | 移行終了 | 移行完了 | ディスクマイグレーションの手順は、詳細画面の「移行開始」→接続先サーバの停止→「移行終了」で、終了側のボタン名は「移行終了」。「移行完了」という表記は公式ページに無い（https://manual.sakura.ad.jp/cloud/storage/disk-migration.html）。 |
| Z-COMP-016 | さくらのクラウドの構成要素と設計（コンピューティングとストレージ） | 空欄1 | 自動バックアップ | ディスクの修正 | 公式ページに「暗号化を有効にしたディスクには自動バックアップ機能を設定できない（内部的にアーカイブへのコピーとして動作するため）」とある。「ディスク修正機能」は暗号化ディスクでも利用できると記載されている（https://manual.sakura.ad.jp/cloud/storage/disk-encryption.html）。 |
| Z-NETDB-009 | さくらのクラウドの構成要素と設計（ネットワークとデータベース） | 空欄1 | ルータ＋スイッチ | スイッチ | VPN ルータの上流側ネットワーク接続先は、スタンダードが「共有セグメント」、プレミアムとハイスペックが「ルータ＋スイッチ」と表に記載されている（https://manual.sakura.ad.jp/cloud/network/vpn-router/about.html）。 |
| Z-NETDB-010 | さくらのクラウドの構成要素と設計（ネットワークとデータベース） | 空欄1 | ハイスペックプラン | 高性能プラン | ロードバランサ（アプライアンス）のプランは「標準プラン」と「ハイスペックプラン」。公式ページに「高性能プラン」という名称は無い（https://manual.sakura.ad.jp/cloud/network/load-balancer.html）。 |
| Z-NETDB-016 | さくらのクラウドの構成要素と設計（ネットワークとデータベース） | 空欄1 | 5 | 3 | ルータ＋スイッチでは、追加した IP のうちネットワークアドレス1個・ブロードキャスト1個・ゲートウェイ3個（ゲートウェイ用1個と冗長化のため内部で使う2個）の計5個はサーバに割り当てられず、割り当て可能数は「追加 IP 数－5」と記載されている（https://manual.sakura.ad.jp/cloud/network/switch/index.html）。 |
| Z-DESIGN-002 | セキュリティ・可用性・拡張性の設計 | 空欄1 | 15 | 10 | SLA の公式ページに、減額の申告は障害が発生した月の翌月15日までと記載されている（https://cloud.sakura.ad.jp/sla/）。 |
| Z-DESIGN-007 | セキュリティ・可用性・拡張性の設計 | 空欄1 | CPU時間 | CPU使用率 | オートスケールの公式ページに、サーバの負荷の指標はアクティビティグラフの「CPU時間（CPU TIME）」で、CPU使用率そのものではないと記載されている。監視間隔は10分ごと（https://manual.sakura.ad.jp/cloud/autoscale/autoscale.html）。 |
| Z-COST-001 | コストパフォーマンスの設計 | 空欄1 | 10 | 8 | 課金の換算基準は「時間割料金10時間＝日割料金1日分」「日割料金20日分＝月額料金1か月分」と記載されている（https://manual.sakura.ad.jp/cloud/payment/server-charge.html）。 |
| Z-COMP-017 | さくらのクラウドの構成要素と設計（コンピューティングとストレージ） | 空欄1 | 東京第2ゾーン | 石狩第1ゾーン | 専有ストレージの公式ページの仕様表の提供ゾーンは「東京第2ゾーン」で、注釈に「東京第2ゾーンのみの提供となります」とある。設問の答えは1つに決まり、構成を置くゾーンを決める事実（https://manual.sakura.ad.jp/cloud/storage/dedicated-storage/about.html）。 |
