# venv - markdownevlu
# pip install sentence-transformers pymupdf numpy
# sematic search

import difflib
from sentence_transformers import SentenceTransformer
import fitz  # PyMuPDF
import numpy as np

def evaluate_conversion(pdf_path, markdown_text):
    # Extract text from PDF
    pdf_doc = fitz.open(pdf_path)
    pdf_text = ""
    for page in pdf_doc:
        pdf_text += page.get_text()
    
    # Text similarity
    similarity_ratio = difflib.SequenceMatcher(None, pdf_text, markdown_text).ratio()
    
    # Semantic similarity
    model = SentenceTransformer('all-MiniLM-L6-v2')
    pdf_embedding = model.encode([pdf_text])
    md_embedding = model.encode([markdown_text])
    semantic_similarity = np.dot(pdf_embedding, md_embedding.T)[0][0]
    
    return {
        'text_similarity': similarity_ratio,
        'semantic_similarity': semantic_similarity
    }

def evaluate_files(pdf_path, md_or_txt_path):
    # Read markdown or text file content
    with open(md_or_txt_path, 'r', encoding='utf-8') as f:
        md_text = f.read()
    # Call the evaluation function
    result = evaluate_conversion(pdf_path, md_text)
    return result

# Example usage:
if __name__ == "__main__":
    pdf_file = r"C:\Users\Kaviya\Downloads\KBI-Financial-Services-Guide1.pdf"
    md_file = r"C:\Users\Kaviya\Downloads\KBI-Financial-Services-Guide1 (1).md"
    scores = evaluate_files(pdf_file, md_file)
    print(scores)