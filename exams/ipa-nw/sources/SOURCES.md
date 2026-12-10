# 出典 (SOURCES)

ネットワークスペシャリスト試験 **午前Ⅱ** 令和3〜7年度の問題冊子および解答例（春期）。

- 取得元: 独立行政法人情報処理推進機構 (IPA)
  [過去問題](https://www.ipa.go.jp/shiken/mondai-kaiotu/index.html)
  の各年度ページ（`/shiken/mondai-kaiotu/<年度>.html`）にある `*_nw_am2_qs.pdf`（問題冊子）と
  `*_nw_am2_ans.pdf`（解答例）。
- IPA は情報処理技術者試験の実施機関であり、これが一次資料そのもの。
- `www.ipa.go.jp/robots.txt` は存在しない（404）。取得を禁じる指定は無い。
- 用途: 個人の学習用。試験問題そのものの再配布は行わない。

| ファイル | サイズ | URL |
| --- | ---: | --- |
| `2025r07h_nw_am2_qs.pdf` | 1,703,503 | https://www.ipa.go.jp/shiken/mondai-kaiotu/nl10bi0000009lh8-att/2025r07h_nw_am2_qs.pdf |
| `2025r07h_nw_am2_ans.pdf` | 30,376 | https://www.ipa.go.jp/shiken/mondai-kaiotu/nl10bi0000009lh8-att/2025r07h_nw_am2_ans.pdf |
| `2024r06h_nw_am2_qs.pdf` | 1,617,976 | https://www.ipa.go.jp/shiken/mondai-kaiotu/m42obm000000afqx-att/2024r06h_nw_am2_qs.pdf |
| `2024r06h_nw_am2_ans.pdf` | 30,375 | https://www.ipa.go.jp/shiken/mondai-kaiotu/m42obm000000afqx-att/2024r06h_nw_am2_ans.pdf |
| `2023r05h_nw_am2_qs.pdf` | 1,669,608 | https://www.ipa.go.jp/shiken/mondai-kaiotu/ps6vr70000010d6y-att/2023r05h_nw_am2_qs.pdf |
| `2023r05h_nw_am2_ans.pdf` | 29,602 | https://www.ipa.go.jp/shiken/mondai-kaiotu/ps6vr70000010d6y-att/2023r05h_nw_am2_ans.pdf |
| `2022r04h_nw_am2_qs.pdf` | 1,370,150 | https://www.ipa.go.jp/shiken/mondai-kaiotu/gmcbt80000009sgk-att/2022r04h_nw_am2_qs.pdf |
| `2022r04h_nw_am2_ans.pdf` | 38,805 | https://www.ipa.go.jp/shiken/mondai-kaiotu/gmcbt80000009sgk-att/2022r04h_nw_am2_ans.pdf |
| `2021r03h_nw_am2_qs.pdf` | 1,476,873 | https://www.ipa.go.jp/shiken/mondai-kaiotu/gmcbt8000000d5ru-att/2021r03h_nw_am2_qs.pdf |
| `2021r03h_nw_am2_ans.pdf` | 8,771 | https://www.ipa.go.jp/shiken/mondai-kaiotu/gmcbt8000000d5ru-att/2021r03h_nw_am2_ans.pdf |

## 年度によらない一次資料

| ファイル | サイズ | 内容 | URL |
| --- | ---: | --- | --- |
| `syllabus_nw_ver4_1.pdf` | 298,287 | ネットワークスペシャリスト試験（レベル4）シラバス Ver.4.1。午前Ⅱの出題範囲と知識項目の定義。 | https://www.ipa.go.jp/shiken/syllabus/nq6ept00000014fp-att/syllabus_nw_ver4_1.pdf |
| `youkou_ver5_6.pdf` | 848,334 | 情報処理技術者試験 試験要綱 Ver.5.6。出題数・試験時間・採点方式・基準点・出題範囲。 | https://www.ipa.go.jp/shiken/syllabus/rcu1hd00000141gq-att/youkou_ver5_6.pdf |

## 注記

- 扱うのは午前Ⅱ（四肢択一・25問）だけ。**午前Ⅰ**（高度試験共通・30問）は他の高度試験と
  共通のため含めない（今後 別 slug で共通化する余地がある）。**午後Ⅰ・午後Ⅱ**は記述式で
  正答が一意でなく、選択肢も無いので含めない。
- 午前Ⅱ試験は令和7年度が最後。令和8年度試験からは科目A-2（旧午前Ⅱ）等の新方式（試験要綱 Ver.5.6）。
- この試験区分は春期に実施される。年度ごとにPDFの置き場所が違い（IPAのCMSが振るハッシュ）、
  `sources.year_token` と `sources.paths` で年度別に持つ。
- **問題冊子は全ページがスキャン画像でテキスト層が無い**（解答例PDFだけテキスト層あり）。
  設問文・選択肢は目視転記し、`manual/<年>_AM2_questions.yaml` に置く。
- **分野は公表されない。** 1問ずつ現物を読んで割り当て、`manual/fields.yaml` に残す。
