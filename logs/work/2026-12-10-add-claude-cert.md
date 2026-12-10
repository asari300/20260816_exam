# add-claude-cert

- 日付: 2026-12-10 / ブランチ: feature/add-claude-cert / 対象: claude-cca-foundations（Claude Certified Architect – Foundations、CCAR-F）
- 依頼: `kind: syllabus` の新試験として、試験ガイドの5分野ごとに理論1章と、択一・穴埋めカードを足す。

## 決めたこと

- **取得元**: 試験ガイドは認証ページ（skilljar）から辿れる公開 S3 の PDF。ログイン不要で、保存済みのものと同一だった。
  © Anthropic なので `sources/.gitignore` で `pdf/` を除外し、理論は言い換えで書いた。
- **例題は使わない**: ガイド付録の例題は写しも言い換えもしない。カードは公式ドキュメントで確認した事実からオリジナルで作った。
- **ガイドと現行ドキュメントが食い違う箇所は両論併記**: Task／Agent ツール名、`tool_choice` の any／tool が一部の新モデルで 400、
  `allowed-tools` は制限ではなく事前承認、commands の skills への統合、構造化出力の方式、`stop_reason` の値、バッチの SLA、
  few-shot の数（ガイド 2〜4／公式 3〜5）、「lost in the middle」と context rot、`--bare` は CLAUDE.md を読まない。
- **〔補足〕**: 公式ドキュメントで確認できなかった一般的な設計原則（エスカレーション基準、層別サンプリング、確信度の較正など）は
  理論書に〔補足〕と明記し、カードの根拠には使わない。
- **受験資格**: 公式ページが示す現状（Claude Partner Network の所属者のみ）を exam.yaml と README に明記した。料金・モデル名は載せない。
- **公式デッキ・理論デッキ**: 計算式が無いので `formulas.yaml` は空（gcp-ace と同じ）。

## やったこと

- `exams/claude-cca-foundations/exam.yaml`、`sources/`、`content/theory/01〜05`（約 23〜35 KB）、`formulas.yaml`、`anki-import.md`、
  `content/cards/mcq_cards.yaml`、`cloze_cards.yaml`。README の一覧に1行追加。
- 理論書に載せた例の題材は、ガイドの例題と重ならないものに差し替えた。

## 検証

- `examkit fetch / theory / cards / validate`（`build` は使わない）。cards（初版）: 択一 45・穴埋め 26。
- validate: ERROR 0 / WARN 0。
- 生成物（site / dist / reports）は、依頼によりこのブランチには入れていない（統合側で `build` して作り直す）。

## 残したこと

- 再解答（resolve）の記録は未作成（`verify/` は空）。
- 〔補足〕の項目は、公式ドキュメントで裏が取れたら本文とカードに昇格できる。
- 現行ドキュメントの変化が速い項目（モデルごとの `tool_choice` 制約、beta 機能）は、受験前に再確認が要る。

## カードの拡充（穴埋め125・穴埋め選択125）

- **配分**: 分野の比率 27/18/20/20/15 に比例させ、穴埋め・穴埋め選択とも 34/22/25/25/19 枚（計125）。
  ID は `Z-<AGENT|TOOL|CODE|PROMPT|CTX>-NNN`、`S-…-NNN`。既存の ID はすでにこの形式で、番号を詰め直した（公開前）。
- **既存カードの見直し**: 試験ガイドと現行ドキュメントで食い違う点を避けた。
  few-shot の例の数（Z-PROMPT-003 / S-PROMPT-002）、skill の `allowed-tools`（S-CODE-006）、`clear_tool_uses_20250919`（Z/S-CTX）は削除して別の内容に置き換えた。
  Agent ツールは「Agent（旧称 Task）」と書き、`[[Agent|Task]]` で両方を受ける。`tool_choice` の any/tool は「対応するモデルの場合」と明記。
  答えが説明的な句だった Z-TOOL-005（成功の空の結果）は、単語の答えに直した。解説は各選択肢の誤りの理由を書く形に広げた。
- **作り方**: 択一ごとの正答位置を A〜D に均等に振るため、生成スクリプトで位置を割り当てた（原稿は完成した YAML を直接コミット）。
  数値の選択肢（50%、400/401/429/529）は昇順に固定。
