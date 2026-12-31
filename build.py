import base64, datetime, hashlib, html, re, sys, time, unicodedata, urllib.parse
from operator import ge, gt, lt
from urllib.parse import urljoin, urlparse
import feedparser, requests
from bs4 import BeautifulSoup

LT = chr(60)   # 여는 꺾쇠
GT = chr(62)   # 닫는 꺾쇠

# ==================== [애널리틱스] 구글 애널리틱스 설정 ====================
# [애널리틱스] 전체 ON/OFF 스위치: False로 바꾸면 애널리틱스 코드와 보안 설정 추가분, 개인정보 안내가 모두 빠집니다.
ANALYTICS_ENABLED = True
# [애널리틱스] 측정 ID (G-로 시작). 다른 속성으로 바꾸려면 여기만 수정하세요.
ANALYTICS_ID = "G-B8SGJ9K5ES"

# [개인정보] 개인정보(방문 기록) 수집 안내 문구 ON/OFF. 애널리틱스가 켜져 있을 때만 나옵니다.
PRIVACY_NOTICE_ENABLED = True
# [개인정보] 페이지 맨 아래에 표시되는 안내 문구 (필요하면 문장을 직접 고치세요)
PRIVACY_NOTICE = ("이 사이트는 방문 통계 분석을 위해 구글 애널리틱스를 사용하며, 이 과정에서 쿠키가 사용되고 "
                  "접속 기기·브라우저·유입 경로 등 방문 정보가 익명으로 수집될 수 있습니다. "
                  "브라우저 설정에서 쿠키를 차단하면 수집을 거부할 수 있습니다.")
# ==========================================================================

# ==================== [큐레이션] 카카오 선물하기 큐레이션 광고 설정 ====================
# [큐레이션] 광고 전체 ON/OFF 스위치: False로 바꾸면 위/아래 광고와 안내 문구가 모두 빠집니다.
CURATION_ENABLED = False

# [큐레이션] 광고하는 제품을 바꾸려면 아래 link="" 안의 주소만 새 링크로 교체하세요.
#   link  : 카카오 큐레이터 링크 (필수. 비워두면 이 자리의 광고만 빠집니다)
#   image : 제품 이미지 주소 (비워두면 링크에서 자동으로 가져옵니다.
#           자동으로 안 나오면 여기에 이미지 주소를 직접 붙여 넣으세요)
#   title : 제품 이름 (비워두면 자동. 이미지 아래 글자와 이미지가 없을 때 버튼 글자로 쓰임.
#           자동 이름이 이상하면 여기에 원하는 제품 이름을 직접 적으세요)
CURATION_TOP = dict(                       # 맨 위 광고
    link="https://gift-link.kakao.com/c/IXc8wreC",
    image="https://img1.kakaocdn.net/thumb/C375x375@2x.q82/?fname=https%3A%2F%2Fst.kakaocdn.net%2Fproduct%2Fgift%2Fproduct%2F20261125134630_23caa20071be4994a2dda62ec4b74990.jpg",
    title="아렌티 드립백 커피 3종 세트 (21개입, 3종X7개입) 드립 원두 커피 선물",
)
CURATION_BOTTOM = dict(                    # 맨 아래 광고
    link="https://gift-link.kakao.com/c/Q08a376s",
    image="https://img1.kakaocdn.net/thumb/C375x375@2x.q82/?fname=https%3A%2F%2Fst.kakaocdn.net%2Fproduct%2Fgift%2Fproduct%2F20261130095514_e5f010d6202847a69a43af5585d010cc.png",
    title="빵굽냥 머그컵 (3종 택1/핫초코 스틱 증정) 집들이 생일 홈카페 고양이 자취 이사 식기 귀여운 컵 선물",
)

# [큐레이션] 카카오 정책상 광고 밑에 반드시 넣어야 하는 안내 문구 (위/아래 광고 밑에 똑같이 들어갑니다)
CURATION_NOTICE = "이 포스팅은 선물하기 큐레이터 활동의 일환으로, 주문 발생 시 일정액의 수수료를 제공받습니다."
# ====================================================================================

