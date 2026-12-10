---
title: エージェント設計とオーケストレーション（ループ・サブエージェント・フック・セッション）
order: 1
field: エージェント設計とオーケストレーション
desc: エージェントループと stop_reason・coordinator と subagent の分担・Agent ツールと AgentDefinition・並列起動・前提条件ゲートと引き継ぎ・フック（PreToolUse／PostToolUse）・タスク分解（prompt chaining と動的分解）・resume と fork
---

# エージェント設計とオーケストレーション（ループ・サブエージェント・フック・セッション）

この分野は試験ガイドで **27%**（5分野で最大）。「Claude にどこまで任せ、どこをコードで固定するか」の判断が中心で、API のフィールド名や SDK のオプション名を正確に読めることも前提になる。API のフィールド・ファイル名・製品名は英語のまま書く。

| 試験ガイドのタスク（言い換え） | 節 |
| --- | --- |
| 1.1 自律実行のエージェントループを設計・実装する（`stop_reason`、ツール結果の返し方、モデル主導と固定手順の違い、アンチパターン） | 1・2 |
| 1.2 coordinator と subagent で複数エージェントを組む（hub-and-spoke、分離されたコンテキスト、分解が狭すぎる危険、反復的な見直し） | 3・4 |
| 1.3 subagent の起動・コンテキストの渡し方・生成を設定する（Agent ツール、`allowedTools`、`AgentDefinition`、並列起動、fork） | 5 |
| 1.4 強制と引き継ぎを備えた多段ワークフロー（プログラムによる前提条件、複合依頼の分解、人への構造化ハンドオフ） | 6 |
| 1.5 フックでツール呼び出しを横取りし、データを正規化する（PostToolUse、呼び出し前の遮断、決定的保証とプロンプトの違い） | 7 |
| 1.6 複雑なワークフローのタスク分解戦略（prompt chaining と動的分解、ファイル単位＋横断パス） | 8 |
| 1.7 セッションの状態・再開・fork（`--resume <名前>`、`fork_session`、古いツール結果と新規セッション） | 9 |

---

## 1. エージェントループ（タスク1.1）

**エージェント**は「LLM が環境からのフィードバックを受けながら、ツールを使うループを回すもの」。ループの本体は次の4手。

1. 会話履歴・システムプロンプト・ツール定義を付けて Claude にリクエストする。
2. 応答の `stop_reason` を見る。
3. `"tool_use"` なら、`tool_use` ブロックごとにツールを実行し、結果を `tool_result` として返す。
4. 履歴に追記して手1へ戻る。`"end_turn"` なら終了。

```python
import anthropic

client = anthropic.Anthropic()
messages = [{"role": "user", "content": task}]

while True:
    resp = client.messages.create(
        model=MODEL, max_tokens=4096, tools=TOOLS, messages=messages,
    )
    # 応答の content は加工せず、そのまま assistant メッセージとして積む
    messages.append({"role": "assistant", "content": resp.content})

    if resp.stop_reason != "tool_use":
        break                      # end_turn（ほか max_tokens / refusal などは別処理）

    results = []
    for block in resp.content:
        if block.type == "tool_use":
            try:
                out, is_err = run_tool(block.name, block.input), False
            except Exception as e:
                out, is_err = f"{type(e).__name__}: {e}", True
            results.append({"type": "tool_result", "tool_use_id": block.id,
                            "content": out, "is_error": is_err})
    # tool_result は1つの user メッセージにまとめ、tool_result を先頭に置く
    messages.append({"role": "user", "content": results})
```

### stop_reason の値

| 値 | 意味 | ループでの扱い |
| --- | --- | --- |
| `tool_use` | Claude がツールを呼ぼうとしている | ツールを実行して結果を返し、**継続** |
| `end_turn` | Claude が自然に応答を終えた | **終了**して最終応答を使う |
| `max_tokens` | `max_tokens` に達して途中で切れた | 上限を上げるか続きを求める（完了ではない） |
| `stop_sequence` | 指定した停止文字列が出た | どれが出たか `stop_sequence` を読む |
| `pause_turn` | サーバーツールのループが反復上限に達した | assistant の内容をそのまま送り返して続ける |
| `refusal` | Claude が応答を断った | `stop_details` を読み、代替モデルでの再試行などを検討 |
| `model_context_window_exceeded` | コンテキストの上限に達した | 応答は途中で切れているものとして扱う |

