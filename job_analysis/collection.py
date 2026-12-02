import pandas as pd
import requests
from bs4 import BeautifulSoup
from urllib.parse import quote, urljoin, urlsplit, urlunsplit, parse_qs, urlencode
import time
import datetime
import re


SEARCH_KEYWORDS = [
    "취업 트렌드", "채용 트렌드", "취업 시장", "커리어 트렌드", "AI 채용",
    "신입 채용", "직무 역량", "취업 준비", "공채", "인턴 채용",
    "대기업 채용", "중견기업 채용", "스타트업 채용", "IT 채용", "개발자 채용",
    "데이터 분석 채용", "마케팅 채용", "영업 채용", "기획 채용", "디자인 채용",
    "금융권 채용", "공기업 채용", "외국계 채용", "계약직 채용", "경력직 채용",
    "면접", "자소서", "포트폴리오", "스펙", "직무 경험",
    "역량 면접", "AI 면접", "채용 박람회", "취업 교육", "부트캠프",
    "자격증", "토익", "오픽", "TOEIC", "OPIc", "토익스피킹", "TOEIC Speaking",
    "컴퓨터활용능력", "컴활", "MOS", "워드프로세서", "정보처리기사", "SQLD", "ADsP",
    "빅데이터분석기사", "AWS 자격증", "클라우드 자격증", "한국사능력검정시험",
]

headers = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "Accept-Language": "ko-KR,ko;q=0.9,en-US;q=0.8,en;q=0.7",
}


# 분석에 불필요한 특수문자를 제거하는 함수입니다.
# 크롤링한 HTML 텍스트에는 줄바꿈, 기호, 버튼 문구 등이 섞일 수 있습니다.
# 형태소 분석과 단어 빈도 분석이 안정적으로 이루어지도록 한글, 영문, 숫자 중심의 텍스트만 남깁니다.
def clean_text(text):
    text = str(text)
    text = re.sub(r"[^0-9a-zA-Zㄱ-ㅎㅏ-ㅣ가-힣 .,/%+-]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


# 중복 제거를 위하여 URL의 쿼리 문자열을 제거하는 함수입니다.
# 같은 채용 공고라도 검색어, 페이지 번호, 추적 코드에 따라 URL 뒤쪽 쿼리 문자열이 달라질 수 있습니다.
# 핵심 주소만 비교하면 같은 공고를 중복으로 저장하는 문제를 줄일 수 있습니다.
def normalize_url(url):
    if not url:
        return ""

    parts = urlsplit(url)

    # 사람인은 모든 공고 상세 주소가 /zf_user/jobs/relay/view 형태이고, 실제 공고 번호는 rec_idx 쿼리값에 들어 있습니다.
    # 기존처럼 쿼리 문자열을 전부 제거하면 사람인 공고가 모두 같은 링크로 처리되어 1개만 저장되는 문제가 생깁니다.
    # 따라서 사람인 링크에서는 rec_idx만 남겨 공고별 고유성을 유지합니다.
    if "saramin.co.kr" in parts.netloc and "rec_idx=" in parts.query:
        query = parse_qs(parts.query)
        rec_idx = query.get("rec_idx", [""])[0]
        return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode({"rec_idx": rec_idx}), ""))

    # 인크루트도 상세 주소가 /jobdb_info/jobpost.asp 형태이고, 실제 공고 번호는 job 쿼리값에 들어 있습니다.
    # 쿼리 문자열을 전부 제거하면 인크루트 공고가 하나의 링크로 합쳐지므로 job 값만 남깁니다.
    if "incruit.com" in parts.netloc and "job=" in parts.query:
        query = parse_qs(parts.query)
        job_id = query.get("job", [""])[0]
        return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode({"job": job_id}), ""))

    # 원티드 공고는 /wd/공고번호 형태이므로 쿼리 문자열을 제거해도 공고 고유성이 유지됩니다.
    # 다른 사이트도 추적용 쿼리 문자열을 제거하여 같은 공고가 중복 저장되는 문제를 줄입니다.
    return urlunsplit((parts.scheme, parts.netloc, parts.path, "", ""))


