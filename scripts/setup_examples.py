#!/usr/bin/env python3

import os
from pathlib import Path

def ensure_dir(path):
    """Create directory if it doesn't exist."""
    Path(path).mkdir(parents=True, exist_ok=True)

def setup_examples(base_dir):
    # Define example directories structure
    dirs_to_create = [
        "examples/agents",           # LLM agent examples
        "examples/code_analysis",    # Code parsing and analysis examples
        "examples/scientific",       # Scientific computing examples
        "examples/knowledge",        # RAG and knowledge management examples
        "examples/utils",           # Utility examples
    ]

    # Create directories
    for dir_path in dirs_to_create:
        full_path = os.path.join(base_dir, dir_path)
        ensure_dir(full_path)
        print(f"Created directory: {full_path}")

if __name__ == "__main__":
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    setup_examples(base_dir)
