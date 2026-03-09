import pandas as pd
from datetime import datetime
from typing import Optional
import os
import requests
from sklearn.linear_model import LinearRegression
import numpy as np
from dotenv import load_dotenv

load_dotenv()

def _rename_columns_if_needed(df: pd.DataFrame) -> pd.DataFrame:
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
    return df.rename(columns={k: v for k, v in rename_columns.items() if k in df.columns})

def fetch_latest_transactions(csv_path: str = 'seoul_apt_2024.csv') -> pd.DataFrame:
    """CSV에서 데이터 로드하고 기본 전처리(컬럼명, 거래금액 숫자화, 거래일 생성)를 수행합니다."""
    df = pd.read_csv(csv_path)
    df = _rename_columns_if_needed(df)

    if '거래금액' in df.columns:
        df['거래금액'] = df['거래금액'].astype(str).str.replace(',', '').astype(float)

    # 거래일 컬럼 생성(있으면 사용)
    if all(c in df.columns for c in ['년', '월', '일']):
        try:
            df['거래일'] = pd.to_datetime(df[['년', '월', '일']].astype(int))
        except Exception:
            df['거래일'] = pd.to_datetime(df['년'].astype(str) + '-' + df['월'].astype(str) + '-' + df['일'].astype(str), errors='coerce')

    # 전용면적 숫자화
    if '전용면적' in df.columns:
        df['전용면적'] = pd.to_numeric(df['전용면적'], errors='coerce')

    return df

def find_nearby_listings(df: pd.DataFrame, gu: str, dong: Optional[str], area: float, k: int = 5) -> pd.DataFrame:
    """주어진 구/동/면적에 대해 인근(유사) 거래 5건을 반환합니다.

    전략:
      - 동일 `자치구` 필터
      - 동일 `법정동` 우선, 부족하면 동일 구 전체에서 면적 차이 기준으로 보충
      - 정렬: (면적 차이 오름차순, 거래일 내림차순)
    """
    if '자치구' not in df.columns:
        return pd.DataFrame()

    cand = df[df['자치구'] == gu].copy()
    if cand.empty:
        return pd.DataFrame()

    # 동일 동 우선 필터
    if dong and '법정동' in cand.columns:
        same_dong = cand[cand['법정동'].astype(str).str.contains(str(dong))]
    else:
        same_dong = pd.DataFrame()

    def _score(df_frame):
        df_frame = df_frame.copy()
        df_frame['면적차'] = (df_frame['전용면적'] - area).abs()
        # 거래일이 있으면 -거래일을 사용하여 최신 우선
        if '거래일' in df_frame.columns:
            df_frame = df_frame.sort_values(['면적차', '거래일'], ascending=[True, False])
        else:
            df_frame = df_frame.sort_values('면적차', ascending=True)
        return df_frame

    results = pd.DataFrame()
    if not same_dong.empty:
        results = _score(same_dong)

    if len(results) < k:
        others = cand[~cand.index.isin(results.index)]
        others = _score(others)
        results = pd.concat([results, others]).head(k)
    else:
        results = results.head(k)

    # 선택된 컬럼만 정리해서 반환
    cols = [c for c in ['아파트', '법정동', '전용면적', '거래금액', '거래일'] if c in results.columns]
    return results[cols].copy()


