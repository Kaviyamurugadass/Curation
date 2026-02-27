import streamlit as st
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
# --- Config & Source PDF ---
# --- Set the sidebar width ---
st.set_page_config(layout="wide")
source = Path(r"C:\Users\Kaviya\Downloads\docling_articlehtml......-1-4-1-2.pdf")
output_dir = Path(r"C:\Users\Kaviya\Downloads")
_log = logging.getLogger(__name__)
IMAGE_RESOLUTION_SCALE = 2.0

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
 
#converter = DocumentConverter()
@st.cache_resource
def load_docling_output():
    result = converter.convert(source)
    return result.document
 
document = load_docling_output()
#/groups/
group_dic = {}
for i in document.groups:
    group_dic[i.self_ref] = [j.cref for j in i.children]
#/pictures/
pic_tex={}
for i in document.pictures:
    pic_tex[i.self_ref]=[j.cref for j in i.captions]
#/tables/
table_tex={}
for i in document.tables:
    table_tex[i.self_ref]=[j.cref for j in i.captions]
#/whole dictionary/
diction = {}
i = 0
body_children = document.body.children
 
for j in body_children:
    refss = j.cref
    print("refss...................:", refss)
    if "groups" in refss and refss in group_dic:
        gl = group_dic[refss]
        for l in gl:
            if l not in diction:
                diction[l] = i
                i += 1
    elif "pictures" in refss and refss in pic_tex:
        if refss not in diction:
            diction[refss] = i
            i += 1
        pl=pic_tex[refss]
        for l in pl:
            if l not in diction:
                diction[l]=i
                i+=1
    elif "tables" in refss and refss in table_tex:
        if refss not in diction:
            diction[refss] = i
            i += 1
        tl=table_tex[refss]
        for l in tl:
            if l not in diction:
                diction[l]=i
                i+=1
    else:
        if refss not in diction:
            diction[refss] = i
            i += 1
  # 👉 INSERT THIS TO SEE WHAT'S INSIDE
print("📦 Diction mapping (cref → index):")
for key, value in diction.items():
    print(f"{key} → {value}")

state = list(diction.keys())
# print("diction:", diction)
# print("state:", state)
# print("Length of diction:", len(diction))
# print("Length of state:", len(state))
col1,col2=st.columns([1,2])
# Initialize session state variables [t.self_ref for t in document.texts]
if "refs" not in st.session_state:
    st.session_state.refs =state
 
if "positions" not in st.session_state:
    st.session_state.positions = list(range(len(st.session_state.refs)))
with col2:
    st.title("Docling PDF Visualizer + Editable Reading Order")
 
    page_num = st.number_input("Select page number (starting from 1):", min_value=1, max_value=20, value=1)# set this as maxium page in pdf
dpi = 150
height_dic={}
# Sidebar inputs for reordering
st.sidebar.header("Reorder Reading Items")
new_position_inputs = []
 
for idx, ref in enumerate(st.session_state.refs):
    # Find the current position of this reference
    current_pos = st.session_state.positions.index(idx)
   
    # Sidebar number input for position
    new_pos = st.sidebar.number_input(
        label=f"Position for {ref}",
        min_value=0,
        max_value=len(st.session_state.refs) - 1,
        value=current_pos,
        key=f"pos_{ref}"
    )
    new_position_inputs.append((ref, new_pos))
   
    # Unique key for the text area
    text_key = f"text_{ref}"
   
for i, (ref, new_pos) in enumerate(new_position_inputs):
    old_index = st.session_state.refs.index(ref)
    if st.session_state.positions[old_index] != new_pos:
        st.session_state.refs.pop(old_index)
        st.session_state.refs.insert(new_pos, ref)
        st.session_state.positions = list(range(len(st.session_state.refs)))
        break
with col1:
    # Use a set to track processed refs
    processed_refs = set()
   
    for tex in document.texts:
        if "pictures" in tex.self_ref or "tables" in tex.self_ref:
            continue  # Skip pictures/tables
       
        # Only process texts on selected page
        if tex.prov[0].page_no == page_num:
            ref = tex.self_ref
           
            # Skip if we've already processed this ref
            if ref in processed_refs:
                continue
            processed_refs.add(ref)  # Mark as processed
           
            text_key = f"text_{ref}"
           
            # Compute height if not cached
            if ref not in height_dic:
                height_dic[ref] = round(abs(tex.prov[0].bbox.t - tex.prov[0].bbox.b), 2)
           
            # Initialize session state
            if text_key not in st.session_state:
                st.session_state[text_key] = tex.text
           
            # Create UNIQUE key with page number AND index
            unique_key = f"textarea_{ref}_{page_num}_{id(tex)}"  # id(tex) makes it unique
           
            # Display text area
            edited_text=st.text_area(
                label=f"Content for {ref}",
                value=st.session_state[text_key],
                height=max(68, int(height_dic[ref] * 2)),
                key=unique_key  # Truly unique key
            )
            st.session_state[text_key] = edited_text                  
 
 
 
# Update reading order in document
#document.body.children = [{'$ref': ref} for ref in st.session_state.refs]
 
