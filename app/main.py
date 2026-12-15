from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from app.config import APP_NAME, LLM_MODE
from app.orchestrator import WorkflowOrchestrator
from app.audit import get_events
from app.enforcement import EnforcementDenied

app = FastAPI(title=APP_NAME, version="2.0.0",
              description="Distributed deterministic enforcement reference implementation.")
orchestrator = WorkflowOrchestrator(LLM_MODE)

class WorkflowRequest(BaseModel):
    task: str = Field(min_length=5, max_length=2000)
    demo_action: str | None = None

@app.get("/health")
async def health():
    return {"status": "ok", "service": APP_NAME, "llm_mode": LLM_MODE}

@app.post("/workflow")
async def workflow(request: WorkflowRequest):
    if request.demo_action not in (None, "read", "update", "delete"):
        raise HTTPException(status_code=400, detail="Unsupported demo_action")
    try:
        return await orchestrator.run(request.task, request.demo_action)
    except EnforcementDenied as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except Exception as exc:
        # Do not leak model prompts, credentials, or internal stack traces.
        raise HTTPException(status_code=502, detail=f"Workflow failed safely: {type(exc).__name__}") from exc

@app.get("/audit")
async def audit():
    return {"events": get_events()}
