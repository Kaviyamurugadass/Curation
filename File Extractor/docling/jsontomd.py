from docling.document_converter import DocumentConverter, PdfFormatOption
import logging
from pathlib import Path
from docling.pipeline.simple_pipeline import SimplePipeline
_log = logging.getLogger(__name__)
from docling.document_converter import DocumentConverter, FormatOption
from docling.backend.json.docling_json_backend import DoclingJSONBackend
from docling.pipeline.simple_pipeline import SimplePipeline
from docling.datamodel.base_models import (
    ConversionStatus,
    DoclingComponentType,
    DocumentStream,
    ErrorItem,
    InputFormat,)
IMAGE_RESOLUTION_SCALE = 2.0
json_format_option = FormatOption(
    pipeline_cls=SimplePipeline,
    backend=DoclingJSONBackend
)
 
 
converter = DocumentConverter(
    allowed_formats=[InputFormat.JSON_DOCLING],
    format_options={
        InputFormat.JSON_DOCLING: json_format_option
    }
)
output_dir=Path(r"Users\Kaviya\Kaviya works\Curation\File Extractor\docling\output.md")
converter.initialize_pipeline(InputFormat.JSON_DOCLING)
result = converter.convert(r"C:\Users\Kaviya\Kaviya works\Curation\File Extractor\docling\output.json\docling_articlehtml-1-2.json")
x=result.document
markdown_text = x.export_to_markdown(page_break_placeholder="--page break--")
pages = markdown_text.split("--page break--")
for i, page in enumerate(pages, start=1):
    print(f"\n--- Page {i} ---\n{page.strip()}")
doc_filename=str("json")
x.save_as_markdown(output_dir / f"{doc_filename}-with-image-refs.md", image_mode=ImageRefMode.REFERENCED) # Access parsed document content

# x.save_as_markdown(output_dir / f"{doc_filename}-with-image-refs.md", image_mode=ImageRefMode.REFERENCED) # Access parsed document content