def fetch_api_transactions(lawd_codes: list = None, start_ym: str = None, end_ym: str = None) -> pd.DataFrame:
    """국토교통부(국토부) 아파트 실거래가 OpenAPI 호출 구현입니다.

    인자:
      - lawd_codes: LAWD_CD 문자열 또는 문자열 리스트(예: '11110')
      - start_ym: 시작 연월 문자열 'YYYYMM' (디폴트: 10년 전 동일월)
      - end_ym: 종료 연월 문자열 'YYYYMM' (디폴트: 현재 연월)

    반환: 표준화된 DataFrame (없으면 빈 DataFrame)
    참고: 대량(전국) 조회는 시간이 오래걸리고 레이트 제한에 걸릴 수 있습니다.
    """
    api_key = os.getenv('API_KEY')
    if not api_key:
        return pd.DataFrame()

    # LAWD_CD를 리스트로 정리
    if lawd_codes is None:
        return pd.DataFrame()
    if isinstance(lawd_codes, str):
        lawd_codes = [c.strip() for c in lawd_codes.split(',') if c.strip()]

    # 날짜 범위 결정
    today = datetime.today()
    end_ym = end_ym or today.strftime('%Y%m')
    if start_ym is None:
        start_year = today.year - 9
        start_ym = f"{start_year}{today.month:02d}"

    # 월 단위 리스트 생성
    def months_between(start: str, end: str):
        s_year, s_month = int(start[:4]), int(start[4:6])
        e_year, e_month = int(end[:4]), int(end[4:6])
        months = []
        year, month = s_year, s_month
        while (year < e_year) or (year == e_year and month <= e_month):
            months.append(f"{year}{month:02d}")
            month += 1
            if month > 12:
                month = 1
                year += 1
        return months

    months = months_between(start_ym, end_ym)

    endpoint = 'http://openapi.molit.go.kr:8081/OpenAPI_ToolInstallPackage/service/rest/RTMSOBJSvc/getRTMSDataSvcAptTrade'

    results = []
    for lawd in lawd_codes:
        for ymd in months:
            params = {'serviceKey': api_key, 'LAWD_CD': lawd, 'DEAL_YMD': ymd}
            try:
                resp = requests.get(endpoint, params=params, timeout=30)
                resp.raise_for_status()
                # XML 응답 파싱
                import xml.etree.ElementTree as ET
                root = ET.fromstring(resp.content)
                for item in root.findall('.//item'):
                    row = {
                        '아파트': item.findtext('아파트'),
                        '거래금액': item.findtext('거래금액'),
                        '건축년도': item.findtext('건축년도'),
                        '년': item.findtext('년'),
                        '월': item.findtext('월'),
                        '일': item.findtext('일'),
                        '법정동': item.findtext('법정동'),
                        '전용면적': item.findtext('전용면적'),
                        '층': item.findtext('층'),
                    }
                    results.append(row)
            except Exception:
                # 실패해도 전체 프로세스를 멈추지 않음
                continue

    if not results:
        return pd.DataFrame()

    df = pd.DataFrame(results)
    # 문자열 숫자 정리
    if '거래금액' in df.columns:
        df['거래금액'] = df['거래금액'].astype(str).str.replace(',', '').replace('', pd.NA)
        df['거래금액'] = pd.to_numeric(df['거래금액'], errors='coerce')
    if '전용면적' in df.columns:
        df['전용면적'] = pd.to_numeric(df['전용면적'], errors='coerce')
    # 거래일 생성
    if all(c in df.columns for c in ['년', '월', '일']):
        df['거래일'] = pd.to_datetime(df['년'].astype(str) + '-' + df['월'].astype(str) + '-' + df['일'].astype(str), errors='coerce')

    return df


def aggregate_10yr_trend(df: pd.DataFrame, date_col: str = '거래일', price_col: str = '거래금액', group_filters: dict = None) -> pd.DataFrame:
    """최근 10년(연 단위) 중앙값 집계와 선형 추세선 계산을 반환합니다.

    Returns DataFrame with columns: ['연도','중앙값','추세값']
    """
    if group_filters:
        for k, v in group_filters.items():
            if k in df.columns:
                df = df[df[k] == v]

    df = df.copy()
    if date_col not in df.columns:
        return pd.DataFrame()

    df[date_col] = pd.to_datetime(df[date_col], errors='coerce')
    df = df.dropna(subset=[date_col, price_col])
    df['연도'] = df[date_col].dt.year

    # 최근 10년 범위
    max_year = df['연도'].max()
    min_year = max_year - 9
    df = df[(df['연도'] >= min_year) & (df['연도'] <= max_year)]

    if df.empty:
        return pd.DataFrame()

    agg = df.groupby('연도')[price_col].median().reset_index().rename(columns={price_col: '중앙값'})
    # 연도별 거래 건수
    counts = df.groupby('연도')[price_col].count().reset_index().rename(columns={price_col: '건수'})
    agg = agg.merge(counts, on='연도', how='left')
    agg['건수'] = agg['건수'].fillna(0).astype(int)

    # 결측 연도 보정: 연속 연도 만들고 병합
    years = pd.DataFrame({'연도': list(range(min_year, max_year+1))})
    agg = years.merge(agg, on='연도', how='left')
    agg['중앙값'] = agg['중앙값'].interpolate(method='linear')

    # 선형 회귀 추세 계산
    X = agg['연도'].values.reshape(-1, 1)
    y = agg['중앙값'].values
    model = LinearRegression()
    model.fit(X, y)
    trend = model.predict(X)
    agg['추세값'] = trend

    return agg


def find_lawd_codes_from_csv(gu: str = None, dong: str = None, csv_path: str = 'seoul_apt_2024.csv') -> str:
    """CSV 파일에서 자치구/동을 보고 가능한 sggCd(LAWD_CD)를 찾아 쉼표로 연결하여 반환합니다.
    반환값 예: '11110,11140'
    """
    try:
        df = pd.read_csv(csv_path)
    except Exception:
        return ''

    # 컬럼 표준화
    if '자치구' not in df.columns and 'sggCd' not in df.columns:
        return ''

    # 필터링
    mask = pd.Series([True] * len(df))
    if gu:
        mask = mask & df['자치구'].astype(str).str.contains(gu)
    if dong and '법정동' in df.columns:
        mask = mask & df['법정동'].astype(str).str.contains(dong)

    codes = []
    if 'sggCd' in df.columns:
        codes = df[mask]['sggCd'].dropna().unique().tolist()
    # sggCd 가 숫자로 존재하면 문자열로 변환
    codes = [str(int(c)) if (not isinstance(c, str) and pd.notna(c)) else str(c) for c in codes]
    codes = [c for c in codes if c and c != 'nan']
    return ','.join(sorted(set(codes)))
