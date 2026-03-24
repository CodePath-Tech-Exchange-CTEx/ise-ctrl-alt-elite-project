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

def get_user_routines(user_id):
    """
    Fetch all routines for a user and group exercises under each routine.
    """
    PROJECT = "christian-stokes-hu"
    DATASET = "ISE"

    if client is None:
        return {}

    query = f"""
        SELECT
            r.RoutineID,
            r.Name AS routine_name,
            re.OrderIndex,
            e.ExerciseID,
            e.Name AS exercise_name,
            e.Sets,
            e.Reps,
            e.WeightValue,
            e.WeightUnit,
            e.RestSeconds
        FROM `{PROJECT}.{DATASET}.Routines` AS r
        LEFT JOIN `{PROJECT}.{DATASET}.RoutineExercises` AS re
          ON r.RoutineID = re.RoutineID
        LEFT JOIN `{PROJECT}.{DATASET}.Exercise` AS e
          ON re.ExerciseID = e.ExerciseID
        WHERE TRIM(r.UserID) = TRIM('{user_id}')
        ORDER BY r.Name ASC, re.OrderIndex ASC
    """

    try:
        rows = client.query(query).to_dataframe().to_dict("records")
        routines_map = {}

        for row in rows:
            routine_name = row["routine_name"]

            if routine_name not in routines_map:
                routines_map[routine_name] = []

            if row.get("ExerciseID"):
                weight_value = row.get("WeightValue")
                weight_unit = row.get("WeightUnit") or ""
                weight_text = f"{weight_value} {weight_unit}".strip() if weight_value is not None else "BW"

                routines_map[routine_name].append({
                    "name": row["exercise_name"],
                    "sets": int(row["Sets"]) if row["Sets"] is not None else 0,
                    "reps": int(row["Reps"]) if row["Reps"] is not None else 0,
                    "weight": weight_text,
                    "rest_seconds": int(row["RestSeconds"]) if row["RestSeconds"] is not None else 60
                })

        return routines_map

    except Exception as e:
        print(f"Error fetching user routines: {e}")
        return {}