- **シナリオ形式**: 穴埋め選択のうち約半数は「失敗が起きている。最初に直すのは[[]]」型の設計上の状況。
  ガイドの例題12問と同じ状況（get_customer の飛ばし、/review の置き場所、microservices の plan mode など）は避け、同じ原則を別の状況で問う。
- **使わなかった記述**: 理論書で〔補足〕とされたもの（lost in the middle、エスカレーションの3基準、層別サンプリング、確信度の較正、
  `calculated_total` などの名前、入出力例の 2〜3 個、`errorCategory`・`isRetryable` の名前）。
  `${VAR}` の記法は `$` を含むので、環境変数の参照とだけ書いた。
- **事実の確認**: CLAUDE.md の @import は最大4段・1ファイル200行未満（code.claude.com/docs/en/memory）、
  バッチは50%・10万件か256MB・24時間・29日・custom_id の形式（platform.claude.com/docs/en/build-with-claude/batch-processing）。理論書と一致していた。理論書の誤りは見つからなかった。

## 検証（カード拡充後）

- `examkit cards`: 択一125・穴埋め125・合計250。`examkit validate`: ERROR 0 / WARN 0。
- 再解答（resolve）は未実施。`verify/` は空で、250枚とも再解答待ち。

## 残したこと（追記）

- 再解答の記録と、その不一致の裁定。
- 生成物（site / dist / reports）は統合側で作る。

## 再解答と、公式の例題との距離の見直し

### 再解答（verify/ を新設）
- 独立した解き手が答えを伏せたパックを解いた結果を、そのまま `verify/cloze_answers.yaml` `verify/mcq_answers.yaml` に写した（穴埋め125・穴埋め選択125）。
- 初回の突合: 穴埋め選択 125/125 一致。穴埋め 138/147 か所一致、不一致9。
- 不一致9件の扱い（a=カードを直す、b=別名を宣言、c=再解答の誤りとして裁定）:
  - Z-AGENT-034 b: `[[prompt chaining|プロンプトチェーン]]`（英語名とカタカナ名の両方が使われる）。
  - Z-TOOL-005 a: 答えが「成功」だと「空」とも言える。isError の値（false / true）を問う形に直した。
  - Z-TOOL-009 a: Streamable HTTP と http で割れた。`claude mcp add --transport` に渡す値（http / stdio）を問う形に直した。
  - Z-CODE-002 c: @import の再帰は最大4段（https://code.claude.com/docs/en/memory に four hops）。再解答の5は誤り。`adjudicated:` に理由付きで記録。
  - Z-CODE-007 b: `.claude/CLAUDE.md` と `./.claude/CLAUDE.md` は同じ場所の2通りの書き方。別名として宣言。
  - Z-CODE-023 b: `anthropics/claude-code-action` と `claude-code-action`（組織名付きか否か）。別名として宣言。
  - Z-CTX-011 a / Z-CTX-012 a: 「出力」「切り詰め」のような一般語で答えが割れた。数値と名前で決まる事実（フック出力の上限 10000 文字、MCP 出力の既定上限 25000 トークンと MAX_MCP_OUTPUT_TOKENS）に差し替えた。
  - Z-CTX-016 a: subagent か Explore か決まらない。「組み込みの探索用 subagent」と書き、Explore を問う形にした。
- 一致していても一般語で答えが割れうるとして指示された24枚の判断:
  - 差し替え（数値・名前・固定の語に）: Z-AGENT-017（tool_result）、Z-AGENT-022（プロジェクト側の .claude/agents/）、Z-AGENT-030（コマンドフックの既定 timeout 600秒）、
    Z-TOOL-021（ツール名は最大128文字）、Z-TOOL-022（未知のツール名は -32602）、Z-CODE-011（.claude/CLAUDE.md と同じ優先度）、Z-CODE-017（~/.claude/skills/ の側）、
    Z-PROMPT-010（strict ツール20個・任意パラメータ24個）、Z-PROMPT-012（1バッチ 100000件・256MB）、Z-PROMPT-013（長い資料は先頭）、Z-PROMPT-014（document_content と source）、
    Z-PROMPT-016（relevant・diverse・structured）、Z-PROMPT-018（バッチ結果は29日）、Z-PROMPT-024（few-shot は3〜5個）、
    Z-CTX-004（output_config の format）、Z-CTX-014（MEMORY.md は先頭200行）。
  - 変えずに残した: Z-PROMPT-009（「400」は固定の数値）、Z-CTX-006（ケースファクトは試験ガイドの固有の用語）。
  - 別名か文言の補強のみ: Z-CTX-017（`[[スクラッチパッド|scratchpad]]`）、Z-PROMPT-007（「oneOf の代わりに」と書き、anyOf に決める）、Z-CODE-007 前述。
  - 事実を公式ドキュメントで確認し、変更なし: Z-TOOL-015 / S-TOOL-015（tool search は既定で有効。起動時はツール名とサーバーの instructions だけ）、
    Z-CODE-013（InstructionsLoaded）、Z-CODE-015（agent）、Z-CODE-016（disable-model-invocation）、Z-AGENT-028（onFailure: block）、
    Z-CTX-004 / S-CTX-005（citations と output_config.format の併用は 400）。
