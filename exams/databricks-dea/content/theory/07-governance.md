---
title: ガバナンスとセキュリティ（Unity Catalog の階層・権限・管理テーブルと外部テーブル・行フィルターと列マスク・ABAC）
order: 7
field: ガバナンスとセキュリティ
desc: Unity Catalog のオブジェクトモデルと階層・管理テーブルと外部テーブルの違いと変換・GRANT と REVOKE と権限の継承・DENY の扱い・ボリューム・行フィルターと列マスク・ABAC ポリシー・OpenSharing と Lakehouse Federation
---

# ガバナンスとセキュリティ（Unity Catalog の階層・権限・管理テーブルと外部テーブル・行フィルターと列マスク・ABAC）

この分野は試験ガイドで **15%**（45問中およそ7問）。**Unity Catalog の階層と権限（継承）**、**管理テーブルと外部テーブルの違い**、**行フィルター・列マスク・ABAC の使い分け**が中心。権限は**「データを読むには SELECT だけでなく親への USE が要る」**という型が頻出。プロダクト名は Databricks の現行表記のまま英語で書く。

| 試験ガイドの項目（言い換え） | 節 |
| --- | --- |
| 7.1 管理テーブルと外部テーブルの違いと、基本操作（作成・変更・削除・両者の変換） | 2・3・4 |
| 7.2 UI と SQL で、ユーザー・グループ・サービスプリンシパルに、適切な階層で GRANT・REVOKE・DENY を設定 | 1・5・6・7 |
| 7.3 列レベルのマスクと行レベルのセキュリティ（グループに基づく可視性の制限） | 8・9 |
| 7.4 Unity Catalog の ABAC ポリシーによる、行フィルターと列マスクの一元的な制御 | 10・11 |

---

## 1. Unity Catalog のオブジェクトモデル

**Unity Catalog** のガバナンス対象は**セキュリタブル（securable）オブジェクト**：権限を**ユーザー・サービスプリンシパル・グループ**に付与できるオブジェクト。

```
メタストア
 ├─ カタログ（catalog）
 │   └─ スキーマ（schema）
 │       ├─ テーブル（管理／外部）・ビュー・マテリアライズドビュー・ストリーミングテーブル
 │       ├─ ボリューム（管理／外部）
 │       └─ 関数・モデル
 ├─ ストレージ資格情報（storage credential）
 ├─ 外部ロケーション（external location）
 ├─ 接続（connection）
 └─ 共有（share）・受信者（recipient）
```

- テーブル・ビュー・ボリューム・関数・モデルは **`catalog.schema.object` の3階層**の名前空間。
- **ストレージ資格情報・外部ロケーション・接続・共有**は、カタログの中ではなく**メタストア直下**。
- **すべてのセキュリタブルには所有者**がいて、**所有者はそのオブジェクトの全権限を持ち、他者に付与できる**。
- **プリンシパル**：**ユーザー**（SQL では `user@domain`、UI ではメールアドレス）・**サービスプリンシパル**（applicationId）・**グループ**（名前）。ハイフンなど特殊文字を含む名前は**バッククォート**で囲む。
- **ベストプラクティス**：権限は**グループ**に付与し、ユーザーはグループに所属させる〔補足：この推奨はドキュメントの確認したページには明記が無く、一般的な運用の理解〕。

出典：<https://docs.databricks.com/aws/en/data-governance/unity-catalog/> ・ <https://docs.databricks.com/aws/en/data-governance/unity-catalog/manage-privileges/>

---

## 2. 管理テーブルと外部テーブル

