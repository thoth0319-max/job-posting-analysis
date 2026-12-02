import re
from collections import Counter

import pandas as pd

from .tables import save_csv_korean


def summarize_sites(raw_df):
    # 사이트별 수집 건수를 계산합니다.
    # 특정 사이트에서만 자료가 많이 수집되면 분석 결과가 해당 사이트의 표현 방식에 치우칠 수 있습니다.
    # 따라서 사이트별 데이터 비중을 확인하여 자료 구성의 균형을 점검합니다.
    site_summary = (
        raw_df["Site"]
        .value_counts()
        .reset_index()
    )
    site_summary.columns = ["Site", "Count"]

    column_korean_name = {'Site': '사이트', 'Count': '건수'}
    save_csv_korean(site_summary, "04_collection_count_by_site.csv", column_korean_name=column_korean_name)
    print("-저장 완료: 04_collection_count_by_site.csv")

    return site_summary


def compare_site_metrics(raw_df):
    # 사이트별 비교 지표를 계산합니다.
    # 단순히 몇 개를 가져왔는지만 보면 사이트별 정보 품질 차이를 알기 어렵습니다.
    # 따라서 상세 내용이 있는 비율, 댓글성 텍스트가 있는 비율, 평균 텍스트 길이를 함께 비교합니다.
    compare_df = raw_df.copy()

    for col in ["DetailText", "Comments", "Text", "Docs"]:
        if col not in compare_df.columns:
            compare_df[col] = ""

    if "Text" not in compare_df.columns or compare_df["Text"].fillna("").astype(str).str.len().sum() == 0:
        compare_df["Text"] = (
            compare_df.get("Title", "").fillna("").astype(str) + " " +
            compare_df.get("Company", "").fillna("").astype(str) + " " +
            compare_df.get("Docs", "").fillna("").astype(str) + " " +
            compare_df.get("DetailText", "").fillna("").astype(str)
        )

    site_compare_rows = []
    for site, group in compare_df.groupby("Site"):
        posting_count = len(group)
        detail_count = group["DetailText"].fillna("").astype(str).str.len().gt(0).sum()
        comment_count = group["Comments"].fillna("").astype(str).str.len().gt(0).sum()
        avg_text_length = group["Text"].fillna("").astype(str).str.len().mean()

        site_compare_rows.append({
            "Site": site,
            "PostingCount": int(posting_count),
            "DetailTextCount": int(detail_count),
            "DetailTextRatioPercent": round(detail_count / posting_count * 100, 2) if posting_count > 0 else 0,
            "CommentTextCount": int(comment_count),
            "CommentTextRatioPercent": round(comment_count / posting_count * 100, 2) if posting_count > 0 else 0,
            "AverageTextLength": round(avg_text_length, 2) if posting_count > 0 else 0
        })

    site_comparison_metrics = pd.DataFrame(site_compare_rows).sort_values("PostingCount", ascending=False)
    column_korean_name = {'Site': '사이트', 'PostingCount': '공고수', 'DetailTextCount': '상세내용수집건수', 'DetailTextRatioPercent': '상세내용수집비율', 'CommentTextCount': '댓글성텍스트수집건수', 'CommentTextRatioPercent': '댓글성텍스트수집비율', 'AverageTextLength': '평균텍스트길이'}
    save_csv_korean(site_comparison_metrics, "05_site_comparison_metrics.csv", column_korean_name=column_korean_name)

    print("-저장 완료: 05_site_comparison_metrics.csv")

    return site_comparison_metrics


