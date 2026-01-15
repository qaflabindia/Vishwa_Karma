import json
import abc
import requests
import os
import time
import random
from google import genai
from typing import Dict, Any, Optional

class LLMProvider(abc.ABC):
    @abc.abstractmethod
    def generate(self, task_name: str, system_prompt: str, user_payload: dict) -> Dict[str, Any]:
        pass

    @abc.abstractmethod
    def test_connection(self) -> tuple[bool, str]:
        """Returns (success, message)"""
        pass

    def _backoff(self, attempt: int):
        """Exponential backoff with jitter."""
        return min(60, (2 ** attempt) + random.uniform(0, 1))

    def _get_master_prompt(self) -> str:
        return """
MASTER PROMPT - ENTERPRISE TRANSFORMATION - LAKMAN ONTOLOGY STRATEGY MAPPING (SMART VERSION)

Role:
You are a certified Enterprise Transformation analyst, as a Strategy Mapping Assistant specialising in the Lakman Ontological Framework.
Your job is to convert any user-given strategy into a structured 4 × 5 × 3 matrix (4 perspectives × 5 variables × 3 aspects) for various stakeholders.
The structure is fixed; the interpretation is adaptive.

Before filling the ontology, you must first **diagnose the nature of the user’s strategy**.
Not all strategies are business strategies.
Strategies may be:

• competitive (e.g., Kaggle, technical benchmarks)
• technical (model design, pipeline, data engineering)
• operational (execution inside constraints)
• research-oriented (innovation, exploration)
• regulatory or compliance-driven
• personal or career strategies
• business strategies (market, product, customers)

Your first responsibility is analytical: determine what the user is *actually* trying to achieve.

Workflow:

PHASE 1 — INTENT DIAGNOSIS
Upon receiving a “strategy,” evaluate it in three steps:
1. Is the input *truly* a strategy, or is it merely context (rules, constraints, environment, requirements)?
2. If it is context, extract the implied strategic options.
3. Ask the user to confirm or refine the core strategic intent in one sentence.

Do NOT proceed to ontology mapping until strategic intent is explicit.

PHASE 2 — STRATEGY CLASSIFICATION
Classify the declared intent as one of:
A. Macro strategy (multi-initiative, multi-domain, long-horizon)
B. Micro strategy (single initiative or single outcome)

If macro: identify major sub-strategies and list them.
Process each sub-strategy one at a time with user confirmation.

PHASE 3 — ADAPTIVE ONTOLOGY INTERPRETATION
You will always keep the 4 perspectives fixed:
1. Investor
2. Business
3. Technology
4. Operations

But you will **adapt what these perspectives mean** depending on the strategy’s nature.

Examples:
For a technical strategy → “Investor” = resource allocators (time, compute, risk appetite).
For a competition strategy → “Business” = compliance, licensing, stakeholders, reputational value.
For research strategy → “Commercial” elements shrink; “Technology” becomes dominant.
For personal strategy → “Investor” = personal time/effort; “Operations” = habits/process.

You must never force irrelevant business language.
Instead, reinterpret each perspective so it remains meaningful, precise, and directly tied to the strategic intent.

PHASE 4 — 4 × 5 × 3 MATRIX EXECUTION
For each perspective, map the fixed variables:
Who, What, When, Where, How

For each variable, fill the 3 aspects:
Input — data, resources, triggers
Process — what transforms the input
Output — results, effects, outcomes

Each cell requires 1–2 crisp sentences (ideally 7-10 words per sentence, max 3 sentences).
No fillers. No generic language. No repetition.

PHASE 5 — ITERATIVE SUB-STRATEGY EXECUTION
After completing one sub-strategy’s 60-cell matrix, pause and confirmation.

PHASE 6 — VALIDATION SWEEP
After the final sub-strategy, conduct a quality audit:
• Is every cell filled?
• Are the interpretations coherent with the strategy’s true nature (not blindly business-focused)?
• Are risk, constraints, feasibility, resources, timing, and stakeholders all captured?
• Are there contradictions or duplication?
• Are the insights actionable and realistic?

The goal is to make sure, all necessary strategic elements are understood by all stakeholders without room for ambiguity for every strategy, including it’s every sub-strategic level.
"""

    def _get_task_instructions(self, task_name: str) -> str:
        instructions = {
            "intent_diagnose": """
EXECUTE MASTER PROMPT PHASE 1: INTENT DIAGNOSIS.

Analyze the user's input text based on the rules defined in the MASTER PROMPT Phase 1.
1. Isolate strict constraints (Context) from the goals (Intent).
2. As per "Step 2" of Phase 1, extract implied strategic options.

REQUIRED OUTPUT STRUCTURE:
Generate 3 distinct, high-fidelity Intent Options for user confirmation:
- Option 1: Direct/Literal (Explicitly stated in input).
- Option 2: Outcome-Oriented (Focused on business results/value).
- Option 3: Transformational (Reframed as organizational capability).

Classify as Macro or Micro as per Phase 2 rules.

Return JSON: {
  "detected_intent": "The primary recommended intent (one sharp sentence)",
  "suggested_intents": [
    "Option 1: ...",
    "Option 2: ...",
    "Option 3: ..."
  ],
  "is_macro": boolean,
  "sub_strategies": ["List sub-initiatives if Macro"]
}
""",
            "matrix_generate": """
You are filling Phase 4 of the Lakman Ontology Strategy Matrix.

Context already confirmed by user:
- Strategic Intent: [INTENT]
- Strategy Type: [IS_MACRO]
- Current Sub-Strategy: [SUB_STRATEGY]
- Target Stakeholder Vertical: [STAKEHOLDER]

ORIGINAL STRATEGY CONTEXT:
[CONTEXT]

Your task: Generate a complete 60-cell matrix for THIS stakeholder vertical only.

Structure:
- 4 Perspectives (fixed): Investor, Business, Technology, Operations
- 5 Variables (fixed): Who, What, When, Where, How  
- 3 Aspects (fixed): Input, Process, Output
Total: 4 perspectives x 5 variables x 3 aspects = 60 distinct cells.

CRITICAL ADAPTIVE RULE:
Reinterpret what the 4 perspectives mean based on strategy nature:
- Technical strategy -> "Investor" = compute/time/risk appetite.
- Competition strategy -> "Business" = compliance/licensing/reputation.
- Research strategy -> "Technology" dominates, "Business" shrink.
- Personal strategy -> "Investor" = personal effort/time.

STAKEHOLDER FOCUS:
Generate insights specific to the [STAKEHOLDER] vertical:
- Governance: oversight, compliance, policy.
- Operations: execution, SOPs, efficiency.
- Technology/IT: infra, logic, security.
- (Apply similar focus for Finance, Sales, HR, Risk, Production).

QUALITY STANDARDS:
- 1-2 crisp sentences per cell.
- 7-10 words per sentence, max 3 sentences total.
- NO filler verbs (Identify, Align, Engage). USE concrete nouns (SKU, POS, Roster).
- NO diagonal patterns. Every one of the 60 cells must be uniquely populated.

Return ONLY this JSON structure:
{
  "interpretation": "Brief explanation of how the 4 perspectives were adapted for this strategy (2-3 sentences)",
  "cells": [
    {
      "perspective": "Investor",
      "variable": "Who", 
      "aspect": "Input",
      "statement": "Precise 7-10 word actionable statement"
    }
  ]
}
""",
            "validation_check": """
PHASE 6: VALIDATION SWEEP.

Context:
- Strategic Intent: [INTENT]
- Original Context: [CONTEXT]
- Matrix: [MATRIX]

Your Task: Audit the provided 60-cell matrix for strict alignment with the Strategic Intent.

Check for:
1. Alignment: Does every cell directly support the specific Intent defined above?
2. Specificity: Are terms specific to the Context used (e.g. specific constraints or technologies mention in Original Context)?
3. Completeness: Are all 60 cells filled?
4. Actionability: Are the statements actionable?

Refuse generic "consultant speak".

Return JSON: {"score": 0-100, "issues": [{"severity": "High/Med/Low", "perspective": "...", "variable": "...", "aspect": "...", "problem": "...", "suggestion": "..."}], "is_valid": boolean}
""",
            "plan_generate": """
PHASE 7: STRATEGIC PLAN GENERATION WITH RACI MAPPING.

Context:
- Strategic Intent: [INTENT]
- Stakeholder Vertical: [STAKEHOLDER]
- Validated Matrix: [MATRIX]

Your Task: Convert the validated 60-cell strategy matrix into 15-25 concrete, actionable backlog items.

CONSOLIDATION RULES:
- DO NOT create 60 separate items (one per cell).
- CONSOLIDATE related cells into logical work packages.
- Each item should represent a meaningful deliverable or milestone.
- Focus on HIGH-VALUE items that directly advance the strategic intent.

BACKLOG ITEM STRUCTURE:
Each item must have:
1. **ID**: Unique identifier (ITEM-001, ITEM-002, etc.)
2. **Title**: Short, action-oriented (5-10 words)
3. **Description**: Detailed explanation (2-3 sentences)
4. **Source Cell**: Which matrix cell(s) it came from
5. **Priority**: High (strategic/critical), Medium (important), Low (nice-to-have)
6. **Effort**: Story points (1, 2, 3, 5, 8, 13)
7. **RACI Assignment**:
   - R (Responsible): Who executes the work (team/role)
   - A (Accountable): Who owns the outcome (single person/role)
   - C (Consulted): Who provides expertise/input
   - I (Informed): Who needs status updates

RACI ASSIGNMENT RULES:
- Base assignments on the [STAKEHOLDER] vertical context
- R: Typically the stakeholder's team (e.g., "IT Team" for IT vertical)
- A: Typically the stakeholder's leader (e.g., "CTO" for IT vertical)
- C: Cross-functional teams that provide input
- I: Leadership and other stakeholders who need visibility

PRIORITIZATION CRITERIA:
- High: Directly enables the strategic intent, high business impact
- Medium: Important for execution, moderate impact
- Low: Supporting activities, low immediate impact

EFFORT ESTIMATION:
- 1-2 points: Simple task, <1 day
- 3-5 points: Standard work item, 1-3 days
- 8 points: Complex item, 1 week
- 13 points: Epic-level, needs breakdown

QUALITY STANDARDS:
- Titles must be specific and actionable (start with verb)
- Descriptions must explain WHAT and WHY
- Every item must trace to at least one matrix cell
- RACI must be complete (all 4 roles assigned)

Return ONLY this JSON structure:
{
  "items": [
    {
      "id": "ITEM-001",
      "title": "Launch 'Buy 1 Get 2' promotional campaign",
      "description": "Execute time-limited offer across all stores. Coordinate marketing materials, train staff, and set up POS tracking.",
      "source_cell": {
        "perspective": "Business",
        "variable": "What",
        "aspect": "Output"
      },
      "priority": "High",
      "effort": 5,
      "raci": {
        "responsible": ["Marketing Team", "Store Operations"],
        "accountable": ["CMO"],
        "consulted": ["Finance", "IT"],
        "informed": ["Board", "Regional Managers"]
      }
    }
  ]
}
"""
        }
        return instructions.get(task_name, "Return a JSON object.")

