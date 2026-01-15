from typing import List, Optional, Dict
from pydantic import BaseModel, Field
from enum import Enum

class WorkflowState(str, Enum):
    DRAFT = "DRAFT"
    NEED_INTENT = "NEED_INTENT"
    NEED_SCOPE = "NEED_SCOPE"
    NEED_SUBSTRATEGY = "NEED_SUBSTRATEGY"
    NEED_STAKEHOLDER = "NEED_STAKEHOLDER"
    MATRIX_READY = "MATRIX_READY"
    VALIDATION_REQUIRED = "VALIDATION_REQUIRED"
    VALIDATED = "VALIDATED"
    PLAN_READY = "PLAN_READY"
    EXPORTED = "EXPORTED"

class Stakeholder(str, Enum):
    GOVERNANCE = "Governance"
    OPERATIONS = "Operations"
    PRODUCTION = "Production"
    SALES = "Sales"
    FINANCE = "Finance"
    IT = "IT"
    HR = "HR"
    RISK = "Risk"

class IntentDiagnosis(BaseModel):
    is_strategy: bool
    detected_intent: str
    suggested_intents: List[str]
    confidence: float

class MatrixCell(BaseModel):
    statement: str = Field(..., description="1-2 crisp sentences")
    perspective: str
    variable: str
    aspect: str

class MatrixArtifact(BaseModel):
    version: int
    cells: List[MatrixCell]
    stakeholder: str

class ValidationIssue(BaseModel):
    severity: str # "HIGH", "MEDIUM", "LOW"
    perspective: str
    variable: str
    aspect: str
    problem: str
    suggestion: str

class ValidationReport(BaseModel):
    issues: List[ValidationIssue]
    is_valid: bool

class TaskItem(BaseModel):
    id: str
    title: str
    owner_role: str
    effort_bucket: str # "S", "M", "L"
    dependencies: List[str] = []

class StoryItem(BaseModel):
    id: str
    title: str
    tasks: List[TaskItem]

class EpicItem(BaseModel):
    id: str
    title: str
    stories: List[StoryItem]

class KPI(BaseModel):
    name: str
    target: str
    frequency: str
    owner: str

class Risk(BaseModel):
    risk: str
    impact: str
    likelihood: str
    mitigation: str
    owner: str

class RoadmapItem(BaseModel):
    bucket: str # "Now", "Next", "Later"
    item_type: str # "Epic", "Milestone"
    item_id: str
    title: str

class PlanArtifact(BaseModel):
    epics: List[EpicItem]
    kpis: List[KPI]
    risks: List[Risk]
    roadmap: List[RoadmapItem]

class ProjectMetadata(BaseModel):
    id: Optional[int] = None
    name: str
    domain: str
    constraints: Optional[str] = ""
    current_state: WorkflowState = WorkflowState.DRAFT
    research_text: Optional[str] = ""
    confirmed_intent: Optional[str] = None
    is_macro: bool = False
    sub_strategies: List[str] = []
    selected_sub_strategy: Optional[str] = None
    stakeholder: Optional[str] = None
