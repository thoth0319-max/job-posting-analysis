import pandas as pd

from .tables import save_csv_korean


MINIMUM_CERTIFICATE_COUNT = 5
LEGACY_CERT_GROUP = {"TOEIC", "컴퓨터활용능력", "MOS", "워드프로세서", "한국사능력검정시험"}
CURRENT_JOB_CERT_GROUP = {"OPIc", "TOEIC Speaking", "SQLD", "ADsP", "빅데이터분석기사", "AWS 자격증", "Azure 자격증", "GCP 자격증", "정보처리기사"}


def count_certificates(df):
    cert_df = df.copy()

    # 크롤링을 다시 실행하지 않고 저장된 결과를 우선 사용합니다.
    # 이미 df가 존재하면 현재 노트북의 전처리 결과를 사용하고, 없으면 저장된 CSV 파일을 불러옵니다.

    # 분석에 사용할 통합 텍스트 컬럼을 준비합니다.
    # Text 컬럼이 있으면 그대로 사용하고, 없으면 수집된 주요 텍스트 컬럼을 합쳐 만듭니다.
    text_cols = ["Title", "Company", "Location", "Docs", "DetailText", "Comments"]
    for col in text_cols:
        if col not in cert_df.columns:
            cert_df[col] = ""

    if "Text" not in cert_df.columns:
        cert_df["Text"] = ""
        for col in text_cols:
            cert_df["Text"] = cert_df["Text"].fillna("") + " " + cert_df[col].fillna("").astype(str)

    # 자격증별로 실제 채용공고에서 나타날 수 있는 표기 변형을 함께 정의합니다.
    # 예를 들어 오픽은 OPIc, OPIC, 오픽처럼 표기될 수 있으므로 같은 자격증으로 묶어 계산합니다.
    cert_patterns = {
        "TOEIC": ["토익", "TOEIC"],
        "TOEIC Speaking": ["토익스피킹", "토스", "TOEIC Speaking", "TOEICSpeaking"],
        "OPIc": ["오픽", "OPIc", "OPIC"],
        "TOEFL": ["토플", "TOEFL"],
        "IELTS": ["아이엘츠", "IELTS"],
        "TEPS": ["텝스", "TEPS"],
        "JLPT": ["JLPT", "일본어능력시험"],
        "JPT": ["JPT"],
        "HSK": ["HSK", "중국어능력시험"],
        "컴퓨터활용능력": ["컴퓨터활용능력", "컴활"],
        "MOS": ["MOS", "Microsoft Office Specialist"],
        "워드프로세서": ["워드프로세서"],
        "정보처리기사": ["정보처리기사", "정보처리 산업기사"],
        "SQLD": ["SQLD", "SQL 개발자"],
        "ADsP": ["ADsP", "데이터분석 준전문가", "데이터 분석 준전문가"],
        "빅데이터분석기사": ["빅데이터분석기사", "빅데이터 분석기사"],
        "AWS 자격증": ["AWS", "AWS Certified", "AWS 자격증"],
        "Azure 자격증": ["Azure", "Microsoft Azure"],
        "GCP 자격증": ["GCP", "Google Cloud", "구글 클라우드"],
        "한국사능력검정시험": ["한국사능력검정시험", "한국사"],
        "전산회계": ["전산회계"],
        "전산세무": ["전산세무"],
        "사회조사분석사": ["사회조사분석사"],
        "GTQ": ["GTQ", "그래픽기술자격"],
        "PMP": ["PMP", "Project Management Professional"],
    }

    # 과거 취업 준비에서 상대적으로 많이 언급되던 자격증군을 기준점으로 둡니다.
    # 이 값은 현재 데이터에서 계산되는 값이 아니라, 비교 해석을 위한 기준 분류입니다.

    rows = []

    for cert_name, patterns in cert_patterns.items():
        matched_rows = []
        site_set = set()
        keyword_set = set()

        for idx, row in cert_df.iterrows():
            text = str(row["Text"])
            text_upper = text.upper()

            matched = False
            for pattern in patterns:
                pattern_text = str(pattern)
                if pattern_text.upper() in text_upper:
                    matched = True
                    break

            if matched:
                matched_rows.append(idx)
                if "Site" in cert_df.columns:
                    site_set.add(str(row.get("Site", "")))
                if "Keyword" in cert_df.columns:
                    keyword_set.add(str(row.get("Keyword", "")))

        current_count = len(set(matched_rows))
        current_ratio = current_count / len(cert_df) * 100 if len(cert_df) > 0 else 0

        if cert_name in LEGACY_CERT_GROUP and cert_name in CURRENT_JOB_CERT_GROUP:
            group = "전통 자격증이면서 현재 직무 자격증"
        elif cert_name in LEGACY_CERT_GROUP:
            group = "과거 강세 자격증군"
        elif cert_name in CURRENT_JOB_CERT_GROUP:
            group = "최근 직무 중심 자격증군"
        else:
            group = "기타 자격증군"

        rows.append({
            "Certificate": cert_name,
            "CurrentCount": current_count,
            "CurrentRatioPercent": round(current_ratio, 3),
            "Group": group,
            "SiteCount": len([s for s in site_set if s]),
            "KeywordCount": len([k for k in keyword_set if k]),
            "Sites": ", ".join(sorted([s for s in site_set if s])),
            "Keywords": ", ".join(sorted([k for k in keyword_set if k])[:10])
        })

    cert_summary_all = pd.DataFrame(rows).sort_values(["CurrentCount", "CurrentRatioPercent"], ascending=False)

    # 출현 수가 너무 낮은 자격증은 사이트별 비교나 변화 해석의 근거로 사용하기 어렵습니다.
    # 따라서 현재 결과표에는 최소 5건 이상 확인된 자격증만 남깁니다.
    # 1~3건 수준의 자격증은 우연히 등장했을 가능성이 높고 비교 근거가 약하므로 제출용 결과에서 제외합니다.
    cert_summary = cert_summary_all[cert_summary_all["CurrentCount"] >= MINIMUM_CERTIFICATE_COUNT].reset_index(drop=True)

    column_korean_name = {'Certificate': '자격증', 'CurrentCount': '현재출현수', 'CurrentRatioPercent': '현재비율', 'Group': '분류', 'SiteCount': '출현사이트수', 'KeywordCount': '출현검색어수', 'Sites': '출현사이트', 'Keywords': '출현검색어'}
    save_csv_korean(cert_summary, "24_certificate_requirement_frequency.csv", column_korean_name=column_korean_name)

    print("-저장 완료: 24_certificate_requirement_frequency.csv")
    print("-자격증 분석 최소 출현 기준:", MINIMUM_CERTIFICATE_COUNT, "건 이상")
    print("-제외된 낮은 빈도 자격증 수:", len(cert_summary_all) - len(cert_summary))

    return cert_summary


