---
title: SQL文（SELECT・INSERT・UPDATE・DELETE・結合・集計・サブクエリ・WITH・ウィンドウ関数・MERGE）
order: 8
field: SQL文（SELECT・INSERT・UPDATE・DELETE）
desc: SELECTの句と評価順・NULLの扱い・LIKEと正規表現・結合（INNER/OUTER/CROSS）・集計とGROUP BY/HAVING・サブクエリ・集合演算・WITH（再帰）・ウィンドウ関数・INSERT/UPDATE/DELETE/RETURNING/ON CONFLICT/MERGE・TRUNCATE
---

# SQL文（SELECT・INSERT・UPDATE・DELETE・結合・集計・サブクエリ・WITH・ウィンドウ関数・MERGE）

試験範囲 **S3.1「SQL コマンド」のうち、問い合わせとデータ操作（SELECT・INSERT・UPDATE・DELETE）**。S3.1 全体は重要度 13（26%）で、この教材では知識項目の数で **本章 6%・09 章 14%・10 章 6%** に割り振っている（公式の配分ではない）。**書いた SQL の結果を問う**出題が多いので、全例を実機で実行した。

| 試験範囲の項目（番号と用語だけ） | この章の節 |
| --- | --- |
| SELECT の基本・DISTINCT・ORDER BY・LIMIT・NULL | 1・2 |
| 結合（JOIN） | 3 |
| 集計・GROUP BY・HAVING | 4 |
| サブクエリ・集合演算 | 5 |
| WITH 問い合わせ・ウィンドウ関数 | 6 |
| INSERT・UPDATE・DELETE・RETURNING・ON CONFLICT・MERGE | 7 |
| TRUNCATE | 8 |

実機は PostgreSQL 19.0。以下のデータで実行した（日本語の名前は **コード順（`C.UTF-8` の照合）** で並ぶので、`ORDER BY name` の結果は五十音順にならない。`ORDER BY emp_id` を使う）。

```
CREATE TABLE dept (dept_id int PRIMARY KEY, dname text NOT NULL);
CREATE TABLE emp (emp_id int PRIMARY KEY, name text NOT NULL, dept_id int REFERENCES dept, salary int, hired date, boss_id int);
INSERT INTO dept VALUES (10,'営業'),(20,'開発'),(30,'総務');
INSERT INTO emp VALUES (1,'佐藤',10,300,'2020-04-01',NULL),(2,'鈴木',10,250,'2021-04-01',1),(3,'高橋',20,400,'2019-04-01',1),(4,'田中',20,350,'2022-04-01',3),(5,'伊藤',NULL,200,'2023-04-01',3),(6,'渡辺',20,NULL,'2023-10-01',3);
SELECT * FROM emp ORDER BY emp_id;
 emp_id | name | dept_id | salary |   hired    | boss_id
--------+------+---------+--------+------------+---------
      1 | 佐藤 |      10 |    300 | 2020-04-01 |
      2 | 鈴木 |      10 |    250 | 2021-04-01 |       1
      3 | 高橋 |      20 |    400 | 2019-04-01 |       1
      4 | 田中 |      20 |    350 | 2022-04-01 |       3
      5 | 伊藤 |         |    200 | 2023-04-01 |       3
      6 | 渡辺 |      20 |        | 2023-10-01 |       3
```

---

## 1. SELECT の基本

**句の書く順と評価される順**：

| 書く順 | 評価される順 | 内容 |
| --- | --- | --- |
| `SELECT` | 5 | 取り出す列・式 |
| `FROM` | **1** | 表・結合 |
| `WHERE` | **2** | **行**の絞り込み（集計関数は使えない） |
| `GROUP BY` | 3 | グループ化 |
| `HAVING` | **4** | **グループ**の絞り込み（集計関数が使える） |
| `ORDER BY` | 6 | 並べ替え |
| `LIMIT`／`OFFSET`／`FETCH FIRST` | 7 | 件数の制限 |

- `WHERE` は SELECT の別名を**使えない**が、`ORDER BY` と `GROUP BY` は **別名や出力列の番号（`ORDER BY 2`）** が使える。

```
SELECT name, salary FROM emp WHERE salary >= 300 ORDER BY salary DESC;
 name | salary
------+--------
 高橋 |    400
 田中 |    350
 佐藤 |    300
SELECT name AS "氏名", salary AS 給与 FROM emp WHERE emp_id = 1;
 氏名 | 給与
------+------
 佐藤 |  300
```

### ORDER BY・NULL の並び・LIMIT

