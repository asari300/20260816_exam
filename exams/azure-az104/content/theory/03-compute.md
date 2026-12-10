---
title: コンピュートリソースの展開と管理（ARM・Bicep・VM・コンテナー・App Service）
order: 3
field: コンピュートリソースの展開と管理
desc: ARM テンプレートと Bicep・仮想マシンの作成・ホストでの暗号化・サイズ変更・移動・ディスク・可用性セットとゾーン・仮想マシンスケールセット・Azure Container Registry・Container Instances・Container Apps・App Service プラン・スケール・証明書とカスタムドメイン・バックアップ・ネットワーク・デプロイスロット
---

# コンピュートリソースの展開と管理（ARM・Bicep・VM・コンテナー・App Service）

この分野は学習ガイドで **20〜25%**（このリポジトリの weight は中央値の 22.5%）。「**テンプレートで展開する**」「**VM とそのディスク・可用性を設計する**」「**コンテナーと App Service の使い分け**」が柱。製品の選択（ACI／ACA／AKS、VM／App Service）と、**層（SKU）ごとの機能差**（スロットは Standard 以上など）が問われやすい。

| 学習ガイドの項目（言い換え） | 節 |
| --- | --- |
| ARM テンプレート／Bicep ファイルを読み解く | 2 |
| 既存の ARM テンプレートを変更する | 2 |
| 既存の Bicep ファイルを変更する | 2 |
| ARM テンプレート／Bicep でリソースを展開する | 3 |
| 展開をテンプレートとしてエクスポートする、または ARM テンプレートを Bicep に変換する | 4 |
| 仮想マシンを作成する | 5 |
| 仮想マシンのホストでの暗号化を構成する | 6 |
| 仮想マシンを別のリソースグループ・サブスクリプション・リージョンへ移動する | 7 |
| 仮想マシンのサイズを管理する | 8 |
| 仮想マシンのディスクを管理する | 9 |
| 仮想マシンを可用性ゾーンと可用性セットに展開する | 10 |
| 仮想マシンスケールセットを展開・構成する | 11 |
| Azure Container Registry を作成・管理する | 13 |
| Azure Container Instances でコンテナーをプロビジョニングする | 14 |
| Azure Container Apps でコンテナーをプロビジョニングする | 15 |
| コンテナーのサイズとスケールを管理する（ACI・ACA） | 14・15 |
| App Service プランをプロビジョニングする | 17 |
| App Service プランのスケールを構成する | 18 |
| App Service を作成する | 17 |
| App Service の証明書と TLS を構成する | 19 |
| 既存のカスタム DNS 名を App Service にマップする | 19 |
| App Service のバックアップを構成する | 20 |
| App Service のネットワーク設定を構成する | 21 |
| App Service のデプロイスロットを構成する | 22 |

---

## 1. 全体像：製品の選び方

| 要件 | 選ぶもの |
| --- | --- |
| OS から自分で管理したい、既存アプリをそのまま移したい | **仮想マシン（VM）** |
| 同じ VM を自動で増減させたい | **仮想マシンスケールセット（VMSS）** |
| Web アプリ・API を、OS を意識せず動かしたい | **App Service** |
| 単発・短時間のコンテナーを、オーケストレーションなしで | **Azure Container Instances（ACI）** |
| HTTP／イベント駆動のコンテナーを、Kubernetes を意識せず（ゼロスケールあり） | **Azure Container Apps（ACA）** |
| Kubernetes の API・制御が必要 | AKS（学習ガイドの範囲外。比較のために名前だけ） |
| コンテナーイメージを保管 | **Azure Container Registry（ACR）** |

---

## 2. ARM テンプレートと Bicep を読む・変更する

**ARM テンプレート**は JSON、**Bicep** は同じ内容を書く簡潔な宣言型の言語（コンパイルすると ARM テンプレートになる）。どちらも**宣言型**で、**冪等**（何度展開しても同じ状態に収束する）。

### 2.1 ARM テンプレートの構造

| セクション | 内容 | 必須か |
| --- | --- | --- |
| `$schema` | スキーマの場所 | **必須** |
| `contentVersion` | テンプレートのバージョン | **必須** |
| `parameters` | 展開時に渡す値（型・既定値・許可値） | 任意 |
| `variables` | テンプレート内で使い回す値 | 任意 |
| `functions` | ユーザー定義関数 | 任意 |
| `resources` | 展開するリソース | **必須** |
| `outputs` | 展開後に返す値 | 任意 |

- 上限（ドキュメントの記載）：パラメーター **256**、変数 **256**、リソース **800**、出力 **64**、テンプレートのサイズ **4 MB**。
- `copy` でリソースやプロパティを**繰り返し**作れる（`mode: serial|parallel`、`batchSize`）。
- **依存関係**：ほかのリソースを**参照すると暗黙の依存**になる。明示の `dependsOn` はまれにしか要らない。

