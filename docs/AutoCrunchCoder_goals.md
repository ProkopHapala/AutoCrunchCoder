
# AutoCrunchCoder project goals

## **Introduction**

The **AutoCrunchCoder** project aims to develop an intelligent, automated programming assistant tailored specifically for scientific computing in particular in fields of physics, chemistry and engineering simulations. Its primary objective is to streamline the development of complex scientific software by leveraging large language models (LLMs) for tasks such as automated code generation, debugging, and integration with external tools like computer algebra systems, and external sources of knowledge such as research papers and source-code maps. The main difference for existing software is that the tool should be able to solve some scientific problems autonomously by running iterative correction feedback loop based on test-driven development.

The system will iteratively decompose high-level scientific problems into smaller, manageable sub-tasks. These sub-tasks will then be addressed through a feedback loop involving automatic code generation, debugging, and validation using unit tests by dedicated LLM agent with context window focussing only on the particular subproblem. The sub-problem decicated LLM aggets should be orchestrated by a manager agent which layout the plan, assigns the sub-problems, and make sure the work of dedicated aggents fit to the overall goals. All aggents will have access to domain-specific knowledge extracted from research papers and utilize computer algebra systems for solving mathematical problems. 

A core component of the system will be a comprehensive mapping of the code repository, tracking dependencies and progress in real-time to provide hierarchical progress reports and facilitate effective task management. Key to success it efficient parttitioning of this additional knowledge as well as responsibilities between the agents, in order to efficiently utilize their limited context windows and avoid distractiong them by irrelevant infomation for given sub-problem. 

### **Core Goals**

- **Automated Code Generation and Testing**  
  - Generate, debug, and refine code for scientific simulations using LLMs.  
  - Implement a feedback loop with automatic unit test generation to validate the functionality of the code.

- **Research Paper Summarization and Knowledge Utilization**  
  - Extract key insights, methodologies, and data from scientific literature.  
  - Integrate this knowledge into the development of simulation algorithms and problem-solving strategies.

- **Mathematical Problem Solving**  
  - Leverage computer algebra systems (e.g., Maxima) to perform symbolic calculations, solve equations, and validate analytical results.  
  - Combine LLM capabilities with these systems for efficient applied math in scientific software.

- **Repository Mapping and Progress Tracking**  
  - Analyze and map the structure of the code repository, including module dependencies and their functionality.  
  - Generate hierarchical reports that summarize project progress, task dependencies, and overall status in a concise yet detailed manner.

- **Hierarchical Task Management and LLM Agents**  
  - Implement a multi-agent system, where a "manager" LLM oversees the project, maintaining a global view of tasks, goals, and progress.  
  - Assign specific sub-tasks to "task-specific" LLM agents that focus on individual components of the project.  
  - Facilitate communication between agents to ensure coherence and alignment with the project's big-picture goals.

### **Key Features for Scalability and Efficiency**  

- **Hierarchical Documentation and Metadata**  
  - Maintain separate files for each sub-task, containing detailed descriptions, progress, and design layouts.  
  - Provide a high-level "big-picture" file summarizing the project's goals, progress, and repository map for efficient navigation and task planning.  
- **Context-Aware LLM Utilization**  
  - Manage context effectively by structuring interactions and data hierarchically, allowing LLMs to operate within their limited context windows without losing focus on the broader project goals.


## **Repository Analysis and Mapping Module**
**Objective**: Automatically map and summarize the functionality of the existing codebase.

### **Repository Mapping**
- **Subtasks**:
  - [ ] Implement a function to parse the repository's directory structure.
  - [ ] Extract and categorize Python source files, tests, and other relevant files.
  - [ ] Identify interdependencies between modules.

### **Functionality Summarization**
- **Subtasks**:
  - [ ] Parse each Python file and extract class definitions, functions, and docstrings.
  - [ ] Generate concise summaries of each module's purpose and its functions.
  - [ ] Link test cases to the corresponding functionality.

### **Status Comparison**
- **Subtasks**:
  - [ ] Define a structured format for documenting the current implementation status.
  - [ ] Automatically compare the documented functionality against the to-do list.
  - [ ] Highlight gaps between the implemented and planned features.

