---
title: 仮想ネットワークの実装と管理（VNet・NSG・Bastion・エンドポイント・DNS・負荷分散）
order: 4
field: 仮想ネットワークの実装と管理
desc: 仮想ネットワークとサブネット・VNet ピアリング・パブリック IP・ユーザー定義ルート・ネットワーク接続のトラブルシューティング・NSG とアプリケーションセキュリティグループ・有効なセキュリティ規則・Azure Bastion・サービスエンドポイントとプライベートエンドポイント・Azure DNS・Load Balancer と Application Gateway
---

# 仮想ネットワークの実装と管理（VNet・NSG・Bastion・エンドポイント・DNS・負荷分散）

この分野は学習ガイドで **15〜20%**（このリポジトリの weight は中央値の 17.5%）。「**ネットワークをどう分けてつなぐか**」「**通信をどこで許可・拒否・経路制御するか**」「**PaaS にどう閉域でつなぐか**」「**名前解決と負荷分散**」が柱。**NSG の評価順序**、**ピアリングの非推移性**、**サービスエンドポイントとプライベートエンドポイントの違い**は頻出。

| 学習ガイドの項目（言い換え） | 節 |
| --- | --- |
| 仮想ネットワークとサブネットを作成・構成する | 2 |
| 仮想ネットワークピアリングを作成・構成する | 3 |
| パブリック IP アドレスを構成する | 4 |
| ユーザー定義ルートを構成する | 5 |
| ネットワーク接続をトラブルシューティングする | 6 |
| NSG とアプリケーションセキュリティグループを作成・構成する | 7・8 |
| NSG の有効なセキュリティ規則を評価する | 9 |
| Azure Bastion を実装する | 10 |
| Azure の PaaS のサービスエンドポイントを構成する | 11・13 |
| Azure の PaaS のプライベートエンドポイントを構成する | 12・13 |
| Azure DNS を構成する | 14 |
| 内部または公開のロードバランサーを構成する | 15 |
| 負荷分散をトラブルシューティングする | 16 |

---

## 1. 全体像

```
インターネット ─(パブリック IP)─ Load Balancer／Application Gateway ─ VM／App Service
                                      │
 VNet（アドレス空間）── サブネット ── NSG（許可・拒否）／ルートテーブル（経路）
        │                    │
   ピアリング（VNet 間）   サービスエンドポイント／プライベートエンドポイント（PaaS へ閉域）
        │
   VPN／ExpressRoute（オンプレミス）          Azure DNS（名前解決）／Bastion（管理接続）
```

---

## 2. 仮想ネットワークとサブネット（タスク）

| 項目 | 内容（ドキュメントの記載） |
| --- | --- |
| 範囲 | **1つのリージョン**に限定（そのリージョンの可用性ゾーンにまたがる）。**1つのサブスクリプション**専用 |
| アドレス空間 | **RFC 1918**（10.0.0.0/8、172.16.0.0/12、192.168.0.0/16）を推奨。100.64.0.0/10（RFC 6598）もプライベート扱い |
| 追加できない範囲 | 224.0.0.0/4、255.255.255.255/32、127.0.0.0/8、169.254.0.0/16、168.63.129.16/32 |
| サブネットの大きさ | IPv4 は**最小 /29、最大 /2**。IPv6 は /64 のみ |
| **予約アドレス** | 各サブネットで**5つ**（先頭4つと最後の1つ：ネットワーク、既定ゲートウェイ（.1）、Azure DNS 用（.2・.3）、ブロードキャスト） |
| 上限 | リージョンあたり VNet 1,000／VNet あたりサブネット 3,000／VNet あたりピアリング 650 |
| アドレス空間の追加 | 作成後に追加・変更できる（ピアリング済みでも、ダウンタイムなしでサイズ変更でき、**ピアの同期（sync）** が要る） |

```bash
az network vnet create --name vnet1 --resource-group rg-net \
  --address-prefixes 10.0.0.0/16 --subnet-name snet-app --subnet-prefix 10.0.0.0/24
az network vnet subnet create --name snet-db --resource-group rg-net --vnet-name vnet1 --address-prefixes 10.0.1.0/24
```

### 2.1 専用名のサブネット

| サブネット | 名前 | 大きさ |
| --- | --- | --- |
| VPN／ExpressRoute ゲートウェイ | **GatewaySubnet**（固定） | **/27 以上**（Basic SKU のみ /29 でも可） |
| Azure Bastion | **AzureBastionSubnet**（固定） | **/26 以上** |
| Azure Firewall | AzureFirewallSubnet（固定） | 〔補足：/26 という値はドキュメントの質問見出しで確認したのみ〕 |

