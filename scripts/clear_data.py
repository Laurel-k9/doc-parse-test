#!/usr/bin/env python3
"""
Clear Data Script

This script deletes all files within the data/output directory and its subdirectories.
It preserves the directory structure but removes all files.
"""

import os
import shutil
from pathlib import Path
import sys

def clear_data_output():
    """Delete all files within data/output directory and its subdirectories"""
    
    # Get the project root directory
    project_root = Path(__file__).parent.parent
    output_dir = project_root / "data" / "output"
    
    if not output_dir.exists():
        print(f"Output directory does not exist: {output_dir}")
        return
    
    print(f"Clearing files in: {output_dir}")
    
    deleted_count = 0
    
    # First, delete files directly in the output directory
    files_in_root = [f for f in output_dir.iterdir() if f.is_file()]
    if files_in_root:
        print("Deleting files in root output directory:")
        for file_path in files_in_root:
            try:
                file_path.unlink()
                print(f"  Deleted: {file_path.name}")
                deleted_count += 1
            except Exception as e:
                print(f"  Error deleting {file_path.name}: {e}")
    
    # Then, delete files in subdirectories
    subdirs = [d for d in output_dir.iterdir() if d.is_dir()]
    
    if subdirs:
        print("\nDeleting files in subdirectories:")
        for subdir in subdirs:
            print(f"Processing subdirectory: {subdir.name}")
            
            # Get all files in the subdirectory
            files = [f for f in subdir.iterdir() if f.is_file()]
            
            for file_path in files:
                try:
                    file_path.unlink()
                    print(f"  Deleted: {file_path.name}")
                    deleted_count += 1
                except Exception as e:
                    print(f"  Error deleting {file_path.name}: {e}")
    
    print(f"\nTotal files deleted: {deleted_count}")
    print("Data clearing completed!")

def main():
    """Main function"""
    print("=== Clear Data Script ===")
    
    # Ask for confirmation
    response = input("This will delete ALL files in data/output directory and subdirectories. Continue? (y/N): ")
    
    if response.lower() in ['y', 'yes']:
        clear_data_output()
    else:
        print("Operation cancelled.")

if __name__ == "__main__":
    main() 