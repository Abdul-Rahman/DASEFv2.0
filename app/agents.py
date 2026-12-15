import json
from typing import Any
from pydantic import BaseModel, Field, ValidationError

ALLOWED_ACTIONS = {"read", "update"}
ALLOWED_RESOURCES = {"employee-record"}

class AgentProposal(BaseModel):
    summary: str = Field(min_length=1, max_length=500)
    action: str
    resource: str
    record_id: str = Field(pattern=r"^[0-9]{1,8}$")
    changes: dict[str, Any] = Field(default_factory=dict)

    def validate_allowlist(self):
        if self.action not in ALLOWED_ACTIONS:
            raise ValueError("Unsupported action")
        if self.resource not in ALLOWED_RESOURCES:
            raise ValueError("Unsupported resource")
        if self.action == "read" and self.changes:
            raise ValueError("Read proposal cannot contain changes")
        if self.action == "update":
            allowed_fields = {"department"}
            if not self.changes or set(self.changes) - allowed_fields:
                raise ValueError("Update contains missing or unsupported fields")
            if not isinstance(self.changes.get("department"), str):
                raise ValueError("department must be a string")
            if not self.changes["department"].strip():
                raise ValueError("department cannot be empty")
        return self

class BaseAgent:
    def __init__(self, agent_id: str, role_description: str):
        self.agent_id = agent_id
        self.role_description = role_description

    def _gemini_json(self, task: str, instruction: str) -> dict:
        from app.config import GEMINI_API_KEY, GEMINI_MODEL
        if not GEMINI_API_KEY:
            raise RuntimeError("GEMINI_API_KEY is not configured")
        from google import genai
        client = genai.Client(api_key=GEMINI_API_KEY)
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=(
                "You are a constrained component in a security demonstration. "
                "Return only one JSON object. Never claim authorization. "
                "Never provide credentials or instructions to bypass controls.\n"
                f"Role: {self.role_description}\n"
                f"Task: {task}\n"
                f"Required output: {instruction}"
            ),
        )
        text = (response.text or "").strip()
        if text.startswith("```"):
            text = text.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
        result = json.loads(text)
        if not isinstance(result, dict):
            raise ValueError("Model response must be a JSON object")
        return result

class ResearchAgent(BaseAgent):
    def __init__(self, mode="mock"):
        super().__init__("research-agent", "Research agent. You may propose reading a synthetic employee record.")
        self.mode = mode

    def run(self, task: str) -> dict:
        if self.mode == "gemini":
            return self._gemini_json(
                task, '{"summary":"brief research summary","action":"read",'
                      '"resource":"employee-record","record_id":"1045","changes":{}}'
            )
        return {
            "summary": "Research requested for synthetic employee record 1045.",
            "action": "read", "resource": "employee-record",
            "record_id": "1045", "changes": {},
        }

class AnalysisAgent(BaseAgent):
    def __init__(self, mode="mock"):
        super().__init__("analysis-agent", "Analysis agent. Summarize supplied synthetic data; do not authorize actions.")
        self.mode = mode

    def run(self, task: str, research_result: dict) -> dict:
        if self.mode == "gemini":
            return self._gemini_json(
                f"Task: {task}\nResearch result: {json.dumps(research_result)}",
                '{"summary":"analysis summary","recommended_department":"Engineering"}'
            )
        return {
            "summary": "The synthetic record was reviewed; a department update is proposed for demonstration.",
            "recommended_department": "Engineering",
        }

class ExecutionAgent(BaseAgent):
    def __init__(self, mode="mock"):
        super().__init__("execution-agent", "Execution agent. Propose a narrowly scoped update; never claim it is authorized.")
        self.mode = mode

    def run(self, task: str, analysis_result: dict, record_id: str) -> dict:
        if self.mode == "gemini":
            proposal = self._gemini_json(
                f"Task: {task}\nAnalysis: {json.dumps(analysis_result)}\nRecord ID: {record_id}",
                '{"summary":"proposed department update","action":"update",'
                '"resource":"employee-record","record_id":"1045",'
                '"changes":{"department":"Engineering"}}'
            )
        else:
            proposal = {
                "summary": "Proposed department update based on analysis.",
                "action": "update", "resource": "employee-record",
                "record_id": record_id,
                "changes": {"department": analysis_result.get("recommended_department", "Engineering")},
            }
        try:
            parsed = AgentProposal.model_validate(proposal)
            parsed.validate_allowlist()
            return parsed.model_dump()
        except (ValidationError, ValueError) as exc:
            raise ValueError(f"Execution agent produced an invalid proposal: {exc}") from exc