### 2.2 Bicep の主な書き方

```bicep
param location string = resourceGroup().location
param storageName string

resource sa 'Microsoft.Storage/storageAccounts@2023-05-01' = {
  name: storageName
  location: location
  sku: { name: 'Standard_LRS' }
  kind: 'StorageV2'
}

output endpoint string = sa.properties.primaryEndpoints.blob
```

| キーワード | 意味 |
| --- | --- |
| `param` | パラメーター |
| `var` | 変数 |
| `resource` | 展開するリソース（シンボル名・種類@API バージョン） |
| `existing` | **既存のリソースを参照**（展開はしない） |
| `module` | 別の Bicep ファイルを部品として呼ぶ |
| `output` | 出力 |

- シンボル名で参照するだけで**暗黙の依存**になる。
- **変更するとき**は、リソースの `properties` と、パラメーターの既定値・許可値を読み、**API バージョンと SKU・場所**に注意する。

> **引っかけ**：ARM テンプレートで必須なのは `$schema`・`contentVersion`・`resources` の3つ。`parameters`・`variables`・`outputs` は任意。

---

## 3. テンプレートで展開する

### 3.1 展開のスコープとコマンド

| スコープ | Azure CLI | PowerShell |
| --- | --- | --- |
| リソースグループ | `az deployment group create --resource-group rg --template-file main.bicep` | `New-AzResourceGroupDeployment -ResourceGroupName rg -TemplateFile main.bicep` |
| サブスクリプション | `az deployment sub create --location japaneast --template-file ...` | `New-AzSubscriptionDeployment` |
| 管理グループ | `az deployment mg create --management-group-id ... --location ...` | `New-AzManagementGroupDeployment` |
| テナント | `az deployment tenant create --location ...` | `New-AzTenantDeployment` |

- **サブスクリプション・管理グループ・テナントの展開には `--location`** が要る（展開のメタデータの保存先）。リソースグループへの展開には不要（グループの場所を使う）。
- パラメーターの渡し方：`--parameters key=value`、またはパラメーターファイル（JSON、または `.bicepparam`）。`.bicepparam` を使うときは `--template-file` を付けずに `--parameters x.bicepparam` と書く。

### 3.2 展開モード

| モード | 動き |
| --- | --- |
| **Incremental**（既定） | テンプレートに書かれたリソースを作成・更新。**書かれていない既存リソースはそのまま** |
| **Complete** | テンプレートに**無い**リソースグループ内のリソースを**削除**する |

- Complete は**ルートレベルのテンプレートにだけ**指定できる（リンクされた・入れ子のテンプレートは Incremental）。サブスクリプションスコープの展開では使えない。ドキュメントは Complete を「推奨しない」としており、**デプロイメントスタック**を案内している。
- **What-if**：実際に展開する前に変更内容を確認する。`az deployment group what-if`、または `create --confirm-with-what-if`、PowerShell は `-Whatif`。変更の種類は Create／Delete／Modify／NoChange／Ignore／Deploy／NoEffect。

> **引っかけ**：「テンプレートに無いリソースも削除して、環境を完全にテンプレートに揃えたい」→ **Complete モード**。既定は Incremental で、何も消さない。

---

## 4. エクスポートと変換（タスク：エクスポートと Bicep への変換）

| やりたいこと | 方法 |
| --- | --- |
| 既存リソースグループをテンプレートにする | ポータルの「**テンプレートのエクスポート**」、または `az group export --name rg` |
| 過去の展開をそのままテンプレートにする | 展開の履歴から**エクスポート／保存**（元のテンプレートそのもの） |
| ARM テンプレート（JSON）を Bicep にする | `az bicep decompile --file main.json`（`--force` で上書き） |
| Bicep を ARM テンプレートにする | `az bicep build --file main.bicep` |
| パラメーターファイルを変換 | `az bicep build-params` |

- **エクスポートはスナップショット**。**1回で最大 200 リソース**。エクスポートしたテンプレートは、そのままでは再展開できないことがある（パラメーター化や調整が要る）。
- **decompile は移行の補助**で、**手作業での修正が必要**になることがある。
- **テンプレートスペック**（`az ts create`）は、ARM テンプレートを Azure に保存して再利用・共有する仕組み（読み取りには Template Spec Reader、作成には Template Spec Contributor）。

---

## 5. 仮想マシンの作成（タスク：仮想マシンを作成する）

作成時に決める主な項目：サブスクリプション・リソースグループ、VM 名、**リージョン**、**可用性のオプション**（なし／可用性ゾーン／可用性セット／スケールセット）、**イメージ**、**サイズ**、認証（SSH 鍵／パスワード）、ディスク（OS ディスクの種類・暗号化）、ネットワーク（VNet・サブネット・パブリック IP・NSG）、管理（診断・バックアップ・自動シャットダウン）。

