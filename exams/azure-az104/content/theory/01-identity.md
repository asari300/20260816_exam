---
title: IDとガバナンスの管理（Microsoft Entra・Azure RBAC・Azure Policy・サブスクリプション）
order: 1
field: IDとガバナンスの管理
desc: Microsoft Entra のユーザーとグループ・ライセンス・外部ユーザー・SSPR・Azure RBAC の組み込みロールとスコープ・Azure Policy・リソースロック・タグ・リソースグループ・サブスクリプション・コスト管理と Azure Advisor・管理グループ
---

# IDとガバナンスの管理（Microsoft Entra・Azure RBAC・Azure Policy・サブスクリプション）

この分野は学習ガイドで **20〜25%**（このリポジトリの weight は中央値の 22.5%）。「誰が（Microsoft Entra の ID）」「何を（Azure RBAC のロール）」「どこに（スコープ）」できるかと、「リソースの置き方のルール（Policy・ロック・タグ・管理グループ）」を扱う。プロダクト名は Microsoft の英語表記のまま書く。Microsoft Entra ID は旧称 Azure Active Directory（Azure AD）で、古い資料や設問に旧称が出ても同じものを指す。

| 学習ガイドの項目（言い換え） | 節 |
| --- | --- |
| ユーザーとグループを作成する | 2・3 |
| ユーザーとグループのプロパティを管理する | 2・3 |
| Microsoft Entra ID のライセンスを管理する | 4 |
| 外部ユーザーを管理する | 5 |
| セルフサービスのパスワードリセット（SSPR）を構成する | 6 |
| 組み込みの Azure ロールを管理する | 7・8 |
| 異なるスコープでロールを割り当てる | 8 |
| アクセスの割り当てを読み解く | 9 |
| Azure Policy を実装・管理する | 10 |
| リソースロックを構成する | 11 |
| リソースにタグを適用・管理する | 12 |
| リソースグループを管理する | 13 |
| サブスクリプションを管理する | 14 |
| アラート・予算・Azure Advisor の推奨でコストを管理する | 15 |
| 管理グループを構成する | 16 |

---

## 1. 全体像：認証・認可・ガバナンスは別の仕組み

Azure の管理操作は、次の順で判定される。

1. **認証**：Microsoft Entra ID が「誰か」を確認する（ユーザー・グループ・サービスプリンシパル・マネージド ID）。
2. **認可**：**Azure RBAC** が「そのスコープでその操作をしてよいか」を判定する。
3. **ガバナンス**：**Azure Policy** が「操作の結果が組織のルールに合うか」を判定する。**RBAC で許可されていても Policy で拒否される**ことがある。
4. **ロック**：**リソースロック**が、RBAC の権限（Owner でも）より優先して削除・変更を止める。

| 仕組み | 問いの形 | 設定の単位 |
| --- | --- | --- |
| Microsoft Entra ID | 誰か | テナント |
| Azure RBAC | 誰が何をしてよいか | 管理グループ／サブスクリプション／リソースグループ／リソース |
| Azure Policy | リソースの状態は規則に合うか（実行者は問わない） | 同上 |
| リソースロック | 削除・変更を止める | サブスクリプション／リソースグループ／リソース（管理グループには付けられない） |

> **引っかけ**：Azure Policy は「リソースの状態」を評価し、**誰が操作したかは関係ない**。「特定のユーザーに操作を許す／許さない」は RBAC の仕事で、「どのリージョンにしか作れない」「このタグが必須」は Policy の仕事。

---

## 2. Microsoft Entra のユーザー（タスク：ユーザーの作成とプロパティの管理）

### 2.1 ユーザーの種類

ユーザーには **UserType**（Member／Guest）があり、さらに「組織内のアカウントか外部のアカウントか」で4通りに分類される（内部メンバー・内部ゲスト・外部メンバー・外部ゲスト）。同期の有無は UserType とは別のプロパティ（ディレクトリ同期されているか）で表す。

| 区分 | 例 |
| --- | --- |
| クラウド専用ユーザー | Entra ID 上で直接作ったアカウント |
| 同期されたユーザー | オンプレミスの Active Directory から Microsoft Entra Connect などで同期したアカウント |
| ゲスト（B2B） | 他組織や個人メールのアカウントを招待したもの。既定で UserType は Guest |

### 2.2 作成に必要なロール

| やりたいこと | 必要な Entra ロール（ドキュメントの記載） |
| --- | --- |
| ユーザーを作る | User Administrator |
| 外部ユーザーを招待する | Guest Inviter |
| グループを作る | Groups Administrator または User Administrator |

> **引っかけ**：ここで挙げたのは **Microsoft Entra ID のロール**で、Azure のリソースに対する RBAC ロール（Owner・Contributor など）とは別物。詳しくは 7 節の比較表。

### 2.3 作成のコマンド