```
SELECT name, salary FROM emp ORDER BY salary;               -- 昇順（既定 ASC）。NULL は最後
 伊藤 | 200 / 鈴木 | 250 / 佐藤 | 300 / 田中 | 350 / 高橋 | 400 / 渡辺 | (NULL)
SELECT name, salary FROM emp ORDER BY salary NULLS FIRST;   -- NULL を先頭に
 渡辺 | (NULL) / 伊藤 | 200 / ...
SELECT name, salary FROM emp ORDER BY salary DESC NULLS LAST LIMIT 2 OFFSET 1;
 田中 | 350
 佐藤 | 300
SELECT name FROM emp ORDER BY emp_id FETCH FIRST 2 ROWS ONLY;      -- 標準 SQL の書き方
 佐藤 / 鈴木
SELECT name, salary FROM emp ORDER BY dept_id, salary LIMIT 0;     -- 0 件
SELECT salary FROM emp ORDER BY 1 LIMIT ALL;                       -- 制限なし
```

- **既定では、昇順（`ASC`）で NULL は最後、降順（`DESC`）で NULL は最初**（NULL は «一番大きい値» として扱われる）。`NULLS FIRST`／`NULLS LAST` で変える。
- **`OFFSET n`** は先頭 n 行を飛ばす。**`ORDER BY` なしの `LIMIT` は、返る行が不定**。

### DISTINCT・DISTINCT ON

```
SELECT DISTINCT dept_id FROM emp ORDER BY 1;
      10
      20
  (NULL)                                 ← NULL も1つの値として扱う
SELECT DISTINCT ON (dept_id) dept_id, name, salary FROM emp ORDER BY dept_id, salary DESC;
      10 | 佐藤 |    300
      20 | 渡辺 | (NULL)                 ← DESC では NULL が先頭に来るので、渡辺が «最大» になる
  (NULL) | 伊藤 |    200
```

- **`DISTINCT ON (列)`** は **PostgreSQL 独自**：**列の値ごとに、`ORDER BY` で先頭になる1行**だけを返す。**NULL が先頭に来る降順の落とし穴**に注意。

---

## 2. NULL・比較・パターンマッチ

**NULL＝値が «不明»**。**NULL との比較は、結果が «不明（NULL）» になり、`WHERE` では偽として扱われる**。

```
SELECT name FROM emp WHERE salary = NULL;           -- 0 行（= では NULL を拾えない）
SELECT name FROM emp WHERE salary IS NULL;          -- 渡辺
SELECT name FROM emp WHERE salary IS DISTINCT FROM 300 ORDER BY 1;   -- NULL も含めて «300 でない»
 伊藤 / 渡辺 / 田中 / 鈴木 / 高橋
SELECT NULL = NULL, NULL IS NULL, NULL AND false, NULL OR true, NOT NULL::boolean;
 (NULL) | t | f | t | (NULL)
```

| 式 | 結果 |
| --- | --- |
| `NULL = NULL` | **NULL**（真ではない） |
| `NULL IS NULL` | **true** |
| `NULL AND false` | **false** |
| `NULL AND true` | NULL |
| `NULL OR true` | **true** |
| `NULL OR false` | NULL |
| `NOT NULL` | NULL |

**3値論理**：`WHERE` に残るのは、**条件が `true` のとき**だけ。

**`NOT IN` と NULL**（定番の引っかけ）：

```
SELECT 1 WHERE 3 NOT IN (1,2,NULL);     -- 0 行！
```

- **`x NOT IN (1, 2, NULL)`** は、**`x <> 1 AND x <> 2 AND x <> NULL`** と同じで、最後が NULL になるため **結果が NULL（行が返らない）**。**副問い合わせの結果に NULL が混じる `NOT IN` は罠**。**`NOT EXISTS`** を使うと安全。

**集計と NULL**：

```
SELECT count(*), count(dept_id), count(DISTINCT dept_id) FROM emp;
 6 | 5 | 2
```

- **`count(*)` は NULL の行も数える**。**`count(列)` は NULL を除く**。`sum`・`avg`・`min`・`max` も NULL を無視する。**行がすべて NULL なら `sum` は NULL**（`0` ではない）。

**NULL を扱う関数**：

```
SELECT name,
       CASE WHEN salary >= 350 THEN 'high' WHEN salary >= 250 THEN 'mid' ELSE 'low' END AS lvl,
       COALESCE(salary, 0) AS s0,
       NULLIF(dept_id, 20) AS n20
FROM emp ORDER BY emp_id;
 name | lvl  | s0  | n20
------+------+-----+-----
 佐藤 | mid  | 300 |  10
 鈴木 | mid  | 250 |  10
 高橋 | high | 400 |
 田中 | high | 350 |
 伊藤 | low  | 200 |
 渡辺 | low  |   0 |            ← 渡辺の給与は NULL だが ELSE に落ちる（NULL >= 350 は真でない）
```

| 関数 | 内容 |
| --- | --- |
| **`COALESCE(a, b, …)`** | **最初に NULL でない値** |
| **`NULLIF(a, b)`** | **`a = b` なら NULL**、そうでなければ a |
| `CASE WHEN … THEN … ELSE … END` | 条件分岐（ELSE を省くと NULL） |

### 文字列の結合と NULL

```
SELECT 'a' || 'b' || 1, concat('a', NULL, 'b'), 'a' || NULL;
 ab1 | ab | (NULL)
```

- **`||` は NULL が混じると結果が NULL**。**`concat()` は NULL を無視**する。

