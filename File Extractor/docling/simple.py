from docling.document_converter import DocumentConverter

converter = DocumentConverter()
result = converter.convert("C:\\Users\\Kaviya\\Downloads\\KBI-Financial-Services-Guide1.pdf")
print("TYPE",type(result))
print("DIR" ,dir(result))  # See what attributes are available