> **ガイドと現行ドキュメントの違い**：試験ガイドは `"tool_use"`（継続）と `"end_turn"`（終了）の2値で説明する。現行の API ドキュメントには上の7値が載っている。本番のループは `tool_use` 以外を一律に「終了」としてよいとは限らない（`pause_turn` は続きがあり、`max_tokens` は未完了）。試験では「継続は `tool_use`、終了は `end_turn`」が基本の答え。

### ツール結果の返し方（形式の決まり）

- `tool_result` の必須項目は `type: "tool_result"` と `tool_use_id`（対応する `tool_use` ブロックの `id`）。`content`（文字列またはブロックの配列）と `is_error`（失敗やおかしな呼び出しのとき `true`）は省略できる。
- **ツールが失敗しても `tool_result` は必ず返す**（`is_error: true` を付けて）。返さないと履歴が不整合になる。
- `tool_result` を含む `user` メッセージは、**直前の assistant メッセージの直後**に置く（間にメッセージを挟めない）。content 配列の中では **`tool_result` を先に、テキストはその後**。順序を破ると 400 エラー。
- 1回の応答に複数の `tool_use` が入ることがある（並列ツール呼び出し）。実行順は呼び出し側が決めてよいが、結果は**1つの user メッセージにまとめて**返す。読み取り専用で独立した処理は並列でよく、副作用や順序依存のあるものは直列にする。
- この履歴の積み上げが「モデルが次の行動を考える材料」になる。Messages API は**ステートレス**で、毎回**会話全体**を送る必要がある。

### モデル主導か、固定の決定木か

| | モデル主導（エージェント） | 事前に決めた手順（ワークフロー） |
| --- | --- | --- |
| 次に何を呼ぶか | 文脈から Claude が決める | コードが決める（if 分岐・固定の順序） |
| 向く課題 | 手数を予測できない、固定経路を書けない、状況で調べる先が変わる | 手順が既知で、毎回同じ段取りで良い |
| 弱点 | コストが高い・誤りが積み上がりうる | 想定外の入力に対応できない |

実運用は両者の組み合わせになる。**「どの順で何を呼ぶか」はモデルに任せ、「絶対に守る条件」だけをコードで固定する**（6・7節）のが、このガイドの一貫した立場。

### 終了判定のアンチパターン

| やってはいけないこと | なぜ |
| --- | --- |
| 応答の自然文を解析して「終わった」と判定する（「完了しました」を探す等） | 言い回しは毎回変わる。終了の合図は構造化された `stop_reason` にある |
| 反復回数の上限を**主たる**終了条件にする | 上限で打ち切ると未完のまま止まる／不要に長く回る。上限は暴走を止める**安全策**で、終了条件ではない |
| assistant のテキストが含まれているかで完了を判断する | Claude は `tool_use` の前に説明文を添えることが多く、テキストがあることは完了の印にならない |

> **引っかけ**：「ループが止まらない」という症状に対して、反復上限を下げる・自然文で終了を検出する、は根本対策ではない。まず `stop_reason` で分岐しているか、`tool_result` を返し忘れていないか、を疑う。

### Agent SDK でのループ

Claude Agent SDK は Claude Code と同じループを埋め込める。自分でループを書かず、`query()` を回すと **ツール実行・結果の返却・次の判断**が SDK の中で進み、メッセージ（`SystemMessage`、`AssistantMessage`、`UserMessage`、`ResultMessage`）がストリームで流れる。ツール呼び出しのない応答が出た時点でループは終わり、最後に `ResultMessage` が届く。