| | **管理テーブル（managed）** | **外部テーブル（external）** |
| --- | --- | --- |
| 既定か | **既定で推奨**（`LOCATION` を付けないと作られる） | `LOCATION` を付ける |
| データの管理者 | **Unity Catalog**が読み書き・ストレージ・最適化の責任を持つ | **利用者**が自分のクラウドストレージで管理。Unity Catalog は**メタデータのガバナンスのみ**でライフサイクル・最適化・場所・レイアウトは管理しない |
| 形式 | **Delta**（`USING iceberg` を付ければ Iceberg）。外部は **DELTA・CSV・JSON・AVRO・PARQUET・ORC・TEXT** | 左に同じ |
| 保存場所 | スキーマまたはカタログの**管理ストレージ**（Unity Catalog が決める） | **外部ロケーション**として Unity Catalog に登録されたパス |
| **`DROP TABLE`** | メタデータを消す。**データは既定で 7 日間残り、`UNDROP TABLE` で復元**できる。期間後に**非同期で削除** | **メタデータだけ**消す。**データファイルは削除されない**（自分で消す） |
| 最適化 | **予測最適化が既定で有効**、メタデータのキャッシュ、自動 Liquid Clustering、AI による圧縮と統計 | 自動の最適化は無い |
| アクセス | **テーブル名（カタログ・スキーマ）で読み書き**。**パスでのアクセスは不可** | 外部エンジンがパスで直接読める。**直接のファイルアクセスには Unity Catalog の権限が効かない** |
| 作成の権限 | `USE CATALOG`・`USE SCHEMA`・`CREATE TABLE` | 左に加え、パスを含む外部ロケーションへの **`CREATE EXTERNAL TABLE`** |
| 削除の権限 | 所有者または `MANAGE` | 所有者または `MANAGE` |
| 向く用途 | ほとんどの場合（Databricks が推奨） | **管理テーブルが対応しない形式**（JSON・Avro など）の既存データの登録／**Databricks 以外のクライアントが直接ファイルを読む**必要があるとき |

```sql
-- 管理テーブル（LOCATION なし）
CREATE TABLE main.sales.orders (order_id BIGINT, amount DECIMAL(18,2));

-- 外部テーブル（LOCATION あり。パスは Unity Catalog の外部ロケーション内）
CREATE TABLE main.sales.orders_ext (order_id BIGINT, amount DECIMAL(18,2))
LOCATION 's3://my-bucket/tables/orders_ext';

DROP TABLE main.sales.orders;          -- 管理：7 日間は UNDROP 可
UNDROP TABLE main.sales.orders;
```

- **管理テーブルの復元期間**（既定 7 日）は、カタログまたはスキーマの管理者が **`RETAIN DROPPED TO`** で **0 時間（復元なし）または 7〜30 日**に設定できる（パブリックプレビュー）。スキーマの設定がカタログの設定に優先。
- 外部テーブルの**場所は、管理テーブルの場所と重ならない**こと。
- 外部テーブルで、**外部のクライアントやパス経由でメタデータを変えた**場合は、Unity Catalog に自動では同期されない。`MSCK REPAIR TABLE <table> SYNC METADATA` で同期する。

> **引っかけ**：「外部テーブルを `DROP` するとデータも消える」は誤り。**消えるのはメタデータだけ**。逆に**管理テーブルの `DROP` はデータも（猶予期間のあとで）消える**。

> **引っかけ**：外部テーブルは、**外部ロケーションに登録されたパス**でなければ作れない。**テーブルの権限（SELECT など）とは別に、ストレージの場所の権限（CREATE EXTERNAL TABLE）が要る**。

出典：<https://docs.databricks.com/aws/en/tables/managed> ・ <https://docs.databricks.com/aws/en/tables/external> ・ <https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-create-table-using>

---

## 3. 管理テーブルと外部テーブルの変換

### 外部 → 管理：`SET MANAGED`

```sql
ALTER TABLE main.sales.my_external_table SET MANAGED;

-- Iceberg の読み取り（UniForm）が有効なテーブルの場合
ALTER TABLE main.sales.my_external_table SET MANAGED TRUNCATE UNIFORM HISTORY;
```

