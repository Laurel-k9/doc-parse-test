from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field
from datetime import datetime, date
from enum import Enum

class BoundingBox(BaseModel):
    """Bounding box for field location."""
    page: str
    normalized_vertices: List[Dict[str, float]]

class FieldLocation(BaseModel):
    """Location information for a field."""
    bounding_box: Optional[BoundingBox] = None
    confidence: Optional[float] = None

class TransactionConfidenceScores(BaseModel):
    """Confidence scores for transaction fields."""
    date: Optional[float] = None
    description: Optional[float] = None
    credit_amount: Optional[float] = None
    debit_amount: Optional[float] = None
    transaction_type: Optional[float] = None

class TransactionLocation(BaseModel):
    """Location information for transaction fields."""
    date: Optional[FieldLocation] = None
    description: Optional[FieldLocation] = None
    credit_amount: Optional[FieldLocation] = None
    debit_amount: Optional[FieldLocation] = None
    transaction_type: Optional[FieldLocation] = None
    reference_number: Optional[FieldLocation] = None
    check_number: Optional[FieldLocation] = None

class TransactionType(str, Enum):
    """Transaction type."""
    credit = "credit"
    debit = "debit"

class Transaction(BaseModel):
    """Individual transaction record."""
    date: str
    description: str
    credit_amount: Optional[float] = None
    debit_amount: Optional[float] = None
    transaction_type: TransactionType
    confidence_scores: Optional[TransactionConfidenceScores] = None
    location: Optional[TransactionLocation] = None  # Added location information
    reference_number: Optional[str] = None
    check_number: Optional[str] = None