# 再解答検証レポート（手順4-b）

- 対象: LinuC レベル1 Version 11.0 101・102試験
- 対象 150 問 / 再解答済 150 問
- **一致 149 問（99.3%）／不一致 0 問**
- 内訳: 四肢択一 149/150／四肢択二 0/0

## 裁定済み（1 問）

| ID | 原稿の正答 | 再解答 | 理由 |
| --- | --- | --- | --- |
| S-SEC-005 | [3] | [2] | AlmaLinux 10.3 に openssh-server を dnf で入れただけの状態で `sshd -T` を実行すると `permitrootlogin yes` と出た（`/etc/ssh/sshd_config.d/25-permitrootlogin.conf` が `PermitRootLogin yes` を置く）。再解答の `prohibit-password` は、同じ手順の Debian 13 の `sshd -T`（`permitrootlogin without-password`、現在の名前は `prohibit-password`）の値で、AlmaLinux 10 の値ではない。設問は AlmaLinux 10.3 と明記していて曖昧ではない。 |

不一致なし。作成した問題と再解答が全問で一致した。


## 穴埋め

- 対象 138 問 / 再解答済 138 問
- **一致 170/170 か所（100.0%）／未解決の不一致 0 か所／裁定済み 0 か所**

未解決の不一致なし。
