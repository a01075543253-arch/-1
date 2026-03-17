# 국내 우주·방산 일일 리서치 자동화

요청하신 것처럼 **국내 우주/방산 기업의 주요 뉴스 + 현재가 + 목표가 + 투자의견**을 매일 자동 생성하는 템플릿입니다.

## 포함된 종목
- 한화에어로스페이스 (`012450.KS`)
- 한국항공우주 (`047810.KS`)
- LIG넥스원 (`079550.KS`)
- 쎄트렉아이 (`099320.KQ`)

## 리포트 생성 방식
- 주가 데이터: `yfinance`
- 뉴스 데이터: Google News RSS
- 투자의견/목표가: 기술지표 기반 간단 스코어링
  - `매수`: 점수 3~4 (+12%)
  - `중립`: 점수 1~2 (+5%)
  - `비중축소`: 점수 -4~0 (-5%)

> ⚠️ 자동화된 참고자료이며, 실제 투자 판단은 반드시 추가 리서치와 리스크 점검이 필요합니다.

## 로컬 실행
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python daily_space_defense_report.py --output reports/latest.md
```

생성 결과: `reports/latest.md`

## 매일 자동 실행 (GitHub Actions)
- 파일: `.github/workflows/daily_report.yml`
- 매일 KST 07:00 실행
- 실행 결과 `reports/latest.md`를 아티팩트로 업로드

원하면 다음 단계로 아래도 붙일 수 있습니다.
- 텔레그램/슬랙/이메일 발송
- 종목 추가/제거
- DCF/멀티플 기반 목표가 모델 고도화
