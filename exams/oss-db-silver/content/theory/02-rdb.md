---
title: リレーショナルデータベースとSQLの一般知識（関係モデル・DBMSの役割・DDL/DML/DCL・正規化）
order: 2
field: リレーショナルデータベースとSQLの一般知識
desc: 関係モデルの用語（リレーション・タプル・属性・キー）・整合性制約・関係演算とSQLの対応・DBMSの役割とACID・SQLの分類（DDL・DML・DCL・TCL）・ER図・第1〜第3正規形とBCNF・非正規形から正規形への分解
---

# リレーショナルデータベースとSQLの一般知識（関係モデル・DBMSの役割・DDL/DML/DCL・正規化）

試験範囲 **S1.2「リレーショナルデータベースに関する一般知識」**（重要度 4・全体の **8%**）にあたる。公式の FAQ によれば、この項目は **PostgreSQL に限らず «RDBMS の一般知識»** を問い、SQL については **文法や実行結果に立ち入らず、SQL の役割や DML／DDL／DCL の区別**を問う。正規化は **応用情報技術者試験レベル**（各正規形の用語と意味を理解している）とされる。

| 試験範囲の項目 | この章の節 |
| --- | --- |
| リレーショナルデータモデルの基本概念 | 1・2・3 |
| データベース管理システムの役割 | 4 |
| SQL に関する一般知識（SQL の分類 DDL / DML / DCL） | 5 |
| データベースの設計と正規化 | 6・7 |

この章の SQL はすべて PostgreSQL 19 で実行して確かめた（エラーも実際のもの）。

---

## 1. 関係モデルの用語

| 関係モデルの用語 | SQL・実装での呼び方 | 意味 |
| --- | --- | --- |
| **リレーション（関係）** | **表（テーブル）** | 属性の組を並べた集合 |
| **タプル** | **行（レコード）** | リレーションの1件 |
| **属性** | **列（カラム）** | 名前と型（ドメイン）を持つ |
| **ドメイン** | **データ型・制約** | 属性が取りうる値の集合 |
| **次数（degree）** | 列の数 | |
| **基数（cardinality）** | 行の数 | |

- 関係（リレーション）は **行の順序を持たない集合**。表の行は «何番目» ではなく**キーで特定**する。SQL の結果の並びは `ORDER BY` を付けない限り保証されない。
- **«リレーション» は表であって、表と表の関連（リレーションシップ）ではない**。ER 図の «リレーションシップ» は表どうしのつながりで、別の言葉。

### キー

| キー | 意味 | PostgreSQL での指定 |
| --- | --- | --- |
| **スーパーキー** | 行を一意に決められる列の集合（余分な列を含んでもよい） | |
| **候補キー** | 行を一意に決められる**最小**の列の集合（これ以上減らせない） | `UNIQUE` |
| **主キー（PK）** | 候補キーのうち**代表として選んだ1つ**。**NULL を許さず**重複しない。**1表に1つ** | `PRIMARY KEY` |
| **代替キー** | 主キーにならなかった候補キー | `UNIQUE NOT NULL` |
| **外部キー（FK）** | 他の表の（主キーや一意な）列を参照する列。表どうしを結びつける | `REFERENCES` / `FOREIGN KEY` |
| **複合キー** | 複数列からなるキー | `PRIMARY KEY (a, b)` |

- 主キーは **一意＋ NOT NULL**。公式ドキュメントも «値が一意で、かつ NULL でない» と書く。

### 整合性

| 整合性 | 内容 | 違反するとどうなるか |
| --- | --- | --- |
| **実体整合性** | 主キーは重複せず NULL でない | 重複や NULL の INSERT が拒否される |
| **参照整合性** | NULL でない外部キーの値は、参照先に存在する値でなければならない（NULL は許される。ただし列が NOT NULL なら入れられない。複数列の外部キーで一部だけ NULL のときは MATCH の指定による） | 存在しない値の挿入や、参照されている行の削除が拒否される |
| **ドメイン（値）整合性** | 列の値が型や `CHECK` を満たす | `CHECK` 違反・型違反で拒否される |

---

## 2. 実機で確かめる：キーと参照整合性

注文の表を **非正規形**で作ったものと、**第3正規形に分解**したものを両方作る（正規化は 7 節）。

```sql
CREATE TABLE customers (customer_id int PRIMARY KEY, name text NOT NULL, city text NOT NULL);
CREATE TABLE products (product_id int PRIMARY KEY, name text NOT NULL, price int NOT NULL CHECK (price >= 0));
CREATE TABLE orders (order_id int PRIMARY KEY, customer_id int NOT NULL REFERENCES customers);
CREATE TABLE order_items (order_id int REFERENCES orders, product_id int REFERENCES products,
                          qty int NOT NULL, PRIMARY KEY (order_id, product_id));
INSERT INTO customers VALUES (1,'佐藤','東京'),(2,'鈴木','大阪');
INSERT INTO products VALUES (10,'ペン',100),(11,'ノート',200);
INSERT INTO orders VALUES (1,1),(2,2);
INSERT INTO order_items VALUES (1,10,2),(1,11,1),(2,11,3);
```