# Draw PDF with labeled boxes
def draw_page_boxes(pdf_path, refs, page_no, dpi=150):
    doc = fitz.open(pdf_path)
    page = doc[page_no]
    pix = page.get_pixmap(dpi=dpi)
    width, height = pix.width, pix.height
 
    img_bytes = pix.tobytes("ppm")
    image = Image.open(io.BytesIO(img_bytes))
 
    zoom = dpi / 72
    fig, ax = plt.subplots(figsize=(12, 10))
    ax.imshow(image, extent=[0, width, height, 0])
 
    for idx, ref in enumerate(refs):
        item = next((t for t in document.texts if t.self_ref == ref), None)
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
                    pos = st.session_state.refs.index(ref)
                    ax.text(x, y - 5, str(pos), fontsize=8, color='red',ha='left', va='bottom')
                    #ax.text(x, y - 5, str(diction[ref]), fontsize=8, color='blue')
    for idx, ref in enumerate(refs):
        item = next((t for t in document.pictures if t.self_ref == ref), None)
        if item:
            for prov in item.prov:
                if prov.page_no == page_no + 1:
                    box = prov.bbox
                    x = box.l * zoom
                    y = (page.rect.height - box.t) * zoom
                    w = (box.r - box.l) * zoom
                    h = (box.t - box.b) * zoom
 
                    rect = patches.Rectangle((x, y), w, h, linewidth=1,edgecolor="#000000", facecolor='#A2CFFE', alpha=0.3)
                    ax.add_patch(rect)
                    pos = st.session_state.refs.index(ref)
                    ax.text(x, y - 5, str(pos), fontsize=8, color='red',ha='left', va='top')
                    #ax.text(x, y - 5, str(diction[ref]), fontsize=8, color='blue')
    for idx, ref in enumerate(refs):
        item = next((t for t in document.tables if t.self_ref == ref), None)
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
                    pos = st.session_state.refs.index(ref)
                    ax.text(x, y - 5, str(pos), fontsize=8, color='red', ha='center', va='center')
                    #ax.text(x, y - 5, str(diction[ref]), fontsize=8, color='blue')
 
    ax.set_xlim(0, width)
    ax.set_ylim(height, 0)
    plt.tight_layout()
    return fig
with col2:
    fig=draw_page_boxes(source, st.session_state.refs, page_num - 1, dpi)
    st.pyplot(fig)
 
# Display current order
# st.subheader("Updated Reading Order:")
# for idx, ref in enumerate(st.session_state.refs):
#     st.write(f"{idx+1}. {ref}")
refs=[]
text_dic={}
if st.button("save"):
    #st.write("## Edited Content")
    text_dic = {ref: st.session_state.get(f"text_{ref}", "") for ref in st.session_state.refs}
    #st.write(text_dic)
 
    print(text_dic)
    for idx, ref in enumerate(st.session_state.refs):
        refs.append(ref)
        st.write(ref)
    print(refs)
    group_lis=[]
    for i in group_dic.values():
        for j in i:
            group_lis.append(j)
 
    for i in group_lis:
        refs.remove(i)
    pic_text_lis=[]
    for i in pic_tex.values():
        for j in i:
            pic_text_lis.append(j)
 
    for i in pic_text_lis:
        refs.remove(i)
 
    table_text_lis=[]
 
    for i in table_tex.values():
        for j in i:
            table_text_lis.append(j)
 
    for i in table_text_lis:
        refs.remove(i)
    children = [{ "$ref": r } for r in refs]
    # json_ converter
    def pdf_to_json(pdf_path: str, document):
        json_dic=document.export_to_dict()
        json_out_path = output_dir / f"{source.stem}.json"
        with open(json_out_path, "w", encoding="utf-8") as f:
            json.dump(json_dic, f, indent=2, ensure_ascii=False)
        return Path(json_out_path)
    output_path_json=pdf_to_json(source,document)
 
    with open (output_path_json,"r") as f:
        x=json.load(f)
    x["body"]["children"] = children
    dic=text_dic
    for i in x["texts"]:
        if i["self_ref"] in dic:
            i["text"]=dic[i["self_ref"]]
    with open(output_path_json,"w") as f:
        json.dump(x,f,indent=4)
 
    def json_loader(output_path):
        IMAGE_RESOLUTION_SCALE = 2.0
        json_format_option = FormatOption(
            pipeline_cls=SimplePipeline,
            backend=DoclingJSONBackend
        )
        #JSON_Docling converter
        converter = DocumentConverter(
            allowed_formats=[InputFormat.JSON_DOCLING],
            format_options={
                InputFormat.JSON_DOCLING: json_format_option
            }
        )
        output_dir=Path(r"C:\Users\Kaviya\Downloads")
        converter.initialize_pipeline(InputFormat.JSON_DOCLING)
        result1 = converter.convert(output_path)
        doc=result1.document
        #markdown_text = doc.export_to_markdown(page_break_placeholder="--page break--")
        doc_filename=str(f"jso2_{source.stem}")
        out_path=output_dir / f"{doc_filename}-with-image-dummy-refs.md"
        doc.save_as_markdown(out_path, image_mode=ImageRefMode.EMBEDDED)
        return out_path
        #return doc.save_as_markdown(output_dir / f"{doc_filename}-with-image-dummy-refs.md", image_mode=ImageRefMode.EMBEDDED)
    x=json_loader(output_path_json)
    def read_markdown_file(file_path):
        with open(file_path, "r") as file:
            return file.read()
 
    markdown_content = read_markdown_file(x)
    st.markdown(markdown_content)
                   
               
 