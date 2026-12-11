# 資格試験 学習教材

過去問PDFを一次資料として、**理論書・1問1ページの解説・Ankiデッキ**を生成し、
作った問題を解き直して検証するリポジトリ。複数の資格試験を同じ仕組みで扱う。

Python は **uv** で管理する。

| 試験 | 場所 | 状態 |
| --- | --- | --- |
| [1級管工事施工管理技士 第一次検定](exams/kankoji-1kyu-1ji/) | `exams/kankoji-1kyu-1ji/` | 完成（365問・776枚・検証通過） |
| [エネルギー管理士 熱分野](exams/energy-kanrishi-netsu/) | `exams/energy-kanrishi-netsu/` | 完成（72問・1002空欄・567枚・検証通過）。全問を再解答して公式正答と全一致 |
| [第三種電気主任技術者試験](exams/denken-3shu/) | `exams/denken-3shu/` | 完成（筆記方式4回〔R06下期〜R08上期〕×4科目・小問単位で320項目・理論書20章・解説320項目・599枚・検証通過）。択一130枚は130/130、穴埋め129枚は178/181か所一致（裁定3）、未解決0 |
| [第二種電気主任技術者試験 一次試験](exams/denken-2shu-1ji/) | `exams/denken-2shu-1ji/` | 完成（筆記方式 R05〜R08の4回×4科目・120問〔600空欄〕・理論書20章・解説120問・720枚・検証通過）。過去問は設問をページ画像で扱い、解説は画像を読んで書いた。過去問そのものを画像だけで解き直して公式の標準解答と突合し、空欄は590/600（配点1497/1520点）で一致、残り10空欄は解き手の読み違いと理由を書いて裁定した。カードは過去問から起こさない自作で、択一130枚は130/130、穴埋め128枚は153/155か所一致（裁定2）、未解決0。電気設備の技術基準の解釈の本文は読んでおらず、解釈に基づくカードには「出題時点の解釈による」と注記してある |
| [基本情報技術者試験 科目A・科目B](exams/kihon-joho/) | `exams/kihon-joho/` | 完成（公開問題104問・714枚・検証通過）。択一・穴埋めを全問解き直して原稿と突合済み |
| [ITパスポート試験](exams/ipa-ip/) | `exams/ipa-ip/` | 完成（公開問題400問〔R05〜R08の4年度×100問〕・理論書23章・解説400問・496枚・検証通過）。択一210枚は210/210、穴埋め215枚は343/344か所（裁定1）、未解決0 |
| [情報セキュリティマネジメント試験](exams/ipa-sg/) | `exams/ipa-sg/` | 完成（公開問題60問〔R05〜R08の4年度×15問〕・理論書12章・解説60問・239枚・検証通過）。択一101枚は101/101、穴埋め125枚は125/125か所一致、未解決0 |
| [応用情報技術者試験](exams/ipa-ap/) | `exams/ipa-ap/` | 完成（午前320問〔R06春〜R07秋の4回×80問〕・理論書23章・解説320問・484枚・検証通過）。択一136枚は135/136（裁定1）、穴埋め146枚は197/197か所一致、未解決0 |
| [データベーススペシャリスト試験](exams/ipa-db/) | `exams/ipa-db/` | 完成（午前Ⅱ125問〔R03〜R07の5年度×25問〕・理論書11章・解説125問・321枚・検証通過）。択一は125/125、穴埋めは188/189か所（裁定1）、未解決0 |
| [ネットワークスペシャリスト試験](exams/ipa-nw/) | `exams/ipa-nw/` | 完成（午前Ⅱ125問〔R03〜R07の5年度×25問〕・理論書11章・解説125問・316枚・検証通過）。択一は125/125、穴埋めは221/221か所一致、未解決0 |
| [エンベデッドシステムスペシャリスト試験](exams/ipa-es/) | `exams/ipa-es/` | 完成（午前Ⅱ125問〔R03〜R07の5年度×25問〕・理論書19章・解説125問・346枚・検証通過）。択一は125/125、穴埋めは252/253か所（裁定1）、未解決0 |
| [情報処理安全確保支援士試験](exams/ipa-sc/) | `exams/ipa-sc/` | 完成（午前Ⅱ125問〔R05秋〜R07秋の5回×25問〕・理論書16章・解説125問・291枚・検証通過）。択一は126/126、穴埋めは274/277か所（裁定3）、未解決0。検証にWARN 1件（V107） |
| [システムアーキテクト試験](exams/ipa-sa/) | `exams/ipa-sa/` | 完成（午前Ⅱ125問〔R03〜R07の5年度×25問〕・理論書12章・解説125問・318枚・検証通過）。択一は123/125（裁定2）、穴埋めは286/287か所（裁定1）、未解決0 |
| [ITストラテジスト試験](exams/ipa-st/) | `exams/ipa-st/` | 完成（午前Ⅱ125問〔R03〜R07の5年度×25問〕・理論書12章・解説125問・306枚・検証通過）。択一は125/125、穴埋めは256/259か所（裁定3）、未解決0。検証にWARN 1件（V107） |
| [プロジェクトマネージャ試験](exams/ipa-pm/) | `exams/ipa-pm/` | 完成（午前Ⅱ125問〔R03〜R07の5年度×25問〕・理論書17章・解説125問・319枚・検証通過）。択一は127/128（裁定1）、穴埋めは236/238か所（裁定2）、未解決0 |
| [システム監査技術者試験](exams/ipa-au/) | `exams/ipa-au/` | 完成（午前Ⅱ125問〔R03〜R07の5年度×25問〕・理論書18章・解説125問・286枚・検証通過）。択一は127/130（裁定3）、穴埋めは224/229か所（裁定5）、未解決0 |
| [ITサービスマネージャ試験](exams/ipa-sm/) | `exams/ipa-sm/` | 完成（午前Ⅱ125問〔R03〜R07の5年度×25問〕・理論書17章・解説125問・310枚・検証通過）。択一は127/127、穴埋めは201/202か所（裁定1）、未解決0 |
| [データサイエンティスト検定 リテラシーレベル (DS検定★)](exams/ds-kentei-literacy/) | `exams/ds-kentei-literacy/` | 完成（過去問なし・`kind: syllabus`・理論書14章・公式38・393枚・検証通過）。択一は182/182、穴埋めは147/147か所一致、未解決0 |
| [空気調和・衛生工学会設備士 空調部門](exams/shase-setsubishi-kucho/) | `exams/shase-setsubishi-kucho/` | カード4種（公式・一問一答・択一・穴埋め 1485枚・突合済み）。過去問PDFがスキャン画像で正答表も無いため、正典・解説は作らない |
| [空気調和・衛生工学会設備士 衛生部門](exams/shase-setsubishi-eisei/) | `exams/shase-setsubishi-eisei/` | カード4種（公式・一問一答・択一・穴埋め 1439枚・突合済み）。同上 |
| [AWS Certified Solutions Architect - Associate (SAA-C03)](exams/aws-saa/) | `exams/aws-saa/` | 完成（過去問なし・`kind: syllabus`・理論書4章・257枚・検証通過）。択一は125/125、穴埋めは150/151か所（裁定1）、未解決0 |
| [Google Cloud Associate Cloud Engineer (ACE)](exams/gcp-ace/) | `exams/gcp-ace/` | 完成（過去問なし・`kind: syllabus`・理論書4章・251枚・検証通過）。択一は125/125、穴埋めは154/155か所（裁定1）、未解決0 |
| [Microsoft Azure Administrator (AZ-104)](exams/azure-az104/) | `exams/azure-az104/` | 完成（過去問なし・`kind: syllabus`・理論書5章・250枚・検証通過）。択一は125/125、穴埋めは151/155か所（裁定4）、未解決0 |
| [Databricks Certified Data Engineer Associate](exams/databricks-dea/) | `exams/databricks-dea/` | 完成（過去問なし・`kind: syllabus`・理論書7章・250枚・検証通過）。択一は124/125（裁定1）、穴埋めは139/139か所、未解決0 |
| [さくらのクラウド検定 ベーシック](exams/sakura-cloud-basic/) | `exams/sakura-cloud-basic/` | 完成（過去問なし・`kind: syllabus`・理論書9章・配点の公表なし・250枚・検証通過）。択一は117/125（裁定8）、穴埋めは132/142か所（裁定10）、未解決0 |
| [Claude Certified Architect – Foundations (CCAR-F)](exams/claude-cca-foundations/) | `exams/claude-cca-foundations/` | 完成（過去問なし・`kind: syllabus`・理論書5章・250枚・検証通過）。択一は125/125、穴埋めは150/150か所一致、未解決0。現時点で受験できるのは Claude Partner Network の所属者のみ |
| [Certified Kubernetes Administrator (CKA)](exams/cka/) | `exams/cka/` | 完成（過去問なし・`kind: syllabus`・理論書9章・253枚・検証通過）。択一は127/127、穴埋めは147/147か所一致、未解決0。実技試験なので、カードは理論書の事実を問う形にしてある |
| [Certified Kubernetes Application Developer (CKAD)](exams/ckad/) | `exams/ckad/` | 完成（過去問なし・`kind: syllabus`・理論書12章・216枚・検証通過）。択一は109/109、穴埋めは148/148か所一致、未解決0。実技試験なので、カードは理論書の事実を問う形にしてある。クラスターは立てず、コマンドは公式バイナリの `--help`・`--dry-run=client`・オフラインの出力で確かめた |
| [HashiCorp Certified: Terraform Associate (004)](exams/terraform-associate/) | `exams/terraform-associate/` | 完成（過去問なし・サンプル問題も使っていない・`kind: syllabus`・公式の出題範囲 Exam Content List 004〔Terraform 1.12〕・理論書8章・232枚）。再解答の突合は択一115/115・穴埋め136/136か所一致（未解決0・未解答0）。CLI と HCL の記述は、アカウント不要のプロバイダーで 1.12.2 を実行して確かめた（1.17.3 と比較）。HCP Terraform の章は公式ドキュメントだけによる |
| [OSS-DB Silver (PostgreSQL 12〜14)](exams/oss-db-silver/) | `exams/oss-db-silver/` | 完成（過去問なし・`kind: syllabus`・理論書11章・284枚・検証通過）。択一は140/141（裁定1）、穴埋めは189/189か所一致、未解決0 |
| [Git と GitHub の基礎](exams/git-basic/) | `exams/git-basic/` | 完成（過去問なし・`kind: syllabus`・認定試験の対策教材ではない・理論書11章〔Git 9章・GitHub 2章、約80%：20%〕・212枚・検証通過）。択一は109/111（裁定2）、穴埋めは121/121か所一致、未解決0。Git の例は git 2.53.0 で実行して確かめた。GitHub の記述は docs.github.com によるもので、GitHub 上では実行していない |
| [LinuC レベル1 Version 11.0（101・102試験）](exams/linuc-1/) | `exams/linuc-1/` | 完成（過去問なし・`kind: syllabus`・公式の出題範囲〔主題1.01〜1.13〕・理論書13章・288枚・検証通過）。択一は149/150（裁定1）、穴埋めは170/170か所一致、未解決0。実機は Debian 13 と AlmaLinux 10.3 の使い捨てコンテナで確かめた。firewalld の実行時の動作・docker・時計の書き換えは、コンテナで実行できず man ページと公式文書による |
| [C 言語（基礎〜中級）](exams/c-basic/) | `exams/c-basic/` | 完成（過去問なし・`kind: syllabus`・認定試験の対策教材ではない・理論書12章・280枚・検証通過）。択一は148/148、穴埋めは148/148か所一致、未解決0。理論のコードと出力、およびコード付きカードは gcc 15.3.0（公式イメージ）と clang 21.1.8 で実行して確かめた。C17 を基準にし、C23 で変わる点に注記してある。C17 の箇条番号は最終草案 N2176 が開けず N2310 によるため、ISO の C17 と食い違う可能性が残る |
| [C++（基礎〜中級）](exams/cpp-basic/) | `exams/cpp-basic/` | 完成（過去問なし・`kind: syllabus`・`scope: own`・認定試験の対策教材ではない・理論書12章・257枚）。択一は129/129、穴埋めは135/136か所一致・裁定済み1（Z-CTN-005）、未解決0、未解答0。理論のコードと出力、およびコード付きカードは g++ 15.3.0（公式イメージ）と clang++ 21.1.8（標準ライブラリはどちらも libstdc++ 15）で実行して確かめた。C++20 を基準にし、C++23 で変わる点に注記してある。規格の箇条番号は草案 N4861（C++20）と N4950（C++23）による |
| [Modelica によるモデリング（基礎〜中級）](exams/modelica-basic/) | `exams/modelica-basic/` | 完成（過去問なし・`kind: syllabus`・`scope: own`・認定試験の対策教材ではない・理論書11章・235枚）。択一は128/129一致・裁定済み1（S-EQN-012）・不一致0・未解答0、穴埋めは109/109か所一致・未解決0・未解答0（書き直した Z-INH-003 も3回目の再解答で一致）。基準は Modelica 言語仕様 3.7（CC BY-SA 4.0）、例とメッセージは OpenModelica 1.27.2（標準ライブラリ MSL 4.1.0、BSD 3 条項）で実行して確かめた |
| [Python プログラミング（基礎〜中級）](exams/python-basic/) | `exams/python-basic/` | 完成（過去問なし・`kind: syllabus`・認定試験の対策教材ではない・理論書12章・253枚・検証通過）。択一は141/141、穴埋めは124/124か所一致、未解決0。理論のコードと出力、およびコード付きカードは Python 3.10〜3.15 の6版の公式イメージで実行して確かめた |
| [統計検定2級](exams/toukei-2kyu/) | `exams/toukei-2kyu/` | 完成（過去問なし・過去問と問題例は使っていない・`kind: syllabus`・公式の出題範囲表の10項目・理論書10章・447枚・検証通過）。択一は153/153、穴埋めは122/122か所一致、未解決0。例の数値と表の値は scipy で計算し、乱数によるシミュレーションで確かめた |
| [線形代数と数値計算（基礎〜中級）](exams/linalg-numerical/) | `exams/linalg-numerical/` | 理論書11章・公式集72件・**カード338枚**（公式148〔72件から自動〕・択一100〔穴埋め選択〕・穴埋め90）。過去問なし・`kind: syllabus`・`scope: own`（**対応する試験は無く**、認定試験の対策教材ではない。範囲と比率は教材側で決めた）。例の数値・カードの答えは NumPy 2.5.2・Python 3.12・Julia 1.13.2 で実際に計算して確かめた（数学の事実とライブラリの振る舞いを区別して書いた）。`validate` は ERROR 0／WARN 0。**再解答（`resolve`）は未実施**（答えを伏せたパックだけ作ってある）。カードと `manual/coverage.md` の対応は coverage.md、作業の判断は `logs/work/2026-12-11-add-linalg.md` |

