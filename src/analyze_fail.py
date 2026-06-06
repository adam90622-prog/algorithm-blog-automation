"""
무엇을 하는 파일인가:
  - Google Sheet 데이터를 기반으로 FAIL 패턴을 분석한다.

핵심:
  - 어떤 점수에서 가장 많이 실패하는지 확인
  - 프롬프트 개선 방향 도출
"""

from sheets_client import get_sheet
import pandas as pd


def analyze_fail():
    sheet = get_sheet()
    rows = sheet.get_all_records()

    df = pd.DataFrame(rows)

    # =========================
    # FAIL 데이터만 필터
    # =========================
    df_fail = df[df["status"].isin(["RETRY", "ERROR"])]

    print(f"\n총 FAIL 개수: {len(df_fail)}")

    if len(df_fail) == 0:
        print("FAIL 없음")
        return

    # =========================
    # 점수별 평균
    # =========================
    print("\n[평균 점수]")
    print(df_fail[
        [
            "summary_score",
            "logic_score",
            "structure_score",
            "readability_score",
            "rule_score",
            "ground_truth_score"
        ]
    ].mean())

    # =========================
    # 과락 카운트
    # =========================
    print("\n[과락 빈도]")

    print("summary:", (df_fail["summary_score"] <= 3).sum())
    print("logic:", (df_fail["logic_score"] <= 3).sum())
    print("structure:", (df_fail["structure_score"] <= 3).sum())
    print("readability:", (df_fail["readability_score"] <= 3).sum())
    print("rule:", (df_fail["rule_score"] < 5).sum())
    print("ground_truth:", (df_fail["ground_truth_score"] <= 4).sum())

    # =========================
    # 주요 원인 판단
    # =========================
    print("\n[주요 원인 추정]")

    df_fail = df_fail.copy()

    df_fail["main_issue"] = df_fail.apply(lambda row:
        "GT" if row["ground_truth_score"] <= 4 else
        "STRUCTURE" if row["structure_score"] <= 3 else
        "LOGIC" if row["logic_score"] <= 3 else
        "SUMMARY" if row["summary_score"] <= 3 else
        "READABILITY" if row["readability_score"] <= 3 else
        "RULE" if row["rule_score"] < 5 else
        "OTHER",
        axis=1
    )

    print(df_fail["main_issue"].value_counts())
    print("\n[log_id 샘플]")
    print(df_fail["log_id"].head(5))


if __name__ == "__main__":
    analyze_fail()