### 比較演算子・パターン

```
SELECT name FROM emp WHERE salary BETWEEN 250 AND 350 ORDER BY 1;   -- 両端を含む
 佐藤 / 田中 / 鈴木
SELECT name FROM emp WHERE dept_id IN (10,30) ORDER BY 1;
 佐藤 / 鈴木
SELECT name FROM emp WHERE name LIKE '_藤' OR name LIKE '%田%' ORDER BY 1;
 伊藤 / 佐藤 / 田中
SELECT 'ABC' LIKE 'abc', 'ABC' ILIKE 'abc', 'abc' ~ '^a.c$', 'a%c' LIKE 'a\%c', 'abc' SIMILAR TO 'a(b|x)c';
 f | t | t | t | t
```

| 演算子 | 意味 |
| --- | --- |
| `LIKE` | **`%`＝0文字以上、`_`＝ちょうど1文字**。**大文字小文字を区別する**。エスケープは `\`（既定） |
| **`ILIKE`** | **大文字小文字を区別しない** LIKE（**PostgreSQL 独自**） |
| **`~`／`~*`／`!~`／`!~*`** | **POSIX 正規表現**（`*` は大文字小文字無視、`!` は否定） |
| `SIMILAR TO` | SQL 標準の正規表現 |
| **`BETWEEN a AND b`** | **a 以上 b 以下**（両端を含む） |

- **`LIKE` は文字列全体に一致させる**（`'%…%'` で部分一致）。**正規表現 `~` は部分一致**（`^` `$` で固定）。

### 算術と型変換

```
SELECT 7/2, 7.0/2, 7%2, 2^3, -7/2, mod(-7,2);
 3 | 3.5000000000000000 | 1 | 8 | -3 | -1
SELECT '2' + 3;                                  -- 5（'2' は型の決まっていないリテラルなので数値に解釈される）
SELECT '2'::int + 3, CAST('2.5' AS numeric) * 2, 5::text || 'x';
 5 | 5.0 | 5x
```

- **整数どうしの割り算は整数**（切り捨て。**0 方向に丸める**：`-7/2` は `-3`、`mod(-7,2)` は `-1`）。
- **`DIV` 演算子は PostgreSQL にない**（`5 DIV 2` は構文エラー）。**`::型`** と **`CAST(値 AS 型)`** で型変換。

---

## 3. 結合（JOIN）

```
SELECT e.name, d.dname FROM emp e JOIN dept d ON d.dept_id = e.dept_id ORDER BY e.emp_id;      -- 内部結合：5 行（伊藤は dept_id が NULL なので出ない）
SELECT e.name, d.dname FROM emp e LEFT JOIN dept d ON d.dept_id = e.dept_id ORDER BY e.emp_id; -- 6 行
 伊藤 | (NULL)
SELECT d.dname, e.name FROM emp e RIGHT JOIN dept d ON d.dept_id = e.dept_id ORDER BY d.dept_id, e.emp_id;   -- 6 行
 総務 | (NULL)
SELECT d.dname, e.name FROM emp e FULL JOIN dept d ON d.dept_id = e.dept_id ORDER BY d.dept_id NULLS LAST, e.emp_id;   -- 7 行
 総務 | (NULL)
      | 伊藤
```

| 結合 | 内容 | 行数（上の例） |
| --- | --- | --- |
| **`INNER JOIN`**（`JOIN`） | **両方に一致する行だけ** | 5 |
| **`LEFT [OUTER] JOIN`** | **左の表のすべての行**＋一致する右（無ければ NULL） | 6 |
| **`RIGHT [OUTER] JOIN`** | **右の表のすべての行**＋一致する左 | 6 |
| **`FULL [OUTER] JOIN`** | **両方のすべての行**（一致しない側は NULL） | 7 |
| **`CROSS JOIN`** | **直積**（すべての組み合わせ。`ON` なし） | 6 × 3 = 18 |

**別の書き方**：

```
SELECT e.name, d.dname FROM emp e CROSS JOIN dept d WHERE e.emp_id = 1 ORDER BY 2;
 佐藤 | 営業 / 佐藤 | 総務 / 佐藤 | 開発                       -- 3 行（部署の数）
SELECT name FROM emp NATURAL JOIN dept ORDER BY 1;               -- 同名の列（dept_id）で自動結合：5 行
SELECT name, dname FROM emp JOIN dept USING (dept_id) ORDER BY emp_id;   -- 同名の列を USING で指定
SELECT e.name, b.name AS boss FROM emp e LEFT JOIN emp b ON b.emp_id = e.boss_id ORDER BY e.emp_id;   -- 自己結合
 佐藤 | (NULL)
 鈴木 | 佐藤
 高橋 | 佐藤
 田中 | 高橋
 伊藤 | 高橋
 渡辺 | 高橋
