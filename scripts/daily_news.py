"""Daily business/economy news summary generator.

Fetches the day's Japan and world business/economy news via Claude's
server-side web_search tool, writes a Markdown summary to the repo root,
and emails the summary to MAIL_TO via Gmail SMTP.

Environment variables (all required):
    ANTHROPIC_API_KEY   - Anthropic API key
    GMAIL_ADDRESS       - Gmail account used to send the mail
    GMAIL_APP_PASSWORD  - Gmail app password (16-char, no spaces)
    MAIL_TO             - Recipient address
"""

from __future__ import annotations

import os
import smtplib
import ssl
import sys
from datetime import datetime, timezone, timedelta
from email.message import EmailMessage
from pathlib import Path

from anthropic import Anthropic

JST = timezone(timedelta(hours=9))

PROMPT_TEMPLATE = """あなたはビジネス・経済ニュースのアナリストです。以下の手順で、本日（{date_jp}）の毎朝ニュース要約を作成してください。

(1) web_search ツールを使って、日本と世界のビジネス・経済ニュースを検索してください。最低でも次の観点で複数回検索すること:
    - 「今日のビジネスニュース 日本」「日経平均 今日」「日銀」
    - 「stock market today」「world economy today」「Fed OR ECB OR BOJ today」
    - 「USD/JPY today」「原油 金 相場 今日」
    - 「AI スタートアップ 資金調達 今日」「tech startup funding today」

(2) 以下の4カテゴリごとに、重要なトピックを 3〜5 件選んでください:
    1. 日本経済・国内ビジネス
    2. 世界経済・国際ビジネス
    3. 株式市場・為替動向
    4. テクノロジー・スタートアップ

(3) 各トピックは「見出し」＋「2〜3文の要約」＋「ビジネスへの影響・注目ポイント」で構成してください。

(4) 最後に「今日の注目ポイント」として、1〜2段落で本日全体の重要テーマをまとめてください。

(5) 出力は Markdown のみ。先頭は必ず次のタイトル行から始めること:
    # 【毎朝ニュース】{date_jp}のビジネス・経済ニュース要約

    その直後に「作成日時: {date_jp}」の行を入れ、以降は `---` で区切った各セクション構成にしてください。末尾に `*出典: ...*` を入れてください。

(6) Markdown 本文以外の前置き・後置き・コードフェンスは不要です。Markdown のテキストだけを返してください。
"""


def require_env(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        print(f"ERROR: environment variable {name} is not set", file=sys.stderr)
        sys.exit(1)
    return value


def generate_summary(client: Anthropic, date_jp: str) -> str:
    """Call Claude Opus 4.7 with web_search to produce the Markdown."""
    prompt = PROMPT_TEMPLATE.format(date_jp=date_jp)

    with client.messages.stream(
        model="claude-opus-4-7",
        max_tokens=16000,
        thinking={"type": "adaptive"},
        tools=[
            {
                "type": "web_search_20260209",
                "name": "web_search",
                "max_uses": 10,
            }
        ],
        messages=[{"role": "user", "content": prompt}],
    ) as stream:
        final = stream.get_final_message()

    parts: list[str] = []
    for block in final.content:
        if getattr(block, "type", None) == "text":
            parts.append(block.text)
    markdown = "".join(parts).strip()

    if not markdown:
        raise RuntimeError("Claude returned no text content")
    return markdown


def write_markdown(markdown: str, date_iso: str) -> Path:
    path = Path.cwd() / f"ニュース要約_{date_iso}.md"
    path.write_text(markdown, encoding="utf-8")
    return path


def send_email(
    *,
    sender: str,
    app_password: str,
    recipient: str,
    subject: str,
    body: str,
) -> None:
    msg = EmailMessage()
    msg["From"] = sender
    msg["To"] = recipient
    msg["Subject"] = subject
    msg.set_content(body)

    context = ssl.create_default_context()
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=context) as smtp:
        smtp.login(sender, app_password)
        smtp.send_message(msg)


def main() -> int:
    anthropic_key = require_env("ANTHROPIC_API_KEY")
    gmail_address = require_env("GMAIL_ADDRESS")
    gmail_password = require_env("GMAIL_APP_PASSWORD")
    mail_to = os.environ.get("MAIL_TO", "nobutoshi.kai326@gmail.com")

    now_jst = datetime.now(JST)
    date_iso = now_jst.strftime("%Y-%m-%d")
    date_jp = now_jst.strftime("%Y年%#m月%#d日") if os.name == "nt" else now_jst.strftime("%Y年%-m月%-d日")

    client = Anthropic(api_key=anthropic_key)
    print(f"Generating summary for {date_jp} ...", flush=True)
    markdown = generate_summary(client, date_jp)

    md_path = write_markdown(markdown, date_iso)
    print(f"Wrote {md_path}", flush=True)

    subject = f"【毎朝ニュース】{date_jp}のビジネス・経済ニュース要約"
    send_email(
        sender=gmail_address,
        app_password=gmail_password,
        recipient=mail_to,
        subject=subject,
        body=markdown,
    )
    print(f"Sent email to {mail_to}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
