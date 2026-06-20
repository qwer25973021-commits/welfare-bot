import os
import requests
import xml.etree.ElementTree as ET
from google import genai
from datetime import datetime

# ==========================================
# 1. 환경 변수 셋팅 (GitHub Secrets에서 가져옴)
# ==========================================
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")

# ==========================================
# 2. 보건복지부 RSS 파싱 (방화벽 우회를 위해 User-Agent 설정)
# ==========================================
def fetch_rss():
    url = "https://www.mohw.go.kr/rss/board.es?mid=a10503000000&bid=0027&info"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    print("RSS 피드를 가져옵니다...")
    try:
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        root = ET.fromstring(response.content)
        
        items = []
        for item in root.findall('.//item'):
            title = item.find('title').text if item.find('title') is not None else ""
            desc = item.find('description').text if item.find('description') is not None else ""
            link = item.find('link').text if item.find('link') is not None else ""
            
            if "인사" in title or "동정" in title or "장관" in title:
                continue
                
            if any(keyword in title for keyword in ["지원", "수당", "급여", "바우처", "모집", "신청", "복지", "돌봄"]):
                items.append({
                    "title": title,
                    "description": desc.replace('<br>', '\n').replace('&nbsp;', ' '),
                    "link": link
                })
        return items[:1] # 매일 가장 최신 알짜배기 1개만 처리 (품질 유지)
    except Exception as e:
        print(f"RSS Fetch Error: {e}")
        return []

# ==========================================
# 3. Gemini AI를 활용한 두 가지 버전(네이버/티스토리) 글 작성
# ==========================================
def generate_blog_posts(news_item):
    if not GEMINI_API_KEY:
        print("GEMINI_API_KEY가 없습니다.")
        return None
        
    print(f"AI가 네이버 및 티스토리용 글을 작성합니다: {news_item['title']}")
    
    client = genai.Client(api_key=GEMINI_API_KEY)
    
    prompt = f"""
    당신은 수입이 매우 높은 복지/경제 전문 블로거입니다.
    아래 정부의 보도자료를 바탕으로, 두 가지 버전의 블로그 포스팅 초안을 작성해야 합니다.

    [정부 보도자료 원본]
    제목: {news_item['title']}
    내용 요약: {news_item['description'][:1000]}
    
    [작성 공통 규칙]
    1. 외부 공공기관(복지로, 정부24 등)으로 이동하라는 링크나 문구는 **절대 작성하지 마세요.**
    2. 신청 자격, 서류, 금액 등 필요한 모든 정보를 블로그 글 안에서 완벽하게 제공하여 방문자가 다른 곳으로 갈 필요가 없게 만드세요.
    3. 클릭을 유도하는 매력적인 제목(Clickbait)을 30자 내외로 만드세요.

    [버전 1: 네이버 블로그용 (네이버 애드포스트 수익 창출용)]
    - 목적: 네이버 검색 상단 노출 및 네이버 체류 시간 극대화
    - 형식: 일반 텍스트 형식 (네이버 블로그 에디터에 붙여넣기 좋게)
    - 어조: 친근한 블로거 말투 ('~요', '~습니다')
    - 내용: 전체 정보를 상세히 풀어서 작성하고 이모지를 적절히 사용하세요.
    - 마무리: 글 마지막 부분에 반드시 "👇 함께 보면 좋은 관련 복지 지원금 모음 👇" 이라는 소제목을 달고, 다른 인기글로 이동할 수 있도록 가상의 연관 기사 텍스트 링크 2~3개를 적어주세요.

    [버전 2: 티스토리 블로그용 (구글 애드센스 수익 창출용 본진)]
    - 목적: 구글 SEO 최적화 및 체류시간 극대화
    - 형식: 티스토리 에디터(HTML 모드)에 바로 복붙할 수 있는 순수 HTML 코드 (<body> 안의 내용만 출력)
    - 어조: 전문적이고 신뢰감 있는 톤
    - 내용: 지원 대상, 지원 금액, 신청 방법을 상세히 작성하고 가독성 좋게 <h3>, <strong> 등을 사용하세요.
    - 마무리: 글 중간이나 하단에 반드시 아래 HTML 코드를 삽입하여 방문자가 우리의 복지 계산기 사이트로 이동하도록 유도하세요.
      `<div style="text-align:center; margin:30px 0;"><a href="https://gov24-welfare.web.app/" target="_blank" style="display:inline-block; padding:15px 30px; background:#03c75a; color:white; text-decoration:none; font-weight:bold; border-radius:5px;">👉 내 소득 기준으로 받을 수 있는 정부 지원금 1분 만에 계산해보기</a></div>`

    결과는 반드시 다음과 같이 JSON 형식의 문자열로만 응답하세요.
    {{
        "naver_post": "여기에 네이버 블로그용 텍스트 작성",
        "tistory_html": "여기에 티스토리용 HTML 코드 작성"
    }}
    """
    
    try:
        response = client.models.generate_content(
            model='gemini-1.5-flash',
            contents=prompt
        )
        text = response.text.strip()
        if text.startswith('```json'): text = text[7:]
        if text.startswith('```'): text = text[3:]
        if text.endswith('```'): text = text[:-3]
        text = text.strip()
        
        import json
        result = json.loads(text)
        
        # 이전 코드에 있던 출처(보건복지부) 직접 이동 링크를 제거했습니다 (이탈 방지).
        
        return result
        
    except Exception as e:
        print(f"Gemini API Error: {e}")
        return None

# ==========================================
# 4. 마크다운 파일로 저장 (GitHub Actions가 Issue로 발행할 용도)
# ==========================================
def save_as_markdown(item, posts):
    today_str = datetime.now().strftime("%Y-%m-%d")
    filename = "today_post.md"
    
    content = f"""# 📝 {today_str} 복지 포스팅 소스

**원본 기사:** [{item['title']}]({item['link']})

---

## 🟢 네이버 블로그용 (복사해서 일반 모드에 붙여넣기)
```text
{posts['naver_post']}
```
> **TIP:** 네이버 블로그 발행 시, 맨 마지막의 '연관 기사 링크' 부분에 실제로 본인이 작성했던 다른 글의 링크를 걸어 체류 시간을 늘리세요!

---

## 🟠 티스토리 블로그용 (복사해서 HTML 모드에 붙여넣기)
```html
{posts['tistory_html']}
```
> **TIP:** 티스토리에 위 코드를 HTML 모드로 붙여넣은 뒤, 다시 기본 모드로 돌아와서 사진을 1~2장 추가하고 발행하면 완벽합니다!
"""
    with open(filename, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"{filename} 저장 완료!")

# ==========================================
# 메인 실행 로직
# ==========================================
if __name__ == "__main__":
    print("--- 수익화 블로그 자동 작성 봇 시작 ---")
    news_items = fetch_rss()
    
    if not news_items:
        print("새로운 복지 소식이 없습니다.")
    
    for item in news_items:
        posts = generate_blog_posts(item)
        if posts:
            save_as_markdown(item, posts)
            
    print("--- 작업 완료 ---")
