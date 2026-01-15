from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QPushButton, QLabel, 
    QRadioButton, QButtonGroup, QLineEdit, QHBoxLayout
)

class IntentGateScreen(QWidget):
    def __init__(self, on_confirmed):
        super().__init__()
        self.on_confirmed = on_confirmed
        self.current_project = None
        self.layout = QVBoxLayout(self)
        self.setup_ui()

    def setup_ui(self):
        self.layout.addWidget(QLabel("<h2>Phase 2: Intent Confirmation</h2>"))
        self.info_label = QLabel("Based on your input, here are suggested intents:")
        self.layout.addWidget(self.info_label)
        
        self.options_container = QVBoxLayout()
        self.layout.addLayout(self.options_container)
        
        self.custom_layout = QHBoxLayout()
        self.custom_radio = QRadioButton("Custom:")
        self.custom_input = QLineEdit()
        self.custom_layout.addWidget(self.custom_radio)
        self.custom_layout.addWidget(self.custom_input)
        self.layout.addLayout(self.custom_layout)
        
        self.confirm_btn = QPushButton("Confirm Intent")
        self.confirm_btn.setMinimumHeight(40)
        self.confirm_btn.clicked.connect(self.confirm)
        self.layout.addWidget(self.confirm_btn)
        self.layout.addStretch()
        
        # Initialize group
        self.group = QButtonGroup(self)
        self.group.addButton(self.custom_radio)

    def set_suggestions(self, suggestions):
        # Clear existing dynamic buttons
        for i in reversed(range(self.options_container.count())): 
            widget = self.options_container.itemAt(i).widget()
            if widget:
                self.group.removeButton(widget)
                widget.setParent(None)
            
        for text in suggestions:
            rb = QRadioButton(text)
            self.options_container.addWidget(rb)
            self.group.addButton(rb)

    def set_project(self, project):
        self.current_project = project
        if project and project.confirmed_intent:
            self.custom_radio.setChecked(True)
            self.custom_input.setText(project.confirmed_intent)
            self.info_label.setText(f"<b>Current Confirmed Intent (from Vault/DB):</b>")
        else:
            self.info_label.setText("Based on your intake, here are suggested intents:")
            if not self.custom_radio.isChecked():
                self.custom_input.clear()

    def confirm(self):
        selected = self.group.checkedButton()
        if not selected:
            return
            
        intent = self.custom_input.text() if selected == self.custom_radio else selected.text()
        if intent:
            self.on_confirmed(intent)
