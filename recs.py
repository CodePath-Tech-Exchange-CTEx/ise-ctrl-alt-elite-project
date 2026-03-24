import vertexai
from vertexai.generative_models import GenerativeModel
from google.oauth2 import service_account
import streamlit as st
import data_fetcher as db
from datetime import datetime

"""# 1. Load the credentials from your Streamlit secrets
try:
    info = st.secrets["connections"]["gcp"]
    creds = service_account.Credentials.from_service_account_info(info)
    
    # 2. Initialize Vertex AI EXPLICITLY with these credentials
    vertexai.init(
        project="kimberly-mathieu-hu", 
        location="us-central1",
        credentials=creds  # <--- CRITICAL: This stops the 503 metadata error
    )
    
    model = GenerativeModel("gemini-2.5-flash")
except Exception as e:
    print(f"Failed to initialize Vertex AI: {e}")
    model = None"""
def get_model():
    """Lazily initialize the Vertex AI model to better handle missing credentials."""
    try:
        if "connections" in st.secrets and "gcp" in st.secrets["connections"]:
            # Streamlit secrets act like dicts, but explicitly converting ensures compatibility
            info = dict(st.secrets["connections"]["gcp"])
            creds = service_account.Credentials.from_service_account_info(info)
            
            vertexai.init(
                project="kimberly-mathieu-hu", 
                location="us-central1",
                credentials=creds
            )
            return GenerativeModel("gemini-2.5-flash"), None
        else:
            return None, "GCP credentials ('connections.gcp') are missing from Streamlit secrets."
    except Exception as e:
        return None, f"Failed to initialize Vertex AI: {str(e)}"

def get_genai_advice(user_id):
    try:
        model, error_msg = get_model()
        if model is None:
            return {
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "content": f"**Configuration Error:** Cannot generate recommendations because Vertex AI is not properly configured.\n\n*Details: {error_msg}*",
                "image": None
            }

        # 1. Grab all data from both tables
        all_milestones = db.get_user_milestones(user_id)
        all_routines = db.get_user_routines_all(user_id)

        # 2. Build a robust prompt using the raw data
        # We use str() to convert the list of dicts into a text format Gemini understands
        prompt = f"""
        You are a highly advanced AI Fitness & Nutrition Coach. 
        Analyze the following raw database records for User ID: {user_id}
        
        MILESTONE DATA:
        {str(all_milestones) if all_milestones else "No records found in Milestones table."}
        
        ROUTINE DATA:
        {str(all_routines) if all_routines else "No records found in Routines table."}

        Task:
        - Based on any progress or workout history found in these records, create a 
          personalized Workout and Diet recommendation.
        - If the records are empty, provide a 'Getting Started' plan for a beginner.
        - Format the response using professional Markdown (use bolding and bullet points).
        """

        # 3. Call Vertex AI
        response = model.generate_content(prompt)
        
        return {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "content": response.text,
            "image": None
        }

    except Exception as e:
        print(f"!!! REAL AI ERROR: {e}")
      #  return None
        return {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "content": f"**An error occurred while generating advice:** {str(e)}",
            "image": None
        }