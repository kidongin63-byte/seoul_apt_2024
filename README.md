# Seoul APT 2024

간단한 Streamlit 앱입니다. 이 저장소는 `app.py`와 `requirements.txt`를 포함하며 Streamlit Community Cloud에 바로 배포할 수 있습니다.

배포 방법 (Streamlit Community Cloud):

1. https://share.streamlit.io 에 접속 후 GitHub으로 로그인합니다.
2. `New app` → Repository에서 `kidongin63-byte/seoul_apt_2024` 선택, Branch는 `main`, Main file은 `app.py`로 설정합니다.
3. Deploy를 클릭하면 자동으로 빌드가 시작됩니다.

환경변수 / 시크릿:
- LAWD_CD 같은 API 키나 민감한 값은 로컬 `.env`가 아닌 Streamlit Cloud의 `Settings -> Secrets`에 추가하세요.
  예: `LAWD_API_KEY="your_key_here"`

문제 해결 팁:
- 빌드 실패 시 `requirements.txt`에 누락된 패키지가 있는지 확인하세요.
- CSV 파일(`seoul_apt_2024.csv`)이 필요합니다. 데이터 파일을 공개 리포지토리에 넣지 않으려면 Streamlit Cloud의 시크릿 스토리지 또는 외부 스토리지(예: S3)에서 불러오도록 수정하세요.

도움이 더 필요하면 알려주세요 — Streamlit Cloud에서 앱 생성 절차를 화면으로 안내해드릴게요.
