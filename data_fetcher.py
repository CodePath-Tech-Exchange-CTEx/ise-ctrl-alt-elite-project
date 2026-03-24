import streamlit as st
from google.cloud import bigquery
from google.oauth2 import service_account
import uuid
from datetime import datetime
from google.api_core import exceptions

# ============================================================
# DATABASE CONNECTION
# ============================================================
PROJECT = "christian-stokes-hu"
DATASET = "ISE"

try:
    if "connections" in st.secrets and "gcp" in st.secrets["connections"]:
        info = st.secrets["connections"]["gcp"]
        creds = service_account.Credentials.from_service_account_info(info)
        client = bigquery.Client(credentials=creds, project=PROJECT)
    else:
        client = None
except Exception:
    client = None

# ============================================================
# HELPER
# ============================================================
def _query(sql):
    """Run a query and return results as a list of dicts. Returns [] if no client."""
    if client is None:
        return []
    try:
        return client.query(sql).to_dataframe().to_dict("records")
    except Exception as e:
        print(f"Query error: {e}")
        return []

# ============================================================
# get_workout_plan
# ============================================================
def get_workout_plan(routine_id):
    """
    Fetches the full list of exercises for a specific routine.
    Input:  routine_id (str)
    Output: list of exercise dicts
    """
    results = _query(f"""
        SELECT
            e.ExerciseID,
            e.Name,
            e.MuscleGroup,
            e.Sets,
            e.Reps,
            e.WeightValue,
            e.WeightUnit,
            e.RestSeconds
        FROM `{PROJECT}.{DATASET}.RoutineExercises` AS re
        JOIN `{PROJECT}.{DATASET}.Exercise` AS e
          ON re.ExerciseID = e.ExerciseID
        WHERE TRIM(re.RoutineID) = TRIM('{routine_id}')
        ORDER BY re.OrderIndex ASC
    """)
    return results

# ============================================================
# save_finished_workout
# ============================================================
def save_finished_workout(user_id, routine_id, start_time, exercises_completed):
    """
    Saves a completed workout session to the database.
    Input:  user_id, routine_id, start_time, exercises_completed (list of dicts)
    Output: True if successful, False otherwise
    """
    if client is None:
        return False

    workout_id = str(uuid.uuid4())
    end_time   = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    workout_header = [{
        "WorkoutID":       workout_id,
        "UserID":          user_id,
        "RoutineID":       routine_id,
        "StartTimestamp":  start_time,
        "EndTimestamp":    end_time,
    }]

    activity_rows = []
    for ex in exercises_completed:
        activity_rows.append({
            "ActivityID":     str(uuid.uuid4()),
            "WorkoutID":      workout_id,
            "ExerciseID":     ex.get("ExerciseID", ""),
            "SetsCompleted":  ex.get("Sets", 0),
            "RepsCompleted":  ex.get("Reps", 0),
            "WeightValue":    ex.get("WeightValue", 0.0),
            "WeightUnit":     ex.get("WeightUnit", "lbs"),
        })

    try:
        client.insert_rows_json(f"{PROJECT}.{DATASET}.Workouts",  workout_header)
        errors = client.insert_rows_json(f"{PROJECT}.{DATASET}.Activity", activity_rows)
        return errors == []
    except Exception as e:
        print(f"Error saving workout: {e}")
        return False

# ============================================================
# get_user_workouts
# ============================================================
def get_user_workouts(user_id):
    """
    Returns a list of user's workouts ordered by most recent.
    Input:  user_id (str)
    Output: list of dicts with keys workout_id, start_timestamp,
            end_timestamp, start_lat_lng, end_lat_lng,
            distance, steps, calories_burned
    """
    rows = _query(f"""
        SELECT
            WorkoutID,
            UserID,
            RoutineID,
            StartTimestamp,
            EndTimestamp,
            DateLogged
        FROM `{PROJECT}.{DATASET}.Workouts`
        WHERE UserID = '{user_id}'
        ORDER BY StartTimestamp DESC
        LIMIT 10
    """)

    workouts = []
    for r in rows:
        workouts.append({
            "workout_id":      r.get("WorkoutID"),
            "routine_id":      r.get("RoutineID"),
            "start_timestamp": str(r.get("StartTimestamp", "")),
            "end_timestamp":   str(r.get("EndTimestamp", "")),
            "date":            str(r.get("DateLogged", "")),
            "start_lat_lng":   None,
            "end_lat_lng":     None,
            "distance":        None,
            "steps":           None,
            "calories_burned": None,
        })
    return workouts

