import re

import pandas as pd

from .tables import save_csv_korean


skill_category_patterns = {
    '어학/말하기': ['TOEIC', '토익', 'OPIc', 'OPIC', '오픽', '토익스피킹', 'TOEIC Speaking', '영어', '회화', '외국어'],
    '프로그래밍': ['Python', '파이썬', 'Java', '자바', 'JavaScript', 'React', 'Spring', 'Django', 'API', '개발'],
    '데이터분석': ['SQL', '데이터', '분석', 'Tableau', 'Power BI', '엑셀', 'Excel', '통계', '시각화'],
    'AI/자동화': ['AI', '인공지능', '머신러닝', '딥러닝', 'LLM', '자동화', 'ChatGPT', '생성형'],
    '클라우드/인프라': ['AWS', 'Azure', 'GCP', '클라우드', 'Docker', 'Kubernetes', '서버', '인프라'],
    '문서/사무도구': ['컴활', '컴퓨터활용능력', 'MOS', '워드프로세서', 'OA', '문서', 'PPT', '엑셀'],
    '직무형 자격증': ['SQLD', 'ADsP', '빅데이터분석기사', '정보처리기사', 'AWS Certified', '사회조사분석사', '전산회계', '전산세무'],
    '포트폴리오/프로젝트': ['포트폴리오', '프로젝트', 'GitHub', '깃허브', '실무', '경험', '성과'],
    '협업/커뮤니케이션': ['협업', '커뮤니케이션', '소통', '문제해결', '리더십', '기획력', '책임감']
}

def contains_any(text, patterns):
    text = str(text)
    for pattern in patterns:
        if re.search(re.escape(pattern), text, flags=re.IGNORECASE):
            return True
    return False


