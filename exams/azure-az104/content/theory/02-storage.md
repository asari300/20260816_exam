---
title: ストレージの実装と管理（ストレージアカウント・アクセス制御・Azure Files・Blob）
order: 2
field: ストレージの実装と管理
desc: ストレージアカウントの種類と冗長性・暗号化・ファイアウォールと仮想ネットワーク・SAS と保存されたアクセスポリシー・アクセスキー・Azure Files の ID ベース認証・オブジェクトレプリケーション・AzCopy と Storage Explorer・Azure Files と Blob コンテナー・アクセス層・論理的な削除・スナップショット・ライフサイクル管理・バージョン管理
---

# ストレージの実装と管理（ストレージアカウント・アクセス制御・Azure Files・Blob）

この分野は学習ガイドで **15〜20%**（このリポジトリの weight は中央値の 17.5%）。出題は「**どの冗長性・どの層を選ぶか**」「**どの認可方式でアクセスさせるか**」「**誤削除からどう戻すか**」の3系統が中心。数値（日数・個数・時間）と、機能同士の**前提条件**（例：オブジェクトレプリケーションにはバージョン管理が要る）が問われやすい。

| 学習ガイドの項目（言い換え） | 節 |
| --- | --- |
| ストレージのファイアウォールと仮想ネットワークを構成する | 5 |
| 共有アクセス署名（SAS）トークンを作成して使う | 6 |
| 保存されたアクセスポリシーを構成する | 7 |
| アクセスキーを管理する | 8 |
| Azure Files の ID ベースのアクセスを構成する | 9 |
| ストレージアカウントを作成・構成する | 2 |
| ストレージの冗長性を構成する | 3 |
| オブジェクトレプリケーションを構成する | 10 |
| ストレージアカウントの暗号化を構成する | 4 |
| Storage Explorer と AzCopy でデータを管理する | 11 |
| Azure Files のファイル共有を作成・構成する | 12 |
| Blob Storage のコンテナーを作成・構成する | 13 |
| ストレージ層を構成する | 14 |
| BLOB とコンテナーの論理的な削除を構成する | 15 |
| Azure Files のスナップショットと論理的な削除を構成する | 16 |
| BLOB のライフサイクル管理を構成する | 17 |
| BLOB のバージョン管理を構成する | 18 |

---

## 1. Azure Storage のサービスとストレージアカウント

**ストレージアカウント**は、Azure Storage のサービスをまとめる共有の入れ物（Azure のリソース）。1つのアカウントの中に次を持てる。

| サービス | 用途 |
| --- | --- |
| **Blob Storage** | 非構造化データ（オブジェクト）。コンテナーに blob を置く。Data Lake Storage Gen2（階層型名前空間）もここ |
| **Azure Files** | SMB／NFS のファイル共有 |
| **Queue Storage** | メッセージキュー |
| **Table Storage** | NoSQL のキー・属性ストア |

> **引っかけ**：**冗長性の設定はアカウント単位**で、中のすべてのサービス（Blob・Files・Queue・Table）に共通。冗長性の要件が違うデータは、別のストレージアカウントに分ける。

---

## 2. ストレージアカウントの作成と種類（タスク：ストレージアカウントの作成と構成）

### 2.1 アカウントの種類

| 種類（種別名） | 位置づけ | サポートする冗長性 |
| --- | --- | --- |
| Standard 汎用 v2（`StorageV2`） | **推奨の標準**。Blob・Files・Queue・Table | LRS／ZRS／GRS／RA-GRS／GZRS／RA-GZRS |
| Premium ブロック BLOB（`BlockBlobStorage`） | 低遅延の block blob | LRS／ZRS |
| Premium ファイル共有（`FileStorage`） | SSD のファイル共有 | LRS／ZRS |
| Premium ページ BLOB（`StorageV2`） | ページ blob（VM ディスク用など） | LRS |
| 汎用 v1（`Storage`）・BLOB（`BlobStorage`） | **従来型**。新規は汎用 v2 を使う | LRS／GRS／RA-GRS |

### 2.2 作成で決める項目

- **サブスクリプションとリソースグループ**、**ストレージアカウント名**（**グローバルで一意**。3〜24 文字、小文字と数字のみ）、**リージョン**。
- **パフォーマンス**（Standard／Premium）と**冗長性**（3 節）。
- 既定のアクセス層（**Hot／Cool／Cold**）。**Archive は既定の層にできない**。
- 階層型名前空間（Data Lake Storage Gen2）、SFTP、NFS v3 などの有効化。これらを有効にすると、一部の機能（バージョン管理・オブジェクトレプリケーションなど）が**使えなくなる**。

```bash
az storage account create --name stappdata001 --resource-group rg-app \
  --location japaneast --sku Standard_GRS --kind StorageV2 --access-tier Hot
```

〔補足：`--sku` の値は `Standard_LRS` `Standard_ZRS` `Standard_GRS` `Standard_RAGRS` `Standard_GZRS` `Standard_RAGZRS` の形式。今回のページ調査では確認していない〕

---

## 3. 冗長性（タスク：ストレージの冗長性を構成する）

### 3.1 比較表

