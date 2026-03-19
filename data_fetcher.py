import streamlit as st
from google.cloud import bigquery
from google.oauth2 import service_account
import uuid
from datetime import datetime
from google.api_core import exceptions
#Added for the writing routine and exercises-----

from google.cloud.bigquery import QueryJobConfig, ScalarQueryParameter


try:
    if "connections" in st.secrets and "gcp" in st.secrets["connections"]:
        info = st.secrets["connections"]["gcp"]
        creds = service_account.Credentials.from_service_account_info(info)
        client = bigquery.Client(credentials=creds, project="christian-stokes-hu")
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
        WHERE TRIM(re.RoutineID) = TRIM('{routine_id}')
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
    
def get_user_profile(user_id):
    # Temporary mock data until the DB is ready
    return {
        "full_name": "Test User",
        "username": "tester123",
        "friends": ["friend1", "friend2"],
        "profile_image": None
    }

def get_user_workouts(user_id):
    return [] # Return empty list so the page loads without crashing

def get_user_posts(user_id):
    return []

def get_user_sensor_data(user_id):
    return []

def get_genai_advice(user_id):
    return None

# Added for writing routines and exercies to DB
PROJECT = "christian-stokes-hu"
DATASET = "ISE"

def save_routine_to_db(user_id, routine_name, exercises, routine_id=None):
    """
    Saves one routine and all of its exercises to BigQuery.
    Deletes the old version first, then inserts the updated one.
    """
    if client is None:
        return False

    routine_id = routine_id or str(uuid.uuid4())
    now = datetime.utcnow().isoformat()

    try:
        delete_cfg = QueryJobConfig(
            query_parameters=[
                ScalarQueryParameter("routine_id", "STRING", routine_id)
            ]
        )

        client.query(
            f"DELETE FROM `{PROJECT}.{DATASET}.RoutineExercises` WHERE RoutineID = @routine_id",
            job_config=delete_cfg,
        ).result()

        client.query(
            f"DELETE FROM `{PROJECT}.{DATASET}.Routines` WHERE RoutineID = @routine_id",
            job_config=delete_cfg,
        ).result()

        routine_row = [{
            "RoutineID": routine_id,
            "UserID": user_id,
            "RoutineName": routine_name,
            "CreatedAt": now,
            "UpdatedAt": now,
        }]

        client.insert_rows_json(f"{PROJECT}.{DATASET}.Routines", routine_row)

        exercise_rows = []
        for i, ex in enumerate(exercises):
            exercise_rows.append({
                "ExerciseID": ex.get("exercise_id", str(uuid.uuid4())),
                "RoutineID": routine_id,
                "UserID": user_id,
                "ExerciseName": ex.get("name", ""),
                "Sets": int(ex.get("sets", 3)),
                "Reps": int(ex.get("reps", 10)),
                "WeightValue": float(ex.get("weight_value", 0)),
                "WeightUnit": ex.get("weight_unit", "lbs"),
                "RestSeconds": int(ex.get("rest_seconds", 60)),
                "OrderIndex": i,
                "CreatedAt": now,
                "UpdatedAt": now,
            })

        if exercise_rows:
            client.insert_rows_json(f"{PROJECT}.{DATASET}.RoutineExercises", exercise_rows)

        return True

    except Exception as e:
        print(f"Error saving routine to DB: {e}")
        return False



