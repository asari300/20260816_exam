---
title: 1.07 オープンソースの文化（オープンソースの定義とライセンス）
order: 7
field: 1.07 オープンソースの文化
desc: オープンソースの定義（OSD）・コピーレフトとパーミッシブ・GPL LGPL AGPL MPL Apache BSD MIT・ライセンスの違いの判断・ディストリビューションとコミュニティ
---

# 1.07 オープンソースの文化

101試験の主題1.07（重要度の小計 **2**）。項目は 1.07.1「オープンソースの定義と法的な取り扱い」の1つだけ（重要度2）。コマンドは出ない。**用語と、ライセンスどうしの違いを言い分けられるか**が問われる。

| 項目 | 内容 | 節 |
| --- | --- | --- |
| 1.07.1 | オープンソースソフトウェア（OSS）の定義 | 1 |
| 1.07.1 | コピーレフトとパーミッシブ | 2 |
| 1.07.1 | 代表的なライセンス（GPL・LGPL・AGPL・MPL・Apache・BSD・MIT）の特徴 | 3〜5 |
| 1.07.1 | ライセンスの違いの判断、ライセンスの確認方法 | 6・7 |
| 1.07.1 | ディストリビューションとコミュニティ | 8 |

---

## 1. オープンソースの定義（OSD）

**ソースコードが見られるだけでは、オープンソースとは言えない**。Open Source Initiative（OSI）の **Open Source Definition（OSD）** は、配布条件が満たすべき 10 の基準を挙げている（一次資料は https://opensource.org/osd 。節題は原文の英語）。

| # | 基準 | ひとことで |
| --- | --- | --- |
| 1 | Free Redistribution | 再配布を制限しない・ロイヤリティを求めない |
| 2 | Source Code | ソースコードを含めるか、入手方法を明示する。読みやすい形で |
| 3 | Derived Works | 改変と派生物を認め、同じ条件での配布を許す |
| 4 | Integrity of The Author's Source Code | 改変版のソースの配布を制限してよいのは、パッチの配布を認めるときだけ。派生物に別の名前を求めてよい |
| 5 | No Discrimination Against Persons or Groups | 個人やグループを差別しない |
| 6 | No Discrimination Against Fields of Endeavor | 利用分野を制限しない（商用利用も可） |
| 7 | Distribution of License | 再配布先に追加のライセンス契約を要求しない |
| 8 | License Must Not Be Specific to a Product | 特定の製品の一部であることを条件にしない |
| 9 | License Must Not Restrict Other Software | 同時に配布する他のソフトウェアを制限しない |
| 10 | License Must Be Technology-Neutral | 特定の技術やインターフェースを前提にしない |

> **引っかけ**：**商用利用の禁止**はOSDの基準6に反する。「ソースは公開されているが商用利用は禁止」は **オープンソースではない**。
>
> **引っかけ**：OSDは **ライセンスの条件**についての基準で、ソフトウェアの品質や開発のやり方についてではない。OSDの出自は Debian Free Software Guidelines（DFSG）。

「自由なソフトウェア」を掲げる Free Software Foundation（FSF、GNU プロジェクト）の立場と、OSI の「オープンソース」は、重なる点が多いが **同じ団体・同じ主張ではない**。

---

## 2. コピーレフトとパーミッシブ

ライセンスは、**派生物をどう扱わせるか**で大きく2つに分かれる。

| | **コピーレフト** | **パーミッシブ（寛容）** |
| --- | --- | --- |
| 考え方 | **派生物にも同じ条件（自由）を引き継がせる** | **ほとんど制限を付けない** |
| 派生物をクローズドにできるか | **できない**（配布するなら同じライセンスで公開） | **できる**（著作権表示などを残せばよい） |
| 代表 | GPL、LGPL、AGPL、MPL | BSD、MIT、Apache License 2.0 |

コピーレフトの強さは段階がある。

