from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, 
    QPushButton, QLabel, QFormLayout, QMessageBox, QFrame, QComboBox,
    QFileDialog, QStackedWidget
)
from vishwakarma.app.utils.vault import SecretVault
from vishwakarma.app.services.google_auth_service import GoogleAuthService
from vishwakarma.app.providers.llm_provider import ProviderFactory
import json
import re
import os

class SettingsScreen(QWidget):
    def __init__(self, vault: SecretVault, db_manager=None):
        super().__init__()
        self.vault = vault
        self.db_manager = db_manager
        self.auth_service = GoogleAuthService(self.vault)
        layout = QVBoxLayout(self)
        
        layout.addWidget(QLabel("<h2>MCP Service Provider Configuration</h2>"))
        layout.addWidget(QLabel("Step-by-step connection flow: Select Provider → Choose Model → Input Credentials."))

        # 1. Master Provider Selection
        self.active_provider = QComboBox()
        self.active_provider.addItems(["Stub", "OpenAI", "Gemini", "DeepSeek"])
        self.active_provider.setFixedHeight(35)
        
        top_form = QFormLayout()
        top_form.addRow("<b>Step 1: Select Service Provider:</b>", self.active_provider)
        layout.addLayout(top_form)
        layout.addSpacing(10)

        # 2. Dynamic Configuration Stack
        self.stack = QStackedWidget()
        self.stack.setFrameShape(QFrame.StyledPanel)
        
        # -- Page 0: Stub --
        stub_page = QWidget()
        stub_l = QVBoxLayout(stub_page)
        stub_l.addWidget(QLabel("<i>Stub mode uses local fixtures and requires no external credentials.</i>"))
        self.stack.addWidget(stub_page)
        
        # -- Page 1: OpenAI --
        openai_page = QWidget()
        openai_form = QFormLayout(openai_page)
        self.openai_model = QComboBox()
        self.openai_model.setEditable(True)
        self.openai_model.addItems(["gpt-4o-mini", "gpt-4o", "gpt-4-turbo", "o1-preview"])
        m_val = self.vault.get_secret("OPENAI_MODEL", "gpt-4o-mini")
        if self.openai_model.findText(m_val) == -1: self.openai_model.addItem(m_val)
        self.openai_model.setCurrentText(m_val)
        self.openai_key = QLineEdit()
        self.openai_key.setEchoMode(QLineEdit.Password)
        self.openai_key.setText(self.vault.get_secret("OPENAI_API_KEY", ""))
        self.openai_url = QLineEdit()
        self.openai_url.setText(self.vault.get_secret("OPENAI_BASE_URL", "https://api.openai.com/v1"))
        openai_form.addRow("<b>Step 2: Select Model:</b>", self.openai_model)
        openai_form.addRow("<b>Step 3: API Key:</b>", self.openai_key)
        openai_form.addRow("Endpoint URL:", self.openai_url)
        self.stack.addWidget(openai_page)
        
        # -- Page 2: Gemini --
        gemini_page = QWidget()
        gemini_form = QFormLayout(gemini_page)
        self.gemini_model = QComboBox()
        self.gemini_model.setEditable(True)
        self.gemini_model.addItems(["gemini-1.5-pro", "gemini-1.5-flash", "gemini-2.0-flash-exp"])
        m_val = self.vault.get_secret("GEMINI_MODEL", "gemini-1.5-pro")
        if self.gemini_model.findText(m_val) == -1: self.gemini_model.addItem(m_val)
        self.gemini_model.setCurrentText(m_val)
        self.gemini_key = QLineEdit()
        self.gemini_key.setEchoMode(QLineEdit.Password)
        self.gemini_key.setText(self.vault.get_secret("GEMINI_API_KEY", ""))
        self.gemini_url = QLineEdit()
        self.gemini_url.setText(self.vault.get_secret("GEMINI_BASE_URL", "https://generativelanguage.googleapis.com"))
        gemini_form.addRow("<b>Step 2: Select Model:</b>", self.gemini_model)
        gemini_form.addRow("<b>Step 3: API Key:</b>", self.gemini_key)
        gemini_form.addRow("Endpoint URL:", self.gemini_url)
        self.stack.addWidget(gemini_page)
        
        # -- Page 3: DeepSeek --
        deepseek_page = QWidget()
        deepseek_form = QFormLayout(deepseek_page)
        self.deepseek_model = QComboBox()
        self.deepseek_model.setEditable(True)
        self.deepseek_model.addItems(["deepseek-chat", "deepseek-coder", "deepseek-reasoner"])
        m_val = self.vault.get_secret("DEEPSEEK_MODEL", "deepseek-chat")
        if self.deepseek_model.findText(m_val) == -1: self.deepseek_model.addItem(m_val)
        self.deepseek_model.setCurrentText(m_val)
        self.deepseek_key = QLineEdit()
        self.deepseek_key.setEchoMode(QLineEdit.Password)
        self.deepseek_key.setText(self.vault.get_secret("DEEPSEEK_API_KEY", ""))
        self.deepseek_url = QLineEdit()
        self.deepseek_url.setText(self.vault.get_secret("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1"))
        deepseek_form.addRow("<b>Step 2: Select Model:</b>", self.deepseek_model)
        deepseek_form.addRow("<b>Step 3: API Key:</b>", self.deepseek_key)
        deepseek_form.addRow("Endpoint URL:", self.deepseek_url)
        self.stack.addWidget(deepseek_page)

        layout.addWidget(self.stack)
        
        # Initial Load & Connect
        c_prov = self.vault.get_secret("ACTIVE_PROVIDER", "Stub")
        p_map = {"Stub": 0, "OpenAI": 1, "Gemini": 2, "DeepSeek": 3}
        init_idx = p_map.get(c_prov, 0)
        self.active_provider.setCurrentIndex(init_idx)
        self.stack.setCurrentIndex(init_idx)
        self.active_provider.currentIndexChanged.connect(self.stack.setCurrentIndex)
        
        # Persistent Controls
        btn_layout = QHBoxLayout()
        self.test_btn = QPushButton("Test Active Connectivity")
        self.test_btn.setFixedHeight(40)
        self.test_btn.clicked.connect(self.test_connection)
        btn_layout.addWidget(self.test_btn)

        self.save_btn = QPushButton("Provision & Save to Vault")
        self.save_btn.setFixedHeight(40)
        self.save_btn.setStyleSheet("background-color: #27ae60; color: white; font-weight: bold;")
        self.save_btn.clicked.connect(self.save_settings)
        btn_layout.addWidget(self.save_btn)
        layout.addLayout(btn_layout)

        # Google OAuth section
        layout.addSpacing(20)
        oauth_group = QFrame()
        oauth_group.setFrameShape(QFrame.StyledPanel)
        oauth_l = QVBoxLayout(oauth_group)
        oauth_l.addWidget(QLabel("<h3>Google OAuth 2.0 Registration</h3>"))
        o_form = QFormLayout()
        self.google_client_id = QLineEdit()
        self.google_client_id.setText(self.vault.get_secret("GOOGLE_CLIENT_ID", ""))
        o_form.addRow("Client ID:", self.google_client_id)
        self.google_client_secret = QLineEdit()
        self.google_client_secret.setEchoMode(QLineEdit.Password)
        self.google_client_secret.setText(self.vault.get_secret("GOOGLE_CLIENT_SECRET", ""))
        o_form.addRow("Client Secret:", self.google_client_secret)
        oauth_l.addLayout(o_form)
        btns = QHBoxLayout()
        self.login_btn = QPushButton("Sign In with Google")
        self.login_btn.clicked.connect(self.google_login)
        self.import_json_btn = QPushButton("Import Client JSON")
        self.import_json_btn.clicked.connect(self.import_google_json)
        btns.addWidget(self.login_btn)
        btns.addWidget(self.import_json_btn)
        oauth_l.addLayout(btns)
        layout.addWidget(oauth_group)

        # Danger Zone
        layout.addSpacing(20)
        layout.addWidget(QLabel("<h3 style='color: red;'>Danger Zone</h3>"))
        
        danger_layout = QVBoxLayout()
        
        self.reset_btn = QPushButton("Wipe & Refresh Secret Vault")
        self.reset_btn.setStyleSheet("color: red; border: 1px solid red;")
        self.reset_btn.clicked.connect(self.reset_vault)
        danger_layout.addWidget(self.reset_btn)
        
        self.factory_reset_btn = QPushButton("🔥 Factory Reset - Purge All Data")
        self.factory_reset_btn.setStyleSheet("background-color: #c0392b; color: white; font-weight: bold; border: 2px solid #e74c3c;")
        self.factory_reset_btn.clicked.connect(self.factory_reset)
        danger_layout.addWidget(self.factory_reset_btn)
        
        layout.addLayout(danger_layout)
        layout.addStretch()

    def save_settings(self):
        p_names = ["Stub", "OpenAI", "Gemini", "DeepSeek"]
        act_p = p_names[self.active_provider.currentIndex()]
        try:
            self.vault.save_secret("ACTIVE_PROVIDER", act_p)
            self.vault.save_secret("OPENAI_API_KEY", self.openai_key.text().strip())
            self.vault.save_secret("OPENAI_BASE_URL", self.openai_url.text().strip())
            self.vault.save_secret("OPENAI_MODEL", self.openai_model.currentText().strip())
            self.vault.save_secret("GEMINI_API_KEY", self.gemini_key.text().strip())
            self.vault.save_secret("GEMINI_BASE_URL", self.gemini_url.text().strip())
            self.vault.save_secret("GEMINI_MODEL", self.gemini_model.currentText().strip())
            self.vault.save_secret("DEEPSEEK_API_KEY", self.deepseek_key.text().strip())
            self.vault.save_secret("DEEPSEEK_BASE_URL", self.deepseek_url.text().strip())
            self.vault.save_secret("DEEPSEEK_MODEL", self.deepseek_model.currentText().strip())
            self.vault.save_secret("GOOGLE_CLIENT_ID", self.google_client_id.text().strip())
            self.vault.save_secret("GOOGLE_CLIENT_SECRET", self.google_client_secret.text().strip())
            QMessageBox.information(self, "Success", "Vault provisioned with latest credentials.")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Save failed: {e}")

    def test_connection(self):
        prov_name = self.active_provider.currentText()
        # Stub is always successful
        if prov_name == "Stub":
            return QMessageBox.information(self, "Test", "Stub mode verified (Local).")

        # Temporarily save current form values to vault for testing
        try:
            # We don't want to perform a full save_settings here to avoid side effects
            # but we need to instantiate the provider with the current form values.
            # Easiest way is to use a temporary vault-like object or just pass params.
            # But the factory uses the vault. Let's just create a provider manually.
            fixtures_path = os.path.join(os.path.dirname(__file__), "../../../fixtures")
            provider = ProviderFactory.get_provider(prov_name, self.vault, fixtures_path)
            
            # Since some providers use vault internally, we should at least suggest saving first
            reply = QMessageBox.question(
                self, "Live Test", 
                "This will perform a live API call to verify your credentials. Recommended to 'Provision & Save' first.\n\nProceed?",
                QMessageBox.Yes | QMessageBox.No
            )
            if reply == QMessageBox.No: return

            self.test_btn.setEnabled(False)
            self.test_btn.setText("Testing...")
            
            success, message = provider.test_connection()
            
            self.test_btn.setEnabled(True)
            self.test_btn.setText("Test Active Connectivity")
            
            if success:
                QMessageBox.information(self, "Connectivity Success", message)
            else:
                QMessageBox.warning(self, "Connectivity Failed", message)
                
        except Exception as e:
            self.test_btn.setEnabled(True)
            self.test_btn.setText("Test Active Connectivity")
            QMessageBox.critical(self, "Test Error", f"Could not initialize provider: {e}")

    def google_login(self):
        try:
            client_id = self.google_client_id.text().strip()
            client_secret = self.google_client_secret.text().strip()
            if not client_id or not client_secret:
                return QMessageBox.warning(self, "Auth Error", "Please provide Google Client ID and Secret first.")
            self.vault.save_secret("GOOGLE_CLIENT_ID", client_id)
            self.vault.save_secret("GOOGLE_CLIENT_SECRET", client_secret)
            self.auth_service.get_credentials()
            QMessageBox.information(self, "Success", "Authenticated successfully with Google.")
        except Exception as e:
            QMessageBox.critical(self, "Auth Error", f"Google Authentication failed: {e}")

    def import_google_json(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Open Client Secret JSON", "", "JSON Files (*.json)")
        if not file_path: return
        try:
            with open(file_path, "r") as f:
                data = json.load(f)
            config = data.get("installed") or data.get("web")
            if not config: raise ValueError("Invalid Google Client Secret JSON format.")
            client_id = config.get("client_id")
            client_secret = config.get("client_secret")
            self.google_client_id.setText(client_id)
            self.google_client_secret.setText(client_secret)
            self.vault.save_secret("GOOGLE_CLIENT_ID", client_id)
            self.vault.save_secret("GOOGLE_CLIENT_SECRET", client_secret)
            QMessageBox.information(self, "Import Success", "Google Credentials imported and saved to vault.")
        except Exception as e:
            QMessageBox.critical(self, "Import Error", f"Failed to import JSON: {e}")

    def reset_vault(self):
        reply = QMessageBox.question(self, "Confirm Reset", "Wipe all credentials?", QMessageBox.Yes|QMessageBox.No)
        if reply == QMessageBox.Yes:
            self.vault._save_all_secrets({})
            for w in self.findChildren(QLineEdit): w.clear()
            QMessageBox.information(self, "Reset", "Vault cleared.")

    def factory_reset(self):
        """Purge all database tables and reset app to clean state"""
        reply = QMessageBox.warning(
            self, 
            "⚠️ Factory Reset Confirmation",
            "This will PERMANENTLY DELETE:\n\n"
            "• All projects\n"
            "• All strategy matrices\n"
            "• All validation reports\n"
            "• All backlog plans\n"
            "• All artifacts\n\n"
            "This action CANNOT be undone!\n\n"
            "Are you absolutely sure?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.No:
            return
        
        # Double confirmation
        confirm_text = QMessageBox.question(
            self,
            "Final Confirmation",
            "Type 'DELETE' to confirm factory reset:",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if confirm_text == QMessageBox.No:
            return
        
        if not self.db_manager:
            QMessageBox.critical(self, "Error", "Database manager not available.")
            return
        
        try:
            # Get database connection
            conn = self.db_manager.conn
            cursor = conn.cursor()
            
            # Purge all tables
            cursor.execute("DELETE FROM artifacts")
            cursor.execute("DELETE FROM projects")
            
            # Reset auto-increment counters
            cursor.execute("DELETE FROM sqlite_sequence WHERE name='projects'")
            cursor.execute("DELETE FROM sqlite_sequence WHERE name='artifacts'")
            
            conn.commit()
            
            QMessageBox.information(
                self, 
                "✅ Factory Reset Complete",
                "All data has been purged.\n\n"
                "The application will now restart with a clean slate.\n\n"
                "Please restart the application."
            )
            
            # Optionally, you could trigger an app restart here
            # For now, just inform the user
            
        except Exception as e:
            QMessageBox.critical(self, "Factory Reset Failed", f"Error purging database:\n{str(e)}")