# ==================== [텐핑] 텐핑 소문박스 광고 설정 ====================
# [텐핑] 광고 전체 ON/OFF 스위치: False로 바꾸면 텐핑 광고와 보안 설정 추가분이 모두 빠집니다.
TENPING_ENABLED = True
# [텐핑] 소문박스 코드의 값 (소문박스를 새로 만들면 여기만 바꾸세요)
TENPING_TOP_TYPE = "67%2be3LHzHbblsB9oLrOpWQ%3d%3d"       # 상단: 리스트형
TENPING_BOTTOM_TYPE = "1LawCE8FqKOhetXZhMopsQ%3d%3d"      # 하단: 큰 광고형
TENPING_CLIENT = "zsTeAO0h1kHbFRjC4bp7XT7lcf%2bwfENBojDg6W2G9tn2wCripspSmLvIvitvH3qX"
# [텐핑] 광고 밑에 표시되는 수익 안내 문구
TENPING_NOTICE = "이 광고를 클릭하거나 참여·구매하면 사이트 운영자에게 일정액의 수익이 제공됩니다."
# ========================================================================

NORMAL = ["강인공지능", "인류 멸종", "인간 멸종", "재귀적개선", "재귀적 자기개선", "지능 폭발",
          "통제 상실", "인공지능 통제", "ai 통제", "ai 정렬", "인공지능 정렬", "초지능",
          "인공지능 기만", "ai 기만", "자율 ai 에이전트 위험", "킬 스위치", "자율살상무기",
          "인공지능 사이버 공격", "인공지능 생물무기", "ai 사이버 공격", "ai 생물무기",
          "ai 핵무기", "인공지능 핵무기", "핵 지휘통제",
          "인공지능 자율성 위험", "ai 자율성 위험", "인공지능 웜", "ai 웜", "ai 일자리", "인공지능 일자리",]   # 일반 검색 (기사 어디든 포함)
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


# ---------- [큐레이션] 광고 조립 도구 ----------
def kakao_host_ok(url):
    # [큐레이션] 카카오 도메인(kakao.com 및 하위 도메인)의 http(s) 주소만 True
    try:
        u = urlparse(url)
        host = (u.hostname or "").lower()
    except ValueError:
        return False
    return u.scheme in ("http", "https") and (host == "kakao.com" or host.endswith(".kakao.com"))


def curation_lookup(item):
    # [큐레이션] 이미지/제목 결정 순서: 1) 위 설정에 직접 적은 값 2) 링크에서 자동 추출
    link = item.get("link", "").strip()
    image = item.get("image", "").strip()
    title = item.get("title", "").strip()
    if image and title:
        return image, title
    got_img, got_title = "", ""
    for attempt in range(4):
        try:
            r = requests.get(link, headers=HEADERS, timeout=(10, 20), allow_redirects=True)
            # 카카오 도메인으로 도착했을 때만 읽는다 (엉뚱한 곳으로 가면 무시)
            if r.status_code == 200 and kakao_host_ok(r.url):
                soup = BeautifulSoup(r.content[:2 * 1024 * 1024], "html.parser")
                m = soup.find("meta", attrs={"property": "og:image"})
                if m and m.get("content"):
                    got_img = urljoin(r.url, m["content"].strip())
                m = soup.find("meta", attrs={"property": "og:title"})
                if m and m.get("content"):
                    got_title = m["content"].strip()
                if got_img:
                    break
            else:
                print(f"  [큐레이션] 예상 밖 응답({attempt + 1}회): {r.status_code} {r.url}", file=sys.stderr)
        except requests.RequestException as ex:
            print(f"  [큐레이션] 요청 오류({attempt + 1}회): {ex}", file=sys.stderr)
        time.sleep(3 * (attempt + 1))
    image = image or got_img
    title = title or got_title
    if not image.startswith("https://"):
        image = ""   # 안전을 위해 https 이미지만 허용
    return image, title[:100]


def curation_ad(label_, item):
    # [큐레이션] 광고 1개: 제품 이미지(클릭하면 큐레이터 링크로 이동) + 제품 이름 + 아래에 수수료 안내 문구
    link = item.get("link", "").strip()
    if not link:
        return ""
    if not kakao_host_ok(link):
        print(f"  [큐레이션] {label_}: 카카오 링크가 아니라서 건너뜀: {link}", file=sys.stderr)
        return ""
    image, title = curation_lookup(item)
    print(f"  [큐레이션] {label_}: 이미지 {'있음' if image else '없음(버튼으로 대체)'}", file=sys.stderr)
    if image:
        img = LT + "img" + attr_str(dict(src=image, alt=title or "추천 상품", loading="lazy",
                                         referrerpolicy="no-referrer")) + GT
        inner = img
    else:
        inner = el("span", html.escape(title or "추천 상품 보러가기"), class_="adbtn")
    # [큐레이션] 이미지가 있을 때 제품 이름을 이미지 아래에 글자로 표시 (이름을 숨기려면 아래 줄을 name_html = "" 로 바꾸세요)
    name_html = el("span", html.escape(title), class_="adname") if (image and title) else ""
    a = el("a", inner + name_html, href=link, target="_blank", rel="noopener noreferrer sponsored")
    note = el("p", html.escape(CURATION_NOTICE), class_="adnote")
    return el("div", a + note, class_="ad")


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