| 強さ | ライセンス | 引き継ぎの範囲 |
| --- | --- | --- |
| **強い** | GPL | 組み合わせて作った **プログラム全体** |
| **ネットワーク** | AGPL | GPL に加え、**ネットワーク越しに利用させる**だけでもソース提供が必要 |
| **弱い** | LGPL | **ライブラリ自体**の改変に限る。ライブラリを **利用する側**には及ばない |
| **ファイル単位** | MPL | **ファイル単位**。改変したそのファイルだけ公開。他のコードと組み合わせた大きな作品は別ライセンスでよい |

---

## 3. GPL 系

### GPL（GNU General Public License）

- Linux カーネルは **GPL バージョン2**。GNU のツール類の多くも GPL。
- **配布するなら、受け取った人にソースコードを提供し、同じ GPL で提供する**。派生物も GPL。
- **利用するだけ**（自社内で動かす・改変して社内で使う）なら公開の義務は生じない。義務は **配布（conveying）** で生じる。GPL-3 の本文に「ネットワーク越しにコピーの移転なしで相互作用させることは conveying ではない」とある。
- 版が2つある：**GPLv2**（1991）と **GPLv3**（2007）。v3 は **特許条項** などが加わった。**v2 と v3 は互換ではない**（v2 のコードを v3 のコードと混ぜられない場合がある。「v2 or later」と書かれていれば v3 にできる）。

### LGPL（GNU Lesser General Public License）

- ライブラリ向けの **弱いコピーレフト**。**LGPL のライブラリをリンクして使うプログラムは、自分のライセンスを選べる**（ただしライブラリの改変は公開、利用者がライブラリを差し替えられるようにする、などの条件がある）。
- 旧名は Library GPL。現行は 2.1 と 3。

### AGPL（GNU Affero General Public License）

- GPL に **「ネットワーク越しの相互作用」の条項**を足したもの。AGPL-3 の第13条は、改変版をネットワーク越しに利用させるなら、**その利用者にソースを入手する機会を提供**せよと定める。
- **SaaS で改変して提供する場合に効く**。GPL では抜け道になっていた部分を塞ぐ。

---

## 4. パーミッシブなライセンス

### BSD ライセンス

- **著作権表示と免責条項を残せば、自由に使える**。条項の数で呼び分ける（**2条項（Simplified）** と **3条項（New）**）。
- **3条項BSDの3つ目**：**著作者・貢献者の名前を、宣伝や派生製品の推奨に無断で使ってはならない**（BSD 2条項にはこの条項が無い）。
- 派生物を **クローズドにして販売してもよい**。

### MIT ライセンス

- **BSD 2条項に近い、非常に短いライセンス**。「著作権表示とこの許諾表示を、すべてのコピーに含めること」が唯一の条件。「現状のまま（AS IS）で保証しない」と免責する。

### Apache License 2.0

- パーミッシブだが、**特許のライセンスが明示的に付く**（第3条：貢献者が自分の特許を利用者に許諾する）のが特徴。
- 再配布の条件（第4条）：**ライセンス文のコピーを渡す・改変したファイルに「改変した」という告知を付ける・NOTICE ファイルがあればその内容を引き継ぐ**。

---

## 5. MPL（Mozilla Public License）

- **弱いコピーレフトの1つ**で、**ファイル単位**。MPL 2.0 の「Larger Work（大きな作品）」の扱い（3.3）により、MPL のファイルを他のコードと組み合わせた大きな作品は、**別のライセンスで配布してよい**（MPL の部分は MPL のまま）。
- 範囲が **ファイル単位**で、**GPL（全体）とLGPL（ライブラリ）の中間**。

---

## 6. 比較と判断

| ライセンス | 種類 | 派生物をクローズドで配布 | 特徴 |
| --- | --- | --- | --- |
| **GPL** | 強いコピーレフト | **不可** | 組み合わせた全体にも GPL が及ぶ |
| **LGPL** | 弱いコピーレフト | ライブラリを**使う側**は可 | ライブラリ向け |
| **AGPL** | ネットワークのコピーレフト | **不可**。ネットワーク提供にも義務 | SaaS 対策 |
| **MPL** | ファイル単位 | 大きな作品としては可 | 改変したファイルだけ公開 |
| **Apache 2.0** | パーミッシブ | 可 | **特許の許諾**・NOTICE |
| **BSD（2・3条項）** | パーミッシブ | 可 | 3条項は名前の無断利用を禁止 |
| **MIT** | パーミッシブ | 可 | 最も短く単純 |

