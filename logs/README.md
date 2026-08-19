# logs — 作業とセッションの記録

このリポジトリでの作業は**すべて記録を残す**。方針は [../CLAUDE.md](../CLAUDE.md) の「5. ログはすべて残す」。

```text
logs/
├── sessions/                       Claude Code のセッション記録（自動）
│   ├── <日付>-<セッションID>.md      読むための整形版
│   └── raw/
│       └── <日付>-<セッションID>.jsonl.gz  完全な生ログ（圧縮）
└── work/                           作業記録（手動・作業ごとに1枚）
    └── <日付>-<topic>.md
```

## sessions/ — 自動

`.claude/settings.json` の `Stop` / `SessionEnd` フックが
[../.claude/hooks/save_session_log.py](../.claude/hooks/save_session_log.py) を呼んで書き出す。
毎ターン上書きされるので、セッションが途中で落ちても直前までが残る。

- `.md` は読むための整形版。ツール結果と思考は先頭だけに切り詰めてある。
- `raw/*.jsonl.gz` が**完全な記録**。`gunzip -c <file> | jq` で全文を辿れる。

生ログは1セッションで数MB〜十数MBになる。圧縮して置いているが、
リポジトリが重くなってきたら古い `raw/` だけを別途アーカイブすること
（`.md` は残す）。**勝手に消さない。**

## work/ — 手動

セッション記録が「何が起きたか」の全量なのに対して、
こちらは**「何を決めたか」**を残すためのもの。作業（＝1つの feature ブランチ）につき1枚。

雛形は [work/_TEMPLATE.md](work/_TEMPLATE.md)。

## 検証の記録

生成物の検証結果は `logs/` ではなく `reports/<slug>/` に出る（`examkit validate` / `resolve`）。
生成物だがコミットする — 検証を通した証跡なので。