```bash
# Azure CLI：クラウド専用ユーザーを作る
az ad user create --display-name "Taro Yamada" \
  --password "<初期パスワード>" \
  --user-principal-name taro@contoso.com \
  --force-change-password-next-sign-in true
```

```powershell
# Microsoft Graph PowerShell
New-MgUser -DisplayName "Taro Yamada" -MailNickname "taro" `
  -UserPrincipalName "taro@contoso.com" -AccountEnabled `
  -PasswordProfile @{ Password = "<初期パスワード>" }
```

- 削除したユーザーは **30 日間は復元できる**（ドキュメントの記載）。
- プロパティ（部署・役職・場所など）の変更は、ポータルの **Microsoft Entra ID > ユーザー > 該当ユーザー > プロパティ** で行う。**使用場所（Usage location）** はライセンスの割り当てに必要になる（4 節）。

---

## 3. グループ（タスク：グループの作成とプロパティの管理）

### 3.1 グループの種類とメンバーシップの種類

| 軸 | 種類 | 要点 |
| --- | --- | --- |
| グループの種類 | **Security**（セキュリティ） | メンバーにできるのは**ユーザー・デバイス・サービスプリンシパル・グループ（入れ子）** |
| グループの種類 | **Microsoft 365** | メンバーは**ユーザーのみ**。共有メールボックスなどの共同作業用 |
| メンバーシップの種類 | **Assigned**（割り当て） | 管理者が手動でメンバーを入れる |
| メンバーシップの種類 | **Dynamic User**（動的ユーザー） | ユーザー属性の規則で自動的に出入りする |
| メンバーシップの種類 | **Dynamic Device**（動的デバイス） | デバイス属性の規則で自動的に出入りする |

- **グループの種類は作成後に変更できない**。
- 動的グループの規則は、ユーザーとデバイスを**混在できない**。動的メンバーシップを使うには、メンバーとなるユーザーごとに **Microsoft Entra ID P1** のライセンスが要る（デバイスにはライセンス不要）。
- **ロールを割り当てられるグループ**（role-assignable group）は P1 または P2 が要り、メンバーシップは Assigned 固定。作成者には少なくとも Privileged Role Administrator が必要。
- グループの所有者（owner）にはユーザーのほかサービスプリンシパルもなれる。

```bash
az ad group create --display-name "Helpdesk" --mail-nickname "helpdesk"
az ad group member add --group "Helpdesk" --member-id <ユーザーのオブジェクトID>
```

> **引っかけ**：「ユーザーの属性（部署＝Sales）で自動的にグループに入れたい」→ **Dynamic User** の Security グループ（P1 以上）。Microsoft 365 グループはデバイスをメンバーにできない。

> **引っかけ**：Assigned のグループを後から Dynamic に切り替える操作はポータルで可能だが、**Security ↔ Microsoft 365 の種類の変更はできない**。

---

## 4. ライセンス（タスク：Microsoft Entra ID のライセンスを管理する）

### 4.1 エディション

| エディション | 位置づけ |
| --- | --- |
| Free | 基本的な ID 管理（Microsoft 365 などの加入に付随） |
| P1 | 動的グループ・条件付きアクセスなど。SSPR のオンプレミス書き戻しにも要る |
| P2 | P1 に加えて Identity Protection・Privileged Identity Management など |
| Microsoft Entra Suite | P1 を前提に、ID Governance・Private Access・Internet Access・ID Protection・Verified ID などを含む |

### 4.2 ライセンスの割り当て

- ライセンスは**ユーザーに直接**割り当てるか、**グループに割り当てて**メンバーに継承させる（**グループベースのライセンス**）。
- グループベースのライセンスは、セキュリティグループ・メール有効グループ・Microsoft 365 グループで使える。**入れ子のグループは対象外**（第1階層のメンバーだけに付く）。
- ユーザーに**使用場所（Usage location）** が設定されていないと割り当てできない。グループ経由で割り当てるときに使用場所が空のユーザーは、**テナントの場所**を引き継ぐ（ドキュメントの記載）。
- ライセンスの割り当ては Microsoft 365 管理センター（課金 > ライセンス）や Microsoft Entra 管理センターで行う。〔補足：グループベースのライセンスに必要な Entra のエディションは、確認したページに明記が無かった〕

> **引っかけ**：「ライセンスを割り当てたのにサービスが使えない」→ まず**使用場所**の未設定を疑う。

---

## 5. 外部ユーザー（タスク：外部ユーザーを管理する）

**Microsoft Entra B2B collaboration** で、他組織や個人のメールアドレスの人を**ゲスト**として自分のテナントに招待する。

### 5.1 招待の流れ

