from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QPushButton, QLabel, 
    QProgressBar, QFrame, QGridLayout, QHBoxLayout
)
from PySide6.QtCore import Qt
from vishwakarma.app.models.schemas import Stakeholder

class DashboardScreen(QWidget):
    def __init__(self, db_manager, on_navigate):
        super().__init__()
        self.db_manager = db_manager
        self.on_navigate = on_navigate
        self.current_project = None
        
        layout = QVBoxLayout(self)
        
        self.title_label = QLabel("<h2>Project Overview</h2>")
        layout.addWidget(self.title_label)
        
        # Stats section
        self.stats_frame = QFrame()
        self.stats_frame.setFrameShape(QFrame.StyledPanel)
        self.stats_layout = QGridLayout(self.stats_frame)
        
        self.labels = {}
        fields = [
            ("Project Name:", "name"),
            ("Strategy Intent:", "intent"),
            ("Active Stakeholder:", "active_stakeholder"),
        ]
        
        for i, (label_text, key) in enumerate(fields):
            self.stats_layout.addWidget(QLabel(f"<b>{label_text}</b>"), i, 0)
            val_label = QLabel("Not started")
            val_label.setStyleSheet("color: #7f8c8d;")
            self.stats_layout.addWidget(val_label, i, 1)
            self.labels[key] = val_label
            
        layout.addWidget(self.stats_frame)
        
        # Stakeholder Verticals Status
        layout.addSpacing(15)
        layout.addWidget(QLabel("<h3>Stakeholder Verticals (Matrix Status)</h3>"))
        self.verticals_container = QGridLayout()
        layout.addLayout(self.verticals_container)
        
        # Validation Status Section
        layout.addSpacing(15)
        layout.addWidget(QLabel("<h3>Validation Status</h3>"))
        self.validation_container = QGridLayout()
        layout.addLayout(self.validation_container)
        
        # Plan Execution Progress Section
        layout.addSpacing(15)
        layout.addWidget(QLabel("<h3>Plan Execution Progress</h3>"))
        self.plan_container = QGridLayout()
        layout.addLayout(self.plan_container)
        
        layout.addSpacing(20)
        layout.addWidget(QLabel("<b>Total Completion Progress:</b>"))
        self.progress_bar = QProgressBar()
        self.progress_bar.setFixedHeight(30)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                border: 2px solid #bdc3c7;
                border-radius: 5px;
                text-align: center;
                background-color: #ecf0f1;
            }
            QProgressBar::chunk {
                background-color: #2ecc71;
            }
        """)
        layout.addWidget(self.progress_bar)
        
        layout.addStretch()
        
        self.resume_btn = QPushButton("Resume Strategic Mapping")
        self.resume_btn.setMinimumHeight(50)
        self.resume_btn.setStyleSheet("background-color: #2c3e50; color: white; font-weight: bold; font-size: 16px;")
        self.resume_btn.clicked.connect(self.on_resume)
        layout.addWidget(self.resume_btn)

    def set_project(self, project):
        self.current_project = project
        if not project: return
        
        self.title_label.setText(f"<h2>Project Dashboard: {project.name}</h2>")
        self.labels["name"].setText(project.name)
        self.labels["intent"].setText(project.confirmed_intent or "Pending (Analyze Intake)")
        active_s = project.stakeholder if project.stakeholder else "None"
        self.labels["active_stakeholder"].setText(active_s)
        
        # Update Vertical Status
        self.update_vertical_status(project)
        
        # Update Validation Status
        self.update_validation_status(project)
        
        # Update Plan Execution Progress
        self.update_plan_status(project)
        
        # Progress Calculation - now accurately reflects actual state
        progress = self.calculate_progress(project)
        self.progress_bar.setValue(progress)

    def update_validation_status(self, project):
        """Display validation status for each stakeholder vertical"""
        # Clear existing
        for i in reversed(range(self.validation_container.count())):
            self.validation_container.itemAt(i).widget().setParent(None)
        
        # Get validation artifacts to see which stakeholders are validated
        validation_artifacts = self.db_manager.list_artifacts(project.id, type="validation")
        validated_stakeholders = [a['context'] for a in validation_artifacts if a.get('context')]
        
        print(f"DEBUG Dashboard: validation_artifacts = {validation_artifacts}")
        print(f"DEBUG Dashboard: validated_stakeholders = {validated_stakeholders}")
        
        # Get all stakeholders that have matrices
        matrix_artifacts = self.db_manager.list_artifacts(project.id, type="matrix")
        stakeholders_with_matrix = [a['context'] for a in matrix_artifacts if a.get('context')]
        
        # Get ALL stakeholders: predefined + those with matrices
        predefined = [s.value for s in Stakeholder]
        all_stakeholders = sorted(set(predefined + stakeholders_with_matrix))
        
        cols = 4
        for i, s_name in enumerate(all_stakeholders):
            has_matrix = s_name in stakeholders_with_matrix
            is_validated = s_name in validated_stakeholders
            status_label = QLabel(s_name)
            
            style = "padding: 5px; border-radius: 3px; border: 1px solid "
            
            # Show validation status
            if not has_matrix:
                # No matrix = cannot validate yet
                status_label.setText(f"⚪ {s_name}")
                status_label.setStyleSheet("padding: 5px; border-radius: 3px; border: 1px solid #bdc3c7; color: #95a5a6;")
            elif is_validated:
                # Validated!
                status_label.setText(f"✅ {s_name}")
                style += "#3498db; color: #3498db; font-weight: bold;"
            else:
                # Has matrix but not validated yet
                status_label.setText(f"⚪ {s_name}")
                style += "#e67e22; color: #e67e22;"  # Orange = ready for validation
            
            status_label.setStyleSheet(style)
            self.validation_container.addWidget(status_label, i // cols, i % cols)

    def update_plan_status(self, project):
        """Display plan status for each stakeholder"""
        # Clear existing
        for i in reversed(range(self.plan_container.count())):
            self.plan_container.itemAt(i).widget().setParent(None)
        
        # Get plan artifacts to see which stakeholders have plans
        plan_artifacts = self.db_manager.list_artifacts(project.id, type="plan")
        stakeholders_with_plans = [a['context'] for a in plan_artifacts if a.get('context')]
        
        # Get ALL stakeholders: predefined + those with plans
        predefined = [s.value for s in Stakeholder]
        all_stakeholders = sorted(set(predefined + stakeholders_with_plans))
        
        cols = 4
        for i, s_name in enumerate(all_stakeholders):
            status_label = QLabel(s_name)
            
            style = "padding: 5px; border-radius: 3px; border: 1px solid "
            
            if s_name in stakeholders_with_plans:
                # Has plan - show checkmark
                status_label.setText(f"✅ {s_name}")
                style += "#3498db; color: #3498db; font-weight: bold;"
            else:
                # No plan yet
                status_label.setText(f"⚪ {s_name}")
                style += "#bdc3c7; color: #95a5a6;"
            
            status_label.setStyleSheet(style)
            self.plan_container.addWidget(status_label, i // cols, i % cols)

    def update_vertical_status(self, project):
        # Clear existing
        for i in reversed(range(self.verticals_container.count())):
            self.verticals_container.itemAt(i).widget().setParent(None)
            
        # Get matrix artifacts to see which stakeholders are done
        artifacts = self.db_manager.list_artifacts(project.id, type="matrix")
        completed_stakeholders = [a['context'] for a in artifacts if a['context']]
        
        # Get ALL stakeholders: predefined + custom
        predefined = [s.value for s in Stakeholder]
        all_stakeholders = sorted(set(predefined + completed_stakeholders))
        
        cols = 4
        for i, s_name in enumerate(all_stakeholders):
            status_label = QLabel(s_name)
            is_done = s_name in completed_stakeholders
            is_current = project.stakeholder == s_name
            
            style = "padding: 5px; border-radius: 3px; border: 1px solid "
            if is_done:
                status_label.setText(f"✅ {s_name}")
                style += "#27ae60; color: #27ae60; font-weight: bold;"
            else:
                status_label.setText(f"⚪ {s_name}")
                style += "#bdc3c7; color: #7f8c8d;"
                
            if is_current:
                style += " background-color: #e8f8f5;"
                
            status_label.setStyleSheet(style)
            
            self.verticals_container.addWidget(status_label, i // cols, i % cols)

    def calculate_progress(self, project):
        """
        Accurate progress calculation based on Lakman workflow phases:
        - Phase 1: Strategy Intake (15%)
        - Phase 2: Intent Diagnosis (15%)
        - Phase 3: Scope Classification (10%)
        - Phase 4: Stakeholder Selection (10%)
        - Phase 5: Matrix Execution (40% - can be done for multiple verticals)
        - Phase 6: Validation (10%)
        """
        progress = 0
        
        # Phase 1: Strategy Intake (15%)
        if project.research_text and len(project.research_text.strip()) > 0:
            progress += 15
        
        # Phase 2: Intent Diagnosis (15%)
        if project.confirmed_intent:
            progress += 15
        
        # Phase 3: Scope Classification (10%)
        # is_macro is set during intent diagnosis
        if project.confirmed_intent:  # If intent is confirmed, scope is classified
            progress += 10
        
        # Phase 4: Stakeholder Selection (10%)
        if project.stakeholder:
            progress += 10
        
        # Phase 5: Matrix Execution (40%)
        # Check how many stakeholder matrices have been completed
        artifacts = self.db_manager.list_artifacts(project.id, type="matrix")
        completed_verticals = len([a for a in artifacts if a.get('context')])
        
        if completed_verticals > 0:
            # Award full 40% if at least one vertical is complete
            # (User can iterate through multiple verticals, but we cap at 40%)
            progress += 40
        
        # Phase 6: Validation (10%)
        validation_artifacts = self.db_manager.list_artifacts(project.id, type="validation")
        if validation_artifacts:
            progress += 10
        
        return min(progress, 100)  # Cap at 100%

    def on_resume(self):
        self.on_navigate()