def compare_job_groups(df):
    analysis_df = df.copy()

    # 크롤링을 다시 실행하지 않기 위하여 저장된 정제 파일을 우선 사용합니다.
    # 노트북 위쪽에서 df가 이미 만들어져 있으면 그 데이터를 그대로 사용합니다.

    # 분석에 필요한 텍스트 컬럼을 안전하게 준비합니다.
    # 사이트마다 제목, 요약, 상세내용, 댓글성 텍스트의 수집 정도가 다르기 때문에 여러 컬럼을 합쳐서 분석 누락을 줄입니다.
    base_text_cols = ['Title', 'Company', 'Location', 'Docs', 'DetailText', 'Comments', 'Keyword']
    for col in base_text_cols:
        if col not in analysis_df.columns:
            analysis_df[col] = ''

    if 'Text' not in analysis_df.columns:
        analysis_df['Text'] = ''
        for col in base_text_cols:
            analysis_df['Text'] = analysis_df['Text'].fillna('') + ' ' + analysis_df[col].fillna('').astype(str)
    else:
        analysis_df['Text'] = analysis_df['Text'].fillna('').astype(str)

    # 직무군 분류 기준입니다.
    # 제목과 본문에 포함될 가능성이 높은 대표 단어를 사용하여 공고를 직무군으로 묶습니다.
    # 하나의 공고가 여러 직무 성격을 가질 수 있으므로 가장 먼저 매칭되는 직무군을 대표 직무군으로 사용합니다.
    job_group_patterns = {
        'IT/개발': ['개발', '백엔드', '프론트엔드', '서버', '앱', '웹', '자바', 'Java', 'Python', 'React', '엔지니어', 'DevOps'],
        '데이터/AI': ['데이터', '분석', 'AI', '인공지능', '머신러닝', '딥러닝', 'SQL', 'BI', '빅데이터', 'LLM'],
        '마케팅/콘텐츠': ['마케팅', '콘텐츠', '브랜드', '광고', '퍼포먼스', 'SNS', 'CRM', '프로모션'],
        '디자인/UX': ['디자인', '디자이너', 'UX', 'UI', 'Figma', '피그마', '브랜딩', '그래픽'],
        '영업/고객': ['영업', '세일즈', '고객', 'CS', '상담', '영업관리', 'B2B', 'B2C'],
        '사무/경영지원': ['사무', '경영지원', '총무', '인사', 'HR', '회계', '재무', '기획', '관리'],
        '생산/품질': ['생산', '품질', '제조', '공정', '설비', '안전', '품질관리', 'QC', 'QA'],
        '물류/유통': ['물류', '유통', '배송', '구매', 'SCM', 'MD', '입출고', '재고']
    }

    # 역량 카테고리 분류 기준입니다.
    # 단어 하나하나를 따로 보는 대신 의미가 비슷한 역량을 묶으면 발표용 해석이 더 명확해집니다.
    def classify_job_group(text):
        for group, patterns in job_group_patterns.items():
            if contains_any(text, patterns):
                return group
        return '기타'

    analysis_df['JobGroup'] = analysis_df['Text'].apply(classify_job_group)

    job_skill_rows = []
    for group, group_df in analysis_df.groupby('JobGroup'):
        total_count = len(group_df)
        combined_text = group_df['Text'].fillna('').astype(str)

        for skill_name, patterns in skill_category_patterns.items():
            matched_count = combined_text.apply(lambda x: contains_any(x, patterns)).sum()
            ratio = 0 if total_count == 0 else round(matched_count / total_count * 100, 2)
            job_skill_rows.append({
                'JobGroup': group,
                'SkillCategory': skill_name,
                'PostingCount': int(total_count),
                'MatchedPostingCount': int(matched_count),
                'MatchedRatioPercent': ratio
            })

    job_skill_matrix = pd.DataFrame(job_skill_rows)
    job_skill_matrix = job_skill_matrix.sort_values(['JobGroup', 'MatchedPostingCount'], ascending=[True, False])
    column_korean_name = {'JobGroup': '직무군', 'SkillCategory': '역량분류', 'PostingCount': '공고수', 'MatchedPostingCount': '출현공고수', 'MatchedRatioPercent': '출현비율'}
    save_csv_korean(job_skill_matrix, '27_skill_comparison_by_job_group.csv', column_korean_name=column_korean_name)

    job_group_summary = analysis_df['JobGroup'].value_counts().reset_index()
    job_group_summary.columns = ['JobGroup', 'PostingCount']
    job_group_summary['RatioPercent'] = (job_group_summary['PostingCount'] / len(analysis_df) * 100).round(2)
    column_korean_name = {'JobGroup': '직무군', 'PostingCount': '공고수', 'RatioPercent': '비율'}
    save_csv_korean(job_group_summary, '28_collection_count_by_job_group.csv', column_korean_name=column_korean_name)

    print('-저장 완료: 27_skill_comparison_by_job_group.csv')
    print('-저장 완료: 28_collection_count_by_job_group.csv')

    return analysis_df, job_group_summary, job_skill_matrix


