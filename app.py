
import streamlit as st
import pandas as pd
import numpy as np
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import r2_score, mean_absolute_error
import altair as alt
from datetime import datetime

# 1. 페이지 설정
st.set_page_config(page_title='🏠 서울 아파트 분석', layout='wide')

# 2. 데이터 로드 함수
@st.cache_data
def load_data():
	df = pd.read_csv('seoul_apt_2024.csv')

	# 💡 이 한 줄만 추가하세요! (dealAmount를 거래금액으로 이름 변경)
	rename_columns = {
		'aptNm': '아파트',
		'dealAmount': '거래금액',
		'excluUseAr': '전용면적',
		'buildYear': '건축년도',
		'floor': '층',
		'dealYear': '년',
		'dealMonth': '월',
		'dealDay': '일',
		'umdNm': '법정동',
		'자치구': '자치구'
	}

	# 존재하지 않는 컬럼이 있을 수 있으므로 예외 처리하며 변경
	df = df.rename(columns=rename_columns)

	# 전처리
	df['거래금액'] = df['거래금액'].replace(',', '', regex=True).astype(float)
	df['건물나이'] = 2024 - df['건축년도']
	df['㎡당가격'] = round(df['거래금액'] / df['전용면적'], 1)
	return df

st.balloons()
import streamlit.components.v1 as components

# 1. 폭죽/꽃가루 대포 함수 정의
def confetti_cannon():
    # 자바스크립트로 화려한 효과를 생성하는 코드입니다.
    html_code = """
    <script src="https://cdn.jsdelivr.net/npm/canvas-confetti@1.5.1/dist/confetti.browser.min.js"></script>
    <script>
        var end = Date.now() + (2 * 1000);
        var colors = ['#bb0000', '#ffffff'];
        (function frame() {
            confetti({
                particleCount: 5,
                angle: 60,
                spread: 55,
                origin: { x: 0 },
                colors: colors
            });
            confetti({
                particleCount: 5,
                angle: 120,
                spread: 55,
                origin: { x: 1 },
                colors: colors
            });
            if (Date.now() < end) {
                requestAnimationFrame(frame);
            }
        }());
    </script>
    """
    components.html(html_code, height=0)
# 3. 모델 학습 함수
@st.cache_resource
def train_model(df):
	features = ['전용면적', '건축년도', '층', '월', '건물나이', '자치구코드']

	# 인코딩
	le = LabelEncoder()
	df['자치구코드'] = le.fit_transform(df['자치구'])

	X = df[features]
	y = df['거래금액']

	model = GradientBoostingRegressor(n_estimators=200, max_depth=5, random_state=42)
	model.fit(X, y)

	pred = model.predict(X)
	r2 = r2_score(y, pred)
	mae = mean_absolute_error(y, pred)

	return model, le, features, r2, mae

# 앱 실행
df = load_data()
model, le, features, r2, mae = train_model(df)

# 사이드바
menu = st.sidebar.radio('메뉴 이동', ['📊 대시보드', '🔮 가격 예측', '🔎 인근 시세', '📈 10년 추세', '📋 데이터'])

# 5. 대시보드 페이지
if menu == '📊 대시보드':
	st.title('📊 서울 아파트 시장 대시보드')

	# 필터
	col1, col2, col3 = st.columns(3)
	months = col1.multiselect('월 선택', sorted(df['월'].unique()), default=sorted(df['월'].unique()))
	districts = col2.multiselect('자치구 선택', sorted(df['자치구'].unique()), default=sorted(df['자치구'].unique()))
	price_range = col3.slider('가격 범위(만원)', int(df['거래금액'].min()), int(df['거래금액'].max()), (0, 300000))

	# 필터링
	filtered_df = df[(df['월'].isin(months)) & (df['자치구'].isin(districts)) & 
					 (df['거래금액'] >= price_range[0]) & (df['거래금액'] <= price_range[1])]

	# KPI
	c1, c2, c3, c4 = st.columns(4)
	c1.metric("거래 건수", f"{len(filtered_df):,}")
	c2.metric("평균 가격", f"{int(filtered_df['거래금액'].mean()):,}만원")
	c3.metric("중앙 가격", f"{int(filtered_df['거래금액'].median()):,}만원")
	c4.metric("평균 면적", f"{filtered_df['전용면적'].mean():.1f}㎡")

	# 차트
	st.divider()
	col_a, col_b = st.columns(2)

	with col_a:
		st.subheader('자치구별 중앙 가격')
		st.bar_chart(filtered_df.groupby('자치구')['거래금액'].median())

	with col_b:
		st.subheader('월별 가격 추이')
		st.line_chart(filtered_df.groupby('월')['거래금액'].mean())

