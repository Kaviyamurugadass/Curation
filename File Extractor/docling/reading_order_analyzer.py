#!/usr/bin/env python3
"""
Docling Reading Order Analyzer and Interactive Modifier

This tool helps you understand and modify the reading order of Docling documents.
It provides both analysis capabilities and interactive modification features.
"""

import json
import sys
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from docling import DoclingDocument
from docling.document_converter import DocumentConverter

class DoclingReadingOrderAnalyzer:
    """
    Comprehensive tool for analyzing and modifying reading order in Docling documents
    """
    
    def __init__(self, json_file_path: Optional[str] = None, pdf_file_path: Optional[str] = None):
        """
        Initialize the analyzer with either a JSON file or PDF file
        
        Args:
            json_file_path: Path to existing Docling JSON output
            pdf_file_path: Path to PDF file to convert and analyze
        """
        self.json_file_path = json_file_path
        self.pdf_file_path = pdf_file_path
        self.doc_data = None
        self.doc = None
        
        if json_file_path:
            self.load_from_json(json_file_path)
        elif pdf_file_path:
            self.convert_from_pdf(pdf_file_path)
        else:
            raise ValueError("Must provide either json_file_path or pdf_file_path")
    
    def load_from_json(self, json_file_path: str):
        """Load document data from existing JSON file"""
        print(f"Loading document from: {json_file_path}")
        with open(json_file_path, 'r', encoding='utf-8') as f:
            self.doc_data = json.load(f)
        print(f"Document loaded: {self.doc_data.get('name', 'Unknown')}")
    
    def convert_from_pdf(self, pdf_file_path: str):
        """Convert PDF to Docling format and load"""
        print(f"Converting PDF: {pdf_file_path}")
        converter = DocumentConverter()
        result = converter.convert(pdf_file_path)
        
        # Get the document
        if hasattr(result, 'document'):
            self.doc = result.document
        elif hasattr(result, 'doc'):
            self.doc = result.doc
        else:
            raise AttributeError("Cannot find document in conversion result")
        
        # Convert to JSON for analysis
        self.doc_data = json.loads(self.doc.to_json())
        print(f"Document converted and loaded: {self.doc_data.get('name', 'Unknown')}")
    
    def analyze_reading_order(self) -> Dict[str, Any]:
        """
        Analyze the current reading order structure
        
        Returns:
            Dictionary containing analysis results
        """
        if not self.doc_data:
            raise ValueError("No document data loaded")
        
        analysis = {
            'document_info': {
                'name': self.doc_data.get('name', 'Unknown'),
                'version': self.doc_data.get('version', 'Unknown'),
                'schema': self.doc_data.get('schema_name', 'Unknown')
            },
            'body_structure': {},
            'text_elements': [],
            'groups': [],
            'reading_order_sequence': []
        }
        
        # Analyze body structure (main reading order)
        if 'body' in self.doc_data and 'children' in self.doc_data['body']:
            body_children = self.doc_data['body']['children']
            analysis['body_structure']['total_children'] = len(body_children)
            analysis['body_structure']['child_types'] = {}
            
            for i, child in enumerate(body_children):
                if '$ref' in child:
                    ref_path = child['$ref']
                    element_type = ref_path.split('/')[1]  # texts, pictures, groups, etc.
                    element_id = ref_path.split('/')[2]
                    
                    if element_type not in analysis['body_structure']['child_types']:
                        analysis['body_structure']['child_types'][element_type] = []
                    analysis['body_structure']['child_types'][element_type].append(element_id)
                    
                    # Add to reading order sequence
                    analysis['reading_order_sequence'].append({
                        'index': i,
                        'type': element_type,
                        'id': element_id,
                        'ref_path': ref_path
                    })
        
        # Analyze text elements
        if 'texts' in self.doc_data:
            for i, text_elem in enumerate(self.doc_data['texts']):
                text_info = {
                    'id': f"texts/{i}",
                    'label': text_elem.get('label', 'unknown'),
                    'content_layer': text_elem.get('content_layer', 'unknown'),
                    'text_preview': text_elem.get('text', '')[:100] + '...' if len(text_elem.get('text', '')) > 100 else text_elem.get('text', ''),
                    'coordinates': self._extract_coordinates(text_elem),
                    'parent': text_elem.get('parent', {}).get('$ref', 'none')
                }
                analysis['text_elements'].append(text_info)
        
        # Analyze groups
        if 'groups' in self.doc_data:
            for i, group in enumerate(self.doc_data['groups']):
                group_info = {
                    'id': f"groups/{i}",
                    'name': group.get('name', 'unknown'),
                    'label': group.get('label', 'unknown'),
                    'content_layer': group.get('content_layer', 'unknown'),
                    'children_count': len(group.get('children', [])),
                    'children': [child.get('$ref', 'unknown') for child in group.get('children', [])]
                }
                analysis['groups'].append(group_info)
        
        return analysis
    
    def _extract_coordinates(self, element: Dict[str, Any]) -> Optional[Dict[str, float]]:
        """Extract coordinates from an element's prov field"""
        if 'prov' in element and element['prov']:
            for prov in element['prov']:
                if 'bbox' in prov:
                    bbox = prov['bbox']
                    return {
                        'left': bbox.get('l'),
                        'top': bbox.get('t'),
                        'right': bbox.get('r'),
                        'bottom': bbox.get('b'),
                        'page': prov.get('page_no')
                    }
        return None
    
    def print_reading_order_analysis(self):
        """Print a formatted analysis of the reading order"""
        analysis = self.analyze_reading_order()
        
        print("\n" + "="*60)
        print("DOCLING READING ORDER ANALYSIS")
        print("="*60)
        
        # Document info
        doc_info = analysis['document_info']
        print(f"\n📄 Document: {doc_info['name']}")
        print(f"   Version: {doc_info['version']}")
        print(f"   Schema: {doc_info['schema']}")
        
        # Body structure
        body = analysis['body_structure']
        print(f"\n📖 Body Structure:")
        print(f"   Total elements in reading order: {body['total_children']}")
        
        for elem_type, ids in body['child_types'].items():
            print(f"   {elem_type}: {len(ids)} elements")
        
        # Reading order sequence
        print(f"\n🔄 Reading Order Sequence:")
        for i, item in enumerate(analysis['reading_order_sequence'][:20]):  # Show first 20
            print(f"   {i+1:2d}. {item['type']}/{item['id']}")
        
        if len(analysis['reading_order_sequence']) > 20:
            print(f"   ... and {len(analysis['reading_order_sequence']) - 20} more elements")
        
        # Text elements summary
        print(f"\n📝 Text Elements Summary:")
        text_labels = {}
        for text_elem in analysis['text_elements']:
            label = text_elem['label']
            text_labels[label] = text_labels.get(label, 0) + 1
        
        for label, count in text_labels.items():
            print(f"   {label}: {count} elements")
        
        # Groups summary
        if analysis['groups']:
            print(f"\n📋 Groups Summary:")
            for group in analysis['groups']:
                print(f"   {group['name']} ({group['label']}): {group['children_count']} children")
    
    def get_text_elements_with_coordinates(self) -> List[Dict[str, Any]]:
        """Get all text elements with their coordinates for spatial analysis"""
        if not self.doc_data or 'texts' not in self.doc_data:
            return []
        
        text_elements = []
        for i, text_elem in enumerate(self.doc_data['texts']):
            coords = self._extract_coordinates(text_elem)
            if coords:
                text_elements.append({
                    'id': f"texts/{i}",
                    'text': text_elem.get('text', ''),
                    'label': text_elem.get('label', 'unknown'),
                    'coordinates': coords,
                    'reading_order_index': self._find_reading_order_index(f"#/texts/{i}")
                })
        
        return text_elements
    
    def _find_reading_order_index(self, ref_path: str) -> Optional[int]:
        """Find the index of an element in the reading order sequence"""
        if 'body' in self.doc_data and 'children' in self.doc_data['body']:
            for i, child in enumerate(self.doc_data['body']['children']):
                if child.get('$ref') == ref_path:
                    return i
        return None
    
    def detect_columns(self, threshold: Optional[float] = None) -> Tuple[List[Dict], List[Dict]]:
        """
        Detect columns based on x-coordinates of text elements
        
        Args:
            threshold: X-coordinate threshold for column separation. If None, auto-calculated.
        
        Returns:
            Tuple of (left_column_elements, right_column_elements)
        """
        text_elements = self.get_text_elements_with_coordinates()
        
        if not text_elements:
            print("No text elements with coordinates found")
            return [], []
        
        # Get all left positions
        left_positions = [elem['coordinates']['left'] for elem in text_elements if elem['coordinates']['left'] is not None]
        
        if not left_positions:
            print("No left positions found")
            return [], []
        
        # Calculate threshold if not provided
        if threshold is None:
            min_left = min(left_positions)
            max_left = max(left_positions)
            threshold = (min_left + max_left) / 2
        
        print(f"Column detection threshold: {threshold:.1f}")
        print(f"Left positions range: {min(left_positions):.1f} to {max(left_positions):.1f}")
        
        # Separate into columns
        left_column = []
        right_column = []
        
        for elem in text_elements:
            if elem['coordinates']['left'] is not None:
                if elem['coordinates']['left'] < threshold:
                    left_column.append(elem)
                else:
                    right_column.append(elem)
        
        # Sort each column by top position (top to bottom)
        left_column.sort(key=lambda x: x['coordinates']['top'] or 0)
        right_column.sort(key=lambda x: x['coordinates']['top'] or 0)
        
        print(f"Left column: {len(left_column)} elements")
        print(f"Right column: {len(right_column)} elements")
        
        return left_column, right_column
    
    def modify_reading_order(self, new_order: List[str], output_path: Optional[str] = None):
        """
        Modify the reading order by reordering the body children
        
        Args:
            new_order: List of reference paths in the desired order (e.g., ["#/texts/0", "#/texts/1", ...])
            output_path: Path to save the modified JSON. If None, overwrites original.
        """
        if not self.doc_data:
            raise ValueError("No document data loaded")
        
        if 'body' not in self.doc_data or 'children' not in self.doc_data['body']:
            raise ValueError("Document has no body children to reorder")
        
        # Validate that all references exist
        existing_refs = {child['$ref'] for child in self.doc_data['body']['children']}
        for ref in new_order:
            if ref not in existing_refs:
                raise ValueError(f"Reference {ref} not found in document")
        
        # Create new children list
        new_children = []
        for ref in new_order:
            # Find the original child with this ref
            for child in self.doc_data['body']['children']:
                if child['$ref'] == ref:
                    new_children.append(child)
                    break
        
        # Update the document
        self.doc_data['body']['children'] = new_children
        
        # Save the modified document
        if output_path is None:
            output_path = self.json_file_path or "modified_docling_output.json"
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(self.doc_data, f, indent=2, ensure_ascii=False)
        
        print(f"Reading order modified and saved to: {output_path}")
    
    def create_column_aware_reading_order(self, output_path: Optional[str] = None):
        """
        Create a new reading order that reads left column first, then right column
        (useful for multi-column documents)
        """
        left_column, right_column = self.detect_columns()
        
        if not left_column and not right_column:
            print("No columns detected")
            return
        
        # Create new reading order: left column first, then right column
        new_order = []
        
        # Add left column elements
        for elem in left_column:
            new_order.append(elem['id'].replace('texts/', '#/texts/'))
        
        # Add right column elements
        for elem in right_column:
            new_order.append(elem['id'].replace('texts/', '#/texts/'))
        
        # Also include non-text elements (pictures, groups, etc.)
        if 'body' in self.doc_data and 'children' in self.doc_data['body']:
            for child in self.doc_data['body']['children']:
                ref = child['$ref']
                if not ref.startswith('#/texts/'):
                    new_order.append(ref)
        
        print(f"Created column-aware reading order with {len(new_order)} elements")
        self.modify_reading_order(new_order, output_path)
    
    def export_modified_markdown(self, output_path: str = "modified_output.md"):
        """Export the modified document to Markdown"""
        if not self.doc_data:
            raise ValueError("No document data loaded")
        
        # Create a new DoclingDocument from the modified data
        doc_json = json.dumps(self.doc_data)
        modified_doc = DoclingDocument.from_json(doc_json)
        
        # Export to markdown
        markdown_content = modified_doc.export_to_markdown()
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(markdown_content)
        
        print(f"Modified document exported to: {output_path}")
        return markdown_content