| 冗長性 | コピー | 耐久性（1年あたり、ドキュメントの記載） | 防げる障害 | 副リージョンの読み取り |
| --- | --- | --- | --- | --- |
| **LRS** | 1つのデータセンター内で3コピー | 11 ナイン | ドライブ・サーバー・ラックの障害 | なし |
| **ZRS** | **3つ以上の可用性ゾーン**に同期コピー | 12 ナイン | データセンター（ゾーン）の障害 | なし |
| **GRS** | 主リージョンで **LRS**＋副リージョンへ**非同期**コピー | 16 ナイン | リージョン障害（フェールオーバーが必要） | **RA-GRS にすれば可** |
| **GZRS** | 主リージョンで **ZRS**＋副リージョンへ非同期コピー | 16 ナイン | ゾーン障害とリージョン障害 | **RA-GZRS にすれば可** |

- 副リージョンでは常に **LRS** で同期コピーされる。GRS と GZRS の違いは、**主リージョンでの複製が LRS か ZRS か**。
- **副リージョンは主リージョンで決まり（ペアリージョン）、変更できない**。
- 副リージョンへは非同期のため、主リージョン障害時に**直近の書き込みを失いうる**（RPO）。ドキュメントでは「ジオ優先レプリケーション」で Block Blob の RPO を **15 分以下**にできるとされる。
- GRS／GZRS は、フェールオーバーしないと副リージョンを**読み書きできない**。**RA-GRS／RA-GZRS** なら、副リージョンを常時**読み取り専用**で使える。副エンドポイントはアカウント名に **`-secondary`** を付けたもの（例：`myaccount-secondary.blob.core.windows.net`）。アクセスキーは主と副で同じ。
- フェールオーバー後は副リージョンが主になり、読み書きできる。

### 3.2 サービスごとの対応

| サービス | 制約 |
| --- | --- |
| Blob・Queue・Table | すべての冗長性を選べる |
| **Azure Files** | **RA-GRS と RA-GZRS は使えない**（LRS／ZRS／GRS／GZRS） |
| マネージドディスク | LRS と ZRS（ZRS は制限あり） |
| **Archive 層（Blob）** | **LRS・GRS・RA-GRS のみ**。**ZRS・GZRS・RA-GZRS では使えない** |

> **引っかけ**：「Archive 層を使いたいが、ゾーン障害にも備えたい」→ ZRS／GZRS アカウントでは Archive が使えない。**Archive 層を使うアカウントは LRS／GRS／RA-GRS**。
>
> **引っかけ**：Archive 層の blob があるアカウントの冗長性を変えるには、**先にすべての archived blob を online 層へ rehydrate** する必要がある。

> **引っかけ**：冗長性は**データの破損・誤削除からは守らない**。ミスによる削除や上書きは**全コピーに同時に反映される**。そこは論理的な削除・バージョン管理・バックアップの役割（15・18 節）。

---

## 4. 暗号化（タスク：ストレージアカウントの暗号化を構成する）

| 項目 | 内容 |
| --- | --- |
| 保存時の暗号化 | **常に有効**（256 ビット AES）。**無効にできない** |
| 既定のキー | **Microsoft が管理するキー** |
| **カスタマー マネージド キー（CMK）** | キーを **Azure Key Vault**（または Managed HSM）に置く。**ソフト削除と消去保護（purge protection）が必須**、RSA／RSA-HSM キー。キーの新しいバージョンを作ってローテーションする（自動・手動のバージョン更新） |
| **インフラストラクチャ暗号化**（二重暗号化） | **アカウント作成時にしか有効にできず、後から変更できない** |
| 暗号化スコープ | コンテナーまたは blob 単位で別のキーを使う |
| 転送中の暗号化 | **「安全な転送が必須」は新規アカウントで既定で有効**。最小 TLS バージョンはポータルで作ると **TLS 1.2** が既定 |

- CMK の ID：作成時に CMK を構成するなら**ユーザー割り当てマネージド ID**が必要。既存アカウントならユーザー割り当て・システム割り当てのどちらも使える。
- Key Vault は別のテナントやリージョンにあってもよい。

> **引っかけ**：「暗号化を有効にする」という選択肢は**不要**（常に有効）。選ぶのは「**誰がキーを管理するか**（Microsoft か自分か）」と「二重にするか」。
>
> **引っかけ**：二重暗号化（インフラストラクチャ暗号化）は**後から有効化できない**。要件にあるなら作成時に指定する。

---

## 5. ストレージのファイアウォールと仮想ネットワーク（タスク：ファイアウォールと仮想ネットワークを構成する）

既定では、**インターネットを含むどのネットワークからも**接続を受け付ける。**既定のアクション**を **Deny**（拒否）に変えて初めて、許可規則（ネットワークルール）が意味を持つ（**Deny にしないとルールは効かない**）。

### 5.1 規則の種類

| 規則 | 内容 |
| --- | --- |
| **仮想ネットワークの規則** | サブネットを許可する。サブネットに**サービスエンドポイント**（`Microsoft.Storage`）が必要。アカウントあたり最大 **400**。`Microsoft.Storage.Global` なら任意のリージョンのストレージ |
| **IP ネットワーク規則** | **パブリック IP**（CIDR か単一 IP）を許可する。**プライベート IP（RFC 1918）は指定できない** |
| **リソースインスタンス規則** | 特定の Azure リソース（例：特定の Azure サービスのインスタンス）を許可する |
| **信頼された Azure サービスの例外** | 信頼されたサービス（Azure Backup など）からのアクセスを許可する。**他のネットワーク制限より優先**される |