# 6. 가격 예측 페이지
elif menu == '🔮 가격 예측':
	st.title('🔮 아파트 가격 예측')

	with st.form('predict_form'):
		col1, col2 = st.columns(2)
		dist = col1.selectbox('자치구', sorted(df['자치구'].unique()))
		area = col2.number_input('전용면적(㎡)', 30.0, 300.0, 84.0)
		floor = col1.number_input('층', 1, 50, 10)
		year = col2.number_input('건축년도', 1980, 2024, 2010)
		month = col1.number_input('거래월', 1, 12, 1)

		submitted = st.form_submit_button('예측하기')

	if submitted:
		# 데이터 전처리
		dist_code = le.transform([dist])[0]
		building_age = 2024 - year
		input_data = pd.DataFrame([[area, year, floor, month, building_age, dist_code]], columns=features)

		# 예측
		price = model.predict(input_data)[0]

		# 💡 [추가] 최고가 갱신 여부 확인
		max_price = df['거래금액'].max()

		# 결과 출력
		st.success(f'예측 거래금액: **{int(price):,}만원**')
		st.info(f'약 {price/10000:.2f}억원 / ㎡당 {int(price/area):,}만원 / 평당 {int(price/(area/3.3058)):,}만원')

		# 💡 [핵심] 최고가 갱신 시 축하 이벤트!
		if price > max_price:
			st.balloons()  # 풍선이 올라와요!
			st.snow()      # 종이가루처럼 눈이 내려요!
			st.warning("🎉 와! 최고가 기록을 갱신했습니다!")

# 6-2. 인근 시세 찾기
elif menu == '🔎 인근 시세':
	st.title('🔎 인근 시세 — 최근 거래 기반 인근 5건')
	from utils import fetch_latest_transactions, find_nearby_listings

	# 데이터 로드(캐시된 기존 df와 충돌하지 않음)
	df_latest = fetch_latest_transactions('seoul_apt_2024.csv')

	gu_list = sorted(df_latest['자치구'].dropna().unique()) if '자치구' in df_latest.columns else []
	gu_sel = st.selectbox('자치구 선택', gu_list)

	dong_list = sorted(df_latest[df_latest['자치구'] == gu_sel]['법정동'].dropna().unique()) if ('법정동' in df_latest.columns and gu_sel) else []
	dong_sel = st.selectbox('법정동 선택 (선택사항)', [''] + list(dong_list))

	area_sel = st.number_input('전용면적(㎡) 입력', min_value=10.0, max_value=1000.0, value=84.0)

	if st.button('인근 5건 찾기'):
		results = find_nearby_listings(df_latest, gu_sel, dong_sel if dong_sel != '' else None, area_sel, k=5)
		if results.empty:
			st.info('조건에 맞는 거래가 없습니다. 범위를 넓혀 재시도하세요.')
		else:
			# 포맷: 금액 천단위 콤마
			if '거래금액' in results.columns:
				results['거래금액'] = results['거래금액'].apply(lambda x: f"{int(x):,}원")
			st.dataframe(results.reset_index(drop=True))

# 7. 데이터 페이지
elif menu == '📋 데이터':
	st.title('📋 데이터 확인')
	st.dataframe(df.head(200))
	st.subheader('통계 요약')
	st.write(df.describe())