```

- **`ON`** は結合条件、**`USING (列)`** は **両側に同名の列があるときの短縮**（結果にその列が1つだけ出る）、**`NATURAL JOIN`** は **同名の列すべて**で自動的に結合（**列が追加されると意味が変わる危険がある**）。
- **`FROM a, b WHERE a.x = b.x`** という古い書き方でも内部結合になる。
- **外部結合で、`WHERE` に右側の列の条件を書くと、実質内部結合になる**（NULL の行が落ちる）。右側の条件は **`ON` に書く**。
- **`LEFT JOIN` で `WHERE 右.キー IS NULL`** とすると、**«右に対応する行がない左の行»**（アンチジョイン）が取れる。
- **`LATERAL`**：**前に出てきた表の列をサブクエリから参照**できる（部署ごとの最高給与者）：

```
SELECT d.dname, x.name FROM dept d, LATERAL (SELECT name FROM emp e WHERE e.dept_id = d.dept_id ORDER BY salary DESC NULLS LAST LIMIT 1) x ORDER BY 1;
 営業 | 佐藤
 開発 | 高橋
```

---

## 4. 集計・GROUP BY・HAVING

```
SELECT dept_id, count(*), count(salary), sum(salary), avg(salary), min(salary), max(salary) FROM emp GROUP BY dept_id ORDER BY 1;
 dept_id | count | count | sum |         avg          | min | max
---------+-------+-------+-----+----------------------+-----+-----
      10 |     2 |     2 | 550 | 275.0000000000000000 | 250 | 300
      20 |     3 |     2 | 750 | 375.0000000000000000 | 350 | 400
  (NULL) |     1 |     1 | 200 | 200.0000000000000000 | 200 | 200
```

- **`GROUP BY` では NULL は1つのグループ**になる（`dept_id` が NULL の行）。
- **渡辺（部署 20）の給与は NULL**。部署 20 の `count(*)` は 3、`count(salary)` は 2、**`avg` は NULL を除いた 2 行の平均**（375）。

```
SELECT dept_id, count(*) FROM emp GROUP BY dept_id HAVING count(*) >= 2 ORDER BY 1;     -- グループの条件は HAVING
 10 | 2
 20 | 3
SELECT salary FROM emp GROUP BY dept_id;
ERROR:  column "emp.salary" must appear in the GROUP BY clause or be used in an aggregate function
SELECT count(*) AS total FROM emp HAVING count(*) > 100;      -- GROUP BY がなくても HAVING は書ける（全体が1グループ）
(0 rows)
```

- **`SELECT` に書く列は、`GROUP BY` にあるか集計関数の中**でなければエラー（**主キーで `GROUP BY` した場合は、同じ表のほかの列も書ける**）。
- **`WHERE` は集計前の行、`HAVING` は集計後のグループ**。

**集計の便利な書き方**：

```
SELECT dept_id, string_agg(name, ',' ORDER BY emp_id) AS names, array_agg(emp_id ORDER BY emp_id) FROM emp GROUP BY dept_id ORDER BY 1;
      10 | 佐藤,鈴木      | {1,2}
      20 | 高橋,田中,渡辺 | {3,4,6}
  (NULL) | 伊藤           | {5}
SELECT dept_id, count(*) FILTER (WHERE salary > 300) AS hi FROM emp GROUP BY dept_id ORDER BY 1;
      10 | 0
      20 | 2
  (NULL) | 0
SELECT dept_id, sum(salary) FROM emp GROUP BY ROLLUP (dept_id) ORDER BY 1;
      10 |  550
      20 |  750
  (NULL) | 1500        ← 全体の小計（ROLLUP の総計行）
  (NULL) |  200        ← 本物の NULL グループ
```

- **`ROLLUP`／`CUBE`／`GROUPING SETS`**：小計・総計を一度に出す。上の例では、**総計行と NULL グループの両方が `dept_id = NULL`** なので区別がつかない（区別には `GROUPING()` 関数）。
- **`FILTER (WHERE …)`**：集計の対象行を絞る（`count(*) FILTER (WHERE …)`）。

---

## 5. サブクエリ・集合演算

| 種類 | 例 | 返り値 |
| --- | --- | --- |
| **スカラー副問い合わせ** | `(SELECT max(salary) FROM emp)` | **1行1列**（複数行なら実行時エラー：`more than one row returned by a subquery used as an expression`） |
| **`IN`／`NOT IN`／`ANY`／`ALL`** | `salary > ANY (SELECT …)` | 複数行1列 |
| **`EXISTS`／`NOT EXISTS`** | `EXISTS (SELECT 1 FROM … WHERE 外側と関連)` | 真偽（**行があるかどうかだけ**） |
| **FROM 句の副問い合わせ** | `FROM (SELECT …) AS t` | 表（**別名が必要**。〔版〕**別名を省略できるのは 16 以降**。14 では `subquery in FROM must have an alias` のエラー。<https://www.postgresql.org/docs/16/release-16.html>・<https://www.postgresql.org/docs/14/sql-select.html>） |
| 相関副問い合わせ | 外側の列を参照 | 外側の行ごとに評価 |

```
SELECT name, salary FROM emp WHERE salary > (SELECT avg(salary) FROM emp) ORDER BY 1;     -- 平均 300 より大きい
 田中 | 350
 高橋 | 400