def compare_certificate_groups(cert_summary):
    # 과거 강세 여부와 현재 공고 출현 빈도를 함께 해석하는 표를 만듭니다.
    # 이 표는 "예전에는 어떤 자격증이 강세였고, 현재 공고에서는 어떤 자격증이 더 많이 보이는가"를 설명하기 위한 자료입니다.
    trend_rows = []

    for _, row in cert_summary.iterrows():
        cert_name = row["Certificate"]
        current_count = int(row["CurrentCount"])

        if cert_name in LEGACY_CERT_GROUP and current_count > 0:
            interpretation = "과거 취업 준비에서 강세였고 현재 공고에서도 여전히 확인되는 자격증입니다."
        elif cert_name in CURRENT_JOB_CERT_GROUP and current_count > 0:
            interpretation = "과거 일반 스펙보다 최근 직무 중심 채용에서 요구 증가 가능성이 있는 자격증입니다."
        else:
            interpretation = "현재 수집 공고에서 보조적으로 확인되는 자격증입니다."

        trend_rows.append({
            "Certificate": cert_name,
            "CurrentCount": current_count,
            "CurrentRatioPercent": row["CurrentRatioPercent"],
            "Group": row["Group"],
            "Interpretation": interpretation
        })

    cert_trend_comparison = pd.DataFrame(trend_rows).sort_values("CurrentCount", ascending=False)
    column_korean_name = {'Certificate': '자격증', 'CurrentCount': '현재출현수', 'CurrentRatioPercent': '현재비율', 'Group': '분류', 'Interpretation': '해석'}
    save_csv_korean(cert_trend_comparison, "25_certificate_trend_comparison.csv", column_korean_name=column_korean_name)

    print("-저장 완료: 25_certificate_trend_comparison.csv")

    return cert_trend_comparison


def compare_language_certificates(cert_summary):
    # 어학 자격증 중 TOEIC, OPIc, TOEIC Speaking을 따로 비교합니다.
    language_certs = ["TOEIC", "OPIc", "TOEIC Speaking", "TOEFL", "IELTS", "TEPS"]
    language_compare = cert_summary[cert_summary["Certificate"].isin(language_certs)].copy()
    language_compare = language_compare.sort_values("CurrentCount", ascending=False)

    column_korean_name = {'Certificate': '자격증', 'CurrentCount': '현재출현수', 'CurrentRatioPercent': '현재비율', 'Group': '분류', 'SiteCount': '출현사이트수', 'KeywordCount': '출현검색어수', 'Sites': '출현사이트', 'Keywords': '출현검색어'}
    save_csv_korean(language_compare, "26_language_certificate_comparison.csv", column_korean_name=column_korean_name)
    print("-저장 완료: 26_language_certificate_comparison.csv")
    print("-어학 자격증도 최소", MINIMUM_CERTIFICATE_COUNT, "건 이상 확인된 항목만 남겼습니다.")

    if len(language_compare) > 0:
        toeic_count = int(language_compare.loc[language_compare["Certificate"] == "TOEIC", "CurrentCount"].sum())
        opic_count = int(language_compare.loc[language_compare["Certificate"] == "OPIc", "CurrentCount"].sum())
        toeic_speaking_count = int(language_compare.loc[language_compare["Certificate"] == "TOEIC Speaking", "CurrentCount"].sum())

        print("TOEIC 현재 공고 출현 수:", toeic_count)
        print("OPIc 현재 공고 출현 수:", opic_count)
        print("TOEIC Speaking 현재 공고 출현 수:", toeic_speaking_count)

        if opic_count + toeic_speaking_count > toeic_count:
            print("해석: 현재 수집 공고에서는 말하기 중심 어학 자격증의 출현이 TOEIC보다 더 크게 나타납니다.")
        elif toeic_count > 0:
            print("해석: 현재 수집 공고에서도 TOEIC이 여전히 중요한 어학 자격으로 확인됩니다.")
        else:
            print("해석: 현재 수집 공고에서는 어학 자격증 요구가 뚜렷하게 나타나지 않았습니다.")
    else:
        print("해석: 최소 출현 기준을 넘긴 어학 자격증이 없어, 어학 자격증 비교는 보조 분석에서 제외합니다.")

    return language_compare