# [큐레이션] 광고 스타일 (가운데 정렬, 이미지 최대 크기, 제품 이름, 안내 문구 글자 크기)
CSS += (".ad{text-align:center;margin:14px 0}\n"
        ".ad a{display:inline-block;text-decoration:none}\n"
        ".ad img{display:block;max-width:100%;max-height:320px;height:auto;margin:0 auto;"
        "border-radius:8px;border:1px solid #ddd}\n"
        ".adbtn{display:inline-block;padding:12px 20px;background:#f6f8fa;border:1px solid #ddd;"
        "border-radius:8px;color:#222}\n"
        ".adnote{color:#888;font-size:.75rem;margin:6px 0 0}\n"
        ".adname{display:block;margin-top:8px;font-size:.9rem;font-weight:600;color:#222}\n")

# [개인정보] 개인정보(방문 기록) 수집 안내 문구 스타일 (글자 크기, 가운데 정렬)
CSS += ".privacy{color:#888;font-size:.75rem;margin:8px 0 0;text-align:center;line-height:1.5}\n"

# [애널리틱스] 구글 애널리틱스 초기화 스크립트 (아래 CSP에 이 글자 그대로의 해시가 등록되므로 내용을 고치지 마세요)
GA_JS = ("window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}"
         "gtag('js',new Date());gtag('config','" + ANALYTICS_ID + "');")

css_hash = base64.b64encode(hashlib.sha256(CSS.encode("utf-8")).digest()).decode()
ga_hash = base64.b64encode(hashlib.sha256(GA_JS.encode("utf-8")).digest()).decode()
CSP = ("default-src 'none'; style-src 'sha256-" + css_hash + "'; "
       "base-uri 'none'; form-action 'none'")

# [애널리틱스] 켜져 있으면 초기화 스크립트 해시와 구글 태그 주소에서 오는 스크립트를 허용
if ANALYTICS_ENABLED:
    CSP += "; script-src 'sha256-" + ga_hash + "' https://www.googletagmanager.com"

# [큐레이션] 제품 이미지를 보여주기 위해 이미지 허용을 추가합니다. (큐레이션 또는 애널리틱스가 켜져 있을 때)
# [애널리틱스] 애널리틱스도 이미지(픽셀) 요청을 쓰기 때문에 같은 허용을 공유합니다.
if CURATION_ENABLED or ANALYTICS_ENABLED:
    CSP += "; img-src https:"

# [애널리틱스] 방문 데이터를 구글로 보내기 위한 연결 허용 (ANALYTICS_ENABLED가 True일 때만)
if ANALYTICS_ENABLED:
    CSP += ("; connect-src https://*.google-analytics.com https://*.analytics.google.com "
            "https://*.googletagmanager.com")

# [텐핑] 광고가 동작하도록 보안 설정(CSP)에 텐핑 주소를 합칩니다. (같은 항목을 두 번 쓰면 뒤의 것이 무시되므로 합쳐야 함)
if TENPING_ENABLED:
    rules = dict(part.strip().split(" ", 1) for part in CSP.split(";"))
    for key in ("script-src", "connect-src", "frame-src", "img-src", "font-src"):
        rules[key] = (rules.get(key, "") + " https://*.tenping.kr").strip()
    # 광고가 자체 스타일을 넣으므로 인라인 스타일 허용 (해시가 함께 있으면 이 허용이 무시되어 해시는 뺍니다)
    rules["style-src"] = "'unsafe-inline'"
    CSP = "; ".join(key + " " + value for key, value in rules.items())

# [큐레이션] 광고 HTML 만들기 (OFF거나 link가 비어 있으면 빈 문자열이라 아무것도 안 들어감)
print("[큐레이션]", file=sys.stderr)
AD_TOP = curation_ad("상단", CURATION_TOP) if CURATION_ENABLED else ""
AD_BOTTOM = curation_ad("하단", CURATION_BOTTOM) if CURATION_ENABLED else ""

