# AI-2026.4 — 毎朝ビジネス・経済ニュース要約

GitHub Actions が毎朝 **07:00 JST**（UTC 22:00）に Claude Opus 4.7 を呼び出し、日本・世界のビジネス/経済ニュースを要約して Gmail に送信します。

## 動作概要

1. `.github/workflows/daily-news.yml` が cron で起動
2. `scripts/daily_news.py` が Claude API（`web_search_20260209` ツール付き）で本日のニュース Markdown を生成
3. 生成された `ニュース要約_YYYY-MM-DD.md` をリポジトリに保存
4. 同じ Markdown 本文を Gmail SMTP (`smtp.gmail.com:465`) で `nobutoshi.kai326@gmail.com` に送信
5. 生成 Markdown を自動コミット & プッシュ

## 必須 GitHub Secrets

リポジトリの **Settings → Secrets and variables → Actions → New repository secret** で以下の 3 つを登録してください。

| Secret 名 | 内容 |
|---|---|
| `ANTHROPIC_API_KEY` | Anthropic Console で発行した API キー（`sk-ant-...`） |
| `GMAIL_ADDRESS` | 送信元となる Gmail アドレス |
| `GMAIL_APP_PASSWORD` | Gmail の **アプリパスワード**（16 桁・空白なし） |

### Gmail アプリパスワードの取得手順

1. Google アカウントで **2 段階認証を有効化**（未有効だとアプリパスワードは作成不可）
2. <https://myaccount.google.com/apppasswords> にアクセス
3. 任意のアプリ名（例: `GitHub Actions daily-news`）を入力して生成
4. 表示された 16 桁のパスワードを空白を除いてコピーし、`GMAIL_APP_PASSWORD` に登録

> 普段の Gmail ログインパスワードは使えません。必ずアプリパスワードを使用してください。

## 実行時刻の変更

`.github/workflows/daily-news.yml` の cron を編集してください（cron は UTC）。
- 07:00 JST → `0 22 * * *`（初期値）
- 08:00 JST → `0 23 * * *`
- 09:00 JST → `0 0 * * *`

## 手動実行

GitHub の **Actions → Daily Business News Summary → Run workflow** から任意のタイミングで実行できます。

## ローカル実行

```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=sk-ant-...
export GMAIL_ADDRESS=you@gmail.com
export GMAIL_APP_PASSWORD=xxxxxxxxxxxxxxxx
export MAIL_TO=nobutoshi.kai326@gmail.com
python scripts/daily_news.py
```

## 注意事項

- GitHub Actions の無料枠（public repo は無制限、private repo は月 2,000 分）の範囲内で動作します。
- cron は実行時刻が最大数十分遅延する場合があります（GitHub 側の仕様）。
- Claude API と Gmail SMTP の利用料金は各自のアカウントに従います。