def interactive_mode():
    """Run the analyzer in interactive mode"""
    print("Docling Reading Order Analyzer - Interactive Mode")
    print("=" * 50)
    
    # Get input file
    while True:
        file_path = input("\nEnter path to Docling JSON file or PDF file: ").strip()
        if not file_path:
            continue
        
        file_path = Path(file_path)
        if not file_path.exists():
            print(f"File not found: {file_path}")
            continue
        
        if file_path.suffix.lower() == '.json':
            analyzer = DoclingReadingOrderAnalyzer(json_file_path=str(file_path))
            break
        elif file_path.suffix.lower() == '.pdf':
            analyzer = DoclingReadingOrderAnalyzer(pdf_file_path=str(file_path))
            break
        else:
            print("Please provide a .json or .pdf file")
    
    while True:
        print("\n" + "="*50)
        print("Available commands:")
        print("1. analyze    - Show reading order analysis")
        print("2. columns    - Detect and show columns")
        print("3. reorder    - Modify reading order interactively")
        print("4. auto-column - Create column-aware reading order")
        print("5. export     - Export modified document to Markdown")
        print("6. save       - Save current state to JSON")
        print("7. quit       - Exit")
        
        command = input("\nEnter command: ").strip().lower()
        
        if command == 'analyze':
            analyzer.print_reading_order_analysis()
        
        elif command == 'columns':
            left_col, right_col = analyzer.detect_columns()
            if left_col or right_col:
                print(f"\nLeft column ({len(left_col)} elements):")
                for elem in left_col[:5]:  # Show first 5
                    print(f"  {elem['text'][:50]}...")
                
                print(f"\nRight column ({len(right_col)} elements):")
                for elem in right_col[:5]:  # Show first 5
                    print(f"  {elem['text'][:50]}...")
        
        elif command == 'reorder':
            print("\nCurrent reading order:")
            analysis = analyzer.analyze_reading_order()
            for i, item in enumerate(analysis['reading_order_sequence'][:10]):
                print(f"  {i+1:2d}. {item['ref_path']}")
            
            print("\nEnter new order (comma-separated indices, e.g., '1,3,2,4'):")
            try:
                indices = [int(x.strip()) - 1 for x in input().split(',')]
                new_order = [analysis['reading_order_sequence'][i]['ref_path'] for i in indices]
                analyzer.modify_reading_order(new_order)
            except (ValueError, IndexError) as e:
                print(f"Invalid input: {e}")
        
        elif command == 'auto-column':
            analyzer.create_column_aware_reading_order()
        
        elif command == 'export':
            output_path = input("Enter output markdown file path (default: modified_output.md): ").strip()
            if not output_path:
                output_path = "modified_output.md"
            analyzer.export_modified_markdown(output_path)
        
        elif command == 'save':
            output_path = input("Enter output JSON file path: ").strip()
            if output_path:
                analyzer.modify_reading_order(
                    [item['ref_path'] for item in analyzer.analyze_reading_order()['reading_order_sequence']],
                    output_path
                )
        
        elif command == 'quit':
            print("Goodbye!")
            break
        
        else:
            print("Unknown command. Please try again.")

if __name__ == "__main__":
    if len(sys.argv) > 1:
        # Command line mode
        file_path = sys.argv[1]
        if file_path.endswith('.json'):
            analyzer = DoclingReadingOrderAnalyzer(json_file_path=file_path)
        elif file_path.endswith('.pdf'):
            analyzer = DoclingReadingOrderAnalyzer(pdf_file_path=file_path)
        else:
            print("Please provide a .json or .pdf file")
            sys.exit(1)
        
        analyzer.print_reading_order_analysis()
    else:
        # Interactive mode
        interactive_mode() 