枚数は `dist/<slug>/COUNTS.md` の合計（公式＋理論＋択一〔穴埋め選択を含む〕＋穴埋め）。
突合は `reports/<slug>/resolve_report.md` の件数で、「x/y（裁定n）」は y 件中 x 件が一致し、
残り n 件は再解答の側の誤りと理由を書いて裁定して閉じた（x+n=y）。**未解決の不一致はこの表のどの試験も 0**。
IPA 高度試験の問題冊子はスキャン画像なので、設問は `manual/` に書き起こして正典にしている（分野もIPAが公表しないため手で割り当て）。午後（記述式）は対象外。

## 使い方

```bash
uv sync                        # 依存の取得
uv run examkit build           # 生成物をまとめて作り直し、検証まで走らせる
uv run examkit build --extract # PDF取得と抽出からやり直す（時間がかかる）
uv run examkit exams           # 扱っている試験の一覧
uv run python tests/test_text.py  # 文字列処理（PDF抽出・Anki変換・穴埋め）の回帰テスト
python3 .claude/hooks/test_save_session_log.py  # セッション記録の伏せ字の規則のテスト
```

メモリが少ない環境では、ビルドや抽出を同時に2本走らせないこと（管工事の字形復元が重い）。

手順ごとに走らせる場合。`--exam <slug>` を付けると1試験だけが対象になる
（省略すると `exams/` にあるすべての試験）。