# [큐레이션] 광고 이미지를 못 가져왔으면 발행을 중단 (실패 처리되어 기존 index.html이 유지됨)
if CURATION_ENABLED:
    for name, ad, cfg in (("상단", AD_TOP, CURATION_TOP), ("하단", AD_BOTTOM, CURATION_BOTTOM)):
        if cfg.get("link") and (LT + "img") not in ad:
            print(f"[큐레이션] {name} 광고 이미지 확보 실패, 발행 중단(기존 페이지 유지)", file=sys.stderr)
            sys.exit(1)


# [텐핑] 상단·하단 광고와 광고 스크립트 만들기 (OFF면 빈 문자열)
def tenping_ad(display_type):
    box = el("tenping", "", class_="adsbytenping",
             style="width:100%;max-width:768px;margin:0px auto;display:block;",
             tenping_ad_display_type=display_type,
             tenping_ad_client=TENPING_CLIENT)
    return el("div", box + el("p", html.escape(TENPING_NOTICE), class_="adnote"), class_="ad")


TENPING_TOP, TENPING_BOTTOM, TENPING_SCRIPT = "", "", ""
if TENPING_ENABLED:
    TENPING_TOP = tenping_ad(TENPING_TOP_TYPE)
    TENPING_BOTTOM = tenping_ad(TENPING_BOTTOM_TYPE)
    # 스크립트는 페이지에 한 번만 넣으면 됩니다
    TENPING_SCRIPT = el("script", "", async_="async",
                        src="https://ads.tenping.kr/scripts/adsbytenping.min.js")

# [애널리틱스] head에 넣을 태그 만들기 (OFF면 빈 문자열이라 아무것도 안 들어감)
GA_TAGS = ""
if ANALYTICS_ENABLED:
    GA_TAGS = (el("script", "", async_="async",
                  src="https://www.googletagmanager.com/gtag/js?id=" + ANALYTICS_ID)
               + el("script", GA_JS))

# [개인정보] 개인정보(방문 기록) 수집 안내 HTML (애널리틱스와 안내 스위치가 모두 켜져 있을 때만 생성)
PRIVACY_HTML = ""
if ANALYTICS_ENABLED and PRIVACY_NOTICE_ENABLED:
    PRIVACY_HTML = el("p", html.escape(PRIVACY_NOTICE), class_="privacy")

head = (
    meta(charset="utf-8")
    + meta(**{"http-equiv": "Content-Security-Policy", "content": CSP})
    # [텐핑] 광고 실적 확인을 위해 사이트 주소(도메인)만 전달
    + meta(name="referrer", content="origin" if TENPING_ENABLED else "no-referrer")
    + meta(name="viewport", content="width=device-width, initial-scale=1")
    + meta(property="og:title", content="오늘의 AI 위험 뉴스 (" + today + ")")
    + meta(property="og:description", content="AI 통제·정렬·초지능·자율무기 관련 최신 뉴스 모음")
    + meta(property="og:image", content="https://anderson9544.github.io/skynet-news/skynetnews.png")   # [미리보기] 링크 공유 시 대표 이미지
    + el("title", "오늘의 AI 위험 뉴스")
    + GA_TAGS                                 # [애널리틱스] 구글 애널리틱스 태그 (측정 ID는 맨 위 ANALYTICS_ID)
    + el("style", CSS)
)
body = (
    el("h1", "🤖 오늘의 AI 위험 뉴스 (" + today + ")")
    + TENPING_TOP                             # [텐핑] 상단 광고 (리스트형)
    + AD_TOP                                  # [큐레이션] 상단 광고 (제목 아래, 뉴스 목록 위)
    + "".join(sections)
    + TENPING_BOTTOM                          # [텐핑] 하단 광고 (큰 광고형)
    + AD_BOTTOM                               # [큐레이션] 하단 광고 (뉴스 목록 아래, 갱신 문구 위)
    + el("p", "마지막 갱신 " + updated, class_="foot")
    + PRIVACY_HTML                            # [개인정보] 방문 기록 수집 안내 (맨 아래, 갱신 문구 밑)
    + TENPING_SCRIPT                          # [텐핑] 광고 스크립트
)
page = LT + "!doctype html" + GT + "\n" + el("html", el("head", head) + el("body", body), lang="ko")
open("index.html", "w", encoding="utf-8").write(page)
print(f"완료: {len(sections)}개 키워드 발행", file=sys.stderr)
