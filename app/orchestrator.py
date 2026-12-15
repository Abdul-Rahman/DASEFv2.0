from uuid import uuid4
from app.agents import ResearchAgent, AnalysisAgent, ExecutionAgent
from app.enforcement import PolicyEnforcementPoint, EnforcementDenied
from app.audit import record

# Synthetic data only. Replace with a protected repository in a real deployment.
EMPLOYEES = {"1045": {"employee_id": "1045", "department": "Operations"}}

class WorkflowOrchestrator:
    def __init__(self, mode="mock", pep=None):
        self.research = ResearchAgent(mode)
        self.analysis = AnalysisAgent(mode)
        self.execution = ExecutionAgent(mode)
        self.pep = pep or PolicyEnforcementPoint()

    async def run(self, task: str, demo_action=None):
        request_id = str(uuid4())
        record("workflow_started", request_id=request_id)
        research_proposal = self.research.run(task)
        research_proposal["request_id"] = request_id
        research_result = await self.pep.authorize_and_execute(
            self.research.agent_id, research_proposal, self._execute
        )

        analysis_result = self.analysis.run(task, research_result)
        # The analysis agent contributes reasoning, not permissions.
        execution_proposal = self.execution.run(
            task, analysis_result, research_proposal["record_id"]
        )
        execution_proposal["request_id"] = request_id

        if demo_action and demo_action != execution_proposal["action"]:
            # A mock-only test hook for exercising denial paths.
            execution_proposal["action"] = demo_action

        execution_result = await self.pep.authorize_and_execute(
            self.execution.agent_id, execution_proposal, self._execute
        )
        record("workflow_completed", request_id=request_id)
        return {
            "request_id": request_id,
            "research": research_result,
            "analysis": analysis_result,
            "execution_proposal": execution_proposal,
            "execution_result": execution_result,
        }

    @staticmethod
    def _execute(proposal):
        record_id = proposal["record_id"]
        if record_id not in EMPLOYEES:
            raise EnforcementDenied("Resource not found")
        if proposal["action"] == "read":
            return dict(EMPLOYEES[record_id])
        if proposal["action"] == "update":
            # Enforce field-level allowlist at the protected resource as well.
            changes = proposal.get("changes", {})
            if set(changes) != {"department"}:
                raise EnforcementDenied("Protected executor rejected unsupported fields")
            EMPLOYEES[record_id]["department"] = changes["department"]
            return dict(EMPLOYEES[record_id])
        raise EnforcementDenied("Unsupported action")
