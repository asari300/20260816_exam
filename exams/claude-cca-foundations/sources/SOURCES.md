# 出典 (SOURCES)

Claude Certified Architect – Foundations（CCAR-F）の **公式試験ガイド**（Anthropic）。

- 取得元: 認定資格のページ
  [Claude Certified Architect – Foundations Certification](https://anthropic.skilljar.com/claude-certified-architect-foundations-certification)
  （Anthropic Partner Academy 側のドメイン anthropic-partners.skilljar.com へ転送される）の
  「Exam guide」リンクが指す PDF。サインインなしで取得できることを確認した（2026-12-10）。
- 試験ガイドの本文は Anthropic の著作物。再配布せず、分野名・タスク名は言い換えて使う。
  ここに載せるのは出典の記録だけで、PDF 自体は取得物として `sources/pdf/` に置く。
- 受験資格の出典: [Who can take a Claude certification exam](https://anthropic-partners.skilljar.com/page/certification-eligibility)
  （2026-12-10 時点で、受験できるのは Claude Partner Network の組織に所属する人。会社のメールアドレスが必要）。
  試験形式の出典: [Certification FAQ](https://anthropic-partners.skilljar.com/page/faq-certifications)
  （60問・120分・英語と日本語で受験できる、など）。この2ページはサインイン不要で読めるが、取得物としては保存していない。
- 過去問は公表されていない。試験ガイドには例題が載っているが、**この教材は例題を写しも言い換えもしない**。
  問題はすべて原稿のオリジナル。
- 理論書の技術的な記述（API のフィールド・CLI のフラグ・設定ファイルの場所・上限値など）は、
  公式ドキュメント（platform.claude.com、code.claude.com、modelcontextprotocol.io）で確認した。
  各章の末尾に「事実 → URL」の一覧がある。ガイドと現行ドキュメントで食い違う点は、章の中で両方を書いてある。
- 用途: 個人の学習用。

| ファイル | サイズ | 取得日 | 内容 | URL |
| --- | ---: | --- | --- | --- |
| `claude_cca_foundations_exam_guide.pdf` | 628,815 | 2026-12-10 | Claude Certified Architect – Foundations Exam Guide（Version 1.0・2026年7月発効・試験コード CCAR-F）。出題分野・比率・タスク項目・シナリオ。認定資格のページから誰でもダウンロードできる。 | https://everpath-course-content.s3-accelerate.amazonaws.com/instructor%2F6nizmqk8tpzpfjvt6qmmav7rh%2Fpublic%2F1783542750%2FClaude+Certified+Architect+%E2%80%93+Foundations+Exam+Guide.pdf |

## 注記

- 出題分野（Domain 1〜5）の比率は試験ガイドの表記（27/18/20/20/15、合計100%）。
- 試験ガイドは「予告なく変更されうる」と明記している。取得日時点の版（Version 1.0）に基づく。
- 受験資格・試験形式は認定資格のページと FAQ（取得日 2026-12-10）の記載。変わりうるので、受験を考える人は最新のページを確認すること。
- Claude の API・Claude Code・MCP は変化が速い。理論書の細部は取得日（2026-12-10）の公式ドキュメントに基づく。
