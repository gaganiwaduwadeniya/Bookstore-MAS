# Test Configuration and Requirements for Bookstore MAS Tests

## Test Suite Structure

### 1. Ontology Tests (`test_ontology.py`)
- `TestOntologyManipulation`: Basic ontology operations
- `TestSWRLIntegration`: SWRL rule application and integration
- `TestOntologyQueries`: Complex queries and data retrieval

### 2. Agent Behavior Tests (`test_agent_behaviors.py`) 
- `TestBookAgent`: BookAgent functionality and behaviors
- `TestCustomerAgent`: CustomerAgent decision making and purchases
- `TestEmployeeAgent`: EmployeeAgent restocking and efficiency
- `TestAgentInteractions`: Multi-agent interactions and coordination

### 3. Simulation Model Tests (`test_simulation.py`)
- `TestBookstoreModelInitialization`: Model setup and configuration
- `TestAgentCreation`: Agent instantiation within simulation
- `TestSimulationExecution`: Step execution and scheduling
- `TestPurchaseRecordUpdates`: Purchase tracking and records
- `TestRestockRecordUpdates`: Restock tracking and records
- `TestModelStateConsistency`: State invariants and consistency

### 4. Communication Tests (`test_communication.py`)
- `TestMessageBusInitialization`: Message bus setup
- `TestMessageCreation`: Message object creation and properties
- `TestSubscriptionManagement`: Topic subscriptions and management
- `TestMessageDelivery`: Message routing and delivery
- `TestMessageBusIntegrationWithAgents`: Agent-message bus integration
- `TestMessageBusPerformanceAndReliability`: Performance and reliability
- `TestMessageBusErrorHandling`: Error handling and edge cases

## Running Tests

### Run All Tests
```bash
cd tests
python run_tests.py
```

### Run Specific Test Suite
```bash
python run_tests.py --suite test_ontology
python run_tests.py --suite test_agent_behaviors
python run_tests.py --suite test_simulation
python run_tests.py --suite test_communication
```

### Run Specific Test Class
```bash
python run_tests.py --suite test_ontology --class TestOntologyManipulation
python run_tests.py --suite test_agents --class TestCustomerAgent
```

### Debug Specific Functionality
```bash
python run_tests.py --debug ontology
python run_tests.py --debug agents
python run_tests.py --debug communication
```

### Integration Debugging
```bash
python run_tests.py --integration
```

## Test Dependencies

### Required Python Packages
- unittest (standard library)
- owlready2 (ontology operations)
- mesa (agent-based modeling) - or fallback classes
- logging (debugging and monitoring)
- pathlib (file operations)
- tempfile (temporary test files)

### Test Data Requirements
- Temporary ontology files for testing
- Mock agent configurations
- Test message scenarios
- Sample simulation configurations

## Debugging Guidelines

### Common Issues and Solutions

#### 1. Import Errors
**Problem**: Module not found errors
**Solution**: 
- Check Python path configuration
- Ensure all modules are in correct directories
- Verify requirements.txt dependencies

#### 2. Ontology Consistency Errors
**Problem**: SWRL rules failing or ontology inconsistent
**Solution**:
- Check ontology file integrity
- Verify SWRL rule syntax
- Test with simplified ontology

#### 3. Agent Behavior Issues
**Problem**: Agents not behaving as expected
**Solution**:
- Check agent initialization parameters
- Verify step() method implementations
- Test individual agent methods

#### 4. Message Delivery Failures
**Problem**: Messages not being delivered
**Solution**:
- Verify subscription setup
- Check message bus processing
- Test with simplified message scenarios

#### 5. Simulation State Inconsistencies
**Problem**: Agent states not updating correctly
**Solution**:
- Check purchase/restock record updates
- Verify agent-model interactions
- Test conservation laws (budget, inventory)

### Logging and Debugging

All tests include comprehensive logging to `test_debug.log`:
- INFO level: Test progress and results
- DEBUG level: Detailed operation tracing
- ERROR level: Failures and exceptions
- WARNING level: Potential issues

### Performance Considerations

- Tests use small-scale configurations for speed
- Threading disabled in message bus for deterministic results
- Temporary files cleaned up after each test
- Random seeds set for reproducible results

## Expected Test Results

### Success Criteria
- All core functionality tests pass
- No memory leaks or resource issues
- Consistent behavior across multiple runs
- Proper error handling for edge cases

### Performance Benchmarks
- Ontology operations: < 100ms per operation
- Agent creation: < 10ms per agent
- Message delivery: < 5ms per message
- Simulation step: < 50ms per step

### Coverage Goals
- Ontology system: 95%+ coverage
- Agent behaviors: 90%+ coverage
- Simulation model: 95%+ coverage
- Communication system: 85%+ coverage

## Continuous Testing

### Pre-commit Testing
Run before committing changes:
```bash
python run_tests.py --integration
```

### Development Testing  
During development:
```bash
python run_tests.py --debug [functionality]
```

### Full Regression Testing
Before releases:
```bash
python run_tests.py
```