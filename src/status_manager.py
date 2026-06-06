import os
from datetime import datetime
import re

"""
무엇을 하는 파일인가:
  - Google Sheets의 컬럼 이름 기반으로 안전하게 값을 업데이트하는 유틸 모듈이다.
  - 컬럼 순서가 바뀌어도 코드가 깨지지 않도록 보호한다.

이 파일에서 중요한 개념:
  - 컬럼 이름 → 컬럼 인덱스 매핑
  - 모든 업데이트는 "컬럼 이름 기준"으로 수행
"""


def get_column_map(sheet):
    """
    무엇을 하는 함수인가:
      - 시트의 첫 번째 행(헤더)을 읽어서 컬럼 이름 → 위치(index) 매핑을 만든다.

    입력(옵션) 설명:
      - sheet: gspread worksheet 객체

    출력:
      - dict: {컬럼명: 컬럼번호}
    """
    headers = sheet.row_values(1)

    # 왜 필요한가:
    # Sheet 컬럼 순서가 바뀌면 index 기반 코드는 전부 깨진다.
    return {col_name: idx + 1 for idx, col_name in enumerate(headers)}


def update_status(
    sheet,            # gspread worksheet
    row_idx,          # 행 번호
    column_map,       # 컬럼 매핑 dict
    status,           # 변경할 상태 값
):
    """
    무엇을 하는 함수인가:
      - status 컬럼을 업데이트한다.
    """
    sheet.update_cell(row_idx, column_map["status"], status)


def update_docs_id(
    sheet,            # gspread worksheet
    row_idx,          # 행 번호
    column_map,       # 컬럼 매핑 dict
    doc_id,           # Docs ID
):
    """
    무엇을 하는 함수인가:
      - docs_id 컬럼을 업데이트한다.
    """
    sheet.update_cell(row_idx, column_map["docs_id"], doc_id)


def update_doc_url(
    sheet,            # gspread worksheet
    row_idx,          # 행 번호
    column_map,       # 컬럼 매핑 dict
    doc_url,          # Docs URL
):
    """
    무엇을 하는 함수인가:
      - doc_url 컬럼을 업데이트한다.
    """
    sheet.update_cell(row_idx, column_map["doc_url"], doc_url)


def update_post_url(
    sheet,            # gspread worksheet
    row_idx,          # 행 번호
    column_map,       # 컬럼 매핑 dict
    post_url,         # 발행된 티스토리 URL
):
    """
    무엇을 하는 함수인가:
      - post_url 컬럼을 업데이트한다.
    """
    sheet.update_cell(row_idx, column_map["post_url"], post_url)


def update_processed_at(
    sheet,            # gspread worksheet
    row_idx,          # 행 번호
    column_map,       # 컬럼 매핑 dict
    timestamp,        # 처리 시각 문자열
):
    """
    무엇을 하는 함수인가:
      - processed_at 컬럼을 업데이트한다.
    """
    sheet.update_cell(row_idx, column_map["processed_at"], timestamp)


def log_error(
    sheet,
    row_idx,
    column_map,
    error_msg,
    error_type="SYSTEM",   # FAIL / GT / EVAL / SYSTEM
    title=""               # 문제 제목
):
    """
    무엇을 하는 함수인가:
      - 에러를 파일로 저장하고, 시트에 log_id를 기록한다.
    """

    os.makedirs("logs", exist_ok=True)

    # ===== log_id 생성 =====
    now = datetime.now()
    timestamp = now.strftime("%Y-%m-%d_%H%M%S")

    safe_title = re.sub(r'[^a-zA-Z0-9가-힣_]', '', (title or "no_title")[:20])

    log_id = f"{timestamp}_{error_type}_{safe_title}"

    filename = f"logs/{log_id}.txt"

    # ===== 파일 저장 =====
    with open(filename, "w", encoding="utf-8") as f:
        f.write(f"[TIME]\n{now}\n\n")
        f.write(f"[TYPE]\n{error_type}\n\n")
        f.write(f"[TITLE]\n{title}\n\n")
        f.write(f"[ERROR]\n{error_msg}\n")

    # ===== 시트 기록 =====
    sheet.update_cell(row_idx, column_map["log_id"], log_id)


def update_scores(
    sheet,                # gspread worksheet
    row_idx,              # 행 번호
    column_map,           # 컬럼 매핑 dict
    summary_score,        # 문제 요약 정확도 점수
    logic_score,          # 코드 설명 정확도 점수
    structure_score,      # 글 구조 완성도 점수
    readability_score,    # 가독성 점수
    rule_score,           # 규칙 기반 구조 점수
    ground_truth_score,   # 원문 문제 일치도 점수
):
    """
    무엇을 하는 함수인가:
      - 점수 컬럼들을 한 번에 업데이트한다.
    """
    sheet.update_cell(row_idx, column_map["summary_score"], summary_score)
    sheet.update_cell(row_idx, column_map["logic_score"], logic_score)
    sheet.update_cell(row_idx, column_map["structure_score"], structure_score)
    sheet.update_cell(row_idx, column_map["readability_score"], readability_score)
    sheet.update_cell(row_idx, column_map["rule_score"], rule_score)
    sheet.update_cell(row_idx, column_map["ground_truth_score"], ground_truth_score)