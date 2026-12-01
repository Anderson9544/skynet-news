import datetime, html, re, sys, time, urllib.parse
import feedparser, requests

NORMAL = ["강인공지능", "인류 멸종", "인간 멸종", "재귀적개선", "재귀적 자기개선", "지능 폭발",
          "통제 상실", "인공지능 통제", "ai 통제", "ai 정렬", "인공지능 정렬", "초지능",
          "인공지능 기만", "ai 기만", "자율 ai 에이전트 위험", "킬 스위치", "자율살상무기",
          "인공지능 사이버 공격", "인공지능 생물무기", "ai 사이버 공격", "ai 생물무기",
          "ai 핵무기", "인공지능 핵무기", "핵 지휘통제",
          "인공지능 자율성 위험", "ai 자율성 위험", "인공지능 웜", "ai 웜"]   # 일반 검색 (기사 어디든 포함)
STRICT = ["인공지능 해킹", "ai 해킹"]                 # 제목 맨 앞에 있는 기사만

# AI와 상관없는 기사가 섞이기 쉬운 키워드: 제목에 AI 관련 단어가 있는 기사만 통과
NEED_AI = {"인류 멸종", "인간 멸종", "통제 상실", "킬 스위치", "지능 폭발", "핵 지휘통제"}
AI_WORDS = ["인공지능", "초지능", "딥러닝", "머신러닝", "알고리즘", "생성형", "로봇"]

MAX_PER_QUERY = 5
WINDOW = "when:3d"   # 최근 며칠 이내 기사만 (하루로 줄이려면 when:1d)

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                         "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"}


def feed_url(q):
    return ("https://news.google.com/rss/search?q="
            + urllib.parse.quote(q + " " + WINDOW)
            + "&hl=ko&gl=KR&ceid=KR:ko")


def fetch_entries(url, retries=4):
    for i in range(retries):
        try:
            r = requests.get(url, headers=HEADERS, timeout=20)
            if r.status_code == 200:
                entries = feedparser.parse(r.content).entries
                if entries:
                    return entries
            print(f"retry {i+1}: status={r.status_code}", file=sys.stderr)
        except requests.RequestException as ex:
            print(f"retry {i+1}: {ex}", file=sys.stderr)
        time.sleep(3 * (i + 1))   # 3, 6, 9초 대기
    return []


# 제목 앞의 [단독], (종합) 같은 말머리 제거용
TAG = re.compile(r'^(\s*[\[\(<「『][^\]\)>」』]*[\]\)>」』])+\s*')
HANGUL = re.compile(r"[가-힣]")
AI_ENG = re.compile(r"(?<![a-z])(ai|agi|gpt)(?![a-z])")


def has_ai(title):
    t = title.lower()
    return bool(AI_ENG.search(t)) or any(w in t for w in AI_WORDS)


def label(kw):
    return re.sub(r"(?i)(?<![a-z])ai(?![a-z])", "AI", kw)   # "ai 통제" -> "AI 통제"


jobs = [(k, False) for k in NORMAL] + [(k, True) for k in STRICT]

seen, sections = set(), []
for kw, strict in jobs:
    q = f'intitle:"{kw}"' if strict else f'"{kw}"'
    items = []
    for e in fetch_entries(feed_url(q)):
        title = e.title
        if not HANGUL.search(title):          # 한국어 뉴스만
            continue
        if strict:
            if not TAG.sub("", title).lower().startswith(kw.lower()):
                continue
        if kw in NEED_AI and not has_ai(title):
            continue
        if e.link in seen:
            continue
        seen.add(e.link)
        items.append(f'<li><a href="{html.escape(e.link)}" target="_blank" rel="noopener noreferrer">{html.escape(title)}</a></li>')
        if len(items) >= MAX_PER_QUERY:
            break
    if items:
        sections.append(f"<h2>{html.escape(label(kw))}</h2><ul>{''.join(items)}</ul>")
    time.sleep(1.5)   # 쿼리 사이 대기 (차단 방지)

if not sections:
    print("뉴스가 0건이라 발행을 중단합니다.", file=sys.stderr)
    sys.exit(1)   # 워크플로가 실패로 표시되고, 기존 index.html이 덮어써지지 않음

kst = datetime.timezone(datetime.timedelta(hours=9))
now = datetime.datetime.now(kst)
today = now.strftime("%Y-%m-%d")
updated = now.strftime("%Y-%m-%d %H:%M")
page = f"""<!doctype html>
<html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta property="og:title" content="오늘의 AI 위험 뉴스 ({today})">
<meta property="og:description" content="AI 통제·정렬·초지능·자율무기 관련 최신 뉴스 모음">
<title>오늘의 AI 위험 뉴스</title></head>
<body style="max-width:720px;margin:auto;padding:16px;font-family:sans-serif">
<h1>🤖 오늘의 AI 위험 뉴스 ({today})</h1>
{''.join(sections)}
<p style="color:#888;font-size:0.85em;margin-top:2em">마지막 갱신 {updated}</p>
</body></html>"""
open("index.html", "w", encoding="utf-8").write(page)
print(f"완료: {len(sections)}개 키워드 발행", file=sys.stderr)
