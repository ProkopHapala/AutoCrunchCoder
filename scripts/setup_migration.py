#!/usr/bin/env python3

import os
import shutil
from pathlib import Path

def ensure_dir(path):
    """Create directory if it doesn't exist."""
    Path(path).mkdir(parents=True, exist_ok=True)

def copy_file(src, dst):
    """Copy file and create destination directory if needed."""
    if not os.path.exists(src):
        print(f"WARNING: Source file not found: {src}")
        return False
    ensure_dir(os.path.dirname(dst))
    shutil.copy2(src, dst)
    print(f"Copied: {src} -> {dst}")
    return True

def create_empty_file(path):
    """Create an empty file and its parent directories."""
    ensure_dir(os.path.dirname(path))
    Path(path).touch()
    print(f"Created empty file: {path}")

def setup_migration(base_dir):
    # Define base directories
    src_dir = base_dir
    pycruncher2_dir = os.path.join(base_dir, "pyCruncher2")
    tests2_dir = os.path.join(base_dir, "tests2")

    # Create all necessary directories with __init__.py files
    dirs_to_create = [
        # Core package directories
        "pyCruncher2/agents",
        "pyCruncher2/code_analysis/parsers",
        "pyCruncher2/code_analysis/analyzers",
        "pyCruncher2/scientific/cas",
        "pyCruncher2/scientific/gpu/kernels",
        "pyCruncher2/knowledge/papers",
        "pyCruncher2/knowledge/rag",
        "pyCruncher2/knowledge/store",
        "pyCruncher2/utils",
        # Test directories
        "tests2/unit/agents",
        "tests2/unit/code_analysis/parsers",
        "tests2/unit/code_analysis/analyzers",
        "tests2/unit/scientific/cas",
        "tests2/unit/scientific/gpu",
        "tests2/unit/knowledge/papers",
        "tests2/unit/knowledge/rag",
        "tests2/unit/knowledge/store",
        "tests2/integration/workflow",
        "tests2/integration/cross_module",
        "tests2/benchmarks",
    ]

    # Create directories and __init__.py files
    for dir_path in dirs_to_create:
        full_path = os.path.join(base_dir, dir_path)
        ensure_dir(full_path)
        create_empty_file(os.path.join(full_path, "__init__.py"))

    # Define file mappings
    file_mappings = [
        # Agents
        ("pyCruncher/Agent.py", "pyCruncher2/agents/base.py"),
        ("tests/ingest_langchain_ollama.py", "pyCruncher2/agents/ollama.py"),
        ("pyCruncher/AgentOpenAI.py", "pyCruncher2/agents/openai.py"),
        ("pyCruncher/AgentGoogle.py", "pyCruncher2/agents/google.py"),
        ("pyCruncher/AgentDeepSeek.py", "pyCruncher2/agents/deepseek.py"),
        ("pyCruncher/AgentAnthropic.py", "pyCruncher2/agents/anthropic.py"),

        # Code Analysis
        ("pyCruncher/ctags.py", "pyCruncher2/code_analysis/parsers/ctags.py"),
        ("pyCruncher/ctags_dependency.py", "pyCruncher2/code_analysis/parsers/ctags_dependency.py"),
        ("pyCruncher/tree_sitter_utils.py", "pyCruncher2/code_analysis/parsers/tree_sitter.py"),
        ("pyCruncher/python_type_analyzer.py", "pyCruncher2/code_analysis/analyzers/python.py"),
        ("tests/test_python_type_analyzer.py", "tests2/unit/code_analysis/analyzers/test_python.py"),

        # Scientific
        ("pyCruncher/Maxima.py", "pyCruncher2/scientific/cas/maxima.py"),
        ("pyCruncher/tools.py", "pyCruncher2/scientific/cas/maxima_tools.py"),
        ("pyCruncher/code_derivs.py", "pyCruncher2/scientific/cas/code_derivs.py"),
        ("tests/test_maxima_derivs.py", "tests2/unit/scientific/cas/test_derivs.py"),
        ("tests/test_pymaxima.py", "tests2/unit/scientific/cas/test_maxima.py"),
        ("tests/test_pyCUDA.py", "pyCruncher2/scientific/gpu/cuda.py"),
        ("tests/nbody.cu", "pyCruncher2/scientific/gpu/kernels/nbody.cu"),
        ("tests/test_pyOpenCL.py", "pyCruncher2/scientific/gpu/opencl.py"),

        # Knowledge
        ("tests/test_sumarize_pdfs_new.py", "pyCruncher2/knowledge/papers/pdf.py"),
        ("pyCruncher/bib_utils.py", "pyCruncher2/knowledge/papers/bib.py"),
        ("pyCruncher/file_utils.py", "pyCruncher2/knowledge/papers/file_utils.py"),
        ("tests/ingest_langchain_ollama.py", "pyCruncher2/knowledge/rag/ollama.py"),
        ("tests/ingest_langchain.py", "pyCruncher2/knowledge/rag/huggingface.py"),
        ("tests/RAG_retrival_GeminiFlash_chroma.py", "pyCruncher2/knowledge/rag/gemini.py"),
        ("tests/test_sumarize_files_SSE.py", "pyCruncher2/knowledge/rag/embeddings.py"),
    ]

    # Copy all files
    for src, dst in file_mappings:
        src_path = os.path.join(src_dir, src)
        dst_path = os.path.join(src_dir, dst)
        copy_file(src_path, dst_path)

    print("\nMigration setup completed!")

if __name__ == "__main__":
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    setup_migration(base_dir)