- IP 規則は、**ストレージと同じリージョンの Azure から来る要求には効かない**。同じリージョンのリソースは**仮想ネットワーク規則**で許可する。
- サービスエンドポイントを持つサブネットは**プライベート IP**で接続するので、IP 規則は適用されない。
- ファイアウォールの規則は**データプレーンの要求**にだけ作用する。

```bash
az storage account update --resource-group rg-app --name stappdata001 --default-action Deny
az storage account network-rule add --resource-group rg-app --account-name stappdata001 --ip-address 203.0.113.0/24
az storage account network-rule add --resource-group rg-app --account-name stappdata001 --vnet-name vnet1 --subnet snet-app
# 信頼されたサービスの例外
az storage account update --resource-group rg-app --name stappdata001 --bypass Logging Metrics AzureServices
```

### 5.2 サービスエンドポイントとプライベートエンドポイント

| 観点 | サービスエンドポイント | プライベートエンドポイント |
| --- | --- | --- |
| 仕組み | サブネットを有効化。トラフィックは Azure バックボーン。サービスの IP は**パブリックのまま** | VNet 内に**プライベート IP を持つ NIC**を作り、サービスにひも付ける（Private Link） |
| ファイアウォール | 仮想ネットワーク規則で許可 | アカウントのパブリックアクセスを閉じられる |
| オンプレミスから | **使えない**（VNet 内の VM のみ） | **VPN・ExpressRoute 経由で使える** |
| DNS | 不要 | **要**（Private DNS ゾーン `privatelink.blob.core.windows.net` など） |

詳細は 04-network の章で扱う。

---

## 6. 共有アクセス署名 SAS（タスク：SAS トークンを作成して使う）

SAS は、**ストレージのリソースへの期限つきの委任アクセス**を、URI に付ける**トークン**として渡す仕組み（クライアント側で生成。ストレージは発行を記録しない）。

### 6.1 SAS の3種類

| 種類 | 署名に使うもの | 対象 | 要点 |
| --- | --- | --- | --- |
| **ユーザー委任 SAS** | **Microsoft Entra の資格情報**（ユーザー委任キー） | Blob（Data Lake 含む）・Queue・Table・Files | **Microsoft の推奨**。アカウントキーを使わない。**保存されたアクセスポリシーは使えない**（アドホック SAS のみ） |
| **サービス SAS** | **ストレージアカウントキー** | 1つのサービスのリソース | **保存されたアクセスポリシーを使える** |
| **アカウント SAS** | **ストレージアカウントキー** | 1つ以上のサービス | サービスレベルの操作（サービスのプロパティの取得・設定）も委任できる。アドホックのみ |

- ユーザー委任キーを得るには、Entra のプリンシパルに `Microsoft.Storage/storageAccounts/blobServices/generateUserDelegationKey` を含むロールが要る。
- SAS の形：**アドホック SAS**（開始・終了・権限を URI に含める）か、**保存されたアクセスポリシーを参照する SAS**。

### 6.2 ベストプラクティス（ドキュメントの記載）

- **常に HTTPS** で作成・配布する。
- 可能なら**ユーザー委任 SAS**。
- 有効期限は**短く**。**最小権限**（読み取り専用など）。
- **失効の計画**を持つ（保存されたアクセスポリシー、またはキーの再生成）。
- 開始時刻は現在時刻にしない（**クロックスキュー**。少なくとも 15 分前にするか、指定しない）。
- 作成時の注意：SAS の**発行は監査できない**。権限を持つ誰でも作れる。共有キー認証を禁止すると、アカウントキーで署名する SAS を防げる。
- アカウントの **SAS 有効期限ポリシー**で、推奨の最大期間を定められる（サービス SAS・アカウント SAS が対象。超えると警告とログ）。

> **引っかけ**：「SAS を**取り消したい**」。アドホック SAS は個別に取り消せない。**保存されたアクセスポリシーを参照するサービス SAS**なら、ポリシーを削除・変更するだけで失効できる（アカウントキーの再生成は、そのキーで署名した SAS をすべて失効させる）。
>
> **引っかけ**：「アカウントキーを使わずに SAS を出したい」→ **ユーザー委任 SAS**。ただしこれは Blob（と Data Lake、Queue、Table、Files）向けで、**保存されたアクセスポリシーは使えない**。

---

## 7. 保存されたアクセスポリシー（タスク：保存されたアクセスポリシーを構成する）

- **コンテナー・ファイル共有・キュー・テーブル**に定義する、SAS の制約（開始時刻・終了時刻・権限）の入れ物。
- **サービス SAS だけ**が参照できる（ユーザー委任 SAS・アカウント SAS は不可）。参照すると、SAS はポリシーの制約を継承する。
- **1つのコンテナーあたり最大 5 つ**のポリシー。
- ポリシーを**削除・変更**すれば、それを参照する SAS をアカウントキーの再生成なしに失効できる。

```bash
# コンテナーに保存されたアクセスポリシーを作る
az storage container policy create --account-name stappdata001 --container-name docs \
  --name read-only-policy --permissions r --expiry 2027-12-31T00:00Z --auth-mode login
# ポリシーを参照するサービス SAS を作る
az storage container generate-sas --account-name stappdata001 --name docs \
  --policy-name read-only-policy --auth-mode login --as-user
```

