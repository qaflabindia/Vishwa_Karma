from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QPushButton, QLabel, 
    QTableWidget, QTableWidgetItem, QHeaderView, QHBoxLayout, 
    QProgressBar, QMessageBox, QComboBox, QFileDialog
)
from PySide6.QtCore import Qt
from vishwakarma.app.ui.screens.intake_screen import LLMWorker
import csv
import json

class PlanScreen(QWidget):
    def __init__(self, db_manager, vault, on_plan_confirmed):
        super().__init__()
        self.db_manager = db_manager
        self.vault = vault
        self.on_plan_confirmed = on_plan_confirmed
        self.current_project = None
        self.selected_stakeholder = None
        self.current_plan = None
        
        layout = QVBoxLayout(self)
        
        layout.addWidget(QLabel("<h2>Phase 7: Strategic Plan & Backlog</h2>"))
        
        # Stakeholder selection section
        selection_layout = QHBoxLayout()
        selection_layout.addWidget(QLabel("<b>Select Validated Matrix:</b>"))
        
        self.stakeholder_combo = QComboBox()
        self.stakeholder_combo.currentTextChanged.connect(self.on_stakeholder_selected)
        selection_layout.addWidget(self.stakeholder_combo)
        
        self.generate_btn = QPushButton("Run Backlog Generation")
        self.generate_btn.clicked.connect(self.generate_backlog)
        self.generate_btn.setEnabled(False)
        selection_layout.addWidget(self.generate_btn)
        
        selection_layout.addStretch()
        layout.addLayout(selection_layout)
        
        # Status label
        self.status_label = QLabel("")
        self.status_label.setStyleSheet("color: #2c3e50; font-style: italic; padding: 5px;")
        layout.addWidget(self.status_label)
        
        # Summary label
        self.summary_label = QLabel("")
        self.summary_label.setStyleSheet("font-weight: bold; padding: 5px; background-color: #f8f9fa; border-radius: 3px;")
        layout.addWidget(self.summary_label)
        
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.hide()
        layout.addWidget(self.progress)
        
        # Backlog table
        self.table = QTableWidget(0, 8)
        self.table.setHorizontalHeaderLabels([
            "ID", "Title", "Priority", "Effort", 
            "Responsible", "Accountable", "Consulted", "Informed"
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
        self.table.horizontalHeader().setStretchLastSection(True)
        
        # Set column widths
        self.table.setColumnWidth(0, 80)   # ID
        self.table.setColumnWidth(1, 300)  # Title
        self.table.setColumnWidth(2, 80)   # Priority
        self.table.setColumnWidth(3, 60)   # Effort
        
        # Enable editing
        self.table.setEditTriggers(QTableWidget.EditTrigger.DoubleClicked)
        
        layout.addWidget(self.table)
        
        # Action buttons
        button_layout = QHBoxLayout()
        
        self.export_btn = QPushButton("Export to CSV")
        self.export_btn.clicked.connect(self.export_csv)
        self.export_btn.setEnabled(False)
        button_layout.addWidget(self.export_btn)
        
        button_layout.addStretch()
        
        self.confirm_btn = QPushButton("Confirm & Complete")
        self.confirm_btn.setMinimumHeight(40)
        self.confirm_btn.setStyleSheet("background-color: #27ae60; color: white; font-weight: bold;")
        self.confirm_btn.clicked.connect(self.confirm)
        button_layout.addWidget(self.confirm_btn)
        
        layout.addLayout(button_layout)

    def set_project(self, project):
        self.current_project = project
        self.refresh_stakeholder_list()

    def refresh_stakeholder_list(self):
        """Load all validated matrices for this project"""
        print(f"DEBUG: refresh_stakeholder_list called for Plan screen")
        self.stakeholder_combo.clear()
        self.selected_stakeholder = None
        self.generate_btn.setEnabled(False)
        
        if not self.current_project:
            print("DEBUG: No current project")
            return
        
        # Get all validated matrices
        validation_artifacts = self.db_manager.list_artifacts(self.current_project.id, type="validation")
        validated_stakeholders = [a['context'] for a in validation_artifacts if a.get('context')]
        
        print(f"DEBUG: validated_stakeholders = {validated_stakeholders}")
        
        if not validated_stakeholders:
            self.stakeholder_combo.addItem("No validated matrices available")
            self.status_label.setText("⚠️ Please validate at least one matrix first")
            return
        
        # Get plan status for each
        plan_artifacts = self.db_manager.list_artifacts(self.current_project.id, type="plan")
        planned_stakeholders = [a['context'] for a in plan_artifacts if a.get('context')]
        
        # Add stakeholders to dropdown with status
        for stakeholder in sorted(set(validated_stakeholders)):
            if stakeholder in planned_stakeholders:
                self.stakeholder_combo.addItem(f"✅ {stakeholder} (Plan Generated)", stakeholder)
            else:
                self.stakeholder_combo.addItem(f"⚪ {stakeholder} (Pending)", stakeholder)
        
        # Auto-select first pending one
        for i in range(self.stakeholder_combo.count()):
            if "Pending" in self.stakeholder_combo.itemText(i):
                self.stakeholder_combo.setCurrentIndex(i)
                break

    def on_stakeholder_selected(self, text):
        """Called when user selects a stakeholder from dropdown"""
        print(f"DEBUG: on_stakeholder_selected called with text='{text}'")
        
        if not text or "No validated" in text:
            self.selected_stakeholder = None
            self.generate_btn.setEnabled(False)
            self.status_label.setText("")
            return
        
        # Extract stakeholder from combo box data
        self.selected_stakeholder = self.stakeholder_combo.currentData()
        self.generate_btn.setEnabled(True)
        
        print(f"DEBUG: selected_stakeholder = '{self.selected_stakeholder}'")
        self.status_label.setText(f"📋 Selected: {self.selected_stakeholder}")
        
        # Load existing plan if available
        self.load_plan()

    def load_plan(self):
        """Load existing plan for selected stakeholder"""
        if not self.current_project or not self.selected_stakeholder:
            return
        
        plan_artifact = self.db_manager.get_latest_artifact(
            self.current_project.id, "plan", context=self.selected_stakeholder
        )
        
        if plan_artifact:
            self.current_plan = plan_artifact
            self.display_plan()
            self.status_label.setText(f"✅ Loaded existing plan for: {self.selected_stakeholder}")
        else:
            self.current_plan = None
            self.table.setRowCount(0)
            self.summary_label.setText("")
            self.status_label.setText(f"⚪ Ready to generate plan for: {self.selected_stakeholder}")

    def generate_backlog(self):
        """Generate backlog items using LLM"""
        print(f"DEBUG: generate_backlog called")
        
        if not self.current_project or not self.selected_stakeholder:
            return
        
        # Load validated matrix
        matrix = self.db_manager.get_latest_artifact(
            self.current_project.id, "matrix", context=self.selected_stakeholder
        )
        
        if not matrix:
            QMessageBox.warning(self, "No Matrix", 
                f"No matrix found for {self.selected_stakeholder}. Please generate matrix first.")
            return
        
        # Use default provider from vault
        provider_name = self.vault.get_secret("ACTIVE_PROVIDER", "Stub")
        
        self.generate_btn.setEnabled(False)
        self.progress.show()
        self.status_label.setText("🔄 Generating backlog items...")
        
        from vishwakarma.app.providers.llm_provider import ProviderFactory
        import os
        fixtures_path = os.path.join(os.path.dirname(__file__), "../../../fixtures")
        
        try:
            provider = ProviderFactory.get_provider(provider_name, self.vault, fixtures_path)
        except Exception as e:
            self.on_error(str(e))
            QMessageBox.critical(self, "Provider Error", str(e))
            return
        
        payload = {
            "matrix": matrix,
            "intent": self.current_project.confirmed_intent,
            "stakeholder": self.selected_stakeholder
        }
        
        self.worker = LLMWorker(provider, "plan_generate", payload)
        self.worker.finished.connect(self.on_generation_finished)
        self.worker.error.connect(self.on_error)
        self.worker.start()

    def on_generation_finished(self, result):
        """Handle backlog generation completion"""
        print(f"DEBUG: on_generation_finished called")
        print(f"DEBUG: result keys = {result.keys() if result else 'None'}")
        print(f"DEBUG: result = {result}")
        
        self.generate_btn.setEnabled(True)
        self.progress.hide()
        
        if "items" in result:
            print(f"DEBUG: Found {len(result['items'])} items")
            version = 1
            last = self.db_manager.get_latest_artifact(
                self.current_project.id, "plan", context=self.selected_stakeholder
            )
            if last:
                version = last.get("version", 0) + 1
            
            result["version"] = version
            
            # Save plan
            self.db_manager.save_artifact(
                self.current_project.id, "plan", version, result, 
                context=self.selected_stakeholder
            )
            
            # Store the plan and display it
            self.current_plan = result
            
            # Refresh dropdown to update status (but preserve selection)
            current_stakeholder = self.selected_stakeholder
            self.refresh_stakeholder_list()
            
            # Restore selection and display
            for i in range(self.stakeholder_combo.count()):
                if self.stakeholder_combo.itemData(i) == current_stakeholder:
                    self.stakeholder_combo.setCurrentIndex(i)
                    break
            
            # Display the plan
            self.display_plan()
            
            self.status_label.setText("✅ Backlog generated successfully!")
        else:
            print(f"DEBUG: No 'items' key in result")
            self.on_error("No items returned from LLM")

    def display_plan(self):
        """Display backlog items in table"""
        print(f"DEBUG: display_plan called")
        print(f"DEBUG: current_plan = {self.current_plan}")
        
        if not self.current_plan or "items" not in self.current_plan:
            print("DEBUG: No current_plan or no items key")
            return
        
        items = self.current_plan["items"]
        print(f"DEBUG: Setting table to {len(items)} rows")
        self.table.setRowCount(len(items))
        
        for row, item in enumerate(items):
            # ID
            id_item = QTableWidgetItem(item.get("id", f"ITEM-{row+1:03d}"))
            id_item.setFlags(id_item.flags() & ~Qt.ItemIsEditable)  # Read-only
            self.table.setItem(row, 0, id_item)
            
            # Title
            self.table.setItem(row, 1, QTableWidgetItem(item.get("title", "")))
            
            # Priority
            priority = item.get("priority", "Medium")
            priority_item = QTableWidgetItem(priority)
            if priority == "High":
                priority_item.setBackground(Qt.red)
                priority_item.setForeground(Qt.white)
            elif priority == "Medium":
                priority_item.setBackground(Qt.yellow)
            else:
                priority_item.setBackground(Qt.green)
                priority_item.setForeground(Qt.white)
            self.table.setItem(row, 2, priority_item)
            
            # Effort
            self.table.setItem(row, 3, QTableWidgetItem(str(item.get("effort", ""))))
            
            # RACI
            raci = item.get("raci", {})
            self.table.setItem(row, 4, QTableWidgetItem(", ".join(raci.get("responsible", []))))
            self.table.setItem(row, 5, QTableWidgetItem(", ".join(raci.get("accountable", []))))
            self.table.setItem(row, 6, QTableWidgetItem(", ".join(raci.get("consulted", []))))
            self.table.setItem(row, 7, QTableWidgetItem(", ".join(raci.get("informed", []))))
        
        # Update summary
        high = sum(1 for item in items if item.get("priority") == "High")
        medium = sum(1 for item in items if item.get("priority") == "Medium")
        low = sum(1 for item in items if item.get("priority") == "Low")
        
        self.summary_label.setText(
            f"📊 Total Items: {len(items)} | 🔴 High: {high} | 🟡 Medium: {medium} | 🟢 Low: {low}"
        )
        
        self.export_btn.setEnabled(True)

    def export_csv(self):
        """Export backlog to CSV file"""
        if not self.current_plan or "items" not in self.current_plan:
            QMessageBox.warning(self, "No Plan", "No plan to export. Generate backlog first.")
            return
        
        # Get save location
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Export Backlog to CSV", 
            f"{self.current_project.name}_{self.selected_stakeholder}_backlog.csv",
            "CSV Files (*.csv)"
        )
        
        if not file_path:
            return
        
        try:
            with open(file_path, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.writer(csvfile)
                
                # Header
                writer.writerow([
                    "ID", "Title", "Description", "Priority", "Effort (Points)",
                    "Responsible", "Accountable", "Consulted", "Informed",
                    "Source (Perspective/Variable/Aspect)"
                ])
                
                # Data
                for item in self.current_plan["items"]:
                    raci = item.get("raci", {})
                    source = item.get("source_cell", {})
                    source_str = f"{source.get('perspective', '')}/{source.get('variable', '')}/{source.get('aspect', '')}"
                    
                    writer.writerow([
                        item.get("id", ""),
                        item.get("title", ""),
                        item.get("description", ""),
                        item.get("priority", ""),
                        item.get("effort", ""),
                        "; ".join(raci.get("responsible", [])),
                        "; ".join(raci.get("accountable", [])),
                        "; ".join(raci.get("consulted", [])),
                        "; ".join(raci.get("informed", [])),
                        source_str
                    ])
            
            QMessageBox.information(self, "Export Successful", 
                f"Backlog exported to:\n{file_path}")
            self.status_label.setText(f"✅ Exported to: {file_path}")
            
        except Exception as e:
            QMessageBox.critical(self, "Export Failed", f"Error exporting CSV:\n{str(e)}")

    def on_error(self, msg):
        self.generate_btn.setEnabled(True)
        self.progress.hide()
        self.status_label.setText(f"❌ Error: {msg}")

    def confirm(self):
        """Confirm plan and complete workflow"""
        if not self.current_plan:
            reply = QMessageBox.question(
                self, "No Plan Generated",
                "You haven't generated a plan yet. Proceed anyway?",
                QMessageBox.Yes | QMessageBox.No
            )
            if reply == QMessageBox.No:
                return
        
        QMessageBox.information(
            self, "Strategy Complete! 🎉",
            f"Strategic planning complete for {self.current_project.name}!\n\n"
            f"You can now export your backlog and begin execution."
        )
        
        self.on_plan_confirmed()