```bash
az vm create --resource-group rg-app --name vm1 --image Ubuntu2204 \
  --size Standard_D2s_v5 --admin-username azureuser --generate-ssh-keys \
  --zone 1
```

〔補足：イメージの別名 `Ubuntu2204` とサイズ名は一例で、ページでは確認していない。試験ではサイズの選び方（ファミリー）を問われる〕

### 5.1 VM の状態と課金

| 状態 | コンピュートの課金 | ディスク・ネットワーク |
| --- | --- | --- |
| Running | あり | あり |
| **Stopped（OS から停止）** | **あり**（割り当てが残る） | あり |
| **Stopped (deallocated)** | **なし** | あり（ディスク・パブリック IP の設定など） |

> **引っかけ**：ゲスト OS の中から shutdown しても、**VM は deallocate されない**（コンピュートの課金が続く）。Azure から**停止**操作をして初めて deallocated になる。

---

## 6. ホストでの暗号化（タスク：encryption at host）

| 方式 | 何を暗号化するか | 要点 |
| --- | --- | --- |
| **サーバー側暗号化（SSE）** | 管理ディスク（保存データ） | **常に有効**。**一時ディスクとキャッシュは含まれない** |
| **ホストでの暗号化（encryption at host）** | **一時ディスク・キャッシュ**を含め、VM のホストで暗号化。ストレージへの流れも暗号化 | サブスクリプションで機能の登録が要る。VM は**割り当て解除（deallocate）した状態**で有効化 |
| **Azure Disk Encryption（ADE）** | ゲスト OS 内（BitLocker／dm-crypt）で OS・データディスクを暗号化 | ドキュメントは**ADE の提供を 2028-09-15 に終了**と案内している |

```bash
az feature register --namespace Microsoft.Compute --name EncryptionAtHost
az vm create ... --encryption-at-host
az vm update --resource-group rg-app --name vm1 --set securityProfile.encryptionAtHost=true
```

> **引っかけ**：「**一時ディスクとキャッシュも**暗号化したい」→ SSE では足りず、**ホストでの暗号化**。有効化するには VM を**割り当て解除**してから。

---

## 7. VM の移動（タスク：リソースグループ・サブスクリプション・リージョンへの移動）

| 移動先 | 方法 | 注意 |
| --- | --- | --- |
| **別のリソースグループ／サブスクリプション** | `az resource move --destination-group <rg> --ids <リソースID...>`（別サブスクリプションなら `--destination-subscription-id`） | **同じテナント内**。移動元・移動先のリソースグループが**最大4時間ロック**。**リソース ID が変わる**。**リージョンは変わらない**。VM に付随するリソース（NIC・ディスク・パブリック IP など）も一緒に移す。1回で最大 800 リソース |
| **別のリージョン** | **Azure Resource Mover**（スポット VM は非対応） | リージョンの変更は別の手順になる。`az resource move` では移せない |

〔補足：Site Recovery を使ったリージョン移動の手順は、今回のページ調査では確認していない〕

> **引っかけ**：リソースグループの移動で**リージョンは変わらない**。VM を別リージョンへ動かすなら Resource Mover（またはイメージ・ディスクのコピーでの再作成）。

---

## 8. VM のサイズの管理（タスク：VM サイズの管理）

```bash
az vm list-vm-resize-options --resource-group rg-app --name vm1
az vm resize --resource-group rg-app --name vm1 --size Standard_D4s_v5
```

- **実行中の VM は再起動**される。現在のクラスター（ハードウェア）で使えないサイズへ変えるなら、**先に deallocate** が要る。
- 変更先のサイズは、VM のリージョン・ハードウェアで使えるものに限られる（`list-vm-resize-options` で確認）。
- サイズが VM の**ディスクの種類**に対応しているか（Premium SSD は「s」付きのサイズなど）も確認する。

---

## 9. VM のディスク（タスク：ディスクの管理）

### 9.1 ディスクの種類

| 種類 | 最大 IOPS（1ディスク） | 最大サイズ | 要点 |
| --- | --- | --- | --- |
| Standard HDD | 2,000 | 32,767 GiB | 低コスト、バックアップ・開発用 |
| Standard SSD | 6,000 | 32,767 GiB | Web サーバー・軽い業務 |
| Premium SSD | 20,000 | 32,767 GiB | 本番の標準 |
| Premium SSD v2 | 80,000 | 65,536 GiB | **OS ディスクにできない**。容量と性能を別々に設定 |
| Ultra Disk | 400,000 | 65,536 GiB | **OS ディスクにできない**。最高性能 |