1. 管理者（Guest Inviter など）が **Microsoft Entra ID > ユーザー > 新しいユーザー > 外部ユーザーを招待** で招待を送る。
2. 招待した時点でゲストのアカウントはテナントに作られる（資格情報は無い）。招待の状態は **PendingAcceptance**。
3. ゲストが招待メールのリンクを開いて**招待を引き換える（redeem）** と、サインインできるようになる。ゲストの ID は、外部の Entra アカウント・Microsoft アカウント・Google・メールのワンタイムパスコードなどで表される。
4. ゲストの UPN には `#EXT#` が入る（例：`john_contoso.com#EXT#@fabrikam.onmicrosoft.com`）。

### 5.2 外部コラボレーションの設定

| 設定 | 選択肢・要点 |
| --- | --- |
| ゲストを招待できる人 | 「ゲストを含む全員」（既定で最も広い）／メンバーと特定の管理者ロール／特定の管理者ロールのみ（User Administrator・Guest Inviter）／誰も招待できない |
| ゲストのアクセス権の水準 | メンバーと同じ／**制限あり（既定）**／自分のオブジェクトのみ |

> **引っかけ**：ゲストは**既定でディレクトリ情報の閲覧が制限**される。ゲストに Azure のリソースを操作させたいときは、ゲストに **Azure RBAC のロール**を割り当てる（招待しただけでは権限は無い）。

---

## 6. セルフサービスのパスワードリセット SSPR（タスク：SSPR を構成する）

### 6.1 有効化

**Microsoft Entra ID > パスワードのリセット > プロパティ** で、SSPR を有効にするユーザーの範囲を **なし／選択済み／すべて** から選ぶ。ポータルで「選択済み」を使うときは**グループを1つ**指定する。設定するには Authentication Policy Administrator などの権限が要る。

### 6.2 認証方法

- 「リセットに必要な方法の数」は **1 または 2**。
- 利用できる方法の例（チュートリアルの記載）：モバイルアプリの通知、モバイルアプリのコード、メール、携帯電話。
- **管理者アカウントには、既定で「2 つのデータが必要」なポリシー（2 ゲート）** が適用され、セキュリティの質問は使えない。この既定は変更できない。

### 6.3 ライセンスとオンプレミスへの書き戻し

| 対象 | 要件（ドキュメントの記載） |
| --- | --- |
| クラウド専用ユーザーのパスワードの**変更** | Free でも可 |
| クラウド専用ユーザーのパスワードの**リセット** | Microsoft 365 Business Standard/Premium、または Entra ID P1/P2（Free は不可） |
| オンプレミス AD への**パスワード書き戻し** | P1・P2 または Microsoft 365 Business Premium。Microsoft Entra Connect か cloud sync を使う |

- 書き戻しは、**送信 443（Service Bus リレー）** を使い、受信のファイアウォール規則は要らない。AD の保護されたグループの管理者は書き戻しでリセットできない。
- Microsoft Entra のパスワードポリシー：**8〜256 文字**、4種類の文字のうち **3種類**以上。ロックアウトは**サインインに 10 回失敗**で発動（ドキュメントの記載）。

> **引っかけ**：SSPR を「選択済み」にして指定できるのは、ポータルでは**グループ1つ**。複数の部署に有効にするなら、それらを含む上位グループを作る。

---

## 7. Microsoft Entra ロール と Azure RBAC ロール（タスク：組み込みの Azure ロールを管理する）

**最も混乱しやすい対比**。名前が似ているが、守る対象が違う。

| 観点 | Microsoft Entra ロール | Azure RBAC ロール |
| --- | --- | --- |
| 守る対象 | Entra のリソース（ユーザー・グループ・アプリ登録・ドメインなど） | Azure のリソース（VM・ストレージ・VNet など） |
| 例 | Global Administrator・User Administrator・Guest Inviter・Groups Administrator | Owner・Contributor・Reader・User Access Administrator |
| 割り当てのスコープ | テナント全体・管理単位・アプリ登録など | 管理グループ／サブスクリプション／リソースグループ／リソース |
| 管理場所 | Microsoft Entra ID > ロールと管理者 | 各リソースの アクセス制御 (IAM) |
| カスタムロール | 作れる（P1 以上） | 作れる（`Actions`・`NotActions`・`DataActions` など） |

- **Entra の Global Administrator は、既定では Azure のサブスクリプションのリソースへの権限を持たない**。Azure 側を操作するには、**アクセスの昇格**（Entra ID > プロパティ > 「Azure リソースのアクセス管理」を**はい**）をして、**ルートスコープ `/` で User Access Administrator** を得る。昇格はユーザー個別で、サインアウト・サインインし直す。不要になったら**いいえ**に戻す。
- 逆に、Azure の Owner は Entra のディレクトリの設定（ユーザー作成など）はできない。

> **引っかけ**：「ユーザーを作る権限」は Entra ロール（User Administrator）、「VM を作る権限」は Azure RBAC（Contributor など）。**Azure の Owner だからユーザーを作れる、はない**。