| 状況 | まず疑う答え |
| --- | --- |
| 改変して社内で使うだけ。公開の義務は？ | **無い**（配布しないため。AGPL のネットワーク提供を除く） |
| 派生物にも同じ自由を引き継がせたい | コピーレフト（GPL 系・MPL） |
| 派生物を非公開の製品にしたい | パーミッシブ（BSD・MIT・Apache）、または LGPL のライブラリの利用 |
| ネットワークサービスでも公開させたい | AGPL |
| 特許の許諾を明示したい | Apache 2.0 |
| ライブラリに使いやすい弱いコピーレフト | LGPL、またはファイル単位の MPL |

> **引っかけ**：**GPL ソフトウェアを「使う」こと自体には義務は無い**。義務は「**配布**」するとき。
>
> **引っかけ**：**GPL ソフトウェアを販売することは禁止されていない**。ただし受け取った人に **ソースを提供し、同じ条件で再配布を認める**必要がある（OSD 基準1も、再配布の対価を禁じない）。

---

## 7. ライセンスを確認する

実際のパッケージのライセンスは、次の場所で確認できる。

| 方法 | 場所 |
| --- | --- |
| Debian 系 | `/usr/share/doc/パッケージ/copyright`、一般的なライセンス文は `/usr/share/common-licenses/` |
| RPM 系 | `rpm -qi パッケージ` の `License` 行、`rpm -q --qf '%{LICENSE}\n' パッケージ` |
| ソースの配布物 | 先頭の `LICENSE`、`COPYING` ファイル |

```console
$ ls /usr/share/common-licenses | tr '\n' ' '
AGPL-3.0 Apache-2.0 Artistic Artistic-2.0 BSD BSL-1.0 CC-BY-3.0 CC-BY-4.0 CC-BY-SA-3.0 CC-BY-SA-4.0 CC0-1.0 GFDL GFDL-1.1 GFDL-1.2 GFDL-1.3 GPL GPL-1 GPL-2 GPL-3 LGPL LGPL-2 LGPL-2.1 LGPL-3 MPL-1.1 MPL-2.0 OFL-1.1
$ head -2 /usr/share/common-licenses/GPL-2 | tail -1
                       Version 2, June 1991
```

コード以外の著作物（文書・画像・データ）には **クリエイティブ・コモンズ（CC）ライセンス**がよく使われる。`CC-BY`（表示）、`CC-BY-SA`（表示・継承＝コピーレフト型）、`CC0`（権利放棄）が上の一覧にも入っている。

---

## 8. ディストリビューションとコミュニティ

- **ディストリビューション**は、カーネル・ツール・パッケージ管理・ライセンス方針を **まとめて配布する単位**。Debian は DFSG に沿う自由なソフトウェアを `main` に置き、そうでないものは `non-free` などに分ける（1.05 の `Components`）。
- RHEL 系（RHEL・AlmaLinux・Rocky Linux）、Debian 系（Debian・Ubuntu）は、**どちらも多くの OSS の集合体**。上流（アップストリーム）のプロジェクトが開発し、ディストリビューションが取り込んで保守する。
- OSS は **コミュニティ**が支える。バグ報告・パッチの投稿・翻訳・文書化・ほかの利用者の支援が貢献に当たる。**企業が OSS に開発者を出して関わることも一般的**。

---

## 〔補足〕LPIC-1（101-500）のみで問われる点（カードにしない）