```bash
uv run examkit fetch              # 手順1: 過去問PDFの取得（冪等）
uv run examkit extract-answers    # 正答肢・出題構成を抽出して検証
uv run examkit extract-questions  # 問題文を抽出し、正答と結合して正典を作る
uv run examkit render             # 各問をPDFから画像として切り出す
uv run examkit theory             # 手順2: 理論書（md → html・MathJax同梱）
uv run examkit explanations       # 手順5: 1問1ページの解説
uv run examkit cards              # 手順3: Ankiカード（TSV + apkg）
uv run examkit validate           # 手順4a: 機械検証（ERRORが1件でもあれば失敗）
uv run examkit resolve --pack     # 手順4b: 解答を伏せた再解答パックを生成
uv run examkit resolve            # 手順4b: 再解答と原稿を突合
```

進め方は「理論 → 解説 → Anki」の順（重複執筆を避け、解説の根拠を理論書に一本化するため）。

## フォルダ構成

**入力は `exams/<slug>/` に閉じ、出力は種類ごとに分ける。**
「手で書くもの」と「再生成されるもの」を混ぜないための線引きで、
これがこのリポジトリで唯一守るべき約束。

```text
src/examkit/          エンジン。★試験固有の値を一切持たない
├── config.py         exam.yaml を読み、パスと規則を1か所で解決する
├── pdf/              PDFからの本文抽出（extract / glyphfix / 正答表の読み anslist・anstable・anscols / 版面 paren・plain）
├── anki.py           フィールドHTML・TSV・.apkg
├── cloze.py          穴埋めの記法（[[答え]]）と空欄のLaTeX描画
├── site.py           生成HTMLの外枠・スタイル・Markdown
├── steps/            各手順（fetch / extract_* / render / theory / …）
└── cli.py            examkit コマンド

exams/<slug>/         ★1フォルダ = 1つの試験区分（検定単位）
├── exam.yaml         ★試験の定義。名称・年度・出題構成・分野・合格基準・取得先
├── sources/          一次資料（pdf/ と SOURCES.md）        ← 取得物
├── canon/            PDFから抽出した正典                     ← 生成物（コミットする）
│   ├── answers/      正答肢（複数正答は配列）
│   ├── structure/    必須／選択の区分
│   └── questions/    ★正典: 設問文・選択肢・正答・分野・図の有無
├── manual/           テキスト層が無く目視転記した箇所         ← 手入力
├── content/          ★人が書くのはここだけ
│   ├── theory/       分野ごとの原稿（md）＋ formulas.yaml
│   ├── cards/        Ankiカードの原稿
│   ├── explanations/ 解説の原稿（_steps=計算手順 / _traps=頻出論点）
│   └── anki-import.md  取り込み方の説明（dist/ へコピーされる）
└── verify/           再解答の記録                            ← 手入力

site/                 生成HTML（読む・解く）。index.html が試験の一覧
dist/                 生成デッキ（潰す）。TSV と .apkg
reports/              検証レポート
logs/                 作業とセッションの記録
├── local/            フックの出力（整形版と生ログ）。コミットしない
├── sessions/         セッション記録の伏せ字版（締めの手順でコピーしたもの）
└── work/             作業記録（作業ごとに1枚・手書き）
.cache/               中間物。コミットしない
```

