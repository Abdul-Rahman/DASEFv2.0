import pytest
from app.orchestrator import WorkflowOrchestrator, EMPLOYEES
from app.enforcement import EnforcementDenied

class AllowAllDemoClients:
    async def opa_decision(self, policy_input):
        return (
            (policy_input["agent"] in {"research-agent", "analysis-agent"}
             and policy_input["action"] == "read")
            or (policy_input["agent"] == "execution-agent"
                and policy_input["action"] == "update")
        )
    async def authorization_decision(self, agent_id, action, resource, record_id):
        return (
            (agent_id in {"research-agent", "analysis-agent"} and action == "read")
            or (agent_id == "execution-agent" and action == "update")
        )

@pytest.mark.asyncio
async def test_complete_mock_multi_agent_workflow():
    from app.enforcement import PolicyEnforcementPoint
    workflow = WorkflowOrchestrator(
        mode="mock", pep=PolicyEnforcementPoint(AllowAllDemoClients())
    )
    result = await workflow.run("Review employee record 1045")
    assert result["research"]["employee_id"] == "1045"
    assert result["execution_result"]["department"] == "Engineering"
    assert EMPLOYEES["1045"]["department"] == "Engineering"

@pytest.mark.asyncio
async def test_execution_agent_cannot_delete():
    from app.enforcement import PolicyEnforcementPoint
    workflow = WorkflowOrchestrator(
        mode="mock", pep=PolicyEnforcementPoint(AllowAllDemoClients())
    )
    with pytest.raises(EnforcementDenied):
        await workflow.run("Review employee record 1045", demo_action="delete")
    assert EMPLOYEES["1045"]["department"] == "Operations"
