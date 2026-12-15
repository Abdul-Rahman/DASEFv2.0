import os
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(title="DASEF Authorization Service", version="1.0.0")
SERVICE_TOKEN = os.getenv("DASEF_SERVICE_TOKEN", "change-this-demo-service-token")

# Independent grant registry. This is intentionally separate from OPA policy.
GRANTS = {
    "research-agent": {("employee-record", "read")},
    "analysis-agent": {("employee-record", "read")},
    "execution-agent": {("employee-record", "update")},
}

class AuthorizationRequest(BaseModel):
    agent_id: str = Field(min_length=1, max_length=100)
    action: str = Field(min_length=1, max_length=30)
    resource: str = Field(min_length=1, max_length=100)
    resource_id: str = Field(min_length=1, max_length=100)

@app.get("/health")
async def health():
    return {"status": "ok", "service": "authorization"}

@app.post("/authorize")
async def authorize(request: AuthorizationRequest,
                    x_service_token: str | None = Header(default=None)):
    if not x_service_token or x_service_token != SERVICE_TOKEN:
        raise HTTPException(status_code=401, detail="Invalid service credential")
    allowed = (request.resource, request.action) in GRANTS.get(request.agent_id, set())
    return {
        "allow": allowed,
        "agent_id": request.agent_id,
        "action": request.action,
        "resource": request.resource,
        "reason": "grant_match" if allowed else "no_matching_grant",
    }