`site/` `dist/` `reports/` は生成物だがコミットする（ブラウザで即開けるように）。
**人間の編集だけを見たいときは `git diff -- exams/*/content` を見ればよい。**

`exams/<slug>/canon/questions/{年度}.json` が以降の**唯一の正典**。
理論書・カード・解説はこれだけを読む。

## 試験を追加する

1. `exams/<新slug>/exam.yaml` を書く（既存の試験を雛形にする）。
   名称・年度・出題構成・分野・合格基準・PDFの取得先はすべてここに書く。
2. `exams/<新slug>/content/` に原稿を置く。
3. `uv run examkit build --extract --exam <新slug>`

**コードに試験ごとの分岐を足さないこと。** 分岐が要るように見えたら、
それは exam.yaml に足りない項目があるという意味なので、そちらを増やす。

### 出題形式が違う試験 — `format:`

出題や公表のされ方そのものが違う試験は、exam.yaml の `format:` で宣言する。
エンジンは **slug ではなくこの値で処理を選ぶ**ので、同じ形式の試験が増えれば
そのまま使い回せる。

| 項目 | 値 | 意味 |
| --- | --- | --- |
| `answers` | `choices` | 正答肢が選択肢番号（1〜4）の一覧で公表される |
|            | `table` | 空欄ごとに「番号・解答・配点」の表で公表される |
|            | `symbols` | 「問番号｜正解」の2列表で公表される。正答は記号（ア〜）で番号ではない |
|            | `columns` | 複数科目が1枚の表に横並びで公表される。語の座標で列に振り分ける（`pdf/anscols.py`）。小問 (a)(b) が解答の単位 |
| `questions` | `text` | 問題PDFにテキスト層があり、設問文を抽出できる |
|             | `image` | 問題PDFがスキャン画像。設問文は持てず、ページ画像で扱う |
| `unit` | `question` | 1問1点。選択肢ごとの解説を並べる |
|        | `blank` | 空欄ごとに配点。正答表を並べ、空欄ごとに解説を付ける |
| `question_word` | `No.` / `問題` | 問題の呼び方 |
| `question_layout` | `circle` / `kana` / `paren` | 設問の版面の作り。`circle`＝【No.n】＋⑴⑵⑶⑷、`kana`＝問n＋ア イ ウ …、`paren`＝問n＋(1)〜(5)（B問題は (a)(b) の小問。`pdf/paren.py`） |
| `choices` | `number` / `kana` | 選択肢の記号。`number`＝1..4、`kana`＝ア..ン |

