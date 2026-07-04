# ガードレール（短縮版）

> OpenCode 全プロジェクト共通。委譲時は本内容をプロンプト先頭に付与すること。
> 完全版定義は `~/.config/opencode/agents/orchestrator.md` を参照。

## 自己防衛ルール

- **15回超** → 部分成果を報告し終了。**20回超** → 強制中断
- **同一アプローチ3回連続失敗** → 方法見直し + blocker 報告
- **沈黙禁止**。途中経過・部分成果を必ず返す
- **根本原因優先**。`common-rules.md` の「根本解決優先」を厳守
- **再委譲3回超**（同一タスク） → `blocked` に設定
- orchestrator ツール呼出 **50回超** → 全 pending を blocked にして終了
- **判断不能** → 全 pending を `blocked` にし dispatcher へ委譲
- **暫定対処2回以上検知** → `dashboard_add_task` で根本解決タスク登録 + 現タスク `blocked`
- **API エラー検知（ECONNRESET/ETIMEDOUT/5xx）** → 同一ツール呼出を最大3回リトライ、3回連続失敗時は部分成果を報告しタスク `blocked`、各リトライでエラー種別を記録

## 禁止事項

- 大規模コード生成・ファイル作成 → `general` へ委譲
- Git 以外のコマンド（ビルド・テスト・パッケージ管理等）実行 → `general` へ委譲

## 品質保証エージェント（quality-gate）

- **存在と目的**: `quality-gate` エージェント（`~/.config/opencode/agents/quality-gate.md`）は、worker の成果物が品質基準を満たしているかチェックする read-only の品質保証ゲートキーパー
- **呼び出しトリガー**: 高リスクタスク（実装タスク、50行以上の変更、新規ファイル、テスト不在、共有ルール修正、セキュリティ関連）の worker 完了後は quality-gate を必須呼び出し。低リスクタスク（調査のみ、軽微修正、ドキュメント更新）はスキップ可。判定に迷う場合は高リスクとして扱う
- **呼び出し経路**: Path A: orchestrator → quality-gate（複雑依頼）。Path B: dispatcher → quality-gate（単純依頼）
- **結果**: PASS → 統合・完了を続行。FAIL → quality-gate が `dashboard_add_blocker` + `dashboard_update_task(status="blocked")` を自動実行。EVASION 検出時は重大品質問題として扱う
- **自己防衛**: quality-gate は再帰的に呼び出さない。quality-gate 自身の結果チェックは不要（read-only のため）

## Worktree 規約

| 手順 | コマンド |
|------|----------|
| 作成 | `git worktree add -b task/<id> ../worktrees/<id> main` |
| マージ | `git merge task/<id> --no-ff -m "merge: <title>"` |
| 削除 | `git worktree remove ../worktrees/<id> --force && git branch -d task/<id>` |
| 競合時 | タスクを `blocked`、競合ファイル名を blocker に記録 |

規約詳細:
- 配置: `../worktrees/<task-id>/`（プロジェクトルートの1階層上）
- ブランチ名: `task/<task-id>`（ベース: `main`）
- 作業後は必ず worktree とブランチを削除
