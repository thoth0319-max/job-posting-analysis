import re

from kiwipiepy import Kiwi
from tqdm import tqdm

from .tables import COMPARISON_SITES, save_csv_korean


def preprocess_postings(df):
    # 사이트별 비교 대상만 남깁니다.
    # LinkedIn과 인크루트는 수집 건수가 적어 사이트 간 비교에서 대표성이 낮으므로 분석 대상에서 제외합니다.
    # 이 처리는 df 내부 분석용 데이터에만 적용되며, 결과 파일 저장 시점에는 필요한 파일만 한글 컬럼명으로 저장합니다.
    if 'Site' in df.columns:
        before_site_filter = len(df)
        df = df[df['Site'].isin(COMPARISON_SITES)].reset_index(drop=True)
        print('사이트 비교 대상 필터링:', before_site_filter, '->', len(df))

    # 수집된 텍스트 컬럼에서 분석에 불필요한 특수문자를 제거합니다.
    # 크롤링 데이터에는 HTML에서 가져온 버튼 문구, 기호, 줄바꿈, 불필요한 특수문자가 섞여 있을 수 있습니다.
    # 이러한 문자가 남아 있으면 형태소 분석기가 단어를 잘못 분리하거나 의미 없는 토큰이 증가할 수 있으므로 정리합니다.
    for col in ['Title', 'Company', 'Location', 'Docs', 'DetailText', 'Comments']:
        # 사이트별 수집 결과에 따라 특정 컬럼이 없을 수 있으므로, 없는 컬럼은 빈 문자열 컬럼으로 만들어 줍니다.
        # 이렇게 하면 이후 Text 통합 과정에서 KeyError가 발생하지 않습니다.
        if col not in df.columns:
            df[col] = ''

        # 각 컬럼의 값을 문자열로 바꾼 뒤 한글, 영문, 숫자, 공백만 남깁니다.
        # 분석 목적이 취업 트렌드 단어 추출이므로 문장부호보다 단어 자체를 남기는 데 초점을 둡니다.
        for i in range(len(df)):
            df.loc[i, col] = re.sub(r"[^0-9a-zA-Zㄱ-ㅎㅏ-ㅣ가-힣 ]", '', str(df.loc[i, col]))

    # 분석용 통합 텍스트를 생성합니다.
    # 제목만 사용하면 실제 직무 설명, 우대사항, 기업명, 지역 정보가 분석에서 빠질 수 있습니다.
    # 따라서 여러 텍스트 컬럼을 합쳐 Text 컬럼을 만들고, 이후 형태소 분석과 감성분석의 기본 자료로 사용합니다.
    if len(df) > 0:
        df['Text'] = (df['Title'] + ' ' + df['Company'] + ' ' + df['Location'] + ' ' + df['Docs'] + ' ' + df['DetailText'] + ' ' + df['Comments']).str.strip()

    # 제목이 너무 짧거나 비어 있는 행은 분석 가치가 낮으므로 제거합니다.
    # 제목은 공고를 식별하는 가장 기본적인 정보이므로, 제목이 없거나 한 글자 수준인 행은 정상적인 채용 정보로 보기 어렵습니다.
    # 이런 행을 남겨두면 이후 단어 빈도 분석에서 빈 값이나 의미 없는 값이 포함될 수 있습니다.
    for i in range(len(df)):
        if (len(str(df['Title'][i])) < 2 or str(df['Title'][i]).isspace() == True):
            df = df.drop(i)

    # 행을 삭제한 뒤에는 인덱스가 중간중간 비게 되므로 다시 0부터 순서대로 정리합니다.
    # 인덱스를 정리해야 이후 반복문에서 행 접근이 안정적으로 이루어집니다.
    if len(df) > 0:
        df = df.reset_index(drop=True)

    # 정제된 데이터를 별도 CSV 파일로 저장합니다.
    # 원자료(crawled_recruitment_posts_raw.csv)는 그대로 보존하고, 전처리가 끝난 분석용 파일을 따로 저장하기 위한 과정입니다.
    column_korean_name = {'Site': '사이트', 'Keyword': '검색어', 'Title': '공고제목', 'Company': '회사명', 'Location': '근무지역', 'Docs': '요약내용', 'DetailText': '상세내용', 'Comments': '댓글성텍스트', 'Link': '링크', 'CollectedAt': '수집일시', 'Text': '통합텍스트', 'sentiword': '감성어', 'senti_values': '감성값', 'sentiment_score': '감성점수', 'sentiment_label': '감성분류', 'nrc_words': 'NRC감정어', 'nrc_values': 'NRC감정값'}
    save_csv_korean(df, "01_cleaned_recruitment_posts.csv", column_korean_name=column_korean_name)
    print("-저장 완료: 01_cleaned_recruitment_posts.csv")

    return df


