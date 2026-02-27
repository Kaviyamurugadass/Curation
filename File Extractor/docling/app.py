# docling
import pathlib
from docling.document_converter import DocumentConverter


source = r"C:\Users\Kaviya\Downloads\docling_articlehtml-1-2.pdf"
# converter = DocumentConverter()
# result = converter.convert(source)
doc = DoclingDocument.from_file(source)
doc_json = doc.to_json()
print(doc_json)
# docling convert input.pdf --output output.json
# print(result.document)
# print(result.document.export_to_markdown())  # output: "## Docling Technical Report[...]"
# pathlib.Path("output.md").write_bytes(result.document.export_to_markdown().encode())

# docling "C:\Users\Kaviya\Downloads\docling_articlehtml.pdf" --to json --output output.json
# docling "C:\Users\Kaviya\Downloads\docling_articlehtml-1-2.pdf" --to md --output output.md
