from app.audit import record
from app.clients import SecurityClients, SecurityServiceError

class EnforcementDenied(Exception):
    pass

class PolicyEnforcementPoint:
    def __init__(self, clients=None):
        self.clients = clients or SecurityClients()

    async def authorize_and_execute(self, agent_id: str, proposal: dict, executor):
        # Validate all security-relevant fields again at the enforcement boundary.
        action = proposal.get("action")
        resource = proposal.get("resource")
        record_id = proposal.get("record_id")
        if agent_id not in {"research-agent", "analysis-agent", "execution-agent"}:
            record("enforcement_denied", agent_id=agent_id, reason="unknown_agent")
            raise EnforcementDenied("Unknown agent")
        if action not in {"read", "update"} or resource != "employee-record":
            record("enforcement_denied", agent_id=agent_id, reason="unsupported_operation")
            raise EnforcementDenied("Unsupported operation")
        if not isinstance(record_id, str) or not record_id.isdigit():
            record("enforcement_denied", agent_id=agent_id, reason="invalid_resource_id")
            raise EnforcementDenied("Invalid resource identifier")

        policy_input = {
            "agent": agent_id,
            "action": action,
            "resource": resource,
            "resource_id": record_id,
            "context": {"request_id": proposal.get("request_id", "workflow")},
        }
        try:
            opa_allow = await self.clients.opa_decision(policy_input)
        except SecurityServiceError:
            record("enforcement_denied", agent_id=agent_id, reason="opa_unavailable")
            raise EnforcementDenied("Denied: policy service unavailable")
        if not opa_allow:
            record("enforcement_denied", agent_id=agent_id, reason="opa_policy")
            raise EnforcementDenied("Denied by OPA policy")

        try:
            auth_allow = await self.clients.authorization_decision(
                agent_id, action, resource, record_id
            )
        except SecurityServiceError:
            record("enforcement_denied", agent_id=agent_id, reason="authorization_unavailable")
            raise EnforcementDenied("Denied: authorization service unavailable")
        if not auth_allow:
            record("enforcement_denied", agent_id=agent_id, reason="authorization_service")
            raise EnforcementDenied("Denied by authorization service")

        record("enforcement_allowed", agent_id=agent_id, action=action,
               resource=resource, resource_id=record_id)
        result = executor(proposal)
        record("execution_completed", agent_id=agent_id, action=action,
               resource_id=record_id)
        return result