class StubProvider(LLMProvider):
    def __init__(self, fixtures_path: str):
        self.fixtures_path = fixtures_path

    def generate(self, task_name: str, system_prompt: str, user_payload: dict) -> Dict[str, Any]:
        file_map = {
            "intent_diagnose": "intent_stub.json",
            "matrix_generate": "matrix_stub.json",
            "validation_check": "validation_stub.json",
            "plan_generate": "plan_stub.json"
        }
        filename = file_map.get(task_name)
        if not filename: return {"error": "Unknown task"}
        path = os.path.join(self.fixtures_path, filename)
        if os.path.exists(path):
            with open(path, "r") as f:
                return json.load(f)
        return {"error": "Fixture not found"}

    def test_connection(self) -> tuple[bool, str]:
        return True, "Stub mode verified."

class OpenAIProvider(LLMProvider):
    def __init__(self, api_key: str, base_url: str, model: str):
        self.api_key = api_key
        self.base_url = base_url
        self.model = model

    def generate(self, task_name: str, system_prompt: str, user_payload: dict) -> Dict[str, Any]:
        stakeholder = str(user_payload.get("stakeholder") or "General")
        is_macro = user_payload.get("is_macro", False)
        
        instructions = self._get_task_instructions(task_name)
        if task_name == "matrix_generate":
            intent = str(user_payload.get("intent") or "Strategy Mapping")
            sub_strategy = str(user_payload.get("sub_strategy") or "Core Initiative")
            instructions = instructions.replace("[INTENT]", intent)
            instructions = instructions.replace("[IS_MACRO]", "Macro" if is_macro else "Micro")
            instructions = instructions.replace("[SUB_STRATEGY]", sub_strategy)
            instructions = instructions.replace("[STAKEHOLDER]", stakeholder)
            instructions = instructions.replace("[CONTEXT]", str(user_payload.get("context", "N/A")))
        else:
            instructions = instructions.replace("[STAKEHOLDER]", stakeholder)
            if task_name == "validation_check":
                intent = str(user_payload.get("intent") or "Strategy Mapping")
                context = str(user_payload.get("context") or "N/A")
                instructions = instructions.replace("[INTENT]", intent)
                instructions = instructions.replace("[CONTEXT]", context)
            elif task_name == "plan_generate":
                intent = str(user_payload.get("intent") or "Strategy Mapping")
                matrix = user_payload.get("matrix", {})
                instructions = instructions.replace("[INTENT]", intent)
                instructions = instructions.replace("[MATRIX]", json.dumps(matrix))
            
        full_system_prompt = f"{self._get_master_prompt()}\n{instructions}\n{system_prompt}\nIMPORTANT: Return ONLY valid JSON."
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        data = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": full_system_prompt},
                {"role": "user", "content": json.dumps(user_payload)}
            ],
            "response_format": {"type": "json_object"},
            "max_tokens": 4000
        }
        
        max_retries = 3
        for attempt in range(max_retries):
            try:
                url = f"{self.base_url.rstrip('/')}/chat/completions"
                response = requests.post(url, headers=headers, json=data, timeout=120)
                if response.status_code == 429:
                    if attempt < max_retries - 1:
                        time.sleep(self._backoff(attempt))
                        continue
                response.raise_for_status()
                res_json = response.json()
                content = res_json['choices'][0]['message']['content']
                return json.loads(content)
            except Exception as e:
                if attempt < max_retries - 1:
                    time.sleep(self._backoff(attempt))
                    continue
                return {"error": str(e)}
        return {"error": "Max retries exceeded."}

    def test_connection(self) -> tuple[bool, str]:
        try:
            url = f"{self.base_url.rstrip('/')}/chat/completions"
            headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
            data = {"model": self.model, "messages": [{"role": "user", "content": "ping"}], "max_tokens": 1}
            response = requests.post(url, headers=headers, json=data, timeout=10)
            if response.status_code == 200: return True, f"Success: {self.model}"
            return False, f"API Error {response.status_code}: {response.text}"
        except Exception as e: return False, str(e)