---

## 8. Azure RBAC の基本（タスク：ロールとスコープ）

### 8.1 基本の4＋1ロール

ドキュメントでは「基本ロール」として次の5つが挙げられている。

| ロール | できること |
| --- | --- |
| **Owner** | すべての操作＋**他者へのロール割り当て** |
| **Contributor** | すべての操作。**ロールの割り当てはできない**（Blueprints の割り当て管理・イメージギャラリーの共有もできない） |
| **Reader** | 見るだけ |
| **User Access Administrator** | アクセス権（ロール割り当て）の管理。自分自身に Owner を付けることもできる |
| **Role Based Access Control Administrator** | ロール割り当ての管理。ただし Azure Policy など他の手段によるアクセス管理はできない |

> **引っかけ**：Contributor は「ほぼ何でもできる」が、**ロールを割り当てる権限（`Microsoft.Authorization/roleAssignments/write`）は無い**。「他の人にアクセス権を付けさせたい」→ Owner か User Access Administrator か RBAC Administrator。

### 8.2 スコープと継承

```
管理グループ（/providers/Microsoft.Management/managementGroups/<名前>）
 └─ サブスクリプション（/subscriptions/<ID>）
     └─ リソースグループ（/subscriptions/<ID>/resourceGroups/<名前>）
         └─ リソース
```

- 上位で割り当てたロールは**下位に継承**される。下位のスコープだけでは取り消せない（上位の割り当てを消す）。
- 割り当ては「**プリンシパル（誰に）＋ロール（何を）＋スコープ（どこで）**」の3点組。プリンシパルはユーザー・グループ・サービスプリンシパル・マネージド ID。
- 個々のユーザーでなく**グループ**に割り当てると管理が楽になる。

### 8.3 ロール定義の構造

| フィールド | 意味 |
| --- | --- |
| `Actions` | 許可する管理プレーンの操作 |
| `NotActions` | `Actions` から**除く**操作 |
| `DataActions` | 許可するデータプレーンの操作（例：blob の読み取り） |
| `NotDataActions` | `DataActions` から除く操作 |
| `AssignableScopes` | このロールを割り当てられるスコープ |

- 実効の権限は **Actions − NotActions**。
- **`NotActions` は拒否（deny）ではない**。別のロールがその操作を許していれば、許可される。
- カスタムロールの `AssignableScopes` に指定できる管理グループは **1つだけ**。`DataActions` を持つカスタムロールは**管理グループのスコープには割り当てられない**。カスタムロールの上限は**テナントあたり 5,000**。
- **管理プレーン**（コントロールプレーン）の権限は**データプレーンに継承されない**。サブスクリプションの Reader はストレージアカウントを見られるが、**中のデータ（blob）は読めない**。データには Storage Blob Data Reader などの `DataActions` を持つロールを別に付ける。

### 8.4 割り当てのコマンド

```bash
# リソースグループのスコープで Reader を付ける
az role assignment create \
  --assignee "taro@contoso.com" \
  --role "Reader" \
  --scope "/subscriptions/<サブスクリプションID>/resourceGroups/rg-app"
```

```powershell
New-AzRoleAssignment -SignInName "taro@contoso.com" `
  -RoleDefinitionName "Reader" -ResourceGroupName "rg-app"
