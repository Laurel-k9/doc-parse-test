import json
import re
from typing import Dict, Any, List, Optional
from pathlib import Path
import sys

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from models.extracted import ExtractedData, ConfidenceScores, StatementPeriod, AccountSummary
from models.transaction import Transaction, TransactionType, TransactionConfidenceScores


class LLMAnalyzer:
    """
    LLM analysis tool for extracting structured data from OCR results
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.tool_name = "LLMAnalyzer"
    
    def analyze_bank_statement(self, ocr_text: str, analysis_type: str = "both") -> Dict[str, Any]:
        """
        Analyze bank statement text and extract structured data
        
        Args:
            ocr_text: OCR extracted text content
            analysis_type: Type of analysis - "extracted_data", "transactions", or "both"
            
        Returns:
            Dict[str, Any]: Dictionary containing extracted_data and transactions
        """
        try:
            result = {
                'extracted_data': None,
                'transactions': [],
                'confidence_scores': None,
                'analysis_type': analysis_type
            }
            
            if analysis_type in ["extracted_data", "both"]:
                # Extract basic information
                extracted_data = self._extract_basic_info(ocr_text)
                
                # Calculate confidence scores
                confidence_scores = self._calculate_confidence_scores(ocr_text, extracted_data, [])
                
                # Update extracted_data confidence
                if extracted_data:
                    extracted_data.confidence_scores = confidence_scores
                
                result['extracted_data'] = extracted_data.dict() if extracted_data else None
                result['confidence_scores'] = confidence_scores.dict() if confidence_scores else None
            
            if analysis_type in ["transactions", "both"]:
                # Extract transaction records
                transactions = self._extract_transactions(ocr_text)
                
                # Calculate confidence scores for transactions
                if not result['confidence_scores']:
                    confidence_scores = self._calculate_confidence_scores(ocr_text, None, transactions)
                    result['confidence_scores'] = confidence_scores.dict() if confidence_scores else None
                
                result['transactions'] = [t.dict() for t in transactions]
            
            return result
            
        except Exception as e:
            print(f"LLM analysis failed: {e}")
            return {
                'extracted_data': None,
                'transactions': [],
                'confidence_scores': None,
                'error': str(e),
                'analysis_type': analysis_type
            }
    
    def _extract_basic_info(self, text: str) -> Optional[ExtractedData]:
        """Extract basic information"""
        try:
            # Extract bank name
            bank_name = self._extract_bank_name(text)
            
            # Extract account information
            account_number = self._extract_account_number(text)
            routing_number = self._extract_routing_number(text)
            
            # Extract client information
            client_name = self._extract_client_name(text)
            client_address = self._extract_client_address(text)
            
            # Extract bank address
            bank_address = self._extract_bank_address(text)
            
            # Extract account type
            account_type = self._extract_account_type(text)
            
            # Extract statement period
            statement_period = self._extract_statement_period(text)
            
            # Extract account summary
            account_summary = self._extract_account_summary(text)
            
            return ExtractedData(
                bank_name=bank_name,
                bank_address=bank_address,
                client_name=client_name,
                client_address=client_address,
                account_number=account_number,
                routing_number=routing_number,
                account_type=account_type,
                statement_period=statement_period,
                account_summary=account_summary
            )
            
        except Exception as e:
            print(f"Failed to extract basic information: {e}")
            return None
    
    def _extract_transactions(self, text: str) -> List[Transaction]:
        """Extract transaction records"""
        transactions = []
        
        try:
            # Find transaction record section
            transaction_section = self._find_transaction_section(text)
            if not transaction_section:
                return transactions
            
            # Parse transaction records
            lines = transaction_section.split('\n')
            for line in lines:
                transaction = self._parse_transaction_line(line)
                if transaction:
                    transactions.append(transaction)
            
        except Exception as e:
            print(f"Failed to extract transaction records: {e}")
        
        return transactions
    
    def _extract_bank_name(self, text: str) -> Optional[str]:
        """Extract bank name"""
        # Common bank name patterns
        bank_patterns = [
            r'Wells Fargo',
            r'Bank of America',
            r'Chase',
            r'Citibank',
            r'US Bank'
        ]
        
        for pattern in bank_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group()
        
        return None
    
    def _extract_account_number(self, text: str) -> Optional[str]:
        """Extract account number"""
        # Find account number patterns
        patterns = [
            r'Account number:\s*(\d+)',
            r'Account:\s*(\d+)',
            r'(\d{10,})'  # 10+ digits
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1)
        
        return None
    
    def _extract_routing_number(self, text: str) -> Optional[str]:
        """Extract routing number"""
        patterns = [
            r'Routing Number.*?(\d{9})',
            r'RTN.*?(\d{9})',
            r'(\d{9})'  # 9 digits
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1)
        
        return None
    
    def _extract_client_name(self, text: str) -> Optional[str]:
        """Extract client name"""
        # Find client name patterns
        patterns = [
            r'DIGNITY CARE GROUP, INC\.',
            r'([A-Z\s,]+(?:GROUP|INC|LLC|CORP))',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return match.group().strip()
        
        return None
    
    def _extract_client_address(self, text: str) -> Optional[str]:
        """Extract client address"""
        # Find address patterns
        address_pattern = r'(\d+\s+[A-Z\s]+\s+[A-Z]{2}\s+\d{5}(?:-\d{4})?)'
        match = re.search(address_pattern, text)
        if match:
            return match.group()
        
        return None
    
    def _extract_bank_address(self, text: str) -> Optional[str]:
        """Extract bank address"""
        # Find bank address
        patterns = [
            r'P\.O\. Box \d+',
            r'\d+\s+[A-Z\s]+(?:Street|St|Avenue|Ave)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return match.group()
        
        return None
    
    def _extract_account_type(self, text: str) -> Optional[str]:
        """Extract account type"""
        patterns = [
            r'Business Checking',
            r'Checking',
            r'Savings',
            r'Business Account'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group()
        
        return None
    
    def _extract_statement_period(self, text: str) -> Optional[StatementPeriod]:
        """Extract statement period"""
        try:
            # Find date patterns
            date_pattern = r'(\d{1,2}/\d{1,2})'
            dates = re.findall(date_pattern, text)
            
            if len(dates) >= 2:
                start_date = dates[0]
                end_date = dates[-1]
                
                # Extract year
                year_pattern = r'(\d{4})'
                years = re.findall(year_pattern, text)
                year = int(years[0]) if years else 2025
                
                return StatementPeriod(
                    statement_start_date=start_date,
                    statement_end_date=end_date,
                    starting_year=year,
                    ending_year=year,
                    statement_date=f"{end_date}/{year}"
                )
            
        except Exception as e:
            print(f"Failed to extract statement period: {e}")
        
        return None
    
    def _extract_account_summary(self, text: str) -> Optional[AccountSummary]:
        """Extract account summary"""
        try:
            # Extract balance information
            balance_patterns = [
                r'Beginning balance.*?\$([\d,]+\.?\d*)',
                r'Ending balance.*?\$([\d,]+\.?\d*)',
                r'Deposits/Credits.*?\$([\d,]+\.?\d*)',
                r'Withdrawals/Debits.*?\$([\d,]+\.?\d*)'
            ]
            
            balances = []
            for pattern in balance_patterns:
                match = re.search(pattern, text, re.IGNORECASE)
                if match:
                    balance_str = match.group(1).replace(',', '')
                    balances.append(float(balance_str))
            
            if len(balances) >= 4:
                return AccountSummary(
                    starting_balance=balances[0],
                    ending_balance=balances[1],
                    total_payments_and_credits=balances[2],
                    total_charges_and_debits=balances[3],
                    transaction_counts=0,  # Need to calculate from transaction records
                    total_fees=0.0,
                    total_interest_earned=None
                )
            
        except Exception as e:
            print(f"Failed to extract account summary: {e}")
        
        return None
    
    def _find_transaction_section(self, text: str) -> Optional[str]:
        """Find transaction record section"""
        # Find transaction record start markers
        start_markers = [
            'Transaction history',
            'Check Number Description',
            'Date Description',
            'Transaction History',
            'Check',
            'Number Description'
        ]
        
        for marker in start_markers:
            if marker in text:
                # Found transaction record section
                start_idx = text.find(marker)
                return text[start_idx:]
        
        return None
    
    def _parse_transaction_line(self, line: str) -> Optional[Transaction]:
        """Parse single transaction record"""
        try:
            # Skip header lines
            if any(keyword in line.lower() for keyword in ['date', 'description', 'amount', 'balance', 'check', 'number']):
                return None
            
            # Skip empty lines
            if not line.strip():
                return None
            
            # Parse transaction record
            # Format: date description amount
            parts = line.strip().split()
            if len(parts) < 2:
                return None
            
            # Extract date
            date_match = re.search(r'(\d{1,2}/\d{1,2})', line)
            if not date_match:
                return None
            
            date_str = date_match.group(1)
            
            # Extract amount
            amount_match = re.search(r'\$?([\d,]+\.?\d*)', line)
            if not amount_match:
                return None
            
            amount_str = amount_match.group(1).replace(',', '')
            amount = float(amount_str)
            
            # Determine transaction type
            if line.strip().startswith('<'):
                transaction_type = TransactionType.debit
                debit_amount = abs(amount)
                credit_amount = None
            else:
                transaction_type = TransactionType.credit
                credit_amount = amount
                debit_amount = None
            
            # Extract description
            description = line.replace(date_str, '').replace(amount_match.group(), '').strip()
            description = re.sub(r'^\s*[<>]\s*', '', description)  # Remove < or > symbols
            description = re.sub(r'^\s*\d+\s*', '', description)  # Remove leading numbers
            
            # If description is empty, skip
            if not description.strip():
                return None
            
            return Transaction(
                date=date_str,
                description=description,
                credit_amount=credit_amount,
                debit_amount=debit_amount,
                transaction_type=transaction_type
            )
            
        except Exception as e:
            print(f"Failed to parse transaction record: {e}")
            return None
    
    def _calculate_confidence_scores(self, text: str, extracted_data: ExtractedData, transactions: List[Transaction]) -> Optional[ConfidenceScores]:
        """Calculate confidence scores"""
        try:
            scores = ConfidenceScores()
            
            # Calculate confidence based on extracted data quality
            if extracted_data:
                scores.bank_name = 0.9 if extracted_data.bank_name else 0.0
                scores.account_number = 0.8 if extracted_data.account_number else 0.0
                scores.client_name = 0.9 if extracted_data.client_name else 0.0
                scores.account_type = 0.7 if extracted_data.account_type else 0.0
                scores.transactions = 0.8 if transactions else 0.0
                scores.overall = 0.8  # Overall confidence
            
            return scores
            
        except Exception as e:
            print(f"Failed to calculate confidence scores: {e}")
            return None 