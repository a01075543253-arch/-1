#!/usr/bin/env python3
"""국내 우주/방산 기업 일일 리서치 리포트 생성기 (표준 라이브러리 버전)."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import textwrap
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from typing import List


@dataclass
class Company:
    name: str
    ticker: str
    query: str


COMPANIES: List[Company] = [
    Company("한화에어로스페이스", "012450.KS", "한화에어로스페이스 방산 우주"),
    Company("한국항공우주", "047810.KS", "한국항공우주 KAI 수주"),
    Company("LIG넥스원", "079550.KS", "LIG넥스원 미사일 레이더"),
    Company("쎄트렉아이", "099320.KQ", "쎄트렉아이 위성"),
]


def sma(values: list[float], period: int) -> float:
    if len(values) < period:
        return values[-1]
    return sum(values[-period:]) / period


def calculate_rsi(values: list[float], period: int = 14) -> float:
    if len(values) < period + 1:
        return 50.0
    gains = []
    losses = []
    for i in range(-period, 0):
        diff = values[i] - values[i - 1]
        gains.append(max(diff, 0))
        losses.append(max(-diff, 0))
    avg_gain = sum(gains) / period
    avg_loss = sum(losses) / period
    if avg_loss == 0:
        return 100.0
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))


def fetch_prices(ticker: str) -> list[float]:
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}?range=6mo&interval=1d"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    closes = payload["chart"]["result"][0]["indicators"]["quote"][0]["close"]
    return [float(c) for c in closes if c is not None]


def analyze_stock(company: Company) -> dict:
    close = fetch_prices(company.ticker)
    if len(close) < 5:
        raise ValueError(f"가격 데이터 부족: {company.ticker}")

    current = close[-1]
    sma20 = sma(close, 20)
    sma60 = sma(close, 60)
    mom_20d = ((close[-1] / close[-21]) - 1) * 100 if len(close) > 21 else 0.0
    latest_rsi = calculate_rsi(close)

    score = 0
    score += 1 if current > sma20 else -1
    score += 1 if sma20 > sma60 else -1
    score += 1 if latest_rsi < 70 else -1
    score += 1 if mom_20d > 0 else -1

    if score >= 3:
        opinion = "매수"
        exp_return = 0.12
    elif score >= 1:
        opinion = "중립"
        exp_return = 0.05
    else:
        opinion = "비중축소"
        exp_return = -0.05

    return {
        "name": company.name,
        "ticker": company.ticker,
        "current": current,
        "target": current * (1 + exp_return),
        "opinion": opinion,
        "rsi": latest_rsi,
        "mom_20d": mom_20d,
    }


def fetch_news(company: Company, limit: int = 5) -> list[dict]:
    query = urllib.parse.quote_plus(company.query)
    url = f"https://news.google.com/rss/search?q={query}&hl=ko&gl=KR&ceid=KR:ko"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = resp.read()
    root = ET.fromstring(data)

    items = []
    for item in root.findall("./channel/item")[:limit]:
        items.append(
            {
                "title": (item.findtext("title") or "제목 없음").strip(),
                "link": (item.findtext("link") or "").strip(),
                "published": (item.findtext("pubDate") or "").strip(),
            }
        )
    return items


def render_report(stocks: list[dict], news_map: dict[str, list[dict]]) -> str:
    now = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = [
        f"# 국내 우주·방산 일일 리서치 ({now})",
        "",
        "> ⚠️ 본 리포트는 자동화된 참고자료이며 투자 권유가 아닙니다.",
        "",
        "## 1) 종목별 현재가 / 목표가 / 투자의견",
        "",
        "| 종목 | 티커 | 현재가 | 목표가 | 투자의견 | 20일 모멘텀 | RSI |",
        "|---|---:|---:|---:|---|---:|---:|",
    ]
    for s in stocks:
        note = f" ({s['error']})" if s.get('error') else ""
        lines.append(
            f"| {s['name']} | {s['ticker']} | {s['current']:,.0f}원 | {s['target']:,.0f}원 | {s['opinion']}{note} | {s['mom_20d']:.1f}% | {s['rsi']:.1f} |"
        )

    lines.extend(["", "## 2) 주요 뉴스", ""])
    for s in stocks:
        lines.append(f"### {s['name']}")
        entries = news_map.get(s["name"], [])
        if not entries:
            lines.append("- 관련 뉴스 없음")
        else:
            for n in entries:
                lines.append(f"- [{n['title']}]({n['link']}) ({n['published']})")
        lines.append("")

    lines.extend(
        [
            "## 3) 산출 로직",
            "- 기술지표(현재가/SMA20, SMA20/SMA60, RSI, 20일 모멘텀) 기반 점수화",
            "- 매수(3~4): +12%, 중립(1~2): +5%, 비중축소(-4~0): -5%",
            "",
            "---",
            "자동 생성 스크립트: `daily_space_defense_report.py`",
        ]
    )
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="국내 우주/방산 일일 리포트 생성",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=textwrap.dedent(
            """
            예시:
              python daily_space_defense_report.py --output reports/latest.md
            """
        ),
    )
    parser.add_argument("--output", default="reports/latest.md")
    args = parser.parse_args()

    stocks = []
    news_map: dict[str, list[dict]] = {}

    for company in COMPANIES:
        try:
            stocks.append(analyze_stock(company))
        except Exception as e:
            stocks.append(
                {
                    "name": company.name,
                    "ticker": company.ticker,
                    "current": 0.0,
                    "target": 0.0,
                    "opinion": "데이터 오류",
                    "rsi": 0.0,
                    "mom_20d": 0.0,
                    "error": str(e),
                }
            )
        try:
            news_map[company.name] = fetch_news(company)
        except Exception as e:
            news_map[company.name] = []

    report = render_report(stocks, news_map)
    out_dir = os.path.dirname(args.output)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(report)
    print(f"리포트 생성 완료: {args.output}")


if __name__ == "__main__":
    main()
