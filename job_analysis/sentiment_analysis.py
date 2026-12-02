import json
import re

import pandas as pd
from tqdm import tqdm

from .tables import save_csv_korean


def analyze_sentiment(df, dictionary_path):
    with dictionary_path.open(encoding="utf-8") as json_file:
        sentiword = json.load(json_file)

    # 분석 속도를 높이기 위하여 길이가 2 이상인 감성어만 사용합니다.
    senti_entries = [
        (s['word'], int(s['polarity']))
        for s in sentiword
        if len(s.get('word', '')) > 1 and str(s.get('polarity', '')).lstrip('-').isdigit()
    ]

    s_word = []
    values = []
    score = []

    for text in tqdm(df['Text'] if 'Text' in df.columns else df['Docs']):
        text = str(text)
        temp_s_word = []
        temp_value = []

        for word, polarity in senti_entries:
            if word in text:
                temp_s_word.append(word)
                temp_value.append(polarity)

        s_word.append(temp_s_word)
        values.append(temp_value)
        score.append(sum(temp_value) / len(temp_value) if len(temp_value) > 0 else 0)

    df['sentiword'] = s_word
    df['senti_values'] = values
    df['sentiment_score'] = score

    # 점수 기준으로 감성 분류를 부여합니다.
    df['sentiment_label'] = df['sentiment_score'].apply(
        lambda x: 'positive' if x > 0 else ('negative' if x < 0 else 'neutral')
    )

    sentiment_summary = df['sentiment_label'].value_counts().reset_index()
    sentiment_summary.columns = ['sentiment_label', 'count']

    column_korean_name = {'Site': '사이트', 'Keyword': '검색어', 'Title': '공고제목', 'Company': '회사명', 'Location': '근무지역', 'Docs': '요약내용', 'DetailText': '상세내용', 'Comments': '댓글성텍스트', 'Link': '링크', 'CollectedAt': '수집일시', 'Text': '통합텍스트', 'sentiword': '감성어', 'senti_values': '감성값', 'sentiment_score': '감성점수', 'sentiment_label': '감성분류', 'nrc_words': 'NRC감정어', 'nrc_values': 'NRC감정값'}
    value_korean_name = {'sentiment_label': {'positive': '긍정', 'negative': '부정', 'neutral': '중립'}}
    save_csv_korean(df, '19_sentiword_sentiment_result.csv', column_korean_name=column_korean_name, value_korean_name=value_korean_name)
    column_korean_name = {'sentiment_label': '감성분류', 'count': '빈도'}
    value_korean_name = {'sentiment_label': {'positive': '긍정', 'negative': '부정', 'neutral': '중립'}}
    save_csv_korean(sentiment_summary, '20_sentiword_sentiment_summary.csv', column_korean_name=column_korean_name, value_korean_name=value_korean_name)

    print('-저장 완료: 19_sentiword_sentiment_result.csv')
    print('-저장 완료: 20_sentiword_sentiment_summary.csv')

    return sentiment_summary