- **OS ディスク**と**データディスク**がある。**一時ディスク**はホスト上でデータが残らない。
- **データディスクの追加**：`az vm disk attach --resource-group rg --vm-name vm1 --name disk1 --new --size-gb 50`。追加後は OS 内で初期化・フォーマットが要る。
- **拡張**：`az vm deallocate` → `az disk update --size-gb <新しい値>` → `az vm start`。**縮小はできない**。データディスクは割り当て解除なしで拡張できる場合もあるが、**4 TiB 以下から 4 TiB 超へ広げるときは割り当て解除が必要**（Ultra と Premium SSD v2 は除く）。
- **共有ディスク**：複数の VM に同じディスクを接続（クラスター用）。Ultra・Premium SSD v2・Premium SSD・Standard SSD で使える。共有数（`maxShares`）は**切り離した状態でしか変えられない**。共有できる Premium SSD は OS ディスクにできない。
- **エフェメラル OS ディスク**：キャッシュ・一時ディスク上に OS を置く。停止・割り当て解除ができず、**サイズ変更や再展開で OS のデータを失う**。バックアップ・Site Recovery・Azure Disk Encryption・スナップショットは非対応。
- 冗長性：マネージドディスクは **LRS または ZRS**。

> **引っかけ**：「ディスクを**小さく**したい」→ できない。新しいディスクを作ってデータを移す。

---

## 10. 可用性セットと可用性ゾーン（タスク）

| 観点 | 可用性セット | 可用性ゾーン | スケールセット（Flexible） |
| --- | --- | --- | --- |
| 守る範囲 | **1つのデータセンター内**のラック・電源・更新の障害 | **データセンター（ゾーン）単位**の障害 | ゾーンまたは障害ドメインにまたがって分散 |
| 仕組み | **障害ドメイン（FD）**と**更新ドメイン（UD）**に分散 | **リージョン内の物理的に別の場所**（独立した電源・冷却・ネットワーク）に VM を置く | FD／ゾーンへの自動分散と自動スケール |
| 数 | **FD 最大 3、UD 最大 20**（作成時に決定、変更不可） | サポートするリージョンに**3つ**のゾーン | Flexible は**最大 1,000 VM**（FD：リージョナル 3、ゾーンありは 5。更新ドメインなし） |
| SLA（ドキュメントの記載） | **99.95%**（2 台以上） | **99.99%**（ゾーンにまたがる構成） | FD にまたがれば 99.95%、ゾーンにまたがれば 99.99% |

- 可用性セットは**1つのサービスに複数の VM**を入れる前提。1台だけでは意味がない。
- ゾーンは、VM を**特定のゾーン（1・2・3）に固定**して作る。複数のゾーンに VM を分けて置き、**ゾーン冗長のロードバランサー**につなぐ。
- 〔補足：可用性セットの既定値（FD 2・UD 5）、作成後に既存の VM を可用性セットへ入れられるか、可用性セットとゾーンの併用の可否は、今回のページ調査では確認していない〕

```bash
az vm create --resource-group rg-app --name vm1 --image Ubuntu2204 --availability-set avset1 ...
az vm create --resource-group rg-app --name vm2 --image Ubuntu2204 --zone 2 ...
```

> **引っかけ**：「**データセンター全体の障害**に備える」→ 可用性ゾーン。可用性セットは**同じデータセンター内**の分散なので、ゾーン障害には耐えない。
>
> **引っかけ**：「**リージョン全体の障害**に備える」→ ゾーンでもない。**Site Recovery**（5章）などでリージョンをまたぐ。

---

## 11. 仮想マシンスケールセット VMSS（タスク：スケールセットの展開と構成）

- **同一構成の VM のグループ**を、負荷に応じて自動で増減させる。**オーケストレーションモード**は **Flexible**（推奨、**作成後に変更不可**）と **Uniform**。
- 比較（ドキュメントの記載）：Flexible は最大 1,000 VM。Uniform は 100 VM、更新ドメイン 5。可用性セットは 200 VM。
- 2023 年 11 月以降、`az vmss create` の既定は **Flexible**。

```bash
az vmss create --resource-group rg-app --name vmss1 --image Ubuntu2204 \
  --instance-count 2 --vm-sku Standard_D2s_v5 --scale-in-policy OldestVM --zones 1 2 3
```

〔補足：`az vmss create` のフラグの一部と `az vmss scale --new-capacity` は、今回のページ調査では確認していない〕

### 11.1 スケールセットの構成要素

| 要素 | 内容 |
| --- | --- |
| 自動スケール | **Azure Monitor のオートスケール**。設定あたり**最大 20 プロファイル**、プロファイルあたり**最大 10 ルール** |
| スケールアウトの条件 | **いずれかの**ルールを満たしたとき |
| スケールインの条件 | **すべての**ルールを満たしたとき |
| スケールインポリシー | **Default**（ゾーン・FD の均衡を優先）／**NewestVM**／**OldestVM** |
| アップグレードポリシー | **Manual**／**Automatic**／**Rolling**（Rolling は**ヘルスプローブ**か Application Health 拡張機能が要る） |

> **引っかけ**：スケールアウトは「**どれか1つ**」の条件で動き、スケールインは「**すべて**」の条件が必要。これで、増やす方向が速く、減らす方向が慎重になる。

