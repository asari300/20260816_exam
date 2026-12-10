# 出典 (SOURCES)

応用情報技術者試験 **午前** 令和6〜7年度の問題冊子および解答例（春期・秋期の年2回、計4回）。

- 取得元: 独立行政法人情報処理推進機構 (IPA)
  [過去問題](https://www.ipa.go.jp/shiken/mondai-kaiotu/index.html)
  の各年度ページ（`/shiken/mondai-kaiotu/<年度>.html`）にある `*_ap_am_qs.pdf`（問題冊子）と
  `*_ap_am_ans.pdf`（解答例）。
- IPA は情報処理技術者試験の実施機関であり、これが一次資料そのもの。
- `www.ipa.go.jp/robots.txt` は存在しない（404）。取得を禁じる指定は無い。
- 用途: 個人の学習用。試験問題そのものの再配布は行わない。

| ファイル | サイズ | URL |
| --- | ---: | --- |
| `2025r07a_ap_am_qs.pdf` | 4,817,616 | https://www.ipa.go.jp/shiken/mondai-kaiotu/nl10bi0000009lh8-att/2025r07a_ap_am_qs.pdf |
| `2025r07a_ap_am_ans.pdf` | 40,025 | https://www.ipa.go.jp/shiken/mondai-kaiotu/nl10bi0000009lh8-att/2025r07a_ap_am_ans.pdf |
| `2025r07h_ap_am_qs.pdf` | 5,243,495 | https://www.ipa.go.jp/shiken/mondai-kaiotu/nl10bi0000009lh8-att/2025r07h_ap_am_qs.pdf |
| `2025r07h_ap_am_ans.pdf` | 40,066 | https://www.ipa.go.jp/shiken/mondai-kaiotu/nl10bi0000009lh8-att/2025r07h_ap_am_ans.pdf |
| `2024r06a_ap_am_qs.pdf` | 4,975,081 | https://www.ipa.go.jp/shiken/mondai-kaiotu/m42obm000000afqx-att/2024r06a_ap_am_qs.pdf |
| `2024r06a_ap_am_ans.pdf` | 40,026 | https://www.ipa.go.jp/shiken/mondai-kaiotu/m42obm000000afqx-att/2024r06a_ap_am_ans.pdf |
| `2024r06h_ap_am_qs.pdf` | 5,282,900 | https://www.ipa.go.jp/shiken/mondai-kaiotu/m42obm000000afqx-att/2024r06h_ap_am_qs.pdf |
| `2024r06h_ap_am_ans.pdf` | 40,055 | https://www.ipa.go.jp/shiken/mondai-kaiotu/m42obm000000afqx-att/2024r06h_ap_am_ans.pdf |

## 年度によらない一次資料

| ファイル | サイズ | 内容 | URL |
| --- | ---: | --- | --- |
| `syllabus_ap_ver7_2.pdf` | 1,177,786 | 応用情報技術者試験（レベル3）シラバス Ver.7.2。午前の出題範囲と知識項目の定義。 | https://www.ipa.go.jp/shiken/syllabus/omgdg50000005kq5-att/syllabus_ap_ver7_2.pdf |
| `youkou_ver5_6.pdf` | 848,334 | 情報処理技術者試験 試験要綱 Ver.5.6。出題数・試験時間・採点方式・基準点・出題範囲。 | https://www.ipa.go.jp/shiken/syllabus/rcu1hd00000141gq-att/youkou_ver5_6.pdf |

## 注記

- 扱うのは午前（四肢択一・80問）だけ。**午後**は記述式・選択問題で正答が一意でなく、含めない。
- この試験区分は春期・秋期の年2回に実施される。年度ごとにPDFの置き場所が違い（IPAのCMSが振るハッシュ）、
  `sources.year_token` と `sources.paths` で年度別に持つ。
- **問題冊子は全ページがスキャン画像でテキスト層が無い**（解答例PDFだけテキスト層あり）。
  設問文・選択肢は目視転記し、`manual/<年>_AM_questions.yaml` に置く。
- 解答例PDFには各問の分野記号（Ｔ=テクノロジ / Ｍ=マネジメント / Ｓ=ストラテジ）の列があるが、
  中分類は公表されない。**中分類は1問ずつ現物を読んで割り当て**、`manual/fields.yaml` に残す。
