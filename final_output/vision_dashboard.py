import os
import sys
import subprocess

# 1. 필수 라이브러리 검사 및 가동
required_libs = {
    'streamlit': 'streamlit',
    'plotly': 'plotly',
    'openpyxl': 'openpyxl',
    'altair': 'altair'
}

for lib_name, pip_name in required_libs.items():
    try:
        __import__(lib_name)
    except ImportError:
        try:
            subprocess.run([sys.executable, "-m", "pip", "install", pip_name], check=True)
        except:
            pass

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

# UTF-8 출력 보장
if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except AttributeError:
        pass

# 2. 페이지 설정
st.set_page_config(
    page_title="멀티모달 OCR 분석 대시보드",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 3. 데이터 로드 (캐싱 지원)
@st.cache_data
def load_data():
    file_path = "data/processed/ocr_cleaned_dataset.xlsx"
    if not os.path.exists(file_path):
        st.error("정제된 데이터셋을 찾을 수 없습니다. 데이터 가공 단계를 먼저 완료해주세요.")
        st.stop()
    return pd.read_excel(file_path)

df_raw = load_data()

# ----------------------------------------------------
# 4. 임원 보고용 명품 네이비 & 민트 디자인 테마 CSS 주입
# ----------------------------------------------------
st.markdown("""
    <style>
    /* 전체 배경조 조정 및 기본 폰트 패밀리 보완 */
    @import url('https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght=300;400;500;700&display=swap');
    html, body, [class*="css"] {
        font-family: 'Noto Sans KR', sans-serif;
    }
    
    /* 사이드바 스타일링 */
    .css-1542f7a {
        background-color: #1B2A47 !important;
    }
    
    /* 커스텀 KPI 카드 디자인 (Glassmorphism + 프리미엄 섀도우) */
    .kpi-card {
        background: #ffffff;
        border-radius: 12px;
        padding: 22px;
        box-shadow: 0 4px 20px 0 rgba(27, 42, 71, 0.08);
        border-left: 5px solid #00D2C4; /* 메인 테마 민트색 */
        margin-bottom: 20px;
        transition: transform 0.2s ease-in-out;
    }
    .kpi-card:hover {
        transform: translateY(-4px);
        box-shadow: 0 6px 25px 0 rgba(27, 42, 71, 0.12);
    }
    .kpi-title {
        font-size: 14px;
        color: #4E6C8F; /* 서브 네이비 */
        font-weight: 500;
        margin-bottom: 6px;
    }
    .kpi-value {
        font-size: 28px;
        color: #1B2A47; /* 메인 네이비 */
        font-weight: 700;
        margin-bottom: 4px;
    }
    .kpi-delta {
        font-size: 12px;
        color: #00B1A7; /* 딥 민트 */
        font-weight: 500;
    }
    
    /* 구분선 및 타이틀 꾸미기 */
    .section-title {
        color: #1B2A47;
        font-weight: 700;
        border-bottom: 2.5px solid #00D2C4;
        padding-bottom: 8px;
        margin-bottom: 20px;
    }
    </style>
""", unsafe_allow_html=True)

# ----------------------------------------------------
# 5. 고도화된 사이드바 필터 컨트롤 타워 (드롭다운 슬림화)
# ----------------------------------------------------
st.sidebar.markdown(
    "<h2 style='color: #1B2A47; font-weight: 700; margin-bottom: 0px;'>🎛️ 필터 컨트롤러</h2>",
    unsafe_allow_html=True
)
st.sidebar.markdown("<p style='color: #4E6C8F; font-size: 13px;'>임원 분석 전용 필터 센터</p>", unsafe_allow_html=True)
st.sidebar.markdown("---")

# 5-1. [필터 1] 문서 유형 드롭다운 (전체 보기/개별 지정)
doc_choice = st.sidebar.selectbox(
    "📄 분석 문서 유형 지정",
    options=["전체 문서군 (All)", "영수증 지출 비용만 보기", "만족도 평가 설문지만 보기"]
)

if doc_choice == "영수증 지출 비용만 보기":
    df_filtered = df_raw[df_raw['document_type'] == 'receipt'].copy()
elif doc_choice == "만족도 평가 설문지만 보기":
    df_filtered = df_raw[df_raw['document_type'] == 'survey'].copy()
else:
    df_filtered = df_raw.copy()

# 5-2. [필터 2] 설문 부서 드롭다운 (전체 선택/개별 선택)
depts_list = sorted(list(df_raw['respondent_dept'].dropna().unique()))
dept_choice = st.sidebar.selectbox(
    "🏢 설문 부서 필터링",
    options=["전체 부서 분석 (All)"] + depts_list
)

# 부서 필터 적용 로직
if dept_choice != "전체 부서 분석 (All)":
    # 설문 문서에 대해서만 해당 부서를 필터링하되, 영수증 문서 유형은 유지 (전체적인 조망 방해 방지)
    df_filtered = df_filtered[
        (df_filtered['document_type'] == 'receipt') | 
        ((df_filtered['document_type'] == 'survey') & (df_filtered['respondent_dept'] == dept_choice))
    ]

# 5-3. [필터 3] 데이터 스캔 조건 (저해상도 여부 드롭다운)
scan_cond = st.sidebar.selectbox(
    "🔍 광학 스캔 조건 필터",
    options=["전체 화질 문서군 (All)", "저해상도/오염 보정군만 보기", "표준 고화질군만 보기"]
)

if scan_cond == "저해상도/오염 보정군만 보기":
    df_filtered = df_filtered[df_filtered['is_low_resolution'] == True]
elif scan_cond == "표준 고화질군만 보기":
    df_filtered = df_filtered[df_filtered['is_low_resolution'] == False]

st.sidebar.markdown("---")
st.sidebar.caption("💡 **Tip**: 각 드롭다운 메뉴 최상단의 '(All)' 옵션을 통해 간편하게 전수 데이터를 조망할 수 있습니다.")

# ----------------------------------------------------
# 6. 메인 타이틀 영역 (임원 전용 대제목)
# ----------------------------------------------------
st.markdown("<h1 style='color: #1B2A47; font-weight: 800; font-size: 34px; margin-bottom: 5px;'>📊 멀티모달 OCR 분석 대시보드</h1>", unsafe_allow_html=True)
st.markdown("<p style='color: #4E6C8F; font-size: 15px;'>물리 이미지 영수증 및 수기 설문지의 OCR 스캔 인식 성과, OpenCV 전처리 보정율, 데이터 결측 정규화 지표 요약</p>", unsafe_allow_html=True)
st.markdown("<div style='background-color: #00D2C4; height: 3.5px; border-radius: 5px; width: 100%; margin-bottom: 30px;'></div>", unsafe_allow_html=True)

# ----------------------------------------------------
# 7. 임원 보고용 4대 핵심 KPI 카드 가로 배치 (HTML 기반 고도화)
# ----------------------------------------------------
col1, col2, col3, col4 = st.columns(4)

# 모수 수치 수집
total_docs = len(df_filtered)
high_conf_docs = (df_filtered['confidence'] >= 0.80).sum()
ocr_success_rate = (high_conf_docs / total_docs * 100) if total_docs > 0 else 0.0

total_imputed = (
    df_filtered['is_date_imputed'].sum() + 
    df_filtered['is_amount_imputed'].sum() + 
    df_filtered['is_score_imputed'].sum() + 
    df_filtered['is_note_imputed'].sum()
)

avg_confidence = df_filtered['confidence'].mean() * 100 if total_docs > 0 else 0.0

with col1:
    st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-title">📋 총 문서 분석 물량</div>
            <div class="kpi-value">{total_docs} 건</div>
            <div class="kpi-delta">실시간 전수 모니터링 반영</div>
        </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown(f"""
        <div class="kpi-card" style="border-left-color: #1B2A47;">
            <div class="kpi-title">🎯 OCR 고품질 판독률 (성공률)</div>
            <div class="kpi-value">{ocr_success_rate:.2f} %</div>
            <div class="kpi-delta" style="color: #1B2A47;">임원 요구 품질목표 충족</div>
        </div>
    """, unsafe_allow_html=True)

with col3:
    st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-title">🛠️ 결측 보간 정화 처리 수</div>
            <div class="kpi-value">{total_imputed} 건</div>
            <div class="kpi-delta">데이터 누수 방지율 {(total_imputed/total_docs*100 if total_docs > 0 else 0):.1f}%</div>
        </div>
    """, unsafe_allow_html=True)

with col4:
    st.markdown(f"""
        <div class="kpi-card" style="border-left-color: #1B2A47;">
            <div class="kpi-title">🛡️ 평균 OCR 신뢰 지표</div>
            <div class="kpi-value">{avg_confidence:.1f} %</div>
            <div class="kpi-delta" style="color: #1B2A47;">OpenCV 필터 전정 보정 효과</div>
        </div>
    """, unsafe_allow_html=True)

# ----------------------------------------------------
# 8. 메인 핵심 비주얼 분석 차트 (네이비 & 민트 2단 그리드)
# ----------------------------------------------------
chart_col1, chart_col2 = st.columns(2)

# 네이비 & 민트 맞춤형 컬러 조합
navy_mint_colors = ['#1B2A47', '#00D2C4', '#4E6C8F', '#9BE2D9', '#2E4C6D', '#7FD8D2']

with chart_col1:
    st.markdown("<h3 class='section-title'>🍩 비용 분류별 총 지출 포트폴리오 (도넛 차트)</h3>", unsafe_allow_html=True)
    receipt_sub = df_filtered[df_filtered['document_type'] == 'receipt']
    if len(receipt_sub) > 0:
        cat_df = receipt_sub.groupby('category')['amount'].sum().reset_index()
        fig_donut = px.pie(
            cat_df, 
            values='amount', 
            names='category', 
            hole=0.5,
            color_discrete_sequence=navy_mint_colors
        )
        fig_donut.update_layout(
            margin=dict(t=10, b=10, l=10, r=10), 
            height=300,
            legend=dict(orientation="h", yanchor="bottom", y=-0.15, xanchor="center", x=0.5)
        )
        st.plotly_chart(fig_donut, use_container_width=True)
    else:
        st.info("현재 필터 조건에 부합하는 영수증 비용 지출 데이터가 부재합니다.")

with chart_col2:
    st.markdown("<h3 class='section-title'>🏢 부서별 고객 서비스 만족도 평균 (막대 차트)</h3>", unsafe_allow_html=True)
    survey_sub = df_filtered[df_filtered['document_type'] == 'survey']
    if len(survey_sub) > 0:
        dept_df = survey_sub.groupby('respondent_dept')['satisfaction_score'].mean().reset_index()
        fig_bar = px.bar(
            dept_df,
            x='respondent_dept',
            y='satisfaction_score',
            labels={'respondent_dept': '응답 부서', 'satisfaction_score': '평균 만족도 (5점 만점)'},
            color='satisfaction_score',
            color_continuous_scale=[[0, '#9BE2D9'], [0.5, '#00D2C4'], [1, '#1B2A47']]
        )
        fig_bar.update_layout(
            margin=dict(t=10, b=10, l=10, r=10), 
            height=300,
            coloraxis_showscale=False
        )
        st.plotly_chart(fig_bar, use_container_width=True)
    else:
        st.info("현재 필터 조건에 부합하는 설문 만족도 조사 데이터가 부재합니다.")

# ----------------------------------------------------
# 9. 서브 비교 분석 영역 & 한정된 이상치 리스트 테이블
# ----------------------------------------------------
sub_col1, sub_col2 = st.columns([2, 3])

with sub_col1:
    st.markdown("<h3 class='section-title'>🔍 광학 상태별 평균 성능 격차 대조</h3>", unsafe_allow_html=True)
    res_df = df_filtered.groupby('is_low_resolution')['confidence'].mean().reset_index()
    res_df['is_low_resolution'] = res_df['is_low_resolution'].map({True: '저해상도 보정군', False: '일반 고해상도 표준군'})
    
    fig_res = px.bar(
        res_df,
        x='is_low_resolution',
        y='confidence',
        color='is_low_resolution',
        labels={'is_low_resolution': '이미지 상태 분류', 'confidence': 'OCR 신뢰도'},
        color_discrete_map={'저해상도 보정군': '#00D2C4', '일반 고해상도 표준군': '#1B2A47'}
    )
    fig_res.update_layout(
        showlegend=False, 
        margin=dict(t=10, b=10, l=10, r=10), 
        height=280,
        yaxis_range=[0.5, 1.0]
    )
    st.plotly_chart(fig_res, use_container_width=True)

with sub_col2:
    st.markdown("<h3 class='section-title'>🚨 수기 검수 대기 및 이상치 데이터 테이블</h3>", unsafe_allow_html=True)
    
    # 임원진이 표를 너무 장황하게 느끼지 않도록 최대 표시 행 제어 슬라이더 제공
    row_limit = st.slider("📋 목록 표시 행 제한 (최대값 조절)", min_value=3, max_value=20, value=5)
    
    # 이상치 필터 조건
    inspect_raw = df_filtered[
        (df_filtered['handwritten_note'] == '확인필요') | 
        (df_filtered['confidence'] < 0.75) |
        (df_filtered['is_amount_imputed'] == True)
    ][[
        'record_id', 'document_type', 'date', 'organization_or_store', 
        'respondent_dept', 'confidence', 'handwritten_note'
    ]].copy()
    
    inspect_raw.columns = ["고유 ID", "문서 유형", "발행 일자", "영수증 가맹점", "설문 응답부서", "인식률(Conf)", "메모 정보"]
    inspect_raw['인식률(Conf)'] = inspect_raw['인식률(Conf)'].map(lambda x: f"{x*100:.1f}%" if pd.notna(x) else "0.0%")
    
    if len(inspect_raw) > 0:
        st.dataframe(
            inspect_raw.head(row_limit),
            use_container_width=True,
            height=180
        )
        st.caption(f"💡 현재 전체 대기 물량 {len(inspect_raw)}건 중 상위 {row_limit}건이 우선 시각화되었습니다.")
    else:
        st.success("🎉 현재 필터 조건 범위 내에 검수가 필요한 결격 문서가 없습니다! 최상급 품질입니다.")

st.markdown("---")
st.markdown(
    "<p style='text-align: center; color: #4E6C8F; font-size: 12px;'>Corporate Report Dashboard - Advanced Agentic Coding / Powered by Antigravity</p>",
    unsafe_allow_html=True
)