---

## 12. 判断の型（VM 系）

| 状況 | 答え |
| --- | --- |
| 同じ VM を負荷に応じて増減 | VMSS（Flexible）＋オートスケール |
| ラック障害・計画メンテナンスの影響を減らす（同じデータセンター） | 可用性セット |
| データセンター障害にも耐える | 可用性ゾーン |
| 一時ディスクとキャッシュも暗号化 | ホストでの暗号化 |
| VM を別のサブスクリプションへ | `az resource move`（同テナント） |
| VM を別リージョンへ | Azure Resource Mover |

---

## 13. Azure Container Registry ACR（タスク：ACR の作成と管理）

プライベートなコンテナーイメージのレジストリ。

| SKU | ストレージ | Webhook | 主な違い |
| --- | --- | --- | --- |
| Basic | 10 GiB | 2 | 学習・小規模 |
| Standard | 100 GiB | 10 | 本番の標準 |
| **Premium** | 500 GiB | 500 | **geo レプリケーション、プライベートリンク、コンテンツ信頼、カスタマーマネージドキー、専用データエンドポイント** |

- **名前**：全体で一意、**5〜50 文字の英数字**（小文字）。
- **認証**：`az acr login --name <名前>`（トークンは 3 時間）。**管理者ユーザー**は既定で**無効**（有効にするとパスワード2つ。RBAC で制御できない）。
- **組み込みロール**：**AcrPull**（取得）、**AcrPush**（取得＋プッシュ）、AcrDelete、AcrImageSigner。
- **リポジトリスコープのトークン**（全 SKU）：`az acr token create` と `az acr scope-map create`。ワイルドカードは `/*` で終わる。

```bash
az acr create --resource-group rg-app --name myregistry001 --sku Standard
az acr login --name myregistry001
docker tag app:1 myregistry001.azurecr.io/app:1
docker push myregistry001.azurecr.io/app:1
az acr update --name myregistry001 --sku Premium
```

〔補足：`az acr build`（クラウド上のビルド）は一般に知られるが、今回のページ調査では確認していない〕

> **引っかけ**：geo レプリケーションやプライベートリンクが要るなら **Premium**。SKU は後から上げられる（`az acr update --sku`）。

---

## 14. Azure Container Instances ACI（タスク：ACI のプロビジョニングとサイズ）

- サーバーレスで**コンテナーを数秒で起動**する。オーケストレーションの機能（自動スケールなど）は無い。
- **コンテナーグループ**：同じホストに置かれ、**ライフサイクル・ネットワーク・ストレージを共有**する複数のコンテナー。**複数コンテナーのグループは Linux のみ**。
- **再起動ポリシー**：**Always（既定）**／OnFailure／Never。単発の処理は Never か OnFailure。
- **CPU とメモリ**は作成時に指定する。**作成後に CPU・メモリ・OS の種類・再起動ポリシーを変えるには、削除して再展開**が要る。
- **ボリューム**：Azure Files（**Linux のみ**）、emptyDir、secret、gitRepo。
- **ネットワーク**：パブリック IP と DNS 名ラベル、または **VNet に展開**（**委任されたサブネット**）。

```bash
az container create --resource-group rg-app --name aci1 --image mcr.microsoft.com/azuredocs/aci-helloworld \
  --dns-name-label my-aci-001 --ports 80 --os-type linux --cpu 1 --memory 1.5
az container logs --resource-group rg-app --name aci1
az container exec --resource-group rg-app --name aci1 --exec-command "/bin/bash"
```

---

## 15. Azure Container Apps ACA（タスク：ACA のプロビジョニングとスケール）

- Kubernetes を意識せずに、**HTTP アプリ・API・イベント駆動・ジョブ**を動かす。**環境（environment）** にアプリを置く。環境の既定は**ワークロードプロファイル**。
- **リビジョン**：アプリの不変のスナップショット。**単一リビジョンモード（既定）** と**複数リビジョンモード**（**トラフィックを分割**して、ブルーグリーンやカナリアに使う）。
- **イングレス**：外部（インターネット）／内部（環境内）。
- **スケール**：`minReplicas` の既定は **0**（**ゼロにスケールできる**）、`maxReplicas` の既定は **10**、どちらも上限 1,000。ルールの種類は **HTTP・TCP・カスタム（KEDA）**。HTTP／TCP の同時実行の既定は 10。
- **サイズ**（従量課金プラン）：コンテナーあたり 0.25 vCPU／0.5 GiB から **4.0 vCPU／8.0 GiB** まで。
- **ジョブ**：Manual／Schedule（cron、UTC）／Event。

```bash
az containerapp up --name app1 --resource-group rg-app --location japaneast \
  --environment env1 --image myregistry001.azurecr.io/app:1 --target-port 80 --ingress external
```

---

## 16. ACI・ACA・AKS の比較