def compare_experience_groups(analysis_df):
    # 경력 구분 기준입니다.
    # 공고 제목과 본문에 나타나는 표현을 기준으로 신입, 인턴, 경력, 경력무관을 분류합니다.
    # '경력무관'은 신입도 지원할 수 있는 경우가 많으므로 별도 그룹으로 남겨 해석합니다.
    def classify_experience(text):
        text = str(text)
        if contains_any(text, ['인턴', 'intern', 'Internship', '체험형']):
            return '인턴'
        if contains_any(text, ['경력무관', '신입/경력', '신입 경력', '경력 무관']):
            return '경력무관'
        if contains_any(text, ['신입', '주니어', 'Junior', 'Entry']):
            return '신입'
        if contains_any(text, ['경력', '시니어', 'Senior', '년 이상', '년차']):
            return '경력'
        return '구분없음'

    analysis_df['ExperienceGroup'] = analysis_df['Text'].apply(classify_experience)

    experience_rows = []
    for exp_group, group_df in analysis_df.groupby('ExperienceGroup'):
        total_count = len(group_df)
        text_series = group_df['Text'].fillna('').astype(str)

        for skill_name, patterns in skill_category_patterns.items():
            matched_count = text_series.apply(lambda x: contains_any(x, patterns)).sum()
            ratio = 0 if total_count == 0 else round(matched_count / total_count * 100, 2)
            experience_rows.append({
                'ExperienceGroup': exp_group,
                'SkillCategory': skill_name,
                'PostingCount': int(total_count),
                'MatchedPostingCount': int(matched_count),
                'MatchedRatioPercent': ratio
            })

    experience_skill_compare = pd.DataFrame(experience_rows)
    experience_skill_compare = experience_skill_compare.sort_values(['ExperienceGroup', 'MatchedPostingCount'], ascending=[True, False])
    column_korean_name = {'ExperienceGroup': '경력구분', 'SkillCategory': '역량분류', 'PostingCount': '공고수', 'MatchedPostingCount': '출현공고수', 'MatchedRatioPercent': '출현비율'}
    save_csv_korean(experience_skill_compare, '29_skill_comparison_by_experience_level.csv', column_korean_name=column_korean_name)

    experience_summary = analysis_df['ExperienceGroup'].value_counts().reset_index()
    experience_summary.columns = ['ExperienceGroup', 'PostingCount']
    experience_summary['RatioPercent'] = (experience_summary['PostingCount'] / len(analysis_df) * 100).round(2)
    column_korean_name = {'ExperienceGroup': '경력구분', 'PostingCount': '공고수', 'RatioPercent': '비율'}
    save_csv_korean(experience_summary, '30_collection_count_by_experience_level.csv', column_korean_name=column_korean_name)

    print('-저장 완료: 29_skill_comparison_by_experience_level.csv')
    print('-저장 완료: 30_collection_count_by_experience_level.csv')

    return experience_summary, experience_skill_compare