# ============================================================
# get_user_profile
# ============================================================
def get_user_profile(user_id):
    """
    Returns information about the given user.
    Input:  user_id (str)
    Output: dict with keys full_name, username, date_of_birth,
            profile_image, friends
    """
    rows = _query(f"""
        SELECT UserID, Username, Email, DateOfBirth
        FROM `{PROJECT}.{DATASET}.Users`
        WHERE UserID = '{user_id}'
        LIMIT 1
    """)

    if not rows:
        return {
            "full_name":     "Unknown",
            "username":      user_id,
            "date_of_birth": None,
            "profile_image": None,
            "friends":       [],
        }

    r = rows[0]
    return {
        "full_name":     r.get("Username", user_id),
        "username":      r.get("Username", user_id),
        "date_of_birth": str(r.get("DateOfBirth", "")),
        "profile_image": None,
        "friends":       [],
    }

# ============================================================
# get_user_posts
# ============================================================
def get_user_posts(user_id):
    """
    Returns a list of a user's posts.
    Input:  user_id (str)
    Output: list of dicts with keys user_id, post_id,
            timestamp, content, image
    """
    # Posts table not in our schema yet — return empty list
    return []

# ============================================================
# get_user_sensor_data
# ============================================================
def get_user_sensor_data(user_id, workout_id=None):
    """
    Returns sensor data for a given workout.
    Input:  user_id, workout_id (str)
    Output: list of dicts with keys sensor_type,
            timestamp, data, units
    """
    # Sensor data not in our schema — return empty list
    return []

# ============================================================
# get_genai_advice
# ============================================================
def get_genai_advice(user_id):
    """
    Returns AI-generated advice based on the user's workout history.
    Input:  user_id (str)
    Output: dict with keys advice_id, timestamp, content, image
    """
    # Get user's recent workouts to base advice on
    workouts = get_user_workouts(user_id)
    workout_count = len(workouts)

    if workout_count == 0:
        advice = "Get started! Log your first workout to begin tracking your progress."
    elif workout_count < 3:
        advice = f"Great start! You have {workout_count} workout(s) logged. Keep building that habit!"
    else:
        advice = f"You have {workout_count} workouts logged. Consistency is key — keep it up!"

    return {
        "advice_id": "advice1",
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "content":   advice,
        "image":     None,
    }

# ============================================================
# get_user_milestones
# ============================================================
def get_user_milestones(user_id):
    """
    Returns a list of the user's personal records (PRs).
    Input:  user_id (str)
    Output: list of dicts with keys milestone_id, exercise_name,
            pr_weight_value, pr_weight_unit, date_achieved
    """
    rows = _query(f"""
        SELECT
            m.MilestoneID,
            e.Name AS ExerciseName,
            m.PRWeightValue,
            m.PRWeightUnit,
            m.DateAchieved
        FROM `{PROJECT}.{DATASET}.Milestones` AS m
        JOIN `{PROJECT}.{DATASET}.Exercise` AS e
          ON m.ExerciseID = e.ExerciseID
        WHERE m.UserID = '{user_id}'
        ORDER BY m.DateAchieved DESC
    """)

    milestones = []
    for r in rows:
        milestones.append({
            "milestone_id":    r.get("MilestoneID"),
            "exercise_name":   r.get("ExerciseName"),
            "pr_weight_value": r.get("PRWeightValue"),
            "pr_weight_unit":  r.get("PRWeightUnit"),
            "date_achieved":   str(r.get("DateAchieved", "")),
        })
    return milestones