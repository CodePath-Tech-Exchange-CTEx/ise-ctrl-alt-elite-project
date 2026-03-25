import os
import json
import streamlit as st
from google.oauth2 import service_account

def get_gcp_credentials():
    # 1. Check for the Environment Variable (for Cloud Run)
    if "STREAMLIT_CONNECTIONS_GCP_JSON" in os.environ:
        try:
            secret_data = json.loads(os.environ["STREAMLIT_CONNECTIONS_GCP_JSON"])
            return service_account.Credentials.from_service_account_info(secret_data)
        except Exception as e:
            st.error(f"Error parsing Environment Variable JSON: {e}")
    
    # 2. Check for Streamlit Secrets (for Local/Cloud Shell)
    if "connections" in st.secrets and "gcp" in st.secrets["connections"]:
        info = st.secrets["connections"]["gcp"]
        return service_account.Credentials.from_service_account_info(info)
    
    return None