〔補足：上のコマンドのフラグ（`--permissions` `--expiry` `--as-user` など）は記憶に基づき、今回のページ調査では確認していない。試験では「ポリシーを作り、SAS から参照する」という流れを押さえる〕

---

## 8. アクセスキーと認可方式の比較（タスク：アクセスキーを管理する）

### 8.1 アクセスキー

- アカウントには**2つのキー（key1／key2、512 ビット）** がある。**ローテーション**のために2つあり、通常は key1 を使い、ローテーション時に key2 に切り替える。
- キーは**アカウントへの全権限**。Microsoft は **Key Vault と Microsoft Entra ID** の使用を推奨している。
- **キーの有効期限ポリシー**を設定すると、ローテーションのリマインダーになる（Azure Policy で違反を監視できる）。
- **共有キーでの認可を禁止**（`AllowSharedKeyAccess` を false）できる。すると**サービス SAS とアカウント SAS は使えなくなる**が、**ユーザー委任 SAS（Entra 由来）は使える**。

```bash
az storage account keys list --resource-group rg-app --account-name stappdata001
az storage account keys renew --resource-group rg-app --account-name stappdata001 --key primary
```

> **引っかけ**：キーの再生成のコマンドの値は **`primary`／`secondary`**（`key1` ではない）。再生成すると、そのキーで署名した SAS と、そのキーを使うアプリはすべて動かなくなる。

### 8.2 認可方式の比較

| 方式 | 何で認証 | 権限の粒度 | 取り消し | 推奨度 |
| --- | --- | --- | --- | --- |
| **Microsoft Entra ID**（RBAC） | Entra のユーザー・グループ・マネージド ID | RBAC のデータロール（Storage Blob Data Reader／Contributor／Owner など） | ロールの割り当てを外す | **最も推奨** |
| 共有キー（アカウントキー） | アカウントキー | **アカウント全体の全権限** | キーを再生成 | 避ける |
| SAS（ユーザー委任） | Entra 資格情報 | SAS に指定した範囲・権限・期限 | 有効期限、またはキー（ユーザー委任キー）の失効 | 推奨（SAS を使うなら） |
| SAS（サービス／アカウント） | アカウントキー | 同上 | 保存されたアクセスポリシー、またはキーの再生成 | 条件つき |
| 匿名（公開）アクセス | なし | コンテナーまたは blob の**読み取り** | 公開設定を外す | 既定で禁止 |

- **匿名アクセス**：新規アカウントの既定の構成では**禁止**。コンテナーのアクセスレベルの既定は **Private**。
- Entra ID の認可には、データロール（`DataActions`）が必要。**管理プレーンの Owner・Contributor は、データを読めない**（`--auth-mode login` で Entra を使う場合）。〔補足：`--auth-mode login` は標準的な CLI の書き方だが、今回のページ調査では確認していない〕

> **引っかけ**：サブスクリプションの **Owner／Contributor** でも、**Entra 認可の blob の読み取りには `Storage Blob Data *` ロールが要る**。「Owner なのに blob が見えない」はこれ。ただし Owner／Contributor は**アカウントキーを取得**でき、キーなら読める。

---

## 9. Azure Files の ID ベースのアクセス（タスク：Azure Files の ID ベースのアクセスを構成する）

**SMB のファイル共有**に対し、アカウントキーでなく**ID**でアクセスさせる。**NFS 共有には対応していない**。Azure Files は **Kerberos** で認証する。

### 9.1 ID ソースの比較

| ID ソース | 向く環境 | 要点 |
| --- | --- | --- |
| **オンプレミスの AD DS** | 既存の AD DS があり、クライアントがドメインコントローラーに届く | ユーザーを **Microsoft Entra ID に同期**（Microsoft Entra Connect か cloud sync）する必要。**ハイブリッドユーザー**のみ |
| **Microsoft Entra Domain Services** | Azure でマネージドドメインを使う | クライアントをマネージドドメインに参加。**クラウド専用・ハイブリッドの両方**のユーザー |
| **Microsoft Entra Kerberos** | クラウド中心やハイブリッド、Entra 参加（Entra join）のクライアント、FSLogix プロファイル | **ドメインコントローラーへの接続が不要**。ハイブリッドとクラウド専用の ID（Windows。Linux のユーザー認証は非対応） |

- **1つのストレージアカウントで使える ID ソースは1つ**で、アカウント内のすべての共有に適用される。
- どの ID ソースでも、ストレージアカウントの SMB セキュリティ設定で **Kerberos** を有効にする。

### 9.2 権限は2層

1. **共有レベルの権限**：Azure RBAC のロール（**Storage File Data SMB Share Reader／Contributor／Elevated Contributor** など）を、ユーザーやグループに割り当てる。
2. **ディレクトリ・ファイルレベルの権限**：Windows の **NTFS ACL**（エクスプローラーまたは `icacls`）。

ファイルやディレクトリにアクセスするには、**共有レベルの権限と、ファイル／ディレクトリの権限の両方**が要る。ネットワーク接続は別途構成する。

> **引っかけ**：共有レベルの RBAC ロールだけでは中のファイルを操作できない。**NTFS ACL** も要る。逆に、ACL だけでも共有に入れない。
>
> **引っかけ**：AD DS を使う場合、「AD にだけいるユーザー」には共有レベル権限を割り当てられない。**Entra ID に同期されたハイブリッドユーザー**でなければならない。