- LPIC-1 V5.0（101-500・102-500）の目標に、**この主題（オープンソースの定義・ライセンス）に当たる項目は見つからなかった**（https://wiki.lpi.org/wiki/LPIC-1_Objectives_V5.0 の項目一覧を、2026-12-11 に User-Agent `linuc-study-notes/1.0` で取得して確認）。**近い内容は Linux Essentials 010-160 の「1.3 Open source software and licensing」**（https://wiki.lpi.org/ から同じ方法で取得。用語はオープンソース・フリーソフトウェア、ライセンス、コピーレフトなど）。LinuC 1.07 との対応は Linux Essentials の側にあり、LPIC-1 には無い。**この対応づけの根拠は項目名の比較で、範囲の詳細は未確認**。

---

## 事実 → 根拠

| 事実 | 根拠 |
| --- | --- |
| OSD の 10 の基準の名称と内容、DFSG が出自 | https://opensource.org/osd（2026-12-11 取得。Version 1.9） |
| GPL は配布（conveying）で義務が生じ、コピーを渡さないネットワーク越しの相互作用は conveying ではない | `/usr/share/common-licenses/GPL-3`（Debian 13）、GPL-3 本文 |
| GPL-2 は 1991 年、GPL-3 は 2007 年 | GPL-2 の `Version 2, June 1991`（実出力）。GPL-3 の `Version 3, 29 June 2007`（Debian 13 の `/usr/share/common-licenses/GPL-3` の冒頭。gnu.org からの直接取得は接続が切られたため） |
| AGPL-3 の第13条（ネットワーク越しのソース提供） | AGPL-3 本文「13. Remote Network Interaction」（https://www.gnu.org/licenses/agpl-3.0.txt、2026-12-11 取得） |
| LGPL 2.1 / MPL 2.0 / Apache 2.0 の条項番号 | LGPL 2.1 全文、MPL 2.0 の `3.3. Distribution of a Larger Work`、Apache 2.0 の `3. Grant of Patent License` `4. Redistribution`（各公式の全文を取得） |
| MIT の免責と著作権表示の条件、BSD 3条項の3つ目 | https://opensource.org/license/mit 、https://opensource.org/license/bsd-3-clause（2026-12-11 取得） |
| LGPL は、ライブラリを使う側の作品を **選んだ条件で配布できる**（ただし、利用者が自分用に改変でき、その改変のためにリバースエンジニアリングできる条件であること） | LGPL-2.1 の第6条（`distribute that work under terms of your choice, provided that the terms permit modification of the work for the customer's own use and reverse engineering for debugging such modifications`）、LGPL-3 の第4条 Combined Works（同趣旨）。Debian 13 の `/usr/share/common-licenses/`（実出力）。**条件の細目（通知・ソースの提供など a)〜e)）は本文では省略した** |
| GPL-2 の作品全体を GPL-2 で配布させる条項 | GPL-2 の第2条 b)（`licensed as a whole at no charge to all third parties under the terms of this License`）、GPL-3 の第5条 c)（`license the entire work, as a whole, under this License`）。**両方が「全体を自分の条件で」と求めるので、GPL-2 のみ（2 only）のコードと GPL-3 のコードを1つの作品に混ぜると、どちらの条件も同時には満たせない**（条文からの読み取り。FSF の FAQ は gnu.org に接続できず未確認） |
| GPL-2 の「or any later version」と第9条 | GPL-2 の第9条（`If the Program specifies a version number of this License which applies to it and "any later version"...`）。**「v2 or later」ならば v3 の条件を選べる**（実出力） |
| BSD の 2条項と3条項の違い、強弱の整理 | 一般的な解説に基づく。BSD 3条項の3つ目の条件は opensource.org のページで確認。**2条項との差（宣伝条項に当たる3つ目が無い）は確認していない** |
| `/usr/share/common-licenses` の中身 | 実出力（Debian 13） |
| 〔再確認 2026-12-11〕GPL-2 は 1991年6月、GPL-3 は 2007年6月29日、LGPL-2.1 は 1999年2月、AGPL-3 は 2007年11月19日で第13条がネットワーク越しの相互作用、Apache 2.0 の第3条（特許）と第4条（再配布の (a)〜(d)）、MPL 2.0 の 3.3 | Debian 13 の `/usr/share/common-licenses/` の本文。誤りは見つからなかった |
