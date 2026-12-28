# Test-Driven Development Guidelines

## Overview

This document outlines general the test-driven development strategy and guidelines.

## Critical Development Rules

1. **One Test at a Time**
   - ALWAYS focus on fixing one failing test at a time
   - Do not move on to other tests until the current test is passing
   - If multiple tests are failing, pick the simplest one first

2. **Code Preservation**
   - When possible, void modify working code that has already passed tests
   - When modifying functionality, prefer to create new versions of functions with different names
   - Only replace old functions with new versions after thorough testing and after the test passed

3. **Incremental Changes**
   - Make small, focused changes
   - Test after each change
   - If a change causes other tests to fail, immediately revert it

4. **Version Control**
   - Create checkpoints of working code
   - Roll back to last working version if multiple tests start failing
   - Document which tests were passing at each checkpoint

## Testing Strategy

1. Each issue will be addressed individually with dedicated test cases
2. High verbosity logging will be enabled only for failing tests
3. Debug prints will be strategically placed to understand failures
4. Tests will be implemented in order of dependency (simpler features first)

## Focused Test-Driven Development

1. **Focus on One Test at a Time**
   - Run only the specific test you're working on using the following format:
   ```bash
   python3 -m pytest tests/test_cpp_type_analyzer.py::TestTypeCollector::<test_name> -v
   ```
   - Example for location tracking:
   ```bash
   python3 -m pytest tests/test_cpp_type_analyzer.py::TestTypeCollector::test_location_tracking -v
   ```

   * However, after the issue is fixed, try to run all tests to ensure they still pass. Only after all tests pass, commit the progress to the git, and move on to the next issue.

2. **Development Cycle**
   - Choose one failing test to focus on
   - Run only that specific test
   - Make minimal changes needed to fix the test
   - Verify the test passes
   - Commit the changes after the failing test is corrected and passes
   - Only then move on to the next failing test

3. **Benefits of This Approach**
   - Reduces confusion by focusing on one issue at a time
   - Prevents unintended side effects
   - Makes debugging easier
   - Ensures clear understanding of each test's requirements
   - reduces runtime and lenght of the debugging output (log) which can be otherwise overwhelming and hard to read
   - Maintains code quality through incremental improvements

## Reflect on the issues

   - when you spot possible source of problems, refer about it to me in the chat
   - provide concise but clear explanation with context
   - this can help you better organize your thoughts
   - it also allows me to help you and better follow your progress 

## General Plan 

1. layout comprehensive step-by-step plan for the given project based on *_status.md file considering the key issue on the top of the list of unsolved issues, or of to-do list.
2. Consider if the issue depends on some other issue, which should be resolved first.
3. Figure out what test cases we have to consider, and define appropriate unit tests in order of dependency.
4. start with most simple (trap-free test cases) and work your way up to more complex ones (e.g. edged cases where you expect problems).
5. procede to the next issue only after the current issue and the test is passing.
6. After the issue is fixed, try to run all tests to ensure they still pass. Only after all tests pass, commit the progress to the git, and move on to the next issue.