import streamlit as st
from google.cloud import bigquery
from google.oauth2 import service_account
import uuid
from datetime import datetime
from google.api_core import exceptions

try:
    if "connections" in st.secrets and "gcp" in st.secrets["connections"]:
        info = st.secrets["connections"]["gcp"]
        creds = service_account.Credentials.from_service_account_info(info)
        client = bigquery.Client(credentials=creds, project="christian-stokes-hu")
        client = bigquery.Client(credentials=creds, project="kimberly-mathieu-hu")
    else:
        # This happens in GitHub Actions
        client = None 
except Exception:
    # This also happens if the file is missing entirely
    client = None

def get_workout_plan(routine_id):
    """
    Fetches the full list of exercises for a specific routine.
    Efficiency: One trip to the database to get the entire plan.
    """
    if client is None:
        return []

    PROJECT = "christian-stokes-hu"
    DATASET = "ISE"

    query = """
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
        WHERE TRIM(re.RoutineID) = TRIM(@routine_id)
        ORDER BY re.OrderIndex ASC
    """
    job_config = bigquery.QueryJobConfig(
        query_parameters=[
            bigquery.ScalarQueryParameter("routine_id", "STRING", routine_id)
        ]
    )
    try:
        print(f"DEBUG: Starting BigQuery fetch for {routine_id}...") # This goes to terminal
        query_job = client.query(query, job_config=job_config)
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
    if client is None:
        print("Error: BigQuery client is not initialized.")
        return False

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
    
def get_user_profile(user_id):
    # Temporary mock data until the DB is ready
    return {
        "full_name": "Test User",
        "username": "tester123",
        "friends": ["friend1", "friend2"],
        "profile_image": None
    }

def get_user_workouts(user_id):
    if client is None:
        return []

    query = """
        SELECT
            WorkoutID,
            UserID,
            RoutineID,
            StartTimestamp,
            EndTimestamp,
            DATE(StartTimestamp) AS date
        FROM `christian-stokes-hu.ISE.Workouts`
        WHERE UserID = @user_id
        ORDER BY StartTimestamp DESC
    """

    job_config = bigquery.QueryJobConfig(
        query_parameters=[
            bigquery.ScalarQueryParameter("user_id", "STRING", user_id)
        ]
    )

    try:
        rows = client.query(query, job_config=job_config).result()
        return [dict(row.items()) for row in rows]
    except Exception as e:
        print(f"Error fetching workouts: {e}")
        return []

def get_user_posts(user_id):
    return []

def get_user_sensor_data(user_id):
    return []

def get_user_milestones(user_id):
    """Fetches every column from the Milestones table for this user."""
    query = f"""
        SELECT * FROM `christian-stokes-hu.ISE.Milestones` 
        WHERE UserID = '{user_id}'
    """
    try:
        # Converting to a list of dictionaries (one for each row)
        return client.query(query).to_dataframe().to_dict('records')
    except Exception as e:
        print(f"Milestone Fetch Error: {e}")
        return []

def get_user_routines_all(user_id):
    """Fetches every column from the Routines table for this user."""
    # Note: Using UserID filter assuming your Routines table has an Owner/UserID column
    query = f"""
        SELECT * FROM `christian-stokes-hu.ISE.Routines` 
        WHERE UserID = '{user_id}'
    """
    try:
        return client.query(query).to_dataframe().to_dict('records')
    except Exception as e:
        print(f"Routine Fetch Error: {e}")
        return []