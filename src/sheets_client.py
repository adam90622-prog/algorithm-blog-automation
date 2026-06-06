import gspread
from google.oauth2.service_account import Credentials


def get_sheet():
    """
    무엇을 하는 함수인가:
      - Google Sheets에 연결해서 특정 시트를 가져온다.

    입력(옵션) 설명:
      - 없음

    출력:
      - sheet 객체 반환
    """

    scope = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive"
    ]

    creds = Credentials.from_service_account_file(
        "service_account.json",  # 키 파일 경로
        scopes=scope
    )

    client = gspread.authorize(creds)

    sheet = client.open("algorithm_blog").sheet1

    return sheet


if __name__ == "__main__":
    sheet = get_sheet()

    rows = sheet.get_all_records()

    print(rows)