**参照整合性違反**（存在しない顧客を指す注文／参照されている顧客の削除）：

```sql
INSERT INTO orders VALUES (3, 99);
```

```
ERROR:  insert or update on table "orders" violates foreign key constraint "orders_customer_id_fkey"
DETAIL:  Key (customer_id)=(99) is not present in table "customers".
```

```sql
DELETE FROM customers WHERE customer_id = 1;
```

```
ERROR:  update or delete on table "customers" violates foreign key constraint "orders_customer_id_fkey" on table "orders"
DETAIL:  Key (customer_id)=(1) is still referenced from table "orders".
```

**実体整合性違反**（主キーの重複／NOT NULL 違反）：

```sql
INSERT INTO customers VALUES (1,'重複','京都');
```

```
ERROR:  duplicate key value violates unique constraint "customers_pkey"
DETAIL:  Key (customer_id)=(1) already exists.
```

```sql
INSERT INTO customers VALUES (3, NULL, '京都');
```

```
ERROR:  null value in column "name" of relation "customers" violates not-null constraint
DETAIL:  Failing row contains (3, null, 京都).
```

- 主キーを付けると、**一意制約の名前は `表名_pkey`** になり、同名の**一意インデックスが自動で作られる**（09 章）。
- 外部キーの制約名は **`表名_列名_fkey`**。

---

## 3. 関係演算と SQL の対応

| 関係演算 | 内容 | SQL |
| --- | --- | --- |
| **選択（selection）** | **条件に合う行**を取り出す（行の絞り込み） | `WHERE` |
| **射影（projection）** | **指定した列だけ**を取り出す（列の絞り込み） | `SELECT 列名` |
| **結合（join）** | 2つの表を条件で結び、行を組み合わせる | `JOIN ... ON` |
| **和（union）** | 2つの表の行をあわせる（重複は除く） | `UNION` |
| **差（difference）** | 一方にあって他方にない行 | `EXCEPT` |
| **積（直積）** | 2つの表の全組み合わせ | `CROSS JOIN` |
| **共通（intersection）** | 両方にある行 | `INTERSECT` |

```sql
SELECT name FROM customers;                     -- 射影
SELECT * FROM products WHERE price >= 200;      -- 選択
```

```
 name
------
 佐藤
 鈴木
(2 rows)

 product_id |  name  | price
------------+--------+-------
         11 | ノート |   200
(1 row)
```

```sql
SELECT o.order_id, c.name, p.name AS product, i.qty              -- 結合
  FROM orders o JOIN customers c USING (customer_id)
  JOIN order_items i USING (order_id) JOIN products p USING (product_id) ORDER BY 1,3;
```

```
 order_id | name | product | qty
----------+------+---------+-----
        1 | 佐藤 | ノート  |   1
        1 | 佐藤 | ペン    |   2
        2 | 鈴木 | ノート  |   3
(3 rows)
```

> **引っかけ**：**選択は行、射影は列**。日本語の «選択» は «SELECT» 文の `SELECT` 句（= 射影）と取り違えやすい。

---

## 4. DBMS の役割と ACID

**データベース管理システム（DBMS）が受け持つこと**：

| 役割 | 内容 | PostgreSQL の仕組み |
| --- | --- | --- |
| データの定義と操作 | SQL で表を定義し、問い合わせ・更新する | SQL |
| **同時実行制御** | 複数の利用者が同時にアクセスしても矛盾を起こさない | **MVCC**・ロック（11 章） |
| **障害回復** | 異常終了しても、確定した更新を失わない | **WAL**（05 章） |
| **整合性の維持** | 制約（キー・外部キー・CHECK）を守らせる | 制約・トリガー（09 章） |
| **機密保護** | 権限のある人だけが見られる・変えられる | ロールと GRANT／REVOKE（06 章） |
| **データ独立性** | アプリが物理的な格納方法に依存しない | SQL・ビュー（09 章） |

**ACID（トランザクションの4つの性質）**：

| 性質 | 意味 | PostgreSQL では |
| --- | --- | --- |
| **A**tomicity（原子性） | 全部実行されるか、全部実行されないか | `COMMIT`／`ROLLBACK` |
| **C**onsistency（一貫性） | 実行の前後で、制約を満たした状態が保たれる | 制約チェック |
| **I**solation（独立性・分離性） | 同時に走る他のトランザクションの影響を受けない | 分離レベル（11 章） |
| **D**urability（永続性） | 確定したら、障害があっても失われない | WAL の先行書き込み |

