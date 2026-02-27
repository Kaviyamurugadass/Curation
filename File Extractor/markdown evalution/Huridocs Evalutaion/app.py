# pip install requests matplotlib numpy
import requests
import json
import re
from collections import Counter
import matplotlib.pyplot as plt
import numpy as np

class HuridocsEvaluator:
    """Complete workflow for PDF structure evaluation using HURIDOCS"""
    
    def __init__(self, huridocs_url="http://localhost:5060"):
        self.huridocs_url = huridocs_url
        self.pdf_structure = None
        self.markdown_structure = None
    
    def setup_huridocs(self):
        """Instructions and check for HURIDOCS setup"""
        print("🐳 HURIDOCS Setup Instructions:")
        print("1. Install Docker if not already installed")
        print("2. Run: docker pull huridocs/pdf-document-layout-analysis")
        print("3. Start: docker run -p 5000:5000 huridocs/pdf-document-layout-analysis")
        print("4. Wait for 'Running on http://0.0.0.0:5000' message")
        print("5. The service will be available at http://localhost:5000")
        print("\n⚠️  Note: First run may take time to download the Docker image (~2GB)")
        
        # Test if HURIDOCS is running
        try:
            response = requests.get(f"{self.huridocs_url}/", timeout=5)
            if response.status_code == 200:
                print("✅ HURIDOCS is running and ready!")
                return True
            else:
                print("❌ HURIDOCS is not responding correctly")
                return False
        except Exception as e:
            print(f"❌ HURIDOCS is not running. Error: {e}")
            print("Please start the Docker container first.")
            return False
    
    def analyze_pdf_with_huridocs(self, pdf_path):
        """Send PDF to HURIDOCS and get layout analysis"""
        
        if not self.setup_huridocs():
            return None
        
        print(f"📄 Analyzing PDF: {pdf_path}")
        
        try:
            # Send PDF to HURIDOCS
            with open(pdf_path, 'rb') as pdf_file:
                files = {'file': ('document.pdf', pdf_file, 'application/pdf')}
                
                print("🔄 Sending PDF to HURIDOCS for analysis...")
                response = requests.post(
                    f"{self.huridocs_url}/analyze_pdf", 
                    files=files,
                    timeout=60  # Give it time to process
                )
            
            if response.status_code == 200:
                huridocs_result = response.json()
                print("✅ HURIDOCS analysis completed!")
                
                # Process the results
                self.pdf_structure = self.process_huridocs_output(huridocs_result)
                return self.pdf_structure
            
            else:
                print(f"❌ HURIDOCS API error: {response.status_code}")
                print(f"Response: {response.text}")
                return None
                
        except Exception as e:
            print(f"❌ Error during HURIDOCS analysis: {e}")
            return None
    
    def process_huridocs_output(self, huridocs_result):
        """Process HURIDOCS JSON output into structured format"""
        
        structure = {
            'pages': [],
            'total_elements': 0,
            'element_counts': Counter(),
            'elements_by_type': {},
            'text_content': []
        }
        
        # HURIDOCS typically returns predictions for each page
        if 'predictions' in huridocs_result:
            for page_idx, page_data in enumerate(huridocs_result['predictions']):
                page_structure = {
                    'page_number': page_idx + 1,
                    'elements': [],
                    'element_counts': Counter()
                }
                
                # Process each detected element
                for element in page_data:
                    element_info = {
                        'type': element.get('label', 'unknown'),
                        'confidence': element.get('confidence', 0),
                        'bbox': element.get('bbox', []),
                        'text': element.get('text', ''),
                        'coordinates': {
                            'x': element.get('bbox', [0])[0] if element.get('bbox') else 0,
                            'y': element.get('bbox', [0, 0])[1] if len(element.get('bbox', [])) > 1 else 0,
                            'width': element.get('bbox', [0, 0, 0])[2] if len(element.get('bbox', [])) > 2 else 0,
                            'height': element.get('bbox', [0, 0, 0, 0])[3] if len(element.get('bbox', [])) > 3 else 0
                        }
                    }
                    
                    page_structure['elements'].append(element_info)
                    page_structure['element_counts'][element_info['type']] += 1
                    structure['element_counts'][element_info['type']] += 1
                    structure['total_elements'] += 1
                    
                    # Collect text content
                    if element_info['text']:
                        structure['text_content'].append({
                            'text': element_info['text'],
                            'type': element_info['type'],
                            'page': page_idx + 1
                        })
                
                structure['pages'].append(page_structure)
        
        # Group elements by type for easier analysis
        for element_type in structure['element_counts']:
            structure['elements_by_type'][element_type] = [
                elem for page in structure['pages'] 
                for elem in page['elements'] 
                if elem['type'] == element_type
            ]
        
        return structure
    
    def analyze_markdown_structure(self, markdown_file_path):
        """Extract structure from markdown or text file"""
        print("📝 Analyzing markdown structure...")

        # Read file content
        with open(markdown_file_path, 'r', encoding='utf-8') as f:
            markdown_path = f.read()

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

        lines = markdown_path.split('\n')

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
        """Compare HURIDOCS PDF structure with markdown structure"""
        
        if not self.pdf_structure or not self.markdown_structure:
            print("❌ Need both PDF and markdown structures to compare")
            return None
        
        print("🔍 Comparing PDF and markdown structures...")
        
        # Map HURIDOCS labels to markdown elements
        label_mapping = {
            'title': 'heading',
            'text': 'text',
            'list': 'list',
            'table': 'table',
            'figure': 'image',
            'header': 'heading',
            'footer': 'text'
        }
        
        # Get PDF element counts (mapped)
        pdf_counts = Counter()
        for huridocs_label, count in self.pdf_structure['element_counts'].items():
            markdown_label = label_mapping.get(huridocs_label.lower(), huridocs_label.lower())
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
        print("📊 HURIDOCS vs MARKDOWN STRUCTURE COMPARISON REPORT")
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
            print("   ✅ Excellent structure preservation! Your conversion is highly accurate.")
        elif avg_f1 >= 0.70:
            print("   ✅ Good structure preservation with minor issues.")
        elif avg_f1 >= 0.55:
            print("   ⚠️  Moderate structure preservation. Some elements may be missing.")
        elif avg_f1 >= 0.40:
            print("   ⚠️  Fair structure preservation. Consider trying a different library.")
        else:
            print("   ❌ Poor structure preservation. This conversion method may not be suitable.")
        
        # Recommendations
        print(f"\n💡 RECOMMENDATIONS:")
        for element_type, metrics in comparison['element_comparison'].items():
            if metrics['recall'] < 0.5 and metrics['pdf_count'] > 0:
                print(f"   • Missing {element_type}s: Only {metrics['recall']:.1%} detected")
            if metrics['precision'] < 0.5 and metrics['markdown_count'] > 0:
                print(f"   • False {element_type}s: {1-metrics['precision']:.1%} incorrectly identified")

def complete_huridocs_workflow(pdf_path, markdown_path):
    """Complete workflow for HURIDOCS-based evaluation"""
    
    evaluator = HuridocsEvaluator()
    
    # Step 1: Analyze PDF with HURIDOCS
    print("Step 1: Analyzing PDF structure with HURIDOCS...")
    pdf_structure = evaluator.analyze_pdf_with_huridocs(pdf_path)
    
    if not pdf_structure:
        print("❌ Failed to analyze PDF. Please check HURIDOCS setup.")
        return None
    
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

pdf_path = r"C:\Users\Kaviya\Downloads\KBI-Financial-Services-Guide1.pdf"
markdown_path= r"C:\Users\Kaviya\Desktop\docling markdown.txt"

# Run complete analysis
results = complete_huridocs_workflow(pdf_path, markdown_path)