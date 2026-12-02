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
