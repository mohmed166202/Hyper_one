#!/usr/bin/env python3
"""
Cleanup script to remove generated files and caches before committing to Git.
Run this script before your first commit to ensure a clean repository.

Usage:
    python cleanup_before_commit.py
"""

import os
import shutil
from pathlib import Path


def remove_pycache(root_dir="."):
    """Remove all __pycache__ directories."""
    removed = []
    for dirpath, dirnames, filenames in os.walk(root_dir):
        if '__pycache__' in dirnames:
            cache_path = os.path.join(dirpath, '__pycache__')
            try:
                shutil.rmtree(cache_path)
                removed.append(cache_path)
                print(f"[OK] Removed: {cache_path}")
            except Exception as e:
                print(f"[ERROR] Failed to remove {cache_path}: {e}")
    return removed


def remove_pyc_files(root_dir="."):
    """Remove all .pyc, .pyo, and .pyd files."""
    removed = []
    extensions = ['.pyc', '.pyo', '.pyd']
    for dirpath, dirnames, filenames in os.walk(root_dir):
        for filename in filenames:
            if any(filename.endswith(ext) for ext in extensions):
                file_path = os.path.join(dirpath, filename)
                try:
                    os.remove(file_path)
                    removed.append(file_path)
                    print(f"[OK] Removed: {file_path}")
                except Exception as e:
                    print(f"[ERROR] Failed to remove {file_path}: {e}")
    return removed


def remove_generated_outputs():
    """Remove generated output files (reports, figures)."""
    removed = []
    
    # Remove CSV reports but keep .gitkeep
    reports_dir = Path("outputs/reports")
    if reports_dir.exists():
        for file in reports_dir.glob("*.csv"):
            try:
                file.unlink()
                removed.append(str(file))
                print(f"[OK] Removed: {file}")
            except Exception as e:
                print(f"[ERROR] Failed to remove {file}: {e}")
        
        for file in reports_dir.glob("*.md"):
            # Keep .gitkeep files
            if file.name != ".gitkeep":
                try:
                    file.unlink()
                    removed.append(str(file))
                    print(f"[OK] Removed: {file}")
                except Exception as e:
                    print(f"[ERROR] Failed to remove {file}: {e}")
    
    # Remove figure files
    figures_dir = Path("outputs/figures")
    if figures_dir.exists():
        for ext in ['*.png', '*.jpg', '*.jpeg', '*.pdf', '*.svg']:
            for file in figures_dir.glob(ext):
                try:
                    file.unlink()
                    removed.append(str(file))
                    print(f"[OK] Removed: {file}")
                except Exception as e:
                    print(f"[ERROR] Failed to remove {file}: {e}")
    
    return removed


def remove_model_files():
    """Remove saved model files."""
    removed = []
    models_dir = Path("models")
    if models_dir.exists():
        for ext in ['*.pkl', '*.h5', '*.joblib', '*.sav']:
            for file in models_dir.glob(ext):
                try:
                    file.unlink()
                    removed.append(str(file))
                    print(f"[OK] Removed: {file}")
                except Exception as e:
                    print(f"[ERROR] Failed to remove {file}: {e}")
    return removed


def remove_os_specific_files():
    """Remove OS-specific files."""
    removed = []
    patterns = [
        '.DS_Store',
        'Thumbs.db',
        'desktop.ini',
        '*.swp',
        '*.swo',
        '*~'
    ]
    
    for pattern in patterns:
        for file in Path('.').rglob(pattern):
            try:
                file.unlink()
                removed.append(str(file))
                print(f"[OK] Removed: {file}")
            except Exception as e:
                print(f"[ERROR] Failed to remove {file}: {e}")
    
    return removed


def main():
    """Main cleanup function."""
    print("=" * 60)
    print("Cleanup Script - Preparing for Git Commit")
    print("=" * 60)
    print()
    
    print("[*] Removing Python cache files...")
    pycache = remove_pycache()
    pyc_files = remove_pyc_files()
    print(f"   Removed {len(pycache)} __pycache__ directories")
    print(f"   Removed {len(pyc_files)} .pyc/.pyo/.pyd files")
    print()
    
    print("[*] Removing generated output files...")
    outputs = remove_generated_outputs()
    print(f"   Removed {len(outputs)} output files")
    print()
    
    print("[*] Removing model files...")
    models = remove_model_files()
    print(f"   Removed {len(models)} model files")
    print()
    
    print("[*] Removing OS-specific files...")
    os_files = remove_os_specific_files()
    print(f"   Removed {len(os_files)} OS-specific files")
    print()
    
    total_removed = len(pycache) + len(pyc_files) + len(outputs) + len(models) + len(os_files)
    
    print("=" * 60)
    print(f"[SUCCESS] Cleanup complete! Removed {total_removed} files/directories")
    print("=" * 60)
    print()
    print("[WARNING] Important reminders:")
    print("   1. Ensure your Excel data file is in data/ directory")
    print("   2. Check that no sensitive data is in the repository")
    print("   3. Review .gitignore to confirm it's working")
    print("   4. Run 'git status' to see what will be committed")
    print()
    print("[READY] You're ready to commit!")
    print()


if __name__ == "__main__":
    main()