- **サブネットの委任（delegation）**：特定のサービスに、そのサブネット内にサービス固有のリソースを作る権限を与える。サービスがそのサブネットにリソースを持った後は、委任の追加・削除はできない。
- **既定の送信アクセス**：2026-03-31 より後の API で作る新しい VNet では、サブネットが**プライベートサブネット**（`defaultOutboundAccess=false`）が既定になる。その場合の VM は、送信に **NAT Gateway（推奨）・パブリック IP・Standard LB の送信規則・ファイアウォール／NVA ＋ UDR** のどれかが必要。既存の VNet は変わらない。`az network vnet subnet update --default-outbound false`。

> **引っかけ**：サブネットは **/29 が最小**だが、**5 アドレスが予約**されるので使えるのは 3 つ。
>
> **引っかけ**：VNet は**リージョンをまたげない**。別のリージョンの VNet をつなぐには**グローバル VNet ピアリング**か VPN ゲートウェイ。

---

## 3. 仮想ネットワークピアリング（タスク）

| 種類 | 内容 |
| --- | --- |
| **VNet ピアリング** | **同じリージョン**の VNet 同士 |
| **グローバル VNet ピアリング** | **別のリージョン**の VNet 同士 |

- **別のサブスクリプション・別の Entra テナント**の VNet ともピアリングできる。
- **推移的ではない**：A↔B、B↔C をピアリングしても、**A と C は通信できない**（A↔C のピアリングを別に作る。または B に NVA／ゲートウェイを置いて UDR で中継）。
- **アドレス空間が重複していると作れない**。
- **双方向**に作る（片方向だけだと状態は **Initiated**、両方向で **Connected**。片方を削除すると **Disconnected** で、両方を削除して作り直す）。
- トラフィックは Microsoft のバックボーンを通り、プライベート IP で通信する（パブリックインターネットを通らない）。

### 3.1 ピアリングのオプション

| オプション | 既定 | 意味 |
| --- | --- | --- |
| 仮想ネットワークへのアクセスを許可 | **選択（有効）** | リモート VNet からのアクセスを許す。**これを指定しないと、ピアリングは確立しても通信は流れない** |
| 転送されたトラフィックを許可 | 無効 | リモート側が**ほかから転送したトラフィック**（NVA 経由など）を受け入れる |
| ゲートウェイ トランジットを許可 | 無効 | **自分の VPN／ER ゲートウェイをピアに使わせる** |
| リモートゲートウェイを使用 | 無効 | **ピアのゲートウェイを使う**（自分のゲートウェイは持てない） |

```bash
az network vnet peering create --name vnet1-to-vnet2 --resource-group rg-net \
  --vnet-name vnet1 --remote-vnet <vnet2のリソースID> --allow-vnet-access
```

- **ハブ＆スポーク**：ハブ VNet にゲートウェイ／ファイアウォールを置き、スポーク VNet をハブとピアリング。スポーク同士の通信は**ハブの NVA 経由＋ UDR**（サービスチェーン）。
- グローバルピアリングの制約：**Basic の Load Balancer** のフロントエンド IP はグローバルピアリング越しに届かない（Standard なら可）。

> **引っかけ**：「ハブとスポーク A、ハブとスポーク B をピアリングした。A と B は通信できるか」→ **できない**（非推移的）。ハブに NVA を置き、UDR とフォワーディングを許可する。

---

## 4. パブリック IP アドレス（タスク）

| 観点 | Standard SKU |
| --- | --- |
| 割り当て | **静的のみ** |
| セキュリティ | **既定で受信を閉じている**（**NSG で許可が必要**） |
| ゾーン | **ゾーン冗長が既定**（ゾーン対応リージョン）。ゾーン指定・非ゾーンも選べる |
| バージョン | IPv4／IPv6 |
| アイドルタイムアウト | **4〜30 分**（既定 4 分） |
| プレフィックス | パブリック IP プレフィックス（最小 /28） |

- **Basic SKU のパブリック IP は 2025-09-30 に廃止**された。
- 関連付けられるもの：VM の NIC、スケールセット、公開 Load Balancer、VPN／ER ゲートウェイ、NAT Gateway、Application Gateway、Azure Firewall、Bastion など。
- 上限：サブスクリプションあたり既定で Standard 10 個（提供形態による）。

