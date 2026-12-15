import httpx
from app.config import OPA_URL, AUTH_URL, SERVICE_TOKEN, REQUEST_TIMEOUT

class SecurityServiceError(RuntimeError):
    pass

class SecurityClients:
    def __init__(self, opa_url=OPA_URL, auth_url=AUTH_URL, service_token=SERVICE_TOKEN):
        self.opa_url = opa_url.rstrip("/")
        self.auth_url = auth_url.rstrip("/")
        self.service_token = service_token

    async def opa_decision(self, policy_input: dict) -> bool:
        try:
            async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
                response = await client.post(
                    f"{self.opa_url}/v1/data/dasef/authz/allow",
                    json={"input": policy_input},
                )
                response.raise_for_status()
                body = response.json()
                return body.get("result") is True
        except Exception as exc:
            raise SecurityServiceError("OPA unavailable or returned an invalid response") from exc

    async def authorization_decision(self, agent_id: str, action: str, resource: str, record_id: str) -> bool:
        try:
            async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
                response = await client.post(
                    f"{self.auth_url}/authorize",
                    headers={"X-Service-Token": self.service_token},
                    json={
                        "agent_id": agent_id,
                        "action": action,
                        "resource": resource,
                        "resource_id": record_id,
                    },
                )
                response.raise_for_status()
                body = response.json()
                return body.get("allow") is True
        except Exception as exc:
            raise SecurityServiceError("Authorization service unavailable or returned an invalid response") from exc