| 項目 | 内容 |
| --- | --- |
| 要件（外部テーブル） | **Delta 形式**。**Databricks Runtime 17.3 LTS 以上またはサーバーレス**。テーブルの **OWNER または MANAGE**。変換の間は **`OPTIMIZE` を実行・スケジュールしない**。読み書きは Runtime 15.4 LTS 以上を推奨 |
| `MOVE`／`COPY` | **外部テーブルには付けない**（付けるとエラー）。`MOVE`／`COPY` は **フォーリン（foreign）テーブル**用で、省略するとエラー |
| 利点 | **ダウンタイムを最小化**／同時書き込みに対応／**パスベースのアクセスをリダイレクト**／**ロールバック可能**（`DEEP CLONE`・CTAS より推奨） |

### ロールバック：`UNSET MANAGED`

```sql
ALTER TABLE main.sales.my_managed_table UNSET MANAGED;
```

| 項目 | 内容 |
| --- | --- |
| 期間 | 変換から **14 日以内**。Databricks は元の外部ロケーションのデータを **14 日間**保持する |
| 効果 | テーブルのメタデータが**元の外部ロケーションを指す**。変換後に管理ロケーションへ書いた分は**保持される** |
| タイムトラベル | 変換〜ロールバックの間のコミットは**バージョン**では戻れるが**タイムスタンプでは戻れない** |
| 後片付け | ロールバックの **7 日後**に管理ロケーション側のデータが自動で削除される。**ストリーミングジョブは再起動が必要**（変換時も） |
| 14 日を過ぎたら | 予測最適化が有効なら**自動**でデータを削除。無効なら変換後のテーブルで **`VACUUM`** |
| 要件 | サーバーレスまたは **Runtime 17.3 LTS 以上** |

### 管理 → 外部

- **ドキュメントでは、管理テーブルを外部テーブルへ変える一般的なコマンドは示されていない**。`ALTER TABLE ... SET EXTERNAL` というコマンドも確認できない。**唯一の戻し方は、直近の外部→管理の変換の `UNSET MANAGED`（14 日以内）**。
- 外部テーブルにしたいときの一般的な手段は、**新しく外部テーブルを作ってデータを書き込む**（例：`CREATE TABLE ... LOCATION` ＋ CTAS）〔補足：この手順はドキュメントの確認したページには無く、一般的な考え方〕。

> **引っかけ**：変換の取り消しとして文書化されているのは **`UNSET MANAGED`**（14 日以内）だけ。**`RESTORE TABLE`** は**データの版**を戻す操作で、テーブルの種類（管理／外部）は戻らない。

> **引っかけ**：変換には `OPTIMIZE` が**走っていない**ことが条件。変換中に動かすと失敗の原因になる。

出典：<https://docs.databricks.com/aws/en/tables/convert-external-managed> ・ <https://docs.databricks.com/aws/en/tables/convert-to-managed-rollback>

---

## 4. ボリューム

**ボリューム**は、**表形式でないデータ**（構造化・半構造化・非構造化の任意の形式）を扱う Unity Catalog のオブジェクト。クラウドのストレージ上の論理的な場所に対応する。**パスベースで、ボリューム内のファイルをテーブルとして登録することはできない**。

| | 管理ボリューム | 外部ボリューム |
| --- | --- | --- |
| 場所 | スキーマの管理ストレージ内（Unity Catalog が作成） | **既存のクラウドストレージのパス** |
| 削除 | レイアウトと削除を Unity Catalog が制御（**7 日の復旧期間**が既定） | ボリュームを削除してもデータは**残る** |
| 向く用途 | Databricks だけで使うワークロード | Databricks と外部システムが混在 |

- パス：**`/Volumes/<catalog>/<schema>/<volume>/<path>/<file>`**。Spark・SQL・Python などで同じパスが使える。
- 権限：**`READ VOLUME`**（読み取り）・**`WRITE VOLUME`**（追加・変更・削除）。どちらも**親の `USE CATALOG` と `USE SCHEMA`** が必要で、スキーマやカタログからの**継承**もある。
- 用途：ETL の**着地領域**・Auto Loader／COPY INTO／CTAS の**ステージング**・探索や ML のファイル・画像や PDF・ライブラリ（JAR・ホイール）・ログやチェックポイント。
- コンピュートは **Unity Catalog 対応**（SQL ウェアハウス、または Runtime 13.3 LTS 以上）。

