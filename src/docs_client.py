"""
무엇을 하는 파일인가:
  - OAuth 인증을 사용하여 특정 Google Drive 폴더에 Docs를 생성하고 내용을 작성한다.

이 파일에서 중요한 개념:
  - Drive API로 "위치 지정"
  - Docs API로 "내용 작성"
"""

import os
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build


# ===== 옵션: API 범위 =====
SCOPES = [
    "https://www.googleapis.com/auth/documents",
    "https://www.googleapis.com/auth/drive"
]

# 👉 너 폴더 ID 넣어라
FOLDER_ID = "1TttDF6MwKLpLc1eB9Sq08tdh6L4L8_kF"


def get_credentials():
    """
    무엇을 하는 함수인가:
      - OAuth 인증 정보를 가져온다.

    입력(옵션) 설명:
      - 없음

    출력:
      - Credentials 객체
    """

    creds = None

    if os.path.exists("token.json"):
        creds = Credentials.from_authorized_user_file("token.json", SCOPES)

    if not creds or not creds.valid:
        flow = InstalledAppFlow.from_client_secrets_file(
            "credentials.json",
            SCOPES
        )
        creds = flow.run_local_server(port=0)

        with open("token.json", "w") as token:
            token.write(creds.to_json())

    return creds


def create_and_write_doc(
    title: str,    # 문서 제목
    content: str   # 문서 내용
):
    """
    무엇을 하는 함수인가:
      - 지정된 폴더에 문서를 생성하고 내용을 작성한다.

    입력(옵션) 설명:
      - title: 문서 제목
      - content: 문서 내용

    출력:
      - document_id
    """

    creds = get_credentials()

    drive_service = build("drive", "v3", credentials=creds)
    docs_service = build("docs", "v1", credentials=creds)

    # ===== 1. 폴더 안에 문서 생성 =====
    file_metadata = {
        "name": title,
        "mimeType": "application/vnd.google-apps.document",
        "parents": [FOLDER_ID]
    }

    file = drive_service.files().create(
        body=file_metadata,
        fields="id"
    ).execute()

    doc_id = file.get("id")

    # ===== 2. 내용 작성 =====
    requests = [
        {
            "insertText": {
                "location": {"index": 1},
                "text": content
            }
        }
    ]

    docs_service.documents().batchUpdate(
        documentId=doc_id,
        body={"requests": requests}
    ).execute()

    print(f"[Docs 생성 완료] ID: {doc_id}")

    return doc_id


def read_doc_content(
    doc_id: str,   # Docs ID
):
    """
    무엇을 하는 함수인가:
      - Google Docs에서 본문 내용을 읽어온다.
    """

    # 왜 필요한가:
    # Docs 생성과 동일한 OAuth 계정을 사용해야 내용이 정확히 일치함
    creds = get_credentials()

    service = build("docs", "v1", credentials=creds)

    doc = service.documents().get(documentId=doc_id).execute()

    content = ""

    for element in doc.get("body").get("content"):
        if "paragraph" in element:
            for run in element["paragraph"].get("elements", []):
                text = run.get("textRun", {}).get("content")
                if text:
                    content += text

    return content

if __name__ == "__main__":
    creds = get_credentials()
    print("✅ OAuth 인증 완료 (token.json 생성됨)")