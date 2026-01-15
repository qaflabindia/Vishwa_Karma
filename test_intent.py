import os
import sys
import json

# Add project root to path
sys.path.append(os.getcwd())

from vishwakarma.app.utils.vault import SecretVault
from vishwakarma.app.providers.llm_provider import ProviderFactory

def test_intent_analysis():
    # Setup
    app_data_dir = os.path.join(os.path.expanduser("~"), ".vishwakarma")
    vault = SecretVault(app_data_dir)
    
    # Get active provider
    provider_name = vault.get_secret("ACTIVE_PROVIDER", "Stub")
    print(f"Using Provider: {provider_name}")
    
    try:
        provider = ProviderFactory.get_provider(provider_name, vault)
    except Exception as e:
        print(f"Failed to init provider: {e}")
        return

    # User's specific input
    strategy_input = "Buy one Get One Offer to boost sales of Pizza in self-owned stores of tier 1 cities"
    
    print(f"\nAnalyzing Input: '{strategy_input}'\n")
    
    # Run Intent Diagnosis
    result = provider.generate("intent_diagnose", "You are a Strategy Analyst.", {"text": strategy_input})
    
    print("--- RAW RESULT ---")
    print(json.dumps(result, indent=2))
    print("------------------")

if __name__ == "__main__":
    test_intent_analysis()
