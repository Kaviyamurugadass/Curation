from docling.document_converter import DocumentConverter
import json
from pathlib import Path
from typing import List, Dict, Any, Tuple

class FixedDoclingCoordinateController:
    """
    Fixed version that properly handles RefItems and coordinate formatting
    """
    
    def __init__(self, pdf_path: str):
        self.pdf_path = pdf_path
        self.converter = DocumentConverter()
        self.result = None
        self.doc = None
        self.items_with_coords = []
        
    def convert_document(self):
        """Convert PDF using correct Docling API"""
        print(f"Converting: {self.pdf_path}")
        
        # Convert the document
        self.result = self.converter.convert(self.pdf_path)
        
        # Access the document from the result
        if hasattr(self.result, 'document'):
            self.doc = self.result.document
        elif hasattr(self.result, 'doc'):
            self.doc = self.result.doc
        else:
            print("Result object attributes:", [attr for attr in dir(self.result) if not attr.startswith('_')])
            raise AttributeError("Cannot find document in conversion result")
        
        print(f"Document converted successfully")
        print(f"Document type: {type(self.doc)}")
        
        return self.doc
    
    def safe_format_coord(self, value, default='N/A'):
        """Safely format coordinate value, handling both numeric and string cases."""
        if isinstance(value, (int, float)):
            return f"{value:.1f}"
        return str(value) if value is not None else default
    
    def inspect_document_structure(self):
        """Enhanced document structure inspection"""
        if not self.doc:
            raise ValueError("Document not loaded. Call convert_document() first.")
        
        print("=== DOCUMENT STRUCTURE INSPECTION ===")
        print(f"Document type: {type(self.doc)}")
        
        # Check pages structure properly
        if hasattr(self.doc, 'pages'):
            try:
                pages = self.doc.pages
                print(f"Pages type: {type(pages)}")
                print(f"Pages attributes: {[attr for attr in dir(pages) if not attr.startswith('_')]}")
                
                # Try to get page count
                if hasattr(self.doc, 'num_pages'):
                    print(f"Number of pages: {self.doc.num_pages}")
                
                # Try to access pages as dictionary or other structure
                if hasattr(pages, 'keys'):
                    page_keys = list(pages.keys())
                    print(f"Page keys: {page_keys}")
                    
                    # Inspect first page
                    if page_keys:
                        first_page_key = page_keys[0]
                        first_page = pages[first_page_key]
                        print(f"First page ({first_page_key}) type: {type(first_page)}")
                        print(f"First page attributes: {[attr for attr in dir(first_page) if not attr.startswith('_')]}")
                        
                        # Look for content in the page
                        self._inspect_page_content(first_page, first_page_key)
                
            except Exception as e:
                print(f"Error inspecting pages: {e}")
        
        # Check body with RefItems
        if hasattr(self.doc, 'body') and hasattr(self.doc.body, 'children'):
            print(f"\nBody has {len(self.doc.body.children)} children (RefItems)")
            
            # Try to resolve a few RefItems with proper doc argument
            print("Resolving RefItems...")
            for i, ref_item in enumerate(self.doc.body.children[:5]):
                if hasattr(ref_item, 'resolve'):
                    try:
                        # Pass the document as argument to resolve()
                        resolved = ref_item.resolve(self.doc)
                        print(f"RefItem {i} resolved to: {type(resolved)}")
                        if hasattr(resolved, '__dict__'):
                            print(f"  Attributes: {[attr for attr in dir(resolved) if not attr.startswith('_')]}")
                        
                        # Try to get text and coordinates from resolved item
                        text = self._extract_text_from_resolved_item(resolved)
                        coords = self._extract_coords_from_resolved_item(resolved)
                        
                        if text:
                            print(f"  Text: {text[:100]}...")
                        if coords:
                            print(f"  Coordinates: {coords}")
                        
                    except Exception as e:
                        print(f"  Failed to resolve RefItem {i}: {e}")
        
        # Try to export to see if content exists
        try:
            markdown = self.doc.export_to_markdown()
            print(f"\nExport test successful. Markdown length: {len(markdown)} characters")
            if markdown:
                print("First 300 characters of markdown:")
                print(repr(markdown[:300]))
        except Exception as e:
            print(f"Export test failed: {e}")
    
    def _inspect_page_content(self, page, page_key):
        """Inspect content within a page"""
        print(f"\n--- Inspecting Page {page_key} ---")
        
        # Common page content attributes
        content_attrs = ['elements', 'items', 'text_elements', 'content', 'children']
        
        for attr in content_attrs:
            if hasattr(page, attr):
                content = getattr(page, attr)
                print(f"Page has '{attr}': {type(content)}")
                
                if hasattr(content, '__len__'):
                    try:
                        print(f"  Length: {len(content)}")
                        if len(content) > 0:
                            print(f"  First item type: {type(content[0])}")
                            self._inspect_page_element(content[0], f"{attr}[0]")
                    except:
                        pass
                elif hasattr(content, 'keys'):
                    print(f"  Keys: {list(content.keys())}")
    
    def _inspect_page_element(self, element, path):
        """Inspect a page element for text and coordinates"""
        print(f"    {path} type: {type(element)}")
        print(f"    {path} attributes: {[attr for attr in dir(element) if not attr.startswith('_')]}")
        
        # Try to get text
        text = self._extract_text_from_resolved_item(element)
        if text:
            print(f"    {path} text: {text[:50]}...")
        
        # Try to get coordinates
        coords = self._extract_coords_from_resolved_item(element)
        if coords:
            print(f"    {path} coords: {coords}")
    
    def _extract_text_from_resolved_item(self, item):
        """Extract text from resolved item"""
        # Strategy 1: Direct text attribute
        if hasattr(item, 'text') and item.text:
            return str(item.text)
        
        # Strategy 2: Content attribute
        if hasattr(item, 'content') and item.content:
            return str(item.content)
        
        # Strategy 3: Value attribute
        if hasattr(item, 'value') and item.value:
            return str(item.value)
        
        # Strategy 4: Check if it's a string itself
        if isinstance(item, str):
            return item
        
        return ""
    
    def _extract_coords_from_resolved_item(self, item):
        """Extract coordinates from resolved item"""
        coords = {}
        
        # Strategy 1: Direct bbox
        if hasattr(item, 'bbox') and item.bbox:
            coords.update(self._parse_bbox(item.bbox))
        
        # Strategy 2: Prov attribute
        if hasattr(item, 'prov') and item.prov:
            for prov in item.prov:
                if hasattr(prov, 'bbox') and prov.bbox:
                    coords.update(self._parse_bbox(prov.bbox))
                    break
        
        # Strategy 3: Other coordinate attributes
        for attr in ['bounds', 'rect', 'geometry', 'position']:
            if hasattr(item, attr):
                attr_val = getattr(item, attr)
                if attr_val:
                    coords[attr] = attr_val
        
        return coords if coords else None
    
    def _parse_bbox(self, bbox):
        """Parse bbox object to extract coordinates"""
        coords = {}
        
        # Different bbox formats
        bbox_mappings = [
            ('left', ['l', 'x1', 'left', 'x']),
            ('right', ['r', 'x2', 'right']),
            ('top', ['t', 'y1', 'top', 'y']),
            ('bottom', ['b', 'y2', 'bottom'])
        ]
        
        for coord_name, possible_attrs in bbox_mappings:
            for attr in possible_attrs:
                if hasattr(bbox, attr):
                    coords[coord_name] = float(getattr(bbox, attr))
                    break
        
        return coords
    
    def get_text_items_with_coordinates(self):
        """Extract text items with coordinates from the correct source"""
        print("=== EXTRACTING TEXT ITEMS WITH COORDINATES ===")
        
        if not self.doc:
            print("Document not loaded")
            return []
        
        items_with_coords = []
        
        # Strategy 1: Extract from pages structure
        if hasattr(self.doc, 'pages'):
            try:
                pages = self.doc.pages
                print(f"Extracting from pages structure...")
                
                if hasattr(pages, 'keys'):  # Dictionary-like pages
                    for page_key in pages.keys():
                        page = pages[page_key]
                        page_items = self._extract_from_page(page, page_key)
                        items_with_coords.extend(page_items)
                        print(f"Page {page_key}: found {len(page_items)} items")
                
                elif hasattr(pages, '__len__'):  # List-like pages
                    for i, page in enumerate(pages):
                        page_items = self._extract_from_page(page, i)
                        items_with_coords.extend(page_items)
                        print(f"Page {i}: found {len(page_items)} items")
                        
            except Exception as e:
                print(f"Failed to extract from pages: {e}")
        
        # Strategy 2: Extract from resolved RefItems (FIXED)
        if hasattr(self.doc, 'body') and hasattr(self.doc.body, 'children'):
            print(f"Extracting from resolved RefItems...")
            ref_items = self._extract_from_ref_items(self.doc.body.children)
            items_with_coords.extend(ref_items)
            print(f"RefItems: found {len(ref_items)} items")
        
        # Strategy 3: Check conversion result for direct access
        if hasattr(self.result, 'pages'):
            print(f"Extracting from conversion result pages...")
            try:
                for i, page in enumerate(self.result.pages):
                    result_items = self._extract_from_conversion_page(page, i)
                    items_with_coords.extend(result_items)
                    print(f"Result page {i}: found {len(result_items)} items")
            except Exception as e:
                print(f"Failed to extract from result pages: {e}")
        
        # Filter items with actual coordinates
        self.items_with_coords = [item for item in items_with_coords if item.get('has_coords', False)]
        
        print(f"Total items found: {len(items_with_coords)}")
        print(f"Items with coordinates: {len(self.items_with_coords)}")
        
        return self.items_with_coords
    
    def _extract_from_page(self, page, page_id):
        """Extract items from a page object"""
        items = []
        
        # Look for content in various page attributes
        for attr_name in ['elements', 'items', 'text_elements', 'content', 'children']:
            if hasattr(page, attr_name):
                content = getattr(page, attr_name)
                if hasattr(content, '__iter__') and not isinstance(content, str):
                    try:
                        for i, element in enumerate(content):
                            item = self._create_item_from_element(element, f"{page_id}_{attr_name}_{i}")
                            if item:
                                items.append(item)
                    except Exception as e:
                        print(f"Error processing {attr_name}: {e}")
        
        return items
    
    def _extract_from_ref_items(self, ref_items):
        """Extract items from RefItems by resolving them - FIXED VERSION"""
        items = []
        
        for i, ref_item in enumerate(ref_items):
            try:
                if hasattr(ref_item, 'resolve'):
                    # FIXED: Pass the document as argument
                    resolved = ref_item.resolve(self.doc)
                    item = self._create_item_from_element(resolved, f"ref_{i}")
                    if item:
                        items.append(item)
            except Exception as e:
                print(f"Failed to resolve RefItem {i}: {e}")
        
        return items
    
    def _extract_from_conversion_page(self, page, page_idx):
        """Extract items from conversion result page"""
        items = []
        
        # Check page attributes
        for attr_name in ['cells', 'elements', 'words', 'lines', 'blocks']:
            if hasattr(page, attr_name):
                content = getattr(page, attr_name)
                if hasattr(content, '__iter__') and not isinstance(content, str):
                    try:
                        for i, element in enumerate(content):
                            item = self._create_item_from_element(element, f"conv_{page_idx}_{attr_name}_{i}")
                            if item:
                                items.append(item)
                    except Exception as e:
                        print(f"Error processing conversion {attr_name}: {e}")
        
        return items
    
    def _create_item_from_element(self, element, item_id):
        """Create standardized item from any element"""
        text = self._extract_text_from_resolved_item(element)
        coords = self._extract_coords_from_resolved_item(element)
        
        if not text and not coords:
            return None
        
        item = {
            'id': item_id,
            'element': element,
            'type': type(element).__name__,
            'text': text or "",
            'has_coords': bool(coords)
        }
        
        if coords:
            item.update(coords)
        
        return item
    
    def detect_columns_simple(self, threshold: float = None):
        """Simple column detection based on x-coordinates"""
        if not self.items_with_coords:
            self.get_text_items_with_coordinates()
        
        if not self.items_with_coords:
            print("No items with coordinates found for column detection")
            return [], []
        
        # Get all left positions
        left_positions = [item['left'] for item in self.items_with_coords if 'left' in item]
        
        if not left_positions:
            print("No left positions found")
            return [], []
        
        if threshold is None:
            min_left = min(left_positions)
            max_left = max(left_positions)
            threshold = (min_left + max_left) / 2
        
        print(f"Using column threshold: {threshold:.1f}")
        print(f"Left positions range: {min(left_positions):.1f} to {max(left_positions):.1f}")
        
        # Separate into columns
        left_column = []
        right_column = []
        
        for item in self.items_with_coords:
            if 'left' in item:
                if item['left'] < threshold:
                    left_column.append(item)
                else:
                    right_column.append(item)
        
        # Sort each column by top position
        left_column.sort(key=lambda x: x.get('top', 0))
        right_column.sort(key=lambda x: x.get('top', 0))
        
        print(f"Left column: {len(left_column)} items")
        print(f"Right column: {len(right_column)} items")
        
        return left_column, right_column
    
    def export_document(self, output_path: str = "output.md"):
        """Export the document"""
        if not self.doc:
            raise ValueError("Document not loaded")
        
        markdown_content = self.doc.export_to_markdown()
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(markdown_content)
        
        print(f"Document exported to: {output_path}")
        return markdown_content