def summarize_insights(cert_summary, experience_skill_compare, job_skill_matrix, analysis_df):
    cert_source = cert_summary

    # 기존 자격증 분석표가 있으면 그대로 사용하고, 없으면 저장된 파일에서 불러옵니다.
    # 이 단계는 앞선 자격증 분석을 다시 계산하지 않고 결과를 재활용하기 위한 처리입니다.

    def get_cert_count(name):
        if len(cert_source) == 0 or 'Certificate' not in cert_source.columns:
            return 0
        value = cert_source.loc[cert_source['Certificate'] == name, 'CurrentCount']
        if len(value) == 0:
            return 0
        return int(value.sum())

    # 분석 결과에서 핵심 수치를 가져옵니다.
    # 수치를 문장에 넣으면 단순 주장보다 근거가 있는 결론으로 보입니다.
    toeic_count = get_cert_count('TOEIC')
    opic_count = get_cert_count('OPIc')
    toeic_speaking_count = get_cert_count('TOEIC Speaking')

    # 신입, 인턴, 경력무관 공고를 합쳐서 역량별 출현 수를 다시 계산합니다.
    # 여러 그룹에서 같은 역량이 반복될 수 있으므로 그룹화하여 중복 표현을 줄입니다.
    newbie_skills = experience_skill_compare[
        (experience_skill_compare['ExperienceGroup'].isin(['신입', '인턴', '경력무관'])) &
        (experience_skill_compare['MatchedPostingCount'] > 0)
    ].groupby('SkillCategory', as_index=False)['MatchedPostingCount'].sum()
    newbie_skills = newbie_skills.sort_values('MatchedPostingCount', ascending=False).head(5)

    job_top_skills = job_skill_matrix[job_skill_matrix['MatchedPostingCount'] > 0].copy()
    job_top_skills = job_top_skills.sort_values(['JobGroup', 'MatchedPostingCount'], ascending=[True, False])
    job_top_skills = job_top_skills.groupby('JobGroup').head(2)

    # 제출용 해석표입니다.
    # 각 행은 분석 근거, 해석, 활용 방안을 함께 제시하여 프로젝트 결론으로 바로 사용할 수 있게 구성합니다.
    insight_rows = [
        {
            'AnalysisArea': '어학 자격증 변화',
            'Evidence': f'TOEIC {toeic_count}건, OPIc {opic_count}건, TOEIC Speaking {toeic_speaking_count}건이 확인되었습니다.',
            'Interpretation': '자격증 키워드는 전체적으로 출현 빈도가 높지 않아 핵심 결론보다는 보조 지표로 해석하는 것이 적절합니다.',
            'ActionPlan': '자격증보다 사이트별 직무군, 주요 키워드, 신입/경력 요구 역량을 중심으로 취업 준비 방향을 해석합니다.'
        },
        {
            'AnalysisArea': '신입 준비 방향',
            'Evidence': ', '.join(newbie_skills['SkillCategory'].astype(str).tolist()) if len(newbie_skills) > 0 else '신입 관련 역량 키워드가 충분히 확인되지 않았습니다.',
            'Interpretation': '신입 공고에서도 자격증만이 아니라 실무 경험, 도구 활용, 커뮤니케이션 역량이 함께 요구될 수 있습니다.',
            'ActionPlan': '자격증 준비와 함께 프로젝트, 포트폴리오, 협업 경험을 정리하여 공고의 요구사항과 연결해야 합니다.'
        },
        {
            'AnalysisArea': '직무별 역량 차이',
            'Evidence': '; '.join((job_top_skills['JobGroup'] + '-' + job_top_skills['SkillCategory']).astype(str).tolist()[:10]) if len(job_top_skills) > 0 else '직무별 역량 차이가 충분히 확인되지 않았습니다.',
            'Interpretation': '직무마다 요구하는 역량이 다르므로 하나의 취업 스펙을 모든 직무에 동일하게 적용하기 어렵습니다.',
            'ActionPlan': '지원 직무를 먼저 정하고, 해당 직무군에서 많이 나타나는 역량과 자격증을 중심으로 준비 우선순위를 정합니다.'
        },
        {
            'AnalysisArea': '프로젝트 활용 방안',
            'Evidence': f'총 {len(analysis_df)}개의 공고 데이터를 기준으로 직무, 경력, 자격증, 감성, 감정 분석을 수행하였습니다.',
            'Interpretation': '크롤링 데이터는 취업시장의 요구사항을 정량적으로 확인하고 취업 준비 전략을 세우는 자료로 활용할 수 있습니다.',
            'ActionPlan': '분석 결과를 바탕으로 희망 직무별 준비 체크리스트를 만들고, 지원 전 공고 키워드와 본인의 역량을 비교합니다.'
        }
    ]

    final_insight_table = pd.DataFrame(insight_rows)
    column_korean_name = {'AnalysisArea': '분석영역', 'Evidence': '분석근거', 'Interpretation': '해석', 'ActionPlan': '활용방안'}
    save_csv_korean(final_insight_table, '31_final_analysis_insights.csv', column_korean_name=column_korean_name)

    print('-저장 완료: 31_final_analysis_insights.csv')

    return final_insight_table


