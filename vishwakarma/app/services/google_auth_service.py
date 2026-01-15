import os
import json
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials

# Relax scope matching to handle implicit 'openid' scope addition by Google
os.environ['OAUTHLIB_RELAX_TOKEN_SCOPE'] = '1'

class GoogleAuthService:
    SCOPES = [
        'openid',
        'https://www.googleapis.com/auth/userinfo.profile',
        'https://www.googleapis.com/auth/userinfo.email'
    ]

    def __init__(self, vault):
        self.vault = vault
        self._creds = None

    def get_credentials(self):
        token_json = self.vault.get_secret("GOOGLE_TOKEN_JSON")
        if token_json:
            self._creds = Credentials.from_authorized_user_info(json.loads(token_json), self.SCOPES)

        if not self._creds or not self._creds.valid:
            if self._creds and self._creds.expired and self._creds.refresh_token:
                self._creds.refresh(Request())
            else:
                client_config = self._get_client_config()
                if not client_config:
                    raise ValueError("Google Client ID and Secret not configured in Vault.")
                
                flow = InstalledAppFlow.from_client_config(client_config, self.SCOPES)
                self._creds = flow.run_local_server(port=0)
            
            # Save the credentials for the next run
            self.vault.save_secret("GOOGLE_TOKEN_JSON", self._creds.to_json())
        
        return self._creds

    def _get_client_config(self):
        client_id = self.vault.get_secret("GOOGLE_CLIENT_ID")
        client_secret = self.vault.get_secret("GOOGLE_CLIENT_SECRET")
        
        if not client_id or not client_secret:
            return None
            
        return {
            "installed": {
                "client_id": client_id,
                "client_secret": client_secret,
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
                "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
                "redirect_uris": ["http://localhost"]
            }
        }

    def sign_out(self):
        self.vault.save_secret("GOOGLE_TOKEN_JSON", "")
        self._creds = None