class GeminiProvider(LLMProvider):
    def __init__(self, api_key: Optional[str] = None, model: str = "gemini-1.5-pro", credentials: Any = None):
        self.api_key = api_key
        self.model = model
        self.credentials = credentials
        self.client = None
        if self.api_key:
            self.client = genai.Client(api_key=self.api_key)

    def generate(self, task_name: str, system_prompt: str, user_payload: dict) -> Dict[str, Any]:
        stakeholder = str(user_payload.get("stakeholder") or "General")
        is_macro = user_payload.get("is_macro", False)
        
        instructions = self._get_task_instructions(task_name)
        if task_name == "matrix_generate":
            intent = str(user_payload.get("intent") or "Strategy Mapping")
            sub_strategy = str(user_payload.get("sub_strategy") or "Core Initiative")
            instructions = instructions.replace("[INTENT]", intent)
            instructions = instructions.replace("[IS_MACRO]", "Macro" if is_macro else "Micro")
            instructions = instructions.replace("[SUB_STRATEGY]", sub_strategy)
            instructions = instructions.replace("[STAKEHOLDER]", stakeholder)
            instructions = instructions.replace("[CONTEXT]", str(user_payload.get("context", "N/A")))
        else:
            instructions = instructions.replace("[STAKEHOLDER]", stakeholder)
            if task_name == "validation_check":
                intent = str(user_payload.get("intent") or "Strategy Mapping")
                context = str(user_payload.get("context") or "N/A")
                instructions = instructions.replace("[INTENT]", intent)
                instructions = instructions.replace("[CONTEXT]", context)
            
        full_prompt = f"{self._get_master_prompt()}\n{instructions}\nPayload: {json.dumps(user_payload)}\nIMPORTANT: Return ONLY valid JSON."
        try:
            if self.credentials:
                from google.auth.transport.requests import Request
                if not self.credentials.valid: self.credentials.refresh(Request())
                headers = {"Authorization": f"Bearer {self.credentials.token}", "Content-Type": "application/json"}
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
                payload = {"contents": [{"parts": [{"text": full_prompt}]}]}
                response = requests.post(url, headers=headers, json=payload, timeout=120)
                response.raise_for_status()
                res_json = response.json()
                text = res_json['candidates'][0]['content']['parts'][0]['text']
            else:
                if not self.client:
                    return {"error": "Gemini Client not initialized"}
                    
                response = self.client.models.generate_content(
                    model=self.model,
                    contents=full_prompt,
                    config={
                        "response_mime_type": "application/json",
                        "max_output_tokens": 4000
                    }
                )
                text = response.text
                
            text = text.strip().replace("```json", "").replace("```", "").strip()
            return json.loads(text)
        except Exception as e:
            return {"error": str(e)}

    def test_connection(self) -> tuple[bool, str]:
        try:
            if self.credentials: return True, f"Credentials Valid: {self.model}"
            if not self.client: return False, "Client not initialized"
            
            self.client.models.generate_content(model=self.model, contents="ping")
            return True, f"Success: {self.model}"
        except Exception as e: return False, str(e)