---

## **Programmatic Agent Module**
**Objective**: Develop an AI-driven agent capable of iterative scientific programming.

### **LLM Integration**
- **Subtasks**:
  - [ ] Set up an interface for querying an LLM for coding tasks.
  - [ ] Design prompts to guide the LLM in scientific programming tasks (e.g., writing new code, refactoring, debugging).
  - [ ] Implement iterative improvement loops where the LLM proposes changes based on feedback.

### **Task Orchestration**
- **Subtasks**:
  - [ ] Define a workflow for breaking down complex tasks into smaller subtasks.
  - [ ] Assign subtasks to the LLM and monitor progress.
  - [ ] Implement error handling and fallback mechanisms for failed tasks.

### **Integration with Computer Algebra Systems**
- **Subtasks**:
  - [ ] Develop an API to interface with popular computer algebra systems (e.g., SymPy, Mathematica).
  - [ ] Implement a mechanism for verifying algebraic solutions proposed by the LLM.


---

## **Automatic Mapping of repository structure and progress status**

1. **Repository Analysis**:
   - Automatically scan all files and generate summaries.
   - make dictionaries of all identifiers (functions, variables, classes, methods, properties) within files and interdependency between them (e.g. imports)
   - Generate document describing the repository structure in form easily understandable by the LLM, and cocise enoguh that it does not polute LLMs context window
   - use tool-use API (function calling) to allow LLM to query more details about strucutre sub-modules or other parts of code.

2. **Hierarchical Status Report**:
   - Produce a report highlighting completed, in-progress, and missing tasks.
   - Keep this progres report separate from desing document and from the manifest describing the project goals.
   - Continuously update as new features are implemented.
   - Cross-check existing functionality with the to-do list
   - Make this report hierarchical - meaning to generate sparate files for sub-problems, and separate (concise) summary progress status  of the whole project with less details.
   
---

## **Paper Summarizer Module**

**Objective**: Extract and integrate information from scientific research articles.

### **PDF Parsing**
- **Subtasks**:
  - [ ] Implement functionality to parse PDFs and extract text and figures.
  - [ ] Develop an algorithm to identify and extract relevant sections (e.g., methods, results).
  - [ ] Very importaint part of reasearch articles for implementation of simulation programs are equestions and algorithms which clearly define what should be computed. We should develop reliable method how to extract such equation and store them in some LLM-friendly representation including the context and inter-relations.

### **Contextual Summarization**
- **Subtasks**:
  - [ ] Use LLMs or other NLP techniques (e.g. RAG, retrieval augumented generation) to generate summaries of key findings and methodologies.
  - [ ] Categorize extracted information based on its relevance to scientific programming tasks.

### **API for Knowledge Integration**
- **Subtasks**:
  - [ ] Design an API to store and query extracted information.
  - [ ] Enable the programmatic agent to access summarized data for code generation (use associative RAG, graph-rag or other querring method? )

---

## **Function Calling API Module**
**Objective**: Allow the programmatic agent to utilize external tools and APIs.

### **Tool Registry**
- **Subtasks**:
  - [ ] Maintain a registry of available tools and their APIs.
  - [ ] Define a standard interface for interacting with each tool.

### **Dynamic Tool Usage**
- **Subtasks**:
  - [ ] Implement functionality for dynamically calling registered tools.
  - [ ] Develop a system for capturing and analyzing tool outputs for use in subsequent tasks.

---

## **Testing and Validation Module**
**Objective**: Ensure the reliability and correctness of the system.

### **AuCtomated Testing**
- **Subtasks**:
  - [ ] Develop a comprehensive suite of unit tests for each module.
  - [ ] before coding LLM agents should figure out how to test given sub-problem define unit tests
  - [ ] Dedicated agent should then iteratively (in feedback loop with compulter and running the test) work on each such test sepratately, fully focused, until the test pass
  - [ ] Finally, it should run end-to-end tests to validate that the suliption works in context of other tested functionality (that we did not break something).


