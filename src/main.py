"""
무엇을 하는 파일인가:
  - Sheets → Gemini → Docs → Tistory 업로드까지 수행하는 메인 파이프라인

이 파일에서 중요한 개념:
  - 단계별 상태 관리 (NEW → DOCS_DONE → POSTED)
  - 실패를 단계별로 분리하여 안정성 확보
"""

from sheets_client import get_sheet
from gemini_client import generate_content, evaluate_content, rule_check, evaluate_ground_truth, load_retry_feedback
from docs_client import create_and_write_doc, read_doc_content
from tistory_client import post_to_tistory
from status_manager import (
    get_column_map,
    update_status,
    update_docs_id,
    update_doc_url,
    update_post_url,
    update_processed_at,
    log_error,
    update_scores
)


def run_pipeline():
    """
    무엇을 하는 함수인가:
      - NEW 또는 DOCS_DONE 상태 데이터를 단계별로 처리한다.
    """
    from datetime import datetime

    sheet = get_sheet()
    rows = sheet.get_all_records()
    column_map = get_column_map(sheet)

    print(f"총 데이터 개수: {len(rows)}")

    for idx, row in enumerate(rows, start=2):
        status = row.get("status")

        try:
            # =========================
            # 1단계: NEW / RETRY → Docs 생성
            # =========================
            if status in ("NEW", "RETRY"):

                retry_feedback = None

                if status == "RETRY":
                    retry_feedback = load_retry_feedback(row.get("log_id"))

                result = generate_content(
                    row.get("site"),
                    row.get("url"),
                    row.get("description"),
                    row.get("code"),
                    row.get("code_lang"),
                    row.get("other_code"),
                    retry_feedback,
                )

                doc_id = create_and_write_doc(
                    row.get("title"),
                    result
                )

                doc_url = f"https://docs.google.com/document/d/{doc_id}/edit"
                now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                update_docs_id(sheet, idx, column_map, doc_id)
                update_doc_url(sheet, idx, column_map, doc_url)
                update_processed_at(sheet, idx, column_map, now)
                update_status(sheet, idx, column_map, "DOCS_DONE")

                print(f"[{idx}] ✅ DOCS_DONE")
                continue

            # =========================
            # 2단계: DOCS_DONE → 평가 및 업로드
            # =========================
            if status == "DOCS_DONE":

                doc_id = row.get("docs_id")

                if not doc_id:
                    log_error(
                        sheet,
                        idx,
                        column_map,
                        error_msg="docs_id 없음",
                        error_type="DOCS",
                        title=row.get("title")
                    )
                    update_status(sheet, idx, column_map, "ERROR")
                    print(f"[{idx}] ❌ DOCS ERROR")
                    continue

                content = read_doc_content(doc_id)

                try:
                    score = evaluate_content(content)
                except Exception as e:
                    log_error(
                        sheet,
                        idx,
                        column_map,
                        error_msg=str(e),
                        error_type="EVAL",
                        title=row.get("title")
                    )
                    update_status(sheet, idx, column_map, "ERROR")
                    print(f"[{idx}] ❌ EVAL ERROR")
                    continue

                rule_score = rule_check(content)

                summary_score = score.get("summary_score", 0)
                logic_score = score.get("logic_score", 0)
                structure_score = score.get("structure_score", 0)
                readability_score = score.get("readability_score", 0)

                try:
                    gt = evaluate_ground_truth(
                        row.get("description"),
                        content
                    )
                    ground_truth_score = gt.get("ground_truth_score", 0)

                except Exception as e:
                    log_error(
                        sheet,
                        idx,
                        column_map,
                        error_msg=str(e),
                        error_type="GT",
                        title=row.get("title")
                    )
                    update_status(sheet, idx, column_map, "ERROR")
                    print(f"[{idx}] ❌ GT ERROR")
                    continue

                update_scores(
                    sheet,
                    idx,
                    column_map,
                    summary_score,
                    logic_score,
                    structure_score,
                    readability_score,
                    rule_score,
                    ground_truth_score
                )

                fail = (
                    summary_score <= 3 or
                    logic_score <= 3 or
                    structure_score <= 3 or
                    readability_score <= 3 or
                    rule_score < 5 or
                    ground_truth_score <= 4
                )

                if fail:
                    update_status(sheet, idx, column_map, "RETRY")

                    log_error(
                        sheet,
                        idx,
                        column_map,
                        error_msg=f"""
                    summary={summary_score}
                    logic={logic_score}
                    structure={structure_score}
                    readability={readability_score}
                    rule={rule_score}
                    gt={ground_truth_score}

                    reason={gt.get("reason", "")}
                    """,
                        error_type="FAIL",
                        title=row.get("title")
                    )

                    print(f"[{idx}] ❌ FAIL → RETRY")

                else:
                    post_url = post_to_tistory(
                        title=row.get("title"),
                        content=content
                    )

                    update_post_url(sheet, idx, column_map, post_url)
                    update_status(sheet, idx, column_map, "POSTED")

                    print(f"[{idx}] ✅ PASS → POSTED")

        except Exception as e:
            log_error(
                sheet,
                idx,
                column_map,
                error_msg=str(e),
                error_type="SYSTEM",
                title=row.get("title")
            )

            # 모든 상태에서 ERROR로 통일
            update_status(sheet, idx, column_map, "ERROR")

            print(f"[{idx}] ❌ SYSTEM ERROR")


if __name__ == "__main__":
    run_pipeline()