# 검색 결과 페이지의 HTML을 요청하는 함수입니다.
# 사이트별 수집 함수에서 반복적으로 사용하는 요청 과정을 하나의 함수로 묶어 코드 중복을 줄입니다.
# 상태 코드를 출력하여 어느 사이트나 페이지에서 접근 문제가 발생했는지 확인할 수 있게 합니다.
def get_html(url):
    print("-접속:", url)
    res = requests.get(url, headers=headers, timeout=20)
    print("-상태 코드:", res.status_code)
    res.raise_for_status()
    return res.text


# 여러 CSS 선택자 중 처음 발견되는 텍스트를 반환하는 함수입니다.
# 채용 사이트마다 제목, 기업명, 지역을 표시하는 태그 구조가 다르므로 여러 후보 선택자를 순서대로 확인합니다.
# 이 방식은 사이트 구조가 조금 달라도 가능한 범위에서 값을 가져오기 위한 처리입니다.
def first_text(parent, selectors):
    for selector in selectors:
        el = parent.select_one(selector)
        if el and el.get_text(strip=True):
            return el.get_text(" ", strip=True)
    return ""


# 여러 CSS 선택자 중 처음 발견되는 링크를 반환하는 함수입니다.
# 공고 상세 페이지 링크는 사이트별로 다른 태그에 들어 있으므로 여러 후보를 확인합니다.
# 상대경로로 제공되는 링크는 urljoin을 이용하여 완전한 주소로 변환합니다.
def first_link(parent, selectors, base_url):
    for selector in selectors:
        el = parent.select_one(selector)
        if el and el.get("href"):
            return urljoin(base_url, el.get("href"))
    return ""


