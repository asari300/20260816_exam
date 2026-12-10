# 出典 (SOURCES)

Certified Kubernetes Administrator (CKA) の **公式カリキュラム**（CNCF、GitHub の cncf/curriculum）。

- 取得元: https://github.com/cncf/curriculum の `CKA_Curriculum_v1.37.pdf`（3ページ）。
  リポジトリの README に「ドキュメントのメジャー・マイナー版は Kubernetes の版に合う」とあり、v1.37 は Kubernetes v1.37 に対応する。
- **ライセンス: CC BY 4.0**（README の記載「The Curriculum is available under the CC-BY 4.0+ License」）。
  帰属表示: 「Certified Kubernetes Administrator (CKA) Exam Curriculum v1.37, A Cloud Native Computing Foundation (CNCF) Publication, CC BY 4.0
  (https://creativecommons.org/licenses/by/4.0/)。出題分野名・比率・項目名を日本語に言い換えて使用した」。
- 理論書の事実の根拠は kubernetes.io のドキュメント（CC BY 4.0）、helm.sh/docs、etcd.io/docs。いずれも本文は書き写さず、自分の言葉で書いた。
- **守秘**: Linux Foundation の Certification and Confidentiality Agreement は、受験者が試験の内容や関連情報を開示・公表・複製することを禁じる。
  本教材は受験で見た問題を一切使わない。使うのは公開のカリキュラムと公開のドキュメントだけで、問題はすべて原稿のオリジナル。
- 用途: 個人の学習用。

| ファイル | サイズ | 取得日 | 内容 | URL |
| --- | ---: | --- | --- | --- |
| `cka_curriculum_v1.37.pdf` | 169,029 | 2026-12-10 | CKA Exam Curriculum（CNCF）。出題分野・比率・各項目。CC BY 4.0。 | https://raw.githubusercontent.com/cncf/curriculum/master/CKA_Curriculum_v1.37.pdf |

## 注記

- 出題分野と比率は PDF の表記（Storage 10% / Troubleshooting 30% / Workloads and Scheduling 15% /
  Cluster Architecture, Installation and Configuration 25% / Servicing and Networking 20%）。PDF は "Servicing" と綴るが "Services" の誤植と見なした。
- カリキュラム PDF の本文に版数の記載は無く、版の根拠はファイル名と README。PDF のメタデータの作成日は 2024-12 で、
  リポジトリへの追加は 2026-10-15（コミット b3c8508b）。Linux Foundation の販売ページは古い v1.35 の PDF へリンクしたままだが、GitHub の最新を正本とした。
- 試験時間・タスク数・合格点・言語・有効期間・試験環境の版・参照できる資料は
  docs.linuxfoundation.org の Candidate Tips（tips-cka-and-ckad）・FAQ（faq-cka-ckad-cks）・Resources Allowed の記載（取得日 2026-12-10）。
