# AI Assistant Prompt Templates

## Project Definition Templates

### 1. New Project Template
```markdown
Create a [language] project for [purpose].
Key requirements:
- [requirement 1]
- [requirement 2]
...

Technical specifications:
- Language: [language version]
- Key libraries: [lib1], [lib2]
- Development platform: [platform]

Expected features:
1. [feature1]
2. [feature2]
...

Development approach:
- Test-driven development
- [other methodology preferences]
```

### 2. Project Status Checkpoint
```markdown
Current project: [project name]
Main goal: [brief description]

Please provide:
1. Summary of implemented features
2. List of current issues
3. Next development steps
4. Status of test coverage
```

## Code Analysis Templates

### 1. Code Review Request
```markdown
Review the implementation in [file_path].
Focus on:
- Code structure
- Error handling
- Performance considerations
- Test coverage
```

### 2. Bug Analysis
```markdown
Issue description: [describe the bug]
Expected behavior: [what should happen]
Actual behavior: [what actually happens]

Related files:
- [file1]
- [file2]

Please:
1. Analyze the root cause
2. Suggest fixes
3. Recommend preventive measures
```

## Implementation Templates

### 1. Test-First Development
```markdown
Create unit tests for [feature/component].
Requirements:
1. Test [specific aspect]
2. Cover edge cases: [list cases]
3. Mock dependencies: [list dependencies]
```

### 2. Feature Implementation
```markdown
Implement [feature name].
Requirements:
- Input: [describe input]
- Output: [describe output]
- Error handling: [requirements]
- Performance constraints: [if any]

Use test-driven development approach.
```

### 3. Code Refactoring
```markdown
Refactor [component/file] to improve:
- [aspect1] (e.g., modularity)
- [aspect2] (e.g., performance)

Constraints:
- Maintain existing functionality
- Keep test coverage
- [other constraints]
```

## Documentation Templates

### 1. Technical Documentation
```markdown
Create documentation for [component/feature].
Include:
1. Overview
2. Architecture
3. API reference
4. Usage examples
5. Dependencies
```

### 2. Progress Report
```markdown
Document progress on [feature/component]:
1. Completed items
2. Current blockers
3. Next steps
4. Updated timelines
```

## Utility Templates

### 1. Development Environment Setup
```markdown
Setup development environment for [project].
Requirements:
- Language: [version]
- Dependencies: [list]
- Tools: [list]
- Configuration: [specific needs]
```

### 2. Performance Optimization
```markdown
Optimize [component/function] for:
- Speed: [requirements]
- Memory: [requirements]
- Resource usage: [specific constraints]

Current performance metrics:
[list metrics]
```

## Template Composition Example

Here's how to combine templates for a complex task:

```markdown
# New Feature Development

{Project Status Checkpoint}

{Test-First Development}
- Feature: User Authentication
- Test cases: [...] 

{Feature Implementation}
- Implementation details
- Security requirements

{Technical Documentation}
- API documentation
- Security considerations
```

## Usage Guidelines

1. **Template Selection**:
   - Choose base templates that match your task
   - Combine multiple templates for complex tasks
   - Remove irrelevant sections

2. **Customization**:
   - Fill in placeholders with specific details
   - Add project-specific requirements
   - Adjust level of detail as needed

3. **Best Practices**:
   - Keep requirements clear and specific
   - Include measurable criteria
   - Specify constraints and dependencies
   - Reference existing code/documentation when relevant