出典：<https://docs.databricks.com/aws/en/volumes/> ・ <https://docs.databricks.com/aws/en/data-governance/unity-catalog/manage-privileges/privileges>

---

## 5. 権限の付与と取り消し

```sql
GRANT USE CATALOG ON CATALOG main TO `data-analysts`;
GRANT USE SCHEMA  ON SCHEMA  main.sales TO `data-analysts`;
GRANT SELECT      ON TABLE   main.sales.orders TO `data-analysts`;

REVOKE SELECT ON TABLE main.sales.orders FROM `data-analysts`;
SHOW GRANTS ON TABLE main.sales.orders;
ALTER TABLE main.sales.orders OWNER TO `data-engineers`;
```

| 構文 | 内容 |
| --- | --- |
| `GRANT <権限> ON <種類> <名前> TO <プリンシパル>` | 付与 |
| `REVOKE <権限> ON <種類> <名前> FROM <プリンシパル>` | 取り消し。**付与していなくてもエラーにならない** |
| `SHOW GRANTS [プリンシパル] ON <種類> <名前>` | 付与の一覧 |
| `ALTER <種類> <名前> OWNER TO <プリンシパル>` | 所有者の変更 |

### 主な権限

| 権限 | できること | 要件・注意 |
| --- | --- | --- |
| **`USE CATALOG`** | カタログ内のオブジェクトへの**アクセスの入口** | **それだけではデータは読めない**。付与できるのはカタログの所有者か MANAGE を持つ者。**カタログのレベルでのみ**適用（継承の対象にならない） |
| **`USE SCHEMA`** | スキーマ内のオブジェクトへのアクセスの入口 | それだけではデータは読めない。**カタログに付与するとすべてのスキーマに効く** |
| **`SELECT`** | テーブル・ビュー・マテリアライズドビューなどの**参照** | **親の `USE CATALOG` と `USE SCHEMA` が必要** |
| **`MODIFY`** | テーブルへの挿入・更新・削除 | **`SELECT` も必要**（＋親の USE）。フォーリンテーブルには付与できない |
| **`CREATE TABLE`** | スキーマ内でテーブルやビューを作成 | `USE CATALOG`・`USE SCHEMA` が必要。**スキーマのレベルでの付与を推奨** |
| **`EXECUTE`** | 関数の呼び出し、登録済みモデルによる推論 | モデルは関数なので `GRANT EXECUTE ON FUNCTION` |
| **`READ VOLUME`／`WRITE VOLUME`** | ボリュームのファイルの読み取り／書き込み | 親の USE が必要 |
| **`MANAGE`** | 権限の管理・所有権の移転・名前変更・削除を所有者でなくても行う | **`ALL PRIVILEGES` に含まれない**。保持者は**自分に権限を付与できる** |
| **`BROWSE`** | `USE CATALOG` や `USE SCHEMA` なしで**メタデータの発見**・アクセスの申請 | データのオブジェクトは**カタログのレベルのみ** |
| **`ALL PRIVILEGES`** | 該当する権限の**束**（テーブルなら `SELECT`・`MODIFY`・`APPLY TAG`） | `MANAGE`・`READ METADATA`・`EXTERNAL USE ...` は**含まない**。`SHOW GRANTS` には `ALL PRIVILEGES` とだけ出る |

### 継承