class PostingCollector:
    def __init__(self, target_count=4000, detail_fetch_limit=500):
        self.target_count = target_count
        self.detail_fetch_limit = detail_fetch_limit
        self.detail_fetch_count = 0
        self.job_data = []
        self.seen_links = set()

    def unique_count(self):
        return len(self.seen_links)

    def target_reached(self):
        return self.unique_count() >= self.target_count

    def get_detail_and_comments(self, site, link):

        # 상세 페이지 링크가 없거나 이미 제한 개수만큼 상세 페이지를 수집한 경우에는 빈 값을 반환합니다.
        # 목록 페이지 수집은 계속 진행하되, 상세 페이지 요청만 제한하여 전체 실행 시간이 너무 길어지는 것을 방지합니다.
        if not link or self.detail_fetch_count >= self.detail_fetch_limit:
            return "", ""

        try:
            # 원티드는 공고 상세 페이지도 자바스크립트 렌더링 비중이 높으므로 공개 상세 API를 먼저 사용합니다.
            # 이 API에서 직무 소개, 주요 업무, 자격 요건, 우대 사항을 가져오면 HTML 파싱보다 상세 내용 수집률이 높아집니다.
            if site == "wanted" and "/wd/" in link:
                job_id = link.rstrip("/").split("/")[-1]
                api_url = f"https://www.wanted.co.kr/api/chaos/jobs/v1/{job_id}/details"
                res = requests.get(api_url, headers=headers, timeout=15)
                self.detail_fetch_count += 1
                if res.status_code == 200:
                    job = res.json().get("job", {})
                    detail = job.get("detail", {}) or {}
                    detail_parts = [
                        detail.get("intro", ""),
                        detail.get("main_tasks", ""),
                        detail.get("requirements", ""),
                        detail.get("preferred_points", ""),
                        detail.get("benefits", "")
                    ]
                    detail_text = " ".join([str(part) for part in detail_parts if part])
                    return clean_text(detail_text[:3000]), ""

            # 상세 페이지는 검색 결과 목록보다 구조가 복잡하지만, 자격요건과 우대사항 등 분석 가치가 높은 정보가 들어 있습니다.
            # timeout을 설정하여 특정 페이지 응답이 늦을 때 전체 수집이 멈추지 않도록 합니다.
            html = requests.get(link, headers=headers, timeout=15).text
            self.detail_fetch_count += 1
            soup = BeautifulSoup(html, "html.parser")

            # 사이트별 상세 페이지 구조가 다르기 때문에 사이트마다 가능한 상세 영역 선택자를 따로 지정합니다.
            # 앞쪽 선택자에서 원하는 내용이 잡히지 않을 경우 뒤쪽 선택자를 차례대로 확인합니다.
            detail_selectors = {
                "saramin": [".wrap_jview", ".job_view", ".cont_recruit", ".description", "main"],
                "jobkorea": ["[grid-area='content']", ".recruitment-detail", ".tbDetailWrap", ".artReadJobSum", "main"],
                "incruit": [".section_view_jobdetail", ".jobcview_detail", ".job_info_detail", ".description", "main"],
                "linkedin": [".show-more-less-html__markup", ".description__text", "main"],
                "wanted": ["main", "article"],
                "jobplanet": ["main", "article"],
            }

            # 댓글, 리뷰, 답글, 면접 후기처럼 보이는 공개 영역을 찾기 위한 후보 선택자입니다.
            # 단, 로그인이 필요한 비공개 리뷰는 이 방식으로 수집하지 않습니다.
            comment_selectors = [
                ".comment", ".comments", ".reply", ".review", ".reviews", ".interview", ".qna", ".txt_review"
            ]

            detail_text = ""
            for selector in detail_selectors.get(site, ["main", "article", "body"]):
                el = soup.select_one(selector)
                # 여러 후보 영역 중 가장 긴 텍스트를 선택합니다.
                # 상세 페이지에서는 제목이나 버튼 영역보다 본문 영역이 더 길게 나타나는 경우가 많기 때문입니다.
                if el and len(el.get_text(" ", strip=True)) > len(detail_text):
                    detail_text = el.get_text(" ", strip=True)

            comments = []
            for selector in comment_selectors:
                # 댓글성 텍스트가 매우 많을 수 있으므로 선택자별 상위 20개만 확인합니다.
                # 과도한 댓글 수집으로 실행 시간이 늘어나는 것을 막기 위한 제한입니다.
                for el in soup.select(selector)[:20]:
                    text = el.get_text(" ", strip=True)
                    if text and len(text) > 5:
                        comments.append(text)

            # 너무 긴 상세 텍스트는 CSV 파일 크기를 불필요하게 키울 수 있으므로 일정 길이까지만 저장합니다.
            # 핵심 단어 분석에는 앞부분의 상세요강만으로도 충분한 경우가 많습니다.
            return clean_text(detail_text[:3000]), clean_text(" | ".join(comments)[:1500])

        except Exception:
            # 상세 페이지 수집 실패가 전체 크롤링 실패로 이어지지 않도록 빈 값을 반환합니다.
            # 사이트 차단이나 일시적인 네트워크 오류가 있어도 목록 데이터는 계속 확보할 수 있습니다.
            return "", ""


    # 수집한 공고 정보를 최종 데이터 목록에 추가하는 함수입니다.
    # 제목과 링크가 없는 자료는 분석 대상으로 보기 어려우므로 저장하지 않습니다.
    # 상세 텍스트와 댓글성 텍스트를 함께 저장하여 이후 단어 빈도, 토픽, 감성분석에서 더 풍부한 텍스트를 사용할 수 있게 합니다.
    def append_job(self, site, keyword, title, company, location, docs, link):
        # 제목과 링크는 채용 공고를 식별하는 최소 정보입니다.
        # 둘 중 하나라도 없으면 이후 중복 제거와 원문 확인이 어렵기 때문에 저장하지 않습니다.
        if not title or not link:
            return

        # 추적용 쿼리 문자열을 제거하여 같은 공고가 다른 URL처럼 보이는 문제를 줄입니다.
        link = normalize_url(link)

        # 여러 검색어 또는 여러 페이지에서 같은 공고가 반복될 수 있으므로 링크 기준으로 중복을 제거합니다.
        # 중복을 제거해야 특정 공고의 단어가 과도하게 반복 집계되는 것을 막을 수 있습니다.
        if link in self.seen_links:
            return

        # 검색 결과 목록에서 얻기 어려운 상세요강과 공개 댓글성 텍스트를 추가로 수집합니다.
        detail_text, comments = self.get_detail_and_comments(site, link)

        self.seen_links.add(link)
        self.job_data.append([
            site,
            keyword,
            clean_text(title),
            clean_text(company),
            clean_text(location),
            clean_text(docs),
            detail_text,
            comments,
            link,
            datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ])

    def collect_saramin(self, keyword, pages=30):
        # 함수 실행 전 누적 데이터 개수를 저장하여, 해당 검색어에서 새로 수집된 건수를 계산합니다.
        before_count = len(self.job_data)

        # 검색어에 포함된 한글과 공백을 URL에서 사용할 수 있도록 인코딩합니다.
        encoded_keyword = quote(keyword)

        for page in range(1, pages + 1):
            # 목표 수집량에 도달하면 추가 요청을 멈춥니다.
            # 불필요한 네트워크 요청을 줄이고 실행 시간을 관리하기 위한 조건입니다.
            if self.target_reached():
                break
            search_url = (
                f"https://www.saramin.co.kr/zf_user/search/recruit?searchword={encoded_keyword}"
                f"&recruitPage={page}&recruitSort=reg_dt"
            )

            # 검색 결과 페이지 HTML을 가져온 뒤 BeautifulSoup으로 파싱합니다.
            # BeautifulSoup을 사용하면 CSS 선택자로 원하는 공고 카드와 링크를 찾을 수 있습니다.
            html = get_html(search_url)
            soup = BeautifulSoup(html, "html.parser")
            # 사람인은 검색 결과의 각 공고가 div.item_recruit 영역에 정리되어 있어 이 선택자를 사용합니다.
            # 해당 영역 안에서 제목, 기업명, 지역, 직무 분야를 각각 추출합니다.
            articles = soup.select("div.item_recruit")

            for article in articles:
                title = first_text(article, ["h2.job_tit a", "a.str_tit", "a[href*='/zf_user/jobs/relay/view']"])
                company = first_text(article, ["strong.corp_name a", ".corp_name a"])
                location = first_text(article, ["div.job_condition span", "p.job_condition span"])
                docs = first_text(article, ["div.job_sector", "div.job_condition", "p.job_sector"])
                link = first_link(article, ["h2.job_tit a", "a.str_tit", "a[href*='/zf_user/jobs/relay/view']"], "https://www.saramin.co.kr")
                self.append_job("saramin", keyword, title, company, location, docs, link)

            # 짧은 대기 시간을 두어 사이트에 과도하게 빠른 요청을 보내지 않도록 합니다.
            # 이는 차단 가능성을 낮추고 수집 과정의 안정성을 높이기 위한 처리입니다.
            time.sleep(1)

        print(f"-사람인 {keyword} 수집 건수:", len(self.job_data) - before_count)


    # 잡코리아 공개 채용 검색 결과를 수집하는 함수입니다.
    def collect_jobkorea(self, keyword, pages=30):
        # 함수 실행 전 누적 데이터 개수를 저장하여, 해당 검색어에서 새로 수집된 건수를 계산합니다.
        before_count = len(self.job_data)

        # 검색어에 포함된 한글과 공백을 URL에서 사용할 수 있도록 인코딩합니다.
        encoded_keyword = quote(keyword)

        for page in range(1, pages + 1):
            # 목표 수집량에 도달하면 추가 요청을 멈춥니다.
            # 불필요한 네트워크 요청을 줄이고 실행 시간을 관리하기 위한 조건입니다.
            if self.target_reached():
                break
            search_url = f"https://www.jobkorea.co.kr/Search/?stext={encoded_keyword}&tabType=recruit&Page_No={page}"

            # 검색 결과 페이지 HTML을 가져온 뒤 BeautifulSoup으로 파싱합니다.
            # BeautifulSoup을 사용하면 CSS 선택자로 원하는 공고 카드와 링크를 찾을 수 있습니다.
            html = get_html(search_url)
            soup = BeautifulSoup(html, "html.parser")
            # 잡코리아는 공고 상세 링크에 /Recruit/GI_Read 패턴이 포함됩니다.
            # 카드 전체 선택자보다 링크 패턴이 더 안정적으로 잡히므로 링크를 중심으로 수집합니다.
            links = soup.select("a[href*='/Recruit/GI_Read']")

            for a in links:
                title = a.get_text(" ", strip=True)
                # 링크 텍스트가 비어 있거나 너무 짧으면 실제 공고 제목이 아닐 가능성이 높으므로 제외합니다.
                if len(title) < 2:
                    continue
                link = urljoin("https://www.jobkorea.co.kr", a.get("href"))
                # 링크 주변의 부모 영역을 함께 가져오면 제목 외에 기업명, 조건, 요약 설명을 확보할 수 있습니다.
                box = a.find_parent(["article", "li", "div"])
                docs = box.get_text(" ", strip=True) if box else title
                company = ""
                if box:
                    company = first_text(box, ["a[href*='/Company']", ".name", ".corp", ".company"])
                self.append_job("jobkorea", keyword, title, company, "", docs, link)

            # 짧은 대기 시간을 두어 사이트에 과도하게 빠른 요청을 보내지 않도록 합니다.
            # 이는 차단 가능성을 낮추고 수집 과정의 안정성을 높이기 위한 처리입니다.
            time.sleep(1)

        print(f"-잡코리아 {keyword} 수집 건수:", len(self.job_data) - before_count)

    def collect_jobplanet(self, keyword, pages=10):
        # 함수 실행 전 누적 데이터 개수를 저장하여, 해당 검색어에서 새로 수집된 건수를 계산합니다.
        before_count = len(self.job_data)

        # 검색어에 포함된 한글과 공백을 URL에서 사용할 수 있도록 인코딩합니다.
        encoded_keyword = quote(keyword)

        for page in range(1, pages + 1):
            # 목표 수집량에 도달하면 추가 요청을 멈춥니다.
            # 불필요한 네트워크 요청을 줄이고 실행 시간을 관리하기 위한 조건입니다.
            if self.target_reached():
                break
            search_url = f"https://www.jobplanet.co.kr/search?query={encoded_keyword}&category=posting&page={page}"

            # 검색 결과 페이지 HTML을 가져온 뒤 BeautifulSoup으로 파싱합니다.
            # BeautifulSoup을 사용하면 CSS 선택자로 원하는 공고 카드와 링크를 찾을 수 있습니다.
            html = get_html(search_url)
            soup = BeautifulSoup(html, "html.parser")
            # 잡플래닛은 검색 결과가 동적으로 구성되는 경우가 있어 공개 HTML에서 확인되는 채용 및 기업 링크를 함께 수집합니다.
            # 기업 리뷰와 면접 후기는 대부분 로그인이 필요하므로 공개 링크와 텍스트만 사용합니다.
            links = soup.select("a[href*='/job'], a[href*='/companies']")

            for a in links:
                title = a.get_text(" ", strip=True)
                # 링크 텍스트가 비어 있거나 너무 짧으면 실제 공고 제목이 아닐 가능성이 높으므로 제외합니다.
                if len(title) < 2:
                    continue
                link = urljoin("https://www.jobplanet.co.kr", a.get("href"))
                # 링크 주변의 부모 영역을 함께 가져오면 제목 외에 기업명, 조건, 요약 설명을 확보할 수 있습니다.
                box = a.find_parent(["article", "li", "div"])
                docs = box.get_text(" ", strip=True) if box else title
                self.append_job("jobplanet", keyword, title, "", "", docs, link)

            # 짧은 대기 시간을 두어 사이트에 과도하게 빠른 요청을 보내지 않도록 합니다.
            # 이는 차단 가능성을 낮추고 수집 과정의 안정성을 높이기 위한 처리입니다.
            time.sleep(1)

        print(f"-잡플래닛 {keyword} 수집 건수:", len(self.job_data) - before_count)


    # 원티드 공개 채용 검색 결과를 수집하는 함수입니다.
    # 원티드 공개 채용 공고를 수집하는 함수입니다.
    def collect_wanted(self, keyword, pages=15):
        # 함수 실행 전 누적 데이터 개수를 저장하여, 해당 검색어에서 새로 수집된 건수를 계산합니다.
        before_count = len(self.job_data)

        # 원티드 검색 화면은 자바스크립트로 공고를 동적으로 렌더링하기 때문에 HTML 링크 수집 방식으로는 공고가 거의 잡히지 않습니다.
        # 따라서 브라우저 화면에서 사용하는 공개 API를 활용하여 최신 공고 목록을 가져옵니다.
        # query 파라미터 검색은 응답이 없거나 제한되는 경우가 있어, 최신 공고 목록을 수집한 뒤 제목과 직무 설명을 분석 자료로 사용합니다.
        limit = 20

        for page in range(pages):
            # 목표 수집량에 도달하면 추가 요청을 멈춥니다.
            # 불필요한 네트워크 요청을 줄이고 실행 시간을 관리하기 위한 조건입니다.
            if self.target_reached():
                break

            offset = page * limit
            api_url = (
                "https://www.wanted.co.kr/api/v4/jobs?country=kr"
                "&job_sort=job.latest_order&locations=all&years=-1"
                f"&limit={limit}&offset={offset}"
            )

            print("-접속:", api_url)
            res = requests.get(api_url, headers=headers, timeout=20)
            print("-상태 코드:", res.status_code)
            res.raise_for_status()
            data = res.json().get("data", [])

            if len(data) == 0:
                break

            for item in data:
                job_id = item.get("id")
                title = item.get("position", "")
                company_info = item.get("company", {}) or {}
                company = company_info.get("name", "")
                industry = company_info.get("industry_name", "")
                address = item.get("address", {}) or {}
                location = address.get("full_location") or " ".join([str(address.get("location", "")), str(address.get("district", ""))]).strip()
                annual_from = item.get("annual_from")
                annual_to = item.get("annual_to")
                docs = f"산업 {industry} 경력 {annual_from}년 이상 {annual_to}년 이하"
                link = f"https://www.wanted.co.kr/wd/{job_id}" if job_id else ""

                self.append_job("wanted", keyword, title, company, location, docs, link)

            # 짧은 대기 시간을 두어 사이트에 과도하게 빠른 요청을 보내지 않도록 합니다.
            # API 요청도 반복적으로 보내면 차단될 수 있으므로 검색 HTML 수집보다 짧지만 일정한 간격을 둡니다.
            time.sleep(0.5)

        print(f"-원티드 {keyword} 수집 건수:", len(self.job_data) - before_count)