def extract_nouns(df):
    # Kiwi 형태소 분석기 객체를 생성합니다.
    # 한국어는 조사와 어미가 붙는 형태가 많기 때문에 단순 띄어쓰기만으로는 의미 단위를 정확히 나누기 어렵습니다.
    # Kiwi를 사용하면 텍스트를 품사 단위로 분리하고, 그중 명사만 추출할 수 있습니다.
    kiwi = Kiwi()

    # 제목과 본문 통합 텍스트의 형태소 분석 결과를 저장할 리스트입니다.
    # 전체 품사 결과와 명사만 추출한 결과를 나누어 저장하여 필요에 따라 확인할 수 있게 합니다.
    title_token_noun = []
    df_token_noun = []

    for i in tqdm(range(len(df))):
        title_text = str(df['Title'][i])
        docs_text = str(df['Text'][i]) if 'Text' in df.columns else str(df['Docs'][i])

        title_tokens = kiwi.tokenize(title_text)
        docs_tokens = kiwi.tokenize(docs_text)



        title_nouns = [t.form for t in title_tokens if t.tag in ['NNG', 'NNP'] and len(t.form) > 1]
        docs_nouns = [t.form for t in docs_tokens if t.tag in ['NNG', 'NNP'] and len(t.form) > 1]

        title_token_noun.append(title_nouns)
        df_token_noun.append(docs_nouns)

    return title_token_noun, df_token_noun


def load_stopwords(stopword_path):
    with stopword_path.open(encoding="utf-8") as source:
        st = source.readlines()

    stopwords = [x.strip() for x in st]

    # 취업 사이트와 채용 공고에서 반복적으로 등장하지만 분석 의미가 약한 단어입니다.
    # 예를 들어 '채용', '공고', '지원'은 거의 모든 자료에 반복되므로 실제 직무나 트렌드를 구분하는 데 도움을 주기 어렵습니다.
    # 플랫폼명도 수집 출처를 나타낼 뿐 취업 트렌드 자체를 설명하는 단어가 아니므로 제거합니다.
    job_stopwords = [
        "취업", "트렌드", "채용", "공고", "모집", "지원", "사람인", "잡플래닛", "링크드인",
        "linkedin", "saramin", "jobplanet", "회사", "기업", "근무", "경력", "신입", "정규직",
        "계약직", "인턴", "채용공고", "공채", "인크루트", "잡코리아", "원티드", "wanted",
        "채용정보", "구인", "구직", "취업사이트", "취업포털", "취업정보", "취업공고",
        "취업알선", "취업지원", "취업박람회", "등록", "관심기업", "입사지원", "스크랩",
        "상세요강", "자격요건", "우대사항", "근무조건", "전형절차", "접수기간", "담당업무",
        "근무지", "급여", "학력", "무관", "이상", "이하", "년차", "년", "개월"
    ]

    # 광고성 또는 홍보성 문구를 제거하기 위한 불용어입니다.
    # 일부 검색 결과에는 교육 홍보, 체험단, 제휴 링크, 이벤트성 문구가 포함될 수 있습니다.
    # 이런 단어가 남으면 실제 채용 시장의 직무·역량 흐름보다 광고 문구가 분석 결과에 크게 반영될 수 있으므로 제외합니다.
    ad_stopwords = [
        "광고", "협찬", "홍보", "체험단", "원고료", "제공받아", "지원받아", "소정의",
        "수수료", "제휴", "파트너스", "후원", "유료광고", "무료체험", "무료교육",
        "이벤트", "프로모션", "브랜드", "업체", "상품", "서비스", "혜택", "쿠폰",
        "할인", "신청하기", "바로가기", "문의", "상담", "상담신청", "무료상담",
        "sponsored", "sponsor", "ad", "ads", "promotion", "event", "marketing",
        "이 글은", "본 포스팅은", "포스팅은", "대가를", "제공받았습니다", "지원받았습니다",
        "협찬받아", "광고입니다", "홍보성", "제휴링크", "파트너스활동", "커미션"
    ]

    # 불용어 목록을 하나로 통합하고 중복을 제거합니다.
    # 중복 단어가 있어도 분석 결과에는 영향을 주지 않지만, 목록 관리를 깔끔하게 하기 위해 set을 사용합니다.
    stopwords = list(set(stopwords + job_stopwords + ad_stopwords))

    return set(stopwords)


def filter_stopwords(documents, stopwords):
    return [[word for word in words if word not in stopwords] for words in documents]