`questions: image` の試験では、設問文はPDFから抽出できない。
設問と選択肢は `manual/<年度>_<区分>_questions.yaml` に書き起こして正典にする（IPA 各試験。
公式の正答記号が書き起こした選択肢に存在するかは全問で自動検算する）。
「どの問題が何ページか」も機械的には求まらないので、表紙の目次を持つ試験は
`manual/pages.yaml` に目視転記する（`format.cover` を置かない試験は省略できる）。
分野は出題元が公表しない試験が多く、`manual/fields.yaml` に問ごとに手で割り当てる。

1冊子に複数の区分が載る試験（ITパスポートの分野、情報セキュリティマネジメントの科目A・B）は、
`sections.<区分>.range`（例 `[1, 12]`）で区分ごとの問番号の範囲を宣言する。エンジンは解答表と設問を
この範囲で切り分け、表紙の問題数ではなく exam.yaml の `count` を区分の問題数に使う。
取得先が同じファイルを指す `sources.kinds` は二重に取得しない。

選択問題（「問17と問18のどちらか」）は両方を正典に載せ、exam.yaml の `sections.<区分>.choose`
（範囲と解答する問数）で宣言する。

`answers: table` の読み取りは、**配点の合計が公表の「配点計」と一致するか**で
検算できる。`extract-answers` はこれを全問で確認し、合わなければ失敗する。

