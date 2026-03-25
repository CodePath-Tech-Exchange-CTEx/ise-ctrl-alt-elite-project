import vertexai
from vertexai.generative_models import GenerativeModel
import streamlit as st
import data_fetcher as db
from datetime import datetime
from gcp_utils import get_gcp_credentials

def get_model():
    """Lazily initialize the Vertex AI model using the global helper."""
    try:
        creds = get_gcp_credentials()
        if creds:
            vertexai.init(
                project="kimberly-mathieu-hu", 
                location="us-central1",
                credentials=creds
            )
            # Using 1.5-flash as it's the current stable best-performer for this use case
            return GenerativeModel("gemini-2.5-flash"), None
        else:
            return None, "GCP credentials could not be found in Environment Variables or Secrets."
    except Exception as e:
        return None, f"Failed to initialize Vertex AI: {str(e)}"

def get_genai_advice(user_id):
    try:
        # 1. Initialize the model inside the function
        model, error_msg = get_model()
        
        if model is None:
            return {
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "content": f"**Configuration Error:** {error_msg}",
                "image": None
            }

        # 2. Grab all data from both tables
        all_milestones = db.get_user_milestones(user_id)
        all_routines = db.get_user_routines_all(user_id)

        # 3. Build the prompt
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

        # 4. Call Vertex AI
        response = model.generate_content(prompt)
        
        return {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "content": response.text,
            "image": None
        }

    except Exception as e:
        print(f"!!! REAL AI ERROR: {e}")
        return {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "content": f"**An error occurred while generating advice:** {str(e)}",
            "image": None
        }