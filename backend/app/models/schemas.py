from pydantic import BaseModel, field_validator
from typing import Any, Optional
from datetime import datetime
import re


EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class UserRegister(BaseModel):
    name: str
    email: str
    password: str

    @field_validator("name")
    @classmethod
    def name_valid(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 2:
            raise ValueError("name must be at least 2 characters")
        if len(v.encode("utf-8")) > 128:
            raise ValueError("name must be at most 128 bytes")
        return v

    @field_validator("email")
    @classmethod
    def email_valid(cls, v: str) -> str:
        v = v.strip().lower()
        if not EMAIL_RE.match(v):
            raise ValueError("invalid email format")
        return v

    @field_validator("password")
    @classmethod
    def password_valid(cls, v: str) -> str:
        encoded = v.encode("utf-8")
        if len(encoded) < 8:
            raise ValueError("password must be at least 8 characters")
        if len(encoded) > 72:
            raise ValueError("password must be at most 72 bytes (bcrypt limit)")
        return v


class UserLogin(BaseModel):
    email: str
    password: str

    @field_validator("email")
    @classmethod
    def email_valid(cls, v: str) -> str:
        return v.strip().lower()


class UserOut(BaseModel):
    id: str
    name: str
    email: str
    created_at: datetime

    class Config:
        from_attributes = True


class TeamCreate(BaseModel):
    name: str
    pattern: Optional[str] = "sequential"
    agent_ids: list[str] = []

    @field_validator("name")
    @classmethod
    def name_valid(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 2:
            raise ValueError("name must be at least 2 characters")
        if len(v.encode("utf-8")) > 128:
            raise ValueError("name must be at most 128 bytes")
        return v


SUPPORTED_LLM_MODELS = {
    "openai/gpt-oss-20b",
    "openai/gpt-4o",
    "openai/gpt-4-turbo",
    "anthropic/claude-3-5-sonnet",
    "anthropic/claude-3-opus",
    "groq/mixtral-8x7b-32768",
    "groq/llama-3.1-70b-versatile",
    "groq/llama-3.1-8b-versatile",
}

class AgentCreate(BaseModel):
    name: str
    role: Optional[str] = None
    system_prompt: Optional[str] = None
    tools: list[str] = []
    llm_model: Optional[str] = "openai/gpt-oss-20b"
    temperature: float = 0.7

    @field_validator("temperature")
    @classmethod
    def temperature_valid(cls, v: float) -> float:
        if v < 0 or v > 2:
            raise ValueError("temperature must be between 0 and 2")
        return v

    @field_validator("llm_model")
    @classmethod
    def llm_model_valid(cls, v: str) -> str:
        if v not in SUPPORTED_LLM_MODELS:
            raise ValueError(
                f"llm_model must be one of: {', '.join(sorted(SUPPORTED_LLM_MODELS))}"
            )
        return v

    @field_validator("name")
    @classmethod
    def name_valid(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 2:
            raise ValueError("name must be at least 2 characters")
        if len(v.encode("utf-8")) > 128:
            raise ValueError("name must be at most 128 bytes")
        return v

    @field_validator("system_prompt")
    @classmethod
    def system_prompt_valid(cls, v: str) -> str:
        if v is not None and len(v.encode("utf-8")) > 2048:
            raise ValueError("system_prompt must be at most 2048 bytes")
        return v


class TaskCreate(BaseModel):
    team_id: str
    description: str
    framework: Optional[str] = "langgraph"
    require_approval: bool = False  # pause after planning for human approval


class TaskRunRequest(BaseModel):
    input: Any = None
    require_approval: bool = False  # C10: pause after planning for human approval


class TaskResumeRequest(BaseModel):
    approval: bool = True
    feedback: Optional[str] = None  # required context when rejecting the plan


class AgentFromTemplate(BaseModel):
    template_key: str
    name: str
    system_prompt: Optional[str] = None  # optional custom override
    llm_model: Optional[str] = "openai/gpt-oss-20b"
    temperature: float = 0.7

    @field_validator("temperature")
    @classmethod
    def temperature_valid(cls, v: float) -> float:
        if v < 0 or v > 2:
            raise ValueError("temperature must be between 0 and 2")
        return v

    @field_validator("llm_model")
    @classmethod
    def llm_model_valid(cls, v: str) -> str:
        if v not in SUPPORTED_LLM_MODELS:
            raise ValueError(
                f"llm_model must be one of: {', '.join(sorted(SUPPORTED_LLM_MODELS))}"
            )
        return v

    @field_validator("name")
    @classmethod
    def name_valid(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 2:
            raise ValueError("name must be at least 2 characters")
        if len(v.encode("utf-8")) > 128:
            raise ValueError("name must be at most 128 bytes")
        return v

    @field_validator("system_prompt")
    @classmethod
    def system_prompt_valid(cls, v: str) -> str:
        if v is not None and len(v.encode("utf-8")) > 2048:
            raise ValueError("system_prompt must be at most 2048 bytes")
        return v


class AgentOut(BaseModel):
    id: str
    name: str
    role: Optional[str] = None
    system_prompt: Optional[str] = None
    tools: list[str] = []
    llm_model: str
    temperature: float

    class Config:
        from_attributes = True


class AgentUpdate(BaseModel):
    name: Optional[str] = None
    role: Optional[str] = None
    system_prompt: Optional[str] = None
    tools: Optional[list[str]] = None
    llm_model: Optional[str] = None
    temperature: Optional[float] = None

    @field_validator("temperature")
    @classmethod
    def temperature_valid(cls, v: float | None) -> float | None:
        if v is not None and (v < 0 or v > 2):
            raise ValueError("temperature must be between 0 and 2")
        return v

    @field_validator("llm_model")
    @classmethod
    def llm_model_valid(cls, v: str | None) -> str | None:
        if v is not None and v not in SUPPORTED_LLM_MODELS:
            raise ValueError(
                f"llm_model must be one of: {', '.join(sorted(SUPPORTED_LLM_MODELS))}"
            )
        return v

    @field_validator("name")
    @classmethod
    def name_valid(cls, v: str | None) -> str | None:
        if v is not None:
            v = v.strip()
            if len(v) < 2:
                raise ValueError("name must be at least 2 characters")
            if len(v.encode("utf-8")) > 128:
                raise ValueError("name must be at most 128 bytes")
        return v

    @field_validator("system_prompt")
    @classmethod
    def system_prompt_valid(cls, v: str | None) -> str | None:
        if v is not None and len(v.encode("utf-8")) > 2048:
            raise ValueError("system_prompt must be at most 2048 bytes")
        return v


class TeamOut(BaseModel):
    id: str
    name: str
    pattern: Optional[str] = None
    agent_ids: list[str] = []
    created_at: datetime

    class Config:
        from_attributes = True


class TeamUpdate(BaseModel):
    name: Optional[str] = None
    pattern: Optional[str] = None
    agent_ids: Optional[list[str]] = None

    @field_validator("name")
    @classmethod
    def name_valid(cls, v: str | None) -> str | None:
        if v is not None:
            v = v.strip()
            if len(v) < 2:
                raise ValueError("name must be at least 2 characters")
            if len(v.encode("utf-8")) > 128:
                raise ValueError("name must be at most 128 bytes")
        return v


class TaskOut(BaseModel):
    id: str
    team_id: Optional[str] = None
    description: Optional[str] = None
    status: str
    final_output: Optional[str] = None
    framework: str
    require_approval: bool = False
    created_at: datetime

    class Config:
        from_attributes = True


class AgentOutputOut(BaseModel):
    id: str
    agent_name: str
    content: Optional[str] = None
    quality_score: Optional[float] = None
    revision_round: int = 0
    created_at: datetime

    class Config:
        from_attributes = True