| 観点 | ACI | ACA | AKS |
| --- | --- | --- | --- |
| 位置づけ | 単純なコンテナーの起動 | サーバーレスのコンテナーアプリ | マネージド Kubernetes |
| 自動スケール | **なし** | **あり**（HTTP・TCP・KEDA、**ゼロまで**） | あり（HPA・Cluster Autoscaler） |
| トラフィック分割・リビジョン | なし | **あり** | Kubernetes の機能で構成 |
| 向く用途 | バッチ、検証、タスクの自動化 | Web アプリ、API、マイクロサービス、イベント処理 | 完全な制御が要る大規模・複雑な構成 |
| サイズ変更 | 作成後は**再展開** | リビジョンとして更新 | ノードプール・Pod の設定 |

> **引っかけ**：「**ゼロまでスケールダウン**して課金を抑えたいコンテナーの Web API」→ **ACA**。ACI にオートスケールは無い。

---

## 17. App Service プランと App Service（タスク：プロビジョニング）

- **App Service プラン**＝**コンピュート資源**（OS・リージョン・インスタンス数・サイズ・価格レベル）。**1つのプランに複数のアプリ**を置け、**アプリはプランの VM を共有**する（スロットも同じ VM 上で動く）。
- アプリを別のプランへ移すには、**同じリソースグループ・リージョン・OS**であること。
- **App Service**＝その上で動く**アプリ**（Web アプリ、API アプリなど）。ランタイム（.NET、Java、Node.js、Python、PHP、コンテナー）を選ぶ。

### 17.1 価格レベルと機能

| レベル | 種類 | 主な機能・制約（ドキュメントの記載） |
| --- | --- | --- |
| **Free／Shared** | 共有コンピュート | カスタムドメインは **Free は不可**（Shared 以上は可）。ストレージ：Free 1 GB |
| **Basic** | 専用 VM | **手動スケールアウト（最大 3）**、**カスタムドメイン・TLS 証明書のバインド**、バックアップ（本番スロットのみ）、VNet 統合 |
| **Standard** | 専用 VM | **オートスケール**（最大 10）、**デプロイスロット（5 つ）**、バックアップ |
| **Premium（v2／v3／v4）** | 専用 VM | スケールアウト最大 30、スロット **20 個**、自動スケーリング（Premium v2〜v4） |
| **Isolated（IsolatedV2）** | 専用 VM（App Service Environment） | 完全に分離した環境、スケールアウト最大 100 |

> **引っかけ**：**デプロイスロットは Standard 以上**。Basic 以下にスロットは無い。
>
> **引っかけ**：**オートスケールは Standard 以上**、**手動のスケールアウトは Basic 以上**。

```bash
az appservice plan create --resource-group rg-app --name plan1 --sku S1
az webapp create --resource-group rg-app --plan plan1 --name myapp-001 --runtime "NODE:20-lts"
```

〔補足：`--is-linux`、`--runtime` の値の書式、`az appservice plan update --sku` は、今回のページ調査では確認していない。ドキュメントの例で確認できたのは `az appservice plan create ... --sku p1v3 --number-of-workers 25` の形〕

---

## 18. App Service プランのスケール（タスク：スケールの構成）

| 方向 | 意味 | 方法 |
| --- | --- | --- |
| **スケールアップ／ダウン** | **価格レベル（サイズ）を変える**＝1台あたりの能力を上げる | プランの価格レベルを変更 |
| **スケールアウト／イン** | **インスタンス数を変える** | 手動（**Basic 以上**）／**オートスケール**（**Standard 以上**）／**自動スケーリング**（Premium v2〜v4、最大バースト 30） |

- 自動スケーリング（automatic scaling）：`az appservice plan update --elastic-scale true --max-elastic-worker-count N`、`az webapp update --minimum-elastic-instance-count N --prewarmed-instance-count N`。
- **Always On**：既定でオフ。オフだと、**20 分アイドルでアプリがアンロード**される。オンなら 5 分ごとに ping。**継続的な WebJob に必要**。〔補足：Always On が使える最低の層は今回確認していない〕
- スケールを変えると、**そのプラン内のすべてのアプリ**に効く。

> **引っかけ**：「**1台あたりの性能**を上げたい」→ スケールアップ。「**台数**を増やしたい」→ スケールアウト。アプリ側のコードがスケールアウトに対応している（状態を持たない）必要がある。

---

## 19. 証明書・TLS・カスタムドメイン（タスク）

### 19.1 証明書の種類

| 証明書 | 要点 |
| --- | --- |
| **App Service マネージド証明書** | **無料**。**ワイルドカード不可**、**エクスポート不可**、App Service Environment 不可、プライベート DNS 不可。**サブドメイン**は CNAME をアプリの `<アプリ名>.azurewebsites.net` に直接向ける。**ルート（apex）ドメイン**は A レコード。発行元は DigiCert |
| **Azure Key Vault の証明書** | Key Vault から取り込み。**24 時間ごとに同期** |
| **アップロードした PFX** | **パスワード付き PFX**、**チェーン全体**を含める。サーバー認証の EKU が要る |

