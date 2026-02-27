# pip install marker-pdf matplotlib numpy
# marker
import json
import re
from collections import Counter
import matplotlib.pyplot as plt
import numpy as np
from pathlib import Path
import subprocess
import sys

class MarkerEvaluator:
    """Complete workflow for PDF structure evaluation using Marker"""
    
    def __init__(self):
        self.pdf_structure = None
        self.markdown_structure = None
        self.marker_output = None
    
    def setup_marker(self):
        """Instructions and check for Marker setup"""
        print("📦 Marker Setup Instructions:")
        print("1. Install Marker: pip install marker-pdf")
        print("2. Or install from source:")
        print("   git clone https://github.com/VikParuchuri/marker.git")
        print("   cd marker")
        print("   pip install -e .")
        print("3. First run will download models (~1-2GB)")
        print("\n⚠️  Note: Requires Python 3.9+ and significant disk space for models")
        
        # Test if Marker is installed with multiple approaches
        marker_available = False
        
        # Try different import patterns
        try:
            import marker
            print("✅ Marker package is installed!")
            marker_available = True
        except ImportError:
            pass
        
        if not marker_available:
            try:
                import marker_pdf
                print("✅ Marker-pdf package is installed!")
                marker_available = True
            except ImportError:
                pass
        
        # Check if marker command is available
        if not marker_available:
            try:
                import subprocess
                result = subprocess.run(["marker", "--help"], capture_output=True, text=True)
                if result.returncode == 0:
                    print("✅ Marker command line tool is available!")
                    marker_available = True
            except:
                pass
        
        if marker_available:
            print("✅ Marker is ready to use!")
            return True
        else:
            print("❌ Marker is not properly installed. Please install it:")
            print("   Option 1: pip install marker-pdf")
            print("   Option 2: Install from source (recommended):")
            print("     git clone https://github.com/VikParuchuri/marker.git")
            print("     cd marker")
            print("     pip install -e .")
            return False
    
    def analyze_pdf_with_marker(self, pdf_path):
        """Use Marker to convert PDF and extract structure"""
        
        if not self.setup_marker():
            return None
        
        print(f"📄 Analyzing PDF with Marker: {pdf_path}")
        
        try:
            # Try different import patterns for different Marker versions
            try:
                # Latest Marker API
                from marker.convert import convert_single_pdf
                from marker.models import load_all_models
                from marker.config.parser import ConfigParser
                
                print("🔄 Loading Marker models (this may take time on first run)...")
                model_lst = load_all_models()
                
                # Configure Marker with optional LLM enhancement
                parser = ConfigParser({
                    "use_llm": False,  # Set to True to enable LLM enhancement
                    "redo_inline_math": False,
                    "disable_tqdm": True
                })
                
                print("🔄 Converting PDF with Marker...")
                full_text, images, out_meta = convert_single_pdf(
                    pdf_path, 
                    model_lst,
                    config=parser.generate_config_dict()
                )
                
            except ImportError:
                # Try alternative import for older versions
                try:
                    import marker
                    from marker.main import convert_single_pdf
                    from marker.settings import settings
                    
                    print("🔄 Converting PDF with Marker (alternative API)...")
                    full_text, images, out_meta = convert_single_pdf(pdf_path)
                    
                except ImportError:
                    # Try command line approach
                    print("🔄 Using Marker command line interface...")
                    import subprocess
                    import tempfile
                    import os
                    
                    # Create temporary output directory
                    with tempfile.TemporaryDirectory() as temp_dir:
                        # Run marker_single command with correct options
                        cmd = ["marker_single", pdf_path, "--output_dir", temp_dir, "--output_format", "markdown"]
                        result = subprocess.run(cmd, capture_output=True, text=True)
                        
                        if result.returncode == 0:
                            # Marker will create output in the temp directory with the same name as input
                            expected_output = os.path.join(temp_dir, os.path.basename(pdf_path).replace('.pdf', '.md'))
                            if os.path.exists(expected_output):
                                with open(expected_output, 'r', encoding='utf-8') as f:
                                    full_text = f.read()
                                images = {}
                                out_meta = {}
                            else:
                                raise Exception(f"Expected output file not found: {expected_output}")
                        else:
                            raise Exception(f"Marker command failed: {result.stderr}")
            
            print("✅ Marker conversion completed!")
            
            # Store the raw output
            self.marker_output = {
                'text': full_text,
                'images': images,
                'metadata': out_meta
            }
            
            # Process the results into structure
            self.pdf_structure = self.process_marker_output(full_text, out_meta)
            return self.pdf_structure
            
        except Exception as e:
            print(f"❌ Error during Marker analysis: {e}")
            print("\n🔧 Troubleshooting steps:")
            print("1. Check Marker installation:")
            print("   pip show marker-pdf")
            print("2. Try reinstalling:")
            print("   pip uninstall marker-pdf")
            print("   pip install marker-pdf")
            print("3. Or install from source:")
            print("   git clone https://github.com/VikParuchuri/marker.git")
            print("   cd marker")
            print("   pip install -e .")
            return None
    
    def process_marker_output(self, markdown_text, metadata):
        """Process Marker's markdown output and metadata into structured format"""
        
        structure = {
            'pages': [],
            'total_elements': 0,
            'element_counts': Counter(),
            'elements_by_type': {},
            'text_content': [],
            'markdown_text': markdown_text,
            'metadata': metadata
        }
        
        # Parse the markdown text to extract structure
        lines = markdown_text.split('\n')
        current_page = 1
        page_elements = []
        
        for line_idx, line in enumerate(lines):
            line_stripped = line.strip()
            if not line_stripped:
                continue
            
            element_info = None
            
            # Detect headings
            heading_match = re.match(r'^(#{1,6})\s+(.+)', line_stripped)
            if heading_match:
                level = len(heading_match.group(1))
                text = heading_match.group(2)
                element_info = {
                    'type': 'title' if level <= 2 else 'header',
                    'level': level,
                    'text': text,
                    'line': line_idx + 1,
                    'confidence': 0.9  # High confidence for clear markdown headings
                }
            
            # Detect tables
            elif '|' in line_stripped and line_stripped.count('|') >= 2:
                element_info = {
                    'type': 'table',
                    'text': line_stripped,
                    'line': line_idx + 1,
                    'confidence': 0.95
                }
            
            # Detect lists
            elif re.match(r'^\s*[-*+]\s+', line_stripped):
                element_info = {
                    'type': 'list',
                    'text': line_stripped,
                    'line': line_idx + 1,
                    'confidence': 0.9,
                    'list_type': 'bullet'
                }
            
            elif re.match(r'^\s*\d+\.\s+', line_stripped):
                element_info = {
                    'type': 'list',
                    'text': line_stripped,
                    'line': line_idx + 1,
                    'confidence': 0.9,
                    'list_type': 'numbered'
                }
            
            # Detect code blocks
            elif line_stripped.startswith('```'):
                element_info = {
                    'type': 'code',
                    'text': line_stripped,
                    'line': line_idx + 1,
                    'confidence': 0.95
                }
            
            # Detect images (markdown format)
            elif re.match(r'!\[.*\]\(.*\)', line_stripped):
                element_info = {
                    'type': 'figure',
                    'text': line_stripped,
                    'line': line_idx + 1,
                    'confidence': 0.9
                }
            
            # Regular text paragraphs
            elif len(line_stripped.split()) > 3:
                element_info = {
                    'type': 'text',
                    'text': line_stripped,
                    'line': line_idx + 1,
                    'confidence': 0.8
                }
            
            if element_info:
                page_elements.append(element_info)
                structure['element_counts'][element_info['type']] += 1
                structure['total_elements'] += 1
                
                # Collect text content
                structure['text_content'].append({
                    'text': element_info['text'],
                    'type': element_info['type'],
                    'line': element_info['line']
                })
        
        # Create a single page structure (Marker doesn't provide page-by-page breakdown)
        structure['pages'].append({
            'page_number': 1,
            'elements': page_elements,
            'element_counts': structure['element_counts'].copy()
        })
        
        # Group elements by type for easier analysis
        for element_type in structure['element_counts']:
            structure['elements_by_type'][element_type] = [
                elem for elem in page_elements 
                if elem['type'] == element_type
            ]
        
        return structure
    
    def analyze_markdown_structure(self, markdown_file_path):
        """Extract structure from markdown or text file"""
        print("📝 Analyzing markdown structure...")

        # Read file content
        with open(markdown_file_path, 'r', encoding='utf-8') as f:
            markdown_content = f.read()

        structure = {
            'headings': [],
            'paragraphs': [],
            'lists': [],
            'tables': [],
            'code_blocks': [],
            'images': [],
            'links': [],
            'element_counts': Counter()
        }

        lines = markdown_content.split('\n')

        for line_idx, line in enumerate(lines):
            line = line.strip()
            if not line:
                continue

            # Detect headings
            heading_match = re.match(r'^(#{1,6})\s+(.+)', line)
            if heading_match:
                level = len(heading_match.group(1))
                text = heading_match.group(2)
                structure['headings'].append({
                    'level': level,
                    'text': text,
                    'line': line_idx + 1
                })
                structure['element_counts']['heading'] += 1
                continue

            # Detect lists
            if re.match(r'^\s*[-*+]\s+', line):
                structure['lists'].append({
                    'type': 'bullet',
                    'text': line,
                    'line': line_idx + 1
                })
                structure['element_counts']['list'] += 1
                continue

            if re.match(r'^\s*\d+\.\s+', line):
                structure['lists'].append({
                    'type': 'numbered',
                    'text': line,
                    'line': line_idx + 1
                })
                structure['element_counts']['list'] += 1
                continue

            # Detect tables
            if '|' in line and line.count('|') >= 2:
                structure['tables'].append({
                    'text': line,
                    'line': line_idx + 1
                })
                structure['element_counts']['table'] += 1
                continue

            # Detect code blocks
            if line.startswith('```'):
                structure['code_blocks'].append({
                    'line': line_idx + 1,
                    'type': 'fenced'
                })
                structure['element_counts']['code'] += 1
                continue

            # Detect images
            if re.match(r'!\[.*\]\(.*\)', line):
                structure['images'].append({
                    'text': line,
                    'line': line_idx + 1
                })
                structure['element_counts']['image'] += 1
                continue

            # Regular paragraphs
            if len(line.split()) > 3:
                structure['paragraphs'].append({
                    'text': line,
                    'line': line_idx + 1
                })
                structure['element_counts']['text'] += 1

        self.markdown_structure = structure
        return structure
    
    def compare_structures(self):
        """Compare Marker PDF structure with markdown structure"""
        
        if not self.pdf_structure or not self.markdown_structure:
            print("❌ Need both PDF and markdown structures to compare")
            return None
        
        print("🔍 Comparing Marker PDF structure with markdown structure...")
        
        # Map Marker labels to markdown elements
        label_mapping = {
            'title': 'heading',
            'header': 'heading',
            'text': 'text',
            'list': 'list',
            'table': 'table',
            'figure': 'image',
            'code': 'code'
        }
        
        # Get PDF element counts (mapped)
        pdf_counts = Counter()
        for marker_label, count in self.pdf_structure['element_counts'].items():
            markdown_label = label_mapping.get(marker_label.lower(), marker_label.lower())
            pdf_counts[markdown_label] += count
        
        # Get markdown element counts
        md_counts = self.markdown_structure['element_counts']
        
        # Calculate comparison metrics
        comparison = {
            'element_comparison': {},
            'overall_metrics': {},
            'detailed_analysis': {}
        }
        
        # Compare each element type
        all_element_types = set(pdf_counts.keys()) | set(md_counts.keys())
        
        total_precision = 0
        total_recall = 0
        total_f1 = 0
        valid_comparisons = 0
        
        for element_type in all_element_types:
            pdf_count = pdf_counts.get(element_type, 0)
            md_count = md_counts.get(element_type, 0)
            
            # Calculate precision, recall, F1
            if pdf_count == 0 and md_count == 0:
                precision = recall = f1 = 1.0
            elif pdf_count == 0:
                precision = 0.0 if md_count > 0 else 1.0
                recall = 0.0
                f1 = 0.0
            elif md_count == 0:
                precision = 0.0
                recall = 0.0
                f1 = 0.0
            else:
                # True positives = minimum of both counts
                tp = min(pdf_count, md_count)
                precision = tp / md_count
                recall = tp / pdf_count
                f1 = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0
            
            comparison['element_comparison'][element_type] = {
                'pdf_count': pdf_count,
                'markdown_count': md_count,
                'precision': precision,
                'recall': recall,
                'f1_score': f1
            }
            
            if pdf_count > 0 or md_count > 0:  # Only count valid comparisons
                total_precision += precision
                total_recall += recall
                total_f1 += f1
                valid_comparisons += 1
        
        # Overall metrics
        if valid_comparisons > 0:
            comparison['overall_metrics'] = {
                'avg_precision': total_precision / valid_comparisons,
                'avg_recall': total_recall / valid_comparisons,
                'avg_f1_score': total_f1 / valid_comparisons,
                'total_pdf_elements': sum(pdf_counts.values()),
                'total_markdown_elements': sum(md_counts.values())
            }
        
        return comparison
    
    def print_detailed_report(self, comparison):
        """Print comprehensive comparison report"""
        
        print("\n" + "="*70)
        print("📊 MARKER vs MARKDOWN STRUCTURE COMPARISON REPORT")
        print("="*70)
        
        if not comparison:
            print("❌ No comparison data available")
            return
        
        # Overall metrics
        overall = comparison.get('overall_metrics', {})
        print(f"\n🎯 OVERALL PERFORMANCE:")
        print(f"   Average Precision: {overall.get('avg_precision', 0):.1%}")
        print(f"   Average Recall: {overall.get('avg_recall', 0):.1%}")
        print(f"   Average F1 Score: {overall.get('avg_f1_score', 0):.1%}")
        print(f"   Total PDF Elements: {overall.get('total_pdf_elements', 0)}")
        print(f"   Total Markdown Elements: {overall.get('total_markdown_elements', 0)}")
        
        # Element-by-element comparison
        print(f"\n📋 ELEMENT-BY-ELEMENT ANALYSIS:")
        print(f"{'Element Type':<15} {'PDF':<6} {'MD':<6} {'Precision':<10} {'Recall':<8} {'F1':<8}")
        print("-" * 60)
        
        for element_type, metrics in comparison['element_comparison'].items():
            print(f"{element_type:<15} "
                  f"{metrics['pdf_count']:<6} "
                  f"{metrics['markdown_count']:<6} "
                  f"{metrics['precision']:<10.1%} "
                  f"{metrics['recall']:<8.1%} "
                  f"{metrics['f1_score']:<8.1%}")
        
        # Interpretation
        avg_f1 = overall.get('avg_f1_score', 0)
        print(f"\n🎯 INTERPRETATION:")
        if avg_f1 >= 0.85:
            print("   ✅ Excellent structure preservation! Marker conversion is highly accurate.")
        elif avg_f1 >= 0.70:
            print("   ✅ Good structure preservation with minor issues.")
        elif avg_f1 >= 0.55:
            print("   ⚠️  Moderate structure preservation. Some elements may be missing.")
        elif avg_f1 >= 0.40:
            print("   ⚠️  Fair structure preservation. Consider adjusting Marker settings.")
        else:
            print("   ❌ Poor structure preservation. Check PDF quality or try different settings.")
        
        # Recommendations
        print(f"\n💡 RECOMMENDATIONS:")
        for element_type, metrics in comparison['element_comparison'].items():
            if metrics['recall'] < 0.5 and metrics['pdf_count'] > 0:
                print(f"   • Missing {element_type}s: Only {metrics['recall']:.1%} detected by Marker")
            if metrics['precision'] < 0.5 and metrics['markdown_count'] > 0:
                print(f"   • False {element_type}s: {1-metrics['precision']:.1%} incorrectly identified")
    
    def save_marker_output(self, output_dir):
        """Save Marker's output to files for inspection"""
        if not self.marker_output:
            print("❌ No Marker output to save")
            return
        
        output_path = Path(output_dir)
        output_path.mkdir(exist_ok=True)
        
        # Save markdown text
        with open(output_path / 'marker_output.md', 'w', encoding='utf-8') as f:
            f.write(self.marker_output['text'])
        
        # Save metadata as JSON
        with open(output_path / 'marker_metadata.json', 'w', encoding='utf-8') as f:
            json.dump(self.marker_output['metadata'], f, indent=2, default=str)
        
        print(f"✅ Marker output saved to {output_path}")

