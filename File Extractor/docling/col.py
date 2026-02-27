from docling.document_converter import DocumentConverter
from docling.datamodel.pipeline_options import PdfPipelineOptions
import pprint


class FixedDoclingCoordinateController:
    def __init__(self, pdf_path):
        self.pdf_path = pdf_path
        self.doc = None
        self.result = None
        self.text_boxes = []
        self.image_boxes = []

    def convert_document(self):
        converter = DocumentConverter()
        self.result = converter.convert(self.pdf_path)
        self.doc = self.result.document

    def get_text_items_with_coordinates(self):
        return self.doc.body.children

    def detect_columns_simple(self):
        items = self.get_text_items_with_coordinates()
        mid = len(items) // 2
        return items[:mid], items[mid:]

    def export_markdown(self):
        return self.doc.export_to_markdown()

    def extract_image_metadata(self):
        for index, pic in enumerate(self.result.document.pictures):
            image_id = f"img_{index}"
            caption = getattr(pic, "caption_text", None) or \
                      getattr(pic, "captions", None) or \
                      getattr(pic, "caption", None) or \
                      "No caption"
            annotation = getattr(pic, "annotations", None) or \
                         getattr(pic, "label", None) or \
                         getattr(pic, "references", None) or \
                         "No annotation"

            for prov in pic.prov:
                if not hasattr(prov, "page_no") or not hasattr(prov, "bbox"):
                    continue
                bbox = prov.bbox
                self.image_boxes.append({
                    "Image_id": image_id,
                    "page": prov.page_no,
                    "Left": bbox.l,
                    "Top": bbox.t,
                    "Right": bbox.r,
                    "Bottom": bbox.b,
                    "Caption": caption,
                    "Annotation": annotation
                })

        return self.image_boxes

    def extract_text_metadata(self):
        text_metadata = []
        for idx, item in enumerate(self.doc.body.children):
            if not hasattr(item, "text") or not hasattr(item, "prov"):
                continue
            for prov in item.prov:
                if not hasattr(prov, "bbox") or not hasattr(prov, "page_no"):
                    continue
                bbox = prov.bbox
                text_metadata.append({
                    "id": f"text_{idx}",
                    "page": prov.page_no,
                    "left": bbox.l,
                    "top": bbox.t,
                    "right": bbox.r,
                    "bottom": bbox.b,
                    "text": item.text.strip() if hasattr(item, "text") else ""
                })
        return text_metadata


def main():
    pdf_path = r"C:\Users\Kaviya\Downloads\KBI-Financial-Services-Guide1.pdf"
    output_md_path = "coloutput.md"

    controller = FixedDoclingCoordinateController(pdf_path)
    controller.convert_document()

    # Reorder text in column-wise pattern
    col1, col2 = controller.detect_columns_simple()
    custom_order = []
    for a, b in zip(col1, col2):
        custom_order.extend([a, b])
    custom_order.extend(col1[len(col2):] if len(col1) > len(col2) else col2[len(col1):])
    controller.doc.body.children = custom_order

    # Export to Markdown
    markdown_content = controller.export_markdown()
    with open(output_md_path, "w", encoding="utf-8") as f:
        f.write(markdown_content)
    print(f"✅ Markdown content written to: {output_md_path}")

    # Extract metadata
    image_metadata = controller.extract_image_metadata()
    text_metadata = controller.extract_text_metadata()

    print("\n🖼️ Image Metadata:")
    pprint.pprint(image_metadata, sort_dicts=True, width=120)

    print("\n📝 Text Metadata:")
    pprint.pprint(text_metadata, sort_dicts=True, width=120)


if __name__ == "__main__":
    main()