公式のチュートリアルは、**原子性**を «銀行の口座間の振替が、片方だけ反映されては困る» という例で、**永続性**を «確定を通知された後にクラッシュしても失われない» という例で説明している。

---

## 5. SQL の分類

SQL 文は目的で分類される。試験は **DDL・DML・DCL** の3つ（加えて、トランザクション制御の **TCL** を分けて数えることもある）。

| 分類 | 正式名 | 目的 | 代表的な文 |
| --- | --- | --- | --- |
| **DDL** | Data Definition Language | **データの構造（オブジェクト）を定義・変更・削除** | `CREATE` `ALTER` `DROP`（`TRUNCATE` も通常ここに入れる） |
| **DML** | Data Manipulation Language | **データそのものを問い合わせ・追加・更新・削除** | `SELECT` `INSERT` `UPDATE` `DELETE`（`MERGE`・`COPY` も） |
| **DCL** | Data Control Language | **権限の付与・剥奪** | `GRANT` `REVOKE` |
| **TCL** | Transaction Control Language | **トランザクションの制御** | `BEGIN` `COMMIT` `ROLLBACK` `SAVEPOINT` |

実機で、各分類の文を実行したときのコマンドタグ（実行結果の1行）：

```
CREATE TABLE ddl_demo (id int);          → CREATE TABLE
ALTER TABLE ddl_demo ADD COLUMN note text; → ALTER TABLE
INSERT INTO ddl_demo VALUES (1, 'a');    → INSERT 0 1
UPDATE ddl_demo SET note = 'b';          → UPDATE 1
DELETE FROM ddl_demo;                    → DELETE 1
GRANT SELECT ON ddl_demo TO reader;      → GRANT
REVOKE SELECT ON ddl_demo FROM reader;   → REVOKE
BEGIN; ROLLBACK;                         → BEGIN / ROLLBACK
TRUNCATE ddl_demo;                       → TRUNCATE TABLE
```

- **`SELECT` は DML に含める**のが試験の整理（データを «操作» する側）。データを変更しない問い合わせを DQL と別に呼ぶ流儀もある。
- **`TRUNCATE`** は行を消すが、**DDL に分類**されることが多い（実体は表を空にする構造操作）。ただし PostgreSQL では **トランザクション内で実行でき、ロールバックできる**（08 章）。
- **`COPY`** は SQL コマンド（サーバー側）で、行を出し入れする点で DML 寄り（05 章）。
- 〔補足：DDL／DML／DCL／TCL という呼び名は SQL 標準の公式な章立てではなく、一般に使われる分類名。PostgreSQL のドキュメントは SQL コマンドを «Data Definition»（第5章）・«Data Manipulation»（第6章）などの章立てで説明するが、コマンドを DDL／DML／DCL に仕分けた一覧は無い〕

> **引っかけ**：`GRANT`・`REVOKE` は **DCL**。`CREATE USER`／`CREATE ROLE` は **DDL**（ロールというオブジェクトを作る）であって DCL ではない。権限の付与剥奪だけが DCL。

---

## 6. ER 図とデータベース設計

- **ER 図（実体関連図）**：**エンティティ（実体）**・**属性**・**リレーションシップ（関連）** で設計を表す。エンティティが表に、属性が列に、関連が外部キー（多対多なら**中間表**）に対応する。
- 多対多（注文と商品）は、そのまま表にできず、**注文明細のような中間表**を挟む。上の `order_items` が中間表で、主キーは `(order_id, product_id)` の複合キー。
- 設計の流れ：**概念設計**（ER 図）→ **論理設計**（表・キー・正規化）→ **物理設計**（型・インデックス・表領域）。
- **正規化**は論理設計の中心で、**データの重複と更新時の矛盾（更新異常）を減らす**ために表を分ける。

---

## 7. 正規化

**関数従属**：列 A の値が決まると列 B の値が1つに決まるとき、«B は A に関数従属する»（A → B）。正規形はこの関係をもとに定義する。

| 正規形 | 条件 | 取り除くもの |
| --- | --- | --- |
| **第1正規形（1NF）** | **1つのセルに1つの値**（繰り返しや**複数値の列が無い**） | 繰り返し項目・リスト |
| **第2正規形（2NF）** | 1NF で、**非キー列が、候補キーの一部だけで決まる（部分関数従属）ことが無い** | 複合の候補キーの一部に従属する列 |
| **第3正規形（3NF）** | 2NF で、**非キー列が、別の非キー列を介して候補キーに従属する（推移的関数従属）ことが無い** | 非キー列 → 非キー列 |
| **ボイス・コッド正規形（BCNF）** | **自明でない関数従属の決定項が、すべて候補キー（厳密には超キー）** | 候補キーでない決定項 |

