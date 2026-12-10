# 再解答検証レポート（手順4-b）

- 対象: Databricks Certified Data Engineer Associate DEA
- 対象 125 問 / 再解答済 125 問
- **一致 124 問（99.2%）／不一致 0 問**
- 内訳: 四肢択一 124/125／四肢択二 0/0

## 裁定済み（1 問）

| ID | 原稿の正答 | 再解答 | 理由 |
| --- | --- | --- | --- |
| S-JOB-018 | [3] | [2] | Databricks 公式ドキュメント（https://docs.databricks.com/aws/en/jobs/trigger-table-update）に「When file events are disabled, the limit is 10.」「File events are required for a trigger to monitor more than 10 tables.」とあり、10個を超えて監視するには全テーブルでファイルイベントが要る。再解答の予測最適化はテーブルの更新をどう検出するかと無関係で、選んだ根拠が無い。他の選択肢（Change Data Feed・Photon）も同様に条件ではないので、正答は一意。 |

不一致なし。作成した問題と再解答が全問で一致した。


## 穴埋め

- 対象 125 問 / 再解答済 125 問
- **一致 139/139 か所（100.0%）／未解決の不一致 0 か所／裁定済み 0 か所**

未解決の不一致なし。
