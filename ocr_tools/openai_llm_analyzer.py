import json
import re
from typing import Dict, Any, List, Optional
from pathlib import Path
import sys
from openai import OpenAI

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from models.extracted import ExtractedData, ConfidenceScores, StatementPeriod, AccountSummary
from models.transaction import Transaction, TransactionType, TransactionConfidenceScores


class OpenAILLMAnalyzer:
    """
    LLM analysis tool using OpenAI models for extracting structured data from OCR results
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.tool_name = "OpenAILLMAnalyzer"
        
        # 设置OpenAI配置
        self.api_key = self.config.get('openai_api_key', '')
        self.model = self.config.get('openai_model', 'gpt-4o-mini')
        self.max_tokens = self.config.get('openai_max_tokens', 8000)
        self.temperature = self.config.get('openai_temperature', 0.1)
        
        # 初始化OpenAI客户端
        if self.api_key:
            self.client = OpenAI(api_key=self.api_key)
        else:
            self.client = None
    
    def analyze_bank_statement(self, ocr_text: str, analysis_type: str = "both") -> Dict[str, Any]:
        """
        Use OpenAI to analyze bank statement text and extract structured data
        
        Args:
            ocr_text: OCR extracted text content
            analysis_type: Type of analysis - "extracted_data", "transactions", or "both"
            
        Returns:
            Dict[str, Any]: Dictionary containing extracted_data and transactions
        """
        try:
            if not self.api_key or not self.client:
                raise ValueError("OpenAI API key not configured")
            
            result = {
                'extracted_data': None,
                'transactions': [],
                'confidence_scores': None,
                'analysis_type': analysis_type
            }
            
            if analysis_type in ["extracted_data", "both"]:
                # Analyze extracted data
                extracted_data_result = self._analyze_extracted_data(ocr_text)
                result['extracted_data'] = extracted_data_result.get('extracted_data')
                result['confidence_scores'] = extracted_data_result.get('confidence_scores')
            
            if analysis_type in ["transactions", "both"]:
                # Analyze transactions
                transactions_result = self._analyze_transactions(ocr_text)
                result['transactions'] = transactions_result.get('transactions', [])
                if not result['confidence_scores']:
                    result['confidence_scores'] = transactions_result.get('confidence_scores')
            
            return result
            
        except Exception as e:
            print(f"OpenAI LLM analysis failed: {e}")
            return {
                'extracted_data': None,
                'transactions': [],
                'confidence_scores': None,
                'error': str(e),
                'analysis_type': analysis_type
            }
    
    def _analyze_extracted_data(self, ocr_text: str) -> Dict[str, Any]:
        """
        Analyze extracted data from bank statement
        
        Args:
            ocr_text: OCR extracted text
            
        Returns:
            Dict[str, Any]: Extracted data analysis result
        """
        try:
            # Build extracted data prompt
            prompt = self._build_extracted_data_prompt(ocr_text)
            
            # Call OpenAI API
            response = self._call_openai_api(prompt)
            
            # Parse response
            result = self._parse_openai_response(response)
            
            return {
                'extracted_data': result.get('extracted_data'),
                'confidence_scores': result.get('confidence_scores')
            }
            
        except Exception as e:
            print(f"Extracted data analysis failed: {e}")
            return {
                'extracted_data': None,
                'confidence_scores': None,
                'error': str(e)
            }
    
    def _analyze_transactions(self, ocr_text: str) -> Dict[str, Any]:
        """
        Analyze transactions from bank statement
        
        Args:
            ocr_text: OCR extracted text
            
        Returns:
            Dict[str, Any]: Transactions analysis result
        """
        try:
            # Build transactions prompt
            prompt = self._build_transactions_prompt(ocr_text)
            
            # Call OpenAI API
            response = self._call_openai_api(prompt)
            
            # Parse response
            result = self._parse_openai_response(response)
            
            return {
                'transactions': result.get('transactions', []),
                'confidence_scores': result.get('confidence_scores')
            }
            
        except Exception as e:
            print(f"Transactions analysis failed: {e}")
            return {
                'transactions': [],
                'confidence_scores': None,
                'error': str(e)
            }
    
    def _build_extracted_data_prompt(self, ocr_text: str) -> str:
        """
        Build extracted data analysis prompt
        
        Args:
            ocr_text: OCR extracted text
            
        Returns:
            str: Complete prompt
        """
        prompt = f"""