| `ResultMessage.subtype` | 意味 |
| --- | --- |
| `success` | 正常に完了。`result` に最終テキスト |
| `error_max_turns` | `maxTurns`（Python は `max_turns`）に達した |
| `error_max_budget_usd` | `maxBudgetUsd`（`max_budget_usd`）に達した |
| `error_during_execution` | 途中のエラー（リクエストの中断など） |
| `error_max_structured_output_retries` | 構造化出力が再試行の上限内に検証を通らなかった |

`result` を読む前に必ず `subtype` を確認する。`max_turns` は**ターン数**の上限で、ツール呼び出しを伴うターン数に最終のテキストだけのターン1つを足して数える。既定は無制限で、予算の上限も併用するのが本番では安全。

---

## 2. 検証してから返す・失敗を返す（1.1 の補足）

- ツール側の失敗は例外で落とさず、**`is_error: true` と、何が起きたか・次に何を試せるかを書いたメッセージ**で返す。Claude はそれを読んで再呼び出しや方針変更をする。ただし再試行が無限に続かないよう、ループ側で回数を制限する。
- `"failed"` のような中身のないエラーは、Claude に回復の手がかりを与えない（2章で詳しく）。
- ツール入力が不正（必須パラメータの欠落など）の場合、根本対策は**ツール説明の改善**と、`strict: true`（スキーマ厳守）の利用。

---

## 3. coordinator と subagent（タスク1.2）

**hub-and-spoke（ハブ＆スポーク）**：中心の **coordinator（lead）エージェント**が、**subagent** にタスクを配り、結果を受け取って統合する。subagent 同士は直接やり取りせず、**情報の流れ・エラー処理・ルーティングをすべて coordinator が持つ**。

```text
        ユーザー
           │
      coordinator ──→ subagent A（Web 検索）
        ↑   │  ──→ subagent B（文書の分析）
        │   │  ──→ subagent C（統合）
        │   └─→ subagent D（レポート作成）
        └── すべての結果は coordinator に戻る
```

### subagent のコンテキストは分離されている

- subagent は**新しい会話**で始まる。coordinator の会話履歴やツール結果は**自動では引き継がれない**。親から子へ渡るのは、**Agent ツールの `prompt` 文字列**だけ（加えてプロジェクトの CLAUDE.md とツール定義、`AgentDefinition.prompt`）。
- subagent の途中のツール呼び出しや中間結果は subagent の中に留まり、**最終メッセージだけが親に返る**。親の会話では、これは **Agent ツールの `tool_result`** として届く。これが「コンテキストの隔離」の利点で、coordinator のコンテキストが膨らまない。
- subagent が `maxTurns` の上限で止まると、Agent ツールの結果の出力には、**未完であることを示す `partial` の印**が付いて返る（Claude Code v2.1.246 以降）。coordinator は未完と分かるので、resume で続けさせるか、別の方法を選べる。
- 呼び出し間で記憶を共有することもない。必要な事実は**その都度 prompt に書く**。

### coordinator の仕事

| 仕事 | 内容 |
| --- | --- |
| タスク分解 | 依頼を読み、必要な範囲を過不足なく subtask に分ける |
| 委任 | どの subagent に何を頼むか決める（問い合わせの複雑さに応じて起動数を変える） |
| 統合 | 返ってきた結果をまとめ、足りない所を見つける |
| 誤り処理 | subagent の失敗を受け取り、再試行・代替・縮退を判断する |

> **引っかけ**：coordinator が**毎回すべての subagent を固定の順に通す**設計は避ける。単純な問い合わせに全パイプラインを回すのは無駄で、複雑さに応じて選ぶ。

### 分解が狭すぎる危険

広い調査テーマを、coordinator が**一部の領域だけ**に寄せて分解してしまうと、各 subagent が正しく仕事をしても**全体の網羅性が欠ける**。この種の抜けは、subagent の出力ではなく**coordinator が出した subtask の一覧**に現れる。coordinator のプロンプトには、分解の前に主題を構成する下位の領域を書き出し、各 subtask がどの領域を担うかを対応づけてから起動するよう書く。統合のあとには、領域ごとの充足を点検してギャップを見直す。

### 重複を避ける分担と、反復的な見直し

