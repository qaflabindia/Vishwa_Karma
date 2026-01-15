from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QPushButton, QLineEdit, 
    QLabel, QTableWidget, QTableWidgetItem, QHeaderView, QHBoxLayout,
    QMessageBox
)
from PySide6.QtGui import QIcon
from PySide6.QtCore import Qt, QSize
from vishwakarma.app.models.schemas import ProjectMetadata

class ProjectsScreen(QWidget):
    def __init__(self, db_manager, on_project_selected):
        super().__init__()
        self.db_manager = db_manager
        self.on_project_selected = on_project_selected
        
        layout = QVBoxLayout(self)
        
        layout.addWidget(QLabel("<h2>Project Management</h2>"))
        
        # New Project Section
        new_proj_layout = QHBoxLayout()
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Project Name")
        self.domain_input = QLineEdit()
        self.domain_input.setPlaceholderText("Domain (e.g. Retail)")
        self.create_btn = QPushButton("Create New Project")
        self.create_btn.clicked.connect(self.create_project)
        
        new_proj_layout.addWidget(self.name_input)
        new_proj_layout.addWidget(self.domain_input)
        new_proj_layout.addWidget(self.create_btn)
        layout.addLayout(new_proj_layout)
        
        # Project List
        layout.addWidget(QLabel("<h3>Existing Projects</h3>"))
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["ID", "Name", "Domain", "Actions"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.verticalHeader().setDefaultSectionSize(50)  # Increase row height for icon visibility
        self.table.doubleClicked.connect(self.select_project)
        layout.addWidget(self.table)
        
        self.refresh_projects()

    def refresh_projects(self):
        projects = self.db_manager.list_projects()
        self.table.setRowCount(0)
        for p in projects:
            row = self.table.rowCount()
            self.table.insertRow(row)
            self.table.setItem(row, 0, QTableWidgetItem(str(p.id)))
            self.table.setItem(row, 1, QTableWidgetItem(p.name))
            self.table.setItem(row, 2, QTableWidgetItem(p.domain))
            
            # Pure red trash icon using SVG (True Transparency)
            import os
            icon_path = os.path.join(os.path.dirname(__file__), "../assets/trash.svg")
            remove_btn = QPushButton()
            remove_btn.setIcon(QIcon(icon_path))
            remove_btn.setIconSize(QSize(22, 22))
            remove_btn.setToolTip("Delete Project")
            remove_btn.setFixedWidth(40)
            remove_btn.setFixedHeight(40)
            remove_btn.setStyleSheet("""
                QPushButton {
                    background-color: transparent;
                    border: none;
                }
                QPushButton:hover {
                    background-color: #fceaea;
                    border-radius: 20px;
                }
            """)
            remove_btn.clicked.connect(lambda checked=False, pid=p.id: self.remove_project(pid))
            
            # Center the action button
            action_container = QWidget()
            action_layout = QHBoxLayout(action_container)
            action_layout.addWidget(remove_btn)
            action_layout.setAlignment(Qt.AlignCenter)
            action_layout.setContentsMargins(0, 0, 0, 0)
            
            self.table.setCellWidget(row, 3, action_container)

    def remove_project(self, project_id):
        reply = QMessageBox.question(
            self, "Confirm Removal", "Are you sure you want to delete this project?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            self.db_manager.delete_project(project_id)
            self.refresh_projects()

    def create_project(self):
        name = self.name_input.text()
        domain = self.domain_input.text()
        if not name or not domain:
            return
            
        p = ProjectMetadata(name=name, domain=domain)
        p.id = self.db_manager.create_project(p)
        self.refresh_projects()
        self.on_project_selected(p)

    def select_project(self):
        row = self.table.currentRow()
        pid = int(self.table.item(row, 0).text())
        projects = self.db_manager.list_projects()
        project = next(p for p in projects if p.id == pid)
        self.on_project_selected(project)
