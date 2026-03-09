
import streamlit as st
import pandas as pd
import numpy as np
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import r2_score, mean_absolute_error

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
menu = st.sidebar.radio('메뉴 이동', ['📊 대시보드', '🔮 가격 예측', '🔎 인근 시세', '📋 데이터'])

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