import base64, datetime, hashlib, html, re, sys, time, unicodedata, urllib.parse
from operator import ge, gt, lt
from urllib.parse import urlparse
import feedparser, requests

LT = chr(60)   # 여는 꺾쇠
GT = chr(62)   # 닫는 꺾쇠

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
MAX_TITLE = 200               # 제목 최대 글자 수
MAX_BYTES = 3 * 1024 * 1024   # 응답 최대 크기
MAX_SECONDS = 40              # 응답 최대 수신 시간
LINK_HOST = "news.google.com"  # 이 호스트의 https 링크만 허용

# 제목에 들어 있으면 제외할 단어 (필요하면 추가/삭제하세요)
BLOCK_WORDS = ["성매매", "야동", "몰카", "불법촬영", "음란"]

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                         "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"}


def host_ok(url):
    # https 이고 호스트가 LINK_HOST 인 주소만 True
    try:
        u = urlparse(url)
        host = (u.hostname or "").lower()
    except ValueError:
        return False
    return u.scheme == "https" and host == LINK_HOST


def feed_url(q):
    return ("https://news.google.com/rss/search?q="
            + urllib.parse.quote(q + " " + WINDOW)
            + "&hl=ko&gl=KR&ceid=KR:ko")


def fetch_entries(url, retries=4):
    for i in range(retries):
        status = None
        try:
            t0 = time.monotonic()
            with requests.get(url, headers=HEADERS, timeout=(10, 20), stream=True) as r:
                if not host_ok(r.url):
                    print("예상 밖 주소로 이동하여 중단: " + str(r.url), file=sys.stderr)
                    return []
                buf, ok = bytearray(), True
                for chunk in r.iter_content(65536):
                    buf.extend(chunk)
                    if gt(len(buf), MAX_BYTES) or gt(time.monotonic() - t0, MAX_SECONDS):
                        ok = False
                        break
                status = r.status_code
            if ok and status == 200:
                entries = feedparser.parse(bytes(buf)).entries
                if entries:
                    return entries
            print(f"retry {i + 1}: status={status}", file=sys.stderr)
        except requests.RequestException as ex:
            print(f"retry {i + 1}: {ex}", file=sys.stderr)
        time.sleep(3 * (i + 1))   # 3, 6, 9초 대기
    return []


# 정규식 (꺾쇠 문자를 직접 쓰지 않고 조립)
# 제목 앞의 [단독], (종합) 같은 말머리 제거용
TAG = re.compile(r"^(\s*[\[\(" + LT + r"「『][^\]\)" + GT + r"」』]*[\]\)" + GT + r"」』])+\s*")
HANGUL = re.compile(r"[가-힣]")
AI_ENG = re.compile("(?" + LT + "![a-z])(ai|agi|gpt)(?![a-z])")
AI_LABEL = re.compile("(?i)(?" + LT + "![a-z])ai(?![a-z])")


def has_ai(title):
    t = title.lower()
    return bool(AI_ENG.search(t)) or any(w in t for w in AI_WORDS)


def label(kw):
    return AI_LABEL.sub("AI", kw)   # "ai 통제" -> "AI 통제"


def safe_title(raw):
    t = re.sub(r"[\x00-\x1f\x7f]", " ", str(raw))
    t = re.sub(r"\s+", " ", t).strip()
    return t[:MAX_TITLE]


def blocked(title):
    t = unicodedata.normalize("NFKC", title).lower()
    return any(unicodedata.normalize("NFKC", w).lower() in t for w in BLOCK_WORDS)


# ---------- HTML 조립 도구 (꺾쇠 문자를 직접 쓰지 않음) ----------
def attr_str(attrs):
    out = ""
    for k, v in attrs.items():
        name = k.rstrip("_").replace("_", "-")
        out += " " + name + '="' + html.escape(str(v), quote=True) + '"'
    return out


def el(name, inner="", **attrs):
    return LT + name + attr_str(attrs) + GT + inner + LT + "/" + name + GT


def meta(**attrs):
    return LT + "meta" + attr_str(attrs) + GT


# ---------- 수집 ----------
jobs = [(k, False) for k in NORMAL] + [(k, True) for k in STRICT]

seen, sections = set(), []
for kw, strict in jobs:
    q = f'intitle:"{kw}"' if strict else f'"{kw}"'
    items = []
    for e in fetch_entries(feed_url(q)):
        title = safe_title(e.get("title", ""))
        link = str(e.get("link", ""))
        if lt(len(title), 2) or blocked(title):
            continue
        if not host_ok(link):
            continue
        if not HANGUL.search(title):          # 한국어 뉴스만
            continue
        if strict:
            if not TAG.sub("", title).lower().startswith(kw.lower()):
                continue
        if kw in NEED_AI and not has_ai(title):
            continue
        if link in seen:
            continue
        seen.add(link)
        items.append(el("li", el("a", html.escape(title), href=link,
                                 target="_blank", rel="noopener noreferrer")))
        if ge(len(items), MAX_PER_QUERY):
            break
    if items:
        sections.append(el("h2", html.escape(label(kw))) + el("ul", "".join(items)))
    time.sleep(1.5)   # 쿼리 사이 대기 (차단 방지)

if not sections:
    print("뉴스가 0건이라 발행을 중단합니다.", file=sys.stderr)
    sys.exit(1)   # 워크플로가 실패로 표시되고, 기존 index.html이 덮어써지지 않음

kst = datetime.timezone(datetime.timedelta(hours=9))
now = datetime.datetime.now(kst)
today = now.strftime("%Y-%m-%d")
updated = now.strftime("%Y-%m-%d %H:%M")

# ---------- 스타일 (CSP 해시로 허용) ----------
CSS = ("body{max-width:720px;margin:auto;padding:16px;font-family:sans-serif}\n"
       ".foot{color:#888;font-size:.85em;margin-top:2em}\n")
css_hash = base64.b64encode(hashlib.sha256(CSS.encode("utf-8")).digest()).decode()
CSP = ("default-src 'none'; style-src 'sha256-" + css_hash + "'; "
       "base-uri 'none'; form-action 'none'")

head = (
    meta(charset="utf-8")
    + meta(**{"http-equiv": "Content-Security-Policy", "content": CSP})
    + meta(name="referrer", content="no-referrer")
    + meta(name="viewport", content="width=device-width, initial-scale=1")
    + meta(property="og:title", content="오늘의 AI 위험 뉴스 (" + today + ")")
    + meta(property="og:description", content="AI 통제·정렬·초지능·자율무기 관련 최신 뉴스 모음")
    + el("title", "오늘의 AI 위험 뉴스")
    + el("style", CSS)
)
body = (
    el("h1", "🤖 오늘의 AI 위험 뉴스 (" + today + ")")
    + "".join(sections)
    + el("p", "마지막 갱신 " + updated, class_="foot")
)
page = LT + "!doctype html" + GT + "\n" + el("html", el("head", head) + el("body", body), lang="ko")
open("index.html", "w", encoding="utf-8").write(page)
print(f"완료: {len(sections)}개 키워드 발행", file=sys.stderr)
