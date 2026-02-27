import requests
 
WIKIJS_API_TOKEN = "your_api_token_here"
WIKIJS_URL = "http://localhost:3000"
 
headers = {
    "Authorization": f"Bearer {WIKIJS_API_TOKEN}"
}
 
# 1. Get page list
res = requests.get(f"{WIKIJS_URL}/api/pages", headers=headers)
pages = res.json()["data"]
 
for page in pages:
    page_id = page["id"]
    title = page["title"]
    # 2. Get page content
    content_res = requests.get(f"{WIKIJS_URL}/api/pages/{page_id}/content", headers=headers)
    content = content_res.json()["content"]
 
    print(f"\n--- {title} ---")
    print(content)