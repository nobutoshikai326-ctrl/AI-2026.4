# Nikkei Night 自動入力ルーチン (v2)

平日 8:00 JST に日経平均先物のナイトセッション（前日 17:00〜当日 6:00）の高値・安値を
`平均値幅.xlsx` シート `2026` の `I` 列（安値）/`J` 列（高値）に自動入力するルーチン。

## v1 からの主な改善

| 項目 | v1 | v2 |
|------|----|----|
| データ取得 | nikkeiyosoku.com のみ | **yfinance → スクレイピング** 多段フォールバック |
| HTTP 失敗対策 | 無し | UA ローテ + バックオフ 3 回 |
| ハートビート | 成功時ログのみ | **起動/終了を必ずログ**、24h 経過で WARN |
| 休場判定 | 無し | `jpholiday` で土日・祝日判定 |
| 監視 | 不可 | `nikkei_night_last_run.json` に最終成功記録 |
| 終了コード | 常に 0 | 0=OK/Skip, 2=NO_DATA, 3=書込失敗 |
| 既存値整合 | 常に skip | ±5% 差異なら WARN ログ |

## ファイル一覧

| ファイル | 内容 |
|----------|------|
| `nikkei_night_v2.py` | 本体スクリプト |
| `requirements.txt` | Python 依存 |
| `nikkei_night.xml` | タスクスケジューラ定義 |
| `install.ps1` | ワンショットインストーラ (管理者 PowerShell) |

## セットアップ (Windows)

1. リポジトリの `nikkei_night/` フォルダを取得（Google Drive 経由でも OK）
2. **管理者権限**の PowerShell で:

   ```powershell
   cd <展開先>\nikkei_night
   powershell -ExecutionPolicy Bypass -File .\install.ps1
   ```

3. 完了時に "DONE. 次回自動実行は 平日 08:00 JST です。" と表示されれば OK。

インストーラは以下を行います:
- `%USERPROFILE%\Google ドライブ\nikkei_night\` に本体コピー
- `pip install -r requirements.txt`
- タスクスケジューラに `NikkeiNight` を登録（平日 08:00、失敗時 30 分後に最大 3 回再試行）
- 初回テスト実行 + ログ末尾表示

## 動作確認

```powershell
# 手動実行
schtasks /Run /TN NikkeiNight

# 最終成功時刻確認
Get-Content "$env:USERPROFILE\Google ドライブ\nikkei_night_last_run.json"

# ログ末尾
Get-Content "$env:USERPROFILE\Google ドライブ\nikkei_night_log.txt" -Tail 20
```

## 監視 (推奨)

毎朝 9:00 に以下バッチを別タスクで回すと、24h 以上走っていない場合に通知できます。

```powershell
$last = Get-Content "$env:USERPROFILE\Google ドライブ\nikkei_night_last_run.json" | ConvertFrom-Json
$gap  = (Get-Date) - [DateTime]::Parse($last.timestamp)
if ($gap.TotalHours -gt 30) {
    # 通知 (メール/LINE Notify/Teams webhook 等)
    Write-Warning "NikkeiNight not run for $($gap.TotalHours) h"
}
```

## 終了コード

| code | 意味 | スケジューラ挙動 |
|------|------|------------------|
| 0 | 成功 または 非営業日スキップ | 正常終了 |
| 2 | データ取得失敗 (全ソース) | 30 分後に再試行 (最大 3 回) |
| 3 | Excel 書込失敗 (ロック等) | 30 分後に再試行 (最大 3 回) |

## トラブルシュート

- **Excel がロックされている**: 他アプリで `平均値幅.xlsx` を開いていないか確認
- **データが取れない**: `yfinance` が Yahoo から 15 分遅延の先物を返すため、8:00 実行で 6:00 までのデータは取得可能。ネットワーク/プロキシ設定も確認
- **タスクが発火しない**: `taskschd.msc` → NikkeiNight → 履歴タブで最終実行結果を確認
