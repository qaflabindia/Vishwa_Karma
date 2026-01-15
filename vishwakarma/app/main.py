import sys
import os
from PySide6.QtWidgets import QApplication
from vishwakarma.app.ui.main_window import MainWindow
from vishwakarma.app.models.database import DatabaseManager
from vishwakarma.app.utils.vault import SecretVault

def main():
    # Setup App Data Dir
    app_data_dir = os.path.join(os.path.expanduser("~"), ".vishwakarma")
    os.makedirs(app_data_dir, exist_ok=True)
    
    db_path = os.path.join(app_data_dir, "vishwakarma.db")
    db_manager = DatabaseManager(db_path)
    vault = SecretVault(app_data_dir)
    
    app = QApplication(sys.argv)
    
    # Global styles could be added here
    app.setStyle("Fusion") 
    
    window = MainWindow(db_manager, vault)
    # In a real app, pass db_manager to controllers
    window.show()
    
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
