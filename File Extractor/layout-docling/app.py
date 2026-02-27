import logging
from pathlib import Path
from collections import defaultdict
import io

import fitz  # PyMuPDF
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from PIL import Image

from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import PdfPipelineOptions
from docling.document_converter import DocumentConverter, PdfFormatOption
from docling_core.types.doc import DoclingDocument, GroupItem, RefItem

# Setup logger
log = logging.getLogger(__name__)

# Constants
IMAGE_RESOLUTION_SCALE = 2.0
SOURCE_PDF = Path(r"C:\Users\Kaviya\Downloads\docling_articlehtml-1-2.pdf")

# Step 1: Setup PDF pipeline options
pipeline_options = PdfPipelineOptions(
    layout_analysis=True,
    images_scale=IMAGE_RESOLUTION_SCALE,
    generate_page_images=True,
    generate_picture_images=True,
    do_ocr=True,
    layout_analysis_params={
        "reading_order_strategy": "column",
        "whitespace_threshold": 20,
    }
)

# Step 2: Convert PDF to DoclingDocument
converter = DocumentConverter(
    format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options)}
)
result = converter.convert(SOURCE_PDF)
document = result.document
print("✅ Document converted.")

# Step 3: Reverse the body’s children
document.body.children = list(reversed(document.body.children))
print("📌 Reversed body children.")

# Step 4: Build doc map for printing tree
def build_doc_map(doc: DoclingDocument):
    all_items = (
        doc.texts +
        doc.pictures +
        doc.tables +
        doc.groups +
        [doc.body, doc.furniture]
    )
    return {item.self_ref: item for item in all_items}

def print_tree(node: GroupItem, doc_map: dict, indent: int = 0):
    prefix = "  " * indent
    print(f"{prefix}- {node.label.value} [{node.self_ref}]")

    for ref in node.children:
        item = doc_map.get(ref.cref)
        if not item:
            continue
        if isinstance(item, GroupItem):
            print_tree(item, doc_map, indent + 1)
        else:
            label = getattr(item, 'label', 'unknown').value
            text = getattr(item, 'text', '')[:60].replace('\n', ' ')
            print(f"{prefix}  - {label}: {text}")

doc_map = build_doc_map(document)
print("printing document structure tree:")
print_tree(document.body, doc_map)

# Step 5: Draw bounding boxes
def draw_page_boxes(pdf_path: Path, docling_doc: DoclingDocument, page_no: int, dpi: int = 150):
    doc = fitz.open(pdf_path)
    page = doc[page_no]
    pix = page.get_pixmap(dpi=dpi)
    width, height = pix.width, pix.height

    image = Image.open(io.BytesIO(pix.tobytes("ppm")))
    zoom = dpi / 72  # Default PDF resolution is 72 dpi

    fig, ax = plt.subplots(figsize=(12, 10))
    ax.imshow(image, extent=[0, width, height, 0])

    for item in docling_doc.texts:
        if item.prov and item.prov[0].page_no == page_no + 1:
            box = item.prov[0].bbox
            x = box.l * zoom
            y = (page.rect.height - box.t) * zoom
            w = (box.r - box.l) * zoom
            h = (box.t - box.b) * zoom

            rect = patches.Rectangle((x, y), w, h, linewidth=1, edgecolor='red', facecolor='none')
            ax.add_patch(rect)
            ax.text(x, y - 5, item.self_ref.split("/")[-1], fontsize=10, color='black')

    ax.set_xlim(0, width)
    ax.set_ylim(height, 0)
    plt.title(f"Page {page_no + 1}")
    plt.tight_layout()
    plt.show()

# Step 6: Visualize text boxes across pages
for page_no in range(min(len(fitz.open(SOURCE_PDF)), 8)):  # Limit to first 8 pages
    draw_page_boxes(SOURCE_PDF, document, page_no=page_no)

# Step 7: Extract bounding box data for sorting
def extract_text_boxes(doc: DoclingDocument):
    text_boxes = []
    for idx, text_item in enumerate(doc.texts):
        for prov in text_item.prov:
            if prov.bbox:
                text_boxes.append({
                    "id": f"text_{idx}",
                    "self_ref": text_item.self_ref,
                    "page": prov.page_no,
                    "text": text_item.text.strip(),
                    "left": prov.bbox.l,
                    "top": prov.bbox.t,
                    "right": prov.bbox.r,
                    "bottom": prov.bbox.b,
                    "y_center": (prov.bbox.t + prov.bbox.b) / 2,
                })
    return text_boxes

# Optional: sort and print
text_boxes = extract_text_boxes(document)
sorted_boxes = sorted(text_boxes, key=lambda b: b["y_center"], reverse=True)
print("\n🧾 Sorted text boxes (top to bottom):")
for box in sorted_boxes:
    print(f"{box['self_ref']} | Page {box['page']} | y_center: {box['y_center']:.2f}")