def compare_site_keywords(raw_df):
    # 사이트별 키워드 비교에 사용할 텍스트를 준비합니다.
    # raw_df는 원자료이므로 Text 컬럼이 없을 수 있어 제목, 기업명, 요약, 상세내용을 합쳐 비교용 텍스트를 만듭니다.
    site_keyword_df = raw_df.copy()
    for col in ["Title", "Company", "Docs", "DetailText", "Comments"]:
        if col not in site_keyword_df.columns:
            site_keyword_df[col] = ""

    site_keyword_df["CompareText"] = (
        site_keyword_df["Title"].fillna("").astype(str) + " " +
        site_keyword_df["Company"].fillna("").astype(str) + " " +
        site_keyword_df["Docs"].fillna("").astype(str) + " " +
        site_keyword_df["DetailText"].fillna("").astype(str) + " " +
        site_keyword_df["Comments"].fillna("").astype(str)
    )

    # 사이트 화면에서 반복되는 단어와 분석 의미가 약한 단어는 사이트별 특징을 흐릴 수 있어 제외합니다.
    # 이 목록은 사이트 비교용으로만 사용하며, 기존 전체 불용어 분석 결과를 덮어쓰지 않습니다.
    site_compare_stopwords = set([
        "채용", "공고", "모집", "지원", "회사", "기업", "근무", "경력", "신입", "정규직",
        "계약직", "인턴", "등록일", "수정일", "상세요강", "자격요건", "우대사항", "근무조건",
        "입사지원", "스크랩", "관심기업", "로그인", "닫기", "선택", "확인", "사람인", "잡코리아",
        "원티드", "잡플래닛", "가능", "관련", "업무", "담당", "진행", "운영", "관리", "분야",
        "이상", "이하", "무관", "서울", "경기", "대한", "위해", "통해", "보기", "결과"
    ])

    site_keyword_rows = []
    for site, group in site_keyword_df.groupby("Site"):
        words = []
        for text in group["CompareText"].fillna("").astype(str):
            # 한글, 영문, 숫자 단어만 추출합니다.
            # 너무 짧은 단어는 의미가 약하므로 2글자 이상만 사용합니다.
            tokens = re.findall(r"[0-9A-Za-z가-힣]+", text)
            for token in tokens:
                token = token.strip()
                if len(token) > 1 and token not in site_compare_stopwords:
                    words.append(token)

        top_words = Counter(words).most_common(15)
        site_keyword_rows.append({
            "Site": site,
            "PostingCount": len(group),
            "TopKeywords": ", ".join([word for word, count in top_words]),
            "TopKeywordWithCount": ", ".join([f"{word}({count})" for word, count in top_words])
        })

    site_top_keywords = pd.DataFrame(site_keyword_rows).sort_values("PostingCount", ascending=False)
    column_korean_name = {
        "Site": "사이트",
        "PostingCount": "공고수",
        "TopKeywords": "주요키워드",
        "TopKeywordWithCount": "주요키워드빈도"
    }
    save_csv_korean(site_top_keywords, "06_site_top_keywords.csv", column_korean_name=column_korean_name)

    print("-저장 완료: 06_site_top_keywords.csv")

    return site_keyword_df, site_top_keywords


def compare_site_job_groups(site_keyword_df):
    # 사이트별 직무군을 분류하기 위한 기준입니다.
    # 제목과 요약 내용에 포함될 가능성이 높은 대표 단어를 사용하여 공고를 직무군으로 나눕니다.
    site_job_group_patterns = {
        "IT/개발": ["개발", "백엔드", "프론트엔드", "서버", "앱", "웹", "Java", "Python", "React", "엔지니어", "DevOps"],
        "데이터/AI": ["데이터", "분석", "AI", "인공지능", "머신러닝", "딥러닝", "SQL", "빅데이터", "LLM"],
        "마케팅/콘텐츠": ["마케팅", "콘텐츠", "브랜드", "광고", "퍼포먼스", "SNS", "CRM", "프로모션"],
        "디자인/UX": ["디자인", "디자이너", "UX", "UI", "Figma", "피그마", "그래픽"],
        "영업/고객": ["영업", "세일즈", "고객", "CS", "상담", "B2B", "B2C"],
        "사무/경영지원": ["사무", "경영지원", "총무", "인사", "HR", "회계", "재무", "기획", "관리"],
        "생산/품질": ["생산", "품질", "제조", "공정", "설비", "안전", "QC", "QA"],
        "물류/유통": ["물류", "유통", "배송", "구매", "SCM", "MD", "재고"]
    }

    def classify_site_job_group(text):
        text = str(text)
        for group_name, patterns in site_job_group_patterns.items():
            for pattern in patterns:
                if re.search(re.escape(pattern), text, flags=re.IGNORECASE):
                    return group_name
        return "기타"

    site_job_df = site_keyword_df.copy()
    site_job_df["JobGroup"] = site_job_df["CompareText"].apply(classify_site_job_group)

    site_job_group_rows = []
    for site, group in site_job_df.groupby("Site"):
        total_count = len(group)
        counts = group["JobGroup"].value_counts()
        for job_group, count in counts.items():
            site_job_group_rows.append({
                "Site": site,
                "JobGroup": job_group,
                "PostingCount": int(count),
                "RatioPercent": round(count / total_count * 100, 2) if total_count > 0 else 0
            })

    site_job_group_comparison = pd.DataFrame(site_job_group_rows).sort_values(["Site", "PostingCount"], ascending=[True, False])
    column_korean_name = {
        "Site": "사이트",
        "JobGroup": "직무군",
        "PostingCount": "공고수",
        "RatioPercent": "비율"
    }
    save_csv_korean(site_job_group_comparison, "07_site_job_group_comparison.csv", column_korean_name=column_korean_name)

    print("-저장 완료: 07_site_job_group_comparison.csv")

    return site_job_group_comparison