- **カタログやスキーマへの付与は、現在および将来の子オブジェクトへ継承**される（階層：カタログ → スキーマ → テーブル・ビュー・ボリュームなど）。
- **テーブルを読む**には、**テーブルの `SELECT`** ＋ **スキーマの `USE SCHEMA`** ＋ **カタログの `USE CATALOG`**。
- **`MANAGE` を親に付与すると**、その配下のすべてに効く。
- **ワークスペースのカタログ**：すべてのワークスペースユーザーが `USE CATALOG`、`default` スキーマで `USE SCHEMA`・`CREATE TABLE` などを**既定で**持つ。

```sql
-- カタログに SELECT を付与すると、配下のすべてのスキーマ・テーブルに継承される
GRANT SELECT ON CATALOG main TO `auditors`;
```

> **引っかけ**：スキーマに `SELECT` を付与しても、**カタログの `USE CATALOG` が無ければ読めない**。権限の問題は「**階層の上から USE が揃っているか**」を最初に疑う。

> **引っかけ**：`USE CATALOG` は**カタログのレベルのみ**、`USE SCHEMA` は**カタログに付与すれば全スキーマに**効く。

> **引っかけ**：`ALL PRIVILEGES` は**すべての権限ではない**（`MANAGE` などを含まない）。

出典：<https://docs.databricks.com/aws/en/data-governance/unity-catalog/manage-privileges/> ・ <https://docs.databricks.com/aws/en/data-governance/unity-catalog/manage-privileges/privileges>

---

## 6. DENY の扱い

試験ガイドは GRANT・REVOKE・DENY を挙げているが、ドキュメントの記載は次のとおり。

| | 内容 |
| --- | --- |
| **SQL の `DENY` 文** | **`hive_metastore` カタログとそのオブジェクトにのみ適用**。ドキュメントは「**Unity Catalog ではサポートされない**」と明記。`DENY` は付与（明示・暗黙）より**優先**し、`REVOKE` で解除する |
| **Unity Catalog での拒否** | **ABAC の DENY ポリシー（Beta）**。対象にできるのは **`MANAGE ACCESS CONTROL` 権限の拒否**のみ（ドキュメントの記載） |

```sql
-- Hive メタストアの表アクセス制御（Unity Catalog ではない）
DENY SELECT ON TABLE hive_metastore.default.t TO `alf@melmak.et`;
REVOKE SELECT ON TABLE hive_metastore.default.t FROM `alf@melmak.et`;
```

- Unity Catalog の権限は**付与（GRANT）して許可する**モデルで、**付与していなければ拒否**。**特定の人を除外**したいときは、**そのグループに付与しない**、行フィルター・列マスク（8・9 節）、ABAC（10 節）で設計する。

〔補足：試験ガイドの項目に DENY が含まれるが、Unity Catalog の SQL の `DENY` 文はドキュメント上サポート外。試験で DENY が出たら、**「Hive メタストア用の文」「Unity Catalog では ABAC の DENY ポリシー（Beta、`MANAGE ACCESS CONTROL`）」**のどちらの文脈かを見分ける〕

> **引っかけ**：Unity Catalog で「**同じテーブルを、グループによって見せ方を変えて**公開する」ときの手段は、権限の GRANT／DENY ではなく**行フィルター・列マスク・ABAC**。

出典：<https://docs.databricks.com/aws/en/sql/language-manual/security-deny> ・ <https://docs.databricks.com/aws/en/data-governance/unity-catalog/manage-privileges/privileges> ・ <https://docs.databricks.com/aws/en/data-governance/unity-catalog/abac/>

---

## 7. 外部ロケーションとストレージ資格情報

- **ストレージ資格情報**：クラウドのストレージへアクセスするための認証。**外部ロケーション**：クラウドのパスとストレージ資格情報の組み合わせ。**どちらも Unity Catalog の securable**（メタストア直下）。
- 外部テーブル・外部ボリューム・ファイル到着トリガー・COPY INTO のソースは、**外部ロケーションに登録されたパス**を前提にする。
- 外部ロケーションでは**ファイルイベント**を有効にできる（ファイル到着トリガー・Auto Loader のファイル通知で使う）。

---