# MAIN EXAMPLE - FIXED VERSION
def main_example():
    """Main example focused on coordinate extraction - FIXED VERSION"""
    
    pdf_path = r"C:\Users\Kaviya\Downloads\5_NPD CO2 Storage Atlas (1).pdf"
    try:
        print("=== INITIALIZING CONTROLLER ===")
        controller = FixedDoclingCoordinateController(pdf_path)
        
        print("\n=== CONVERTING DOCUMENT ===")
        doc = controller.convert_document()
        
        print("\n=== INSPECTING DOCUMENT STRUCTURE ===")
        controller.inspect_document_structure()
        
        print("\n=== EXTRACTING ITEMS WITH COORDINATES ===")
        items = controller.get_text_items_with_coordinates()
        
        if items:
            print(f"\n=== SUCCESS: FOUND {len(items)} ITEMS WITH COORDINATES ===")
            for i, item in enumerate(items[:5]):
                # FIXED: Use safe coordinate formatting
                coords_str = f"({controller.safe_format_coord(item.get('left'))}, {controller.safe_format_coord(item.get('top'))})"
                print(f"Item {i}: {item['text'][:60]}... at {coords_str}")
            
            # Try column detection
            print("\n=== TESTING COLUMN DETECTION ===")
            left_col, right_col = controller.detect_columns_simple()
            
            if left_col or right_col:
                print("Column detection successful!")
                print("Sample left column items:")
                for item in left_col[:3]:
                    print(f"  - {item['text'][:50]}...")
                print("Sample right column items:")
                for item in right_col[:3]:
                    print(f"  - {item['text'][:50]}...")
            else:
                print("Column detection failed - no clear columns found")
                
        else:
            print("\n=== NO COORDINATES FOUND ===")
            print("This could mean:")
            print("1. PDF has text as images (scanned PDF)")
            print("2. Docling version doesn't expose coordinates")
            print("3. PDF structure is unusual")
            
            # Still try to export content
            print("\nTrying to export text content anyway...")
            markdown = controller.export_document()
            print(f"Exported {len(markdown)} characters")
        
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main_example()