```bash
az network public-ip create --resource-group rg-net --name pip1 --version IPv4 --sku Standard --zone 1 2 3
```

> **引っかけ**：Standard のパブリック IP を VM に付けても、**NSG で許可しない限り受信できない**（Basic は既定で開いていた）。

---

## 5. ユーザー定義ルート UDR（タスク）

### 5.1 システムルートとルートテーブル

- **システムルート（既定）**：VNet のアドレス空間 → 仮想ネットワーク／0.0.0.0/0 → インターネット／10.0.0.0/8・172.16.0.0/12・192.168.0.0/16・100.64.0.0/10 など → **None**（ドロップ）。ピアリング・ゲートウェイ・サービスエンドポイントを使うと、追加のシステムルートができる。
- **ルートテーブル**を作り、**サブネットに関連付ける**（**1サブネットにルートテーブルは 0 または 1 個**）。

### 5.2 次ホップの種類

| 次ホップ | CLI の値 | 用途 |
| --- | --- | --- |
| 仮想アプライアンス | `VirtualAppliance`（IP を指定） | ファイアウォール／NVA 経由にする |
| 仮想ネットワークゲートウェイ | `VirtualNetworkGateway` | VPN ゲートウェイ（ER ゲートウェイは UDR の次ホップにできない） |
| 仮想ネットワーク | `VnetLocal` | VNet 内に残す |
| インターネット | `Internet` | インターネットへ |
| なし | `None` | 破棄（遮断） |

### 5.3 経路の選択

1. **最長プレフィックス一致**が優先。
2. 同じプレフィックスなら、**UDR ＞ BGP ＞ システム**の順。
3. VNet・ピアリング・サービスエンドポイントのルートは、より細かい BGP ルートより優先される。

- **BGP ルートの伝達**は、ルートテーブルのプロパティで無効にできる（**GatewaySubnet では無効にしない**。ゲートウェイが動かなくなる）。
- NVA を使うなら、**NVA の NIC で IP 転送を有効**にする。NVA は経路制御される側のサブネットとは別のサブネットに置く。
- ルートテーブルあたりの UDR は既定 400（Virtual Network Manager 利用で最大 1,000）。〔補足：ドキュメント間で 400 と 1,000 の記載が揺れていた〕

```bash
az network route-table create --resource-group rg-net --name rt-app
az network route-table route create --resource-group rg-net --route-table-name rt-app --name to-fw \
  --address-prefix 0.0.0.0/0 --next-hop-type VirtualAppliance --next-hop-ip-address 10.0.3.4
az network vnet subnet update --resource-group rg-net --vnet-name vnet1 --name snet-app --route-table rt-app
# 有効なルートを見る
az network nic show-effective-route-table --resource-group rg-net --name nic1 --output table
```

> **引っかけ**：「全トラフィックをファイアウォールへ」→ **0.0.0.0/0 の UDR で次ホップを仮想アプライアンス**にする。ルートテーブルを作っただけでは効かず、**サブネットへの関連付け**が要る。

---

## 6. ネットワーク接続のトラブルシューティング：Network Watcher（タスク）

**Network Watcher** は、VNet を作成・更新すると**そのリージョンで自動的に有効**になる（サブスクリプション・リージョンごとに1つ）。

| ツール | 答えること |
| --- | --- |
| **IP フローの確認（IP flow verify）** | 指定した**5タプル**の通信が、NSG の**どの規則**で許可・拒否されるか |
| **次ホップ（Next hop）** | 宛先 IP への**経路の次ホップ**（UDR・システムルートの確認） |
| **有効なセキュリティ規則**（Effective security rules） | NIC に**実際に効いている NSG 規則**の合算 |
| **NSG 診断** | NSG の評価の確認 |
| **接続のトラブルシューティング（Connection troubleshoot）** | VM から宛先への**接続性**とホップごとの結果 |
| **パケットキャプチャ** | VM のパケットを取得 |
| **VPN のトラブルシューティング** | VPN ゲートウェイ・接続の診断 |
| **トポロジ** | リソースの関係の図 |
| **接続モニター（Connection monitor）** | 継続的な接続性の監視（5章） |
| **フローログ／トラフィック分析** | 通信の記録 |

- **NSG フローログは 2027-09-30 に廃止**予定で、新規作成はすでに終了している。**仮想ネットワークのフローログ**へ移行する。
- 接続モニターは1リージョン・サブスクリプションあたり 100 個。

