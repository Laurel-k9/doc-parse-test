import os
from dataclasses import dataclass
from typing import Dict, Any
from pathlib import Path

try:
    from dotenv import load_dotenv
    project_root = Path(__file__).parent.parent
    env_path = project_root / '.env'
    if env_path.exists():
        load_dotenv(env_path)
    else:
        load_dotenv()
except ImportError:
    pass

@dataclass
class OCRConfig:
    # Google Vision API
    google_credentials_path: str = "path/to/google-credentials.json"
    
    # AWS Textract
    aws_access_key_id: str = ""
    aws_secret_access_key: str = ""
    aws_region: str = "us-east-1"
    
    # Azure Document Intelligence
    azure_endpoint: str = ""
    azure_key: str = ""
    
    # OpenAI Configuration
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    openai_max_tokens: int = 4000
    openai_temperature: float = 0.1
    openai_analysis_type: str = "both"  # "extracted_data", "transactions", or "both"
    
    # OpenParse Configuration
    openparse_delete_images: bool = True
    openparse_parser_config: Dict[str, Any] = None
    
    # Tesseract
    input_dir: str = "data/input"
    output_dir: str = "data/output"
    
    # 支持的文件格式
    supported_formats: list = None
    
    def __post_init__(self):
        if self.supported_formats is None:
            self.supported_formats = ['.pdf', '.png', '.jpg', '.jpeg', '.tiff', '.txt', '.docx', '.doc']
        
        if self.openparse_parser_config is None:
            self.openparse_parser_config = {}
    
    @classmethod
    def from_env(cls):
        return cls(
            google_credentials_path=os.getenv('GOOGLE_CREDENTIALS_PATH', ''),
            aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID', ''),
            aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY', ''),
            aws_region=os.getenv('AWS_REGION', 'us-east-1'),
            azure_endpoint=os.getenv('AZURE_ENDPOINT', ''),
            azure_key=os.getenv('AZURE_KEY', ''),
            openai_api_key=os.getenv('OPENAI_API_KEY', ''),
            openai_model=os.getenv('OPENAI_MODEL', 'gpt-4o-mini'),
            openai_max_tokens=int(os.getenv('OPENAI_MAX_TOKENS', '4000')),
            openai_temperature=float(os.getenv('OPENAI_TEMPERATURE', '0.1')),
            openai_analysis_type=os.getenv('OPENAI_ANALYSIS_TYPE', 'transactions'),
            openparse_delete_images=os.getenv('OPENPARSE_DELETE_IMAGES', 'true').lower() == 'true'
        )