import os
import tempfile
from markitdown import MarkItDown

def get_file_extension(filename):
    """Extract the file extension from a filename."""
    return filename.rsplit(".", 1)[1].lower() if "." in filename else ""

def convert_file_to_markdown(file_path, output_dir="./output"):
    """
    Convert a file to Markdown using MarkItDown.

    Args:
        file_path: Path to the input file
        output_dir: Folder to save the .md file

    Returns:
        Path to the converted markdown file
    """
    try:
        os.makedirs(output_dir, exist_ok=True)

        # Extract file extension and base name
        ext = get_file_extension(file_path)
        base_name = os.path.splitext(os.path.basename(file_path))[0]

        # Use MarkItDown to convert
        md = MarkItDown(enable_plugins=False)
        result = md.convert(file_path)

        # Save to .md file
        output_path = os.path.join(output_dir, f"{base_name}.md")
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(result.text_content)

        print(f"✅ Converted: {file_path} → {output_path}")
        return output_path

    except Exception as e:
        print(f"❌ Error: {e}")
        return None


# Example usage
if __name__ == "__main__":
    input_file = r"C:\Users\Kaviya\Downloads\Sources-of-Finance-for-Startups-New-Entrepreneurs.pptx" # Replace with your actual file
    convert_file_to_markdown(input_file)
