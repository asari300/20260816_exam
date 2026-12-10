# 出典 (SOURCES)

Python 言語の学習セット。**特定の認定試験の対策教材ではなく**、Python という言語そのものを初級からアソシエイト水準まで学ぶための理論とオリジナル問題。

話題の範囲（どの章にどの話題を入れるか）を決めるのに、次の3つを使った。

- [PCEP-30-03 の出題範囲](https://pythoninstitute.org/pcep-exam-syllabus)（Python Institute / OpenEDG。Blueprint 1.5、2026-11-02 改訂）
- [PCAP-31-04 の出題範囲](https://pythoninstitute.org/pcap-exam-syllabus)（同上）
- [Python チュートリアル](https://docs.python.org/3/tutorial/)の章立て（Python 3.15.3 のドキュメント）

**利用条件と使い方**

- 出題範囲の2ページのフッターは «© Copyright Open Education and Development Group 2011-. All Rights Reserved.»、
  利用規約（https://pythoninstitute.org/terms-and-conditions）の «Intellectual Property» は、明示された場合を除き複製・改変・配布・派生物の作成を禁じる。
  転載や引用を許す記載は見当たらない。robots.txt は無い（404）。したがって **許諾の無い著作物として扱う**。
- この教材が使うのは、**どんな話題があるか**（項目の名称・数・比率）という事実の情報だけ。説明文・項目の文章は写さず、言い換えもしない。
  章の名前と項目名は自分の言葉で付けた。取得したページの保存物は `sources/pdf/` に置いてコミットしない（`.gitignore`）。
- 認定試験の過去問・例題・サンプル問題は **探していないし使っていない**。問題はすべて原稿のオリジナル。
- 理論の事実は、公式ドキュメント（https://docs.python.org/3/ 。ドキュメントの文章は Python Software Foundation License Version 2、
  ドキュメント中の例・コードは Zero-Clause BSD も併せて適用。https://docs.python.org/3/license.html）と、
  PEP（https://peps.python.org/ 。各 PEP はパブリックドメインまたは CC0-1.0-Universal の許諾の広い方。https://peps.python.org/pep-0012/）、
  および **実際に実行した結果** に基づく。ドキュメントの文は写さず、自分の言葉で書いた。出典は各章末の表に URL で示す。
- docs.python.org の robots.txt は、3.10 以前のバージョン別ドキュメント（/3.10/ など）と /dev・/release を除外している。
  この教材が参照するのは版を付けない現行版（/3/、取得時点で 3.15.3）だけ。3.10〜3.14 の差は、そのバージョンの Python を実際に動かして確かめた。
- 用途: 個人の学習用。

| ファイル | サイズ | 取得日 | 内容 | URL |
| --- | ---: | --- | --- | --- |
| `pcep_30_03_syllabus.html` | 137,829 | 2026-12-11 | PCEP-30-03 の出題範囲（Blueprint 1.5）。話題の範囲を決めるためだけに使った。本文は写さない・保存物はコミットしない。 | https://pythoninstitute.org/pcep-exam-syllabus |
| `pcap_31_04_syllabus.html` | 145,431 | 2026-12-11 | PCAP-31-04 の出題範囲（Blueprint 1.5）。同上。 | https://pythoninstitute.org/pcap-exam-syllabus |
| `tutorial_index.html` | 37,315 | 2026-12-11 | Python チュートリアルの章立て（3.15.3）。PSF ライセンスの文書。章立てを参考にしただけで、本文は写していない。 | https://docs.python.org/3/tutorial/ |

## 注記

- 出題範囲の事実（Blueprint 1.5）: PCEP-30-03 は 35 問・50 分・合格 70%、セクションは 17/23/26/20/14 %（問題数 6/8/9/7/5）。
  PCAP-31-04 は 42 問・65 分・合格 72%、セクションは 12/12/9.5/28.5/24/14 %（問題数 5/5/4/12/10/6）。項目（Objective）の数は PCEP 35 件・PCAP 42 件。
  この教材は合格点も試験時間も扱わない。
- **この教材の分野の weight（%）は公式の比率ではない。** 出題範囲の項目 77 件を章に割り当てて数えた値（`manual/coverage.md`）を出発点に、
  チュートリアルにしか章が無い 06 と項目の少ない 11 に手で下限を与えて決めた。目標カード枚数（約250枚）の配分に使う。
- 実行環境: 公式の Docker イメージ `python:3.10-slim` 〜 `python:3.15-slim`（rootless podman、ネットワーク無し、メモリ 512 MB）。
  イメージの digest と実行した版は logs/work/2026-12-11-add-python.md に記録した。Python の現行版は 3.15（3.15.3）。開発者ガイドの版の表（https://devguide.python.org/versions/ 、2026-12-11 取得）では 3.10 は 2026-10-01 に終了（end-of-life）、3.11〜3.14 はサポート中で 3.15 が bugfix。
  古いコードを読む場面があるので、この教材は 3.10 以降を扱い、3.10 からの差を示す。
- 版の名前は «3.N で追加» «3.N から変更» と章中に書く。ドキュメントの «Added in» «Changed in» と、実際に旧版で動かした結果の両方で確かめたものだけを書き、確かめきれないものは〔補足〕を付けてカードにしない。