SELECT dname FROM dept d WHERE EXISTS (SELECT 1 FROM emp e WHERE e.dept_id = d.dept_id) ORDER BY 1;
 営業 / 開発
SELECT dname FROM dept d WHERE NOT EXISTS (SELECT 1 FROM emp e WHERE e.dept_id = d.dept_id);
 総務
SELECT e.name FROM emp e WHERE e.salary > ANY (SELECT salary FROM emp WHERE dept_id = 10) ORDER BY 1;   -- 営業のだれか1人より多い（250 より多い）
 佐藤 / 田中 / 高橋
SELECT e.name FROM emp e WHERE e.salary > ALL (SELECT salary FROM emp WHERE dept_id = 10) ORDER BY 1;   -- 営業の全員より多い（300 より多い）
 田中 / 高橋
SELECT * FROM emp WHERE emp_id = (SELECT emp_id FROM emp);
ERROR:  more than one row returned by a subquery used as an expression
SELECT name, (SELECT dname FROM dept d WHERE d.dept_id = e.dept_id) FROM emp e ORDER BY emp_id LIMIT 2;     -- SELECT 句の副問い合わせ
 佐藤 | 営業
 鈴木 | 営業
```

- **`> ANY`** は **最小値より大きい**、**`> ALL`** は **最大値より大きい**。**`= ANY` は `IN` と同じ**。
- **`EXISTS` は副問い合わせの結果の中身（`SELECT 1`）を見ない**。

**集合演算**（**列の数と型が合う**問い合わせどうし）：

| 演算 | 内容 | 重複 |
| --- | --- | --- |
| **`UNION`** | **和集合** | **除く** |
| **`UNION ALL`** | 和集合 | **残す**（速い） |
| **`INTERSECT`** | **積集合**（両方にある） | 除く（`ALL` で残す） |
| **`EXCEPT`** | **差集合**（前にあって後にない） | 除く（`ALL` で残す） |

```
SELECT dept_id FROM dept UNION SELECT dept_id FROM emp ORDER BY 1;           -- 10・20・30・NULL の 4 行
SELECT dept_id FROM dept UNION ALL SELECT dept_id FROM emp ORDER BY 1;       -- 9 行（10 が3つ、20 が4つ …）
SELECT dept_id FROM dept INTERSECT SELECT dept_id FROM emp ORDER BY 1;       -- 10・20
SELECT dept_id FROM dept EXCEPT SELECT dept_id FROM emp ORDER BY 1;          -- 30
SELECT dept_id FROM emp EXCEPT ALL SELECT dept_id FROM dept ORDER BY 1;      -- 10・20・20・NULL の 4 行
```

- **集合演算では NULL どうしが «同じ» として扱われる**（`UNION` の結果に NULL は1行だけ）。**`ORDER BY` は最後に1回だけ**書く。

---

## 6. WITH 問い合わせとウィンドウ関数

### WITH（共通テーブル式、CTE）

```
WITH dept_avg AS (SELECT dept_id, avg(salary) AS a FROM emp GROUP BY dept_id)
SELECT e.name, e.salary, round(d.a) AS avg FROM emp e JOIN dept_avg d ON d.dept_id = e.dept_id WHERE e.salary > d.a ORDER BY 1;
 佐藤 | 300 | 275
 高橋 | 400 | 375
```

**再帰（`WITH RECURSIVE`）**：階層や連番に使う。**初期部分 `UNION ALL` 再帰部分**。

```
WITH RECURSIVE t(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM t WHERE n < 5) SELECT n FROM t;
 1 / 2 / 3 / 4 / 5
WITH RECURSIVE sub(emp_id, name, lvl) AS (
  SELECT emp_id, name, 1 FROM emp WHERE boss_id IS NULL
  UNION ALL
  SELECT e.emp_id, e.name, s.lvl+1 FROM emp e JOIN sub s ON e.boss_id = s.emp_id)
SELECT * FROM sub ORDER BY lvl, emp_id;
      1 | 佐藤 | 1
      2 | 鈴木 | 2
      3 | 高橋 | 2
      4 | 田中 | 3
      5 | 伊藤 | 3
      6 | 渡辺 | 3
```

- **WITH の中に `INSERT … RETURNING` を書ける**（データ変更を伴う CTE）：

```
WITH ins AS (INSERT INTO item (name, qty) VALUES ('cte1', 1) RETURNING id) SELECT id FROM ins;
 id
----
 16
```

- 〔版〕**12 以降、再帰でなく副作用がなく1回しか参照されない CTE は、外側の問い合わせへ展開される**（12 のリリースノート。`MATERIALIZED`／`NOT MATERIALIZED` で指定できる）。11 以前は CTE が必ず «最適化の壁» だった。

### ウィンドウ関数

**行を集約せず、各行に «窓（パーティション）» の集計結果を付ける**。`関数() OVER ([PARTITION BY …] [ORDER BY …])`。

```
SELECT name, salary,
       rank() OVER (ORDER BY salary DESC NULLS LAST) r,
       row_number() OVER (PARTITION BY dept_id ORDER BY salary DESC NULLS LAST) rn,
       sum(salary) OVER (PARTITION BY dept_id) dsum
