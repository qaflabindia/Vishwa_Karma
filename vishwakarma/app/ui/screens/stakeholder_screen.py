from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QPushButton, QLabel, 
    QComboBox
)
from vishwakarma.app.models.schemas import Stakeholder

class StakeholderScreen(QWidget):
    def __init__(self, on_stakeholder_confirmed):
        super().__init__()
        self.on_stakeholder_confirmed = on_stakeholder_confirmed
        self.current_project = None
        layout = QVBoxLayout(self)
        
        layout.addWidget(QLabel("<h2>Phase 4: Select Stakeholder</h2>"))
        layout.addWidget(QLabel("Choose the primary functional perspective for this strategy:"))
        
        self.combo = QComboBox()
        self.combo.setEditable(True)
        self.combo.addItems([s.value for s in Stakeholder])
        self.combo.setPlaceholderText("Select or Type Custom Stakeholder...")
        layout.addWidget(self.combo)
        
        self.confirm_btn = QPushButton("Confirm Stakeholder")
        self.confirm_btn.setMinimumHeight(40)
        self.confirm_btn.clicked.connect(self.confirm)
        layout.addWidget(self.confirm_btn)
        
        layout.addStretch()

    def set_project(self, project):
        self.current_project = project
        if project and project.stakeholder:
            # Check if it's in the list
            index = self.combo.findText(project.stakeholder)
            if index >= 0:
                self.combo.setCurrentIndex(index)
            else:
                self.combo.addItem(project.stakeholder)
                self.combo.setCurrentText(project.stakeholder)

    def confirm(self):
        selected_text = self.combo.currentText().strip()
        if not selected_text: return
        
        # Try to match Enum, otherwise use string
        stakeholder = selected_text
        for s in Stakeholder:
            if s.value.lower() == selected_text.lower():
                stakeholder = s
                break
        
        # If custom (string) and not in list, add it
        if isinstance(stakeholder, str):
            if self.combo.findText(stakeholder) < 0:
                self.combo.addItem(stakeholder)
        
        print(f"DEBUG: Stakeholder Confirmed: {stakeholder} (Type: {type(stakeholder)})")
        try:
            self.on_stakeholder_confirmed(stakeholder)
        except Exception as e:
            print(f"DEBUG ERROR in on_stakeholder_confirmed: {e}")
            import traceback
            traceback.print_exc()
