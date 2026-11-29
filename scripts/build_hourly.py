"""
올림픽공원 2025 차량입출차·공연·날씨 연계 데이터(API_CPM_009)를 받아
시간대별 평균 주차대수를 집계해 hourly.json 으로 저장합니다.

사용법 (파이썬 3, 추가 설치 없음):
    python build_hourly.py 서비스키

만들어진 hourly.json 을 index.html 과 같은 폴더(GitHub 저장소)에 올리면
데모가 예시 값 대신 이 실제 집계값을 씁니다. 서비스키는 파일에 남지 않습니다.
"""
import json, re, sys, time, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from collections import defaultdict

BASE = "https://api.kcisa.kr/openapi/API_CPM_009/request"
ROWS = 1000


def fetch(key, page):
    q = urllib.parse.urlencode({"serviceKey": key, "numOfRows": ROWS, "pageNo": page})
    with urllib.request.urlopen(f"{BASE}?{q}", timeout=60) as r:
        return ET.fromstring(r.read())


def num(text, label):
    m = re.search(label + r"\s*:\s*([\d.]+)", text or "")
    return float(m.group(1)) if m else None


def parse(item):
    title = item.findtext("TITLE") or ""
    desc = item.findtext("DESCRIPTION") or ""
    when = item.findtext("ISSUED_DATE") or ""          # 2025-02-02 16:00:00
    m = re.search(r"공연명\s*:\s*([^,]*)", title)
    show = (m.group(1).strip() if m else "")
    hol = re.search(r"휴일\s*:\s*([^,\]]*)", desc)
    return {
        "date": when[:10], "hour": int(when[11:13]) if len(when) >= 13 else None,
        "show": show, "cars": num(desc, "주차대수"),
        "holiday": bool(hol and hol.group(1).strip()),
    }


def main():
    if len(sys.argv) < 2:
        sys.exit("사용법: python build_hourly.py 서비스키")
    key = sys.argv[1]
    rows, page, total = [], 1, None
    while True:
        root = fetch(key, page)
        code = root.findtext(".//resultCode")
        if code not in (None, "0000"):
            sys.exit(f"API 오류: {code} {root.findtext('.//resultMsg')}")
        total = int(root.findtext(".//totalCount") or 0)
        items = root.findall(".//item")
        rows += [parse(i) for i in items]
        print(f"{len(rows)}/{total}건 받음")
        if not items or len(rows) >= total:
            break
        page += 1
        time.sleep(0.3)

    rows = [r for r in rows if r["hour"] is not None and r["cars"] is not None]
    show_days = {r["date"] for r in rows if r["show"]}
    acc = {"event": defaultdict(list), "normal": defaultdict(list)}
    for r in rows:
        acc["event" if r["date"] in show_days else "normal"][r["hour"]].append(r["cars"])

    out = {
        "source": "한국체육산업개발 올림픽공원 차량입출차·공연·날씨 연계 데이터(2025)",
        "metric": "시간대별 주차대수 평균 (DESCRIPTION의 '주차대수')",
        "rows": len(rows), "eventDays": len(show_days),
        "normalDays": len({r['date'] for r in rows} - show_days),
        "event": [[h, round(sum(v) / len(v))] for h, v in sorted(acc["event"].items())],
        "normal": [[h, round(sum(v) / len(v))] for h, v in sorted(acc["normal"].items())],
    }
    with open("hourly.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(f"완료: hourly.json (공연일 {out['eventDays']}일, 일반일 {out['normalDays']}일)")


if __name__ == "__main__":
    main()
