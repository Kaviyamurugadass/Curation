import pymupdf4llm
file_path=r"C:\Users\Kaviya\Downloads\KBI-Financial-Services-Guide1.pdf"
md_text = pymupdf4llm.to_markdown(file_path,write_images=True)
 
# now work with the markdown text, e.g. store as a UTF8-encoded file
import pathlib
pathlib.Path("output.md").write_bytes(md_text.encode())