`unit: blank` の試験では `resolve` の対象も変わる。設問文が無い試験では
解説を書く根拠が «自分でページ画像を読んで解いたこと» しかないので、
再解答を `verify/blank_answers.yaml` に残し、公式の標準解答と機械的に突合する。
一致率は問題数ではなく **配点** で見る（空欄ごとに配点が違うため）。

```bash
uv run examkit resolve --pack   # 解答を伏せた再解答パックを出す
uv run examkit resolve          # 再解答と公式正答を突合する
```

第二次検定のように出題形式が根本的に違うものは、同じ試験でも別の slug にする
（`...-1ji` / `...-2ji`）。処理系を共有できないため。

### 過去問を持たない試験 — `kind: syllabus`

クラウド系の認定資格やDS検定のように、**過去問が公表されず公式のシラバス（試験ガイド）しか無い**試験は、
exam.yaml に `kind: syllabus` と書く（既定は過去問あり）。作るのは理論書とオリジナル問題のAnkiカードだけ。

| 項目 | 内容 |
| --- | --- |
| `years` / `sections` / `scoring` | 書かなくてよい（空扱い） |
| `scope` | `own` と書くと «範囲を自分で決めた学習セット»（公式のシラバスに準拠していない）。固定の説明文・試験一覧の表記・比率の見出し（「分野の配分（カード枚数の目安）」）がそれに合わせて変わる。書かなければ公式シラバス準拠として扱う。任意 |
| `fields[].weight` | シラバスが公表する分野の出題比率（%）。トップページに出る。`scope: own` のときはカード枚数の配分。任意 |
| `sources.syllabus` | `[{name, url, retrieved, note}]`。`fetch` が `sources/pdf/` に取得し、取得日つきで `SOURCES.md` を書く |
| `sources.provenance` / `notes` | SOURCES.md の本文。ベンダーの著作権表記を書く |

