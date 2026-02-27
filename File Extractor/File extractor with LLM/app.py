# llmextractor
import os
import base64
from pptx import Presentation
import PyPDF2
from docx import Document
import pandas as pd
import requests
from PIL import Image
import base64
import pathlib


# Ollama local API endpoint (no API key needed)
OLLAMA_API_URL = "http://localhost:11434/api/generate"

def extract_pptx(file_path):
    prs = Presentation(file_path)
    content = []
    for slide in prs.slides:
        slide_content = []
        for shape in slide.shapes:
            if hasattr(shape, "text"):
                slide_content.append(shape.text)
            elif shape.shape_type == 13:  # Image
                image = shape.image
                img_bytes = image.blob
                img_ext = image.ext
                img_b64 = base64.b64encode(img_bytes).decode("utf-8")
                slide_content.append(f"![Image](data:image/{img_ext};base64,{img_b64})")
        content.append("\n".join(slide_content))
        print("pptx content \n\n".join(content))
    return "\n\n".join(content)

def extract_pdf(file_path):
    with open(file_path, "rb") as file:
        reader = PyPDF2.PdfReader(file)
        content = []
        for page in reader.pages:
            text = page.extract_text()
            content.append(text)
        return "\n\n".join(content)

def extract_docx(file_path):
    doc = Document(file_path)
    content = []
    for para in doc.paragraphs:
        content.append(para.text)
    for table in doc.tables:
        table_data = []
        for row in table.rows:
            row_data = [cell.text for cell in row.cells]
            table_data.append("|".join(row_data))
        content.append("\n".join(["| " + row + " |" for row in table_data]))
    return "\n\n".join(content)

def extract_xlsx(file_path):
    df = pd.read_excel(file_path)
    return df.to_markdown(index=False)

def file_to_text(file_path):
    ext = os.path.splitext(file_path)[1].lower()
    if ext == ".pptx":
        return extract_pptx(file_path)
    elif ext == ".pdf":
        return extract_pdf(file_path)
    elif ext == ".docx":
        return extract_docx(file_path)
    elif ext == ".xlsx":
        return extract_xlsx(file_path)
    else:
        raise ValueError("Unsupported file type")

def llm_to_markdown(text):
    prompt = (
    "Convert the following content into well-structured Markdown with clear formatting for text, tables, and images. "
    "Do not repeat or duplicate any content. Ensure each section appears only once and is organized logically. "
    "If there are tables or images, format them appropriately in Markdown. Here is the content:\n\n"
    f"{text}")
    payload = {
        "model": "Meta-Llama-3.1-8B-Instruct",  # Your specified model
        "prompt": prompt,
        "max_tokens": 4096,
        "temperature": 0.0
    }
    headers = {
        "Authorization": "Bearer e39e46a7-8cb9-407d-a236-df86bfb03be3",  # Your API key
        "Content-Type": "application/json"
    }
    SN_API_URL = "https://api.sambanova.ai/v1/completions"
    response = requests.post(SN_API_URL, json=payload, headers=headers)
    response.raise_for_status()
    return response.json()["choices"][0]["text"]

def llm_to_markdown_with_image(image_path):
    with open(image_path, "rb") as image_file:
        encoded_image = base64.b64encode(image_file.read()).decode("utf-8")
    prompt = "Convert this image description to Markdown."
    payload = {
        "model": "Llama-4-Maverick-17B-128E-Instruct",
        "prompt": prompt,
        "images": [encoded_image],  # Check API docs for exact format
        "max_tokens": 4096,
        "temperature": 0.0
    }
    headers = {
        "Authorization": f"Bearer {os.getenv('SAMBA_NOVA_API_KEY')}",
        "Content-Type": "application/json"
    }
    SN_API_URL = "https://api.sambanova.ai/v1/completions"
    response = requests.post(SN_API_URL, json=payload, headers=headers)
    response.raise_for_status()
    return response.json()["choices"][0]["text"]

def process_file(file_path):
    try:
        text_content = file_to_text(file_path)
        markdown_content = llm_to_markdown(text_content)
        return markdown_content
    except Exception as e:
        return f"Error processing file: {str(e)}"

# Example usage
if __name__ == "__main__":
    file_path = "c:\\Users\\Kaviya\\Downloads\\KBI-Financial-Services-Guide1.pdf" 
    # Replace with actual file path
    markdown = process_file(file_path)
    print("Markdown Output:")
    print(markdown)
    pathlib.Path("output.md").write_bytes(markdown.encode())
