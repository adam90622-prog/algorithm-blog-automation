"""
무엇을 하는 파일인가:
  - Playwright를 사용하여 티스토리 글쓰기 페이지에서 카테고리 선택, 제목 입력, 본문 입력, 해시태그 입력,
    공개 설정, 최종 발행까지 순서대로 자동 수행한다.

이 파일에서 중요한 개념:
  - 티스토리 본문 에디터는 iframe 내부에 있으므로 page가 아니라 frame 안에서 찾아야 한다.
  - 발행 패널은 모달(dialog)이 아니라 페이지 하단 영역으로 열리므로, 패널 내부 탐색이 아니라
    페이지 전체에서 공개 옵션과 공개 발행 버튼을 찾아야 한다.
"""

from playwright.sync_api import Page, sync_playwright


def _select_category(
    page: Page,               # 현재 티스토리 글쓰기 페이지 객체
    category_name: str,       # 선택할 카테고리 이름
):
    """
    무엇을 하는 함수인가:
      - 글쓰기 화면에서 카테고리 드롭다운을 열고 원하는 카테고리를 선택한다.

    입력(옵션) 설명:
      - page: 현재 브라우저 페이지 객체
      - category_name: 선택할 카테고리 텍스트

    출력:
      - 없음
    """

    # 왜 필요한가:
    # 카테고리 선택이 안 되면 티스토리 에디터 상태가 완전히 열리지 않거나 발행 전 검증에서 막힐 수 있다.
    page.get_by_role("combobox", name="카테고리 선택").click()
    page.wait_for_selector(f"text={category_name}", timeout=5000)
    page.locator(f"text={category_name}").click()
    print(f"카테고리 선택 완료: {category_name}")


def _fill_title(
    page: Page,         # 현재 티스토리 글쓰기 페이지 객체
    title: str,         # 입력할 글 제목
):
    """
    무엇을 하는 함수인가:
      - 티스토리 제목 입력 칸에 제목을 입력한다.

    입력(옵션) 설명:
      - page: 현재 브라우저 페이지 객체
      - title: 입력할 글 제목

    출력:
      - 없음
    """

    # 왜 필요한가:
    # 제목은 본문보다 먼저 안정적으로 채워야 이후 발행 패널에서도 같은 제목을 기준으로 상태를 확인하기 쉽다.
    page.wait_for_selector('textarea[placeholder="제목을 입력하세요"]', timeout=10000)
    page.locator('textarea[placeholder="제목을 입력하세요"]').fill(title)
    print("제목 입력 완료")


def _set_markdown_mode(
    page: Page,  # 현재 티스토리 페이지
):
    """
    무엇을 하는 함수인가:
      - 티스토리 에디터를 마크다운 모드로 변경한다.
    """

    try:
        # ===== 툴바 렌더링 대기 =====
        page.wait_for_timeout(1500)

        # ===== 1. 기본모드 버튼 클릭 (ID로 직접 지정) =====
        page.locator('#editor-mode-layer-btn').click(force=True)

        # ===== 2. 마크다운 클릭 =====
        page.locator('text=마크다운').last.click(force=True)

        print("마크다운 모드 변경 완료")

    except Exception as e:
        print("마크다운 변경 실패:", e)

    page.wait_for_timeout(2000)


def _fill_body(
    page: Page,
    content: str,
):
    try:
        # ===== 1. 클립보드 복사 =====
        page.evaluate("(text) => navigator.clipboard.writeText(text)", content)

        # ===== 2. 에디터 클릭 =====
        page.click('#markdown-editor-container', force=True)
        page.wait_for_timeout(1000)

        # ===== 3. 붙여넣기 =====
        page.keyboard.press("Control+V")

        print("본문 입력 완료 (붙여넣기)")

    except Exception as e:
        print("본문 입력 실패:", e)

