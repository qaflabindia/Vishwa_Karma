import sys
import os
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QListWidget, QStackedWidget, QLabel, QStatusBar
)
from PySide6.QtCore import Qt

from vishwakarma.app.ui.screens.projects_screen import ProjectsScreen
from vishwakarma.app.ui.screens.dashboard_screen import DashboardScreen
from vishwakarma.app.ui.screens.intake_screen import StrategyIntakeScreen
from vishwakarma.app.ui.screens.intent_gate_screen import IntentGateScreen
from vishwakarma.app.ui.screens.scope_screen import ScopeScreen
from vishwakarma.app.ui.screens.stakeholder_screen import StakeholderScreen
from vishwakarma.app.ui.screens.matrix_screen import MatrixScreen
from vishwakarma.app.ui.screens.validation_screen import ValidationScreen
from vishwakarma.app.ui.screens.plan_screen import PlanScreen
from vishwakarma.app.ui.screens.settings_screen import SettingsScreen
from vishwakarma.app.controllers.phase_controller import PhaseController
from vishwakarma.app.models.schemas import WorkflowState

class MainWindow(QMainWindow):
    def __init__(self, db_manager, vault):
        super().__init__()
        self.db_manager = db_manager
        self.vault = vault
        self.current_project = None
        
        self.setWindowTitle("Vishwakarma - Strategy Orchestration Engine")
        self.resize(1200, 800)
        
        # Main Layout
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)
        
        # Left Navigation
        self.nav_list = QListWidget()
        self.nav_list.setFixedWidth(200)
        self.nav_list.currentRowChanged.connect(self.on_nav_change)
        
        nav_items = [
            "Projects", "Dashboard", "Strategy Intake", "Intent Gate", 
            "Scope", "Stakeholder", "Matrix", "Validation", "Plan", 
            "Settings"
        ]
        self.nav_list.addItems(nav_items)
        main_layout.addWidget(self.nav_list)
        
        self.nav_list.setStyleSheet("""
            QListWidget {
                background-color: #2c3e50;
                color: #ecf0f1;
                font-size: 14px;
                border: none;
            }
            QListWidget::item {
                padding: 15px;
            }
            QListWidget::item:selected {
                background-color: #3498db;
            }
            QListWidget::item:disabled {
                color: #7f8c8d;
            }
        """)

        # Main Content Area
        self.stack = QStackedWidget()
        
        # Initialize Screens
        self.screens = {}
        
        self.screens["Projects"] = ProjectsScreen(self.db_manager, self.on_project_selected)
        self.screens["Dashboard"] = DashboardScreen(self.db_manager, self.navigate_to_current_logic_gate)
        self.screens["Strategy Intake"] = StrategyIntakeScreen(self.db_manager, self.vault, self.on_analysis_finished)
        self.screens["Intent Gate"] = IntentGateScreen(self.on_intent_confirmed)
        self.screens["Scope"] = ScopeScreen(self.on_scope_confirmed)
        self.screens["Stakeholder"] = StakeholderScreen(self.on_stakeholder_confirmed)
        self.screens["Matrix"] = MatrixScreen(self.db_manager, self.vault, self.on_matrix_generated, self.return_to_stakeholder)
        self.screens["Validation"] = ValidationScreen(self.db_manager, self.vault, self.on_validated)
        self.screens["Plan"] = PlanScreen(self.db_manager, self.vault, self.on_plan_generated)
        self.screens["Settings"] = SettingsScreen(self.vault, self.db_manager, self.on_app_reset)
        
        for name in nav_items:
            self.stack.addWidget(self.screens[name])
            
        main_layout.addWidget(self.stack)
        
        self.status = QStatusBar()
        self.setStatusBar(self.status)
        self.status.showMessage("Ready. Select or Create a Project to begin.")
        
        self.update_nav_state()

    def on_nav_change(self, index):
        self.stack.setCurrentIndex(index)
        
        # Refresh screens when navigating to them
        if index == 0:  # Projects
            self.screens["Projects"].refresh_projects()
        
        if self.current_project:
            if index == 1:  # Dashboard
                self.screens["Dashboard"].set_project(self.current_project)
            elif index == 7:  # Validation
                self.screens["Validation"].set_project(self.current_project)
            elif index == 8:  # Plan
                self.screens["Plan"].set_project(self.current_project)

    def on_app_reset(self):
        """Handle full application reset state"""
        self.current_project = None
        self.screens["Projects"].refresh_projects()
        
        # Reset all logic/state in PhaseController implicitly by having no project
        self.update_nav_state()
        
        # Go to Projects screen
        self.nav_list.setCurrentRow(0)
        
        self.status.showMessage("Application has been factory reset.")

    def update_nav_state(self):
        # Initial lock: everything except Projects and Settings is disabled until a project is loaded
        for i in range(self.nav_list.count()):
            item = self.nav_list.item(i)
            name = item.text()
            if name in ["Projects", "Settings"]:
                item.setFlags(item.flags() | Qt.ItemIsEnabled)
            else:
                if self.current_project:
                    # Use PhaseController to determine allowed screens
                    allowed = PhaseController(self.current_project).get_allowed_screens()
                    # Add Dashboard if project selected
                    if "Dashboard" not in allowed: allowed.append("Dashboard")
                    
                    if name in allowed:
                        item.setFlags(item.flags() | Qt.ItemIsEnabled)
                    else:
                        item.setFlags(item.flags() & ~Qt.ItemIsEnabled)
                else:
                    item.setFlags(item.flags() & ~Qt.ItemIsEnabled)

    def on_project_selected(self, project):
        self.current_project = project
        self.status.showMessage(f"Active Project: {project.name}")
        
        # Update project data in all screens
        for screen in self.screens.values():
            if hasattr(screen, "set_project"):
                screen.set_project(project)
            
        self.update_nav_state()
        self.nav_list.setCurrentRow(1) # Jump to Dashboard

    def navigate_to_current_logic_gate(self):
        """Smart navigation to the furthest available stage."""
        project = self.current_project
        if not project: return
        
        if project.confirmed_intent:
            if not project.stakeholder:
                self.nav_list.setCurrentRow(4) # Scope
            else:
                self.nav_list.setCurrentRow(6) # Matrix
        elif project.research_text:
            self.nav_list.setCurrentRow(3) # Intent Gate
        else:
            self.nav_list.setCurrentRow(2) # Intake

    def on_analysis_finished(self, result):
        suggestions = result.get("suggested_intents", [])
        self.screens["Intent Gate"].set_suggestions(suggestions)
        self.nav_list.setCurrentRow(3) # Move to Intent Gate

    def on_intent_confirmed(self, intent):
        if not self.current_project: return
        self.current_project.confirmed_intent = intent
        self.current_project.current_state = WorkflowState.NEED_SCOPE
        self.db_manager.update_project(self.current_project)
        self.on_project_selected(self.current_project)
        self.nav_list.setCurrentRow(4) # Scope

    def on_scope_confirmed(self, is_macro, selected_sub):
        if not self.current_project: return
        self.current_project.is_macro = is_macro
        self.current_project.selected_sub_strategy = selected_sub
        self.current_project.current_state = WorkflowState.NEED_STAKEHOLDER
        self.db_manager.update_project(self.current_project)
        self.on_project_selected(self.current_project)
        self.nav_list.setCurrentRow(5) # Stakeholder

    def on_stakeholder_confirmed(self, stakeholder):
        if not self.current_project: return
        self.current_project.stakeholder = stakeholder.value if hasattr(stakeholder, "value") else str(stakeholder)
        self.current_project.current_state = WorkflowState.MATRIX_READY
        self.db_manager.update_project(self.current_project)
        self.on_project_selected(self.current_project)
        
        # Auto-trigger matrix generation if missing for this specific vertical
        stake_val = self.current_project.stakeholder
        matrix = self.db_manager.get_latest_artifact(self.current_project.id, "matrix", context=stake_val)
        if not matrix:
            self.screens["Matrix"].generate_matrix()
            
        self.nav_list.setCurrentRow(6) # Move to Matrix

    def return_to_stakeholder(self):
        self.nav_list.setCurrentRow(5) # Move to Stakeholder

    def on_matrix_generated(self):
        if not self.current_project: return
        self.current_project.current_state = WorkflowState.VALIDATION_REQUIRED
        self.db_manager.update_project(self.current_project)
        self.update_nav_state()
        self.nav_list.setCurrentRow(7) # Validation

    def on_validated(self):
        if not self.current_project: return
        self.current_project.current_state = WorkflowState.PLAN_READY
        self.db_manager.update_project(self.current_project)
        self.update_nav_state()
        self.nav_list.setCurrentRow(8) # Plan

    def on_plan_generated(self):
        if not self.current_project: return
        self.current_project.current_state = WorkflowState.EXPORTED
        self.db_manager.update_project(self.current_project)
        self.update_nav_state()
        # Plan is complete, stay on Plan screen
        # User can export from Plan screen directly
