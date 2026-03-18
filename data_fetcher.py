import streamlit as st
from google.cloud import bigquery
from google.oauth2 import service_account
import uuid
from datetime import datetime

# Create the credentials object from Streamlit secrets
info = st.secrets["connections"]["gcp"]
creds = service_account.Credentials.from_service_account_info(info)

# Initialize the BigQuery Client
client = bigquery.Client(credentials=creds, project="christian-stokes-hu")

def get_workout_plan(routine_id):
    """
    Fetches the full list of exercises for a specific routine.
    Efficiency: One trip to the database to get the entire plan.
    """

    PROJECT = "christian-stokes-hu"
    DATASET = "ISE"

    query = f"""
        SELECT 
            e.ExerciseID, 
            e.Name, 
            e.MuscleGroup, 
            e.Sets, 
            e.Reps, 
            e.WeightValue, 
            e.WeightUnit, 
            e.RestSeconds
        FROM `christian-stokes-hu.ISE.RoutineExercises` AS re
        JOIN `christian-stokes-hu.ISE.Exercise` AS e 
          ON re.ExerciseID = e.ExerciseID
        WHERE re.RoutineID = '{routine_id}'
        ORDER BY re.OrderIndex ASC
    """
    try:
        print(f"DEBUG: Starting BigQuery fetch for {routine_id}...") # This goes to terminal
        query_job = client.query(query)
        results = query_job.to_dataframe().to_dict('records')
        
        print(f"DEBUG: Found {len(results)} exercises.") # This goes to terminal
        return results
    except Exception as e:
        print(f"!!! CRITICAL ERROR: {e}") # This forces the error to show in terminal
        return []

def save_finished_workout(user_id, routine_id, start_time, exercises_completed):
    """
    1. Creates a Workout session header.
    2. Logs each exercise performance into the Activity table.
    """
    PROJECT = "christian-stokes-hu"
    DATASET = "ISE"
    
    # Generate a unique ID for this specific workout session
    workout_id = str(uuid.uuid4())
    end_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    # Step 1: Insert into Workouts Table
    workout_header = [{
        "WorkoutID": workout_id,
        "UserID": user_id,
        "RoutineID": routine_id,
        "StartTimestamp": start_time,
        "EndTimestamp": end_time
    }]
    
    # Step 2: Prepare Activity Rows
    activity_rows = []
    for ex in exercises_completed:
        activity_rows.append({
            "ActivityID": str(uuid.uuid4()),
            "WorkoutID": workout_id,
            "ExerciseID": ex['ExerciseID'],
            "SetsCompleted": ex['Sets'], # Or get from user input if you added a counter
            "RepsCompleted": ex['Reps'],
            "WeightValue": ex['WeightValue'],
            "WeightUnit": ex['WeightUnit']
        })

    try:
        # Batch insert both (Efficiency: minimal API calls)
        client.insert_rows_json(f"{PROJECT}.{DATASET}.Workouts", workout_header)
        errors = client.insert_rows_json(f"{PROJECT}.{DATASET}.Activity", activity_rows)
        return errors == []
    except Exception as e:
        print(f"Error saving workout: {e}")
        return False