# 8. 10년 추세 페이지
elif menu == '📈 10년 추세':
	st.title('📈 최근 10년 시세 추세')
	from utils import aggregate_10yr_trend, fetch_api_transactions

	# 서울 전용 모드: 구/동 드릴다운
	if 'selected_sigungu' not in st.session_state:
		st.session_state.selected_sigungu = None
	if 'selected_dong' not in st.session_state:
		st.session_state.selected_dong = None

	st.markdown('**서울 전용 — 구/동 선택**')
	st.info('현재 10년 추세는 서울(구/동) 전용 모드입니다.')

	st.markdown('**2) 시/군/구 선택 (CSV에 있는 값 우선 제안)**')
	# CSV에서 '서울' 포함 행을 찾아 서울의 자치구 목록 생성
	gu_options = []
	if '자치구' in df.columns:
		try:
			mask = df.apply(lambda row: row.astype(str).str.contains('서울').any(), axis=1)
			seoul_rows = df[mask]
			gu_options = sorted(seoul_rows['자치구'].dropna().unique())
		except Exception:
			gu_options = sorted(df['자치구'].dropna().unique())

	sel_gu = st.selectbox('시/군/구 선택 (서울 자치구 목록)', options=[''] + gu_options)
	if sel_gu:
		st.session_state.selected_sigungu = sel_gu

	st.markdown('**3) 동 선택 (선택사항)**')
	dong_options = []
	if '법정동' in df.columns:
		if sel_gu:
			dong_options = sorted(df[df['자치구'] == sel_gu]['법정동'].dropna().unique())
		else:
			# 구가 선택되지 않은 경우, 서울 전체에서 동 제안
			try:
				mask = df.apply(lambda row: row.astype(str).str.contains('서울').any(), axis=1)
				seoul_rows = df[mask]
				dong_options = sorted(seoul_rows['법정동'].dropna().unique())
			except Exception:
				dong_options = []
	sel_dong = st.selectbox('동 선택 (또는 직접 입력)', options=[''] + list(dong_options))
	if sel_dong:
		st.session_state.selected_dong = sel_dong

	st.markdown('**기간 선택 (YYYYMM 형식)**')
	col1, col2 = st.columns(2)
	with col1:
		start_ym_input = st.text_input('시작 연월 (YYYYMM)', value=f"{datetime.now().year-9}{datetime.now().month:02d}")
	with col2:
		end_ym_input = st.text_input('종료 연월 (YYYYMM)', value=f"{datetime.now().year}{datetime.now().month:02d}")

	use_api = st.checkbox('공공 API로 데이터 가져오기 (LAWD_CD 필요 — 선택시 자동추출 가능)', value=True)
	la_wd_input = ''
	if use_api:
		la_wd_input = st.text_input('LAWD_CD (직접 입력, 비워두면 선택된 구/동으로 자동 추출)', key='la_wd_input')
		if 'la_wd_auto' not in st.session_state:
			st.session_state['la_wd_auto'] = ''
		if st.button('LAWD_CD 찾기'):
			from utils import find_lawd_codes_from_csv
			codes = find_lawd_codes_from_csv(gu=sel_gu, dong=sel_dong)
			if codes:
				st.session_state['la_wd_auto'] = codes
				st.success(f'찾은 LAWD_CD: {codes}')
			else:
				st.session_state['la_wd_auto'] = ''
				st.warning('CSV에서 LAWD_CD를 찾지 못했습니다. 직접 입력해 주세요.')
		# 화면에 자동 채워진 값 표시
		if st.session_state.get('la_wd_auto'):
			st.info(f"자동 추출 LAWD_CD: {st.session_state.get('la_wd_auto')}")

	# 표시 단위 선택
	unit = st.radio('표시 단위', ['원', '만원', '억원'], index=2)

	if st.button('10년 추세 생성'):
		# Validate YYYYMM inputs
		def valid_yyyymm(s):
			return isinstance(s, str) and len(s) == 6 and s.isdigit()

		if not valid_yyyymm(start_ym_input) or not valid_yyyymm(end_ym_input):
			st.error('시작/종료 연월은 YYYYMM 형식이어야 합니다. 예: 201401')
			st.stop()

		# convert YYYYMM to date range (start_date, end_date)
		start_date = pd.to_datetime(f"{start_ym_input[:4]}-{start_ym_input[4:6]}-01", errors='coerce')
		end_y = int(end_ym_input[:4])
		end_m = int(end_ym_input[4:6])
		if end_m == 12:
			end_date = pd.to_datetime(f"{end_y+1}-01-01") - pd.Timedelta(days=1)
		else:
			end_date = pd.to_datetime(f"{end_y}-{end_m+1:02d}-01") - pd.Timedelta(days=1)

		# determine LAWD_CD and fetch data if API mode
		if use_api:
			# priority: direct input -> auto session value -> CSV fallback
			lawd_to_query = None
			if la_wd_input and la_wd_input.strip():
				lawd_to_query = la_wd_input.strip()
			elif st.session_state.get('la_wd_auto'):
				lawd_to_query = st.session_state.get('la_wd_auto')
			else:
				# fallback: extract sggCd from CSV for selected 구
				if sel_gu and 'sggCd' in df.columns:
					codes = df[df['자치구'] == sel_gu]['sggCd'].dropna().unique().tolist()
					if codes:
						lawd_to_query = ','.join(map(str, codes))

			if not lawd_to_query:
				st.warning('LAWD_CD를 찾지 못해 CSV로 대신 처리합니다. LAWD_CD를 입력하거나 "LAWD_CD 찾기" 버튼을 사용하세요.')
				data_source_df = df
			else:
				api_df = fetch_api_transactions(lawd_codes=lawd_to_query, start_ym=start_ym_input, end_ym=end_ym_input)
				data_source_df = api_df if (api_df is not None and not api_df.empty) else pd.DataFrame()
		else:
			data_source_df = df.copy()

		# 지역 필터 적용 — 서울 전용: 시/군/구(sel_gu)와 동(sel_dong)
		if not data_source_df.empty:
			# 우선 서울 필터: CSV 내부에서 '서울' 텍스트가 포함된 행만 사용
			try:
				data_source_df = data_source_df[data_source_df.apply(lambda row: row.astype(str).str.contains('서울').any(), axis=1)]
			except Exception:
				pass
		if not data_source_df.empty and sel_gu:
			if '자치구' in data_source_df.columns:
				data_source_df = data_source_df[data_source_df['자치구'] == sel_gu]
		if not data_source_df.empty and sel_dong:
			if '법정동' in data_source_df.columns:
				data_source_df = data_source_df[data_source_df['법정동'] == sel_dong]

		# 기간 필터
		if not data_source_df.empty and '거래일' in data_source_df.columns:
			data_source_df['거래일'] = pd.to_datetime(data_source_df['거래일'], errors='coerce')
			data_source_df = data_source_df[(data_source_df['거래일'] >= start_date) & (data_source_df['거래일'] <= end_date)]

		if data_source_df.empty:
			st.info('선택 조건에 해당하는 데이터가 없습니다.')
		else:
			agg = aggregate_10yr_trend(data_source_df)
			if agg.empty:
				st.info('데이터가 부족하여 집계할 수 없습니다.')
			else:
				# 단위 변환
				scale = 1
				label = '원'
				if unit == '만원':
					scale = 10000
					label = '만원'
				elif unit == '억원':
					scale = 100000000
					label = '억원'

				plot_df = agg.copy()
				plot_df['표시값'] = plot_df['중앙값'] / scale

				st.markdown(f'**연도별 중앙값 ({label}) 및 거래건수**')
				st.dataframe(plot_df[['연도', '중앙값', '건수']])

				base = alt.Chart(plot_df).encode(x=alt.X('연도:O', title='연도'))
				line = base.mark_line(point=True).encode(y=alt.Y('표시값:Q', title=f'중앙값 ({label})'))
				trend = base.mark_line(color='red').encode(y='추세값:Q')

				# 거래건수는 별도 바 차트
				bar = alt.Chart(plot_df).mark_bar(opacity=0.3).encode(x='연도:O', y=alt.Y('건수:Q', title='거래건수'))

				chart = (line + trend).properties(width=800, height=400)
				st.altair_chart(chart, use_container_width=True)
				st.subheader('연도별 거래건수')
				st.altair_chart(bar.properties(width=800, height=200), use_container_width=True)