- 書き直した（再解答の記録を消し、新しい解き手に回す）: 穴埋め 23枚（Z-AGENT-017 Z-AGENT-022 Z-AGENT-030 Z-TOOL-005 Z-TOOL-009 Z-TOOL-021 Z-TOOL-022 Z-CODE-011 Z-CODE-017 Z-CODE-025
  Z-PROMPT-010 Z-PROMPT-012 Z-PROMPT-013 Z-PROMPT-014 Z-PROMPT-016 Z-PROMPT-018 Z-PROMPT-024 Z-CTX-004 Z-CTX-011 Z-CTX-012 Z-CTX-013 Z-CTX-014 Z-CTX-016）と、
  穴埋め選択 10枚（S-AGENT-007 S-AGENT-016 S-TOOL-002 S-TOOL-009 S-TOOL-011 S-CODE-004 S-CODE-007 S-CODE-009 S-CTX-009 S-CTX-011）。
- 突合後（書き直し分は未解答）: 穴埋め選択 115/115 一致・未解答10、穴埋め 122/123 か所一致＋裁定済み1・未解決0・未解答23問。

### 公式の例題との距離
- 試験ガイドの例題12問と、原稿の穴埋め125・穴埋め選択125、理論書の例を突き合わせた。基準は「状況の構造と、正解・誤答の論理の両方が同じ」なら、題材が違っても差し替える。
  原則を平易に問う（用語・値を問う）ものは残した。例題の文面は、このリポジトリのどこにも書いていない。
- 差し替えた穴埋め選択（同じ原則を別の角度か、同じ分野の別のタスク項目に移した）:
  - S-AGENT-007（前提条件を満たさない呼び出しをフックで止める）→ 実行された呼び出しを PostToolUse フックで監査ログに残す（何を記録するか、の角度）。
  - S-AGENT-016（subagent は成功しているのに領域が抜けた）→ 抜けを見つけた後の反復的な見直し（再委任）。
  - S-TOOL-002（似た2ツールの取り違え）→ 形式に敏感な入力に input_examples を足す。
  - S-TOOL-011（説明が1行のツールが選ばれない）→ tool search で起動時に読み込まれるサーバーの instructions。
  - S-TOOL-009（役割外のツールの絞り込みと軽い例外）→ allowedTools のワイルドカード mcp__github__*。
  - S-CODE-004（散らばったファイル種別に paths のグロブ）→ ユーザー階層の ~/.claude/rules/。
  - S-CODE-007（複数サービスにまたがる変更は plan mode）→ plan mode の起動の指定（--permission-mode plan）。
  - S-CODE-009（CI が入力待ちで固まる→ -p）→ CI の費用とターン数の上限（--max-turns）。
  - S-CTX-009（失敗を構造化して返す）→ 自動メモリ（MEMORY.md）の位置づけ。
  - S-CTX-011（一時的な失敗は局所で再試行してから上げる）→ memory tool の操作を実行するのはクライアント側。