---

## 10. オブジェクトレプリケーション（タスク：オブジェクトレプリケーションを構成する）

**block blob を、ソースとデスティネーションのストレージアカウント間で非同期にコピー**する機能。リージョンの近くで読む（低遅延）、複数リージョンで処理する、などの用途。

### 10.1 前提条件

| 条件 | 内容 |
| --- | --- |
| **変更フィード（change feed）** | **ソース**アカウントで有効 |
| **バージョン管理** | **ソースとデスティネーションの両方**で有効 |
| アカウントの種類 | **汎用 v2 または Premium ブロック BLOB** |
| 対象 | **block blob のみ**（追加 BLOB・ページ BLOB は不可）。**階層型名前空間のアカウントは不可** |

### 10.2 動作

- ポリシーは**デスティネーションのアカウントに作り**、そのポリシー ID をソースに関連付ける（ソースとデスティネーションで ID を一致させる）。
- ソースは**最大2つ**のデスティネーションに複製できる（デスティネーションあたり1ポリシー）。**1ポリシーあたり最大 1,000 ルール**。
- ルールの既定では、**ルール作成後に追加された blob だけ**が複製される（既存分も複製するよう指定できる）。プレフィックスのフィルターで絞れる。
- ポリシー作成後、デスティネーションのコンテナーへの**書き込みは 409 (Conflict)** で失敗する（読み取りと削除は可）。
- **スナップショットは複製されない**。blob と、そのバージョンが複製される。
- **ソースかデスティネーションの blob が Archive 層に移ると、複製は失敗**する。
- 複製元と複製先の層は違ってよい（Hot／Cool／Cold）。ソース側の層の変更は、デスティネーションに反映されない。
- **別のサブスクリプションや別のテナント**とも複製できる。ただし**2023-12-15 以降に作成したアカウントでは、既定でテナントをまたぐ複製が無効**（`AllowCrossTenantReplication` が false）。
- 複製メトリクス：保留中の操作数、保留中のバイト数。

> **引っかけ**：「変更フィードとバージョン管理を**両方のアカウントで**有効にする」ではない。**変更フィードはソースだけ**、**バージョン管理は両方**。
>
> **引っかけ**：デスティネーションに**書き込めない**（409）のは、ポリシーが有効な間だけ。書き込むにはルールかポリシーを削除する。

---

## 11. Azure Storage Explorer と AzCopy（タスク：データの管理）

### 11.1 AzCopy v10（コマンドラインのコピー・同期ツール）

| コマンド | 用途 |
| --- | --- |
| `azcopy login` | Entra ID でサインイン（`--tenant-id` を付けられる）。`azcopy login status` / `azcopy logout` |
| `azcopy copy "<ソース>" "<宛先>" --recursive` | コピー（ローカル⇔Blob／Files、アカウント間） |
| `azcopy sync "<ソース>" "<宛先>"` | **同期（一方向）**。既定で名前と最終更新時刻を比べる。`--compare-hash` で MD5 比較。`--delete-destination true|prompt|false` |
| `azcopy make "https://<アカウント>.blob.core.windows.net/<コンテナー>"` | コンテナー／ファイル共有を作る |
| `azcopy list` / `azcopy remove` | 一覧／削除 |
| `azcopy jobs list|show|resume|remove|clean` | ジョブの管理・**再開** |

- **認可の2通り**：`azcopy login`（Entra ID）、または URL の末尾に **SAS トークン**を付ける。
- `azcopy login` を使う場合に必要なロール：ダウンロードは **Storage Blob Data Reader**、アップロードは **Storage Blob Data Contributor／Owner**。
- 日時の形式の注意：AzCopy で SAS の日時を渡すときは秒まで含む `+%Y-%m-%dT%H:%M:%SZ` の形式。
- 〔補足：アカウント間のコピーはサービス間（サーバー間）で行われ、データはクライアントを経由しない、と一般に説明されるが、今回確認したページでは直接の記述を確認していない〕

```bash
azcopy login --tenant-id <テナントID>
azcopy copy "C:\data\*" "https://stappdata001.blob.core.windows.net/docs" --recursive
azcopy sync "C:\data" "https://stappdata001.blob.core.windows.net/docs" --delete-destination=false
```

### 11.2 Azure Storage Explorer（GUI ツール）

- Entra アカウントでサインインして使うのが基本。**管理プレーンとデータプレーンの両方の権限**が要る。
- 接続方法：Entra アカウント、アカウント名とキー、SAS（URL）、公開アクセスなど。
- 〔補足：ローカルエミュレーター（Azurite）への接続、ACL の管理、SAS の生成機能は一般に知られるが、今回のページ調査では確認していない〕

> **引っかけ**：`azcopy sync` は**一方向**。「両方向に同期」はできない。宛先で余計なファイルを消すかは `--delete-destination`（**既定では消さない**）。

---

## 12. Azure Files のファイル共有（タスク：ファイル共有の作成と構成）

