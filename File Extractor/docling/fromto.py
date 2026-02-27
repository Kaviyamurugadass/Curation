from docling.document_converter import DocumentConverter
from docling_core.transforms.serializer.markdown import MarkdownDocSerializer

DOC_SOURCE = "C:\\Users\\Kaviya\\Downloads\\KBI-Financial-Services-Guide1.pdf"

# we set some start-stop cues for defining an excerpt to print
start_cue = "Retail client issues"
stop_cue = "including indemnities, waiver of rights and/or hold harmless clauses"
converter = DocumentConverter()
doc = converter.convert(source=DOC_SOURCE).document

serializer = MarkdownDocSerializer(doc=doc)
ser_result = serializer.serialize()
ser_text = ser_result.text

print(ser_text[ser_text.find(start_cue) : ser_text.find(stop_cue)])