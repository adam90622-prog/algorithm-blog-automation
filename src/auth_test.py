"""
함수 역할:
  - OAuth 인증을 1회 수행하여 token.json을 생성한다.

중요한 개념&핵심:
  - 최초 1회만 브라우저 로그인 필요
  - 이후에는 token.json으로 자동 인증
"""

from google_auth_oauthlib.flow import InstalledAppFlow
from google.oauth2.credentials import Credentials
import os

SCOPES = [
    "https://www.googleapis.com/auth/documents",
    "https://www.googleapis.com/auth/drive"
]


def get_credentials():  # OAuth 인증 수행
    creds = None

    # ===== 기존 토큰 확인 =====
    if os.path.exists("token.json"):
        creds = Credentials.from_authorized_user_file("token.json", SCOPES)

    # ===== 없으면 로그인 =====
    if not creds or not creds.valid:
        flow = InstalledAppFlow.from_client_secrets_file(
            "credentials.json", SCOPES
        )

        creds = flow.run_local_server(port=0)

        # 왜 필요한가:
        # 로그인 후 받은 토큰을 저장해야 다음부터 자동 실행됨
        with open("token.json", "w") as token:
            token.write(creds.to_json())

    return creds


if __name__ == "__main__":
    get_credentials()
    print("✅ OAuth 인증 완료 → token.json 생성됨")