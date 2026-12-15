import pytest
from app.orchestrator import EMPLOYEES

@pytest.fixture(autouse=True)
def reset_demo_data():
    EMPLOYEES.clear()
    EMPLOYEES.update({"1045": {"employee_id": "1045", "department": "Operations"}})
    yield
