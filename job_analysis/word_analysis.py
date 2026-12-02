import itertools
import math
from collections import Counter, defaultdict

import pandas as pd

from .tables import save_csv_korean


def count_words(title_token_noun2, df_token_noun2):
    # 불용어 제거가 끝난 명사를 하나의 리스트로 합칩니다.
    title_words = []
    docs_words = []

    for words in title_token_noun2:
        title_words.extend(words)

    for words in df_token_noun2:
        docs_words.extend(words)

    # 단어별 빈도를 계산합니다.
    title_count = Counter(title_words)
    docs_count = Counter(docs_words)

    # 상위 30개 단어를 데이터프레임으로 변환합니다.
    title_top = pd.DataFrame(title_count.most_common(30), columns=['word', 'count'])
    docs_top = pd.DataFrame(docs_count.most_common(30), columns=['word', 'count'])

    # 분석 결과를 CSV 파일로 저장합니다.
    column_korean_name = {'word': '단어', 'count': '빈도'}
    save_csv_korean(title_top, "02_title_top_words.csv", column_korean_name=column_korean_name)
    column_korean_name = {'word': '단어', 'count': '빈도'}
    save_csv_korean(docs_top, "03_posting_text_top_words.csv", column_korean_name=column_korean_name)

    print("-저장 완료: 02_title_top_words.csv")
    print("-저장 완료: 03_posting_text_top_words.csv")

    return title_top, docs_top


def rank_tfidf(df_token_noun2):
    # sklearn 설치 없이 기본 파이썬으로 TF-IDF 점수를 계산합니다.
    df_noun_docs = [words for words in df_token_noun2 if len(words) > 0]
    N = len(df_noun_docs)

    document_frequency = defaultdict(int)
    for words in df_noun_docs:
        for word in set(words):
            document_frequency[word] += 1

    tfidf_scores = defaultdict(float)
    for words in df_noun_docs:
        word_count = Counter(words)
        total_words = len(words)

        for word, count in word_count.items():
            tf = count / total_words
            idf = math.log((N + 1) / (document_frequency[word] + 1)) + 1
            tfidf_scores[word] += tf * idf

    tfidf_result = []
    for word, score in tfidf_scores.items():
        avg_score = score / N if N > 0 else 0
        tfidf_result.append([word, avg_score, document_frequency[word]])

    tfidf_top = pd.DataFrame(
        sorted(tfidf_result, key=lambda x: x[1], reverse=True)[:30],
        columns=["word", "tfidf", "document_frequency"]
    )

    column_korean_name = {'word': '단어', 'tfidf': 'TFIDF점수', 'document_frequency': '문서출현수'}
    save_csv_korean(tfidf_top, "16_tfidf_top_keywords.csv", column_korean_name=column_korean_name)
    print("-저장 완료: 16_tfidf_top_keywords.csv")

    return tfidf_top


def summarize_keyword_terms(df, df_token_noun2, stopwords):
    # sklearn 설치 문제를 피하기 위하여 검색어별 주요 단어를 요약합니다.
    keyword_cluster_rows = []

    for keyword in df["Keyword"].dropna().unique():
        temp_df = df[df["Keyword"] == keyword]

        temp_words = []
        for text in temp_df["Text"].fillna("").astype(str):
            for word in text.split():
                if len(word) > 1 and word not in stopwords:
                    temp_words.append(word)

        top_words = Counter(temp_words).most_common(20)

        keyword_cluster_rows.append({
            "Keyword": keyword,
            "Count": len(temp_df),
            "TopWords": ", ".join([word for word, count in top_words])
        })

    keyword_cluster_summary = pd.DataFrame(keyword_cluster_rows)
    column_korean_name = {'Keyword': '검색어', 'Count': '건수', 'TopWords': '주요단어'}
    save_csv_korean(keyword_cluster_summary, "17_top_words_by_search_keyword.csv", column_korean_name=column_korean_name)

    print("-저장 완료: 17_top_words_by_search_keyword.csv")

    return keyword_cluster_summary


