import os
import pathlib
import json
import requests
import webbrowser
import re
from config import Settings
from pathlib import Path
from docling.document_converter import DocumentConverter, PdfFormatOption
from docling.datamodel.pipeline_options import PdfPipelineOptions
from docling.datamodel.base_models import InputFormat
from docling_core.types.doc import ImageRefMode, PictureItem, TableItem
from docling_core.transforms.serializer.markdown import MarkdownDocSerializer




pipeline_options = PdfPipelineOptions()
pipeline_options.generate_picture_images = True  # enables image extraction
pipeline_options.images_scale = 2  # optional: scales images for higher resolution
pipeline_options.do_picture_classification = True  # enables image classification
pipeline_options.do_picture_description = True  # enables image captioning/description
pipeline_options.generate_page_images = True
pipeline_options.generate_picture_images = True
pipeline_options.do_table_structure= False # enables table structure extraction



# ===== 1. Convert PDF to Markdown using Docling =====
source = r"C:\Users\Kaviya\Downloads\docling_article2.pdf"

converter = DocumentConverter(
    format_options={
        InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options)
    }
)

result = converter.convert(source)
print(" RESULT :", result)


# markdown_content = result.document.export_to_markdown(image_mode=ImageRefMode.EMBEDDED)
markdown_content = result.document.export_to_markdown()


# Replace all <img ...> with centered version
centered_content = re.sub(
    r'<img src="data:image/[^"]+"[^>]*>',
    r'<p align="center">\g<0></p>',
    markdown_content
)
output_path = pathlib.Path("output.md")
output_path.write_bytes(centered_content.encode())

# ===== 2. Prepare Data for Wiki.js Upload =====
wiki_js_url = Settings.WIKI_JS_URL.rstrip('/')
wiki_js_api_token = Settings.WIKI_JS_API_TOKEN
wiki_js_default_path = Settings.WIKI_JS_DEFAULT_PATH.lstrip('/')

file_name = os.path.splitext(os.path.basename(source))[0]
page_title = file_name
page_path = f"{wiki_js_default_path}/{file_name.replace(' ', '-').lower()}"

headers = {
    "Authorization": f"Bearer {wiki_js_api_token}",
    "Content-Type": "application/json",
}

query = """
mutation(
    $title: String!,
    $content: String!,
    $path: String!,
    $description: String!,
    $editor: String!,
    $locale: String!,
    $isPublished: Boolean!,
    $isPrivate: Boolean!,
    $tags: [String]!
) {
    pages {
        create(
            title: $title,
            content: $content,
            path: $path,
            description: $description,
            editor: $editor,
            locale: $locale,
            isPublished: $isPublished,
            isPrivate: $isPrivate,
            tags: $tags
        ) {
            responseResult {
                succeeded
                slug
                message
            }
            page {
                id
                path
            }
        }
    }
}
"""

variables = {
    "title": page_title,
    "content": centered_content,
    "path": page_path,
    "description": f"Auto-generated content from {file_name}",
    "editor": "markdown",
    "locale": "en",
    "isPublished": True,
    "isPrivate": False,
    "tags": ["auto-generated", "docling"]
}

wiki_js_api_endpoint = f"{wiki_js_url}/graphql"

# ===== 3. Upload to Wiki.js via API =====
def main():
    try:
        response = requests.post(
            wiki_js_api_endpoint,
            json={"query": query, "variables": variables},
            headers=headers
        )
        response.raise_for_status()
        result_json = response.json()

        if "errors" in result_json:
            print("Error uploading to Wiki.js:", json.dumps(result_json["errors"], indent=2))
        else:
            page_data = result_json.get('data', {}).get('pages', {}).get('create', {})
            if page_data.get('responseResult', {}).get('succeeded'):
                page_path = page_data.get('page', {}).get('path', '')
                full_url = f"{wiki_js_url}/{page_path.lstrip('/')}"
                print(f"\n✅ Successfully created Wiki.js page!")
                print(f"🌐 Opening page in browser: {full_url}")
                webbrowser.open(full_url)
            else:
                print("❌ Failed to create page:", json.dumps(page_data.get('responseResult', {}), indent=2))
    except requests.exceptions.RequestException as e:
        print(f"🚫 Error connecting to Wiki.js: {e}")

if __name__ == "__main__":
    main()
