import vertexai
from vertexai.generative_models import GenerativeModel
from google.oauth2 import service_account
import streamlit as st
import data_fetcher as db
from datetime import datetime

# 1. Load the credentials from your Streamlit secrets
try:
    info = st.secrets["connections"]["gcp"]
    creds = service_account.Credentials.from_service_account_info(info)
    
    # 2. Initialize Vertex AI EXPLICITLY with these credentials
    vertexai.init(
        project="christian-stokes-hu", 
        location="us-central1",
        credentials=creds  # <--- CRITICAL: This stops the 503 metadata error
    )
    
    model = GenerativeModel("gemini-1.5-flash")
except Exception as e:
    print(f"Failed to initialize Vertex AI: {e}")
    model = None

def get_genai_advice(user_id):
    try:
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
        return None