- **範囲を分ける**：subagent ごとに、異なる**サブトピック**や**情報源の種類**を割り当て、同じ内容を何度も調べさせない。
- **反復的な見直しループ**：coordinator が統合結果の**抜け**を評価し、足りない部分に絞った問い合わせで検索・分析の subagent に再委任し、必要に応じて統合を再実行する。網羅できたと判断するまで繰り返す。
- **すべてを coordinator 経由にする**：観測可能性（何が起きたか追える）、一貫したエラー処理、情報の流れの制御のため。

> **〔補足〕**：Anthropic のエンジニアリング記事（マルチエージェントの研究システム）には、「成果物（大きな出力）をファイルシステムに書かせ、軽い参照だけを coordinator に返す」ことで、伝言ゲームによる情報の劣化を減らす方法も出ている。試験ガイドの hub-and-spoke（すべて coordinator 経由）とは強調点が違うが、矛盾ではない。coordinator が参照を握っていれば制御は保てる。試験の答えは hub-and-spoke を基本に考える。

---

## 4. 研究パイプラインでの委任の書き方（1.2・1.3 の補足）

記事が示す、coordinator が subagent に頼むときの要点。

| 要点 | 内容 |
| --- | --- |
| 目的・出力形式・使うツールや情報源・作業の境界を書く | 書かないと、重複作業・抜け・早すぎる終了が起きる |
| 手順ではなく、**目的と品質の基準**を渡す | 手順を細かく縛ると subagent が状況に応じて動けない。何を達成するか、何を「十分」とするかを書く |
| 労力を問い合わせの複雑さに比例させる | 単純な事実確認は1エージェントで少数のツール呼び出し、複雑な調査は多くの subagent |
| 複数のツール呼び出しや subagent を**並列**に出す | 直列より大きく速くなる |

---

## 5. 起動・コンテキスト・生成（タスク1.3）

### Agent ツール（旧称 Task）

- Claude Code・Agent SDK では、subagent は **`Agent` ツール**で起動する。**以前の名前は `Task`**（Claude Code v2.1.63 でリネーム）。現在も `Task` は別名として通る。init メッセージのツール一覧には後方互換のため `Task` と出る。
- coordinator が subagent を呼べるようにするため、**`allowedTools`（Python は `allowed_tools`）に `"Agent"`（旧名 `"Task"`）を含める**。`allowedTools` は「確認なしで実行を許可する」リストなので、含めないと呼び出しが許可の判断に回る（コールバックが無ければ拒否）。

> **ガイドと現行ドキュメントの違い**：試験ガイドは「Task ツール」「`allowedTools` に `"Task"`」と書く。現行ドキュメントはツール名を `Agent` とし、`Task` は別名として残している。**試験では Task、実務の最新資料では Agent**。どちらも同じ仕組みを指すと理解しておく。

### AgentDefinition

`agents` オプション（辞書）で subagent の型を定義する。

| フィールド | 必須 | 内容 |
| --- | --- | --- |
| `description` | 必須 | **いつ使うか**の自然言語の説明。Claude が委任先を選ぶ手がかり |
| `prompt` | 必須 | その subagent のシステムプロンプト（役割・振る舞い） |
| `tools` | 任意 | 使えるツール名の配列。省略すると、subagent が使える全ツールを継承。**挙げただけでは自動許可にはならない** |
| `disallowedTools` | 任意 | 取り除くツール |
| `model` | 任意 | モデルの上書き（`sonnet` などの別名、`inherit` など） |
| `skills`・`memory`・`mcpServers`・`maxTurns`・`background`・`effort`・`permissionMode` など | 任意 | 事前に読み込む skill、ツール数の上限ターン、非同期実行など |

```python
options = ClaudeAgentOptions(
    allowed_tools=["Read", "Grep", "Agent"],
    agents={
        "doc-analyzer": AgentDefinition(
            description="提出された文書を読み、主張と根拠を抜き出す。ウェブ検索はしない。",
            prompt="あなたは文書分析の担当。出力は JSON（claim / evidence / source / page）。",
            tools=["Read", "Grep"],          # 役割に必要な最小のツールだけ
        ),
    },
)
```

