# pip install layoutparser torchvision pymupdf
import layoutparser as lp
model = lp.models.Detectron2LayoutModel('lp://PubLayNet/mask_rcnn_X_101_32x8d_FPN_3x/config')
import fitz  # PyMuPDF
import re
from collections import Counter
import os

def extract_pdf_structure(pdf_path):
    """Extracts structural elements from a PDF using LayoutParser and PyMuPDF."""
    pdf_doc = fitz.open(pdf_path)
    structure = {
        'headings': [],
        'paragraphs': [],
        'tables': [],
        'images': [],
        'element_counts': Counter()
    }

    # Load a pre-trained model for layout detection
    model = lp.models.Detectron2LayoutModel(
        'lp://PubLayNet/faster_rcnn_R_50_FPN_3x/config',
        extra_config=["MODEL.ROI_HEADS.SCORE_THRESH_TEST", 0.5],
        label_map={0: "Text", 1: "Title", 2: "List", 3: "Table", 4: "Figure"}
    )

    for page_num, page in enumerate(pdf_doc):
        image = page.get_pixmap(dpi=150).pil_tobytes(format="PNG")
        layout = model.detect(image)

        for block in layout:
            label = block.type
            bbox = block.block
            if label == "Title":
                structure['headings'].append({'page': page_num+1, 'bbox': bbox})
                structure['element_counts']['heading'] += 1
            elif label == "Text":
                structure['paragraphs'].append({'page': page_num+1, 'bbox': bbox})
                structure['element_counts']['paragraph'] += 1
            elif label == "Table":
                structure['tables'].append({'page': page_num+1, 'bbox': bbox})
                structure['element_counts']['table'] += 1
            elif label == "Figure":
                structure['images'].append({'page': page_num+1, 'bbox': bbox})
                structure['element_counts']['image'] += 1

    return structure

def extract_markdown_structure(md_path):
    """Extracts structural elements from a markdown or text file."""
    with open(md_path, 'r', encoding='utf-8') as f:
        text = f.read()

    structure = {
        'headings': [],
        'paragraphs': [],
        'tables': [],
        'images': [],
        'element_counts': Counter()
    }

    lines = text.split('\n')
    for idx, line in enumerate(lines):
        line = line.strip()
        if not line:
            continue
        # Headings
        heading_match = re.match(r'^(#{1,6})\s+(.+)', line)
        if heading_match:
            structure['headings'].append({'level': len(heading_match.group(1)), 'text': heading_match.group(2), 'line': idx+1})
            structure['element_counts']['heading'] += 1
            continue
        # Tables
        if '|' in line and line.count('|') >= 2:
            structure['tables'].append({'text': line, 'line': idx+1})
            structure['element_counts']['table'] += 1
            continue
        # Images
        if re.match(r'!\[.*\]\(.*\)', line):
            structure['images'].append({'text': line, 'line': idx+1})
            structure['element_counts']['image'] += 1
            continue
        # Paragraphs (simple heuristic: lines with more than 3 words)
        if len(line.split()) > 3:
            structure['paragraphs'].append({'text': line, 'line': idx+1})
            structure['element_counts']['paragraph'] += 1

    return structure

def compare_structures(pdf_struct, md_struct):
    """Compares the structure of PDF and Markdown and returns precision, recall, F1 for each element."""
    comparison = {}
    all_keys = set(pdf_struct['element_counts'].keys()) | set(md_struct['element_counts'].keys())
    for key in all_keys:
        pdf_count = pdf_struct['element_counts'].get(key, 0)
        md_count = md_struct['element_counts'].get(key, 0)
        # Precision: of all found in MD, how many are in PDF
        precision = min(pdf_count, md_count) / md_count if md_count else 0
        # Recall: of all in PDF, how many are in MD
        recall = min(pdf_count, md_count) / pdf_count if pdf_count else 0
        # F1 Score
        if precision + recall > 0:
            f1 = 2 * precision * recall / (precision + recall)
        else:
            f1 = 0
        comparison[key] = {
            'pdf_count': pdf_count,
            'md_count': md_count,
            'precision': precision,
            'recall': recall,
            'f1_score': f1
        }
    return comparison

def print_report(comparison):
    print("\nSTRUCTURE COMPARISON REPORT")
    print(f"{'Element':<12} {'PDF':<6} {'MD':<6} {'Precision':<10} {'Recall':<8} {'F1':<8}")
    print("-" * 50)
    for key, metrics in comparison.items():
        print(f"{key:<12} {metrics['pdf_count']:<6} {metrics['md_count']:<6} "
              f"{metrics['precision']:<10.1%} {metrics['recall']:<8.1%} {metrics['f1_score']:<8.1%}")

if __name__ == "__main__":
    pdf_path = r"C:\Users\Kaviya\Downloads\KBI-Financial-Services-Guide1.pdf"
    md_path = r"C:\Users\Kaviya\Kaviya works\Curation\File Extractor\docling\output.md"
    pdf_struct = extract_pdf_structure(pdf_path)
    md_struct = extract_markdown_structure(md_path)
    comparison = compare_structures(pdf_struct, md_struct)
    print_report(comparison)