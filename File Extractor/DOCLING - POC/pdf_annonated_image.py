import logging
import time
from pathlib import Path
import fitz  # PyMuPDF
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import PdfPipelineOptions, RapidOcrOptions
from docling.document_converter import DocumentConverter, PdfFormatOption
from docling_core.types.doc import DoclingDocument, TextItem, PictureItem
import pprint
source =Path(r"C:\Users\Kaviya\Downloads\docling_articlehtml-1-2.pdf")
#"C:\Users\Abina\Downloads\Paper_on_seat_design 3.pdf"
_log = logging.getLogger(__name__)
IMAGE_RESOLUTION_SCALE = 2.0
pipeline_options = PdfPipelineOptions(
        layout_analysis=True,
        images_scale=IMAGE_RESOLUTION_SCALE,
        generate_page_images=True,
        generate_picture_images=True,
        do_ocr=False,
        ocr_options=RapidOcrOptions(),
   
        layout_analysis_params={
        "reading_order_strategy": "column",
        "whitespace_threshold": 20,  # Optional: fine-tune sensitivity
    }
    )
 
converter = DocumentConverter(
    format_options={
        InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options)
        }
    )
result = converter.convert(source)
output_dir=Path(r"C:\Users\Abina\Data Curation\docling")
x=result.document
y=x.body
# print(x.furniture)
# print(y)
# print(type(y))
reordered_refs = list(reversed(x.body.children))
x.body.children = reordered_refs
print(f"changed{x.texts}")
from docling_core.types.doc import GroupItem, RefItem
 
def build_doc_map(doc: DoclingDocument):
    """Creates a dict of all self_refs for easy lookup."""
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
            print(f"{prefix}  - {label} [{ref.cref}]: {text}")
 
# Use it
doc_map = build_doc_map(x)
print_tree(x.body, doc_map)
from docling_core.types.doc import RefItem
 
# Let's reverse the order for example
reordered_refs = list(reversed(x.body.children))
#print(x.body.children)
x.body.children = reordered_refs
#print(reordered_refs)
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import fitz  # PyMuPDF
from docling_core.types.doc.document import RefItem
from PIL import Image
import io
import fitz
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from collections import defaultdict
 
def draw_page_boxes(pdf_path, docling_doc, page_no=0, dpi=150):
    doc = fitz.open(pdf_path)
    page = doc[page_no]
    pix = page.get_pixmap(dpi=dpi)
    width, height = pix.width, pix.height
 
    # Convert pixmap to PIL image
    img_bytes = pix.tobytes("ppm")
    image = Image.open(io.BytesIO(img_bytes))
 
    # Calculate scaling from PDF space (points) to image space (pixels)
    zoom = dpi / 72  # 72 points per inch is default PDF resolution
 
    fig, ax = plt.subplots(figsize=(12, 10))
    ax.imshow(image, extent=[0, width, height, 0])  # Top-left origin
 
    for item in docling_doc.texts:
        if item.prov and item.prov[0].page_no == page_no + 1:
            box = item.prov[0].bbox
 
            # Scale PDF points to pixels
            x = box.l * zoom
            y = (page.rect.height - box.t) * zoom  # Invert Y-axis
            w = (box.r - box.l) * zoom
            h = (box.t - box.b) * zoom
 
            rect = patches.Rectangle(
                (x, y), w, h,
                linewidth=1, edgecolor='red', facecolor='none'
            )
            ax.add_patch(rect)
            ax.text(x, y - 5, item.self_ref.split("/")[-1], fontsize=10, color='black')
 
    ax.set_xlim(0, width)
    ax.set_ylim(height, 0)  # Flip Y
    plt.title(f"Page {page_no + 1}")
    plt.tight_layout()
    plt.show()
 
document = result.document
for i in range(8):
    draw_page_boxes(source,document,page_no=i)
# Extract bbox from provenance (prov.bbox)
text_boxes = []
for idx, text_item in enumerate(document.texts):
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
 
for item in docling_doc.pictures:
    if item.prov and item.prov[0].page_no == page_no + 1:
        box = item.prov[0].bbox

        # Scale PDF points to pixels
        x = box.l * zoom
        y = (page.rect.height - box.t) * zoom  # Invert Y-axis
        w = (box.r - box.l) * zoom
        h = (box.t - box.b) * zoom

        rect = patches.Rectangle(
            (x, y), w, h,
            linewidth=1, edgecolor='red', facecolor='none'
        )
        ax.add_patch(rect)
        ax.text(x, y - 5, item.self_ref.split("/")[-1], fontsize=10, color='black')
# Sort top-to-bottom using y_center
# sorted_boxes = sorted(text_boxes, key=lambda b: b["y_center"], reverse=True)

# # Print sorted results
# print("Sorted text boxes (top to bottom):")
# for box in sorted_boxes:
#     print(f"{box['self_ref']}: page={box['page']} y_center={box['y_center']:.2f}")

# OPTIONAL: Visualize on first page