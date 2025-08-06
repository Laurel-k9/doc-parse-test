from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field
from datetime import datetime, date
from enum import Enum

class BoundingBox(BaseModel):
    """Bounding box for field location, with page and normalized vertices."""
    page: str
    normalized_vertices: List[dict]