def find_cooccurring_terms(df_token_noun2, stopwords):
    # gensim 설치 없이 단어 동시 출현 빈도를 계산하여 간단한 토픽 후보를 구성합니다.
    word_count = Counter()
    co_words = defaultdict(Counter)

    for words in df_token_noun2:
        unique_words = list(dict.fromkeys([word for word in words if word not in stopwords]))
        word_count.update(unique_words)

        for i, word in enumerate(unique_words):
            for other in unique_words[i+1:i+8]:
                if word != other:
                    co_words[word][other] += 1
                    co_words[other][word] += 1

    seed_words = [word for word, count in word_count.most_common(10)]
    topic_rows = []

    for topic_no, seed in enumerate(seed_words):
        related_words = [word for word, count in co_words[seed].most_common(10)]
        topic_rows.append({
            "topic": topic_no,
            "seed_word": seed,
            "related_words": ", ".join(related_words)
        })

    simple_topics = pd.DataFrame(topic_rows)
    column_korean_name = {'topic': '토픽번호', 'seed_word': '대표단어', 'related_words': '연관단어'}
    save_csv_korean(simple_topics, "18_simple_topic_analysis.csv", column_korean_name=column_korean_name)
    print("-저장 완료: 18_simple_topic_analysis.csv")

    return simple_topics


def build_wordcloud_frequencies(title_token_noun2, df_token_noun2):
    title_noun = list(itertools.chain(*title_token_noun2))
    df_noun = list(itertools.chain(*df_token_noun2))

    title_count = Counter(title_noun)
    df_count = Counter(df_noun)
    title_top = dict(title_count.most_common(100))
    df_top = dict(df_count.most_common(100))

    title_top_df = pd.DataFrame(title_count.most_common(100), columns=["word", "count"])
    df_top_df = pd.DataFrame(df_count.most_common(100), columns=["word", "count"])
    column_korean_name = {'word': '단어', 'count': '빈도'}
    save_csv_korean(title_top_df, "02_title_top_words.csv", column_korean_name=column_korean_name)
    column_korean_name = {'word': '단어', 'count': '빈도'}
    save_csv_korean(df_top_df, "03_posting_text_top_words.csv", column_korean_name=column_korean_name)

    return title_top, df_top


