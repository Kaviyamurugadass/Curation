# postresql
# pip install psycopg2-binary
# import psycopg2

import requests
from markdownify import markdownify

 
WIKIJS_API_TOKEN = "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9.eyJhcGkiOjEsImdycCI6MSwiaWF0IjoxNzQ4OTM2MDU0LCJleHAiOjE3ODA0OTM2NTQsImF1ZCI6InVybjp3aWtpLmpzIiwiaXNzIjoidXJuOndpa2kuanMifQ.TPup7ThJccbmz9XX7bsIVUpK7ZTwOfOsNKUEUoDLMwNlfdR-x1nGfBhyyMxFk3g-28VVpa2i4ifPNkWMAYf2fP5SLrXb_4AXPwiTjCZSSVaZuFUltxevzFwKJQYpv99136I0Yt0w3EhzhXQuZJX--khXMGdngsHKuv192MoB7cIaCh4MbcvYhmzgl0OACZDF-eehEXG5bo4kr5N35fhAzHJuG4ihRmQ2UNHIqvxLGGyYTguw81dTXTnaDwv3MBIvM9UjpELDbymNxRH39qQXMrfQibol5tFDgcWxYOjZH4Z64pSjDghu2Ei2xtRcc3IBIomQ4z8b0rkvVeNBOimCOA"
WIKIJS_URL = "http://localhost:3000"
 
headers = {
    "Authorization": f"Bearer {WIKIJS_API_TOKEN}"
}
 
# 1. Get page list
res = requests.get(f"{WIKIJS_URL}/kbi/kbi-financial-services-guide1", headers=headers)
print(res.status_code,"status code")
print(res.text,"response")
print(res,"headers")

markdown = markdownify(res.text, heading_style="ATX")

print(markdown)
print("Markdown content..................................../n:", )
import pathlib
pathlib.Path("output.md").write_bytes(markdown.encode())

pages = res.json()["data"]
 
for page in pages:
    page_id = page["id"]
    title = page["title"]
    # 2. Get page content
    content_res = requests.get(f"{WIKIJS_URL}/a/pages/{52}/content", headers=headers)
    content = content_res.json()["content"]
 
    print(f"\n--- {title} ---")
    print(content)