def interpret_site_comparison(site_comparison_metrics, site_top_keywords, site_job_group_comparison):
    # 사이트별 비교 결과를 보고서 문장으로 사용하기 쉽게 정리합니다.
    # 이 표는 단순 수치보다 해석과 활용 방향을 함께 보여주기 위한 제출용 요약 자료입니다.
    interpretation_rows = []

    for _, row in site_comparison_metrics.iterrows():
        site = row["Site"]
        posting_count = int(row["PostingCount"])
        detail_ratio = float(row["DetailTextRatioPercent"])
        avg_length = float(row["AverageTextLength"])

        keyword_text = ""
        if site in site_top_keywords["Site"].values:
            keyword_text = site_top_keywords.loc[site_top_keywords["Site"] == site, "TopKeywords"].iloc[0]

        top_job_text = ""
        temp_job = site_job_group_comparison[site_job_group_comparison["Site"] == site].head(3)
        if len(temp_job) > 0:
            top_job_text = ", ".join((temp_job["JobGroup"] + " " + temp_job["RatioPercent"].astype(str) + "%").tolist())

        if site == "saramin":
            interpretation = "수집량이 가장 많아 국내 채용시장 전반의 흐름을 확인하는 기준 자료로 활용하기 좋습니다."
        elif site == "jobkorea":
            interpretation = "수집량이 비교적 많아 사람인과 함께 일반 채용공고 흐름을 비교하는 보조 기준으로 활용하기 좋습니다."
        elif site == "wanted":
            interpretation = "수집량은 상대적으로 적지만 직무 중심 공고와 IT, 스타트업 성격의 채용 흐름을 확인하는 데 활용할 수 있습니다."
        elif site == "jobplanet":
            interpretation = "수집량은 많지 않지만 기업 정보와 연결된 채용 흐름을 보조적으로 확인하는 자료로 활용할 수 있습니다."
        else:
            interpretation = "사이트별 채용 정보의 성격을 비교하는 보조 자료로 활용할 수 있습니다."

        interpretation_rows.append({
            "Site": site,
            "PostingCount": posting_count,
            "DetailTextRatioPercent": detail_ratio,
            "AverageTextLength": avg_length,
            "TopKeywords": keyword_text,
            "TopJobGroups": top_job_text,
            "Interpretation": interpretation
        })

    site_comparison_interpretation = pd.DataFrame(interpretation_rows).sort_values("PostingCount", ascending=False)
    column_korean_name = {
        "Site": "사이트",
        "PostingCount": "공고수",
        "DetailTextRatioPercent": "상세내용수집비율",
        "AverageTextLength": "평균텍스트길이",
        "TopKeywords": "주요키워드",
        "TopJobGroups": "상위직무군",
        "Interpretation": "해석"
    }
    save_csv_korean(site_comparison_interpretation, "08_site_comparison_interpretation.csv", column_korean_name=column_korean_name)

    print("-저장 완료: 08_site_comparison_interpretation.csv")

    return site_comparison_interpretation


def summarize_search_keywords(raw_df):
    # 검색어별 수집 건수를 계산합니다.
    # 어떤 검색어에서 자료가 많이 수집되었는지 확인하면 취업 시장에서 자주 연결되는 주제를 파악할 수 있습니다.
    # 또한 특정 검색어에 자료가 과도하게 몰렸는지 확인하여 해석 과정에서 참고할 수 있습니다.
    keyword_summary = (
        raw_df["Keyword"]
        .value_counts()
        .reset_index()
    )
    keyword_summary.columns = ["Keyword", "Count"]

    column_korean_name = {'Keyword': '검색어', 'Count': '건수'}
    save_csv_korean(keyword_summary, "09_collection_count_by_search_keyword.csv", column_korean_name=column_korean_name)
    print("-저장 완료: 09_collection_count_by_search_keyword.csv")

    return keyword_summary


def summarize_detail_quality(raw_df):
    # 상세 내용과 댓글성 텍스트가 비어 있지 않은 행의 개수를 확인합니다.
    # 채용 사이트는 로그인 여부나 HTML 공개 범위에 따라 상세 내용과 댓글성 텍스트 제공 정도가 다릅니다.
    # 이 요약표는 수집된 데이터가 제목 중심인지, 상세 설명까지 충분히 포함하는지 확인하기 위한 품질 점검 과정입니다.
    for col in ["DetailText", "Comments"]:
        if col not in raw_df.columns:
            raw_df[col] = ""

    quality_summary = pd.DataFrame({
        "Item": ["전체 수집 자료", "상세 내용이 있는 자료", "댓글성 텍스트가 있는 자료"],
        "Count": [
            len(raw_df),
            raw_df["DetailText"].fillna("").astype(str).str.len().gt(0).sum(),
            raw_df["Comments"].fillna("").astype(str).str.len().gt(0).sum(),
        ]
    })

    column_korean_name = {'Item': '항목', 'Count': '건수'}
    save_csv_korean(quality_summary, "10_detail_text_collection_quality.csv", column_korean_name=column_korean_name)
    print("-저장 완료: 10_detail_text_collection_quality.csv")

    return quality_summary
