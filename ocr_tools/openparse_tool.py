import openparse
from typing import Dict, Any
from .base import BaseOCR, OCRResult
import time
import os
import shutil
from pathlib import Path

class OpenParseOCR(BaseOCR):
    """
    OpenParse OCR tool implementation
    Uses OpenParse library for document parsing
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(config)
        self.tool_name = "OpenParse"
        
        # Initialize OpenParse configuration
        self.parser_config = config.get('parser_config', {}) if config else {}
        
        # Delete image configuration
        self.delete_images = config.get('delete_images', True) if config else True
        self.image_extensions = ['.png', '.jpg', '.jpeg', '.gif', '.bmp', '.tiff', '.tif']
        
        # Supported document formats
        self.supported_formats = ['.pdf', '.docx', '.doc', '.txt']
    
    def extract_text(self, file_path: str) -> OCRResult:
        """
        Extract document text using OpenParse
        
        Args:
            file_path: Document file path
            
        Returns:
            OCRResult: Parsing result
        """
        start_time = time.time()
        error = None
        text = ""
        confidence = 0.0
        metadata = {}
        temp_images_created = []
        
        try:
            # Validate file
            if not self.validate_file(file_path):
                raise FileNotFoundError(f"File not found: {file_path}")
            
            # Check file format
            file_ext = os.path.splitext(file_path)[1].lower()
            if file_ext not in self.supported_formats:
                raise ValueError(f"Unsupported file format: {file_ext}")
            
            # Check file type
            file_ext = os.path.splitext(file_path)[1].lower()
            
            if file_ext == '.txt':
                # For text files, read content directly
                with open(file_path, 'r', encoding='utf-8') as f:
                    text = f.read()
                parsed_doc = type('ParsedDoc', (), {'text': text})()
            else:
                # For other formats, use OpenParse parsing
                parser = openparse.DocumentParser()
                parsed_doc = parser.parse(file_path)
                
                # Record potentially created temporary image files
                temp_images_created = self._find_temp_images(file_path)
            
            # Extract text content
            if hasattr(parsed_doc, 'text'):
                text = parsed_doc.text
            elif hasattr(parsed_doc, 'content'):
                text = parsed_doc.content
            else:
                # Try to get text from other attributes
                text = str(parsed_doc)
            
            # Set confidence (OpenParse usually doesn't provide confidence, set to default)
            confidence = 0.8
            
            # Extract metadata
            metadata = {
                'file_size': os.path.getsize(file_path),
                'file_extension': file_ext,
                'parser_config': self.parser_config,
                'parsed_doc_type': type(parsed_doc).__name__,
                'temp_images_created': len(temp_images_created)
            }
            
            # If parsing result has additional attributes, add to metadata
            if hasattr(parsed_doc, 'metadata'):
                metadata.update(parsed_doc.metadata)
            
            # Delete temporary image files
            if self.delete_images and temp_images_created:
                self._delete_temp_images(temp_images_created)
                metadata['images_deleted'] = len(temp_images_created)
            
        except Exception as e:
            error = str(e)
            text = ""
            confidence = 0.0
            
            # Even if error occurs, try to delete temporary images
            if self.delete_images and temp_images_created:
                self._delete_temp_images(temp_images_created)
        
        processing_time = time.time() - start_time
        
        return OCRResult(
            tool_name=self.tool_name,
            input_file=file_path,
            text=text,
            confidence=confidence,
            processing_time=processing_time,
            metadata=metadata,
            error=error
        )
    
    def _find_temp_images(self, file_path: str) -> list:
        """
        Find temporary image files that may have been created by OpenParse
        
        Args:
            file_path: Original file path
            
        Returns:
            list: List of temporary image file paths
        """
        temp_images = []
        try:
            # Get file directory
            file_dir = Path(file_path).parent
            file_name = Path(file_path).stem
            
            # Find possible temporary image files
            for ext in self.image_extensions:
                # Find image files starting with original filename
                pattern = f"{file_name}*{ext}"
                for img_file in file_dir.glob(pattern):
                    if img_file.is_file():
                        temp_images.append(str(img_file))
                
                # Find image files in temporary directory
                temp_dir = file_dir / "temp" / "images"
                if temp_dir.exists():
                    for img_file in temp_dir.glob(f"*{ext}"):
                        if img_file.is_file():
                            temp_images.append(str(img_file))
            
            # Find all image files in current directory (as backup)
            for ext in self.image_extensions:
                for img_file in file_dir.glob(f"*{ext}"):
                    if img_file.is_file() and img_file.name != Path(file_path).name:
                        temp_images.append(str(img_file))
                        
        except Exception as e:
            print(f"Error finding temporary image files: {e}")
        
        return temp_images
    
    def _delete_temp_images(self, image_files: list):
        """
        Delete temporary image files
        
        Args:
            image_files: List of image file paths to delete
        """
        deleted_count = 0
        for img_path in image_files:
            try:
                if os.path.exists(img_path):
                    os.remove(img_path)
                    deleted_count += 1
                    print(f"Deleted temporary image: {img_path}")
            except Exception as e:
                print(f"Failed to delete image file {img_path}: {e}")
        
        if deleted_count > 0:
            print(f"Deleted {deleted_count} temporary image files")
    
    def cleanup_temp_files(self, file_path: str = None):
        """
        Clean up temporary files
        
        Args:
            file_path: Optional file path, if provided only clean temporary files related to this file
        """
        if file_path:
            temp_images = self._find_temp_images(file_path)
            if temp_images:
                self._delete_temp_images(temp_images)
        else:
            # Clean up all possible temporary image files
            print("Cleaning up all temporary image files...")
            # Here you can add more extensive cleanup logic
    
    def validate_file(self, file_path: str) -> bool:
        """
        Validate that file exists and format is supported
        
        Args:
            file_path: File path
            
        Returns:
            bool: Whether file is valid
        """
        if not super().validate_file(file_path):
            return False
        
        file_ext = os.path.splitext(file_path)[1].lower()
        return file_ext in self.supported_formats
