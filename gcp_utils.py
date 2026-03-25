import os
import json
import streamlit as st
import google.auth
from google.oauth2 import service_account
from google.cloud import bigquery


def get_gcp_credentials():
    # 1. Check for the Environment Variable (Cloud Run fallback)
    if "STREAMLIT_CONNECTIONS_GCP_JSON" in os.environ:
        try:
            secret_data = json.loads(os.environ["STREAMLIT_CONNECTIONS_GCP_JSON"])
            return service_account.Credentials.from_service_account_info(secret_data)
        except Exception as e:
            st.error(f"Error parsing Environment Variable JSON: {e}")

    # 2. Check for Streamlit Secrets (Local / Cloud Shell)
    if "connections" in st.secrets and "gcp" in st.secrets["connections"]:
        info = st.secrets["connections"]["gcp"]
        return service_account.Credentials.from_service_account_info(info)

    # 3. NEW: Cloud Run / ADC (this is the key addition)
    try:
        credentials, _ = google.auth.default()
        return credentials
    except Exception as e:
        st.error(f"ADC fallback failed: {e}")

    return None


def get_bigquery_client():
    creds = get_gcp_credentials()

    # Try to determine project ID
    project_id = None

    if "STREAMLIT_CONNECTIONS_GCP_JSON" in os.environ:
        try:
            project_id = json.loads(os.environ["STREAMLIT_CONNECTIONS_GCP_JSON"]).get("project_id")
        except:
            pass

    if not project_id and "connections" in st.secrets and "gcp" in st.secrets["connections"]:
        project_id = st.secrets["connections"]["gcp"].get("project_id")

    # Fallback to ADC project
    if not project_id:
        try:
            _, project_id = google.auth.default()
        except:
            pass

    try:
        return bigquery.Client(
            credentials=creds,
            project=project_id
        )
    except Exception as e:
        st.error(f"Failed to create BigQuery client: {e}")
        return None