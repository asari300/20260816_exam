# 出典 (SOURCES)

ITパスポート試験 **公開問題** 令和5〜8年度の問題冊子および解答例。

- 取得元: 独立行政法人情報処理推進機構 (IPA) の
  [ITパスポート試験 公開問題](https://www3.jitec.ipa.go.jp/JitesCbt/html/openinfo/questions.html)
  （`/JitesCbt/html/openinfo/pdf/questions/<年度>_ip_qs.pdf` と `<年度>_ip_ans.pdf`）。
- IPA は試験の実施機関であり、これが一次資料そのもの。
- IPA の [過去問の使用方法（FAQ）](https://www.ipa.go.jp/shiken/faq.html) のとおり、教育目的などで問題集・テキストに
  使う際に許諾・使用料は不要。ただし著作権は放棄されておらず、**出典の明記が必要**
  （例: 「出典：令和7年度 ITパスポート試験 公開問題 問1」）。問題を改変したときはその旨も明記する。
- 用途: 個人の学習用。公表されているPDF以外の電子データは提供されていない。

| ファイル | サイズ | URL |
| --- | ---: | --- |
| `2023r05_ip_qs.pdf` | 6,790,727 | https://www3.jitec.ipa.go.jp/JitesCbt/html/openinfo/pdf/questions/2023r05_ip_qs.pdf |
| `2023r05_ip_ans.pdf` | 49,070 | https://www3.jitec.ipa.go.jp/JitesCbt/html/openinfo/pdf/questions/2023r05_ip_ans.pdf |
| `2024r06_ip_qs.pdf` | 6,419,881 | https://www3.jitec.ipa.go.jp/JitesCbt/html/openinfo/pdf/questions/2024r06_ip_qs.pdf |
| `2024r06_ip_ans.pdf` | 81,045 | https://www3.jitec.ipa.go.jp/JitesCbt/html/openinfo/pdf/questions/2024r06_ip_ans.pdf |
| `2025r07_ip_qs.pdf` | 7,216,382 | https://www3.jitec.ipa.go.jp/JitesCbt/html/openinfo/pdf/questions/2025r07_ip_qs.pdf |
| `2025r07_ip_ans.pdf` | 60,053 | https://www3.jitec.ipa.go.jp/JitesCbt/html/openinfo/pdf/questions/2025r07_ip_ans.pdf |
| `2026r08_ip_qs.pdf` | 7,056,925 | https://www3.jitec.ipa.go.jp/JitesCbt/html/openinfo/pdf/questions/2026r08_ip_qs.pdf |
| `2026r08_ip_ans.pdf` | 109,755 | https://www3.jitec.ipa.go.jp/JitesCbt/html/openinfo/pdf/questions/2026r08_ip_ans.pdf |

## 年度によらない一次資料

| ファイル | サイズ | 内容 | URL |
| --- | ---: | --- | --- |
| `syllabus_ip_ver6_5.pdf` | 974,690 | ITパスポート試験（レベル1）シラバス Ver.6.5。分野（中分類）と知識項目の定義。 | https://www.ipa.go.jp/shiken/syllabus/omgdg50000005kn1-att/syllabus_ip_ver6_5.pdf |
| `youkou_ver5_6.pdf` | 848,334 | 情報処理技術者試験 試験要綱 Ver.5.6。出題数・試験時間・採点方式・基準点・出題範囲。 | https://www.ipa.go.jp/shiken/syllabus/rcu1hd00000141gq-att/youkou_ver5_6.pdf |

## 注記

- 公開問題は実際の試験と同じ100問（全問必須）。ただし実際の試験は100問のうち92問だけが採点対象。
- **問題冊子は全ページがスキャン画像でテキスト層が無い**（解答例PDFだけテキスト層あり）。
  設問文・選択肢は目視転記し、`manual/<年>_IP_questions.yaml` に置く。
- **解答例PDFは4列×25行の表で、年度によりテキストの並びが違う**（R05は「問」と数字が別の語、R07・R08は
  記号が先にまとまり問番号が後ろに並ぶ）。座標で行を復元して読む。
- **分野の境目が年度で違う。** R05〜R07 は 問1-35 ストラテジ／36-55 マネジメント／56-100 テクノロジ、
  R08 は 問1-34／35-54／55-100（冊子の見出しバナーで確認）。
- **分野（中分類）は公表されない。** 1問ずつ現物を読んで割り当て、`manual/fields.yaml` に残す。
- 末尾の擬似言語・表計算の記述形式の説明ページは設問ではない（転記しない）。