def analyze_emotions(df, dictionary_path):

    # NRC 한국어 감정사전은 다음 순서로 구성되어 있습니다.
    # English Word, anger, anticipation, disgust, fear, joy, negative, positive, sadness, surprise, trust, Korean Word
    # 이전 코드에서는 Korean Word 컬럼 위치를 잘못 지정하여 감정어 매칭이 거의 되지 않았습니다.
    nrc = pd.read_table(dictionary_path, engine='python', header=0, sep='	', dtype=str)

    # 파일의 원래 컬럼명을 분석에 사용하기 쉬운 형태로 정리합니다.
    nrc.columns = [
        'English Word', 'Anger', 'Anticipation', 'Disgust', 'Fear', 'Joy',
        'Negative', 'Positive', 'Sadness', 'Surprise', 'Trust', 'Korean Word'
    ]

    emotion_cols = ['Anger', 'Anticipation', 'Disgust', 'Fear', 'Joy', 'Sadness', 'Surprise', 'Trust', 'Negative', 'Positive']

    # 감정 점수 컬럼을 숫자로 변환합니다.
    # 혹시 숫자가 아닌 값이 섞여 있으면 결측치로 처리한 뒤 제거합니다.
    for col in emotion_cols:
        nrc[col] = pd.to_numeric(nrc[col], errors='coerce')

    nrc = nrc.dropna(subset=emotion_cols + ['Korean Word']).reset_index(drop=True)

    # 한국어 단어가 너무 짧으면 일반 글자와 우연히 매칭될 가능성이 높으므로 2글자 이상만 사용합니다.
    # 감정값이 하나도 없는 단어는 분석에 영향을 주지 않으므로 제외합니다.
    nrc_entries = []
    for i in range(len(nrc)):
        word = str(nrc['Korean Word'].iloc[i]).strip()
        word = re.sub(r'\s+', '', word)
        values = list(map(int, nrc.loc[i, emotion_cols].tolist()))

        if len(word) > 1 and sum(values) > 0:
            nrc_entries.append((word, values))

    print('NRC 감정어 사전 단어 수:', len(nrc_entries))

    nrc_words = []
    nrc_values = []
    matched_doc_count = 0

    # Text 컬럼이 있으면 제목, 본문, 상세내용, 댓글성 텍스트가 합쳐진 Text를 사용합니다.
    # Text 컬럼이 없다면 최소한 Docs 컬럼을 사용하여 분석이 중단되지 않게 합니다.
    text_series = df['Text'] if 'Text' in df.columns else df['Docs']

    for text in tqdm(text_series):
        text = str(text)
        text_no_space = re.sub(r'\s+', '', text)
        temp_words = []
        temp_values = [0] * len(emotion_cols)

        for word, emo_values in nrc_entries:
            # 한국어 감정어는 띄어쓰기 차이 때문에 매칭이 누락될 수 있으므로 공백 제거 텍스트에서도 확인합니다.
            if word in text_no_space:
                temp_words.append(word)
                temp_values = [x + y for x, y in zip(temp_values, emo_values)]

        if len(temp_words) > 0:
            matched_doc_count += 1

        nrc_words.append(temp_words)
        nrc_values.append(temp_values)

    df['nrc_words'] = nrc_words
    df['nrc_values'] = nrc_values

    # 전체 감정 점수를 합산합니다.
    emotion_total = [0] * len(emotion_cols)
    for values in nrc_values:
        emotion_total = [x + y for x, y in zip(emotion_total, values)]

    nrc_summary = pd.DataFrame({
        'emotion': emotion_cols,
        'count': emotion_total
    }).sort_values('count', ascending=False)

    # 감정어가 하나도 매칭되지 않는 경우 원인을 확인할 수 있도록 안내 문구를 출력합니다.
    print('감정어가 매칭된 문서 수:', matched_doc_count)
    print('전체 감정 점수 합계:', sum(emotion_total))

    if sum(emotion_total) == 0:
        print('NRC 감정어가 매칭되지 않았습니다. Text 컬럼 생성 여부와 전처리 결과를 확인해야 합니다.')

    column_korean_name = {'Site': '사이트', 'Keyword': '검색어', 'Title': '공고제목', 'Company': '회사명', 'Location': '근무지역', 'Docs': '요약내용', 'DetailText': '상세내용', 'Comments': '댓글성텍스트', 'Link': '링크', 'CollectedAt': '수집일시', 'Text': '통합텍스트', 'sentiword': '감성어', 'senti_values': '감성값', 'sentiment_score': '감성점수', 'sentiment_label': '감성분류', 'nrc_words': 'NRC감정어', 'nrc_values': 'NRC감정값'}
    save_csv_korean(df, '21_nrc_emotion_analysis_result.csv', column_korean_name=column_korean_name)
    column_korean_name = {'emotion': '감정', 'count': '빈도'}
    value_korean_name = {'emotion': {'Anger': '분노', 'Anticipation': '기대', 'Disgust': '혐오', 'Fear': '두려움', 'Joy': '기쁨', 'Sadness': '슬픔', 'Surprise': '놀람', 'Trust': '신뢰', 'Negative': '부정', 'Positive': '긍정'}}
    save_csv_korean(nrc_summary, '22_nrc_emotion_summary.csv', column_korean_name=column_korean_name, value_korean_name=value_korean_name)

    print('-저장 완료: 21_nrc_emotion_analysis_result.csv')
    print('-저장 완료: 22_nrc_emotion_summary.csv')

    return nrc_summary