## 8. 行フィルターと列マスク

**テーブルごとに、実行時にデータの見え方を変える**機能。どちらも **SQL の UDF（関数）**で定義する。

| | **行フィルター（row filter）** | **列マスク（column mask）** |
| --- | --- | --- |
| 役割 | 条件を**満たさない行を結果から除く** | 列の値を**元の値または隠した値**に置き換える |
| 関数 | **真偽値**を返す。真でない行は除外 | 列の値を受け取り、**列の型と同じ（または変換できる）型**の値を返す |
| 適用 | `ALTER TABLE t SET ROW FILTER <fn> ON (col)` | `ALTER TABLE t ALTER COLUMN col SET MASK <fn>` |
| 数 | テーブルに設定 | **1つの列に1つのマスク**。マスクは**他の列を引数**に取れる |

```sql
-- 行フィルター：人事グループ以外は自分の部署の行だけ
CREATE FUNCTION main.gov.dept_filter(dept STRING)
RETURN is_account_group_member('hr_admins') OR dept = 'public';

ALTER TABLE main.hr.employees SET ROW FILTER main.gov.dept_filter ON (department);

-- 列マスク：hr_admins だけが給与の実値を見る
CREATE FUNCTION main.gov.mask_salary(salary DECIMAL(12,2))
RETURN CASE WHEN is_account_group_member('hr_admins') THEN salary ELSE NULL END;

ALTER TABLE main.hr.employees ALTER COLUMN salary SET MASK main.gov.mask_salary;
```

- **`is_account_group_member(group)`**：セッションのユーザーが、指定した**アカウントレベルのグループ**の**直接または間接のメンバー**なら true（BOOLEAN）。**ワークスペースレベルのグループではなく、アカウントレベル**。Databricks SQL・Databricks Runtime・Unity Catalog で使える。
- **型を揃える**：関数の引数の型は**列の型に合わせる**。合わないと、ANSI モードを無効にした環境では、**変換に失敗して NULL になり、フィルターが「NULL なら真」の条件だと全行が返る**ような事故が起きる。**ANSI モードを有効（`spark.sql.ansi.enabled = true`）**にして、変換の失敗をエラーにするのが推奨。

**制限（ドキュメントの記載）**

- **ビューには適用できない**。
- **Delta Lake の API は非対応**・**パスベースのファイルアクセスは非対応**。
- **タイムトラベル・ディープクローン・シャロークローンは非対応**。
- OpenSharing の提供側は、これらを持つテーブルを共有できない。
- **MERGE** は、ポリシーがネスト・集計・ウィンドウ・limit・非決定的な関数を使うと非対応。
- 参照先のテーブルが**フィルターやマスクを持たない**こと（循環の禁止）。
- Runtime 12.2 LTS 未満は非対応（安全に失敗してデータを返さない）。**Dedicated アクセスモードの読み取りは Runtime 15.4 LTS 以上＋ワークスペースでサーバーレスが有効**、書き込みは 16.3 以上で `MERGE INTO` などの対応するパターン。

**性能**：関数は**単純に**（`CASE` を優先、マッピングテーブルやサブクエリは避ける）。**異なるマスクの数を抑え、関数を再利用**する。引数を最小に（参照した列は最適化で消せない）。**決定的で例外を投げない式**（`try_divide`）を使う（エラーはフィルター前の値を漏らしうる）。**Python UDF より SQL UDF**。

> **引っかけ**：行フィルターは**行を消す**、列マスクは**値を変える（行は残る）**。「特定のグループだけに値を見せ、他の人には隠した値」は**列マスク**。「特定の地域の行だけ」は**行フィルター**。

> **引っかけ**：`is_account_group_member` は**アカウントレベル**のグループ。**ワークスペースのローカルグループ**の判定には使えない。

出典：<https://docs.databricks.com/aws/en/tables/row-and-column-filters> ・ <https://docs.databricks.com/aws/en/sql/language-manual/functions/is_account_group_member>