- 差し替えた穴埋め: Z-CODE-025（散らばった .tf のグロブ）→ paths のパターンの書き分け（/*.md と *.md）、Z-CTX-013（失敗の文脈に含める4項目）→ maxTurns で止まった subagent の出力に付く partial の印。
- 残したもの（判断）: S-CODE-001（規約が新メンバーに効かない原因）は、置き場所の階層を診断する問いで、誤答も CLAUDE.md の置き場所どうし。例題の「コマンドの置き場所」とは対象も誤答の論理も違う。
  S-PROMPT-008・S-PROMPT-016・Z-PROMPT-019・Z-CODE-005・Z-TOOL-005 系は、同じ事実を平易に問うだけなので残した。
- 理論書の例を言い換えた: 01章（分解が狭すぎる例を、領域の書き出しと対応づけの説明に）、02章（verify_fact の例、lookup_order の名前）、
  03章（paths の例を SQL のマイグレーションに、plan mode の例を認証方式の入れ替えに）、04章（バッチか同期かの例を、チャット応答に）。

### 検証
- `examkit cards`: 択一125・穴埋め125・合計250。`examkit validate`: ERROR 0 / WARN 0。`examkit theory`: 6ページ。
- 確認した公式ドキュメント: code.claude.com/docs/en/memory, /skills, /mcp, /hooks, /sub-agents, /cli-reference, /agent-sdk/subagents, /agent-sdk/hooks, /agent-sdk/mcp、
  platform.claude.com/docs/en/build-with-claude/structured-outputs, /batch-processing, /prompt-engineering/claude-prompting-best-practices、
  platform.claude.com/docs/en/agents-and-tools/tool-use/define-tools, /memory-tool、modelcontextprotocol.io/specification/2025-06-18/server/tools。

### 残したこと
- 書き直した33枚は、新しい解き手での再解答がまだ（突合の「未解答」）。
- 書き直したカードの一部の事実（フック出力の上限、MCP の出力上限、ツール名の長さ、バッチの上限と保持期間、MEMORY.md の読み込み量など）は理論書に載っていない。理論書への追記は未実施。

## 恣意的な上限・個数の穴埋めを、設計を決める事実に差し替え（追補）

- 依頼: 上限値・文字数・日数だけを問うカード（学習者に得るものが無く、試験ガイドも問わない）を、ガイドのタスク項目が問う「フィールド・値・フラグ・ファイル名・イベント名・名前のあるパターン」に替える。
- 差し替えの前に、既存の250枚が問う内容を洗い出し、重複を避けた（例：tool_choice の any/auto/tool、stop_reason、PreToolUse の deny、.mcp.json と各スコープ、custom_id、null と other、独立レビュー、局所＋統合パスは既に別のカードがある）。
- 差し替えた13枚（同じ ID）。恣意的な数値のカードは指示の10枚に、デッキ全体を見直して見つけた3枚（Z-CODE-002 の4段、Z-CODE-009 の200行、Z-PROMPT-009 の 400）を足した。
  Z-AGENT-030（コマンドフックの timeout 600 秒）→ PostToolUseFailure。Z-TOOL-021（ツール名の長さ）→ Read と Bash。Z-TOOL-022（-32602）→ Grep の出力モード。
  Z-PROMPT-009（400）→ enum の unclear。Z-PROMPT-010（20/24）→ 課金されるのは succeeded だけ。Z-PROMPT-012（10万件）→ バッチ内で共通の cache_control。
  Z-PROMPT-018（29日）→ バッチで使えない stream。Z-PROMPT-024（3〜5個。ガイドと公式で数が違う点は避ける）→ バッチのリクエストの params。
  Z-CTX-011（10000文字）→ ツールの response_format。Z-CTX-012（25000トークン）→ Stop フック。Z-CTX-014（200行）→ カバレッジの注記。
  Z-CODE-002（4段）→ skill の user-invocable。Z-CODE-009（200行）→ skill の disallowed-tools。Z-CODE-002 の裁定（4段）は不要になったので消した。
- 確認した公式の記述: PostToolUseFailure（code.claude.com/docs/en/agent-sdk/hooks）、バッチの errored/canceled/expired は課金されない・stream: true 不可・同じ cache_control・params
  （platform.claude.com/docs/en/build-with-claude/batch-processing）、Grep の既定が files_with_matches（code.claude.com/docs/en/tools-reference）、
  user-invocable・disallowed-tools（code.claude.com/docs/en/skills）、response_format（anthropic.com/research/writing-tools-for-agents）。
- 理論書に足した記述（書き直したカードの根拠）: 01章に subagent の最終メッセージは Agent ツールの tool_result・maxTurns で止まると partial の印・同名の subagent の優先順位、
  02章に `claude mcp add --transport`、03章に ~/.claude/rules/ の効く範囲と user-invocable の出典、04章にバッチの params・課金は succeeded だけ・stream 不可・共通の cache_control、
  長い資料の渡し方（先頭に置く、document_content と source）、05章に partial の印と Stop フック。
- 検証: resolve 未解決 0（書き直し分は未解答 穴埋め26問・穴埋め選択10問）、cards 250、validate ERROR 0 / WARN 0、theory 6ページ。
- 残したこと: 書き直し36枚（穴埋め26・穴埋め選択10）は新しい解き手での再解答がまだ。

## 2回目の再解答の後の小修正

- Z-CODE-017: 解き手は「個人」と答えた。設問は場所を問うておらず同じ側を指すので、`[[~/.claude/skills/|個人|個人用]]` と別表記を宣言。記録した答えは残した。
- Z-CODE-025: 公式（code.claude.com/docs/en/memory のパスの表）は `*.md` がベースディレクトリ以下のどこの .md にも、`/*.md` が直下だけに一致する。原稿は正しいが空欄2が `**/*.md` も通すので、`*.md` は設問文で示し、直下に限るパターンだけを問う空欄1つに書き直した。記録した答えは消した。
- Z-PROMPT-009: 「英語の［］のような値」は unclear/unknown/other などに割れるので、同じ課題（推測で埋めさせないスキーマ設計）を `required` のキーワードを問う形に差し替え。理論書の根拠は 04章のスキーマ設計の表（〔補足〕ではない）に `required` に入れない旨を足した。null・other のカードとは問うものが違う。記録した答えは消した。
- Z-CTX-012: 公式（code.claude.com/docs/en/hooks）の記述は Stop が「When Claude finishes responding」、終了コード2で「Prevents Claude from stopping, continues the conversation」。クラッシュからの回復や状態保存の記述は無いので、カードと理論書（01章のフックの表、05章のクラッシュからの回復の行）から削り、公式にある記述だけにした。答えは Stop のまま、イベント名を問う点も同じなので記録した答えは残した。
- 追記（同日）: Z-PROMPT-009 は表面に出るのは text だけなので、ヒント「JSON Schema のキーワード」を本文に入れ、note は削った（必須は別表記にしない）。Z-CTX-012 は設問が変わったので記録した答えを消し、書き直した扱いにした。公式の Stop の節（code.claude.com/docs/en/hooks.md）を読み直し、「Runs when the main Claude Code agent has finished responding. Does not run if the stoppage occurred due to a user interrupt. API errors fire StopFailure instead.」「`decision` "block" prevents Claude from stopping」「exit code 2 ... sends Claude back to keep working」「SubagentStop: Runs when a Claude Code subagent has finished responding」と合わせて、本文を「メインのエージェント」「subagent は SubagentStop」に直し、理論書の表も同じにした。
- 検証: resolve 一致 125/125・穴埋め 147/147 か所・未解決 0・未解答 3 問（Z-CODE-025, Z-CTX-012, Z-PROMPT-009）、cards 250、validate ERROR 0 / WARN 0。
- Z-CTX-012 の最後の直し: 表面に SubagentStop と書くと答えの Stop が絞れるので、括弧を「subagent が終えたときには別のイベントが動く」にし、SubagentStop の名前は裏面の note に移した。

## 3回目の再解答と完成（最終）

- 書き直した Z-CODE-025・Z-PROMPT-009・Z-CTX-012 の3問を、別の解き手が答えを伏せたパックで解き直した。
  答えは `/*.md`・`required`・`Stop` で、カードの答えと全問一致（Z-CODE-025 は `./*.md` も考えられる設問だったが、解き手は原稿どおり `/*.md` を選んだ）。
  `verify/cloze_answers.yaml` に答えをそのまま写した。裁定は書いていない。
- 最終の突合: 択一 125/125（裁定0）、穴埋め 150/150 か所一致（裁定0）、未解決0・未解答0。
- cards: 択一125・穴埋め125・合計250。validate: ERROR 0 / WARN 0。
- README の一覧の行を「完成」の書き方（databricks-dea と同じ形）に直した。受験できるのは Claude Partner Network の所属者のみ、の注記は残した。
  「現状と残課題」の23試験・「未解決の不一致は0」は、この試験を含めて正しいことを確認した。
- 残したこと（最終）: 再解答は完了。生成物（site / dist / reports）はこのブランチに入れない方針のまま（統合側で `build`）。
  理論書の〔補足〕の昇格と、変化の速い項目（モデルごとの `tool_choice` 制約、beta 機能）の受験前の再確認は積み残し。
