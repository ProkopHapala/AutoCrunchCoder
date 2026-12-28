# Function Call Tracking and Method Resolution Improvements

## Current Issues

### 1. Template Method Handling
- Only handling constructor template calls (`Type<T>()`), not regular template method calls (`obj.method<T>()`)
- No storage of template parameters in method definitions
- Missing template argument matching during method resolution
- Lack of template specialization support

### 2. Method Resolution System
- Only exact name matches considered, ignoring overloads
- Base class methods not properly resolved through inheritance
- Template parameters not resolved during method lookup
- Chained calls not properly tracked (result type issues)
- Arrow operator (`->`) implementation incomplete

### 3. Variable Type Resolution
- Limited scope checking (only parameters and class fields)
- No local variable handling
- Template type resolution missing
- Pointer/reference types not properly handled

## Proposed Solutions

### 1. Template Support Enhancement
```python
# Extend MethodInfo to support templates
class MethodInfo:
    template_parameters: List[str]
    specialized_types: Dict[str, str]

# Improve template resolution
def _try_resolve_method(self, call_info: FunctionCall):
    # Match template arguments to parameters
    # Handle template specialization
    # Resolve template-dependent types
```

### 2. Method Resolution Improvements
```python
def _try_resolve_method(self, call_info: FunctionCall):
    # Handle inheritance hierarchy
    # Support method overloading
    # Track return types for chained calls
    # Improve pointer/reference handling
```

### 3. Variable Type System
```python
def _find_variable_type(self, var_name: str, method_info: MethodInfo):
    # Add local variable scope
    # Handle template type resolution
    # Support pointer/reference types
    # Improve type inference
```

## Implementation Priority

1. **Phase 1: Template Support**
   - Add template parameter storage
   - Implement basic template resolution
   - Handle simple template method calls

2. **Phase 2: Method Resolution**
   - Implement inheritance-aware method lookup
   - Add overload resolution
   - Fix chained call tracking

3. **Phase 3: Variable Types**
   - Add local variable scope
   - Implement template type resolution
   - Add pointer/reference support

## Test Cases to Add

1. Template Method Tests
```cpp
template<typename T>
class Container {
    T value;
public:
    template<typename U>
    void convert(U input);
};

void test() {
    Container<int> c;
    c.convert<float>(42);
}
```

2. Method Resolution Tests
```cpp
class Base {
public:
    virtual void method(int x);
};

class Derived : public Base {
public:
    void method(int x) override;
    void method(float x);
};
```

3. Variable Type Tests
```cpp
class Helper {
public:
    template<typename T>
    T* create();
};

void test() {
    Helper h;
    auto* ptr = h.create<int>();
    ptr->method();  // Test pointer type resolution
}
```

## Related Issues
- [Link to test failures issue]
- [Link to performance optimization issue]
- [Link to cross-file resolution issue]
