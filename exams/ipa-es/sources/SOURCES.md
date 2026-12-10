# 出典 (SOURCES)

エンベデッドシステムスペシャリスト試験 **午前Ⅱ** 令和3〜7年度の問題冊子および解答例（秋期）。

- 取得元: 独立行政法人情報処理推進機構 (IPA)
  [過去問題](https://www.ipa.go.jp/shiken/mondai-kaiotu/index.html)
  の各年度ページ（`/shiken/mondai-kaiotu/<年度>.html`）にある `*_es_am2_qs.pdf`（問題冊子）と
  `*_es_am2_ans.pdf`（解答例）。
- IPA は情報処理技術者試験の実施機関であり、これが一次資料そのもの。
- `www.ipa.go.jp/robots.txt` は存在しない（404）。取得を禁じる指定は無い。
- 用途: 個人の学習用。試験問題そのものの再配布は行わない。

| ファイル | サイズ | URL |
| --- | ---: | --- |
| `2025r07a_es_am2_qs.pdf` | 1,950,647 | https://www.ipa.go.jp/shiken/mondai-kaiotu/nl10bi0000009lh8-att/2025r07a_es_am2_qs.pdf |
| `2025r07a_es_am2_ans.pdf` | 30,482 | https://www.ipa.go.jp/shiken/mondai-kaiotu/nl10bi0000009lh8-att/2025r07a_es_am2_ans.pdf |
| `2024r06a_es_am2_qs.pdf` | 1,920,495 | https://www.ipa.go.jp/shiken/mondai-kaiotu/m42obm000000afqx-att/2024r06a_es_am2_qs.pdf |
| `2024r06a_es_am2_ans.pdf` | 30,473 | https://www.ipa.go.jp/shiken/mondai-kaiotu/m42obm000000afqx-att/2024r06a_es_am2_ans.pdf |
| `2023r05a_es_am2_qs.pdf` | 2,034,346 | https://www.ipa.go.jp/shiken/mondai-kaiotu/ps6vr70000010d6y-att/2023r05a_es_am2_qs.pdf |
| `2023r05a_es_am2_ans.pdf` | 29,897 | https://www.ipa.go.jp/shiken/mondai-kaiotu/ps6vr70000010d6y-att/2023r05a_es_am2_ans.pdf |
| `2022r04a_es_am2_qs.pdf` | 1,907,855 | https://www.ipa.go.jp/shiken/mondai-kaiotu/gmcbt80000008smf-att/2022r04a_es_am2_qs.pdf |
| `2022r04a_es_am2_ans.pdf` | 40,364 | https://www.ipa.go.jp/shiken/mondai-kaiotu/gmcbt80000008smf-att/2022r04a_es_am2_ans.pdf |
| `2021r03a_es_am2_qs.pdf` | 1,890,686 | https://www.ipa.go.jp/shiken/mondai-kaiotu/gmcbt8000000apad-att/2021r03a_es_am2_qs.pdf |
| `2021r03a_es_am2_ans.pdf` | 8,776 | https://www.ipa.go.jp/shiken/mondai-kaiotu/gmcbt8000000apad-att/2021r03a_es_am2_ans.pdf |

## 年度によらない一次資料

| ファイル | サイズ | 内容 | URL |
| --- | ---: | --- | --- |
| `syllabus_es_ver5_1.pdf` | 352,445 | エンベデッドシステムスペシャリスト試験（レベル4）シラバス Ver.5.1。午前Ⅱの出題範囲と知識項目の定義。 | https://www.ipa.go.jp/shiken/syllabus/nq6ept00000014cn-att/syllabus_es_ver5_1.pdf |
| `youkou_ver5_6.pdf` | 848,334 | 情報処理技術者試験 試験要綱 Ver.5.6。出題数・試験時間・採点方式・基準点・出題範囲。 | https://www.ipa.go.jp/shiken/syllabus/rcu1hd00000141gq-att/youkou_ver5_6.pdf |

## 注記

- 扱うのは午前Ⅱ（四肢択一・25問）だけ。**午前Ⅰ**（高度試験共通・30問）は他の高度試験と
  共通のため含めない（今後 別 slug で共通化する余地がある）。**午後Ⅰ・午後Ⅱ**は記述式で
  正答が一意でなく、選択肢も無いので含めない。
- 午前Ⅱ試験は令和7年度が最後。令和8年度試験からは科目A-2（旧午前Ⅱ）等の新方式（試験要綱 Ver.5.6）。
- この試験区分は秋期に実施される。年度ごとにPDFの置き場所が違い（IPAのCMSが振るハッシュ）、
  `sources.year_token` と `sources.paths` で年度別に持つ。
- **問題冊子は全ページがスキャン画像でテキスト層が無い**（解答例PDFだけテキスト層あり）。
  設問文・選択肢は目視転記し、`manual/<年>_AM2_questions.yaml` に置く。
- **分野は公表されない。** 1問ずつ現物を読んで割り当て、`manual/fields.yaml` に残す。
