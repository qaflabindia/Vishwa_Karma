from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QPushButton, QLabel, 
    QRadioButton, QButtonGroup, QListWidget, QInputDialog
)

class ScopeScreen(QWidget):
    def __init__(self, on_scope_confirmed):
        super().__init__()
        self.on_scope_confirmed = on_scope_confirmed
        self.current_project = None
        layout = QVBoxLayout(self)
        
        layout.addWidget(QLabel("<h2>Phase 3: Define Scope</h2>"))
        
        self.macro_radio = QRadioButton("Macro Strategy (Multiple sub-strategies)")
        self.micro_radio = QRadioButton("Micro Strategy (Single focused execution)")
        self.micro_radio.setChecked(True)
        
        self.group = QButtonGroup(self)
        self.group.addButton(self.macro_radio)
        self.group.addButton(self.micro_radio)
        
        layout.addWidget(self.macro_radio)
        layout.addWidget(self.micro_radio)
        
        self.sub_label = QLabel("Sub-strategies (only for Macro):")
        layout.addWidget(self.sub_label)
        
        self.sub_list = QListWidget()
        layout.addWidget(self.sub_list)
        
        self.add_sub_btn = QPushButton("Add Sub-strategy")
        self.add_sub_btn.clicked.connect(self.add_sub)
        layout.addWidget(self.add_sub_btn)
        
        self.confirm_btn = QPushButton("Confirm Scope")
        self.confirm_btn.setMinimumHeight(40)
        self.confirm_btn.clicked.connect(self.confirm)
        layout.addWidget(self.confirm_btn)
        
        self.toggle_sub_ui()
        self.macro_radio.toggled.connect(self.toggle_sub_ui)

    def set_project(self, project):
        self.current_project = project
        if project:
            if project.is_macro:
                self.macro_radio.setChecked(True)
                self.sub_list.clear()
                for sub in project.sub_strategies:
                    self.sub_list.addItem(sub)
                
                if project.selected_sub_strategy:
                    items = self.sub_list.findItems(project.selected_sub_strategy, Qt.MatchExactly)
                    if items:
                        self.sub_list.setCurrentItem(items[0])
            else:
                self.micro_radio.setChecked(True)
            self.toggle_sub_ui()

    def toggle_sub_ui(self):
        is_macro = self.macro_radio.isChecked()
        self.sub_label.setVisible(is_macro)
        self.sub_list.setVisible(is_macro)
        self.add_sub_btn.setVisible(is_macro)

    def add_sub(self):
        text, ok = QInputDialog.getText(self, "New Sub-strategy", "Enter sub-strategy name:")
        if ok and text:
            self.sub_list.addItem(text)
            if self.current_project:
                if text not in self.current_project.sub_strategies:
                    self.current_project.sub_strategies.append(text)

    def confirm(self):
        is_macro = self.macro_radio.isChecked()
        selected_sub = None
        sub_list_data = []
        for i in range(self.sub_list.count()):
            sub_list_data.append(self.sub_list.item(i).text())

        if is_macro:
            item = self.sub_list.currentItem()
            if item:
                selected_sub = item.text()
        
        if self.current_project:
            self.current_project.is_macro = is_macro
            self.current_project.sub_strategies = sub_list_data
            self.current_project.selected_sub_strategy = selected_sub

        self.on_scope_confirmed(is_macro, selected_sub)

from PySide6.QtCore import Qt