FROM emp ORDER BY emp_id;
 name | salary | r | rn | dsum
------+--------+---+----+------
 佐藤 |    300 | 3 |  1 |  550
 鈴木 |    250 | 4 |  2 |  550
 高橋 |    400 | 1 |  1 |  750
 田中 |    350 | 2 |  2 |  750
 伊藤 |    200 | 5 |  1 |  200
 渡辺 |        | 6 |  3 |  750
SELECT name, salary, lag(salary) OVER (ORDER BY emp_id) prev, sum(salary) OVER (ORDER BY emp_id) running FROM emp ORDER BY emp_id;
 佐藤 | 300 |        |  300
 鈴木 | 250 |    300 |  550
 高橋 | 400 |    250 |  950
 田中 | 350 |    400 | 1300
 伊藤 | 200 |    350 | 1500
 渡辺 |     | 200    | 1500          ← NULL は足されない
```

| 関数 | 内容 |
| --- | --- |
| `row_number()` | 窓の中の連番 |
| **`rank()`** | 順位（**同順位があると次の番号が飛ぶ**） |
| `dense_rank()` | 順位（**飛ばない**） |
| `lag(列)`／`lead(列)` | **前の行／次の行の値** |
| `first_value`・`last_value`・`ntile` | 最初・最後の値・N 等分 |
| 集計関数（`sum`・`avg` …）＋ `OVER` | **窓ごとの集計** |

- **`OVER (ORDER BY …)` で集計関数を使うと «累計»**（既定の窓は «先頭から現在行まで»）。

---

## 7. INSERT・UPDATE・DELETE・RETURNING・ON CONFLICT・MERGE

### INSERT

```
CREATE TABLE item (id serial PRIMARY KEY, name text UNIQUE, qty int DEFAULT 0, price numeric(8,2));
INSERT INTO item (name, qty, price) VALUES ('ペン', 10, 100), ('ノート', 5, 250.5);   -- 複数行
INSERT INTO item (name) VALUES ('消しゴム');                  -- 省いた列は DEFAULT（qty は 0、price は NULL）
INSERT INTO item DEFAULT VALUES;                              -- すべて既定値（name は NULL）
INSERT INTO item VALUES (DEFAULT, 'のり', 3, 80) RETURNING id, name;
 5 | のり
CREATE TABLE item_empty (LIKE item INCLUDING ALL);            -- 構造だけコピー
INSERT INTO item_empty (name, qty) SELECT name, qty FROM item WHERE name IS NOT NULL;   -- SELECT の結果を挿入
INSERT 0 4
CREATE TABLE item_copy AS SELECT * FROM item WHERE qty > 0;   -- 結果から表を作る（SELECT 3）
SELECT * INTO newstock FROM stock;                            -- 同様（SELECT INTO。PL/pgSQL では別の意味）
```

- **`INSERT INTO 表 (列…) VALUES (…)` の列を省略すると、定義順にすべての値を書く**必要がある。
- **`RETURNING`**：**挿入・更新・削除した行を返す**（`INSERT … RETURNING id` で採番された値を取る）。**PostgreSQL の拡張**。
- **コマンドタグ**：`INSERT 0 4`（先頭の `0` は古い OID の名残、最後が行数）・`UPDATE 5`・`DELETE 1`・`SELECT 3`。

**一意制約違反と `ON CONFLICT`（UPSERT）**：

```
INSERT INTO item (name, qty) VALUES ('ペン', 99);
ERROR:  duplicate key value violates unique constraint "item_name_key"
DETAIL:  Key (name)=(ペン) already exists.
INSERT INTO item (name, qty) VALUES ('ペン', 99) ON CONFLICT (name) DO NOTHING;
INSERT 0 0                                                    ← 何もしない
INSERT INTO item (name, qty) VALUES ('ペン', 99) ON CONFLICT (name) DO UPDATE SET qty = item.qty + EXCLUDED.qty RETURNING *;
 id | name | qty | price
----+------+-----+--------
  1 | ペン | 109 | 100.00                                   ← 既存の行を更新（EXCLUDED が «挿入しようとした行»）