- **共有**（share）を作り、クォータ（容量）を決める。SMB と NFS がある（NFS はプロトコルの選択を作成時に行う）。
- **層（性能）**：Premium の SSD 共有（`FileStorage`）と、Standard の共有（Transaction optimized／Hot／Cool）がある。〔補足：Standard の各層の名前は一般的な知識。今回のページ調査では確認していない〕
- **冗長性**：LRS／ZRS／GRS／GZRS。**RA-GRS／RA-GZRS は不可**。Premium（SSD）は LRS／ZRS。**ドキュメントは Azure Files には ZRS を推奨**（ゾーンが使えなくなっても、クライアントの再マウントが不要）。
- マウント：Windows は `net use` か PowerShell、Linux は `mount -t cifs`。**ポート 445（SMB）が通ること**が前提。〔補足：445 の話は一般的な知識〕
- 論理的な削除（共有単位）とスナップショットは 16 節。

---

## 13. Blob のコンテナー（タスク：Blob コンテナーの作成と構成）

- **コンテナー**はアカウント直下の blob の入れ物。名前は小文字・数字・ハイフンなど。
- **アクセスレベル**：**Private（既定）**／Blob（blob への匿名読み取り）／Container（コンテナーの一覧と blob の匿名読み取り）。ただし**アカウントで匿名アクセスを禁止**していれば公開できない。
- blob の種類：**ブロック blob**（一般のファイル）／**追加 blob**（ログの追記）／**ページ blob**（VM の非管理ディスクなど）。**層の変更はブロック blob のみ**。
- コンテナーに対する設定：保存されたアクセスポリシー（7 節）、不変ストレージ（イミュータブル、時間ベースの保持と訴訟ホールド）、層、メタデータ。
- コンテナーの**論理的な削除**は 15 節。

```bash
az storage container create --account-name stappdata001 --name docs --auth-mode login
az storage blob upload --account-name stappdata001 --container-name docs --name a.txt --file ./a.txt --auth-mode login
```

〔補足：上のコマンドは標準的な書式だが、今回のページ調査では確認していない〕

---

## 14. アクセス層（タスク：ストレージ層の構成）

### 14.1 層の比較

| 層 | 種類 | 最低保持（早期削除の対象） | アクセス遅延 | 向く用途 |
| --- | --- | --- | --- | --- |
| **Hot** | online | なし | ミリ秒 | 頻繁に読み書き |
| **Cool** | online | **30 日** | ミリ秒 | 短期のバックアップ、たまに読むデータ |
| **Cold** | online | **90 日** | ミリ秒 | めったに読まないが、すぐ取り出す必要あり |
| **Archive** | **offline** | **180 日** | **時間単位**（rehydrate が要る） | 長期保管、コンプライアンス |

- 最低保持日数より前に**削除・上書き・別の層へ移動**すると、**早期削除の料金**が日割りで発生する（汎用 v2 アカウントの blob に適用。Blob ストレージアカウントの Cool／Cold には最低保持日数が無い）。
- **Archive の blob は読めない**。読むには **rehydrate**（online の層に戻す）。優先度は Standard か High で、**最大で約 15 時間**かかる。メタデータとインデックスタグは読める。
- 層を戻す方法は2つ：**Set Blob Tier**（層の変更）か、**Copy Blob**（別の blob にコピー。Archive から戻す標準的な方法。早期削除の料金を避けられるが、2つ分の容量料金が掛かる）。
- 温かい層→冷たい層への変更は**即時**。Cool／Cold→Hot も即時。
- **ライフサイクル管理では Archive から online への rehydrate はできない**。
- **既定のアカウント層**は **Hot／Cool／Cold**。**Archive は既定にできない**。個別の blob に層が明示されていないと、既定の層が推定される（ポータルでは「Hot (inferred)」と表示）。
- Premium ブロック BLOB アカウントでは、Set Blob Tier やライフサイクル管理による**層の変更は使えない**。
- 層は**ブロック blob のみ**（追加・ページ blob は層の変更不可）。

> **引っかけ**：「**すぐに読める**がめったにアクセスしない」→ **Cold**（Archive は読めるまで数時間）。
>
> **引っかけ**：Cool に 10 日置いて Hot に戻した → **早期削除の料金**（30 日に満たない分）。「戻すので Archive の rehydrate のときのように Copy Blob を使う」のは、早期削除の料金を回避するための手段。

---

## 15. Blob とコンテナーの論理的な削除（タスク：論理的な削除の構成）

| 項目 | Blob の論理的な削除 | コンテナーの論理的な削除 |
| --- | --- | --- |
| 守る対象 | **個々の blob・スナップショット・バージョン** | **コンテナー全体（中身とも）** |
| 保持期間 | **1〜365 日** | **1〜365 日**（既定 7 日） |
| 復元の操作 | **Undelete Blob** | **Restore Container** |
| 上書き時 | 上書き前の状態の**論理的に削除されたスナップショット**が自動で作られる（バージョン管理が有効ならバージョン） | — |
| 守らない場面 | **コンテナーやアカウントの削除**、メタデータ・プロパティの書き換え | **アカウントの削除**、コンテナー内の個々の blob の削除 |

- **両方を有効にするのが推奨**（守る範囲が補完関係）。最短の保持は **7 日以上**が推奨。
- **コンテナーを復元しても、中の blob の論理的な削除の保持期間が短ければ、blob はすでに消えている**ことがある。2つの保持期間を揃える。
- コンテナーは**元の名前でしか復元できない**。同名の新しいコンテナーを作ったら、復元できない（先に消すか名前を変える）。
- 有効化は**遡って効かない**（有効化前に削除したものは戻らない）。保持期間の変更も、変更後に削除されたものにだけ効く。
- コンテナー復元に必要な最小権限の組み込みロールは **Storage Blob Data Contributor**。
- **ストレージアカウント自体の削除は守れない**。アカウントの削除を防ぐには、**リソースロック**を付ける（01 章 11 節）。
- 論理的に削除されたデータは、**アクティブなデータと同じ料金**で課金される。
- 〔補足：論理的な削除が新規アカウントで既定で有効かどうかは、blob については今回確認していない〕