- プログラムで定義した subagent は、`.claude/agents/` のファイル定義より**優先**される。ファイル定義どうしで同名があるときは、優先順位の高い場所が勝つ（上から、managed settings、`--agents` フラグ、プロジェクトの `.claude/agents/`、ユーザーの `~/.claude/agents/`、プラグイン）。
- 深さと並行数にも上限がある（深さは既定で3層、環境変数 `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH`。並行数は `CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS`）。subagent のコストも合算される（`maxBudgetUsd` は subagent の支出を含む）。

### 完全な結果を prompt に入れる

統合担当の subagent に渡すのは、**先行の subagent の発見をそのまま（要約しすぎず）prompt に含める**こと。Web 検索の結果、文書の分析結果を直接書き込む。記憶の共有も自動継承も無いので、書かなければ**存在しないもの**として扱われる。

- **内容とメタデータを分けた構造化データ**で渡す（本文／出典 URL／文書名／ページ番号など）。出典を失わずに済む。

```json
{"findings": [
  {"claim": "…", "evidence": "原文の抜粋", "source": {"url": "https://…", "doc": "年次報告書", "page": 14},
   "published": "2025-03"}
]}
```

### 並列起動

coordinator が **1回の応答の中に Agent ツール呼び出しを複数並べる**と、subagent が並列に動く。別々のターンに分けて出すと**直列**になり遅くなる。独立した検索・分析は同一応答でまとめて起動する。

> **引っかけ**：並列にしたいのに「1つ起動して結果を待ち、次を起動」を繰り返すのは直列。ターンを分けない。

### fork

- **セッションの fork**：共通の分析を終えた時点から、**別々の方針を試す**ために履歴を複製して枝分かれさせる（9節）。
- **fork された subagent**：通常の subagent と違い、**親の会話をそっくり継承**する。必要な背景が多すぎて prompt に書けないとき、または同じ出発点から複数の案を並列に試したいときに使う。Claude Code v2.1.302 以降は、Agent ツールを `subagent_type: "fork"` で呼べる。

---

## 6. 強制と引き継ぎ（タスク1.4）

### プログラムによる強制と、プロンプトによる誘導

| | プログラムによる強制（フック・前提条件ゲート） | プロンプトによる誘導 |
| --- | --- | --- |
| 性質 | **決定的**。条件を満たさなければ呼べない | **確率的**。守る確率が高くても 0% の失敗ではない |
| 向く場面 | 本人確認の前に返金しない等、**破ると金銭・法令上の問題になる順序** | 望ましいが、外れても致命的でない手順 |

プロンプトに「必ず先に確認すること」と書き、few-shot を足しても、**失敗率は 0 にならない**。誤りの代償が大きい順序は、コードで強制する。

### 前提条件ゲート

下流のツールを、**前段のステップが完了するまで遮断する**。たとえば、アカウント参照ツール `lookup_account` が検証済みの顧客 ID を返すまで、返金系の `apply_credit` の呼び出しをフックで拒否する。ゲートは、ツール呼び出しの横取り（7節）で実装する。拒否時は、理由を Claude に伝えて、先に実行すべきツールへ誘導する。

```python
verified_customer_ids: set[str] = set()   # 前段が成功したら登録する

async def gate_credit(input_data, tool_use_id, context):
    cid = input_data["tool_input"].get("customer_id")
    if cid not in verified_customer_ids:
        return {"hookSpecificOutput": {
            "hookEventName": input_data["hook_event_name"],
            "permissionDecision": "deny",
            "permissionDecisionReason": "先に lookup_account で本人確認を完了してください。",
        }}
    return {}
```

### 複合依頼の分解

1通の依頼に複数の用件が混ざることがある（返品＋請求の疑問＋住所変更）。

1. 依頼を**独立した用件**に分解する。
2. 用件ごとに**共有のコンテキスト**（顧客 ID、注文の事実）を使い、**並列**で調べる。
3. **統合**して1つの回答にまとめる。

### 人へのエスカレーション（構造化ハンドオフ）

