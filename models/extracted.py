from typing import Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime, date
from enum import Enum


class ConfidenceScores(BaseModel):
    """Confidence scores for processing."""
    overall: Optional[float] = None
    bank_name: Optional[float] = None
    account_number: Optional[float] = None
    statement_period: Optional[float] = None
    transactions: Optional[float] = None
    bank_address: Optional[float] = None
    client_name: Optional[float] = None
    client_address: Optional[float] = None
    routing_number: Optional[float] = None
    account_type: Optional[float] = None
    statement_start_date: Optional[float] = None
    statement_end_date: Optional[float] = None
    starting_year: Optional[float] = None
    ending_year: Optional[float] = None
    statement_date: Optional[float] = None
    transaction_counts: Optional[float] = None
    total_fees: Optional[float] = None
    starting_balance: Optional[float] = None
    ending_balance: Optional[float] = None
    total_payments_and_credits: Optional[float] = None
    total_charges_and_debits: Optional[float] = None
    total_interest_earned: Optional[float] = None

class AccountSummary(BaseModel):
    """Bank account summary information."""
    ending_balance: float
    transaction_counts: int
    total_charges_and_debits: float
    total_fees: float
    total_payments_and_credits: float
    starting_balance: float
    total_interest_earned: Optional[float] = None


class StatementPeriod(BaseModel):
    """Statement period information."""
    statement_start_date: str
    ending_year: int
    statement_date: Optional[str] = None
    statement_end_date: str
    starting_year: int


class BankStatementData(BaseModel):
    """Extracted bank statement data."""
    account_number: str
    account_summary: AccountSummary
    bank_address: str
    statement_period: StatementPeriod
    account_type: str
    client_address: str
    client_name: str
    routing_number: Optional[str] = None
    bank_name: str

class ExtractedData(BaseModel):
    """Extracted data from the document."""
    bank_name: Optional[str] = None
    bank_address: Optional[str] = None
    client_name: Optional[str] = None
    client_address: Optional[str] = None
    account_number: Optional[str] = None
    routing_number: Optional[str] = None
    account_type: Optional[str] = None
    statement_period: Optional[StatementPeriod] = None
    account_summary: Optional[AccountSummary] = None
    confidence_scores: Optional[ConfidenceScores] = None