```

- **`ON CONFLICT (列) DO NOTHING／DO UPDATE SET …`**。**`EXCLUDED`** は挿入しようとした行を指す疑似テーブル。〔版〕**9.5 で追加**（9.5 のリリースノート）。

**採番（`serial`）の注意**：

```
SELECT ... （上の続き）
INSERT INTO item (name) VALUES ('seq1') RETURNING id;     → 14
DELETE FROM item WHERE name = 'seq1';
INSERT INTO item (name) VALUES ('seq2') RETURNING id;     → 15       ← 削除した番号は再利用されない
```

- **失敗した `INSERT`（一意制約違反）・`ON CONFLICT DO NOTHING`・ロールバックした `INSERT` でも番号は消費される**（上の例で `のり` が 5、その後の `seq1` が 14 になった。**採番は欠番が出る**）。
- **`LIKE … INCLUDING ALL` でコピーした表の `DEFAULT nextval(...)` は、元の表と同じシーケンスを共有する**（`item_empty` の最初の行の `id` が 13、`TRUNCATE ... RESTART IDENTITY` をしても `serial` のシーケンスは戻らなかった）。〔識別列（`GENERATED … AS IDENTITY`）なら `RESTART IDENTITY` で戻る：8 節〕

### UPDATE

```
UPDATE item SET qty = qty + 1 WHERE name = 'ノート' RETURNING id, qty;
 2 | 6
UPDATE item SET price = 0;                                    -- WHERE なし＝全行（UPDATE 5）
UPDATE item SET (qty, price) = (7, 7) WHERE id = 2;           -- 複数列をまとめて
UPDATE item i SET qty = c.qty FROM item_copy c WHERE c.id = i.id AND i.id = 1 RETURNING i.id, i.qty;   -- 別の表の値で更新
 1 | 109
```

- **`WHERE` を付け忘れると全行が更新される**。**`UPDATE … FROM`** は PostgreSQL の拡張（標準では副問い合わせで書く）。

### DELETE

```
DELETE FROM item WHERE id = 3 RETURNING *;
 3 | 消しゴム | 0 | 0.00
DELETE FROM item_copy c USING item i WHERE i.id = c.id AND i.qty = 7;      -- 他の表と結合して削除（USING は拡張）
DELETE 1
DELETE FROM item_copy;                                        -- 全件削除（DELETE 2）
```

### MERGE（15 以降）

```
CREATE TABLE stock (id int PRIMARY KEY, qty int);
CREATE TABLE incoming (id int, qty int);
INSERT INTO stock VALUES (1,10),(2,20);
INSERT INTO incoming VALUES (2,5),(3,7),(1,-10);
MERGE INTO stock s USING incoming i ON s.id = i.id
  WHEN MATCHED AND s.qty + i.qty = 0 THEN DELETE
  WHEN MATCHED THEN UPDATE SET qty = s.qty + i.qty
  WHEN NOT MATCHED THEN INSERT VALUES (i.id, i.qty);
MERGE 3
SELECT * FROM stock ORDER BY id;
 2 | 25                       ← 加算
 3 |  7                       ← 追加
                              ← id 1 は合計 0 になるので削除
```

- 〔版〕**`MERGE` は 15 で追加**（14.25 の実機で構文エラー）。**`WHEN NOT MATCHED BY SOURCE` と `RETURNING`（`merge_action()`）は 17 で追加**（17 のリリースノート）。

---

## 8. TRUNCATE と DELETE の違い

```
CREATE TABLE tr (id int GENERATED ALWAYS AS IDENTITY, v text);
INSERT INTO tr (v) SELECT 'x' FROM generate_series(1,3);
BEGIN; TRUNCATE tr; SELECT count(*) FROM tr; ROLLBACK;     → 0 のあと ROLLBACK
SELECT count(*) FROM tr;                                    → 3                  ← TRUNCATE もロールバックできる
TRUNCATE tr;
INSERT INTO tr (v) VALUES ('y') RETURNING id;               → 4                  ← 採番は戻らない
TRUNCATE tr RESTART IDENTITY;
INSERT INTO tr (v) VALUES ('z') RETURNING id;               → 1                  ← RESTART IDENTITY で戻る
TRUNCATE stock;
ERROR:  cannot truncate a table referenced in a foreign key constraint
DETAIL:  Table "trc" references "stock".
HINT:  Truncate table "trc" at the same time, or use TRUNCATE ... CASCADE.
TRUNCATE stock CASCADE;
NOTICE:  truncate cascades to table "trc"
```

| | **DELETE** | **TRUNCATE** |
| --- | --- | --- |
| 条件指定（`WHERE`） | **できる** | **できない**（全行） |
| 速度 | 遅い（1行ずつ。不要行が残り VACUUM が要る） | **速い**（ファイルごと入れ替え。ファイルが縮む） |
| 行レベルの `DELETE` トリガー | **発火する** | **発火しない**（`TRUNCATE` トリガーはある） |
| トランザクション | ロールバックできる | **ロールバックできる**（PostgreSQL の特徴） |
| 採番（シーケンス） | 戻らない | 既定は戻らない。**`RESTART IDENTITY`** で戻る |
| 外部キーで参照されている表 | 行ごとに検査 | **そのままではエラー**（`CASCADE` か同時指定） |
| ロック | `ROW EXCLUSIVE` | **`ACCESS EXCLUSIVE`** |
| MVCC | 他のトランザクションは古い行を見続けられる | **他のトランザクションからは見え方が変わる**（MVCC に安全でない） |

> **引っかけ**：**`TRUNCATE` は DDL 扱いのコマンドだが、PostgreSQL ではトランザクション内で使えてロールバックできる**（ほかの DBMS では暗黙のコミットを伴うものがある）。

---

## 9. 判断の型

| 問われ方 | まず疑う答え |
| --- | --- |
| NULL を探す | **`IS NULL`**（`= NULL` ではない） |
| NULL を別の値に置き換える | **`COALESCE`** |
| `NOT IN` で結果が空になる | **副問い合わせに NULL が含まれる** |
| 行の絞り込みと、グループの絞り込み | **`WHERE`** と **`HAVING`** |
| 左の表の行をすべて残す | **`LEFT JOIN`** |
| 両側の行をすべて残す | **`FULL JOIN`** |
| 重複を除いた和集合／重複を残す | **`UNION`**／**`UNION ALL`** |
| 部分一致（大文字小文字を無視） | **`ILIKE`**（`LIKE` は区別する） |
| 挿入した行の採番値を得る | **`INSERT … RETURNING id`** |
| 重複したら更新（UPSERT） | **`ON CONFLICT … DO UPDATE`**（15 以降は `MERGE` も） |
| 他の表と結合して更新・削除 | **`UPDATE … FROM`**・**`DELETE … USING`** |
| 全件を速く消す | **`TRUNCATE`**（`WHERE` は不可） |
| 行を集約せずに順位や累計を出す | **ウィンドウ関数（`OVER`）** |
| 階層・連番の生成 | **`WITH RECURSIVE`** |

---

## 旧版との違い（PostgreSQL 14 実機）

```
MERGE INTO v2 USING v2 x ON true WHEN MATCHED THEN DO NOTHING;
ERROR:  syntax error at or near "MERGE"                    ← MERGE は 15 で追加
INSERT INTO acct VALUES (1, 1) ON CONFLICT (id) DO UPDATE SET bal = acct.bal + EXCLUDED.bal RETURNING *;
  1 | 106                                                  ← ON CONFLICT … RETURNING は 14 でも動く