def build_refined_wordcloud_frequencies(title_token_noun2, df_token_noun2):
    # 1차 워드클라우드를 확인한 뒤 추가로 제거할 불용어 목록입니다.
    # 이 단어들은 채용공고 본문에서 자주 나오지만, 취업 트렌드의 핵심 직무나 역량을 설명하기보다는 사이트 공통 문구에 가깝습니다.
    # 따라서 워드클라우드에서 큰 원으로 표시되면 분석자가 실제 핵심 키워드를 파악하는 데 방해가 될 수 있습니다.
    second_stopwords = [
        # 채용 사이트 화면과 버튼에서 반복되는 문구입니다.
        # 공고 자체의 직무 특성보다 사이트 기능을 설명하는 말이므로 워드클라우드에서는 제거합니다.
        "공고등록", "공고관리", "추천공고", "기업정보", "관심기업", "입사지원", "스크랩",
        "로그인", "회원가입", "비회원", "확인", "보기", "닫기", "이전", "다음", "페이지",
        "검색", "결과", "전체", "TOP", "바로가기", "문의", "상담", "상담신청",

        # 채용공고마다 반복되는 형식 문구입니다.
        # 모든 공고에 비슷하게 붙는 표현이라 직무별 차이를 설명하는 데 도움이 적습니다.
        "상세요강", "모집요강", "모집분야", "모집인원", "고용형태", "접수방법", "접수기간",
        "전형절차", "지원자격", "담당업무", "우대조건", "우대사항", "자격요건", "근무조건",
        "근무시간", "근무지", "급여조건", "회사소개", "복리후생", "복지", "혜택",

        # 날짜와 상태를 나타내는 반복 문구입니다.
        # 최신순 수집 여부나 공고 상태 확인에는 필요할 수 있지만, 단어 빈도 분석에서는 의미가 약합니다.
        "오늘", "내일", "수정일", "등록일", "마감일", "시작일", "종료일", "상시채용",
        "진행중", "접수중", "마감", "예정", "기간", "개월", "시간", "요일",

        # 광고, 교육, 홍보성 표현입니다.
        # 취업 준비 관련 검색어로 수집할 때 교육 홍보 문구가 섞일 수 있어 별도로 제거합니다.
        "무료", "이벤트", "쿠폰", "할인", "제휴", "프로모션", "강의", "수강", "교육과정",
        "취업특강", "취업컨설팅", "합격자소서", "체험단", "협찬", "홍보성", "광고성",

        # 너무 넓은 일반 표현입니다.
        # 실제 분석에서는 더 구체적인 기술, 직무, 자격증, 산업 단어를 남기기 위해 제거합니다.
        "가능", "필수", "관련", "업무", "담당", "진행", "운영", "활용", "기반", "분야",
        "부문", "직무", "내용", "조건", "경우", "통해", "위해", "대한", "대상"
    ]

    # 중복 단어를 제거하여 2차 불용어 목록을 정리합니다.
    # set으로 바꾸면 같은 단어가 여러 번 들어가도 한 번만 처리됩니다.
    second_stopwords = set(second_stopwords)

    # 1차 불용어 처리 후 남은 단어 중에서 2차 불용어에 해당하는 단어가 실제로 얼마나 있었는지 확인합니다.
    # 이 표를 저장하면 워드클라우드를 보고 추가 불용어 처리를 했다는 근거 자료로 사용할 수 있습니다.
    title_before_second = list(itertools.chain(*title_token_noun2))
    docs_before_second = list(itertools.chain(*df_token_noun2))

    removed_title_counter = Counter([word for word in title_before_second if word in second_stopwords])
    removed_docs_counter = Counter([word for word in docs_before_second if word in second_stopwords])

    removed_rows = []
    for word in sorted(second_stopwords):
        title_count = removed_title_counter.get(word, 0)
        docs_count = removed_docs_counter.get(word, 0)
        total_count = title_count + docs_count

        if total_count > 0:
            removed_rows.append({
                "제거단어": word,
                "제목출현수": title_count,
                "본문출현수": docs_count,
                "전체출현수": total_count
            })

    second_stopword_check = pd.DataFrame(removed_rows, columns=["제거단어", "제목출현수", "본문출현수", "전체출현수"]).sort_values(
            "전체출현수", ascending=False
        )
    column_korean_name = {'제거단어': '제거단어', '제목출현수': '제목출현수', '본문출현수': '본문출현수', '전체출현수': '전체출현수'}
    save_csv_korean(second_stopword_check, "13_wordcloud_second_stopword_check.csv", column_korean_name=column_korean_name)

    # 2차 불용어를 적용한 명사 목록을 새로 만듭니다.
    # 기존 title_token_noun2와 df_token_noun2는 다른 분석에도 사용되므로 직접 덮어쓰지 않고 별도 변수로 저장합니다.
    title_token_noun3 = []
    df_token_noun3 = []

    for words in title_token_noun2:
        title_token_noun3.append([word for word in words if word not in second_stopwords])

    for words in df_token_noun2:
        df_token_noun3.append([word for word in words if word not in second_stopwords])

    # 2차 불용어 처리 후 워드클라우드에 사용할 상위 단어를 다시 계산합니다.
    # 같은 데이터라도 추가 불용어를 제거하면 직무, 역량, 기술 관련 단어가 더 잘 보일 수 있습니다.
    refined_title_noun = list(itertools.chain(*title_token_noun3))
    refined_docs_noun = list(itertools.chain(*df_token_noun3))

    refined_title_top_dict = dict(Counter(refined_title_noun).most_common(100))
    refined_docs_top_dict = dict(Counter(refined_docs_noun).most_common(100))

    # 2차 불용어 처리 후에도 수업 파일과 같은 WordCloud 방식으로 다시 시각화합니다.
    # 이렇게 하면 1차 워드클라우드와 2차 워드클라우드를 같은 형식으로 비교할 수 있습니다.

    print("-저장 완료: 13_wordcloud_second_stopword_check.csv")
    print("-2차 불용어 처리 후 제목 단어 수:", len(refined_title_noun))
    print("-2차 불용어 처리 후 본문 단어 수:", len(refined_docs_noun))

    return refined_title_top_dict, refined_docs_top_dict, second_stopword_check
