import datetime

import matplotlib.font_manager as fm
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import requests
import streamlit as st

# set_page_config는 가장 먼저 호출
st.set_page_config(
    page_title="서울 지하철 승하차 인원 분석",
    page_icon="🚇",
    layout="wide",
)

# 인증키: Streamlit Secrets에서 읽기
try:
    api_key = st.secrets["seoulkey"]
except (KeyError, FileNotFoundError):
    st.error('인증키가 없습니다. Secrets에 seoulkey = "발급받은키" 를 등록해주세요.')
    st.stop()


def set_korean_font():
    """설치된 한글 폰트를 찾아 적용 (클라우드: 나눔고딕, 윈도우: 맑은 고딕)"""
    for path in fm.findSystemFonts():
        if "NanumGothic" in path:
            fm.fontManager.addfont(path)

    installed = {font.name for font in fm.fontManager.ttflist}
    for name in ["NanumGothic", "Malgun Gothic", "AppleGothic"]:
        if name in installed:
            plt.rcParams["font.family"] = name
            break
    plt.rcParams["axes.unicode_minus"] = False


st.markdown(
    """
    <style>
    .main-title {
        text-align: center;
        font-size: 2.3rem;
        font-weight: 800;
        background: linear-gradient(90deg, #ff758c 0%, #ff7eb3 50%, #f093fb 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.25rem;
    }
    .sub-caption {
        text-align: center;
        color: #7a7a8c;
        font-size: 0.98rem;
        margin-bottom: 1rem;
    }
    div[data-testid="stMetric"] {
        background-color: #fff5f8;
        border: 1px solid #ffd6e4;
        border-radius: 14px;
        padding: 14px 18px;
        box-shadow: 0 2px 10px rgba(255, 117, 140, 0.08);
    }
    .rank-card {
        background: linear-gradient(135deg, #fff8fa 0%, #fff0f5 100%);
        border-left: 5px solid #ff7eb3;
        border-radius: 12px;
        padding: 12px 16px;
        margin-bottom: 10px;
        box-shadow: 0 2px 8px rgba(255, 126, 179, 0.08);
        font-size: 1.05rem;
        color: #333333;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.markdown("### 🚇 조회 설정")
    selected_date = st.date_input("사용일자", value=datetime.date(2026, 11, 1))
    st.caption("원하는 날짜를 선택하면 해당 일자의 서울 지하철 승하차 통계를 불러옵니다.")

use_ymd = selected_date.strftime("%Y%m%d")
formatted_date = f"{use_ymd[:4]}년 {use_ymd[4:6]}월 {use_ymd[6:8]}일"

st.markdown(
    "<div class='main-title'>🚇 서울 지하철 역별 승하차 인원 분석</div>",
    unsafe_allow_html=True,
)
st.markdown(
    f"<div class='sub-caption'>조회 기준일: <b>{formatted_date}</b> · 서울 열린데이터광장 통계 시각화</div>",
    unsafe_allow_html=True,
)

with st.expander("프로젝트 설명서"):
    st.write("서울 열린데이터광장 CardSubwayStatsNew API를 통해 선택한 일자의 지하철 역·노선별 승하차 인원 데이터를 조회합니다.")
    st.write("수집된 데이터의 기본 정보와 총승객수 통계 요약, 상위 3개 역 순위를 계산하여 제공합니다.")
    st.write("역명(호선명) 기준 총승객수 상위 10개 항목의 승·하차 인원을 막대와 선 그래프로 시각화합니다.")

st.divider()

url = f"http://openapi.seoul.go.kr:8088/{api_key}/json/CardSubwayStatsNew/1/1000/{use_ymd}"

try:
    response = requests.get(url, timeout=15)
    response.raise_for_status()
    data = response.json()
except (requests.RequestException, ValueError) as e:
    # 오류 메시지에는 인증키가 포함된 주소가 있을 수 있어 종류만 표시
    st.error(f"API 요청에 실패했습니다. ({type(e).__name__}) 인증키와 네트워크를 확인해주세요.")
    st.stop()

rows = data.get("CardSubwayStatsNew", {}).get("row", [])

if not rows:
    message = data.get("RESULT", {}).get("MESSAGE", "")
    st.warning("해당 사용일자의 데이터가 없습니다. 다른 날짜를 선택해주세요.")
    if message:
        st.caption(f"API 응답: {message}")
    st.stop()

df = pd.DataFrame(rows)
df["GTON_TNOPE"] = pd.to_numeric(df["GTON_TNOPE"], errors="coerce")
df["GTOFF_TNOPE"] = pd.to_numeric(df["GTOFF_TNOPE"], errors="coerce")

st.subheader("📊 데이터 기본 정보")
col1, col2, col3 = st.columns(3)
col1.metric("총 수집된 역/노선 수", f"{len(df):,} 개")
col2.metric("결측치", f"{df.isnull().sum().sum():,} 개")
col3.metric("중복 행", f"{df.duplicated().sum():,} 개")

df["총승객수"] = df["GTON_TNOPE"] + df["GTOFF_TNOPE"]

st.subheader("📈 총승객수 통계 요약")
s_col1, s_col2, s_col3 = st.columns(3)
s_col1.metric("최대 총승객수", f"{df['총승객수'].max():,.0f} 명")
s_col2.metric("최소 총승객수", f"{df['총승객수'].min():,.0f} 명")
s_col3.metric("평균 총승객수", f"{df['총승객수'].mean():,.0f} 명")

st.subheader("🏆 역명별 총승객수 상위 3개 역")
top3 = df.groupby("SBWY_STNS_NM")["총승객수"].sum().sort_values(ascending=False).head(3)
medals = {1: "🥇", 2: "🥈", 3: "🥉"}
for rank, (station, total) in enumerate(top3.items(), start=1):
    badge = medals.get(rank, "🏅")
    st.markdown(
        f"<div class='rank-card'>{badge} <b>{rank}위. {station}</b> : <b>{total:,.0f}</b>명</div>",
        unsafe_allow_html=True,
    )

st.subheader("📉 역명(호선명) 기준 승하차 인원 상위 10개 항목")
df["역명(호선명)"] = df["SBWY_STNS_NM"] + "(" + df["SBWY_ROUT_LN_NM"] + ")"
grouped = df.groupby("역명(호선명)", as_index=False)[["GTON_TNOPE", "GTOFF_TNOPE", "총승객수"]].sum()
top10 = grouped.sort_values(by="총승객수", ascending=False).head(10)

# 스타일이 폰트 설정을 덮어쓰므로, 스타일 다음에 폰트 적용
plt.style.use("seaborn-v0_8-whitegrid")
set_korean_font()

fig, ax1 = plt.subplots(figsize=(14, 7), facecolor="#FFFDF9")
ax1.set_facecolor("#FFFDF9")

x = np.arange(len(top10))
ax1.bar(
    x,
    top10["총승객수"],
    width=0.72,
    color="#FFB6C1",
    edgecolor="#FF85A1",
    linewidth=1.2,
    alpha=0.92,
    label="총승객수",
)
ax1.set_ylabel("총승객수", fontsize=11, fontweight="bold", color="#444444")
ax1.yaxis.grid(True, linestyle="--", alpha=0.5, color="#E0D8D8")
ax1.xaxis.grid(False)
ax1.spines["top"].set_visible(False)

ax2 = ax1.twinx()
ax2.plot(
    x,
    top10["GTON_TNOPE"],
    marker="o",
    markersize=7,
    linewidth=2.3,
    color="#FF7F11",
    label="승차총승객수",
)
ax2.plot(
    x,
    top10["GTOFF_TNOPE"],
    marker="s",
    markersize=7,
    linewidth=2.3,
    color="#3A86FF",
    label="하차총승객수",
)
ax2.set_ylabel("승하차 승객수", fontsize=11, fontweight="bold", color="#444444")

# 기본 범위는 0~140,000, 데이터가 더 크면 자동으로 늘림
line_max = top10[["GTON_TNOPE", "GTOFF_TNOPE"]].max().max()
upper = max(140000, int(np.ceil(line_max / 20000)) * 20000)
ax2.set_ylim(0, upper)
ax2.set_yticks(np.arange(0, upper + 1, 20000))
ax2.grid(False)
ax2.spines["top"].set_visible(False)

ax1.set_xticks(x)
ax1.set_xticklabels(top10["역명(호선명)"], rotation=38, ha="right", fontsize=10, fontweight="bold", color="#333333")
ax1.tick_params(axis="y", colors="#555555")
ax2.tick_params(axis="y", colors="#555555")

handles1, labels1 = ax1.get_legend_handles_labels()
handles2, labels2 = ax2.get_legend_handles_labels()
# ax2에 범례를 두어야 선 그래프에 가려지지 않음
ax2.legend(
    handles1 + handles2,
    labels1 + labels2,
    loc="upper right",
    frameon=True,
    facecolor="white",
    edgecolor="#F3D5DE",
    fontsize=10,
)

ax1.set_title(
    f"[{formatted_date}] 지하철 역명(호선명) 기준 승하차 인원 상위 10개 항목",
    fontsize=14,
    fontweight="bold",
    pad=16,
    color="#222222",
)

fig.tight_layout()
st.pyplot(fig)
plt.close(fig)
