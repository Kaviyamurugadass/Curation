import logging
import time
import json
from pathlib import Path
from docling_core.types.doc import ImageRefMode, PictureItem, TableItem
from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import (
    PdfPipelineOptions,
    RapidOcrOptions,
    smolvlm_picture_description
)
from docling.document_converter import DocumentConverter, PdfFormatOption
 
_log = logging.getLogger(__name__)
IMAGE_RESOLUTION_SCALE = 2.0
 
 
def pdf_to_json(pdf_path: str, ocr: bool = False) -> dict:
    pipeline_options = PdfPipelineOptions(
        layout_analysis=True,
        images_scale=IMAGE_RESOLUTION_SCALE,
        generate_page_images=True,
        generate_picture_images=True,
        do_ocr=False,
        #ocr_options=RapidOcrOptions()
    )
 
    converter = DocumentConverter(
        format_options={
            InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options)
        }
    )
 
    # Run conversion
    result = converter.convert(pdf_path)
 
    # Convert to JSON-ready dict
    return result.document.export_to_dict()
 
 
def main():
    logging.basicConfig(level=logging.INFO)
 
    input_doc_path = Path(r"C:\Users\Kaviya\Downloads\docling_articlehtml-1-2.pdf")
    output_dir = Path(r"C:\Users\Kaviya\Kaviya works")
    output_dir.mkdir(parents=True, exist_ok=True)
 
    start_time = time.time()
 
    data = pdf_to_json(str(input_doc_path), ocr=True)
 
    duration = time.time() - start_time
    _log.info(f"PDF → JSON complete: {len(data.get('pages', []))} pages in {duration:.2f} seconds")
 
    json_out_path = output_dir / "output5.json"
    with open(json_out_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    print(f"JSON saved to {json_out_path}")
 
 
if __name__ == "__main__":
    main()
 