---

## 9. 動的ビューとの違い

- **動的ビュー**も `is_account_group_member()` で、同じ元テーブルから**見せる行や値を変える**。**ビュー側**にロジックを置く方式で、利用者にはビューへの権限を与える。
- 行フィルターと列マスクは**テーブルに直接**付き、**テーブルを読む経路を問わず**効く。ビューには付けられない。

〔補足：動的ビューの詳細・使い分けの公式の推奨は、今回確認したページ（行フィルターと列マスクのページが動的ビューに触れるのは `is_account_group_member` の例示のみ）には書かれていない〕

---

## 10. ABAC（属性ベースのアクセス制御）

**ABAC** は、**属性の評価**でアクセスを決める方式。属性は、**データ**（**ガバナンスタグ**）、**ユーザー**（ID 属性、Beta）、**リクエスト**（コンテキスト属性、Beta）のいずれか。**ポリシーは、カタログ・スキーマ・テーブルのレベル**（メタストアのレベルは Beta）に付け、**動的に評価**される。対象の属性を持つオブジェクトには、**ポリシーが自動で効く**ので、**1つのポリシーでメタストア・カタログ・スキーマ全体を覆える**。

| ポリシーの種類 | 内容 |
| --- | --- |
| **行フィルターと列マスク** | テーブルの行・列のセキュリティ |
| **GRANT** | 対応するセキュリタブルへの**動的な権限付与** |
| **DENY**（Beta） | **`MANAGE ACCESS CONTROL` 権限を拒否**する |
| **サービス** | モデルサービス・MCP サービスなどの AI ガードレール |

**ポリシーの流れ**：（1）列などに**ガバナンスタグ**を付ける（例：`pii = ssn`）→（2）**ポリシー**を、そのタグを持つ列／テーブルに自動適用するよう定義（マスクの関数を指定）→（3）新しくタグが付いたオブジェクトにも**自動で適用**。

〔補足：`CREATE POLICY` の構文（`MATCH COLUMNS`・`TO ... EXCEPT` など）は、今回確認した ABAC の概念のページには載っていないので記載しない〕

### 行フィルター・列マスク（手動）と ABAC の比較

| | **手動の行フィルター／列マスク** | **ABAC のポリシー** |
| --- | --- | --- |
| 設定の単位 | **テーブルごと**・列ごとに関数を貼る | **タグ**で対象を決め、**カタログ・スキーマ・テーブルに1つのポリシー**で多数のテーブルへ |
| 一元管理 | 各テーブルに散らばる | **一元的**（新しいテーブルにも自動） |
| **テーブルの所有者による変更** | 所有者が付け外しできる | 〔補足：ポリシーはテーブルの所有者による上書き・削除ができない、という点は ABAC のページでは確認できなかった。ページが述べるのは、ポリシーを付けられるレベル（メタストア〔Beta〕・カタログ・スキーマ・テーブル）まで〕 |
| 適した場面 | 少数のテーブル・個別の事情 | **機微データの規模の大きい制御**（PII など） |

> **引っかけ**：ABAC は「**タグ（属性）で対象を選ぶ**」仕組み。**特定のテーブル名を1つずつ指定する**のは手動の行フィルター・列マスクのやり方。

> **引っかけ**：ABAC の**GRANT ポリシー**と、**DENY ポリシー（Beta、`MANAGE ACCESS CONTROL`）**を、SQL の `GRANT`／`DENY` 文と混同しない。

出典：<https://docs.databricks.com/aws/en/data-governance/unity-catalog/abac/> ・ <https://docs.databricks.com/aws/en/tables/row-and-column-filters>

---

## 11. OpenSharing と Lakehouse Federation