エスカレーション先の担当者は、**会話の記録を見られない**ことが多い。だから引き継ぎは**単独で読めるサマリ**にする。

| 項目 | 例 |
| --- | --- |
| 顧客を特定する情報 | 顧客 ID、本人確認の状態 |
| 原因の分析 | 何が起きたか、どこまで調べたか |
| 金額・事実 | 対象金額、注文番号、日付 |
| 推奨する対応 | 次に何をすべきか |

---

## 7. フックによる横取りとデータの正規化（タスク1.5）

**フック**は、ループの決まった時点で動く**自分のコード**。Agent SDK ではコールバック関数（`options.hooks`）として登録する。フックはアプリのプロセス内で動くので、**コンテキストを消費しない**。

### 主なイベント

| イベント | いつ | 使い方 |
| --- | --- | --- |
| `PreToolUse` | ツール実行の**前** | 入力の検証、**ブロック**、入力の書き換え |
| `PostToolUse` | ツール実行の**後** | 結果の正規化・追記、監査 |
| `PostToolUseFailure` | ツールの失敗後 | 失敗の記録・処理 |
| `UserPromptSubmit` | プロンプト送信時 | 文脈の追加 |
| `Stop` | メインの Claude Code エージェントが応答を終えたとき（ユーザーの中断では動かない。API エラーは `StopFailure`） | 終了コード2で、止まらず作業を続けさせる（Claude Code のフック）。subagent が終えたときは `SubagentStop` |
| `SubagentStart` / `SubagentStop` | subagent の開始・終了 | 並列タスクの追跡と集約 |
| `PreCompact` | コンテキストの圧縮前 | 全文の退避 |
| `PermissionRequest` | 許可の判断が要るとき | 独自の許可処理 |

TypeScript SDK にはさらに多くのイベントがあり、Python SDK では未対応のものがある。

### コールバックの形と返り値

```python
from claude_agent_sdk import ClaudeAgentOptions, HookMatcher

async def cap_credit(input_data, tool_use_id, context):
    amount = input_data["tool_input"].get("amount", 0)
    if amount > 500:                               # 閾値は業務ルール
        return {"hookSpecificOutput": {
            "hookEventName": input_data["hook_event_name"],
            "permissionDecision": "deny",
            "permissionDecisionReason": "上限超過。escalate_to_agent で人に引き継ぐこと。",
        }}
    return {}                                       # 判断なし → 通常の許可フローへ

options = ClaudeAgentOptions(hooks={
    "PreToolUse": [HookMatcher(matcher="mcp__billing__apply_credit", hooks=[cap_credit])],
})
```

- `matcher` は**ツール名**に対して照合する。MCP ツールの名前は `mcp__<サーバー名>__<ツール名>`。`Write|Edit` のように複数も指定できる。matcher を省略すると、そのイベントの全件に動く。
- `PreToolUse` の返り値：`permissionDecision` に `"allow"` / `"deny"` / `"ask"` / `"defer"`、`permissionDecisionReason`（Claude への理由）、`updatedInput`（入力の書き換え）。`{}` を返せば判断なしで通常の許可フローになる。
- `PostToolUse` の返り値：`additionalContext`（結果に情報を追記）、**`updatedToolOutput`（Claude が見る結果を置き換える）**。組み込みツールも MCP ツールも対象。古い `updatedMCPToolOutput` は MCP ツール専用。MCP ツールに返す値は文字列か content ブロックの配列。
- 共通：`continue`（エージェントを続けるか）、`systemMessage`（ユーザーへの表示）。
- コールバックが**例外を出す・不正な出力を返す**と、既定ではその操作は**そのまま進む**。ブロックしたいなら matcher に `onFailure: "block"`（Python は `on_failure`）を付ける。ガード用のフックで例外を握りつぶして `{}` を返すと、ガードが効かない。
- `PostToolUse` は**ツールがすでに走った後**。結果の見え方は変えられるが、副作用は取り消せない。**止めたいなら `PreToolUse`**。

