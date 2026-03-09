import pandas as pd
from datetime import datetime
from typing import Optional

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
