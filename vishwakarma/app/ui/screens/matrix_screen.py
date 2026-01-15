from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QPushButton, QLabel, 
    QTableWidget, QTableWidgetItem, QHeaderView, QTabWidget, 
    QHBoxLayout, QProgressBar, QInputDialog, QMessageBox
)
from PySide6.QtCore import Qt
from vishwakarma.app.ui.screens.intake_screen import LLMWorker

class MatrixScreen(QWidget):
    def __init__(self, db_manager, vault, on_matrix_generated, on_map_another=None):
        super().__init__()
        self.db_manager = db_manager
        self.vault = vault
        self.on_matrix_generated = on_matrix_generated
        self.on_map_another = on_map_another
        self.current_project = None
        
        layout = QVBoxLayout(self)
        
        header_layout = QHBoxLayout()
        self.title_label = QLabel("<h2>Phase 5: Strategy Matrix</h2>")
        header_layout.addWidget(self.title_label)
        self.save_btn = QPushButton("Save Progress")
        self.save_btn.setStyleSheet("background-color: #3498db; color: white;")
        self.save_btn.clicked.connect(self.save_changes)
        
        self.refresh_btn = QPushButton("Refresh Matrix")
        self.refresh_btn.clicked.connect(self.generate_matrix)
        
        header_layout.addWidget(self.save_btn)
        header_layout.addWidget(self.refresh_btn)
        layout.addLayout(header_layout)
        
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.hide()
        layout.addWidget(self.progress)
        
        self.tabs = QTabWidget()
        self.interpretation_label = QLabel()
        self.interpretation_label.setWordWrap(True)
        self.interpretation_label.setStyleSheet("color: #34495e; font-style: italic; background-color: #f8f9fa; padding: 10px; border-radius: 5px;")
        layout.addWidget(self.interpretation_label)
        
        self.perspectives = ["Investor", "Business", "Technology", "Operations"]
        self.tables = {}
        
        self.variables = ["Who", "What", "When", "Where", "How"]
        self.aspects = ["Input", "Process", "Output"]
        
        for p in self.perspectives:
            tab = QWidget()
            tab_layout = QVBoxLayout(tab)
            table = QTableWidget(5, 3)
            table.setHorizontalHeaderLabels(self.aspects)
            table.setVerticalHeaderLabels(self.variables)
            table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
            table.verticalHeader().setSectionResizeMode(QHeaderView.Fixed)
            table.verticalHeader().setDefaultSectionSize(80)
            table.setWordWrap(True)
            tab_layout.addWidget(table)
            self.tabs.addTab(tab, p)
            self.tables[p] = table
            
        layout.addWidget(self.tabs)
        
        action_layout = QHBoxLayout()
        self.map_another_btn = QPushButton("Map Another Vertical (Stakeholder)")
        self.map_another_btn.setMinimumHeight(40)
        self.map_another_btn.setStyleSheet("background-color: #34495e; color: white;")
        self.map_another_btn.clicked.connect(self.map_another)
        
        self.confirm_btn = QPushButton("Confirm & Validate Matrix")
        self.confirm_btn.setMinimumHeight(40)
        self.confirm_btn.setStyleSheet("background-color: #27ae60; color: white;")
        self.confirm_btn.clicked.connect(self.confirm)
        
        action_layout.addWidget(self.map_another_btn)
        action_layout.addWidget(self.confirm_btn)
        layout.addLayout(action_layout)

    def set_project(self, project):
        self.current_project = project
        if project:
            stake_val = project.stakeholder if project.stakeholder else "General"
            self.title_label.setText(f"<h2>Phase 5: Strategy Matrix ({stake_val})</h2>")
            
            # Load existing matrix for THIS stakeholder
            artifact = self.db_manager.get_latest_artifact(project.id, "matrix", context=stake_val)
            if artifact:
                self.display_matrix(artifact)
            else:
                self.clear_matrix()

    def clear_matrix(self):
        for table in self.tables.values():
            table.clearContents()
            for row in range(5):
                for col in range(3):
                    table.setItem(row, col, QTableWidgetItem(""))

    def generate_matrix(self):
        if not self.current_project: return
        
        provider_name = self.vault.get_secret("ACTIVE_PROVIDER", "Stub")
        self.refresh_btn.setEnabled(False)
        self.progress.show()
        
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
            "intent": self.current_project.confirmed_intent,
            "is_macro": self.current_project.is_macro,
            "sub_strategy": self.current_project.selected_sub_strategy,
            "stakeholder": self.current_project.stakeholder if self.current_project.stakeholder else "General",
            "context": self.current_project.research_text
        }
        # --- PROMPT PREVIEW LOGIC ---
        try:
            # Reconstruct the exact prompt the provider will use
            raw_instructions = provider._get_task_instructions("matrix_generate")
            intent = str(payload.get("intent") or "Strategy Mapping")
            is_macro = payload.get("is_macro", False)
            sub_strategy = str(payload.get("sub_strategy") or "Core Initiative")
            stakeholder = str(payload.get("stakeholder") or "General")
            context = str(payload.get("context") or "N/A")

            instructions = raw_instructions.replace("[INTENT]", intent)
            instructions = instructions.replace("[IS_MACRO]", "Macro" if is_macro else "Micro")
            instructions = instructions.replace("[SUB_STRATEGY]", sub_strategy)
            instructions = instructions.replace("[STAKEHOLDER]", stakeholder)
            instructions = instructions.replace("[CONTEXT]", context)

            full_preview = f"{provider._get_master_prompt()}\n\n{instructions}"

            # Show Scrollable Preview
            msg = QMessageBox(self)
            msg.setWindowTitle("Prompt Preview")
            msg.setText("Review the exact prompt being sent to the AI:")
            msg.setDetailedText(full_preview)
            msg.setStandardButtons(QMessageBox.Ok | QMessageBox.Cancel)
            
            # Hack to make the QMessageBox wider/taller for preview
            msg.setStyleSheet("QMessageBox QLabel { min-width: 600px; }")
            
            if msg.exec_() != QMessageBox.Ok:
                self.refresh_btn.setEnabled(True)
                self.progress.hide()
                return

        except Exception as e:
            print(f"Preview Error: {e}")
            # Proceed anyway if preview fails
            pass
        # ---------------------------

        self.worker = LLMWorker(provider, "matrix_generate", payload)
        self.worker.finished.connect(self.on_generation_finished)
        self.worker.error.connect(self.on_error)
        self.worker.start()

    def on_generation_finished(self, result):
        self.refresh_btn.setEnabled(True)
        self.progress.hide()
        if "cells" in result:
            stake_val = self.current_project.stakeholder if self.current_project.stakeholder else "General"
            
            # Save to DB with stakeholder context
            version = 1
            last = self.db_manager.get_latest_artifact(self.current_project.id, "matrix", context=stake_val)
            if last: version = last.get("version", 0) + 1
            
            result["version"] = version
            # If AI returned an interpretation, keep it
            if "interpretation" not in result:
                result["interpretation"] = f"Adaptive mapping for {stake_val} vertical."
                
            self.db_manager.save_artifact(self.current_project.id, "matrix", version, result, context=stake_val)
            self.display_matrix(result)
        else:
            err = result.get("error", "LLM failed to return valid matrix cells.")
            QMessageBox.warning(self, "Generation Failed", err)

    def on_error(self, msg):
        self.refresh_btn.setEnabled(True)
        self.progress.hide()
        QMessageBox.warning(self, "Generation Error", msg)

    def display_matrix(self, artifact):
        # Update interpretation display
        interp = artifact.get("interpretation", "")
        if interp:
            self.interpretation_label.setText(f"<b>Adaptive Interpretation:</b> {interp}")
            self.interpretation_label.show()
        else:
            self.interpretation_label.hide()

        cells = artifact.get("cells", [])
        data = {}
        for cell in cells:
            p = str(cell.get("perspective", "")).strip().lower()
            v = str(cell.get("variable", "")).strip().lower()
            a = str(cell.get("aspect", "")).strip().lower()
            stmt = cell.get("statement", "")
            
            if p not in data: data[p] = {}
            if v not in data[p]: data[p][v] = {}
            data[p][v][a] = stmt
            
        for p_orig, table in self.tables.items():
            table.clearContents()
            p_val = p_orig.lower()
            for row, v_orig in enumerate(self.variables):
                v_val = v_orig.lower()
                for col, a_orig in enumerate(self.aspects):
                    a_val = a_orig.lower()
                    
                    statement = data.get(p_val, {}).get(v_val, {}).get(a_val, "")
                    if not statement:
                        # Fuzzy match
                        for dp in data.keys():
                            if p_val in dp:
                                for dv in data[dp].keys():
                                    if v_val in dv:
                                        for da in data[dp][dv].keys():
                                            if a_val in da:
                                                statement = data[dp][dv][da]
                                                break
                    
                    item = QTableWidgetItem(statement)
                    item.setToolTip(statement)
                    table.setItem(row, col, item)

    def get_current_matrix_data(self):
        """Reads current state from UI tables."""
        cells = []
        for p, table in self.tables.items():
            for row, v in enumerate(self.variables):
                for col, a in enumerate(self.aspects):
                    item = table.item(row, col)
                    statement = item.text() if item else ""
                    cells.append({
                        "perspective": p,
                        "variable": v,
                        "aspect": a,
                        "statement": statement
                    })
        
        stake_val = self.current_project.stakeholder if self.current_project.stakeholder else "General"
        # Get existing version/interpretation
        last = self.db_manager.get_latest_artifact(self.current_project.id, "matrix", context=stake_val)
        version = (last.get("version", 0) if last else 0) + 1
        interp = self.interpretation_label.text().replace("<b>Adaptive Interpretation:</b> ", "")
        
        return {
            "version": version,
            "interpretation": interp,
            "cells": cells
        }

    def save_changes(self):
        if not self.current_project: return
        data = self.get_current_matrix_data()
        stake_val = self.current_project.stakeholder if self.current_project.stakeholder else "General"
        self.db_manager.save_artifact(self.current_project.id, "matrix", data["version"], data, context=stake_val)
        self.status_msg("Progress saved successfully.")

    def status_msg(self, msg):
        QMessageBox.information(self, "Matrix Project", msg)

    def map_another(self):
        self.save_changes()
        if self.on_map_another:
            self.on_map_another()

    def confirm(self):
        self.save_changes()
        self.on_matrix_generated()
