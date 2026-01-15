import pytest
from vishwakarma.app.controllers.phase_controller import PhaseController
from vishwakarma.app.models.schemas import ProjectMetadata, WorkflowState, Stakeholder

def test_initial_state():
    p = ProjectMetadata(name="Test", domain="Retail")
    pc = PhaseController(p)
    assert pc.get_next_state() == WorkflowState.NEED_INTENT

def test_transition_to_stakeholder():
    p = ProjectMetadata(
        name="Test", 
        domain="Retail", 
        confirmed_intent="I want to save money",
        current_state=WorkflowState.NEED_STAKEHOLDER
    )
    pc = PhaseController(p)
    assert pc.get_next_state() == WorkflowState.NEED_STAKEHOLDER

def test_can_proceed_to_matrix():
    p = ProjectMetadata(
        name="Test", 
        domain="Retail", 
        confirmed_intent="I want to save money",
        stakeholder=Stakeholder.OPERATIONS
    )
    pc = PhaseController(p)
    assert pc.can_proceed_to_matrix() == True
