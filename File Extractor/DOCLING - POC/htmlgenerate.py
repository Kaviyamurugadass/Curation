from docling.document_converter import DocumentConverter

# Path to your PDF file
source = r"C:\Users\Kaviya\Downloads\docling_articlehtml-1-2.pdf"
# Initialize the converter
converter = DocumentConverter()

# Convert the PDF
result = converter.convert(source)

# Export to HTML
html_content = result.document.export_to_html()
with open("output.html", "w", encoding="utf-8") as f:
    f.write(html_content)
