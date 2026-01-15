from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QPushButton, QLabel, 
    QTableWidget, QTableWidgetItem, QHeaderView, QHBoxLayout, 
    QProgressBar, QMessageBox, QComboBox, QTabWidget
)
from PySide6.QtGui import QColor
from PySide6.QtCore import Qt
from vishwakarma.app.ui.screens.intake_screen import LLMWorker

class ValidationScreen(QWidget):
    def __init__(self, db_manager, vault, on_validated):
        super().__init__()
        self.db_manager = db_manager
        self.vault = vault
        self.on_validated = on_validated
        self.current_project = None
        self.selected_stakeholder = None
        self.current_matrix = None
        self.validation_issues = {}
        self.modified_cells = set()
        
        layout = QVBoxLayout(self)
        
        layout.addWidget(QLabel("<h2>Phase 6: Consistency Validation</h2>"))
        
        # Stakeholder selection section
        selection_layout = QHBoxLayout()
        selection_layout.addWidget(QLabel("<b>Select Matrix to Validate:</b>"))
        
        self.stakeholder_combo = QComboBox()
        self.stakeholder_combo.currentTextChanged.connect(self.on_stakeholder_selected)
        selection_layout.addWidget(self.stakeholder_combo)
        
        self.check_btn = QPushButton("Run Validation Check")
        self.check_btn.clicked.connect(self.run_validation)
        self.check_btn.setEnabled(False)
        selection_layout.addWidget(self.check_btn)
        
        selection_layout.addStretch()
        layout.addLayout(selection_layout)
        
        # Status label for feedback
        self.status_label = QLabel("")
        self.status_label.setStyleSheet("color: #2c3e50; font-style: italic; padding: 5px;")
        layout.addWidget(self.status_label)
        
        # Issue summary
        self.summary_label = QLabel("")
        self.summary_label.setStyleSheet("font-weight: bold; padding: 5px; background-color: #f8f9fa; border-radius: 3px;")
        layout.addWidget(self.summary_label)
        
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.hide()
        layout.addWidget(self.progress)
        
        # Tabbed matrix display (4 perspectives)
        self.tab_widget = QTabWidget()
        self.perspective_tables = {}
        
        perspectives = ["Investor", "Business", "Technology", "Operations"]
        for perspective in perspectives:
            table = self.create_matrix_table()
            self.perspective_tables[perspective] = table
            self.tab_widget.addTab(table, perspective)
        
        layout.addWidget(self.tab_widget)
        
        # Action buttons
        button_layout = QHBoxLayout()
        
        self.revalidate_btn = QPushButton("Re-validate Modified Cells")
        self.revalidate_btn.clicked.connect(self.revalidate_modified)
        self.revalidate_btn.setEnabled(False)
        button_layout.addWidget(self.revalidate_btn)
        
        button_layout.addStretch()
        
        self.confirm_btn = QPushButton("Confirm & Proceed to Planning")
        self.confirm_btn.setMinimumHeight(40)
        self.confirm_btn.setStyleSheet("background-color: #2c3e50; color: white; font-weight: bold;")
        self.confirm_btn.clicked.connect(self.confirm)
        button_layout.addWidget(self.confirm_btn)
        
        layout.addLayout(button_layout)

    def create_matrix_table(self):
        """Create a 5x3 table for one perspective (Variables x Aspects)"""
        table = QTableWidget(5, 3)
        table.setHorizontalHeaderLabels(["Input", "Process", "Output"])
        table.setVerticalHeaderLabels(["Who", "What", "When", "Where", "How"])
        
        # Enable editing
        table.setEditTriggers(QTableWidget.EditTrigger.DoubleClicked | QTableWidget.EditTrigger.EditKeyPressed)
        
        # Set column widths
        table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        
        # Set row heights for better readability
        for row in range(5):
            table.setRowHeight(row, 80)
        
        # Enable word wrap
        table.setWordWrap(True)
        
        # Track cell changes
        table.itemChanged.connect(self.on_cell_changed)
        
        return table

    def set_project(self, project):
        self.current_project = project
        self.refresh_stakeholder_list()

    def refresh_stakeholder_list(self):
        """Load all completed matrices for this project"""
        print(f"DEBUG: refresh_stakeholder_list called")
        self.stakeholder_combo.clear()
        self.selected_stakeholder = None
        self.check_btn.setEnabled(False)
        
        if not self.current_project:
            print("DEBUG: No current project")
            return
        
        print(f"DEBUG: Project ID = {self.current_project.id}")
        
        # Get all matrix artifacts
        matrix_artifacts = self.db_manager.list_artifacts(self.current_project.id, type="matrix")
        completed_stakeholders = [a['context'] for a in matrix_artifacts if a.get('context')]
        
        print(f"DEBUG: matrix_artifacts count = {len(matrix_artifacts)}")
        print(f"DEBUG: completed_stakeholders = {completed_stakeholders}")
        
        if not completed_stakeholders:
            self.stakeholder_combo.addItem("No matrices available")
            print("DEBUG: No completed stakeholders found")
            return
        
        # Get validation status for each
        validation_artifacts = self.db_manager.list_artifacts(self.current_project.id, type="validation")
        validated_stakeholders = [a['context'] for a in validation_artifacts if a.get('context')]
        
        print(f"DEBUG: validated_stakeholders = {validated_stakeholders}")
        
        # Add stakeholders to dropdown with status
        for stakeholder in sorted(set(completed_stakeholders)):
            if stakeholder in validated_stakeholders:
                self.stakeholder_combo.addItem(f"✅ {stakeholder} (Validated)", stakeholder)
                print(f"DEBUG: Added validated: {stakeholder}")
            else:
                self.stakeholder_combo.addItem(f"⚪ {stakeholder} (Pending)", stakeholder)
                print(f"DEBUG: Added pending: {stakeholder}")
        
        print(f"DEBUG: Combo box now has {self.stakeholder_combo.count()} items")
        
        # Auto-select first pending one, or first item
        for i in range(self.stakeholder_combo.count()):
            if "Pending" in self.stakeholder_combo.itemText(i):
                self.stakeholder_combo.setCurrentIndex(i)
                print(f"DEBUG: Auto-selected index {i}")
                break

    def on_stakeholder_selected(self, text):
        """Called when user selects a stakeholder from dropdown"""
        print(f"DEBUG: on_stakeholder_selected called with text='{text}'")
        
        if not text or "No matrices" in text:
            self.selected_stakeholder = None
            self.check_btn.setEnabled(False)
            self.status_label.setText("")
            return
        
        # Extract stakeholder from combo box data
        self.selected_stakeholder = self.stakeholder_combo.currentData()
        self.check_btn.setEnabled(True)
        
        print(f"DEBUG: selected_stakeholder = '{self.selected_stakeholder}'")
        self.status_label.setText(f"📋 Loaded matrix for: {self.selected_stakeholder}")
        
        # Load matrix and validation
        self.load_matrix_and_validation()

    def load_matrix_and_validation(self):
        """Load the matrix and overlay validation results"""
        if not self.current_project or not self.selected_stakeholder:
            return
        
        # Load matrix
        matrix_artifact = self.db_manager.get_latest_artifact(
            self.current_project.id, "matrix", context=self.selected_stakeholder
        )
        
        if not matrix_artifact:
            self.status_label.setText(f"❌ No matrix found for {self.selected_stakeholder}")
            return
        
        self.current_matrix = matrix_artifact
        
        # Load validation if exists
        validation_artifact = self.db_manager.get_latest_artifact(
            self.current_project.id, "validation", context=self.selected_stakeholder
        )
        
        if validation_artifact:
            self.validation_issues = self.map_issues_to_cells(validation_artifact.get("issues", []))
            self.status_label.setText(f"✅ Showing validation for: {self.selected_stakeholder}")
            self.update_summary(validation_artifact.get("issues", []))
        else:
            self.validation_issues = {}
            self.status_label.setText(f"⚪ Ready to validate: {self.selected_stakeholder}")
            self.summary_label.setText("")
        
        # Display matrix in tables
        self.display_matrix()

    def map_issues_to_cells(self, issues):
        """Create a lookup: (perspective, variable, aspect) -> issue"""
        issue_map = {}
        for issue in issues:
            key = (
                issue.get("perspective", ""),
                issue.get("variable", ""),
                issue.get("aspect", "")
            )
            issue_map[key] = issue
        return issue_map

    def update_summary(self, issues):
        """Show issue summary"""
        if not issues:
            self.summary_label.setText("✅ No issues found - Matrix is valid!")
            return
        
        high = sum(1 for i in issues if i.get("severity") == "High")
        medium = sum(1 for i in issues if i.get("severity") == "Medium")
        low = sum(1 for i in issues if i.get("severity") == "Low")
        
        self.summary_label.setText(
            f"⚠️ Issues Found: {high} High, {medium} Medium, {low} Low (Total: {len(issues)})"
        )

    def display_matrix(self):
        """Populate all perspective tables with matrix data"""
        if not self.current_matrix:
            print("DEBUG: No current_matrix to display")
            return
        
        print(f"DEBUG: Displaying matrix with {len(self.current_matrix)} keys")
        
        # Convert cells array to lookup dictionary
        cell_lookup = {}
        if "cells" in self.current_matrix:
            for cell in self.current_matrix["cells"]:
                key = (
                    cell.get("perspective", ""),
                    cell.get("variable", ""),
                    cell.get("aspect", "")
                )
                cell_lookup[key] = cell.get("statement", "")
            print(f"DEBUG: Loaded {len(cell_lookup)} cells from matrix")
        else:
            print("DEBUG: No 'cells' array found in matrix")
        
        perspectives = ["Investor", "Business", "Technology", "Operations"]
        variables = ["Who", "What", "When", "Where", "How"]
        aspects = ["Input", "Process", "Output"]
        
        for perspective in perspectives:
            table = self.perspective_tables[perspective]
            table.blockSignals(True)  # Prevent itemChanged from firing during population
            
            for row, variable in enumerate(variables):
                for col, aspect in enumerate(aspects):
                    # Get cell content from lookup
                    cell_key = (perspective, variable, aspect)
                    cell_content = cell_lookup.get(cell_key, "")
                    
                    if not cell_content:
                        print(f"DEBUG: Empty cell at {perspective}/{variable}/{aspect}")
                    
                    # Create table item
                    item = QTableWidgetItem(cell_content)
                    item.setTextAlignment(Qt.AlignTop | Qt.AlignLeft)
                    item.setForeground(QColor("#000000"))  # Black text for visibility
                    
                    # Apply color coding based on validation
                    issue_key = (perspective, variable, aspect)
                    if issue_key in self.validation_issues:
                        issue = self.validation_issues[issue_key]
                        severity = issue.get("severity", "Low")
                        
                        if severity == "High":
                            item.setBackground(QColor("#f8d7da"))  # Light red
                        elif severity == "Medium":
                            item.setBackground(QColor("#fff3cd"))  # Light yellow
                        else:
                            item.setBackground(QColor("#d1ecf1"))  # Light blue
                        
                        # Set tooltip with issue details
                        tooltip = f"Issue: {issue.get('problem', '')}\nSuggestion: {issue.get('suggestion', '')}"
                        item.setToolTip(tooltip)
                    elif self.validation_issues:  # Validation has run
                        item.setBackground(QColor("#d4edda"))  # Light green (no issues)
                    else:
                        item.setBackground(QColor("#ffffff"))  # White (not validated)
                    
                    table.setItem(row, col, item)
            
            table.blockSignals(False)
        
        print(f"DEBUG: Matrix display complete")

    def on_cell_changed(self, item):
        """Track when user edits a cell"""
        if not item:
            return
        
        # Find which table and cell was changed
        for perspective, table in self.perspective_tables.items():
            if table.item(item.row(), item.column()) == item:
                variable = ["Who", "What", "When", "Where", "How"][item.row()]
                aspect = ["Input", "Process", "Output"][item.column()]
                
                cell_key = (perspective, variable, aspect)
                self.modified_cells.add(cell_key)
                
                # Change background to indicate modification
                item.setBackground(QColor("#f8f9fa"))  # Light gray
                item.setToolTip("Modified - needs re-validation")
                
                self.revalidate_btn.setEnabled(True)
                self.status_label.setText(f"⚠️ {len(self.modified_cells)} cell(s) modified")
                break

    def run_validation(self):
        print(f"DEBUG: run_validation called")
        print(f"DEBUG: current_project = {self.current_project}")
        print(f"DEBUG: selected_stakeholder = '{self.selected_stakeholder}'")
        
        if not self.current_project or not self.selected_stakeholder:
            print("DEBUG: Validation aborted - missing project or stakeholder")
            return
        
        # Use default provider from vault
        provider_name = self.vault.get_secret("ACTIVE_PROVIDER", "Stub")

        self.check_btn.setEnabled(False)
        self.progress.show()
        self.status_label.setText("🔄 Running validation...")
        
        from vishwakarma.app.providers.llm_provider import ProviderFactory
        import os
        fixtures_path = os.path.join(os.path.dirname(__file__), "../../../fixtures")
        
        try:
            provider = ProviderFactory.get_provider(provider_name, self.vault, fixtures_path)
        except Exception as e:
            self.on_error(str(e))
            QMessageBox.critical(self, "Provider Error", str(e))
            return
        
        # Load matrix for the selected stakeholder
        matrix = self.db_manager.get_latest_artifact(
            self.current_project.id, "matrix", context=self.selected_stakeholder
        )
        
        if not matrix:
            self.check_btn.setEnabled(True)
            self.progress.hide()
            QMessageBox.warning(self, "No Matrix Found", 
                f"No matrix found for stakeholder '{self.selected_stakeholder}'.")
            return
        
        payload = {
            "matrix": matrix,
            "intent": self.current_project.confirmed_intent,
            "context": self.current_project.research_text
        }
        
        self.worker = LLMWorker(provider, "validation_check", payload)
        self.worker.finished.connect(self.on_validation_finished)
        self.worker.error.connect(self.on_error)
        self.worker.start()

    def on_validation_finished(self, result):
        self.check_btn.setEnabled(True)
        self.progress.hide()
        
        if "issues" in result:
            version = 1
            last = self.db_manager.get_latest_artifact(
                self.current_project.id, "validation", context=self.selected_stakeholder
            )
            if last: version = last.get("version", 0) + 1
            result["version"] = version
            
            # Save validation with stakeholder context
            self.db_manager.save_artifact(
                self.current_project.id, "validation", version, result, context=self.selected_stakeholder
            )
            
            # Reload to display
            self.load_matrix_and_validation()
            
            # Refresh the dropdown to update status
            self.refresh_stakeholder_list()
            
            self.status_label.setText("✅ Validation complete!")

    def revalidate_modified(self):
        """Re-run validation on modified cells only"""
        # For now, just re-run full validation
        # TODO: Implement partial validation
        self.run_validation()

    def on_error(self, msg):
        self.check_btn.setEnabled(True)
        self.progress.hide()
        self.status_label.setText(f"❌ Error: {msg}")

    def confirm(self):
        """Save any modifications and proceed to planning"""
        if self.modified_cells:
            reply = QMessageBox.question(
                self, "Save Changes?",
                f"You have modified {len(self.modified_cells)} cell(s). Save changes before proceeding?",
                QMessageBox.Yes | QMessageBox.No | QMessageBox.Cancel
            )
            
            if reply == QMessageBox.Cancel:
                return
            elif reply == QMessageBox.Yes:
                self.save_matrix_changes()
        
        self.on_validated()

    def save_matrix_changes(self):
        """Collect all cell values and save updated matrix"""
        if not self.current_matrix:
            return
        
        perspectives = ["Investor", "Business", "Technology", "Operations"]
        variables = ["Who", "What", "When", "Where", "How"]
        aspects = ["Input", "Process", "Output"]
        
        # Update cells array with modified values
        if "cells" in self.current_matrix:
            # Create lookup for existing cells
            cell_lookup = {}
            for cell in self.current_matrix["cells"]:
                key = (cell["perspective"], cell["variable"], cell["aspect"])
                cell_lookup[key] = cell
            
            # Update cells with table values
            for perspective in perspectives:
                table = self.perspective_tables[perspective]
                for row, variable in enumerate(variables):
                    for col, aspect in enumerate(aspects):
                        item = table.item(row, col)
                        if item:
                            key = (perspective, variable, aspect)
                            if key in cell_lookup:
                                cell_lookup[key]["statement"] = item.text()
        
        # Save updated matrix
        version = self.current_matrix.get("version", 1) + 1
        self.current_matrix["version"] = version
        
        self.db_manager.save_artifact(
            self.current_project.id, "matrix", version, self.current_matrix, 
            context=self.selected_stakeholder
        )
        
        self.modified_cells.clear()
        self.revalidate_btn.setEnabled(False)
        self.status_label.setText("✅ Changes saved successfully!")
        
        QMessageBox.information(self, "Saved", "Matrix changes have been saved.")
