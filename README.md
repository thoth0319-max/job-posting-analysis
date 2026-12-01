# 채용공고 크롤링과 데이터 품질 분석

사람인, 잡코리아, 원티드, 잡플래닛의 채용 검색 결과를 수집하고, Kiwi 형태소 분석기로 공고 제목과 수집 텍스트의 주요 단어를 분석한 프로젝트입니다.

![공고 제목에서 추출한 주요 단어 워드클라우드](results/14_title_wordcloud_refined.png)

## 수집 결과

2026년 6월 14일에 수집한 결과에는 서로 다른 URL 4,018개가 있습니다. 제목에서 자주 나온 단어는 마케팅(456회), 기획(384회), 영업(383회)입니다.

- [플랫폼별 수집 건수](results/04_collection_count_by_site.csv)
- [검색어별 수집 건수](results/09_collection_count_by_search_keyword.csv)
- [제목 단어 빈도](results/02_title_top_words.csv)

## 데이터 품질 점검

- 사람인이 표본의 60.3%를 차지합니다. 실제로 수집된 결과는 검색어 세 개에서 나온 단일 시점의 표본이므로, 수치는 이 표본 범위에서 해석합니다.
- 상세 텍스트가 채워진 500건은 모두 같은 AI 이력서 코칭 팝업이었습니다. 나머지 필드를 그대로 두고 해당 필드만 제외해 대소문자 구분 없이 `AI` 문자열을 세었더니, 해당 문자열이 포함된 행이 637건에서 162건으로 줄었습니다.
- 기존 자격증 집계는 회사명에 포함된 `토스`를 TOEIC Speaking으로, 기술명 `AWS`를 AWS 자격증으로 집계했습니다. 자격증 요구 여부를 확인하려면 자격요건과 우대사항을 추출한 뒤 문맥을 검증해야 합니다.

## 실행

프로젝트 폴더에서 가상환경을 만든 뒤 JupyterLab을 실행하세요.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
jupyter lab
```

`job_posting_analysis.ipynb`의 수집 셀은 사이트에 직접 요청을 보냅니다. 이전 수집 CSV가 있다면 수집 셀 대신 노트북에서 다음 코드를 실행해 전처리부터 시작할 수 있습니다.

```python
import pandas as pd

df = pd.read_csv("crawled_recruitment_posts_raw.csv", encoding="utf-8-sig", keep_default_na=False)
```

전체 분석에 필요한 수업 자료는 저장소에 포함되어 있지 않습니다. 가지고 있는 파일을 `assets/`에 아래 이름으로 배치하세요.

| 파일 | 사용 단계 |
|---|---|
| `stopwords-ko.txt` | 불용어 제거 |
| `NanumGothicBold.ttf` | 워드클라우드 |
| `SentiWord_info.json` | SentiWord 감성 분석 |
| `Korean-NRC-EmoLex.txt` | NRC 감정 분석 |

저장소의 결과 파일로 기존 표본을 확인할 수 있습니다. 수집 시점이나 사이트 구조가 달라지면 새 실행 결과도 달라질 수 있습니다.
