# 出典 (SOURCES)

情報セキュリティマネジメント試験 **公開問題**（科目A・B）令和5〜8年度の問題冊子および解答例。

- 取得元: 独立行政法人情報処理推進機構 (IPA)
  [SG・FE公開問題](https://www.ipa.go.jp/shiken/mondai-kaiotu/sg_fe/koukai/index.html)
- IPA は試験の実施機関であり、これが一次資料そのもの。
- IPA の [過去問の使用方法（FAQ）](https://www.ipa.go.jp/shiken/faq.html) のとおり、教育目的などで問題集・テキストに
  使う際に許諾・使用料は不要。ただし著作権は放棄されておらず、**出典の明記が必要**
  （例: 「出典：令和7年度 情報セキュリティマネジメント試験 科目A・B 公開問題 問1」）。問題を改変したときはその旨も明記する。
- 用途: 個人の学習用。公表されているPDF以外の電子データは提供されていない。

| ファイル | サイズ | URL |
| --- | ---: | --- |
| `2023r05_sg_qs.pdf` | 445,280 | https://www.ipa.go.jp/shiken/mondai-kaiotu/sg_fe/koukai/t6hhco0000003zx0-att/2023r05_sg_qs.pdf |
| `2023r05_sg_ans.pdf` | 35,834 | https://www.ipa.go.jp/shiken/mondai-kaiotu/sg_fe/koukai/t6hhco0000003zx0-att/2023r05_sg_ans.pdf |
| `2024r06_sg_qs.pdf` | 484,194 | https://www.ipa.go.jp/shiken/mondai-kaiotu/sg_fe/koukai/eid2eo0000007g1d-att/2024r06_sg_qs.pdf |
| `2024r06_sg_ans.pdf` | 31,195 | https://www.ipa.go.jp/shiken/mondai-kaiotu/sg_fe/koukai/eid2eo0000007g1d-att/2024r06_sg_ans.pdf |
| `2025r07_sg_qs.pdf` | 501,245 | https://www.ipa.go.jp/shiken/mondai-kaiotu/sg_fe/koukai/tbl5kb0000005r9r-att/2025r07_sg_qs.pdf |
| `2025r07_sg_ans.pdf` | 31,226 | https://www.ipa.go.jp/shiken/mondai-kaiotu/sg_fe/koukai/tbl5kb0000005r9r-att/2025r07_sg_ans.pdf |
| `2026r08_sg_qs.pdf` | 686,765 | https://www.ipa.go.jp/shiken/mondai-kaiotu/sg_fe/koukai/rcu1hd0000012qj6-att/2026r08_sg_qs.pdf |
| `2026r08_sg_ans.pdf` | 36,004 | https://www.ipa.go.jp/shiken/mondai-kaiotu/sg_fe/koukai/rcu1hd0000012qj6-att/2026r08_sg_ans.pdf |

## 年度によらない一次資料

| ファイル | サイズ | 内容 | URL |
| --- | ---: | --- | --- |
| `syllabus_sg_ver4_1.pdf` | 600,170 | 情報セキュリティマネジメント試験（レベル2）シラバス Ver.4.1。科目Aの出題範囲（中分類）と科目Bの要求される技能。 | https://www.ipa.go.jp/shiken/syllabus/nl10bi0000007tch-att/syllabus_sg_ver4_1.pdf |
| `youkou_ver5_6.pdf` | 848,334 | 情報処理技術者試験 試験要綱 Ver.5.6。出題数・試験時間・採点方式・基準点・出題範囲。 | https://www.ipa.go.jp/shiken/syllabus/rcu1hd00000141gq-att/youkou_ver5_6.pdf |

## 注記

- **公開されているのは実際の試験の一部。** 実際の試験は60問（科目A 48問・科目B 12問）で、
  そのうちの15問だけが公開される（問題冊子の注意事項に明記）。網羅性は公開問題の範囲に限られる。
- **科目A・Bは1冊子。** PDF に科目の見出しは無い。問1〜12 を科目A（四択）、問13〜15 を科目B
  （事例文＋表の組合せ解答群）とした。`sections.<sec>.range` がこの境界。
- **正答は記号（ア〜）で公表される。** 科目Bは解答群が表形式で、実測で ア〜エ・ア〜ク・ア〜ケ など。
- **配点は公表されない（IRT採点）。** 検算は «正答の記号が抽出した選択肢に実在すること»。
- **分野は公表されない。** 1問ずつ現物を読んで中分類に割り当て、`manual/fields.yaml` に残している。
- 旧形式（午前/午後, 平成28〜令和元年度）は出題形式が違うため含めない。