You are a professional bank statement analysis expert. Please analyze the following bank statement text and extract structured information about the account and client details.

Please return the result strictly in the following JSON format without adding any additional text or explanations:

{{
  "extracted_data": {{
    "bank_name": "Bank Name",
    "bank_address": "Bank Address",
    "client_name": "Client Name", 
    "client_address": "Client Address",
    "account_number": "Account Number",
    "routing_number": "Routing Number",
    "account_type": "Account Type",
    "statement_period": {{
      "statement_start_date": "Start Date",
      "statement_end_date": "End Date", 
      "starting_year": Year,
      "ending_year": Year,
      "statement_date": "Statement Date"
    }},
    "account_summary": {{
      "starting_balance": Starting Balance,
      "ending_balance": Ending Balance,
      "transaction_counts": Number of Transactions,
      "total_charges_and_debits": Total Debits,
      "total_payments_and_credits": Total Credits,
      "total_fees": Total Fees,
      "total_interest_earned": Total Interest Earned
    }},
    "confidence_scores": {{
      "overall": Overall Confidence,
      "bank_name": Bank Name Confidence,
      "account_number": Account Number Confidence,
      "client_name": Client Name Confidence,
      "account_type": Account Type Confidence
    }}
  }},
  "confidence_scores": {{
    "overall": Overall Confidence,
    "bank_name": Bank Name Confidence,
    "account_number": Account Number Confidence,
    "client_name": Client Name Confidence,
    "account_type": Account Type Confidence
  }}
}}

Bank Statement Text:
{ocr_text}

Please analyze the above text and return the result in JSON format. If certain information cannot be extracted, please use null values. Confidence scores should range from 0.0 to 1.0.
"""
        return prompt
    
    def _build_transactions_prompt(self, ocr_text: str) -> str:
        """
        Build transactions analysis prompt
        
        Args:
            ocr_text: OCR extracted text
            
        Returns:
            str: Complete prompt
        """
        prompt = f"""
Extract ALL transaction records from this bank statement. You must extract EVERY transaction you can find in the document. Return a valid JSON with this exact structure:

{{
  "transactions": [
    {{
      "date": "MM/DD/YYYY",
      "description": "transaction description",
      "credit_amount": null or number,
      "debit_amount": null or number,
      "transaction_type": "credit" or "debit"
    }}
  ]
}}

EXTRACTION RULES:
- Look for transaction sections (Transaction History, Check Number Description, etc.)
- Extract ALL transactions from the entire document, not just the first few
- Each transaction must have date, description, and amount
- Credit = money received, Debit = money spent
- Set credit_amount for deposits/receipts, debit_amount for withdrawals/payments
- Include transactions from all pages of the statement
- Look for patterns like "2/3", "2/4", "2/5" etc. followed by descriptions and amounts
- Extract both credits (deposits) and debits (withdrawals)
- Include ACH transactions, check deposits, wire transfers, etc.
- Skip headers, totals, and summary information
- Return empty transactions array if no transactions found
- IMPORTANT: Extract EVERY transaction you can find in the document