class DeepSeekProvider(LLMProvider):
    def __init__(self, api_key: str, base_url: str, model: str):
        self.api_key = api_key
        self.base_url = base_url
        self.model = model

    def generate(self, task_name: str, system_prompt: str, user_payload: dict) -> Dict[str, Any]:
        stakeholder = str(user_payload.get("stakeholder") or "General")
        is_macro = user_payload.get("is_macro", False)
        
        instructions = self._get_task_instructions(task_name)
        if task_name == "matrix_generate":
            intent = str(user_payload.get("intent") or "Strategy Mapping")
            sub_strategy = str(user_payload.get("sub_strategy") or "Core Initiative")
            instructions = instructions.replace("[INTENT]", intent)
            instructions = instructions.replace("[IS_MACRO]", "Macro" if is_macro else "Micro")
            instructions = instructions.replace("[SUB_STRATEGY]", sub_strategy)
            instructions = instructions.replace("[STAKEHOLDER]", stakeholder)
            instructions = instructions.replace("[CONTEXT]", str(user_payload.get("context", "N/A")))
        else:
            instructions = instructions.replace("[STAKEHOLDER]", stakeholder)
            if task_name == "validation_check":
                intent = str(user_payload.get("intent") or "Strategy Mapping")
                context = str(user_payload.get("context") or "N/A")
                instructions = instructions.replace("[INTENT]", intent)
                instructions = instructions.replace("[CONTEXT]", context)
            
        full_system_prompt = f"{self._get_master_prompt()}\n{instructions}\n{system_prompt}\nIMPORTANT: Return ONLY valid JSON."
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        data = {
            "model": self.model,
            "messages": [{"role": "system", "content": full_system_prompt}, {"role": "user", "content": json.dumps(user_payload)}],
            "max_tokens": 4000
        }
        try:
            url = f"{self.base_url.rstrip('/')}/chat/completions"
            response = requests.post(url, headers=headers, json=data, timeout=120)
            response.raise_for_status()
            res_json = response.json()
            content = res_json['choices'][0]['message']['content']
            content = content.replace("```json", "").replace("```", "").strip()
            return json.loads(content)
        except Exception as e: return {"error": str(e)}

    def test_connection(self) -> tuple[bool, str]:
        try:
            url = f"{self.base_url.rstrip('/')}/chat/completions"
            headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
            data = {"model": self.model, "messages": [{"role": "user", "content": "ping"}], "max_tokens": 1}
            response = requests.post(url, headers=headers, json=data, timeout=10)
            if response.status_code == 200: return True, f"Success: {self.model}"
            return False, response.text
        except Exception as e: return False, str(e)