覚え方：**1NF は «繰り返しをなくす»、2NF は «複合キーの一部に従属する列を切り出す»、3NF は «非キー列に従属する列を切り出す»**。

### 例：注文表を分解する

非正規形の表（1つの `items` 列に複数の商品が入り、顧客の市区が注文ごとに繰り返される）：

```sql
CREATE TABLE orders_unf (order_id int, customer text, customer_city text, items text);
INSERT INTO orders_unf VALUES (1, '佐藤', '東京', 'ペン,ノート'), (2, '鈴木', '大阪', 'ノート');
SELECT * FROM orders_unf;
```

```
 order_id | customer | customer_city |    items
----------+----------+---------------+-------------
        1 | 佐藤     | 東京          | ペン,ノート
        2 | 鈴木     | 大阪          | ノート
(2 rows)
```

| 手順 | 問題 | 分解 |
| --- | --- | --- |
| 1NF にする | `items` に «ペン,ノート» と**複数の値**が入っている | 注文と商品の組ごとに**1行**にする（`order_items`） |
| 2NF にする | 主キーが `(order_id, product_id)` のとき、**商品名・単価は `product_id` だけで決まる**（部分関数従属） | 商品を `products` に切り出す |
| 3NF にする | `order_id → customer_id → 顧客名・市区` のように、**顧客の属性は顧客 ID（非キー列）で決まる**（推移的関数従属） | 顧客を `customers` に切り出す |

分解後の 4 表（2 節）では、**顧客の市区を変えるときに1行だけ直せばよく**、更新漏れによる矛盾が起きない。

- **更新異常**：同じ事実が複数行にあると、1か所だけ直して矛盾する。**挿入異常**：注文が無いと顧客を登録できない。**削除異常**：最後の注文を消すと顧客情報も消える。
- 正規化しすぎると結合が増えて遅くなることがあり、**性能のために意図的に正規化を崩す（非正規化）**ことがある。ただし試験は «正規形の定義» を問う。

> **引っかけ**：**候補キーがすべて1列だけの表は、部分関数従属が起こりえない**ので、1NF を満たせば自動的に 2NF。2NF を考える意味があるのは**複合の候補キーがある**とき。主キーが1列でも、主キーにならなかった候補キーが複合なら、その一部に従属する非キー列が起こりうる（主キーだけを見て 2NF と決めない）。

---

## 8. 判断の型（まとめ）

| 問われ方 | まず疑う答え |
| --- | --- |
| 行を絞る／列を絞る | 行＝**選択（WHERE）**、列＝**射影（SELECT 列）** |
| 主キーの条件 | **一意・NOT NULL**。**1表に1つ**（候補キーは複数あってよい） |
| 外部キーの役割 | **参照整合性**を守る。存在しない値を入れられない |
| GRANT／REVOKE | **DCL** |
| CREATE／ALTER／DROP | **DDL** |
| INSERT／UPDATE／DELETE／SELECT | **DML** |
| 部分関数従属を取り除く | **第2正規形** |
| 推移的関数従属を取り除く | **第3正規形** |
| 1つのセルに複数の値 | **第1正規形に反する** |
| 多対多の関連 | **中間表**（外部キー2つ）で表す |
| ACID の D | 永続性（確定後は失われない。WAL） |

---

## 事実と出典

| 事実 | 出典 |
| --- | --- |
| 関係モデルの用語・リレーションとテーブルの対応 | <https://www.postgresql.org/docs/19/tutorial-concepts.html> |
| 主キー＝一意かつ NOT NULL・複合主キー・外部キーと参照整合性・CHECK 制約 | <https://www.postgresql.org/docs/19/ddl-constraints.html> |
| 原子性・永続性（チュートリアルの説明） | <https://www.postgresql.org/docs/19/tutorial-transactions.html> |
| SQL コマンドの一覧（CREATE・ALTER・DROP・GRANT・REVOKE・INSERT など） | <https://www.postgresql.org/docs/19/sql-commands.html> |
| 参照整合性違反・主キー重複・NOT NULL 違反のエラー、コマンドタグ | PostgreSQL 19.0 で実行（本章の出力） |
| 複数列の外部キーで一部だけ NULL の行は、既定（MATCH SIMPLE）では入り、MATCH FULL では `MATCH FULL does not allow mixing of null and nonnull key values.` で拒否される | PostgreSQL 14.25 で実行。<https://www.postgresql.org/docs/14/sql-createtable.html> |
| 試験の方針（FAQ）：S1.2 は RDBMS 一般、SQL は役割と DML／DDL／DCL の区別、正規化は応用情報技術者レベル | <https://oss-db.jp/faq>（公式。言い換えて記載） |
| 〔補足〕正規形（1NF〜BCNF）の定義・ACID・ER 図・関係演算 | データベース理論の一般知識。PostgreSQL のドキュメントには載らない。実機の SQL では例示だけ確認 |
