import os
import sys

# Add project root to path
sys.path.append(os.getcwd())

from vishwakarma.app.utils.vault import SecretVault

def test_vault():
    app_data_dir = os.path.join(os.path.expanduser("~"), ".vishwakarma_test")
    os.makedirs(app_data_dir, exist_ok=True)
    
    vault = SecretVault(app_data_dir)
    print(f"Initial ACTIVE_PROVIDER: {vault.get_secret('ACTIVE_PROVIDER', 'MISSING')}")
    
    vault.save_secret('ACTIVE_PROVIDER', 'OpenAI')
    print(f"Saved OpenAI. Reading back: {vault.get_secret('ACTIVE_PROVIDER')}")
    
    # Simulate restart
    vault2 = SecretVault(app_data_dir)
    print(f"After 'restart': {vault2.get_secret('ACTIVE_PROVIDER')}")

if __name__ == "__main__":
    test_vault()
