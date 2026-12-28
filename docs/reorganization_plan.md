# AutoCrunchCoder Reorganization Plan (`pyCruncher2`)

## Overview
This document outlines a comprehensive plan to reorganize the AutoCrunchCoder codebase for better maintainability, clarity, and extensibility. The reorganization aims to transform the current experimental structure into a production-ready, modular system.

## Proposed Directory Structure

### Core Package (`pyCruncher/`)
```
pyCruncher/
├── agents/                 # LLM agent implementations
│   ├── base.py            # Abstract base agent class
│   ├── openai.py          # OpenAI-specific implementation
│   ├── deepseek.py        # DeepSeek-specific implementation
│   ├── google.py          # Google AI implementation
│   └── __init__.py
├── code_analysis/         # Code understanding tools
│   ├── parsers/          # Different parsing approaches
│   │   ├── ctags.py      # CTags-based parsing
│   │   ├── tree_sitter.py # Tree-sitter parsing
│   │   └── __init__.py
│   ├── analyzers/        # Language-specific analyzers
│   │   ├── cpp.py        # C++ analysis
│   │   ├── python.py     # Python analysis
│   │   └── __init__.py
│   ├── dependency.py     # Dependency analysis
│   └── __init__.py
├── scientific/           # Scientific computing features
│   ├── cas/             # Computer Algebra System integration
│   │   ├── maxima.py    # Maxima integration
│   │   └── __init__.py
│   ├── compilation/     # Compilation utilities
│   │   ├── cpp_utils.py # C++ compilation tools
│   │   └── __init__.py
│   ├── gpu/            # GPU computing support
│   │   ├── cuda.py     # CUDA utilities
│   │   ├── opencl.py   # OpenCL utilities
│   │   └── __init__.py
│   └── __init__.py
├── knowledge/          # Knowledge management
│   ├── papers/        # Paper processing
│   │   ├── pdf.py    # PDF extraction
│   │   ├── citation.py # Citation analysis
│   │   └── __init__.py
│   ├── rag/          # RAG implementation
│   │   ├── embeddings.py # Embedding models
│   │   ├── retrieval.py  # Retrieval logic
│   │   └── __init__.py
│   ├── store/        # Vector stores
│   │   ├── chroma.py # ChromaDB integration
│   │   └── __init__.py
│   └── __init__.py
├── utils/            # Common utilities
│   ├── file.py      # File operations
│   ├── git.py       # Git utilities
│   └── __init__.py
└── __init__.py
```

### Tests Organization
```
tests/
├── unit/                # Unit tests matching package structure
│   ├── agents/
│   │   ├── test_base.py
│   │   ├── test_openai.py
│   │   └── test_google.py
│   ├── code_analysis/
│   │   ├── test_ctags.py
│   │   └── test_cpp_analyzer.py
│   ├── scientific/
│   │   ├── test_maxima.py
│   │   └── test_cuda.py
│   └── knowledge/
│       ├── test_pdf.py
│       └── test_rag.py
├── integration/         # Integration tests
│   ├── workflow/       # End-to-end workflows
│   │   ├── test_code_generation.py
│   │   └── test_paper_analysis.py
│   └── cross_module/   # Cross-module integration
│       ├── test_agent_rag.py
│       └── test_scientific_analysis.py
└── benchmarks/         # Performance tests
    ├── bench_embeddings.py
    └── bench_parsing.py
```

### Documentation Structure
```
docs/
├── vision/             # High-level goals
│   ├── agents.md
│   ├── code_analysis.md
│   └── scientific.md
├── spec/              # Detailed specifications
│   ├── agents/
│   │   ├── base_agent.md
│   │   └── provider_integration.md
│   ├── code_analysis/
│   │   └── parser_spec.md
│   └── scientific/
│       └── cas_integration.md
├── status/            # Implementation status
│   └── module_status/
│       ├── agents_status.md
│       └── analysis_status.md
└── examples/          # Usage examples
    ├── agent_examples.md
    └── rag_examples.md
```

## Key Improvements

### 1. Module Isolation
- **Purpose**: Ensure each major feature is self-contained and independently maintainable
- **Benefits**:
  - Reduced coupling between components
  - Easier testing and maintenance
  - Clear responsibility boundaries

### 2. Interface Standardization
- **Base Classes**: Define abstract base classes for key components
  ```python
  class BaseAgent(ABC):
      @abstractmethod
      def generate(self, prompt: str) -> str:
          pass

  class BaseParser(ABC):
      @abstractmethod
      def parse(self, code: str) -> AST:
          pass
  ```
- **Configuration**: Standardized configuration handling
  ```python
  class Config:
      def __init__(self, config_path: str):
          self.config = self._load_config(config_path)
  ```

### 3. Development Workflow
- **Dependencies**: Use `pyproject.toml` for modern Python packaging
  ```toml
  [project]
  name = "pyCruncher"
  version = "0.1.0"
  dependencies = [
      "langchain",
      "chromadb",
      "tree-sitter"
  ]
  ```
- **Development Tools**: Standard development setup
  ```
  scripts/
  ├── setup.sh       # Development environment setup
  ├── test.sh        # Run test suite
  └── lint.sh        # Run linters
  ```

## Migration Strategy

### Phase 1: Structure Setup
1. Create new directory structure
2. Set up new package configuration
3. Create empty `__init__.py` files

### Phase 2: Module Migration
1. **Agents Module**
   - Move agent implementations
   - Update imports
   - Add base classes

2. **Code Analysis Module**
   - Consolidate parsers
   - Move analyzers
   - Update dependencies

3. **Scientific Module**
   - Organize CAS integration
   - Set up GPU utilities
   - Update compilation tools

4. **Knowledge Module**
   - Consolidate RAG implementations
   - Set up paper analysis
   - Configure vector stores

### Phase 3: Testing Migration
1. Organize tests by type
2. Update test imports
3. Add new integration tests
4. Set up benchmarks

### Phase 4: Documentation
1. Update all documentation to match new structure
2. Create new module-specific docs
3. Add usage examples

## Next Steps
1. Create detailed interface specifications
2. Set up CI/CD pipeline
3. Begin phased migration
4. Add comprehensive testing