> **引っかけ**：「VM から宛先に届かない原因が **NSG か経路か**を切り分けたい」→ NSG の許可・拒否は **IP flow verify**、経路は **Next hop**。

---

## 7. ネットワークセキュリティグループ NSG（タスク）

### 7.1 規則のプロパティ

| 項目 | 内容 |
| --- | --- |
| 名前 | 80 文字まで |
| **優先度** | **100〜4096**（**小さい数字が先に評価**）。同じ方向で同じ優先度は作れない |
| 送信元／宛先 | Any・IP・CIDR・**サービスタグ**・**ASG** |
| ポート・プロトコル | TCP・UDP・ICMP・ESP・AH・Any |
| 方向 | Inbound／Outbound |
| 処理 | Allow／Deny |

- **ステートフル**：許可した通信の戻りは自動で許可される。規則を消しても**既存の接続は切れない**。
- **既定の規則（削除不可・上書きのみ）**：

| 方向 | 規則 | 優先度 | 動作 |
| --- | --- | --- | --- |
| 受信 | AllowVNetInBound | 65000 | VNet 内（ピアリング・接続済みのオンプレミスを含む）を許可 |
| 受信 | AllowAzureLoadBalancerInBound | 65001 | Azure Load Balancer（ヘルスプローブ）を許可 |
| 受信 | DenyAllInBound | 65500 | それ以外を拒否 |
| 送信 | AllowVnetOutBound | 65000 | VNet 内を許可 |
| 送信 | AllowInternetOutBound | 65001 | インターネットへを許可 |
| 送信 | DenyAllOutBound | 65500 | それ以外を拒否 |

- **サービスタグ**：Azure サービスの IP 範囲を名前で指す（`VirtualNetwork`・`Internet`・`AzureLoadBalancer`・`Storage` など）。
- 上限：NSG 5,000／NSG あたり規則 2,000／規則あたり送信元・宛先に 6,000 の IP・範囲。
- プラットフォームの IP（168.63.129.16 と 169.254.169.254）は既定では NSG の対象外。

### 7.2 関連付けと評価の順序

NSG は**サブネット**と **NIC** のどちらにも（または両方に）関連付けられる。**両方に付けると、両方が許可しないと通らない**。

| 方向 | 評価の順 |
| --- | --- |
| **受信** | **サブネットの NSG → NIC の NSG** |
| **送信** | **NIC の NSG → サブネットの NSG** |

```bash
az network nsg create --resource-group rg-net --name nsg-web
az network nsg rule create --resource-group rg-net --nsg-name nsg-web --name Allow-HTTPS \
  --priority 100 --direction Inbound --access Allow --protocol Tcp \
  --source-address-prefix Internet --source-port-range "*" --destination-port-range 443
az network vnet subnet update --resource-group rg-net --vnet-name vnet1 --name snet-app --network-security-group nsg-web
```

> **引っかけ**：**優先度の数字が小さい規則が先**。同じ通信に Allow（200）と Deny（100）があれば、**Deny（100）が先に当たる**。
>
> **引っかけ**：サブネットの NSG が許可していても、**NIC の NSG が拒否すれば通らない**。

---

## 8. アプリケーションセキュリティグループ ASG（タスク）

- **VM の NIC をアプリの役割（web・db など）でグループ化**し、NSG の規則の送信元・宛先に**ASG を指定**する。IP アドレスの管理が不要になる。
- ASG に入れる NIC は**同じ VNet**にあること（最初に追加した NIC の VNet に揃う）。送信元・宛先の両方を ASG にするなら、**同じ VNet**。
- 上限：NIC の IP 構成あたり 20 ASG、規則の送信元・宛先あたり 10 ASG。

```bash
az network asg create --resource-group rg-net --name asg-web
az network nic ip-config update --resource-group rg-net --nic-name nic1 --name ipconfig1 --application-security-groups asg-web
az network nsg rule create ... --name Allow-Web-to-Db --destination-asgs asg-db --source-asgs asg-web ...
```

〔補足：`az network asg create` と NIC への ASG の関連付けのフラグ名は、今回のページ調査では確認していない。ドキュメントで確認できたのは `az network nsg rule create ... --destination-asgs "asg-web"` の形〕

---

## 9. 有効なセキュリティ規則の評価（タスク）