| | **OpenSharing**（旧 Delta Sharing） | **Lakehouse Federation** |
| --- | --- | --- |
| 目的 | **データを共有**する（提供側が、受信側へ読み取り専用で渡す） | **外部システムのデータをその場で参照**する（コピーしない） |
| 方向 | **自分のデータを外へ** | **外のデータを自分の Databricks から** |
| 仕組み | **プロバイダー**が**共有（share）**を作り、**受信者（recipient）**に付与。**提供側の Unity Catalog** | **接続（connection）**と**外部カタログ（foreign catalog）**を作り、クエリを**ソースへ押し下げ**（JDBC） |
| 書き込み | 受信側は**読み取り専用** | **読み取り専用** |
| 受信側・参照元 | Databricks の受信者（**Databricks-to-Databricks**、トークン不要）／**任意のプラットフォーム**（**オープン共有**、ベアラートークンまたは OIDC フェデレーション。表形式のデータのみ） | MySQL・PostgreSQL・Oracle・SQL Server・Snowflake・BigQuery・Redshift・Teradata など（クエリフェデレーション）、Hive メタストア・Glue など（カタログフェデレーション） |

- **OpenSharing**：2026 年 6 月に **Delta Sharing の後継**として発表された名称。Databricks のドキュメントは現在 **OpenSharing** と書く（既存のクライアントと統合は互換）。
- **共有（share）**はテーブル・テーブルのパーティション、Unity Catalog の受信者にはビュー・ボリューム・モデル・ノートブックなども含められる。**提供側の更新は受信側にほぼリアルタイムで反映**される。
- **Lakehouse Federation と Lakeflow Connect の両方に対応するソース**で、**高ボリュームと低遅延が重要**なら、**Lakeflow Connect が推奨**される（取り込んで使う）。

> **引っかけ**：外部のパートナーに**自社のデータを渡す**→ **OpenSharing**（共有）。**外部の DB のデータを移さずクエリする**→ **Lakehouse Federation**。向きが逆。

出典：<https://docs.databricks.com/aws/en/delta-sharing/> ・ <https://docs.databricks.com/aws/en/query-federation/> ・ <https://www.databricks.com/blog/delta-sharing-opensharing-what-changed-whats-next>

---

## 12. 判断の型（まとめ）

| 状況 | まず疑う答え |
| --- | --- |
| Databricks にライフサイクルと最適化を任せたい | **管理テーブル** |
| 既存のストレージ上のデータを登録／外部ツールが直接ファイルを読む | **外部テーブル**（外部ロケーション＋`LOCATION`） |
| 外部テーブルを DROP したらデータは？ | **メタデータのみ削除**（ファイルは残る） |
| 管理テーブルを誤って DROP した | **7 日以内なら `UNDROP TABLE`** |
| 外部 → 管理へ変換 | `ALTER TABLE ... SET MANAGED`（Delta・Runtime 17.3 LTS 以上） |
| 変換を取り消す | `ALTER TABLE ... UNSET MANAGED`（**14 日以内**） |
| テーブルを読めない | `SELECT` ＋ **`USE SCHEMA` ＋ `USE CATALOG`** が揃っているか |
| カタログ全体を読み取り専用で監査者へ | カタログに **`SELECT`**（＋ `USE CATALOG`、継承） |
| 付与を取り消す | `REVOKE`（付与が無くてもエラーにならない） |
| 特定グループにだけ列の実値を見せる | **列マスク**（`is_account_group_member`） |
| ユーザーの属する地域の行だけ見せる | **行フィルター** |
| 多数のテーブルの PII 列を、タグで一括して隠す | **ABAC ポリシー**（ガバナンスタグ） |
| 自社のデータを他組織へ読み取り専用で共有 | **OpenSharing**（旧 Delta Sharing） |
| 外部 DB を移さずクエリ | **Lakehouse Federation** |
| 非構造化ファイル（画像・PDF）の管理 | **ボリューム**（`READ VOLUME`／`WRITE VOLUME`） |
| Unity Catalog で `DENY` 文 | **サポート外**（Hive メタストア用。UC は ABAC の DENY ポリシー〔Beta〕） |