SELECT CAST(3.7 AS int), 2.5::int, round(2.5), round(2.5::float8), substr('abcdef', 0, 3);
 4 | 3 | 3 | 2 | ab
```

- 〔版〕**`MERGE` は 14 には無い**（15 のリリースノート）。**`INSERT … ON CONFLICT`（9.5 から）は使える**。
- **`round(2.5)` は `numeric` では 3、`double precision` では 2**（浮動小数点の丸めは偶数寄り。実機 14）。**整数への `CAST` は四捨五入**（`2.5::int` は 3）で、版による違いは確認していない。

---

## 事実と出典

| 事実 | 出典 |
| --- | --- |
| `SELECT` の句と構文（`DISTINCT ON`・`LIMIT`・`OFFSET`・`FETCH FIRST`・`NULLS FIRST/LAST`） | <https://www.postgresql.org/docs/19/sql-select.html> |
| 問い合わせの基本（結合・グループ化・集合演算・`WITH`） | <https://www.postgresql.org/docs/19/queries.html> |
| 比較・論理演算・NULL の3値論理 | <https://www.postgresql.org/docs/19/functions-comparison.html> ・ <https://www.postgresql.org/docs/19/functions-logical.html> |
| `LIKE`・`SIMILAR TO`・POSIX 正規表現 | <https://www.postgresql.org/docs/19/functions-matching.html> |
| 副問い合わせの式（`EXISTS`・`IN`・`ANY`・`ALL`） | <https://www.postgresql.org/docs/19/functions-subquery.html> |
| 集約関数・`FILTER`・`ROLLUP` | <https://www.postgresql.org/docs/19/functions-aggregate.html> ・ <https://www.postgresql.org/docs/19/queries-table-expressions.html#QUERIES-GROUPING-SETS> |
| ウィンドウ関数 | <https://www.postgresql.org/docs/19/functions-window.html> ・ <https://www.postgresql.org/docs/19/tutorial-window.html> |
| `INSERT`（`ON CONFLICT`・`RETURNING`） | <https://www.postgresql.org/docs/19/sql-insert.html> |
| `UPDATE`・`DELETE` | <https://www.postgresql.org/docs/19/sql-update.html> ・ <https://www.postgresql.org/docs/19/sql-delete.html> |
| `MERGE`（15 で追加。17 で `NOT MATCHED BY SOURCE`・`RETURNING`） | <https://www.postgresql.org/docs/19/sql-merge.html> ・ <https://www.postgresql.org/docs/15/release-15.html> ・ <https://www.postgresql.org/docs/17/release-17.html> |
| `TRUNCATE` | <https://www.postgresql.org/docs/19/sql-truncate.html> |
| `CASE`・`COALESCE`・`NULLIF` | <https://www.postgresql.org/docs/19/functions-conditional.html> |
| 実機の出力 | PostgreSQL 19.0（公式 Docker イメージ）。旧版の差は PostgreSQL 14 で実行 |