def collect_postings(output_path, *, target_count=4000, detail_fetch_limit=500):
    collector = PostingCollector(target_count, detail_fetch_limit)
    print("-데이터 수집 시작")

    for keyword in SEARCH_KEYWORDS:
        if collector.target_reached():
            break

        print("\n검색어:", keyword)

        for collect_func, page_count in [
            (collector.collect_saramin, 40),
            (collector.collect_jobkorea, 40),
            (collector.collect_jobplanet, 10),
            (collector.collect_wanted, 15),
        ]:
            # 목표 수집량에 도달하면 추가 요청을 멈춥니다.
            # 불필요한 네트워크 요청을 줄이고 실행 시간을 관리하기 위한 조건입니다.
            if collector.target_reached():
                break
            try:
                collect_func(keyword, page_count)
                print("-현재 누적 고유 링크 수:", collector.unique_count())
            except Exception as e:
                print("-수집 실패:", collect_func.__name__, keyword, e)

    print("\n-데이터 수집 완료")

    # 수집한 자료를 데이터프레임으로 변환합니다.
    # 리스트 형태의 원자료를 표 형태로 바꾸어 CSV 저장, 전처리, 형태소 분석에 사용할 수 있게 합니다.
    # 같은 링크가 다시 들어온 경우를 대비해 저장 직전에도 한 번 더 중복을 제거합니다.
    df = pd.DataFrame(
        collector.job_data,
        columns=["Site", "Keyword", "Title", "Company", "Location", "Docs", "DetailText", "Comments", "Link", "CollectedAt"]
    )

    if len(df) > 0:
        df = df.drop_duplicates(subset=["Site", "Link"]).reset_index(drop=True)

    df.to_csv(output_path, index=False, encoding="utf-8-sig")
    print("-저장 완료:", output_path)
    print("-목표 수집 건수:", collector.target_count)
    print("-전체 수집 건수:", len(df))
    print("-상세 페이지 수집 건수:", collector.detail_fetch_count)

    return df