- NIC の**有効なセキュリティ規則**（Effective security rules）には、**サブネットの NSG と NIC の NSG を合算**した規則が出る。「どの規則が効いているか」を、ポータル（VM > ネットワーク > 有効なセキュリティ規則）や Network Watcher で確認する。
- 評価の手順：方向（受信か送信か）を決める → 評価順に従い、**優先度の小さい順**に最初に一致した規則で決まる → 両方の NSG を通過すれば許可。
- 答えが合わないとき：**NSG が別のサブネットや NIC に付いていないか**、**サービスタグの範囲**、**既定の規則（65000 番台）** が先に効いていないか。

---

## 10. Azure Bastion（タスク）

VM へ**パブリック IP なし**で、**ブラウザ（TLS・443）** から RDP／SSH で安全に接続する PaaS。**ターゲット VM にパブリック IP は不要**（VM のプライベート IP に接続する）。

| SKU | 要点（ドキュメントの記載） |
| --- | --- |
| **Developer** | 無料。共有インフラ。**一度に1台**の VM。AzureBastionSubnet・パブリック IP 不要。**ピアリングした VNet には接続できない** |
| **Basic** | 専用ホスト。インスタンス**2つ固定**。ピアリングした VNet に対応。同時セッション RDP 40／SSH 80 |
| **Standard** | **ホストのスケーリング（2〜50 インスタンス）**。**ネイティブクライアント**・**IP ベースの接続**・共有可能リンク・カスタムポート・ファイル転送 |
| **Premium** | Standard に加え**セッションの記録**と**プライベート専用のデプロイ**（パブリック IP なし） |

- 専用サブネット名は **AzureBastionSubnet**、**/26 以上**。パブリック IP は **Standard SKU・静的**が必要（Developer とプライベート専用の Premium を除く）。
- `--sku` を省略すると既定は Standard。

```bash
az network bastion create --name bastion1 --public-ip-address pip-bastion --resource-group rg-net \
  --vnet-name vnet1 --location japaneast --sku Standard
```

> **引っかけ**：Bastion の NSG／サブネット名の要件を見落とさない。**サブネット名は固定の AzureBastionSubnet**、サイズは /26 以上。
>
> **引っかけ**：「VM にパブリック IP を付けずに RDP／SSH で管理したい」→ **Azure Bastion**〔補足：VM への Just-in-Time アクセスなど別の手段もあるが、今回確認していない〕。

---

## 11. サービスエンドポイント（タスク）

- サブネットで **特定の Azure サービス**（`Microsoft.Storage`、`Microsoft.Sql` など）への**サービスエンドポイントを有効**にすると、そのサブネットからサービスへの通信が、**Azure のバックボーン（最適化された経路）** を通る。
- **サービス側のファイアウォール**に**仮想ネットワークの規則**（そのサブネット）を追加して、サブネットからのアクセスだけを許可する。
- サービスの**パブリック IP は変わらない**（DNS はパブリック IP に解決される）。送信元 IP が VNet の**プライベートアドレス**に切り替わる。
- **オンプレミスからの通信には使えない**。

```bash
az network vnet subnet update --resource-group rg-net --vnet-name vnet1 --name snet-app --service-endpoints Microsoft.Storage
az storage account network-rule add --resource-group rg-net --account-name stappdata001 --vnet-name vnet1 --subnet snet-app
```

---

## 12. プライベートエンドポイント（タスク）

- **VNet 内のサブネットに、プライベート IP を持つ NIC** を作り、PaaS のリソース（ストレージ、SQL、Key Vault など）の**特定のサブリソース**にひも付ける（**Azure Private Link**）。
- **VNet、ピアリングした VNet（リージョン内・グローバル）、VPN／ExpressRoute 経由のオンプレミス**から到達できる。
- **接続の承認**：自動または手動。状態は Approved／Pending／Rejected／Disconnected。**Approved だけ通信できる**。
- NSG・UDR・ASG の**ネットワークポリシー**を適用できる。
- **DNS が重要**：サービスの FQDN を**プライベート IP に解決**する必要がある。**Private DNS ゾーン**を作り、VNet にリンクする。

| サービス | サブリソース（group ID） | プライベート DNS ゾーン |
| --- | --- | --- |
| Storage（Blob） | `blob` | `privatelink.blob.core.windows.net` |
| Storage（Files） | `file` | `privatelink.file.core.windows.net` |
| SQL Database | `sqlServer` | `privatelink.database.windows.net` |
| Key Vault | `vault` | `privatelink.vaultcore.azure.net` |