def _fill_hashtags(
    page: Page,                # 현재 티스토리 글쓰기 페이지 객체
    hashtags: list[str],       # 입력할 해시태그 목록
):
    """
    무엇을 하는 함수인가:
      - 해시태그 입력창에 태그를 하나씩 입력하고 Enter로 확정한다.

    입력(옵션) 설명:
      - page: 현재 브라우저 페이지 객체
      - hashtags: 입력할 해시태그 문자열 리스트

    출력:
      - 없음
    """

    # 왜 필요한가:
    # 해시태그는 완료 버튼을 누르기 전에 입력해야 하며, 한 번에 붙여넣는 방식이 아니라 Enter 확정 방식이다.
    tag_input = page.locator('input[type="text"]').last
    tag_input.wait_for(timeout=5000)
    tag_input.click()

    for tag in hashtags:
        tag_input.fill(tag)
        page.keyboard.press("Enter")
        page.wait_for_timeout(200)

    print("해시태그 입력 완료")


def _publish_public(
    page: Page,   # 현재 티스토리 글쓰기 페이지 객체
):
    """
    무엇을 하는 함수인가:
      - 완료 버튼을 눌러 발행 영역을 열고, 공개 상태를 선택한 뒤 공개 발행 버튼을 클릭한다.

    입력(옵션) 설명:
      - page: 현재 브라우저 페이지 객체

    출력:
      - 없음
    """

    # 왜 필요한가:
    # 완료를 누른 직후 바로 공개 발행 버튼이 생기지 않으므로, 먼저 발행 영역이 열린 뒤 공개 옵션을 바꿔야 한다.
    complete_btn = page.locator('button:has-text("완료")')
    complete_btn.wait_for(timeout=5000)
    complete_btn.click()
    print("완료 버튼 클릭")

    # 왜 필요한가:
    # 하단 발행 영역이 열릴 시간을 주지 않으면 공개/비공개 라디오와 최종 발행 버튼을 찾지 못한다.
    page.wait_for_selector('text=비공개', timeout=10000)

    # 왜 필요한가:
    # 현재 기본값이 비공개여서 버튼이 "비공개 저장"으로 보일 수 있으므로 먼저 공개 상태로 바꿔야 한다.
    public_option = page.locator('text=공개').first
    public_option.wait_for(timeout=5000)
    public_option.click()
    print("공개 옵션 선택")

    # 왜 필요한가:
    # 공개 선택 직후 버튼 문구가 비공개 저장에서 공개 발행으로 바뀌는 데 잠깐 시간이 걸린다.
    public_publish_btn = page.locator('button:has-text("공개 발행")')

    public_publish_btn.wait_for(timeout=15000)
    public_publish_btn.click()

    print("공개 발행 버튼 클릭 완료")

    try:
        page.wait_for_url("**/entry/**", timeout=5000)
    except:
        page.wait_for_url("**/manage/posts/**", timeout=5000)

    print("진짜 발행 완료")


def post_to_tistory(
    title: str,                  # 글 제목
    content: str,                # 글 내용
    storage_path: str = "tistory_auth.json",  # 호환성 유지용 인자
):
    """
    무엇을 하는 함수인가:
      - 저장된 브라우저 프로필을 사용해 티스토리 글쓰기 페이지에서 새 글을 작성하고 공개 발행한다.

    출력:
      - 발행 완료된 글 URL
    """

    hashtags = [
        "코드카타",
        "데이터",
        "분석",
        "코딩",
        "쿼리",
        "파이썬",
        "알고리즘",
        "개발",
        "프로그래밍",
        "문제풀이",
    ]

    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            user_data_dir="tistory_profile",
            headless=False,
        )
        page = context.new_page()

        def handle_dialog(dialog):
            try:
                msg = dialog.message
                print("JS 팝업 감지:", msg)

                if "이어서" in msg:
                    dialog.dismiss()
                    print("이어쓰기 → 취소")
                elif "작성 모드를 변경" in msg:
                    dialog.accept()
                    print("마크다운 변경 → 확인")
                else:
                    dialog.dismiss()
            except:
                pass

        page.on("dialog", handle_dialog)

        page.goto("https://mystory48928.tistory.com/manage/newpost")
        page.wait_for_load_state("networkidle")

        _select_category(page, "코드 카타")
        _set_markdown_mode(page)
        page.keyboard.press("Tab")
        page.wait_for_timeout(500)
        _fill_title(page, title)
        _fill_body(page, content)
        _fill_hashtags(page, hashtags)
        _publish_public(page)

        # 왜 필요한가:
        # 발행 완료 후 현재 URL을 반환해야 시트에 post_url을 기록할 수 있다.
        post_url = page.url

        context.close()

        return post_url