**ツール結果の正規化**の例：タイムスタンプが Unix 秒・ISO 8601・独自形式、状態が数値コード・文字列、のように MCP ツールごとに揃わない場合、`PostToolUse` で共通の形（ISO 8601、状態名の文字列）に直してからモデルに見せる。モデルに「3種類の日付形式を読み分けさせる」より安全で、トークンも減る。

```python
async def normalize_dates(input_data, tool_use_id, context):
    raw = input_data["tool_response"]               # ツールの出力
    text = to_iso8601_everywhere(raw)               # 自前の変換
    return {"hookSpecificOutput": {
        "hookEventName": "PostToolUse",
        "updatedToolOutput": [{"type": "text", "text": text}],   # MCP ツールの場合
    }}
```

### Claude Code の（シェルコマンド）フック

設定ファイル（`~/.claude/settings.json`、`.claude/settings.json`、`.claude/settings.local.json`）に書くシェルコマンドのフックでは、**終了コード 2 が「ブロック」**を意味する（stderr が理由になる）。終了コード 0 は成功（JSON を出力して詳細な制御もできる）、それ以外のコードは非ブロックのエラー。

### CLAUDE.md とフックの違い

> **引っかけ**：CLAUDE.md の指示は**コンテキスト（確率的）**であって、強制される設定ではない。「ある操作を何があっても止める」なら、**PreToolUse フック**を使う。

---

## 8. タスク分解の戦略（タスク1.6）

| 方式 | 内容 | 向く場面 |
| --- | --- | --- |
| **prompt chaining**（固定の連鎖） | 決まった順の複数ステップ。各ステップの出力が次の入力。途中に検査（ゲート）を置ける | 手順が予測できる複数観点のレビュー |
| **動的な分解**（適応型） | 途中で見つけたことから、次の subtask を作る | 範囲が広く、何が見つかるか分からない調査 |

- **コードレビューの分け方**：大きな変更をまとめて1回で読ませると、見る深さが揃わなくなる。**ファイルごとの局所分析パス**を回し、そのあとに**ファイル間の統合パス**（データの流れ・インターフェースの整合）を別に回す。
- **動的分解の手順**（例：古いコードベースに網羅的なテストを足す）：①まず構造を把握する、②影響の大きい領域を特定する、③**優先順位つきの計画**を作る、④依存関係が見つかるたびに計画を更新する。最初から全部の手順を固定しない。

> **〔補足〕**：Anthropic の記事（Building effective agents）は、この対比を workflow（prompt chaining・routing・parallelization・orchestrator-workers・evaluator-optimizer）と agent の整理で説明している。orchestrator-workers は、subtask が事前に決まらず、入力に応じて orchestrator が決める点で並列化と違う。

---

## 9. セッションの状態・再開・fork（タスク1.7）

| 操作 | 内容 |
| --- | --- |
| **continue** | 現在のディレクトリの**直近のセッション**を続ける（ID 不要）。SDK では `continue_conversation=True`（Python）／`continue: true`（TypeScript）。CLI は `--continue` / `-c` |
| **resume** | **特定のセッション**を ID または**名前**で続ける。SDK は `resume=<session_id>`。CLI は `--resume <名前または ID>` / `-r` |
| **fork** | 元の履歴を**複製した新しいセッション**を作る。元は変わらない。SDK は `fork_session=True`（TypeScript は `forkSession: true`）、CLI は `--resume … --fork-session` |

- セッション名は `claude -n "my-feature-work"`（`--name`）か、セッション中の `/rename` で付ける。あとで `claude --resume my-feature-work` と名前で再開できる。
- セッション ID は `ResultMessage.session_id`（成功でも失敗でも付く）から読む。
- セッション履歴は**ローカルのファイル**（`~/.claude/projects/<エンコードしたcwd>/<session-id>.jsonl`）。別ホストで再開するには、ファイルを移すか `SessionStore` アダプタを使う。

### 再開か、新規＋要約か

| 状況 | 選ぶ方法 |
| --- | --- |
| 以前の文脈がほぼ有効 | **resume** |
| 以前のツール結果が**古くなった**（コードが変わった等） | **新しいセッション**に、構造化した**要約を注入**して始める |
| 同じ分析から2つの方針を比べたい | **fork** |

