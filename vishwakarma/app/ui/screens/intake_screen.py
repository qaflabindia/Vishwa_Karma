from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QTextEdit, QPushButton, QLabel, 
    QHBoxLayout, QProgressBar, QInputDialog, QMessageBox
)
from PySide6.QtCore import QThread, Signal

class LLMWorker(QThread):
    finished = Signal(dict)
    error = Signal(str)

    def __init__(self, provider, task, payload):
        super().__init__()
        self.provider = provider
        self.task = task
        self.payload = payload

    def run(self):
        try:
            result = self.provider.generate(self.task, "You are a strategy expert.", self.payload)
            self.finished.emit(result)
        except Exception as e:
            self.error.emit(str(e))

class StrategyIntakeScreen(QWidget):
    def __init__(self, db_manager, vault, on_analysis_finished):
        super().__init__()
        self.db_manager = db_manager
        self.vault = vault
        self.on_analysis_finished = on_analysis_finished
        self.current_project = None
        layout = QVBoxLayout(self)
        
        layout.addWidget(QLabel("<h3>Phase 1: Strategy Intake</h3>"))
        layout.addWidget(QLabel("Paste your strategy document or context description below:"))
        
        self.text_input = QTextEdit()
        self.text_input.setPlaceholderText("Enter strategy context here...")
        layout.addWidget(self.text_input)
        
        btn_layout = QHBoxLayout()
        self.save_btn = QPushButton("Save Draft")
        self.save_btn.clicked.connect(self.on_save_draft)
        
        self.analyze_btn = QPushButton("Analyze Intent")
        self.analyze_btn.setMinimumHeight(40)
        self.analyze_btn.clicked.connect(self.on_analyze)
        
        btn_layout.addWidget(self.save_btn)
        btn_layout.addStretch()
        btn_layout.addWidget(self.analyze_btn)
        layout.addLayout(btn_layout)
        
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.hide()
        layout.addWidget(self.progress)
        
        self.result_label = QLabel("")
        self.result_label.setWordWrap(True)
        layout.addWidget(self.result_label)

    def on_save_draft(self):
        if self.current_project:
            self.current_project.research_text = self.text_input.toPlainText()
            self.db_manager.update_project(self.current_project)
            QMessageBox.information(self, "Success", "Draft saved successfully.")

    def on_analyze(self):
        content = self.text_input.toPlainText()
        if not content.strip():
            return
            
        if self.current_project:
            self.current_project.research_text = content
            self.db_manager.update_project(self.current_project)
            
        provider_name = self.vault.get_secret("ACTIVE_PROVIDER", "Stub")

        self.analyze_btn.setEnabled(False)
        self.progress.show()
        self.result_label.setText("Analyzing strategy...")
        
        from vishwakarma.app.providers.llm_provider import ProviderFactory
        import os
        fixtures_path = os.path.join(os.path.dirname(__file__), "../../../fixtures")
        
        try:
            provider = ProviderFactory.get_provider(provider_name, self.vault, fixtures_path)
        except Exception as e:
            self.on_error(str(e))
            QMessageBox.critical(self, "Provider Error", str(e))
            return
        
        self.worker = LLMWorker(provider, "intent_diagnose", {"text": content})
        self.worker.finished.connect(self.on_finished)
        self.worker.error.connect(self.on_error)
        self.worker.start()

    def on_finished(self, result):
        self.analyze_btn.setEnabled(True)
        self.progress.hide()
        if "detected_intent" in result:
            self.result_label.setText(f"<b>Detected Intent:</b> {result['detected_intent']}")
            self.on_analysis_finished(result)
        else:
            err_msg = result.get("error", "Unknown error")
            self.result_label.setText(f"<font color='red'><b>Error:</b> {err_msg}</font>")

    def on_error(self, message):
        self.analyze_btn.setEnabled(True)
        self.progress.hide()
        self.result_label.setText(f"<font color='red'><b>System Error:</b> {message}</font>")

    def set_project(self, project):
        self.current_project = project
        if project:
            self.text_input.setText(project.research_text or "")
            self.result_label.setText("")
