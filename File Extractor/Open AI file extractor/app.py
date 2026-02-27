from openai import OpenAI

# Replace with your OpenAI API key
OPENAI_API_KEY = "YOUR_OPENAI_API_KEY"

client = OpenAI(api_key=OPENAI_API_KEY)

# Path to your PDF file
file_path = "C:\Users\Kaviya\Downloads\Text Module.pdf"

# 1. Upload the file
with open(file_path, "rb") as file:
    uploaded_file = client.files.create(file=file, purpose="assistants")
    print("File ID:", uploaded_file.id)

# 2. Use the file in a chat completion (for vision models, use the file as base64)
# For PDFs with vision models, you can upload as base64 or use the Assistants API
# Here's how to use it in a chat completion (requires GPT-4o or similar vision model):

# For vision models, you must encode the file as base64 and send as a message
import base64

with open(file_path, "rb") as file:
    file_base64 = base64.b64encode(file.read()).decode("utf-8")

response = client.chat.completions.create(
    model="gpt-4o",
    messages=[
        {
            "role": "user",
            "content": [
                {"type": "text", "text": "Summarize this document."},
                {"type": "file", "file": {"url": f"data:application/pdf;base64,{file_base64}"}}
            ]
        }
    ]
)
print(response.choices[0].message.content)