ツール結果は履歴に固定される。ファイルが変わった後に resume すると、**モデルは古い内容を前提に話し続ける**危険がある。やむなく resume するなら、**どのファイルがどう変わったかを明示して知らせ**、全体の再探索ではなく**変更箇所に絞った再分析**をさせる。SDK のドキュメントも、結果を取り出して**新しいセッションの prompt に渡す**方が堅牢なことが多いと述べている。

> **引っかけ**：fork は「やり直し」ではなく**分岐**。元のセッションは変わらず、2本の独立した履歴になる。

---

## 10. 判断の型（まとめ）

| 状況 | まず疑う答え |
| --- | --- |
| ループをいつ止めるか | **`stop_reason`**（継続は `tool_use`、終了は `end_turn`）。自然文の解析や回数上限を主にしない |
| 返金前に本人確認を必ず通したい | **プログラムによる前提条件（フック）**。プロンプトだけでは確率的 |
| 金額が閾値を超えたら人に回したい | **PreToolUse フックで拒否**し、エスカレーションへ誘導 |
| ツールごとに日付・状態の形式がばらばら | **PostToolUse で正規化** |
| subagent が前の調査結果を知らない | prompt に**完全な結果を明示**して渡す（自動継承はされない） |
| 検索と分析を同時に走らせたい | **同一応答に Agent 呼び出しを複数**出す |
| 広い調査で一部の領域が丸ごと抜けた | **coordinator の分解**を見直す（subagent の失敗ではない） |
| 変更が大きいレビューで見落としが出る | **ファイル単位＋横断パス**に分ける |
| 範囲が読めない探索タスク | 動的な分解（構造の把握 → 優先順位 → 更新） |
| コードが変わった後のセッション | 新規＋構造化要約、または変更点を明示して resume |
| 2案を同じ分析から比べたい | **fork** |

---

## 11. 事実 → 出典（この章で確認したもの）

| 事実 | 出典 |
| --- | --- |
| `stop_reason` の値と意味、`tool_use` で継続 | https://platform.claude.com/docs/en/build-with-claude/handling-stop-reasons |
| `tool_result` の形式・順序・`is_error`、並列のとき1つの user メッセージ | https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls ・ https://platform.claude.com/docs/en/agents-and-tools/tool-use/parallel-tool-use |
| Messages API はステートレス（毎回全履歴を送る） | https://platform.claude.com/docs/en/build-with-claude/working-with-messages |
| Agent SDK のループ、`ResultMessage.subtype`、`max_turns`／`max_budget_usd` | https://platform.claude.com/docs/en/agent-sdk/agent-loop |
| subagent の隔離（最終メッセージだけが返る）、`partial` の印、同名の定義の優先順位、`AgentDefinition` の項目、`Agent` ツール（旧 `Task`）、深さ・並行数の上限 | https://platform.claude.com/docs/en/agent-sdk/subagents ・ https://code.claude.com/docs/en/sub-agents |
| フックのイベント、`permissionDecision`、`updatedInput`、`updatedToolOutput`、`onFailure` | https://platform.claude.com/docs/en/agent-sdk/hooks ・ https://code.claude.com/docs/en/hooks |
| シェルフックの終了コード 2 でブロック | https://code.claude.com/docs/en/hooks |
| `resume`／`continue`／`fork_session`、セッションの保存場所 | https://platform.claude.com/docs/en/agent-sdk/sessions |
| CLI の `--resume`・`--name`・`--fork-session`・`--continue` | https://code.claude.com/docs/en/cli-reference |
| workflow と agent の整理（prompt chaining 等） | https://www.anthropic.com/research/building-effective-agents |
| 委任の書き方・労力の調整・並列化・成果物のファイル化 | https://www.anthropic.com/research/multi-agent-research-system |

〔補足〕：ガイドの「分解が狭すぎる」「coordinator が全 subagent を固定で通さない」の根拠は試験ガイドの記述で、公式ドキュメントに同じ趣旨の一文は見つからなかった（設計上の原則として扱う）。