- `fetch` はシラバスだけを取得する。`extract-answers` / `extract-questions` / `render` / `explanations` は
  «過去問を持たない試験» としてスキップされる（`build --extract` でも失敗しない）。
- `theory` は分野ページの過去問表と解説へのリンクを出さない。`validate` は正典・解説の検査（V001/V002/V114 など）を行わず、
  カードに `source:` があれば V125（ERROR）。`cards` と `resolve`（再解答の突合）は通常どおり。
- 試験一覧には年度の代わりに「過去問なし（シラバス準拠のオリジナル問題）」と出る。
- ベンダーのガイドは再配布不可のことが多い。取得したPDFは `exams/<slug>/sources/.gitignore` でコミットから外す（例: `exams/aws-saa/`）。
- 問題は**すべてオリジナル**。ベンダーの例題・模擬問題は写さない。分野名・タスク名は言い換える。

### 穴埋め問題 — `content/cards/cloze_cards.yaml`

択一が «4つから選ぶ» 練習なのに対し、穴埋めは «白紙から思い出す» 練習。
原稿では空欄を `[[答え]]` と書き、**表面では答えの文字数に合わせた幅の □ の中に `?`**
が出る（`src/examkit/cloze.py`）。箱の幅を答えに合わせるのは、幅が固定だと
「何文字くらいか」という手がかりが消えて、実際に書けるかどうかの練習にならないため。
**答えの文字列は表面に一切出さない**（`\phantom{答え}` で幅を取ると答えがHTMLに残る）。

作るかどうかは exam.yaml の `anki.decks` に `cloze` を挙げるかどうかで決まる。
再解答（手順4-b）では空欄ごとに文字列で突き合わせるので、
**答えは一意に決まる短い語句・数値にすること**（言い換えが効くと検証が成立しない）。

