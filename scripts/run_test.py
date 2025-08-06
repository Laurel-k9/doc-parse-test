#!/usr/bin/env python3
"""
Document parsing tool test script
Test the effectiveness of different OCR tools
"""

import os
import sys
import json
import time
from pathlib import Path
from typing import List, Dict, Any

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from ocr_tools.openparse_tool import OpenParseOCR
from ocr_tools.llm_analyzer import LLMAnalyzer
from ocr_tools.openai_llm_analyzer import OpenAILLMAnalyzer
from config.settings import OCRConfig

class DocumentParseTester:
    """
    Document parsing tester
    """
    
    def __init__(self, config: OCRConfig = None):
        self.config = config or OCRConfig()
        self.input_dir = Path(self.config.input_dir)
        self.output_dir = Path(self.config.output_dir)
        
        # Ensure output directory exists
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Create dedicated directories to save extracted data
        self.text_content_dir = self.output_dir / "text_content"
        self.extracted_data_dir = self.output_dir / "extracted_data"
        self.transactions_data_dir = self.output_dir / "transactions_data"
        self.transactions_values_dir = self.output_dir / "transactions_values"
        self.text_content_dir.mkdir(parents=True, exist_ok=True)
        self.extracted_data_dir.mkdir(parents=True, exist_ok=True)
        self.transactions_data_dir.mkdir(parents=True, exist_ok=True)
        self.transactions_values_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize OCR tools
        self.ocr_tools = {
            'openparse': OpenParseOCR({
                'delete_images': self.config.openparse_delete_images,
                'parser_config': self.config.openparse_parser_config
            })
        }
        
        # Initialize LLM analyzer
        # Prioritize OpenAI if API key is configured
        if self.config.openai_api_key:
            print("Using OpenAI LLM Analyzer")
            self.llm_analyzer = OpenAILLMAnalyzer({
                'openai_api_key': self.config.openai_api_key,
                'openai_model': self.config.openai_model,
                'openai_max_tokens': self.config.openai_max_tokens,
                'openai_temperature': self.config.openai_temperature
            })
        else:
            print("Using Local LLM Analyzer")
            self.llm_analyzer = LLMAnalyzer()
    
    def get_test_files(self) -> List[Path]:
        """
        Get test file list
        
        Returns:
            List[Path]: List of test file paths
        """
        if not self.input_dir.exists():
            print(f"Input directory does not exist: {self.input_dir}")
            return []
        
        test_files = []
        for file_path in self.input_dir.rglob('*'):
            if file_path.is_file():
                # Check if file format is supported
                file_ext = file_path.suffix.lower()
                if file_ext in self.config.supported_formats:
                    test_files.append(file_path)
        
        return test_files
    
    def run_single_test(self, tool_name: str, file_path: Path) -> Dict[str, Any]:
        """
        Run single test
        
        Args:
            tool_name: Tool name
            file_path: File path
            
        Returns:
            Dict[str, Any]: Test result
        """
        print(f"Testing {tool_name} on file: {file_path.name}")
        
        try:
            # Get OCR tool
            ocr_tool = self.ocr_tools.get(tool_name)
            if not ocr_tool:
                raise ValueError(f"OCR tool not found: {tool_name}")
            
            # Perform text extraction
            result = ocr_tool.extract_text(str(file_path))
            
            # Save OCR results to text_content directory
            output_file = self.text_content_dir / f"{file_path.stem}_{tool_name}_result.json"
            result.save_to_file(str(output_file))
            
            # If OCR is successful, perform LLM analysis
            llm_analysis = None
            extracted_data_file = None
            transactions_data_file = None
            
            if result.error is None and result.text:
                print(f"   Performing LLM analysis ({self.config.openai_analysis_type})...")
                llm_analysis = self.llm_analyzer.analyze_bank_statement(
                    result.text, 
                    analysis_type=self.config.openai_analysis_type
                )
                
                # Save LLM analysis results to text_content directory
                llm_output_file = self.text_content_dir / f"{file_path.stem}_{tool_name}_llm_analysis.json"
                with open(llm_output_file, 'w', encoding='utf-8') as f:
                    json.dump(llm_analysis, f, ensure_ascii=False, indent=2)
                
                # Save extracted_data and transactions_data separately
                if llm_analysis:
                    # Save extracted_data
                    if llm_analysis.get('extracted_data'):
                        extracted_data_file = self.extracted_data_dir / f"{file_path.stem}_{tool_name}_extracted_data.json"
                        with open(extracted_data_file, 'w', encoding='utf-8') as f:
                            json.dump(llm_analysis['extracted_data'], f, ensure_ascii=False, indent=2)
                        print(f"   Extracted data saved to: {extracted_data_file}")

                    # Save transactions_data
                    if llm_analysis.get('transactions'):
                        transactions_data_file = self.transactions_data_dir / f"{file_path.stem}_{tool_name}_transactions.json"
                        with open(transactions_data_file, 'w', encoding='utf-8') as f:
                            json.dump(llm_analysis['transactions'], f, ensure_ascii=False, indent=2)
                        print(f"   Transactions data saved to: {transactions_data_file}")
                        
                        # Save transaction values separately (without location info)
                        transactions_values = []
                        for transaction in llm_analysis['transactions']:
                            if isinstance(transaction, dict):
                                # Create value-only version (without location)
                                value_only = {
                                    'id': transaction.get('id'),
                                    'date': transaction.get('date'),
                                    'description': transaction.get('description'),
                                    'credit_amount': transaction.get('credit_amount'),
                                    'debit_amount': transaction.get('debit_amount'),
                                    'transaction_type': transaction.get('transaction_type'),
                                    'confidence_scores': transaction.get('confidence_scores'),
                                    'reference_number': transaction.get('reference_number'),
                                    'check_number': transaction.get('check_number')
                                }
                                transactions_values.append(value_only)
                        
                        if transactions_values:
                            transactions_values_file = self.transactions_values_dir / f"{file_path.stem}_{tool_name}_transactions_values.json"
                            with open(transactions_values_file, 'w', encoding='utf-8') as f:
                                json.dump(transactions_values, f, ensure_ascii=False, indent=2)
                            print(f"   Transaction values saved to: {transactions_values_file}")
                        

                
                # 如果LLM分析失败或返回空结果，但有现有的transactions数据，尝试处理它们
                if (not llm_analysis or not llm_analysis.get('transactions')) and self.config.openai_analysis_type == "transactions":
                    # 检查是否有现有的transactions数据文件（在text_content目录中）
                    existing_transactions_file = self.text_content_dir / f"{file_path.stem}_{tool_name}_transactions.json"
                    if existing_transactions_file.exists():
                        try:
                            with open(existing_transactions_file, 'r', encoding='utf-8') as f:
                                existing_transactions = json.load(f)
                            
                            if existing_transactions and isinstance(existing_transactions, list):
                                print(f"   Processing existing transactions data...")
                                
                                # 为现有数据添加id和location
                                processed_transactions = []
                                for i, transaction in enumerate(existing_transactions):
                                    if isinstance(transaction, dict):
                                        # 添加id
                                        if 'id' not in transaction:
                                            transaction['id'] = f"tx_{i+1:03d}"
                                        

                                        
                                        processed_transactions.append(transaction)
                                
                                # 更新transactions_data文件（保存到text_content目录）
                                updated_transactions_file = self.text_content_dir / f"{file_path.stem}_{tool_name}_transactions.json"
                                with open(updated_transactions_file, 'w', encoding='utf-8') as f:
                                    json.dump(processed_transactions, f, ensure_ascii=False, indent=2)
                                print(f"   Updated transactions data with IDs")
                                
                                # 保存transaction values
                                transactions_values = []
                                for transaction in processed_transactions:
                                    value_only = {
                                        'id': transaction.get('id'),
                                        'date': transaction.get('date'),
                                        'description': transaction.get('description'),
                                        'credit_amount': transaction.get('credit_amount'),
                                        'debit_amount': transaction.get('debit_amount'),
                                        'transaction_type': transaction.get('transaction_type'),
                                        'confidence_scores': transaction.get('confidence_scores'),
                                        'reference_number': transaction.get('reference_number'),
                                        'check_number': transaction.get('check_number')
                                    }
                                    transactions_values.append(value_only)
                                
                                if transactions_values:
                                    transactions_values_file = self.transactions_values_dir / f"{file_path.stem}_{tool_name}_transactions_values.json"
                                    with open(transactions_values_file, 'w', encoding='utf-8') as f:
                                        json.dump(transactions_values, f, ensure_ascii=False, indent=2)
                                    print(f"   Transaction values saved to: {transactions_values_file}")
                                

                                        
                        except Exception as e:
                            print(f"   Error processing existing transactions: {e}")
                
                print(f"  LLM analysis complete, results saved to: {llm_output_file}")
            
            # Return test result summary
            return {
                'tool_name': tool_name,
                'file_name': file_path.name,
                'success': result.error is None,
                'text_length': len(result.text),
                'confidence': result.confidence,
                'processing_time': result.processing_time,
                'error': result.error,
                'output_file': str(output_file),
                'llm_analysis_file': str(llm_output_file) if llm_analysis else None,
                'extracted_data_file': str(extracted_data_file) if extracted_data_file else None,
                'transactions_data_file': str(transactions_data_file) if transactions_data_file else None,
                'extracted_data_count': 1 if llm_analysis and llm_analysis.get('extracted_data') else 0,
                'transaction_count': len(llm_analysis.get('transactions', [])) if llm_analysis else 0
            }
            
        except Exception as e:
            print(f"Test failed: {e}")
            return {
                'tool_name': tool_name,
                'file_name': file_path.name,
                'success': False,
                'error': str(e)
            }
    
    def run_all_tests(self) -> Dict[str, Any]:
        """
        Run all tests
        
        Returns:
            Dict[str, Any]: Test result summary
        """
        print("Starting document parsing tests...")
        
        # Get test files
        test_files = self.get_test_files()
        if not test_files:
            print("No test files found")
            return {}
        
        print(f"Found {len(test_files)} test files")
        
        # Run tests
        results = []
        for file_path in test_files:
            for tool_name in self.ocr_tools.keys():
                result = self.run_single_test(tool_name, file_path)
                results.append(result)
        
        # Generate test report
        report = self.generate_report(results)
        
        # Save test report
        report_file = self.output_dir / f"test_report_{int(time.time())}.json"
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        
        print(f"Tests complete, report saved to: {report_file}")
        return report
    
    def generate_report(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Generate test report
        
        Args:
            results: Test result list
            
        Returns:
            Dict[str, Any]: Test report
        """
        # Group statistics by tool
        tool_stats = {}
        for result in results:
            tool_name = result['tool_name']
            if tool_name not in tool_stats:
                tool_stats[tool_name] = {
                    'total_tests': 0,
                    'successful_tests': 0,
                    'failed_tests': 0,
                    'total_processing_time': 0.0,
                    'total_text_length': 0,
                    'avg_confidence': 0.0,
                    'total_extracted_data': 0,
                    'total_transactions': 0,
                    'errors': []
                }
            
            stats = tool_stats[tool_name]
            stats['total_tests'] += 1
            
            if result['success']:
                stats['successful_tests'] += 1
                stats['total_processing_time'] += result.get('processing_time', 0)
                stats['total_text_length'] += result.get('text_length', 0)
                stats['avg_confidence'] += result.get('confidence', 0)
                stats['total_extracted_data'] += result.get('extracted_data_count', 0)
                stats['total_transactions'] += result.get('transaction_count', 0)
            else:
                stats['failed_tests'] += 1
                if 'error' in result:
                    stats['errors'].append({
                        'file': result['file_name'],
                        'error': result['error']
                    })
        
        # Calculate averages
        for tool_name, stats in tool_stats.items():
            if stats['successful_tests'] > 0:
                stats['avg_processing_time'] = stats['total_processing_time'] / stats['successful_tests']
                stats['avg_text_length'] = stats['total_text_length'] / stats['successful_tests']
                stats['avg_confidence'] = stats['avg_confidence'] / stats['successful_tests']
                stats['avg_extracted_data'] = stats['total_extracted_data'] / stats['successful_tests']
                stats['avg_transactions'] = stats['total_transactions'] / stats['successful_tests']
            else:
                stats['avg_processing_time'] = 0
                stats['avg_text_length'] = 0
                stats['avg_confidence'] = 0
                stats['avg_extracted_data'] = 0
                stats['avg_transactions'] = 0
        
        return {
            'timestamp': time.time(),
            'total_files_tested': len(set(r['file_name'] for r in results)),
            'total_tests': len(results),
            'tool_statistics': tool_stats,
            'detailed_results': results
        }
    
    def print_summary(self, report: Dict[str, Any]):
        """
        Print test summary
        
        Args:
            report: Test report
        """
        print("\n" + "="*50)
        print("Test Summary")
        print("="*50)
        
        for tool_name, stats in report['tool_statistics'].items():
            print(f"\nTool: {tool_name}")
            print(f"  Total Tests: {stats['total_tests']}")
            print(f"  Successful: {stats['successful_tests']}")
            print(f"  Failed: {stats['failed_tests']}")
            print(f"  Success Rate: {stats['successful_tests']/stats['total_tests']*100:.1f}%")
            print(f"  Average Processing Time: {stats['avg_processing_time']:.3f} seconds")
            print(f"  Average Text Length: {stats['avg_text_length']:.0f} characters")
            print(f"  Average Confidence: {stats['avg_confidence']:.3f}")
            print(f"  Extracted Data Records: {stats['total_extracted_data']} records")
            print(f"  Extracted Transaction Records: {stats['total_transactions']} records")
            
            if stats['errors']:
                print("  Error Details:")
                for error in stats['errors']:
                    print(f"    {error['file']}: {error['error']}")

def main():
    """
    Main function
    """
    # Load configuration from environment variables
    config = OCRConfig.from_env()
    
    # Create tester
    tester = DocumentParseTester(config)
    
    # Run tests
    report = tester.run_all_tests()
    
    # Print summary
    if report:
        tester.print_summary(report)
    else:
        print("No test results")

if __name__ == "__main__":
    main()
