# 再解答検証レポート（手順4-b）

- 対象: Microsoft Azure Administrator AZ-104
- 対象 125 問 / 再解答済 125 問
- **一致 125 問（100.0%）／不一致 0 問**
- 内訳: 四肢択一 125/125／四肢択二 0/0

不一致なし。作成した問題と再解答が全問で一致した。


## 穴埋め

- 対象 125 問 / 再解答済 125 問
- **一致 151/155 か所（97.4%）／未解決の不一致 0 か所／裁定済み 4 か所**

未解決の不一致なし。

### 裁定済み（再解答の側が誤っていた空欄）

| ID | 分野 | 箇所 | 原稿の答え | 再解答 | 裁定の理由 |
| --- | --- | --- | --- | --- | --- |
| Z-IAM-025 | IDとガバナンスの管理 | 空欄2 | 4 | 8 | Microsoft Learn（https://learn.microsoft.com/en-us/azure/azure-resource-manager/management/move-resource-group-and-subscription）に「The lock can last up to four hours.」「Move operations are allowed four hours to complete.」とあり、移動中に移動元・移動先がロックされるのは最大4時間。再解答の8は根拠が無い。 |
| Z-STG-008 | ストレージの実装と管理 | 空欄2 | 400 | 200 | Microsoft Learn（https://learn.microsoft.com/en-us/azure/storage/common/storage-network-security）に「You can add up to 400 virtual network rules per storage account.」とあり、上限は400個。サブスクリプションと上限の一覧（https://learn.microsoft.com/en-us/azure/azure-resource-manager/management/azure-subscription-service-limits）にも「Maximum number of virtual network rules per storage account: 400」とある。再解答の200は以前の上限の記憶違い。 |
| Z-STG-022 | ストレージの実装と管理 | 空欄1 | 24 | 48 | Microsoft Learn（https://learn.microsoft.com/en-us/azure/storage/blobs/lifecycle-management-overview）に「When you add or edit the rules of a lifecycle policy, it can take up to 24 hours for changes to go into effect and for the first execution to start.」とあり、反映と最初の実行まで最大24時間。48時間という記載は無い（48時間はバックアップのクロスリージョン復元の話で別の事実）。 |
| Z-CMP-018 | コンピュートリソースの展開と管理 | 空欄1 | Rolling | Automatic | Microsoft Learn（https://learn.microsoft.com/en-us/azure/virtual-machine-scale-sets/virtual-machine-scale-sets-upgrade-policy）に、Rolling モードでは「the scale set must also have a health probe or use the Application Health Extension」とある。Automatic モードの節にはヘルスプローブの要件が無く、全 VM を同時に落とし得るモードとして説明されている。要るのは Rolling だけ。 |
