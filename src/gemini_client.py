"""
무엇을 하는 파일인가:
  - Gemini 최신 API를 사용해서 문제 요약, 풀이 설명, 번역을 생성한다.

이 파일에서 중요한 개념:
  - google-genai 최신 SDK 사용
  - 모델 fallback 구조 (여러 모델 순차 시도)
"""

import os
from dotenv import load_dotenv
from google import genai

def load_prompt():
    with open("src/prompts/current.txt", "r", encoding="utf-8") as f:
        return f.read()

def load_retry_feedback(
    log_id: str | None,      # Google Sheet의 log_id 값
) -> str:
    """
    무엇을 하는 함수인가:
      - RETRY 상태의 행이 이전 실패 로그를 참고할 수 있도록 logs 폴더에서 로그 내용을 읽는다.

    출력:
      - 실패 로그 내용 문자열
    """

    if not log_id:
        return "이전 실패 로그 없음"

    log_path = f"logs/{log_id}.txt"

    if not os.path.exists(log_path):
        return "이전 실패 로그 파일을 찾을 수 없음"

    with open(log_path, "r", encoding="utf-8") as f:
        return f.read()

def init_gemini():
    """
    무엇을 하는 함수인가:
      - .env 파일에서 API 키를 불러와 Gemini client를 초기화한다.

    출력:
      - Gemini client 객체
    """

    load_dotenv()

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise ValueError("GEMINI_API_KEY가 설정되지 않았습니다.")

    client = genai.Client(api_key=api_key)

    return client

def generate_content(
    site: str,                    # 문제 출처 사이트
    url: str,                     # 문제 링크
    problem_description: str,     # 원본 문제 설명
    code: str,                    # 사용자 풀이 코드
    code_lang: str,               # 코드 언어
    other_code: str | None,       # 참고 풀이 코드
    retry_feedback: str | None,   # 이전 FAIL 로그 내용
):
    
    """
    무엇을 하는 함수인가:
      - 여러 Gemini 모델을 순차적으로 시도하여 콘텐츠를 생성한다.

    입력(옵션) 설명:
      - problem_description: 문제 원문
      - code: 풀이 코드

    출력:
      - 생성된 블로그 콘텐츠
    """
    other_code_text = other_code if other_code else "없음"
    client = init_gemini()

    base_prompt = load_prompt()

    prompt = base_prompt.format(
        site=site,
        url=url,
        problem_description=problem_description,
        code=code,
        code_lang=code_lang,
        other_code_text=other_code_text,
        retry_feedback=retry_feedback or "이전 실패 로그 없음"
    )

    models = [
        "gemini-2.5-flash",
        "gemini-2.5-flash-lite",
        "gemini-3.1-flash",
        "gemini-3.1-flash-lite",
    ]

    last_error = None

    for model_name in models:
        try:
            print(f"[시도 중] 모델: {model_name}")

            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
            )

            print(f"[성공] 모델: {model_name}")

            return response.text

        except Exception as e:
            print(f"[실패] 모델: {model_name} → {e}")
            last_error = e

    raise RuntimeError(f"모든 모델 실패: {last_error}")

def evaluate_content(content: str):
    """
    무엇을 하는 함수인가:
      - 생성된 콘텐츠를 평가하여 점수를 반환한다.
    """

    client = init_gemini()

    prompt = f"""
    아래 블로그 글을 평가해라.

    ❗ 반드시 JSON으로만 출력해라
    ❗ 점수는 반드시 정수로만 작성해라 (소수 금지)

    [평가 기준]

    summary_score:
    5: 문제 핵심 + 조건 + 출력 정확
    3: 일부 누락
    1: 틀림

    logic_score:
    5: "다른 풀이" 코드가 문제 요구사항을 정확히 만족하고 설명도 정확함
    3: 일부 부족하거나 설명이 불완전함
    1: 코드가 문제 요구사항을 만족하지 못함

    ❗ 매우 중요:
    사용자 풀이 코드는 평가 대상에서 제외한다.
    반드시 "다른 풀이" 섹션의 코드 기준으로만 평가해라.

    structure_score:
    5: 모든 섹션 존재
    3: 일부 누락
    1: 구조 깨짐

    readability_score:
    5: 간결하고 이해 쉬움
    3: 다소 복잡
    1: 읽기 어려움

    출력:
    {{
      "summary_score": 0,
      "logic_score": 0,
      "structure_score": 0,
      "readability_score": 0,
      "feedback": ""
    }}

    [글]
    {content}
    """

    models = [
        "gemini-2.5-flash",
        "gemini-2.5-flash-lite",
        "gemini-3.1-flash",
        "gemini-3.1-flash-lite",
    ]

    import json
    import re

    last_error = None

    for model_name in models:
        try:
            print(f"[평가 시도] 모델: {model_name}")

            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
            )

            raw = response.text.strip()

            # JSON 보호 처리
            raw = re.sub(r"^```(?:json)?", "", raw)
            raw = re.sub(r"```$", "", raw)
            raw = raw.strip()

            try:
                score = json.loads(raw)
            except Exception as e:
                print("JSON 파싱 실패:", raw)
                raise e

            # 누락 대비 기본값 보정
            score.setdefault("summary_score", 0)
            score.setdefault("logic_score", 0)
            score.setdefault("structure_score", 0)
            score.setdefault("readability_score", 0)

            print(f"[평가 성공] 모델: {model_name}")

            return score

        except Exception as e:
            print(f"[평가 실패] {model_name} → {e}")
            last_error = e

    raise RuntimeError(f"평가 모델 전부 실패: {last_error}")

def rule_check(content: str):
    score = 0

    if "# 문제 요약" in content:
        score += 1
    if "# 풀이 조건" in content:
        score += 1
    if "# 사용자 풀이" in content:
        score += 1
    if "English Summary" in content:
        score += 1
    if "中文摘要" in content:
        score += 1

    return score  # 최대 5

def evaluate_ground_truth(
    sheet_description: str,
    docs_content: str,
):
    """
    무엇을 하는 함수인가:
      - 원본 문제와 생성된 글이 같은 문제인지 평가한다.
    """

    client = init_gemini()

    prompt = f"""
    아래 두 내용을 비교하여 문제 일치도를 평가해라.

    ❗ 반드시 JSON으로만 출력해라

    [원본 문제]
    {sheet_description}

    [생성된 글]
    {docs_content}

    평가 기준:

    ground_truth_score:
    5: 의미적으로 완전히 동일한 문제
   (요약/표현 방식이 달라도 문제의 요구사항, 조건, 해결 목표가 완전히 같음)

    4: 의미적으로 거의 동일하지만 일부 정보 누락 또는 경미한 차이 존재

    3: 일부 핵심 요소가 다름

    2: 대부분 다름

    1: 완전히 다른 문제

    ❗ 매우 중요:
    문제 설명이 요약되거나 표현이 달라졌더라도
    문제의 요구사항과 해결 목표가 동일하면 5점을 부여해라.

    출력:
    {{
      "ground_truth_score": 0,
      "reason": ""
    }}
    """

    models = [
        "gemini-2.5-flash",
        "gemini-2.5-flash-lite",
        "gemini-3.1-flash",
        "gemini-3.1-flash-lite",
    ]

    import json, re

    last_error = None

    for model_name in models:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
            )

            raw = response.text.strip()

            raw = re.sub(r"^```(?:json)?", "", raw)
            raw = re.sub(r"```$", "", raw).strip()

            data = json.loads(raw)

            data.setdefault("ground_truth_score", 0)

            return data

        except Exception as e:
            last_error = e

    raise RuntimeError(f"GT 평가 실패: {last_error}")