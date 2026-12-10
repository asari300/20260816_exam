# 再解答検証レポート（手順4-b）

- 対象: OSS-DB Exam Silver OSS-DB Silver
- 対象 141 問 / 再解答済 141 問
- **一致 140 問（99.3%）／不一致 0 問**
- 内訳: 四肢択一 140/141／四肢択二 0/0

## 裁定済み（1 問）

| ID | 原稿の正答 | 再解答 | 理由 |
| --- | --- | --- | --- |
| S-CFG-010 | [2] | [3] | PostgreSQL 14.25 の実機で、postgresql.conf の末尾に foo_bar = 1 と work_mem = '9MB' を足して pg_ctl reload すると、ログに unrecognized configuration parameter "foo_bar" と configuration file "…/postgresql.conf" contains errors; no changes were applied が出て、SHOW work_mem は 4MB のまま（pg_file_settings の work_mem は applied = f）。未知の設定名があるとファイル全体が適用されないので、foo_bar だけ無視されて work_mem が適用される、という再解答の 3 は誤り（https://www.postgresql.org/docs/14/view-pg-file-settings.html）。 |

不一致なし。作成した問題と再解答が全問で一致した。


## 穴埋め

- 対象 143 問 / 再解答済 143 問
- **一致 189/189 か所（100.0%）／未解決の不一致 0 か所／裁定済み 0 か所**

未解決の不一致なし。