```bash
az storage account blob-service-properties update --account-name stappdata001 --resource-group rg-app \
  --enable-delete-retention true --delete-retention-days 14 \
  --enable-container-delete-retention true --container-delete-retention-days 14
```

〔補足：上のフラグ名は記憶に基づき、今回のページ調査では確認していない〕

> **引っかけ**：「コンテナーを誤って削除した。blob の論理的な削除は有効」→ **戻せない**。コンテナーの論理的な削除が別に必要。
>
> **引っかけ**：論理的な削除は**バックアップではない**。アカウント削除やランサムウェアなど広範な損失には **Azure Backup** などを併用する。

---

## 16. Azure Files のスナップショットと論理的な削除（タスク）

### 16.1 共有の論理的な削除

- **共有単位**で効く（**ファイル単位ではない**）。復元すると、共有と**中身（スナップショットを含む）** が削除前の状態に戻る。
- アカウント単位で設定（**そのアカウントの全共有に適用**）。**新規のアカウントでは既定で有効**。保持期間の**既定は 7 日**（範囲 1〜365 日）。
- 削除済みの共有を即座に完全削除するには、**undelete→論理的な削除を無効化→再度削除**の順。
- 削除済み共有でも、プロビジョニングした共有のクォータは期限までアカウントのクォータに計上される。

```bash
az storage account file-service-properties update --resource-group rg-app --account-name stappdata001 \
  --enable-delete-retention true --delete-retention-days 7
az storage share-rm list --resource-group rg-app --storage-account stappdata001 --include-deleted
az storage share-rm restore --name share1 --deleted-version <バージョン> --resource-group rg-app --storage-account stappdata001
```

### 16.2 共有スナップショット

- 共有の**読み取り専用**の、ある時点のコピー。**増分**で、SMB と NFS の両方に対応。
- **共有あたり最大 200 個**、最長 10 年間保持できる。
- **ファイルを誤って消した場合**は、論理的な削除ではなく**共有スナップショット**（または Azure Files のバックアップ）で戻す。

```bash
az storage share snapshot --name share1 --account-name stappdata001
```

> **引っかけ**：「共有の中のファイルを誤削除した」→ 共有の**論理的な削除では戻らない**（共有単位）。**共有スナップショット**で戻す。

---

## 17. Blob のライフサイクル管理（タスク：ライフサイクル管理の構成）

- **ルールベースのポリシー**（JSON）で、blob を**自動で冷たい層へ移動**したり**削除**したりする。**ポリシー自体は無料**（Set Blob Tier の操作は課金される）。
- 規則 = **条件**（作成日時・最終更新日時・最終アクセス日時）＋**アクション**（`tierToCool`／`tierToCold`／`tierToArchive`／`delete`。現在のバージョン・以前のバージョン・スナップショットのそれぞれ）＋**フィルター**（blob の種類・プレフィックス・blob インデックスタグ）。フィルターが複数なら **AND**。
- **最終アクセス日時**を条件にするには、**最終アクセス時刻の追跡を有効**にする。
- **ポリシーの追加・変更は、反映と最初の実行まで最大 24 時間**かかる。
- 対象：**汎用 v2・Premium ブロック BLOB・BLOB ストレージ**アカウントの**ブロック blob と追加 blob**。ただし**層の変更は Premium ブロック BLOB アカウントでは不可**。
- 制約：**rehydrate（Archive から online へ）には使えない**。1つの規則に最大 10 個のプレフィックスと 10 個のインデックスタグ条件。ポリシーは**全体を読み書き**（部分更新不可）。**不変（イミュータブル）なコンテナーの blob や、論理的に削除された blob には delete が効かない**（論理的な削除が有効なら、削除された blob は論理的な削除の状態になり保持期間を過ごす）。`$logs` `$web` などのシステムコンテナーには影響しない。
- 暗号化スコープを使う blob を Archive に移すことはできない。

> **引っかけ**：「30 日アクセスが無ければ Cool、90 日で Archive、365 日で削除」→ ライフサイクル管理。「Archive から**戻す**」は**ライフサイクルではできない**（Set Blob Tier か Copy Blob）。

---

## 18. Blob のバージョン管理（タスク：バージョン管理の構成）

- **アカウント単位**で有効にする。書き込みや削除のたびに**新しいバージョン**が作られ、**バージョン ID**（タイムスタンプ）で識別される。**現在のバージョン**は1つ、以前のバージョンは複数。
- スナップショット（**手動**・読み取り専用）との違い：バージョン管理は**自動**。課金はどちらも、blob・スナップショット・バージョンをまたいだ**固有のブロック**に対して。
- **以前のバージョンへ戻す**：希望のバージョンを現在の blob に**コピー**する。
- **ポイントインタイムリストア（block blob）** には、**論理的な削除・バージョン管理・変更フィードの3つ**が必要。
- バージョンが増えるとコストが増える。**ライフサイクル管理で以前のバージョンを層移動・削除**して抑える。
- 階層型名前空間のアカウントではバージョン管理を使えない。

