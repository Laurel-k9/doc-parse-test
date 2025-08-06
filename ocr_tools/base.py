from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Dict, Any, List
import time
import json
from pathlib import Path

@dataclass
class OCRResult:
    tool_name: str
    input_file: str
    text: str
    confidence: float = 0.0
    processing_time: float = 0.0
    metadata: Dict[str, Any] = None
    error: str = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'tool_name': self.tool_name,
            'input_file': self.input_file,
            'text': self.text,
            'confidence': self.confidence,
            'processing_time': self.processing_time,
            'metadata': self.metadata,
            'error': self.error,
            'timestamp': time.time()
        }
    
    def save_to_file(self, output_path: str):
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(self.to_dict(), f, ensure_ascii=False, indent=2)

class BaseOCR(ABC):
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.tool_name = self.__class__.__name__
    
    @abstractmethod
    def extract_text(self, file_path: str) -> OCRResult:
        pass
    
    def preprocess_file(self, file_path: str) -> str:
        return file_path
    
    def validate_file(self, file_path: str) -> bool:
        return Path(file_path).exists()