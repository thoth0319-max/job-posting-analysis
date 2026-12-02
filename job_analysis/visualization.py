import html
from pathlib import Path


def make_html_wordcloud(freq_dict, title, output_file):
    # 패키지가 없는 환경에서 사용할 HTML 대체 워드클라우드입니다.
    # 단어 빈도에 따라 글자 크기를 다르게 하여 WordCloud의 핵심 기능인 빈도 기반 시각화를 유지합니다.
    if len(freq_dict) == 0:
        print(title, "에 사용할 단어가 없습니다.")
        return

    max_count = max(freq_dict.values())
    total_count = sum(freq_dict.values())
    color_list = ['#4a78a8', '#d95f5f', '#5aa469', '#8e6bbf', '#c9833b', '#3b9ca8', '#b85d9a']

    word_spans = []
    for idx, (word, count) in enumerate(freq_dict.items()):
        ratio = (count / max_count) ** 0.5
        font_size = int(16 + ratio * 42)
        percent = (count / total_count) * 100 if total_count > 0 else 0
        color = color_list[idx % len(color_list)]
        word_spans.append(
            '<span title="빈도: {count}, 비중: {percent:.2f}%" style="font-size:{font_size}px; color:{color};">{word}</span>'.format(
                count=count,
                percent=percent,
                font_size=font_size,
                color=color,
                word=html.escape(str(word))
            )
        )

    html_text = """<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<title>{title}</title>
<style>
body {{ font-family: Apple SD Gothic Neo, Malgun Gothic, NanumGothic, sans-serif; margin: 40px; background: #ffffff; color: #222222; }}
h1 {{ text-align: center; font-size: 26px; margin-bottom: 10px; }}
.note {{ text-align: center; color: #666666; margin-bottom: 28px; }}
.cloud {{ width: 920px; max-width: 100%; margin: 0 auto; line-height: 1.95; text-align: center; border: 1px solid #dddddd; padding: 28px; box-sizing: border-box; }}
.cloud span {{ display: inline-block; margin: 5px 9px; font-weight: 700; }}
</style>
</head>
<body>
<h1>{title}</h1>
<div class="note">HTML 워드클라우드입니다. 글자 크기는 단어 빈도를 의미합니다.</div>
<div class="cloud">
{words}
</div>
</body>
</html>""".format(title=html.escape(title), words='\n'.join(word_spans))

    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(html_text)
    print('-저장 완료:', output_file)


def render_wordcloud(freq_dict, title, output_file, font_path):
    if len(freq_dict) == 0:
        print(title, "에 사용할 단어가 없습니다.")
        return

    try:
        import matplotlib.pyplot as plt
        from wordcloud import WordCloud
    except ModuleNotFoundError:
        make_html_wordcloud(freq_dict, title, output_file.replace(".png", ".html"))
        return

    if not Path(font_path).is_file():
        make_html_wordcloud(freq_dict, title, output_file.replace(".png", ".html"))
        return

    wordcloud = WordCloud(
        font_path=font_path,
        background_color='white',
        colormap='Accent',
        width=600,
        height=400
    ).generate_from_frequencies(freq_dict)

    plt.figure(figsize=(12, 8))
    plt.imshow(wordcloud)
    plt.axis('off')
    plt.title(title, fontsize=16)
    plt.savefig(output_file, dpi=200, bbox_inches='tight')
    plt.show()
    plt.close()
    print('-저장 완료:', output_file)


def render_emotion_chart(nrc_summary):
    # matplotlib이 설치된 환경에서는 수업 파일처럼 막대그래프 PNG를 생성합니다.
    # matplotlib이 없는 환경에서는 HTML 막대그래프를 생성하여 노트북 실행이 중단되지 않게 합니다.
    try:
        import matplotlib.pyplot as plt
        MATPLOTLIB_AVAILABLE = True
    except ModuleNotFoundError:
        plt = None
        MATPLOTLIB_AVAILABLE = False
        print('matplotlib이 없어 HTML 대체 막대그래프를 생성합니다.')

    nrc_plot_data = nrc_summary.copy()

    emotion_name_map = {
        'Anger': '분노',
        'Anticipation': '기대',
        'Disgust': '혐오',
        'Fear': '두려움',
        'Joy': '기쁨',
        'Sadness': '슬픔',
        'Surprise': '놀람',
        'Trust': '신뢰',
        'Negative': '부정',
        'Positive': '긍정'
    }
    nrc_plot_data['emotion_korean'] = nrc_plot_data['emotion'].replace(emotion_name_map)

    if MATPLOTLIB_AVAILABLE:
        plt.rc('font', family='AppleGothic')
        plt.rcParams['axes.unicode_minus'] = False

        plt.figure(figsize=(12, 7))
        plt.bar(nrc_plot_data['emotion_korean'], nrc_plot_data['count'], color='#4a78a8')
        plt.title('NRC 감정사전 분석 결과', fontsize=16)
        plt.xlabel('감정 분류')
        plt.ylabel('출현 빈도')
        plt.xticks(rotation=0)
        plt.tight_layout()
        chart_file_name = '23_nrc_emotion_bar_chart.png'
        plt.savefig(chart_file_name, dpi=200, bbox_inches='tight')
        plt.show()
        plt.close()
        print('-저장 완료:', chart_file_name)
    else:
        max_count = int(nrc_plot_data['count'].max()) if len(nrc_plot_data) > 0 else 0
        rows = []
        for _, row in nrc_plot_data.iterrows():
            emotion = str(row['emotion_korean'])
            count = int(row['count'])
            width = 0 if max_count == 0 else int((count / max_count) * 100)
            rows.append(
                '<div class="row"><div class="label">{emotion}</div><div class="bar-wrap"><div class="bar" style="width:{width}%"></div></div><div class="count">{count}</div></div>'.format(
                    emotion=html.escape(emotion), width=width, count=count
                )
            )

        html_text = """<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<title>NRC 감정사전 분석 결과</title>
<style>
body {{ font-family: Apple SD Gothic Neo, Malgun Gothic, NanumGothic, sans-serif; margin: 40px; background: #ffffff; color: #222222; }}
h1 {{ font-size: 26px; margin-bottom: 24px; }}
.row {{ display: flex; align-items: center; gap: 12px; margin: 12px 0; }}
.label {{ width: 100px; font-weight: 700; }}
.bar-wrap {{ flex: 1; height: 28px; background: #eeeeee; border: 1px solid #dddddd; }}
.bar {{ height: 100%; background: #4a78a8; }}
.count {{ width: 80px; text-align: right; }}
</style>
</head>
<body>
<h1>NRC 감정사전 분석 결과</h1>
{rows}
</body>
</html>""".format(rows='\n'.join(rows))

        chart_file_name = '23_nrc_emotion_bar_chart.html'
        with open(chart_file_name, 'w', encoding='utf-8') as f:
            f.write(html_text)
        print('-저장 완료:', chart_file_name)

    return nrc_plot_data[['emotion_korean', 'count']]