```bash
az network private-endpoint create --connection-name conn1 --name pe-blob --resource-group rg-net \
  --vnet-name vnet1 --subnet snet-pe --private-connection-resource-id <ストレージのリソースID> --group-id blob
az network private-dns zone create --resource-group rg-net --name privatelink.blob.core.windows.net
az network private-dns link vnet create --resource-group rg-net --zone-name privatelink.blob.core.windows.net \
  --name link1 --virtual-network vnet1 --registration-enabled false
az network private-endpoint dns-zone-group create ... --private-dns-zone privatelink.blob.core.windows.net
```

> **引っかけ**：プライベートエンドポイントを作っても、**DNS がパブリック IP を返す**と、通信がプライベートエンドポイントを通らない。**Private DNS ゾーン**（`privatelink.…`）の構成が要る。
>
> **引っかけ**：サービスごとに**サブリソース（group ID）が違う**。Blob は `blob`、Files は `file`。両方に使うならエンドポイントを別々に作る。

---

## 13. サービスエンドポイントとプライベートエンドポイントの比較

| 観点 | サービスエンドポイント | プライベートエンドポイント |
| --- | --- | --- |
| 設定の単位 | **サブネット**（サービス全体） | **特定のリソースのサブリソース** |
| サービスの宛先 IP | **パブリック IP のまま** | **VNet 内のプライベート IP** |
| 通信経路 | Azure バックボーン | Private Link（VNet 内のプライベート） |
| オンプレミスから | **使えない** | **VPN／ExpressRoute 経由で使える** |
| DNS | 変更不要 | **プライベート DNS が要る** |
| サービス側のパブリックアクセス | 残る（ファイアウォールで VNet だけに限定） | **閉じられる**（データの持ち出し対策にも有効） |
| NSG などの適用 | — | **ネットワークポリシーを適用できる** |

> **引っかけ**：「**オンプレミスから** VPN 経由で、ストレージにプライベートに接続したい」→ **プライベートエンドポイント**。サービスエンドポイントはオンプレミスから使えない。

---

## 14. Azure DNS（タスク）

### 14.1 パブリック DNS ゾーンとプライベート DNS ゾーン

| 観点 | パブリック DNS ゾーン | プライベート DNS ゾーン |
| --- | --- | --- |
| 用途 | インターネットに公開するドメインの名前解決 | VNet 内の名前解決 |
| 委任 | **レジストラの NS レコードを、ゾーンに割り当てられたネームサーバー（4つ）に変更**する | VNet に**リンク**する |
| 上限（サブスクリプションあたり） | ゾーン 250／ゾーンあたり**レコードセット 10,000** | ゾーン 1,000／ゾーンあたりレコードセット 25,000／ゾーンあたり VNet リンク 1,000 |
| 自動登録 | — | **VNet リンクで有効**にすると、VM の A レコードを自動登録（**1つの VNet は自動登録が有効なゾーンに1つだけリンク**。ゾーンあたり自動登録リンクは 100） |

- 自動登録は **VM のプライマリ NIC の A レコード**のみ（PTR は無い）。リンクで自動登録を無効にすると、自動登録されたレコードは削除される。

### 14.2 レコード

- **TTL** はレコードセットごとに設定（1〜2,147,483,647 秒）。
- **ゾーンの頂点（apex）に CNAME は置けない**（頂点には NS と SOA がある）。CNAME は、同じ名前の他のレコードセットと共存できない。
- **エイリアスレコード**：Azure のリソース（**Standard パブリック IP・Traffic Manager プロファイル・CDN／Front Door エンドポイント**）を指す A／AAAA／CNAME のレコード。**頂点で負荷分散されたアプリ**に使える。リソースの IP が変わると自動で追従し、**ダングリングレコード**を防ぐ。
- **Azure が提供する DNS（168.63.129.16）**：独自の DNS を設定しない VM の名前解決を行う。
- **Azure DNS Private Resolver**：Azure とオンプレミス間の DNS 解決を、DNS サーバーの VM なしでマネージドに行う（受信エンドポイント・送信エンドポイント・転送規則）。

```bash
az network dns zone create --resource-group rg-net --name contoso.xyz
az network dns record-set a add-record --resource-group rg-net --zone-name contoso.xyz --record-set-name www --ipv4-address 10.10.10.10
az network private-dns zone create --resource-group rg-net --name private.contoso.com
az network private-dns link vnet create --resource-group rg-net --name MyDNSLink --zone-name private.contoso.com \
  --virtual-network vnet1 --registration-enabled true
```