def complete_marker_workflow(pdf_path, markdown_path, save_output=True):
    """Complete workflow for Marker-based evaluation"""
    
    evaluator = MarkerEvaluator()
    
    # Step 1: Analyze PDF with Marker
    print("Step 1: Analyzing PDF structure with Marker...")
    pdf_structure = evaluator.analyze_pdf_with_marker(pdf_path)
    
    if not pdf_structure:
        print("❌ Failed to analyze PDF. Please check Marker installation.")
        return None
    
    # Save Marker output if requested
    if save_output:
        output_dir = Path(pdf_path).parent / "marker_output"
        evaluator.save_marker_output(output_dir)
    
    # Step 2: Analyze markdown structure
    print("\nStep 2: Analyzing markdown structure...")
    markdown_structure = evaluator.analyze_markdown_structure(markdown_path)
    
    # Step 3: Compare structures
    print("\nStep 3: Comparing structures...")
    comparison = evaluator.compare_structures()
    
    # Step 4: Generate report
    print("\nStep 4: Generating detailed report...")
    evaluator.print_detailed_report(comparison)
    
    return {
        'pdf_structure': pdf_structure,
        'markdown_structure': markdown_structure,
        'comparison': comparison,
        'evaluator': evaluator
    }

# Example usage
if __name__ == "__main__":
    pdf_path = r"C:\Users\Kaviya\Downloads\KBI-Financial-Services-Guide1.pdf"
    markdown_path = r"C:\Users\Kaviya\Desktop\docling markdown.txt"
    
    # Run complete analysis
    results = complete_marker_workflow(pdf_path, markdown_path)