- 証明書のバインドには **Basic 以上**が必要。**IP ベースの SSL は Standard 以上**。**SNI は無料**。
- 設定：**HTTPS のみ**（HTTP を HTTPS にリダイレクト）、**最小 TLS バージョン**（既定は **1.2**）は「全般設定／TLS・SSL」で変更。

### 19.2 カスタムドメインのマップ

| ドメインの種類 | 追加する DNS レコード |
| --- | --- |
| **サブドメイン**（www.contoso.com） | **CNAME**（`<アプリ名>.azurewebsites.net` へ）＋ **TXT** `asuid.www`（検証用） |
| **ルート（apex）ドメイン**（contoso.com） | **A レコード**（アプリの IP）＋ **TXT** `asuid` |
| **ワイルドカード** | CNAME |

- 前提：プランが **Free ではない**こと。ドメインの所有を **ドメイン確認 ID の TXT レコード**で検証する。

```bash
az webapp config hostname add --webapp-name myapp-001 --resource-group rg-app --hostname www.contoso.com
```

〔補足：証明書のバインド（`az webapp config ssl bind --certificate-thumbprint ... --ssl-type SNI`）は、今回のページ調査では PowerShell の記述しか確認していない〕

> **引っかけ**：ルートドメインに **CNAME は置けない**（DNS の制約）。A レコード＋ TXT。Azure DNS なら**エイリアスレコード**で対応できる（04-network）。

---

## 20. App Service のバックアップ（タスク）

| 種類 | 内容（ドキュメントの記載） |
| --- | --- |
| **自動バックアップ** | **1時間ごと**、保持 **30 日**、**30 GB**、ストレージアカウントは不要 |
| **カスタムバックアップ** | **ストレージアカウント**（SAS）にバックアップ。**アプリ＋データベースで 10 GB**（うちデータベースは 4 GB）。最小 **2 時間ごと**、**1日最大 12 回**、保持は 0〜30 日または無期限 |

- バックアップは **Basic 以上**（Basic は本番スロットのみ）。`_backup.filter` で除外するファイルを指定できる。
- 復元は、既存のアプリ／スロット／**新しいアプリ**へ。
- 〔補足：`az webapp config backup create` は、今回のページ調査では確認していない。`az webapp config snapshot list|restore` は記載がある〕

---

## 21. App Service のネットワーク（タスク）

| 方向 | 機能 | 要点 |
| --- | --- | --- |
| **受信（inbound）** | **アクセス制限**（IP・サービスタグ・VNet のルール） | 最大 512 ルール。**ルールを1つ作ると暗黙の拒否**になる |
| 受信 | **サービスエンドポイント** | 特定のサブネットからのみに制限 |
| 受信 | **プライベートエンドポイント** | アプリに**プライベート IP**で到達 |
| **送信（outbound）** | **VNet 統合** | **送信のみ**。**Basic 以上**。**同じリージョンの VNet**。**専用のサブネット**（最小 **/28**、ポータルは /27 を作る）。インスタンスごとに 1 IP。**1つのプランで統合できる VNet は最大 2 つ** |
| 送信 | **ハイブリッド接続** | オンプレミスのリソースへ。**Hybrid Connection Manager** のエージェントと**ポート 443** |

```bash
az webapp config access-restriction add --resource-group rg-app --name myapp-001 \
  --rule-name allow-office --action Allow --ip-address 203.0.113.0/24 --priority 100
```

> **引っかけ**：**VNet 統合は送信専用**。アプリへの**受信**を VNet 内に閉じたいなら**プライベートエンドポイント**。
>
> **引っかけ**：アクセス制限に**許可ルールを1つ足した時点で**、それ以外は**暗黙で拒否**になる。

---

## 22. デプロイスロット（タスク：デプロイスロットの構成）

- **Standard・Premium・Isolated** の層だけ。スロットの数：**Standard 5、Premium／Isolated 20**。**追加料金は無い**（同じプランの VM を使う）。
- **ステージングスロットでアプリを検証し、本番とスワップ**する。スワップ前にステージングが**ウォームアップ**され、切り替えは**ダウンタイムなし**で、**元に戻す（再度スワップ）**こともできる。
- **スワップされる設定**：アプリ設定、接続文字列、ランタイム、WebSockets など。**スロット固定（sticky）にした設定はスワップされない**（`--slot-settings`）。
- **スワップされない設定**：カスタムドメイン、プライベート証明書と TLS 設定、スケール設定、Always On、IP 制限、VNet 統合、マネージド ID、HTTPS のみ・TLS。
- **トラフィックの振り分け**（テスト運用）：本番へのトラフィックの一部を別スロットへ。`az webapp traffic-routing set --distribution <スロット>=15`。クライアントは `x-ms-routing-name` Cookie で 1 時間固定される。
- **自動スワップ**：Linux と Web App for Containers では未対応。**ウォームアップ**は `applicationInitialization`（Web.config）で構成。