```bash
az storage account blob-service-properties update --account-name stappdata001 --resource-group rg-app --enable-versioning true
```

### 18.1 保護機能の使い分け

| 守りたいもの・場面 | 使う機能 |
| --- | --- |
| 個々の blob の誤削除・誤上書き | Blob の論理的な削除、またはバージョン管理 |
| コンテナーの誤削除 | コンテナーの論理的な削除 |
| ストレージアカウント自体の誤削除 | **リソースロック**（CanNotDelete） |
| 共有内のファイルの誤削除 | Azure Files の共有スナップショット |
| 共有（丸ごと）の誤削除 | Azure Files の論理的な削除 |
| 広範な損失（ランサムウェアなど） | Azure Backup |
| 時点を指定してコンテナーを戻す | ポイントインタイムリストア（論理的な削除＋バージョン管理＋変更フィード） |
| 別リージョンに同じデータを持つ | オブジェクトレプリケーション（バージョン管理＋変更フィード） |

---

## 19. 判断の型（まとめ）

| 状況 | 答え |
| --- | --- |
| ゾーン障害とリージョン障害の両方に備え、副リージョンも読みたい | **RA-GZRS** |
| Archive 層を使いつつ、リージョン障害に備える | **GRS／RA-GRS**（ZRS 系は Archive 不可） |
| アカウントキーを使わず、期限つきで blob を貸したい | **ユーザー委任 SAS** |
| 発行済みの SAS を、キーを再生成せずに失効させたい | **保存されたアクセスポリシー**を参照するサービス SAS |
| 社内の AD ユーザーに Azure Files を AD の資格情報で使わせたい | AD DS 認証（Entra ID に同期）＋共有レベル RBAC＋NTFS ACL |
| クラウド専用の ID で、DC に届かないクライアントから Files を使いたい | **Microsoft Entra Kerberos** |
| 誤削除した blob を戻したい | Blob の論理的な削除（Undelete Blob）／バージョン管理 |
| 誤削除したコンテナーを戻したい | コンテナーの論理的な削除（Restore Container） |
| 古い blob を自動で安い層へ移し、期限で削除したい | ライフサイクル管理ポリシー |
| 別リージョンのアカウントへ block blob を非同期コピーしたい | オブジェクトレプリケーション（ソース：変更フィード＋バージョン管理、デスティネーション：バージョン管理） |
| 特定のサブネットとオフィスの IP からだけ受け付けたい | 既定アクションを Deny＋仮想ネットワーク規則＋IP ネットワーク規則 |
| ローカルのフォルダを Blob に一方向で同期したい | `azcopy sync` |

---

## 出典（確認した事実の URL）

すべて learn.microsoft.com/en-us/azure/ 配下。取得日 2026-12-10。

| 事実 | URL（パス） |
| --- | --- |
| 冗長性（耐久性の桁数・サポート表・RA-・Archive の制約・副エンドポイント） | storage/common/storage-redundancy |
| アクセス層（最低保持 30/90/180 日・rehydrate・既定層・Set Blob Tier と Copy Blob） | storage/blobs/access-tiers-overview |
| SAS の種類・ベストプラクティス・保存されたアクセスポリシー（1コンテナー 5 個） | storage/common/storage-sas-overview |
| オブジェクトレプリケーション（前提・上限・409・クロステナント） | storage/blobs/object-replication-overview |
| Blob の論理的な削除（1〜365 日・Undelete Blob） | storage/blobs/soft-delete-blob-overview |
| コンテナーの論理的な削除（既定 7 日・Restore Container・Storage Blob Data Contributor） | storage/blobs/soft-delete-container-overview |
| Azure Files 共有の論理的な削除（既定 7 日・1〜365 日） | storage/files/storage-files-prevent-file-share-deletion |
| Azure Files の ID ベース認証（3つの ID ソース・NFS 非対応） | storage/files/storage-files-active-directory-overview |
| ライフサイクル管理（24 時間・制約） | storage/blobs/lifecycle-management-overview |
| ストレージのファイアウォール（規則の種類・400・同一リージョンの注意） | storage/common/storage-network-security ／ storage-network-security-limitations ／ storage-network-security-set-default-access |
| アクセスキー・共有キー禁止・匿名アクセス | storage/common/storage-account-keys-manage ／ shared-key-authorization-prevent ／ authorize-data-access ／ storage/blobs/anonymous-read-access-prevent |
| 暗号化（AES 256・CMK 要件・二重暗号化）・転送中の暗号化 | storage/common/storage-service-encryption ／ customer-managed-keys-overview ／ infrastructure-encryption-enable ／ storage-require-secure-transfer ／ transport-layer-security-configure-minimum-version |
| バージョン管理・スナップショット・ポイントインタイムリストア・共有スナップショット（200 個） | storage/blobs/versioning-overview ／ snapshots-overview ／ point-in-time-restore-overview ／ storage/files/storage-snapshots-files |
| AzCopy v10・Storage Explorer | storage/common/storage-use-azcopy-v10 ／ storage-use-azcopy-blobs-synchronize ／ storage-use-azcopy-authorize-azure-active-directory ／ storage/storage-explorer/vs-azure-tools-storage-manage-with-storage-explorer |