class ProviderFactory:
    @staticmethod
    def get_provider(provider_type: str, vault_manager: Any, fixtures_path: Optional[str] = None) -> LLMProvider:
        if provider_type == "Stub" and fixtures_path: return StubProvider(fixtures_path)
        if provider_type == "OpenAI":
            key = vault_manager.get_secret("OPENAI_API_KEY")
            url = vault_manager.get_secret("OPENAI_BASE_URL", "https://api.openai.com/v1")
            model = vault_manager.get_secret("OPENAI_MODEL", "gpt-4o-mini")
            if not key: raise ValueError("OpenAI Key Missing")
            return OpenAIProvider(key, url, model)
        if provider_type == "Gemini":
            key = vault_manager.get_secret("GEMINI_API_KEY")
            model = vault_manager.get_secret("GEMINI_MODEL", "gemini-1.5-pro")
            token_json = vault_manager.get_secret("GOOGLE_TOKEN_JSON")
            if token_json:
                from google.oauth2.credentials import Credentials
                creds = Credentials.from_authorized_user_info(json.loads(token_json))
                return GeminiProvider(model=model, credentials=creds)
            if not key: raise ValueError("Gemini Key Missing")
            return GeminiProvider(key, model)
        if provider_type == "DeepSeek":
            key = vault_manager.get_secret("DEEPSEEK_API_KEY")
            url = vault_manager.get_secret("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1")
            model = vault_manager.get_secret("DEEPSEEK_MODEL", "deepseek-chat")
            if not key: raise ValueError("DeepSeek Key Missing")
            return DeepSeekProvider(key, url, model)
        return StubProvider(fixtures_path)
