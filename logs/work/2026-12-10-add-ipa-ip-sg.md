# add-ipa-ip-sg

- 日付 2026-12-10 / ブランチ feature/add-ipa-ip-sg / 対象 ipa-sg（情報セキュリティマネジメント）・ipa-ip（ITパスポート）
- 依頼: 両試験の公開問題 R05〜R08 を、検証済みの正典（IP は正答まで）まで足す。
- 決めたこと:
  - SG は科目A(問1-12)・科目B(問13-15) を同じPDFから `sections.<sec>.range` で切る。境目は全4年度で事例文の始まりを確認。
  - IP は区分を1つ（IP）にした。バナーを4年度とも目視し、R08 だけ 34/54 で他は 35/55 と判明。区分に切ると年度ごとに件数が変わるため、分野は問ごとに manual/fields.yaml で持つ。
  - IP の解答は既存の anslist（座標読み）を流用。R05 の「問」「1」別語だけ結合を足した。
  - 科目Bの本文は表・空欄が崩れるため manual に転記。転記は pages/regions を抽出結果から引き継ぐ。
- やったこと: anslist.merge_label・extract_answers の range・fetch の重複排除・extract_questions の転記マージ・テスト1件。
- 検証: ipa-sg extract-answers/questions OK（各年 15問）、validate ERROR 0。ipa-ap/sc/denken-3shu の answers と kihon-joho の questions は不変（images キーを除く）。
- 残したこと: IP の設問400問の転記と分野割り当て、その後の extract-questions / render / validate。
