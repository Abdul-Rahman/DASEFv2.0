import pytest
from app.enforcement import PolicyEnforcementPoint, EnforcementDenied
from app.clients import SecurityServiceError

class FakeClients:
    def __init__(self, opa=True, auth=True, opa_error=False, auth_error=False):
        self.opa, self.auth = opa, auth
        self.opa_error, self.auth_error = opa_error, auth_error

    async def opa_decision(self, policy_input):
        if self.opa_error:
            raise SecurityServiceError("OPA down")
        return self.opa

    async def authorization_decision(self, *args):
        if self.auth_error:
            raise SecurityServiceError("Auth down")
        return self.auth

def proposal(action="update"):
    return {
        "action": action, "resource": "employee-record",
        "record_id": "1045", "changes": {"department": "Engineering"} if action == "update" else {},
        "request_id": "test-request",
    }

@pytest.mark.asyncio
async def test_both_services_must_allow():
    pep = PolicyEnforcementPoint(FakeClients(opa=True, auth=True))
    result = await pep.authorize_and_execute(
        "execution-agent", proposal(), lambda p: {"executed": True}
    )
    assert result["executed"] is True

@pytest.mark.asyncio
async def test_opa_denial_prevents_execution():
    called = []
    pep = PolicyEnforcementPoint(FakeClients(opa=False, auth=True))
    with pytest.raises(EnforcementDenied, match="OPA"):
        await pep.authorize_and_execute(
            "execution-agent", proposal(), lambda p: called.append(True)
        )
    assert called == []

@pytest.mark.asyncio
async def test_authorization_denial_prevents_execution():
    called = []
    pep = PolicyEnforcementPoint(FakeClients(opa=True, auth=False))
    with pytest.raises(EnforcementDenied, match="authorization"):
        await pep.authorize_and_execute(
            "execution-agent", proposal(), lambda p: called.append(True)
        )
    assert called == []

@pytest.mark.asyncio
async def test_opa_outage_fails_closed():
    pep = PolicyEnforcementPoint(FakeClients(opa_error=True))
    with pytest.raises(EnforcementDenied, match="unavailable"):
        await pep.authorize_and_execute("execution-agent", proposal(), lambda p: True)

@pytest.mark.asyncio
async def test_authorization_outage_fails_closed():
    pep = PolicyEnforcementPoint(FakeClients(auth_error=True))
    with pytest.raises(EnforcementDenied, match="unavailable"):
        await pep.authorize_and_execute("execution-agent", proposal(), lambda p: True)

@pytest.mark.asyncio
async def test_unknown_agent_denied_before_service_calls():
    pep = PolicyEnforcementPoint(FakeClients())
    with pytest.raises(EnforcementDenied, match="Unknown agent"):
        await pep.authorize_and_execute("rogue-agent", proposal(), lambda p: True)

@pytest.mark.asyncio
async def test_unsupported_action_denied():
    pep = PolicyEnforcementPoint(FakeClients())
    with pytest.raises(EnforcementDenied, match="Unsupported"):
        await pep.authorize_and_execute("execution-agent", proposal("delete"), lambda p: True)

@pytest.mark.asyncio
async def test_invalid_record_id_denied():
    pep = PolicyEnforcementPoint(FakeClients())
    p = proposal()
    p["record_id"] = "../etc/passwd"
    with pytest.raises(EnforcementDenied, match="Invalid"):
        await pep.authorize_and_execute("execution-agent", p, lambda p: True)
