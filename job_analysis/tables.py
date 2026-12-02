# 사이트별 비교에 사용할 최종 분석 대상입니다.
# LinkedIn과 인크루트는 현재 수집량이 너무 적어 사이트별 비교 결과를 왜곡할 수 있으므로 제외합니다.
COMPARISON_SITES = ["saramin", "jobkorea", "wanted", "jobplanet"]

# 결과 파일 저장 시 필요한 컬럼만 한글로 바꾸기 위한 공통 함수입니다.
# 전처리 초반에 모든 컬럼명을 한 번에 바꾸지 않고, 각 결과 파일을 저장하는 셀에서 필요한 컬럼명만 전달합니다.
def to_korean_result_table(data, column_korean_name=None, value_korean_name=None):
    result = data.copy()

    if value_korean_name is not None:
        for column_name, value_map in value_korean_name.items():
            if column_name in result.columns:
                result[column_name] = result[column_name].replace(value_map)

    if column_korean_name is not None:
        result = result.rename(columns=column_korean_name)

    return result

def save_csv_korean(data, file_name, column_korean_name=None, value_korean_name=None):
    # 저장하는 파일마다 필요한 컬럼명만 한글로 바꿉니다.
    # 파일명 앞의 번호는 코드에서 직접 지정하여 생성 순서를 바로 확인할 수 있게 합니다.
    # 원본 데이터프레임은 영어 컬럼명을 유지하여 이후 분석 코드가 안정적으로 작동하게 합니다.
    to_korean_result_table(data, column_korean_name, value_korean_name).to_csv(file_name, index=False, encoding='utf-8-sig')

def read_csv_restore_english(file_name, encoding='utf-8-sig'):
    # 이미 한글 컬럼명으로 저장된 CSV를 다시 분석할 때 영어 컬럼명으로 되돌립니다.
    # 이 함수는 파일을 읽어 분석을 이어가기 위한 보조 함수이며, 저장 시점의 컬럼 변환과는 분리되어 있습니다.
    import pandas as pd

    restore_column_name = {
        '사이트': 'Site', '검색어': 'Keyword', '공고제목': 'Title', '회사명': 'Company',
        '근무지역': 'Location', '요약내용': 'Docs', '상세내용': 'DetailText',
        '댓글성텍스트': 'Comments', '링크': 'Link', '수집일시': 'CollectedAt', '통합텍스트': 'Text',
        '단어': 'word', '빈도': 'count', '건수': 'Count', '항목': 'Item',
        'TFIDF점수': 'tfidf', '문서출현수': 'document_frequency', '주요단어': 'TopWords',
        '토픽번호': 'topic', '대표단어': 'seed_word', '연관단어': 'related_words',
        '감성어': 'sentiword', '감성값': 'senti_values', '감성점수': 'sentiment_score', '감성분류': 'sentiment_label',
        'NRC감정어': 'nrc_words', 'NRC감정값': 'nrc_values', '감정': 'emotion',
        '자격증': 'Certificate', '현재출현수': 'CurrentCount', '현재비율': 'CurrentRatioPercent', '분류': 'Group',
        '출현사이트수': 'SiteCount', '출현검색어수': 'KeywordCount', '출현사이트': 'Sites', '출현검색어': 'Keywords',
        '출현공고예시': 'MatchedTitleExamples', '해석': 'Interpretation',
        '직무군': 'JobGroup', '역량분류': 'SkillCategory', '공고수': 'PostingCount',
        '상세내용수집건수': 'DetailTextCount', '상세내용수집비율': 'DetailTextRatioPercent',
        '댓글성텍스트수집건수': 'CommentTextCount', '댓글성텍스트수집비율': 'CommentTextRatioPercent',
        '평균텍스트길이': 'AverageTextLength', '출현공고수': 'MatchedPostingCount', '출현비율': 'MatchedRatioPercent',
        '경력구분': 'ExperienceGroup', '분석영역': 'AnalysisArea', '분석근거': 'Evidence',
        '활용방안': 'ActionPlan', '데이터상위역량': 'TopSkillFromData', '추천자격증': 'RecommendedCertificate',
        '포트폴리오방향': 'PortfolioDirection', '준비중점': 'PreparationFocus'
    }

    result = pd.read_csv(file_name, encoding=encoding)
    return result.rename(columns=restore_column_name)