```

### 8.5 拒否の割り当て（deny assignment）

- **直接は作れない**。Azure が作る（例：デプロイメントスタックの保護）。
- ロールの割り当てが許していても**拒否が優先**される。IAM の「拒否の割り当て」タブに出る。

---

## 9. アクセスの割り当てを読み解く（タスク：アクセスの割り当ての解釈）

### 9.1 IAM のタブ

| タブ・操作 | わかること |
| --- | --- |
| アクセスの確認（Check access） | 特定のユーザー／自分が、そのスコープで持つロールの割り当て（継承分を含む）。拒否の割り当ても表示 |
| ロールの割り当て | そのスコープに**直接・継承で**付いている割り当て一覧 |
| ロール | 使えるロール定義の一覧 |
| 拒否の割り当て | そのスコープに効く deny assignment |

- アクセスの確認ペインは、そのスコープと**上位から継承した**割り当てを列挙する。**下位のスコープにある割り当ては含まれない**。

### 9.2 CLI で一覧

```bash
az role assignment list --all --assignee taro@contoso.com
# --all：現在のサブスクリプションとその配下  /  --include-inherited：親スコープの割り当ても含める
# --include-groups：グループ経由の割り当ても含める
```

### 9.3 読み解きの手順（例）

「ユーザー A が VM を削除できない」ときの確認順：

1. A に付いたロール（直接＋所属グループ経由）とスコープ → Contributor 以上が VM の上位スコープにあるか。
2. **拒否の割り当て**が無いか。
3. **リソースロック（CanNotDelete）** が VM・リソースグループ・サブスクリプションに付いていないか（11 節）。ロックは Owner でも止める。
4. **Azure Policy の denyAction** 効果が付いていないか（10 節）。

---

## 10. Azure Policy（タスク：Azure Policy の実装と管理）

### 10.1 用語

| 用語 | 意味 |
| --- | --- |
| ポリシー定義（policy definition） | 条件（if）と効果（then）を書いた規則 |
| イニシアティブ（initiative／policy set） | 複数のポリシー定義を束ねたもの。CLI では「PolicySet」 |
| 割り当て（assignment） | 定義またはイニシアティブを**スコープに適用**する。除外（`notScopes`）を指定できる |
| 除外（exemption） | 特定のリソース／スコープを一時的・例外的に対象外にする。カテゴリは **Waiver**（放棄）と **Mitigated**（別の手段で緩和）。`expiresOn` を付けられる |
| 修復タスク（remediation task） | 既存の非準拠リソースに対して DeployIfNotExists／Modify を実行する |

### 10.2 主な効果（effect）

| 効果 | 動き |
| --- | --- |
| **Deny** | 非準拠になる作成・変更を**拒否**する |
| **Audit** | 非準拠を**記録**する（拒否しない） |
| **Append** | 作成・更新時にフィールド（タグなど）を**追加**する |
| **Modify** | 作成・更新時にプロパティやタグを**追加・更新・削除**する（修復タスクで既存分にも適用できる） |
| **AuditIfNotExists** | 関連リソースが無ければ記録する |
| **DeployIfNotExists** | 関連リソースが無ければ**デプロイ**する（例：診断設定を自動で作る） |
| **DenyAction** | 特定の操作（例：削除）を拒否する |
| **Disabled** | 規則を無効にする（テスト用） |
| **Manual** | 手動で準拠状態を証明する |

- 評価の順は、**Disabled → Append と Modify → Deny → Audit → … → AuditIfNotExists／DeployIfNotExists（リソースプロバイダーが成功を返した後）→ DenyAction は最後**。

### 10.3 評価のタイミング

- 新しい割り当て・更新した割り当て（適用に約5分）。
- リソースの作成・更新（結果が出るまで約15分）。
- サブスクリプションの作成・階層内での移動（約30分）。
- 除外の作成・更新・削除。
- **標準の評価サイクルは24時間に1回**。オンデマンドのスキャンは `az policy state trigger-scan`（PowerShell は `Start-AzPolicyComplianceScan`）。

### 10.4 割り当てと修復

- 割り当ての `enforcementMode` は **Default**（効果を強制）と **DoNotEnforce**（評価だけして強制しない）。
- **DeployIfNotExists と Modify は ID（マネージド ID）が必要**。システム割り当てなら、割り当てにリージョン（location）を指定する。この ID に必要なロールを付与するために **User Access Administrator** 相当の権限が要る。
- 修復タスクの既定：対象リソース数 500（最大 50,000）、並列デプロイ 10（1〜30）。新規・更新されたリソースは自動で修復される。
- 上限（スコープあたり）：ポリシー定義 500、イニシアティブ定義 200、割り当て 200、除外 1,000、`notScopes` は割り当てあたり 400。

### 10.5 Policy と RBAC の比較

| 観点 | Azure Policy | Azure RBAC |
| --- | --- | --- |
| 判断の対象 | **リソースの状態・操作の結果** | **誰が何をしてよいか** |
| 実行者の違い | 問わない（Owner でも拒否される） | 問う |
| 既存リソース | 評価して非準拠にできる（修復も可） | 影響しない |
| 典型例 | 許可リージョンの限定、必須タグ、SKU 制限 | 開発者に Contributor を付ける |

```bash
# 組み込み定義を割り当てる例（許可する場所）
az policy assignment create --name "allowed-locations" \
  --display-name "Allowed locations" \
  --policy "e56962a6-4747-49cd-b67b-bf8b01975c4c" \
  --params '{"listOfAllowedLocations":{"value":["japaneast","japanwest"]}}' \
  --scope "/subscriptions/<サブスクリプションID>"
