from vishwakarma.app.models.schemas import WorkflowState, ProjectMetadata

class PhaseController:
    def __init__(self, project: ProjectMetadata):
        self.project = project

    def get_next_state(self) -> WorkflowState:
        if not self.project.confirmed_intent:
            return WorkflowState.NEED_INTENT
        
        if self.project.is_macro and not self.project.selected_sub_strategy:
            return WorkflowState.NEED_SUBSTRATEGY
            
        if not self.project.stakeholder:
            return WorkflowState.NEED_STAKEHOLDER
            
        # Logic to check artifacts would go here (e.g. if matrix exists)
        return self.project.current_state

    def can_proceed_to_matrix(self) -> bool:
        return (
            self.project.confirmed_intent is not None and 
            (not self.project.is_macro or self.project.selected_sub_strategy is not None) and
            self.project.stakeholder is not None
        )

    def transition_to(self, new_state: WorkflowState):
        # Validate transition if necessary
        self.project.current_state = new_state

    def get_allowed_screens(self) -> list[str]:
        # Define which screens are enabled based on state
        allowed = ["Projects", "Strategy Intake", "Settings"]
        
        # Once we have raw intake or confirmed intent, show intent gate
        if self.project.confirmed_intent or self.project.current_state != WorkflowState.DRAFT:
            allowed.append("Intent Gate")
            
        if self.project.confirmed_intent:
            allowed.append("Scope")
            
        if self.project.stakeholder or (self.project.confirmed_intent and not (self.project.is_macro and not self.project.selected_sub_strategy)):
             allowed.append("Stakeholder")
            
        if self.can_proceed_to_matrix():
            allowed.append("Matrix")
            
        # These depend on the state being moved forward by the controllers
        if self.project.current_state in [WorkflowState.VALIDATION_REQUIRED, WorkflowState.VALIDATED, WorkflowState.PLAN_READY, WorkflowState.EXPORTED]:
            allowed.append("Validation")

        if self.project.current_state in [WorkflowState.VALIDATED, WorkflowState.PLAN_READY, WorkflowState.EXPORTED]:
            allowed.append("Plan")

        if self.project.current_state in [WorkflowState.PLAN_READY, WorkflowState.EXPORTED]:
            allowed.append("Export")
            
        return allowed
