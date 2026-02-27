import matplotlib.pyplot as plt
import matplotlib.patches as patches
from PIL import Image
import io
import logging
import json
import fitz  # PyMuPDF
from pathlib import Path
from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import PdfPipelineOptions, RapidOcrOptions
from docling.document_converter import DocumentConverter, PdfFormatOption, FormatOption
from docling_core.types.doc import DoclingDocument
from docling.backend.json.docling_json_backend import DoclingJSONBackend
from docling_core.types.doc import ImageRefMode, PictureItem, TableItem
from docling.pipeline.simple_pipeline import SimplePipeline

class PDFProcessor:
    def __init__(self, source_path, output_dir):
        self.source = Path(source_path)
        self.output_dir = Path(output_dir)
        self._log = logging.getLogger(__name__)
        self.IMAGE_RESOLUTION_SCALE = 2.0
        
        # Initialize pipeline options
        self.pipeline_options = PdfPipelineOptions(
            layout_analysis=True,
            images_scale=self.IMAGE_RESOLUTION_SCALE,
            generate_page_images=True,
            generate_picture_images=True,
            do_ocr=False,
        )
        
        # Initialize converter
        self.converter = DocumentConverter(
            format_options={
                InputFormat.PDF: PdfFormatOption(pipeline_options=self.pipeline_options)
            }
        )
        
        # Load document
        self.document = self.load_docling_output()
        
        # Initialize dictionaries and state
        self.group_dic = {}
        self.pic_tex = {}
        self.table_tex = {}
        self.diction = {}
        self.height_dic = {}
        
        # Process document structure
        self.process_document_structure()
    
    def load_docling_output(self):
        """Load and convert PDF document"""
        result = self.converter.convert(self.source)
        return result.document
    
    def process_document_structure(self):
        """Process document structure and create reference mappings"""
        # Process groups
        for i in self.document.groups:
            self.group_dic[i.self_ref] = [j.cref for j in i.children]
        
        # Process pictures
        for i in self.document.pictures:
            self.pic_tex[i.self_ref] = [j.cref for j in i.captions]
        
        # Process tables
        for i in self.document.tables:
            self.table_tex[i.self_ref] = [j.cref for j in i.captions]
        
        # Create whole dictionary
        i = 0
        body_children = self.document.body.children
        
        for j in body_children:
            refss = j.cref
            
            if "groups" in refss and refss in self.group_dic:
                gl = self.group_dic[refss]
                for l in gl:
                    if l not in self.diction:
                        self.diction[l] = i
                        i += 1
            elif "pictures" in refss and refss in self.pic_tex:
                if refss not in self.diction:
                    self.diction[refss] = i
                    i += 1
                pl = self.pic_tex[refss]
                for l in pl:
                    if l not in self.diction:
                        self.diction[l] = i
                        i += 1
            elif "tables" in refss and refss in self.table_tex:
                if refss not in self.diction:
                    self.diction[refss] = i
                    i += 1
                tl = self.table_tex[refss]
                for l in tl:
                    if l not in self.diction:
                        self.diction[l] = i
                        i += 1
            else:
                if refss not in self.diction:
                    self.diction[refss] = i
                    i += 1
        
        self.state = list(self.diction.keys())
        print("diction:", self.diction)
        print("state:", self.state)
        print("Length of diction:", len(self.diction))
        print("Length of state:", len(self.state))
    
    def get_text_content(self, page_num=None):
        """Extract text content from specified page or all pages"""
        text_content = {}
        processed_refs = set()
        
        for tex in self.document.texts:
            if "pictures" in tex.self_ref or "tables" in tex.self_ref:
                continue  # Skip pictures/tables
            
            # Filter by page if specified
            if page_num and tex.prov[0].page_no != page_num:
                continue
            
            ref = tex.self_ref
            
            # Skip if we've already processed this ref
            if ref in processed_refs:
                continue
            processed_refs.add(ref)
            
            # Compute height if not cached
            if ref not in self.height_dic:
                self.height_dic[ref] = round(abs(tex.prov[0].bbox.t - tex.prov[0].bbox.b), 2)
            
            text_content[ref] = tex.text
        
        return text_content
    
    def draw_page_boxes(self, refs, page_no, dpi=150):
        """Draw PDF page with labeled boxes"""
        doc = fitz.open(self.source)
        page = doc[page_no]
        pix = page.get_pixmap(dpi=dpi)
        width, height = pix.width, pix.height
        
        img_bytes = pix.tobytes("ppm")
        image = Image.open(io.BytesIO(img_bytes))
        
        zoom = dpi / 72
        fig, ax = plt.subplots(figsize=(12, 10))
        ax.imshow(image, extent=[0, width, height, 0])
        
        # Draw text boxes
        for idx, ref in enumerate(refs):
            item = next((t for t in self.document.texts if t.self_ref == ref), None)
            if item:
                for prov in item.prov:
                    if prov.page_no == page_no + 1:
                        box = prov.bbox
                        x = box.l * zoom
                        y = (page.rect.height - box.t) * zoom
                        w = (box.r - box.l) * zoom
                        h = (box.t - box.b) * zoom
                        
                        rect = patches.Rectangle((x, y), w, h, linewidth=1, edgecolor="#000000", facecolor='#A2CFFE', alpha=0.3)
                        ax.add_patch(rect)
                        pos = refs.index(ref)
                        ax.text(x, y - 5, str(pos), fontsize=8, color='red', ha='left', va='bottom')
        
        # Draw picture boxes
        for idx, ref in enumerate(refs):
            item = next((t for t in self.document.pictures if t.self_ref == ref), None)
            if item:
                for prov in item.prov:
                    if prov.page_no == page_no + 1:
                        box = prov.bbox
                        x = box.l * zoom
                        y = (page.rect.height - box.t) * zoom
                        w = (box.r - box.l) * zoom
                        h = (box.t - box.b) * zoom
                        
                        rect = patches.Rectangle((x, y), w, h, linewidth=1, edgecolor="#000000", facecolor='#A2CFFE', alpha=0.3)
                        ax.add_patch(rect)
                        pos = refs.index(ref)
                        ax.text(x, y - 5, str(pos), fontsize=8, color='red', ha='left', va='top')
        
        # Draw table boxes
        for idx, ref in enumerate(refs):
            item = next((t for t in self.document.tables if t.self_ref == ref), None)
            if item:
                for prov in item.prov:
                    if prov.page_no == page_no + 1:
                        box = prov.bbox
                        x = box.l * zoom
                        y = (page.rect.height - box.t) * zoom
                        w = (box.r - box.l) * zoom
                        h = (box.t - box.b) * zoom
                        
                        rect = patches.Rectangle((x, y), w, h, linewidth=1, edgecolor="#000000", facecolor='#A2CFFE', alpha=0.3)
                        ax.add_patch(rect)
                        pos = refs.index(ref)
                        ax.text(x, y - 5, str(pos), fontsize=8, color='red', ha='center', va='center')
        
        ax.set_xlim(0, width)
        ax.set_ylim(height, 0)
        plt.tight_layout()
        return fig
    
    def save_document(self, refs, text_dic):
        """Save document with updated reading order and text content"""
        # Remove group, picture, and table text references
        refs_copy = refs.copy()
        
        group_lis = []
        for i in self.group_dic.values():
            for j in i:
                group_lis.append(j)
        
        for i in group_lis:
            if i in refs_copy:
                refs_copy.remove(i)
        
        pic_text_lis = []
        for i in self.pic_tex.values():
            for j in i:
                pic_text_lis.append(j)
        
        for i in pic_text_lis:
            if i in refs_copy:
                refs_copy.remove(i)
        
        table_text_lis = []
        for i in self.table_tex.values():
            for j in i:
                table_text_lis.append(j)
        
        for i in table_text_lis:
            if i in refs_copy:
                refs_copy.remove(i)
        
        children = [{"$ref": r} for r in refs_copy]
        
        # Convert to JSON
        output_path_json = self.pdf_to_json()
        
        # Update JSON with new order and text
        with open(output_path_json, "r") as f:
            x = json.load(f)
        
        x["body"]["children"] = children
        
        for i in x["texts"]:
            if i["self_ref"] in text_dic:
                i["text"] = text_dic[i["self_ref"]]
        
        with open(output_path_json, "w") as f:
            json.dump(x, f, indent=4)
        
        # Convert back to markdown
        markdown_path = self.json_loader(output_path_json)
        return markdown_path
    
    def pdf_to_json(self):
        """Convert PDF to JSON format"""
        json_dic = self.document.export_to_dict()
        json_out_path = self.output_dir / f"{self.source.stem}.json"
        with open(json_out_path, "w", encoding="utf-8") as f:
            json.dump(json_dic, f, indent=2, ensure_ascii=False)
        return Path(json_out_path)
    
    def json_loader(self, output_path):
        """Load JSON and convert to markdown"""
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
        
        converter.initialize_pipeline(InputFormat.JSON_DOCLING)
        result1 = converter.convert(output_path)
        doc = result1.document
        
        doc_filename = str(f"jso2_{self.source.stem}")
        out_path = self.output_dir / f"{doc_filename}-with-image-dummy-refs.md"
        doc.save_as_markdown(out_path, image_mode=ImageRefMode.EMBEDDED)
        return out_path
    
    def read_markdown_file(self, file_path):
        """Read markdown file content"""
        with open(file_path, "r") as file:
            return file.read()

# Example usage
if __name__ == "__main__":
    # Initialize processor
    source_path = r"C:\Users\Kaviya\Downloads\docling_articlehtml......-1-4-1-3.pdf"
    output_dir = r"C:\Users\Kaviya\Downloads"
    
    processor = PDFProcessor(source_path, output_dir)
    
    # Get text content for a specific page
    page_num = 1
    text_content = processor.get_text_content(page_num)
    
    # Print available references
    print("Available references:")
    for ref in processor.state:
        print(f"- {ref}")
    
    # Example: Visualize page with boxes
    fig = processor.draw_page_boxes(processor.state, page_num - 1)
    plt.show()
    
    # Example: Save document with current order
    # You can modify text_content and processor.state as needed
    # markdown_path = processor.save_document(processor.state, text_content)
    # markdown_content = processor.read_markdown_file(markdown_path)
    # print("Generated markdown content:")
    # print(markdown_content)