〔補足：ドキュメントの例は短いフラグ（`-z`・`-a`）で書かれている。長いフラグ（`--zone-name`・`--ipv4-address`）は今回のページでは確認していない〕

> **引っかけ**：「`contoso.com`（頂点）を Azure のアプリに向けたい。CNAME は使えない」→ **エイリアスレコード**（A レコードとして Azure のリソースを指す）。
>
> **引っかけ**：ドメインを Azure DNS で管理しても、**レジストラの NS レコードを変更しないと**インターネットから引かれない（委任が要る）。

---

## 15. 負荷分散サービスの比較（タスク：ロードバランサーの構成）

| サービス | 層 | 範囲 | 主な機能 |
| --- | --- | --- | --- |
| **Azure Load Balancer** | **L4（TCP／UDP）** | リージョン | 高スループット・低遅延。**公開（パブリック）**と**内部（インターナル）**。SKU：**Standard**（Basic は 2025-09-30 廃止）／Gateway |
| **Application Gateway** | **L7（HTTP／HTTPS）** | リージョン | **URL パスベース・ホストヘッダーベースのルーティング**、**SSL／TLS 終端**、**WAF**。v2 の SKU：Basic／Standard_v2／WAF_v2（v1 は 2026-04-28 に廃止） |
| **Traffic Manager** | **DNS ベース** | グローバル | DNS の応答でリージョンのエンドポイントへ誘導。エンドポイントの正常性を監視 |
| **Front Door** | グローバルの HTTP(S) の入口 | グローバル | Microsoft のエッジネットワーク、配信の高速化、オリジンの負荷分散、ヘルスプローブ、WAF |

> **引っかけ**：「**URL パス**（/images と /api）で振り分けたい」「**WAF** が要る」→ **Application Gateway**（Load Balancer は L4 でパスを見ない）。「**非 HTTP の TCP／UDP** を分散」→ Load Balancer。「リージョンをまたいで **DNS で**振り分け」→ Traffic Manager。

---

## 16. Azure Load Balancer の構成とトラブルシューティング（タスク）

### 16.1 構成要素

| 要素 | 内容 |
| --- | --- |
| **フロントエンド IP 構成** | クライアントが接続する IP。**パブリック IP なら公開 LB**、**プライベート IP なら内部 LB** |
| **バックエンドプール** | 負荷を受ける VM／スケールセットの NIC。Standard は最大 5,000 |
| **正常性プローブ** | バックエンドの状態を確認。Standard は **TCP・HTTP・HTTPS**（Basic は TCP と HTTP） |
| **負荷分散規則** | フロントエンドのポート → バックエンドのポート、プローブの関連付け |
| **受信 NAT 規則** | 特定のポートを**特定の1台の VM**に転送（RDP/SSH など） |
| **送信規則** | バックエンドの送信（SNAT）の構成 |
| **HA ポート** | **内部 Standard LB** で、フロントエンド・バックエンドのポートを **0**、プロトコルを **All** にし、全ポートを分散（NVA の可用性構成など） |

- **分散モード**：既定は**5タプルハッシュ**（送信元 IP・送信元ポート・宛先 IP・宛先ポート・プロトコル）。**セッション永続**：**Client IP（2タプル）**／**Client IP とプロトコル（3タプル）**。
- **Standard の LB は「既定で受信を閉じる」**。**NSG で許可しないと通らない**。
- **すべてのプローブが失敗**すると、Standard では**確立済みの TCP フローは継続**する。

```bash
az network lb create --resource-group rg-net --name lb1 --sku Standard \
  --public-ip-address pip-lb --frontend-ip-name fe1 --backend-pool-name be1
az network lb probe create --resource-group rg-net --lb-name lb1 --name probe80 --protocol tcp --port 80
az network lb rule create --resource-group rg-net --lb-name lb1 --name rule80 --protocol tcp \
  --frontend-port 80 --backend-port 80 --frontend-ip-name fe1 --backend-pool-name be1 --probe-name probe80
```

### 16.2 トラブルシューティングの観点

| 症状 | 確認すること |
| --- | --- |
| バックエンドが **Unhealthy** | **プローブの種類・ポート・パス**がアプリと合っているか、VM 上でそのポートがリッスンしているか、**NSG が AzureLoadBalancer タグ（受信の既定規則 65001）を拒否していないか** |
| クライアントから届かない | **NSG が許可しているか**（Standard は既定で閉）、規則のポート、フロントエンドの IP |
| 一部のクライアントだけ偏る | 分散モード（5タプル／セッション永続）の理解 |
| メトリクスで確認 | **Data Path Availability**（データパスの可用性）、**Health Probe Status**（正常性プローブの状態）。集計は**平均**を推奨 |