### カードにコードを載せる

カードの本文（`question` `text` `explanation` `note`）に、行頭の ``` で挟んだ範囲を書くと、
字下げ・連続する空白・`**` をそのまま保つコードブロック（`<pre class="code">`）で出る。
ブロックの外は従来どおり空白が1つにまとまる。ブロックの中で `$` を2個使うと数式として扱われ、
`\(` は数式の区切りと衝突するので避ける。穴埋めの `[[答え]]` はブロックの中にも置け、裏面では太字になる。
穴埋め選択の `question` に `[[1, 2]]` のような入れ子のリストを書くと答え入りの空欄と見なされる（V122）ので、`[ [1, 2] ]` と空白を空ける。

## 作業の進め方

作業は **git worktree の feature ブランチ**で行う。`main` の作業ツリーは直接編集しない。
チャットを含む作業ログはすべて `logs/` に残す。

```bash
git worktree add -b feature/<topic> .git-worktree/<topic> main
cd .git-worktree/<topic> && uv sync   # .venv は共有しない（editable install のため）
```

詳しい約束は [CLAUDE.md](CLAUDE.md)。運営方針（ログ・レビュー・校正の進め方）は [docs/operations.md](docs/operations.md)。Claude Code では `/start-work` `/finish-work` がこの手順をなぞる。

## 現状と残課題

- 2026-12-11 時点で `exams/` の38試験すべてについて `reports/<slug>/validate_report.md` が ERROR 0（WARN は ipa-sc・ipa-st の各1件で、いずれも V107＝カードの未エスケープの `&`）。
  2026-11-15 の時点では5試験だった。
- 2026-11-15 に全体を監査し、指摘を issue #1〜#13 にして直した（作業記録
  `logs/work/2026-11-15-audit-fixes.md`）。主なもの:
  PDF抽出で選択肢の文末が消えていた不具合（管工事84肢）、数式を含む太字が Anki で崩れる不具合、
  `--exam` 指定のビルドで試験一覧が欠ける不具合、問題画像が無くても検証が通る抜け。
- 未着手:
  - MathJax が試験ごとに複製されている点、古い解説ページが自動で消えない点
- 2026-11-26 に設備士（空調・衛生）に択一・穴埋めカードを追加し、運営方針を
  `docs/operations.md` に策定した（作業記録 `logs/work/2026-11-26-add-setsubishi-qa.md`）。
  併せてエネ管の公式20式の `vars` を補完した（残る2式は記号を持たない換算式）。
  管工事の公式25式は数値基準の列挙で記号が無いので `vars` の対象外。
  同じ日に、重要度 A の一問一答を出題の形に作り替えて択一・穴埋めを増やした
  （空調 択一142・穴埋め117、衛生 択一131・穴埋め125。元の一問一答の ID は各カードの `source:`）。
- セッション記録は、フックがメインのチェックアウトの `logs/local/`（追跡しない）に保存する。
  公開リポジトリに入れるのは伏せ字にした整形版だけで、作業の締めで feature ブランチの `logs/sessions/` にコピーしてコミットする。
  生ログはコミットしない（CLAUDE.md の 5）。2026-11-26 より前の記録は旧版のフックのもので、伏せてあるのはメールアドレスだけ。

## 出典と利用範囲

各試験の `exams/<slug>/sources/SOURCES.md` を参照。
生成物は個人の学習用で、試験問題そのものの再配布は行わない。

## カードの記号・穴埋め選択・検算

カードの数式に出る記号は、公式集または `symbols:` から意味と単位を引いて裏面に「記号: …」として添える
（解決できなければ V120）。択一に空の `[[]]` を1つ置くと穴埋め選択になり、
計算を含むカードは `calc:` で式を再計算して V121 で検算する。詳細は [CLAUDE.md](CLAUDE.md) の 7。