def build_preparation_checklist(job_group_summary, job_skill_matrix):
    # 직무별 상위 역량을 바탕으로 취업 준비 체크리스트를 만듭니다.
    # 단어 빈도 분석만 제시하면 실천 방안이 약해 보일 수 있으므로, 분석 결과를 준비 행동으로 연결합니다.
    job_action_map = {
        'IT/개발': {
            'RecommendedCertificate': '정보처리기사, SQLD, AWS 자격증',
            'PortfolioDirection': '웹 서비스, API, 데이터베이스, 배포 경험을 보여주는 프로젝트를 준비합니다.',
            'PreparationFocus': '프로그래밍 언어, GitHub, 서버 배포, 문제 해결 경험을 정리합니다.'
        },
        '데이터/AI': {
            'RecommendedCertificate': 'SQLD, ADsP, 빅데이터분석기사',
            'PortfolioDirection': '공공데이터 또는 크롤링 데이터를 활용한 분석 보고서와 시각화 결과를 준비합니다.',
            'PreparationFocus': 'SQL, Python, 통계, 데이터 시각화, 분석 해석 능력을 중심으로 준비합니다.'
        },
        '마케팅/콘텐츠': {
            'RecommendedCertificate': '검색광고마케터, GA 관련 자격, 어학 자격',
            'PortfolioDirection': '콘텐츠 기획안, 광고 성과 분석, SNS 운영 사례를 정리합니다.',
            'PreparationFocus': '광고 성과 지표, 콘텐츠 기획력, 데이터 기반 의사결정 경험을 준비합니다.'
        },
        '디자인/UX': {
            'RecommendedCertificate': 'GTQ, UX 관련 교육 수료, 디자인 툴 활용 증빙',
            'PortfolioDirection': '문제 정의, 사용자 흐름, 화면 설계, 최종 디자인을 포함한 포트폴리오를 준비합니다.',
            'PreparationFocus': 'Figma, UI/UX 설계, 협업 경험, 디자인 의사결정 근거를 정리합니다.'
        },
        '영업/고객': {
            'RecommendedCertificate': '어학 자격, 서비스 관련 자격',
            'PortfolioDirection': '고객 응대, 매출 개선, 제안서 작성 경험을 사례 중심으로 정리합니다.',
            'PreparationFocus': '커뮤니케이션, 설득력, 고객 문제 해결 경험을 준비합니다.'
        },
        '사무/경영지원': {
            'RecommendedCertificate': '컴퓨터활용능력, 전산회계, 전산세무, MOS',
            'PortfolioDirection': '문서 작성, 엑셀 자동화, 회계 또는 인사 업무 보조 경험을 정리합니다.',
            'PreparationFocus': '문서화 능력, 엑셀 활용, 일정 관리, 꼼꼼한 업무 처리 경험을 준비합니다.'
        },
        '생산/품질': {
            'RecommendedCertificate': '품질경영기사, 산업안전기사, 관련 전공 자격',
            'PortfolioDirection': '공정 개선, 품질 관리, 안전 관리 경험을 사례로 정리합니다.',
            'PreparationFocus': '현장 이해도, 품질 기준, 안전 관리, 문제 개선 경험을 준비합니다.'
        },
        '물류/유통': {
            'RecommendedCertificate': '물류관리사, 유통관리사, 컴퓨터활용능력',
            'PortfolioDirection': '재고 관리, 입출고 관리, 유통 데이터 분석 경험을 정리합니다.',
            'PreparationFocus': 'SCM 이해, 엑셀 활용, 일정 조율, 재고 관리 역량을 준비합니다.'
        },
        '기타': {
            'RecommendedCertificate': '희망 직무 공고에서 반복적으로 등장하는 자격증',
            'PortfolioDirection': '지원하려는 직무의 공고를 다시 확인하고, 반복되는 요구사항을 중심으로 경험을 정리합니다.',
            'PreparationFocus': '직무를 먼저 좁힌 뒤 필요한 역량을 선택적으로 준비합니다.'
        }
    }

    checklist_rows = []
    for job_group in job_group_summary['JobGroup'].tolist():
        top_skill_df = job_skill_matrix[
            (job_skill_matrix['JobGroup'] == job_group) &
            (job_skill_matrix['MatchedPostingCount'] > 0)
        ].sort_values('MatchedPostingCount', ascending=False).head(3)

        top_skills = ', '.join(top_skill_df['SkillCategory'].astype(str).tolist()) if len(top_skill_df) > 0 else '뚜렷한 상위 역량 없음'
        action = job_action_map.get(job_group, job_action_map['기타'])

        checklist_rows.append({
            'JobGroup': job_group,
            'TopSkillFromData': top_skills,
            'RecommendedCertificate': action['RecommendedCertificate'],
            'PortfolioDirection': action['PortfolioDirection'],
            'PreparationFocus': action['PreparationFocus']
        })

    job_preparation_checklist = pd.DataFrame(checklist_rows)
    column_korean_name = {'JobGroup': '직무군', 'TopSkillFromData': '데이터상위역량', 'RecommendedCertificate': '추천자격증', 'PortfolioDirection': '포트폴리오방향', 'PreparationFocus': '준비중점'}
    save_csv_korean(job_preparation_checklist, '32_job_preparation_checklist_by_job_group.csv', column_korean_name=column_korean_name)

    print('-저장 완료: 32_job_preparation_checklist_by_job_group.csv')

    return job_preparation_checklist