```

〔補足：上の定義 ID は筆者が記憶している「許可される場所」の組み込み定義の ID で、今回ページで確認していない。試験では書式（`--policy` と `--params` と `--scope`）だけ読めればよい〕

> **引っかけ**：「**既存の**リソースにもタグを付けて直したい」→ Append では既存分は直らない。**Modify（修復タスク）** を使う。

> **引っかけ**：Policy の割り当てを**除外**したいとき、`notScopes` は割り当て自体の除外、**exemption** は個別の例外として期限や理由を記録できる別オブジェクト。

---

## 11. リソースロック（タスク：リソースロックの構成）

| ロックの種類 | ポータル名 | 効果 |
| --- | --- | --- |
| **CanNotDelete** | 削除 | 読み取り・変更はできるが、**削除はできない** |
| **ReadOnly** | 読み取り専用 | 読み取りだけ。**変更も削除もできない**（実質、閲覧者の権限になる） |

- ロールの権限よりロックが優先される（Owner でも削除できない）。ロックを作る・消すには `Microsoft.Authorization/locks/*` が要り、**Owner と User Access Administrator** が持つ。
- **下位に継承**される（後から追加したリソースにも効く）。複数あれば**最も制限の強いロック**が効く。**管理グループには付けられない**。
- ロックは**コントロールプレーンだけ**を止める。データプレーン（blob の読み書きなど）は止まらない。
- ReadOnly の副作用の例：
  - ストレージアカウントの ReadOnly は、**キーの一覧取得（POST）を止め**、コントロールプレーンでのコンテナー作成も止める。
  - リソースグループの ReadOnly は、VM の**起動・再起動を止める**。
- リソースグループの CanNotDelete は、リソースグループごとの削除を止める。**サブスクリプションの「キャンセル」はロックで止められない**。

```bash
az lock create --name LockGroup --lock-type CanNotDelete --resource-group rg-app
```

```powershell
New-AzResourceLock -LockName LockGroup -LockLevel CanNotDelete -ResourceGroupName rg-app
```

> **引っかけ**：「VM を停止・再起動できなくなった」→ 親のリソースグループに **ReadOnly ロック**が付いていないか確認する。ReadOnly は「変更できない」ので、管理操作の一部（起動など）も止まる。

> **引っかけ**：リソースを**ロックの付いたリソースグループへ移動**するのも、ロックに阻まれる（移動元・移動先・サブスクリプションの ReadOnly が移動を止める。13 節）。

---

## 12. タグ（タスク：タグの適用と管理）

- **名前＝値**のペアで、課金の分類・管理に使う。リソース・リソースグループ・サブスクリプションに付けられる。**管理グループには付けられない**。
- 上限：**1つのリソース／リソースグループ／サブスクリプションあたり 50 組**。名前は **512 文字**、値は **256 文字**まで（ストレージアカウントの名前は 128 文字）。名前に使えない文字：`<` `>` `%` `&` `\` `?` `/`。
- **タグ名は大文字小文字を区別しない**（表記は保持される）。**タグの値は区別する**。
- **リソースグループやサブスクリプションのタグは、リソースに継承されない**。継承させたいときは、**Azure Policy**（Modify 効果の組み込み定義「リソースグループからタグを継承する（無ければ）」など）を割り当てる。
- Cost Management の**タグの継承**は別の機能で、リソース自体にタグをコピーするのでなく、**使用状況のレコードにサブスクリプション・リソースグループのタグを適用**する（EA・MCA・MPA が対象）。

```bash
az tag update --resource-id /subscriptions/<ID>/resourceGroups/rg-app \
  --operation Merge --tags Dept=Finance Env=Prod
```

| `--operation` | 動き |
| --- | --- |
| Merge | 既存タグを残して追加・更新 |
| Replace | 既存タグをすべて置き換える |
| Delete | 指定したタグを削除 |

> **引っかけ**：`az tag create` は既存のタグをすべて**置き換える**。タグを追加したいだけなら `az tag update --operation Merge`。

---

## 13. リソースグループ（タスク：リソースグループの管理）

- リソースは**ちょうど1つ**のリソースグループに属する。リソースグループを削除すると、**中身のリソースもすべて削除**される。
- リソースグループの**場所**は、メタデータを置くリージョン。**中のリソースは別のリージョンでもよい**。
- 〔補足：リソースグループの名前変更は、確認したページに記述が無かった。一般には名前を変えられない〕
- **リソースの移動**：リソースグループ間・サブスクリプション間（同じテナント内）で移せる。
  - 移動中は移動元と移動先のリソースグループが**ロックされる**（新規作成・更新・削除が不可、最大4時間）。既存のリソースの動作は止まらない。
  - **リソース ID が変わる**。変わらないのは場所（リージョンは移らない）。
  - **ロールの割り当ては付いてこない**（孤立する）。
  - 1回の操作は**最大 800 リソース**。**リソースグループ自体は別サブスクリプションへ移せない**。
  - 移動元・移動先・サブスクリプションに **ReadOnly ロック**があると移動できない。
  - 必要な権限：移動元で `Microsoft.Resources/subscriptions/resourceGroups/moveResources/action`、移動先で `Microsoft.Resources/subscriptions/resourceGroups/write`。

```bash
az resource move --destination-group rg-new --ids <リソースID1> <リソースID2>
# 別のサブスクリプションへ：--destination-subscription-id <ID> を足す
```

```powershell
Move-AzResource -DestinationResourceGroupName rg-new -ResourceId $ids
```

> **引っかけ**：リソースグループを**移動して別リージョンに引っ越す**ことはできない。移動できるのは「所属するリソースグループ（とサブスクリプション）」だけ。リージョンの移動は別の手段（3章の VM の項を参照）。

---

## 14. サブスクリプション（タスク：サブスクリプションの管理）

- 1つのサブスクリプションは、**ちょうど1つの Microsoft Entra テナントを信頼**する。1つのテナントは複数のサブスクリプションから信頼される。
- **ディレクトリの変更**：Owner が必要で、アカウントが両方のディレクトリに存在すること。変更すると**Azure のロール割り当てとクラシック管理者のアクセスは失われ**、キーコンテナー・マネージド ID などは再設定が要る。**課金の所有権は変わらない**。
- 状態：**Active（Enabled）／Warned／Past Due／Disabled／Expired／Deleted**。

| 状態 | 動き（ドキュメントの記載） |
| --- | --- |
| Disabled・Expired | PUT／PATCH／POST は不可、**GET と DELETE は可**。Disabled は 1〜90 日の間に完全に削除される |
| Warned | GET と DELETE のみで、課金されない |
| Past Due | すべての操作が引き続き可能 |

- **キャンセル**：課金が即時に止まり、VM は割り当て解除、ストレージは読み取り専用になる。**3 日後に「削除」が可能**になる（パートナー経由は 7 日）。データは 30〜90 日保持され、キャンセルの **90 日後に自動削除**される。90 日以内なら再有効化できる。キャンセルには Owner が必要。
- 〔補足：`az account set --subscription <ID|名前>` で既定のサブスクリプションを切り替える。確認したページには記述が無かった〕

> **引っかけ**：サブスクリプションのディレクトリを変えても**課金の所有者は変わらない**。課金の所有権の移管は別の手続き。

---

## 15. コスト管理と Azure Advisor（タスク：アラート・予算・Advisor の推奨）

### 15.1 予算（Budget）とコストアラート

| 項目 | 内容（ドキュメントの記載） |
| --- | --- |
| スコープ | 管理グループ・サブスクリプション・リソースグループ（EA／MCA では課金スコープも） |
| アラートの条件 | **実績**または**予測**の支出が、しきい値（予算に対する %）を超えたとき。**最大5つのしきい値と5つのメール** |
| しきい値の範囲 | 0.01〜1000% |
| 評価の頻度 | **24 時間ごと** |
| 動作 | **リソースを止めたりしない**（通知と、アクショングループの呼び出しだけ） |
| リセット期間 | 月次・四半期・年次（または課金月・課金四半期・課金年） |
| アクショングループ | **サブスクリプションとリソースグループのスコープでのみ**利用できる |
| 権限 | Owner は作成・変更・削除でき、Contributor は自分の予算を管理できる |

- コストアラートの種類：**予算アラート**、**クレジットアラート**（Azure 事前購入の 90%・100%。EA のみ）、**部署の支出割当アラート**（EA のみ）。異常（anomaly）アラートは別途作る。

> **引っかけ**：予算を超えても**リソースは止まらない**。止めたいなら、アクショングループ経由で Automation や Logic Apps から停止処理を自分で実装する。

### 15.2 Azure Advisor

- 推奨の分類は5つ：**信頼性（Reliability）・セキュリティ（Security）・パフォーマンス（Performance）・コスト（Cost）・オペレーショナルエクセレンス（Operational excellence）**。
- 見るには Owner・Contributor・Reader のいずれかが必要。推奨の状態は **Postponed（延期）・Dismissed（却下）・Completed（完了）**。
- **Advisor スコア**：総合スコアと5分類のスコア（%）。総合は5分類の平均。更新は少なくとも1日1回で、対処が反映されるまで**少なくとも 24 時間**かかる。
- コスト分析（Cost analysis）では、**タグでグループ化**して部署別などの費用を見られる。

---

## 16. 管理グループ（タスク：管理グループの構成）

- **サブスクリプションを束ねる**階層で、RBAC と Azure Policy が**下に継承**される。
- 制限：**ディレクトリあたり 10,000**。階層の深さは**ルートとサブスクリプションの階層を除いて 6 レベル**。管理グループ・サブスクリプションの親は**1つ**。
- **ルート管理グループ**（表示名「Tenant root group」）の ID は**テナント ID**。移動も削除もできない。**新しいサブスクリプションは既定でここに入る**（既定の管理グループは、ルートの設定で変更できる）。既定では**誰もルート管理グループにアクセス権を持たない**。Global Administrator は 7 節の昇格で得る。
- 管理グループを作れるのは、**既定では全ユーザー**。階層の保護（`requireAuthorizationForGroupCreation`）を有効にすると、ルートで `Microsoft.Management/managementGroups/write` を持つユーザーだけになる。

```bash
# サブスクリプションを管理グループへ入れる
az account management-group subscription add --name mg-prod --subscription <サブスクリプションID>
# 管理グループの親を変更する
az account management-group update --name mg-prod --parent mg-root-corp
```

```powershell
New-AzManagementGroupSubscription -GroupId mg-prod -SubscriptionId <サブスクリプションID>
Update-AzManagementGroup -GroupId mg-prod -ParentId <親のID>
```

〔補足：管理グループの作成は `az account management-group create --name <ID> --display-name <名前> --parent <親ID>`。`update --parent` の書式からの類推で、`create` のページは確認できなかった〕

> **引っかけ**：管理グループに**タグは付けられない**し、**ロックも付けられない**。RBAC と Policy の継承の入れ物と考える。

> **引っかけ**：6 レベルには**ルートもサブスクリプションも数えない**。「7 階層」と数えて迷わない。

---

## 17. 判断の型（まとめ）

| 状況 | 答え |
| --- | --- |
| 部署の属性で自動的にグループへ入れたい | Dynamic User グループ（Entra ID P1） |
| 他社の人にリソースを使わせたい | B2B ゲストを招待し、**Azure RBAC ロール**を割り当てる |
| 他の人にロールを割り当てさせたい | Owner・User Access Administrator・RBAC Administrator（Contributor は不可） |
| グローバル管理者が Azure のサブスクリプションを操作したい | アクセスの昇格（ルート `/` で User Access Administrator） |
| 許可するリージョンを限定したい | Azure Policy（Deny／許可される場所） |
| 既存リソースにタグを付けて直したい | Policy の Modify と修復タスク |
| Owner でも誤削除できないようにしたい | CanNotDelete ロック |
| 予算超過を知りたい（止めはしない） | 予算とコストアラート（アクショングループで自動対応） |
| 複数サブスクリプションに同じ権限・ポリシーを適用したい | 管理グループで割り当てる |
| リソースを別のサブスクリプションへ移したい | `az resource move`（同じテナント内。ロール割り当ては付かない） |

---

## 出典（確認した事実の URL）

すべて learn.microsoft.com/en-us/ 配下。取得日 2026-12-10。

| 事実 | URL（パス） |
| --- | --- |
| 旧称 Azure Active Directory（Azure AD）から Microsoft Entra ID への名称変更 | entra/fundamentals/new-name |
| ユーザー作成・削除・復元、必要なロール | entra/fundamentals/how-to-create-delete-users |
| ゲストの UserType・UPN・招待の引き換え | entra/external-id/user-properties |
| 外部コラボレーションの設定（招待できる人・ゲストの権限） | entra/external-id/external-collaboration-settings-configure |
| グループの種類・メンバーシップ・ロール割り当て可能なグループ | entra/fundamentals/concept-learn-about-groups ／ entra/fundamentals/how-to-manage-groups |
| 動的メンバーシップ | entra/identity/users/groups-dynamic-membership |
| エディション | entra/fundamentals/licensing |
| SSPR の有効化・ポリシー・ライセンス・書き戻し | entra/identity/authentication/tutorial-enable-sspr ／ concept-sspr-policy ／ concept-sspr-licensing ／ concept-sspr-writeback |
| 基本ロール・アクセスの昇格 | role-based-access-control/rbac-and-directory-admin-roles ／ elevate-access-global-admin |
| スコープ・ロール定義・拒否の割り当て・アクセスの確認 | role-based-access-control/scope-overview ／ role-definitions ／ deny-assignments ／ check-access |
| 割り当ての CLI・PowerShell | role-based-access-control/role-assignments-cli ／ role-assignments-list-cli ／ role-assignments-powershell |
| Azure Policy の効果・評価・割り当て・修復・除外 | governance/policy/concepts/effect-basics ／ assignment-structure ／ remediation-structure ／ exemption-structure ／ governance/policy/how-to/get-compliance-data ／ governance/policy/overview |
| リソースロック | azure-resource-manager/management/lock-resources |
| タグ | azure-resource-manager/management/tag-resources ／ tag-policies ／ cost-management-billing/costs/enable-tag-inheritance |
| リソースグループの概要・移動 | azure-resource-manager/management/overview ／ move-resource-group-and-subscription |
| サブスクリプションとディレクトリ・状態・キャンセル | entra/fundamentals/how-subscriptions-associated-directory ／ cost-management-billing/manage/subscription-states ／ cancel-azure-subscription |
| 予算・コストアラート | cost-management-billing/costs/tutorial-acm-create-budgets ／ cost-mgt-alerts-monitor-usage-spending |
| Azure Advisor | advisor/advisor-overview ／ advisor/advisor-score |
| 管理グループ | governance/management-groups/overview ／ manage ／ how-to/protect-resource-hierarchy |
| 各種の上限（管理グループ・タグ・ロック・ロール割り当て・Policy） | azure-resource-manager/management/azure-subscription-service-limits |