Bank Statement:
{ocr_text}
"""
        return prompt
    
    def _call_openai_api(self, prompt: str) -> str:
        """
        Call OpenAI API
        
        Args:
            prompt: Request prompt
            
        Returns:
            str: API response
        """
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a professional bank statement analysis expert, proficient in extracting structured data."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=self.max_tokens,
                temperature=self.temperature
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            raise Exception(f"OpenAI API call failed: {e}")
    
    def _parse_openai_response(self, response: str) -> Dict[str, Any]:
        """
        Parse OpenAI response
        
        Args:
            response: OpenAI API response
            
        Returns:
            Dict[str, Any]: Parsed result
        """
        try:
            # 尝试提取JSON部分
            json_start = response.find('{')
            json_end = response.rfind('}') + 1
            
            if json_start == -1 or json_end == 0:
                raise ValueError("Could not find JSON format response")
            
            json_str = response[json_start:json_end]
            
            # 尝试修复常见的JSON格式问题
            json_str = self._fix_json_format(json_str)
            
            result = json.loads(json_str)
            
            # 验证和清理结果
            return self._validate_and_clean_result(result)
            
        except json.JSONDecodeError as e:
            print(f"JSON parsing failed: {e}")
            print(f"Response preview: {response[:1000]}...")
            
            # 尝试从部分JSON中提取transactions
            try:
                partial_result = self._extract_partial_transactions(response)
                if partial_result:
                    print("Successfully extracted partial transactions from response")
                    return partial_result
            except Exception as partial_e:
                print(f"Partial extraction also failed: {partial_e}")
            
            # 尝试更激进的JSON修复
            try:
                print("Attempting aggressive JSON repair...")
                repaired_json = self._aggressive_json_repair(response)
                result = json.loads(repaired_json)
                print("Aggressive JSON repair successful")
                return self._validate_and_clean_result(result)
            except Exception as repair_e:
                print(f"Aggressive JSON repair failed: {repair_e}")
            
            # 尝试使用正则表达式提取transactions
            try:
                print("Attempting regex-based transaction extraction...")
                regex_result = self._extract_transactions_with_regex(response)
                if regex_result:
                    print("Regex-based extraction successful")
                    return regex_result
            except Exception as regex_e:
                print(f"Regex-based extraction failed: {regex_e}")
            
            # 返回默认结构
            return self._get_default_result()
        except Exception as e:
            raise ValueError(f"Response parsing failed: {e}")
    
    def _extract_partial_transactions(self, response: str) -> Dict[str, Any]:
        """
        Extract transactions from partial JSON response
        
        Args:
            response: OpenAI response
            
        Returns:
            Dict[str, Any]: Partial result with transactions
        """
        try:
            # 查找transactions数组的开始
            transactions_start = response.find('"transactions":')
            if transactions_start == -1:
                return None
            
            # 找到transactions数组的开始位置
            array_start = response.find('[', transactions_start)
            if array_start == -1:
                return None
            
            # 找到匹配的结束括号
            bracket_count = 0
            array_end = array_start
            
            for i in range(array_start, len(response)):
                if response[i] == '[':
                    bracket_count += 1
                elif response[i] == ']':
                    bracket_count -= 1
                    if bracket_count == 0:
                        array_end = i + 1
                        break
            
            if bracket_count != 0:
                return None
            
            # 提取transactions数组
            transactions_json = response[array_start:array_end]
            
            # 尝试解析transactions
            transactions = json.loads(transactions_json)
            
            # 为每个transaction添加id和location（如果缺失）
            processed_transactions = []
            for i, transaction in enumerate(transactions):
                if isinstance(transaction, dict):
                    # 确保有id
                    if 'id' not in transaction:
                        transaction['id'] = f"tx_{i+1:03d}"
                    
                    # 确保有location
                    if 'location' not in transaction:
                        transaction['location'] = self._get_default_location()
                    
                    processed_transactions.append(transaction)
            
            return {
                'extracted_data': None,
                'transactions': processed_transactions,
                'confidence_scores': {
                    'overall': 0.8,
                    'transactions': 0.8
                }
            }
            
        except Exception as e:
            print(f"Partial extraction failed: {e}")
            return None
    
    def _get_default_location(self) -> Dict[str, Any]:
        """
        Get default location structure with null values for missing fields
        
        Returns:
            Dict[str, Any]: Default location structure
        """
        return {
            "date": None,
            "description": None,
            "credit_amount": None,
            "debit_amount": None,
            "transaction_type": None
        }
    
    def _fix_json_format(self, json_str: str) -> str:
        """
        Fix common JSON format issues
        
        Args:
            json_str: JSON string to fix
            
        Returns:
            str: Fixed JSON string
        """
        # Remove markdown code blocks
        json_str = json_str.replace('```json', '').replace('```', '')
        
        # Fix missing commas between objects
        json_str = json_str.replace('}\n{', '},\n{')
        json_str = json_str.replace('}\n  {', '},\n  {')
        json_str = json_str.replace('}\n    {', '},\n    {')
        json_str = json_str.replace('}\n      {', '},\n      {')
        
        # Remove trailing commas
        json_str = json_str.replace(',}', '}')
        json_str = json_str.replace(',]', ']')
        
        # Fix smart quotes
        json_str = json_str.replace('"', '"').replace('"', '"')
        json_str = json_str.replace(''', "'").replace(''', "'")
        
        import re
        
        # Fix missing commas after values before new lines with quotes
        json_str = re.sub(r'(\d+\.?\d*)\s*\n\s*"', r'\1,\n"', json_str)
        json_str = re.sub(r'(null)\s*\n\s*"', r'\1,\n"', json_str)
        json_str = re.sub(r'(true)\s*\n\s*"', r'\1,\n"', json_str)
        json_str = re.sub(r'(false)\s*\n\s*"', r'\1,\n"', json_str)
        json_str = re.sub(r'(\d+\.?\d*)\s*\n\s*{', r'\1,\n{', json_str)
        
        # Fix missing commas after values before new lines with braces
        json_str = re.sub(r'(\d+\.?\d*)\s*\n\s*{', r'\1,\n{', json_str)
        json_str = re.sub(r'(null)\s*\n\s*{', r'\1,\n{', json_str)
        json_str = re.sub(r'(true)\s*\n\s*{', r'\1,\n{', json_str)
        json_str = re.sub(r'(false)\s*\n\s*{', r'\1,\n{', json_str)
        
        # Fix missing commas after values before new lines with brackets
        json_str = re.sub(r'(\d+\.?\d*)\s*\n\s*\[', r'\1,\n[', json_str)
        json_str = re.sub(r'(null)\s*\n\s*\[', r'\1,\n[', json_str)
        json_str = re.sub(r'(true)\s*\n\s*\[', r'\1,\n[', json_str)
        json_str = re.sub(r'(false)\s*\n\s*\[', r'\1,\n[', json_str)
        
        # Fix missing commas after closing braces/brackets
        json_str = re.sub(r'}\s*\n\s*"', r'},\n"', json_str)
        json_str = re.sub(r'\]\s*\n\s*"', r'],\n"', json_str)
        
        # Fix missing commas after values before closing braces
        json_str = re.sub(r'(\d+\.?\d*)\s*}\s*"', r'\1},\n"', json_str)
        json_str = re.sub(r'(null)\s*}\s*"', r'\1},\n"', json_str)
        json_str = re.sub(r'(true)\s*}\s*"', r'\1},\n"', json_str)
        json_str = re.sub(r'(false)\s*}\s*"', r'\1},\n"', json_str)
        
        # Fix missing commas after values before closing brackets
        json_str = re.sub(r'(\d+\.?\d*)\s*\]\s*"', r'\1],\n"', json_str)
        json_str = re.sub(r'(null)\s*\]\s*"', r'\1],\n"', json_str)
        json_str = re.sub(r'(true)\s*\]\s*"', r'\1],\n"', json_str)
        json_str = re.sub(r'(false)\s*\]\s*"', r'\1],\n"', json_str)
        
        # Fix missing commas in arrays
        json_str = re.sub(r'(\d+\.?\d*)\s*\]\s*{', r'\1],\n{', json_str)
        json_str = re.sub(r'(null)\s*\]\s*{', r'\1],\n{', json_str)
        json_str = re.sub(r'(true)\s*\]\s*{', r'\1],\n{', json_str)
        json_str = re.sub(r'(false)\s*\]\s*{', r'\1],\n{', json_str)
        
        return json_str.strip()
    
    def _aggressive_json_repair(self, response: str) -> str:
        """
        More aggressive JSON repair for complex malformed responses
        
        Args:
            response: Raw OpenAI response
            
        Returns:
            str: Repaired JSON string
        """
        # Find the start and end of JSON
        json_start = response.find('{')
        json_end = response.rfind('}') + 1
        
        if json_start == -1 or json_end == 0:
            raise ValueError("Could not find JSON structure")
        
        json_str = response[json_start:json_end]
        
        # Remove all newlines and extra spaces
        json_str = re.sub(r'\s+', ' ', json_str)
        
        # Fix common issues
        json_str = json_str.replace('},]', '}]')
        json_str = json_str.replace(',]', ']')
        json_str = json_str.replace(',}', '}')
        
        # Fix missing quotes around keys
        json_str = re.sub(r'([{,])\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*:', r'\1"\2":', json_str)
        
        # Fix missing quotes around string values
        json_str = re.sub(r':\s*([a-zA-Z][a-zA-Z0-9\s\-_\.]+)(?=\s*[,}])', r': "\1"', json_str)
        
        # Fix boolean and null values
        json_str = re.sub(r':\s*true(?=\s*[,}])', r': true', json_str)
        json_str = re.sub(r':\s*false(?=\s*[,}])', r': false', json_str)
        json_str = re.sub(r':\s*null(?=\s*[,}])', r': null', json_str)
        
        # Fix numeric values
        json_str = re.sub(r':\s*(\d+\.?\d*)(?=\s*[,}])', r': \1', json_str)
        
        # Remove any trailing commas
        json_str = re.sub(r',(\s*[}\]])', r'\1', json_str)
        
        return json_str.strip()
    
    def _get_default_result(self) -> Dict[str, Any]:
        """
        Get default result structure when parsing fails
        
        Returns:
            Dict[str, Any]: Default result structure
        """
        return {
            'extracted_data': None,
            'transactions': [],
            'confidence_scores': None
        }
    
    def _validate_and_clean_result(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate and clean result
        
        Args:
            result: Original result
            
        Returns:
            Dict[str, Any]: Cleaned result
        """
        # Ensure necessary fields exist
        if 'extracted_data' not in result:
            result['extracted_data'] = None
        
        if 'transactions' not in result:
            result['transactions'] = []
        
        if 'confidence_scores' not in result:
            result['confidence_scores'] = None
        
        # Validate transaction record format
        if isinstance(result['transactions'], list):
            for transaction in result['transactions']:
                if not isinstance(transaction, dict):
                    continue
                
                # Ensure transaction type is correct
                if 'transaction_type' in transaction:
                    if transaction['transaction_type'] not in ['credit', 'debit']:
                        transaction['transaction_type'] = 'credit'  # Default value
        
        return result 
    
    def _extract_transactions_with_regex(self, response: str) -> Dict[str, Any]:
        """
        Extract transactions using regex patterns when JSON parsing fails
        
        Args:
            response: OpenAI response
            
        Returns:
            Dict[str, Any]: Extracted transactions
        """
        try:
            import re
            
            # 查找transactions数组的开始和结束
            transactions_pattern = r'"transactions":\s*\[(.*?)\]'
            match = re.search(transactions_pattern, response, re.DOTALL)
            
            if not match:
                return None
            
            transactions_text = match.group(1)
            
            # 提取每个transaction对象
            transaction_pattern = r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}'
            transaction_matches = re.findall(transaction_pattern, transactions_text)
            
            transactions = []
            for i, transaction_text in enumerate(transaction_matches):
                try:
                    # 提取各个字段
                    id_match = re.search(r'"id":\s*"([^"]+)"', transaction_text)
                    date_match = re.search(r'"date":\s*"([^"]+)"', transaction_text)
                    description_match = re.search(r'"description":\s*"([^"]+)"', transaction_text)
                    credit_match = re.search(r'"credit_amount":\s*([^,}]+)', transaction_text)
                    debit_match = re.search(r'"debit_amount":\s*([^,}]+)', transaction_text)
                    type_match = re.search(r'"transaction_type":\s*"([^"]+)"', transaction_text)
                    
                    if id_match and date_match and description_match:
                        transaction = {
                            'id': id_match.group(1),
                            'date': date_match.group(1),
                            'description': description_match.group(1),
                            'credit_amount': self._parse_amount(credit_match.group(1)) if credit_match else None,
                            'debit_amount': self._parse_amount(debit_match.group(1)) if debit_match else None,
                            'transaction_type': type_match.group(1) if type_match else 'credit',
                            'confidence_scores': {
                                'date': 0.8,
                                'description': 0.8,
                                'credit_amount': 0.8,
                                'debit_amount': 0.8,
                                'transaction_type': 0.8
                            },
                            'reference_number': None,
                            'check_number': None
                        }
                        transactions.append(transaction)
                except Exception as e:
                    print(f"Failed to parse transaction {i}: {e}")
                    continue
            
            if transactions:
                return {
                    'extracted_data': None,
                    'transactions': transactions,
                    'confidence_scores': {
                        'overall': 0.7,
                        'transactions': 0.7
                    }
                }
            
            return None
            
        except Exception as e:
            print(f"Regex extraction failed: {e}")
            return None
    
    def _parse_amount(self, amount_str: str):
        """
        Parse amount string to number or null
        
        Args:
            amount_str: Amount string
            
        Returns:
            float or None: Parsed amount
        """
        try:
            amount_str = amount_str.strip()
            if amount_str.lower() == 'null':
                return None
            return float(amount_str)
        except:
            return None 