import os
import json
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QPushButton, QLabel, 
    QFileDialog, QMessageBox, QHBoxLayout
)
from vishwakarma.app.services.export_service import ExportService
from vishwakarma.app.models.schemas import MatrixArtifact, ValidationReport, PlanArtifact

class ExportScreen(QWidget):
    def __init__(self, db_manager):
        super().__init__()
        self.db_manager = db_manager
        self.current_project = None
        
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("<h2>Phase 8: Export Results</h2>"))
        
        btn_layout = QHBoxLayout()
        self.xlsx_btn = QPushButton("Export to XLSX")
        self.xlsx_btn.setMinimumHeight(50)
        self.xlsx_btn.clicked.connect(self.export_xlsx)
        
        self.json_btn = QPushButton("Export to JSON")
        self.json_btn.setMinimumHeight(50)
        self.json_btn.clicked.connect(self.export_json)
        
        btn_layout.addWidget(self.xlsx_btn)
        btn_layout.addWidget(self.json_btn)
        layout.addLayout(btn_layout)
        
        layout.addStretch()

    def set_project(self, project):
        self.current_project = project

    def export_xlsx(self):
        if not self.current_project: return
        
        path, _ = QFileDialog.getSaveFileName(self, "Save XLSX", f"{self.current_project.name}_v{{}}.xlsx", "Excel Files (*.xlsx)")
        if not path: return
        
        try:
            matrix_data = self.db_manager.get_latest_artifact(self.current_project.id, "matrix")
            val_data = self.db_manager.get_latest_artifact(self.current_project.id, "validation")
            plan_data = self.db_manager.get_latest_artifact(self.current_project.id, "plan")
            
            # Convert dicts back to Pydantic if necessary, or pass dicts if service handles them
            # For simplicity, let's assume ExportService can handle the structure or we wrap them
            # Actually, using Pydantic models ensures type safety
            matrix = MatrixArtifact(**matrix_data) if matrix_data else None
            validation = ValidationReport(**val_data) if val_data else None
            plan = PlanArtifact(**plan_data) if plan_data else None
            
            if not matrix:
                QMessageBox.warning(self, "Export Error", "No matrix data found to export.")
                return
                
            ExportService.export_to_xlsx(path, matrix, validation, plan)
            QMessageBox.information(self, "Export Success", f"File saved to: {path}")
        except Exception as e:
            QMessageBox.critical(self, "Export Failed", str(e))

    def export_json(self):
        if not self.current_project: return
        path, _ = QFileDialog.getSaveFileName(self, "Save JSON", f"{self.current_project.name}.json", "JSON Files (*.json)")
        if not path: return
        
        try:
            data = {
                "project": self.current_project.dict(),
                "matrix": self.db_manager.get_latest_artifact(self.current_project.id, "matrix"),
                "validation": self.db_manager.get_latest_artifact(self.current_project.id, "validation"),
                "plan": self.db_manager.get_latest_artifact(self.current_project.id, "plan")
            }
            with open(path, "w") as f:
                json.dump(data, f, indent=2)
            QMessageBox.information(self, "Export Success", f"File saved to: {path}")
        except Exception as e:
            QMessageBox.critical(self, "Export Failed", str(e))
