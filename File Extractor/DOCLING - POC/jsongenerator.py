from docling.document_converter import DocumentConverter
import json

# Convert PDF to Docling document
source = r"C:\Users\Kaviya\Downloads\docling_articlehtml-1-2.pdf"
converter = DocumentConverter()
result = converter.convert(source)

json_content = result.document.export_to_dict()

json_contents = json.dumps(json_content, indent=2, ensure_ascii=False)
# Assuming json_output is already defined as a dictionary
with open('output.json', 'w') as f:
    json.dump(json_contents, f, indent=2)