〔補足：トラブルシューティングの個別ページ（AzureLoadBalancer タグ・リスナーの観点）は今回のページ調査では取得できなかった。NSG の既定規則 AllowAzureLoadBalancerInBound（65001）は確認済み〕

> **引っかけ**：「**内部 LB**」は VNet 内向けで、フロントエンドは**プライベート IP**。「公開 LB」はパブリック IP。インターネット向けの Web を内部 LB だけで公開はできない。
>
> **引っかけ**：「LB 経由でバックエンドの Web に届かない。VM 内のサービスは動いている」→ **NSG** が受信のポートを許可しているか（Standard は閉じが既定）と、**プローブ**が成功しているかを確認。

---

## 17. 判断の型（まとめ）

| 状況 | 答え |
| --- | --- |
| 2つの VNet を同じリージョンでつなぐ | VNet ピアリング（双方向、アドレス空間は重複させない） |
| 別リージョンの VNet をつなぐ | グローバル VNet ピアリング |
| ハブ経由でスポーク同士を通信させる | ハブに NVA、UDR（次ホップ：仮想アプライアンス）、転送トラフィックを許可 |
| 全インターネット向け通信をファイアウォールへ | 0.0.0.0/0 の UDR（次ホップ：仮想アプライアンス）をサブネットに関連付け |
| VM にパブリック IP なしで RDP／SSH | Azure Bastion |
| ある NIC に効く規則を確認 | 有効なセキュリティ規則、Network Watcher（IP flow verify） |
| ストレージを特定のサブネットからだけに | サービスエンドポイント＋ストレージの VNet 規則 |
| オンプレミスからストレージへ閉域で | プライベートエンドポイント＋プライベート DNS ゾーン |
| 頂点ドメインを Azure のリソースに向ける | エイリアスレコード |
| URL パスで振り分け・WAF | Application Gateway |
| TCP／UDP の L4 分散 | Load Balancer（Standard） |

---

## 出典（確認した事実の URL）

すべて learn.microsoft.com/en-us/azure/ 配下。取得日 2026-12-10。

| 事実 | URL（パス） |
| --- | --- |
| VNet・サブネット（予約アドレス・/29 〜 /2・範囲・委任） | virtual-network/virtual-networks-faq ／ virtual-network-manage-subnet |
| GatewaySubnet・AzureBastionSubnet の大きさ | vpn-gateway/vpn-gateway-about-vpn-gateway-settings ／ bastion/bastion-overview |
| 既定の送信アクセス | virtual-network/ip-services/default-outbound-access |
| ピアリング（状態・オプション・非推移・サイズ変更） | virtual-network/virtual-network-peering-overview ／ virtual-network-manage-peering |
| パブリック IP（Basic 廃止・Standard の既定） | virtual-network/ip-services/public-ip-addresses |
| システムルート・次ホップ・経路選択・ルートテーブル | virtual-network/virtual-networks-udr-overview ／ tutorial-create-route-table ／ diagnose-network-routing-problem |
| Network Watcher のツール・NSG フローログの廃止 | network-watcher/network-watcher-overview |
| NSG（優先度・既定規則・評価順）・ASG | virtual-network/network-security-groups-overview ／ network-security-group-how-it-works ／ application-security-groups ／ tutorial-filter-network-traffic |
| Bastion の SKU | bastion/bastion-overview ／ bastion-sku-comparison ／ configuration-settings |
| サービスエンドポイント | virtual-network/virtual-network-service-endpoints-overview ／ tutorial-restrict-network-access-to-resources |
| プライベートエンドポイントと DNS | private-link/private-endpoint-overview ／ private-endpoint-dns ／ create-private-endpoint-cli |
| Azure DNS（レコード・エイリアス・自動登録・上限） | dns/dns-zones-records ／ dns-alias ／ private-dns-autoregistration ／ private-dns-overview ／ azure-resource-manager/management/azure-subscription-service-limits |
| Load Balancer（SKU・分散モード・HA ポート・プローブ） | load-balancer/load-balancer-overview ／ skus ／ distribution-mode-concepts ／ load-balancer-ha-ports-overview |
| Application Gateway・Traffic Manager・Front Door | application-gateway/overview ／ traffic-manager/traffic-manager-overview ／ frontdoor/front-door-overview |