```bash
az webapp deployment slot create --name myapp-001 --resource-group rg-app --slot staging
az webapp deployment slot swap --resource-group rg-app --name myapp-001 --slot staging --target-slot production
az webapp config appsettings set --resource-group rg-app --name myapp-001 --slot staging --slot-settings DB_MODE=test
```

> **引っかけ**：「**デプロイ先ごとに変えたい**設定（ステージング用 DB など）」→ **スロット固定の設定**にしておく。そうしないとスワップで本番に持ち込まれる。
>
> **引っかけ**：スワップされるのは「アプリ」。**カスタムドメインと証明書は付いていかない**（スロットに固定）。

---

## 23. 判断の型（App Service・コンテナー）

| 状況 | 答え |
| --- | --- |
| ダウンタイムなしで新バージョンへ切り替え | デプロイスロット（Standard 以上）のスワップ |
| 一部のユーザーだけ新バージョンを試す | スロットのトラフィック振り分け（App Service）／複数リビジョン（ACA） |
| ゼロまでスケールインしたいコンテナーアプリ | ACA |
| 単発のタスクをコンテナーで実行 | ACI（再起動ポリシー Never） |
| プライベートなコンテナーイメージを geo レプリケートしたい | ACR Premium |
| App Service に自社ドメインと無料の証明書 | CNAME＋ TXT（asuid）＋ App Service マネージド証明書（Basic 以上、ワイルドカード不可） |
| App Service から VNet 内の DB へ接続（送信） | VNet 統合 |
| インターネットから App Service へ直接アクセスさせない | プライベートエンドポイント＋アクセス制限 |

---

## 出典（確認した事実の URL）

すべて learn.microsoft.com/en-us/azure/ 配下。取得日 2026-12-10。

| 事実 | URL（パス） |
| --- | --- |
| 展開モード・What-if・CLI・テンプレートの構造・上限 | azure-resource-manager/templates/deployment-modes ／ deploy-cli ／ deploy-what-if ／ syntax ／ management/azure-subscription-service-limits |
| Bicep の CLI・decompile・依存関係・エクスポート・テンプレートスペック | azure-resource-manager/bicep/bicep-cli ／ decompile ／ resource-dependencies ／ templates/export-template-portal ／ template-specs |
| ディスク暗号化（SSE・ホストでの暗号化・ADE の終了） | virtual-machines/disk-encryption-overview ／ linux/disks-enable-host-based-encryption-cli |
| VM の移動・リージョン移動・サイズ変更・状態と課金 | azure-resource-manager/management/move-resource-group-and-subscription ／ resource-mover/overview ／ virtual-machines/resize-vm ／ states-billing |
| ディスクの種類・拡張・共有ディスク・エフェメラル OS ディスク | virtual-machines/disks-types ／ linux/add-disk ／ linux/expand-disks ／ disks-shared ／ ephemeral-os-disks |
| 可用性セット・ゾーン・スケールセットのモード | virtual-machines/availability-set-overview ／ availability ／ virtual-machine-scale-sets/virtual-machine-scale-sets-orchestration-modes |
| オートスケール・スケールインポリシー・アップグレードポリシー | azure-monitor/autoscale/autoscale-overview ／ virtual-machine-scale-sets/virtual-machine-scale-sets-scale-in-policy ／ virtual-machine-scale-sets-upgrade-policy |
| ACR の SKU・認証・ロール・トークン | container-registry/container-registry-skus ／ container-registry-authentication ／ container-registry-rbac-built-in-roles-overview ／ container-registry-token-based-repository-permissions |
| ACI（再起動ポリシー・グループ・更新・ボリューム・VNet） | container-instances/container-instances-restart-policy ／ container-instances-container-groups ／ container-instances-update ／ container-instances-volume-azure-files ／ container-instances-vnet |
| ACA（環境・リビジョン・スケール・サイズ・ジョブ） | container-apps/environment ／ revisions ／ scale-app ／ containers ／ ingress-overview ／ jobs |
| App Service プラン・スケール・自動スケーリング・Always On | app-service/overview-hosting-plans ／ app-service-plan-manage ／ manage-scale-up ／ manage-automatic-scaling ／ configure-common |
| 証明書・カスタムドメイン・TLS | app-service/configure-ssl-certificate ／ configure-ssl-bindings ／ app-service-web-tutorial-custom-domain |
| バックアップ・ネットワーク・VNet 統合・アクセス制限 | app-service/manage-backup ／ networking-features ／ app-service-ip-restrictions ／ overview-vnet-integration |
| デプロイスロット | app-service/deploy-staging-slots |
