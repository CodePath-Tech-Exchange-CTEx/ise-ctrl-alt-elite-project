import streamlit as st
from google.cloud import bigquery
from google.oauth2 import service_account
import uuid
from datetime import datetime
import datetime as dt
from google.api_core import exceptions
from gcp_utils import get_gcp_credentials
from gcp_utils import get_bigquery_client

# 2. Use the helper to initialize the client
try:
    creds = get_gcp_credentials()
    if creds:
        # We use the 'christian-stokes-hu' project ID because that is where the DB lives
        client = get_bigquery_client()
    else:
        print("DEBUG: No credentials found. BigQuery client is None.")
        client = None
except Exception as e:
    print(f"DEBUG: Failed to initialize BigQuery: {e}")
    client = None

# ============================================================
# HELPER
# ============================================================
def _query(sql, job_config=None):
    """Run a query and return results as a list of dicts."""
    if client is None:
        return []
    try:
        if job_config:
            return client.query(sql, job_config=job_config).to_dataframe().to_dict("records")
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
    if client is None:
        return []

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
    return _query(query, job_config)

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
        print("Error: BigQuery client is not initialized.")
        return False

    workout_id = str(uuid.uuid4())
    end_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    workout_header = [{
        "WorkoutID": workout_id,
        "UserID": user_id,
        "RoutineID": routine_id,
        "StartTimestamp": start_time,
        "EndTimestamp": end_time,
    }]

    activity_rows = []
    for ex in (exercises_completed or []):
        activity_rows.append({
            "ActivityID": str(uuid.uuid4()),
            "WorkoutID": workout_id,
            "ExerciseID": ex.get("ExerciseID", ""),
            "SetsCompleted": ex.get("Sets", 0),
            "RepsCompleted": ex.get("Reps", 0),
            "WeightValue": ex.get("WeightValue", 0.0),
            "WeightUnit": ex.get("WeightUnit", "lbs"),
        })

    try:
        client.insert_rows_json("christian-stokes-hu.ISE.Workouts", workout_header)
        errors = client.insert_rows_json("christian-stokes-hu.ISE.Activity", activity_rows)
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

    rows = _query(query, job_config)
    workouts = []
    for r in rows:
        workouts.append({
            "workout_id": r.get("WorkoutID"),
            "routine_id": r.get("RoutineID"),
            "start_timestamp": str(r.get("StartTimestamp", "")),
            "end_timestamp": str(r.get("EndTimestamp", "")),
            "date": str(r.get("date", "")),
            "start_lat_lng": None,
            "end_lat_lng": None,
            "distance": None,
            "steps": None,
            "calories_burned": None,
        })
    return workouts

# ============================================================
# save_routine
# ============================================================
def save_routine(user_id, routine_name, exercises=None):
    """
    Saves a new routine and its associated exercises to the database.
    Input: user_id (str), routine_name (str), exercises (list of dicts)
    Output: True if successful, False otherwise
    """
    if client is None:
        print("Error: BigQuery client is not initialized.")
        return False

    routine_id = str(uuid.uuid4())
    routine_data = [{
        "RoutineID": routine_id,
        "UserID": user_id,
        "Name": routine_name,
    }]

    exercise_rows = []
    re_rows = []

    if exercises:
        for idx, ex in enumerate(exercises):
            ex_id = str(uuid.uuid4())
            exercise_rows.append({
                "ExerciseID": ex_id,
                "Name": ex.get("name"),
                "Sets": ex.get("sets"),
                "Reps": ex.get("reps"),
                "WeightValue": 0.0,
                "WeightUnit": "lbs",
                "RestSeconds": 60,
                "MuscleGroup": "Other"
            })
            re_rows.append({
                "RoutineID": routine_id,
                "ExerciseID": ex_id,
                "OrderIndex": idx
            })

    try:
        # Insert routine header
        errors_routine = client.insert_rows_json("christian-stokes-hu.ISE.Routines", routine_data)
        if errors_routine:
            print(f"Error inserting routine data: {errors_routine}")
            return False

        # If there are exercises, insert them and their routine mappings
        if exercise_rows:
            errors_exercise = client.insert_rows_json("christian-stokes-hu.ISE.Exercise", exercise_rows)
            if errors_exercise:
                print(f"Error inserting exercise data: {errors_exercise}")
                return False

            errors_routine_exercises = client.insert_rows_json("christian-stokes-hu.ISE.RoutineExercises", re_rows)
            if errors_routine_exercises:
                print(f"Error inserting routine exercises data: {errors_routine_exercises}")
                return False
        
        return True # All insertions successful
    except Exception as e:
        print(f"Error saving routine: {e}")
        return False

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
        FROM `christian-stokes-hu.ISE.Users`
        WHERE UserID = '{user_id}'
        LIMIT 1
    """)

    if not rows:
        return {
            "full_name": "Unknown",
            "username": user_id,
            "date_of_birth": None,
            "profile_image": None,
            "friends": [],
        }

    r = rows[0]
    return {
        "full_name": r.get("Username", user_id),
        "username": r.get("Username", user_id),
        "date_of_birth": str(r.get("DateOfBirth", "")),
        "profile_image": None,
        "friends": [],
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
    return []

# ============================================================
# get_genai_advice
# ============================================================
def get_genai_advice(user_id):
    """
    Returns AI-generated advice — delegates to recs.py if available,
    falls back to simple advice based on workout count.
    Input:  user_id (str)
    Output: dict with keys advice_id, timestamp, content, image
    """
    try:
        from recs import get_genai_advice as recs_advice
        return recs_advice(user_id)
    except Exception:
        pass

    workouts = get_user_workouts(user_id)
    count = len(workouts)

    if count == 0:
        advice = "Get started! Log your first workout to begin tracking your progress."
    elif count < 3:
        advice = f"Great start! You have {count} workout(s) logged. Keep building that habit!"
    else:
        advice = f"You have {count} workouts logged. Consistency is key — keep it up!"

    return {
        "advice_id": "advice1",
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "content": advice,
        "image": None,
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
        FROM `christian-stokes-hu.ISE.Milestones` AS m
        JOIN `christian-stokes-hu.ISE.Exercise` AS e
          ON m.ExerciseID = e.ExerciseID
        WHERE m.UserID = '{user_id}'
        ORDER BY m.DateAchieved DESC
    """)

    milestones = []
    for r in rows:
        milestones.append({
            "milestone_id": r.get("MilestoneID"),
            "exercise_name": r.get("ExerciseName"),
            "pr_weight_value": r.get("PRWeightValue"),
            "pr_weight_unit": r.get("PRWeightUnit"),
            "date_achieved": str(r.get("DateAchieved", "")),
        })
    return milestones

# ============================================================
# get_user_routines_all
# ============================================================
def get_user_routines_all(user_id):
    """
    Returns all routines for a user.
    Input:  user_id (str)
    Output: list of routine dicts
    """
    if client is None:
        return []

    query = """
        SELECT
            RoutineID,
            UserID,
            Name
        FROM `christian-stokes-hu.ISE.Routines`
        WHERE TRIM(UserID) = TRIM(@user_id)
        ORDER BY Name ASC
    """

    job_config = bigquery.QueryJobConfig(
        query_parameters=[
            bigquery.ScalarQueryParameter("user_id", "STRING", user_id)
        ]
    )

    rows = _query(query, job_config)

    routines = []
    for r in rows:
        routines.append({
            "RoutineID": r.get("RoutineID"),
            "UserID": r.get("UserID"),
            "Name": r.get("Name", "Unnamed Routine"),
        })

    return routines


# ============================================================
# get_user_streak
# ============================================================
def get_user_streak(user_id):
    """
    Gets the user's current streak directly from the user_streaks table.
    Output: dict with 'streak_count' (int) and 'has_streak' (bool)
    """
    if client is None:
        return {"streak_count": 0, "has_streak": False}

    query = """
        SELECT
            current_streak_count,
            longest_streak_record,
            last_log_date,
            rest_days_used_in_window,
            status
        FROM `christian-stokes-hu.ISE.user_streaks`
        WHERE user_id = @user_id
        LIMIT 1
    """

    job_config = bigquery.QueryJobConfig(
        query_parameters=[
            bigquery.ScalarQueryParameter("user_id", "STRING", user_id)
        ]
    )

    rows = _query(query, job_config)

    # If user has no streak record yet
    if not rows:
        return {"streak_count": 0, "has_streak": False}

    row = rows[0]
    streak_count = row.get("current_streak_count", 0) or 0

    return {
        "streak_count": streak_count,
        "has_streak": streak_count > 0
    }


# ============================================================
# get_user_streak_config
# ============================================================
def get_user_streak_config(user_id):
    """
    Gets the user's streak rules (plan).
    Output: dict with workout goal, rest limit, and start day
    """
    if client is None:
        return None

    query = """
        SELECT
            weekly_workout_goal,
            weekly_rest_limit,
            plan_start_day
        FROM `christian-stokes-hu.ISE.user_streak_configs`
        WHERE user_id = @user_id
        LIMIT 1
    """

    job_config = bigquery.QueryJobConfig(
        query_parameters=[
            bigquery.ScalarQueryParameter("user_id", "STRING", user_id)
        ]
    )

    rows = _query(query, job_config)

    if not rows:
        return None

    row = rows[0]

    return {
        "weekly_goal": row.get("weekly_workout_goal"),
        "rest_limit": row.get("weekly_rest_limit"),
        "plan_start_day": row.get("plan_start_day")
    }


# ============================================================
# get_user_activity_ledger
# ============================================================
def get_user_activity_ledger(user_id, limit=20):
    """
    Gets recent activity history (workout or rest days).
    Output: list of events
    """
    if client is None:
        return []

    query = f"""
        SELECT
            entry_type,
            logged_at
        FROM `christian-stokes-hu.ISE.activity_ledger`
        WHERE user_id = @user_id
        ORDER BY logged_at DESC
        LIMIT {limit}
    """

    job_config = bigquery.QueryJobConfig(
        query_parameters=[
            bigquery.ScalarQueryParameter("user_id", "STRING", user_id)
        ]
    )

    return _query(query, job_config)


# ============================================================
# get_user_achievements
# ============================================================
def get_user_achievements(user_id):
    """
    Returns streak-based achievements (badges).
    Output: list of achievements with unlocked status
    """
    streak_data = get_user_streak(user_id)
    streak_count = streak_data.get("streak_count", 0)

    thresholds = [7, 14, 30, 90, 365]
    achievements = []

    for t in thresholds:
        achievements.append({
            "name": f"{t}-Day Streak",
            "threshold": t,
            "unlocked": streak_count >= t
        })

    return achievements


# ============================================================
# get_streak_badge_info
# ============================================================
def get_streak_badge_info(streak_count):
    """
    Returns a string name for the badge based on the streak count.
    """

    if streak_count >= 365:
        return "Legendary Athlete"
    if streak_count >= 90:
        return "Elite Performer"
    if streak_count >= 30:
        return "Iron Will"
    if streak_count >= 14:
        return "Habit Former"
    if streak_count >= 7:
        return "Consistent Starter"

    return "On the Rise"


# ============================================================
# get_goals
# ============================================================
def get_goals(user_id, include_exercises=True):
    """
    Returns all goals for a user.
    Input:  user_id (str), include_exercises (bool)
    Output: list of goal dicts, optionally including goal_exercises
    """
    rows = _query(f"""
        SELECT
            GoalID,
            UserID,
            GoalTitle,
            DurationType,
            StartDate,
            EndDate,
            Status,
            CreatedAt,
            UpdatedAt
        FROM `christian-stokes-hu.ISE.Goals`
        WHERE UserID = '{user_id}'
        ORDER BY CreatedAt DESC
    """)

    goals = []
    for r in rows:
        goal = {
            "GoalID":       r.get("GoalID"),
            "UserID":       r.get("UserID"),
            "GoalTitle":    r.get("GoalTitle"),
            "DurationType": r.get("DurationType"),
            "StartDate":    str(r.get("StartDate", "")),
            "EndDate":      str(r.get("EndDate", "")),
            "Status":       r.get("Status", "active"),
            "CreatedAt":    str(r.get("CreatedAt", "")),
            "UpdatedAt":    str(r.get("UpdatedAt", "")),
            "exercises":    [],
        }
        if include_exercises:
            goal["exercises"] = get_goal_exercises(goal["GoalID"])
        goals.append(goal)
    return goals


# ============================================================
# get_goal_exercises
# ============================================================
def get_goal_exercises(goal_id):
    """
    Returns all exercises attached to a goal, including progress.
    Input:  goal_id (str)
    Output: list of dicts with target + completed fields
    """
    rows = _query(f"""
        SELECT
            ge.GoalExerciseID,
            ge.GoalID,
            ge.ExerciseID,
            e.Name,
            e.MuscleGroup,
            ge.OrderIndex,
            ge.TargetSets,
            ge.TargetReps,
            ge.TargetWeightValue,
            ge.TargetWeightUnit,
            ge.TargetDurationMinutes,
            ge.TargetDistance,
            ge.TargetDistanceUnit,
            ge.WorkoutID,
            ge.ProgressDate,
            ge.CompletedSets,
            ge.CompletedReps,
            ge.CompletedWeightValue,
            ge.CompletedWeightUnit,
            ge.CompletedDurationMinutes,
            ge.CompletedDistance
        FROM `christian-stokes-hu.ISE.GoalExercises` AS ge
        JOIN `christian-stokes-hu.ISE.Exercise` AS e
          ON ge.ExerciseID = e.ExerciseID
        WHERE ge.GoalID = '{goal_id}'
        ORDER BY ge.OrderIndex ASC
    """)
    return [dict(r) for r in rows]


# ============================================================
# create_goal
# ============================================================
def create_goal(user_id, title, duration_type, start_date, end_date):
    """
    Creates a new goal in the database.
    Input:  user_id, title, duration_type, start_date, end_date
    Output: goal_id (str) if successful, None otherwise
    """
    if client is None:
        return None

    goal_id = str(uuid.uuid4())
    now     = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    rows = [{
        "GoalID":       goal_id,
        "UserID":       user_id,
        "GoalTitle":    title,
        "DurationType": duration_type,
        "StartDate":    str(start_date),
        "EndDate":      str(end_date),
        "Status":       "active",
        "CreatedAt":    now,
        "UpdatedAt":    now,
    }]

    try:
        errors = client.insert_rows_json("christian-stokes-hu.ISE.Goals", rows)
        return goal_id if errors == [] else None
    except Exception as e:
        print(f"Error creating goal: {e}")
        return None


# ============================================================
# add_goal_exercise
# ============================================================
def add_goal_exercise(goal_id, exercise_id, order_index=0,
                      target_sets=None, target_reps=None,
                      target_weight_value=None, target_weight_unit=None,
                      target_duration_minutes=None, target_distance=None,
                      target_distance_unit=None):
    """
    Adds an exercise to a goal with target metrics.
    Input:  goal_id, exercise_id, order_index, target fields (all nullable)
    Output: True if successful, False otherwise
    """
    if client is None:
        return False

    rows = [{
        "GoalExerciseID":       str(uuid.uuid4()),
        "GoalID":               goal_id,
        "ExerciseID":           exercise_id,
        "OrderIndex":           order_index,
        "TargetSets":           target_sets,
        "TargetReps":           target_reps,
        "TargetWeightValue":    target_weight_value,
        "TargetWeightUnit":     target_weight_unit,
        "TargetDurationMinutes": target_duration_minutes,
        "TargetDistance":       target_distance,
        "TargetDistanceUnit":   target_distance_unit,
        "WorkoutID":            None,
        "ProgressDate":         None,
        "CompletedSets":        None,
        "CompletedReps":        None,
        "CompletedWeightValue": None,
        "CompletedWeightUnit":  None,
        "CompletedDurationMinutes": None,
        "CompletedDistance":    None,
    }]

    try:
        errors = client.insert_rows_json("christian-stokes-hu.ISE.GoalExercises", rows)
        return errors == []
    except Exception as e:
        print(f"Error adding goal exercise: {e}")
        return False


# ============================================================
# update_goal_progress
# ============================================================
def update_goal_progress(goal_exercise_id, workout_id=None,
                         completed_sets=None, completed_reps=None,
                         completed_weight_value=None, completed_weight_unit=None,
                         completed_duration_minutes=None, completed_distance=None):
    """
    Updates progress for a specific goal exercise.
    Input:  goal_exercise_id, workout_id (optional), completed fields
    Output: True if successful, False otherwise
    """
    if client is None:
        return False

    today = datetime.now().strftime('%Y-%m-%d')

    updates = []
    if completed_sets           is not None: updates.append(f"CompletedSets = {completed_sets}")
    if completed_reps           is not None: updates.append(f"CompletedReps = {completed_reps}")
    if completed_weight_value   is not None: updates.append(f"CompletedWeightValue = {completed_weight_value}")
    if completed_weight_unit    is not None: updates.append(f"CompletedWeightUnit = '{completed_weight_unit}'")
    if completed_duration_minutes is not None: updates.append(f"CompletedDurationMinutes = {completed_duration_minutes}")
    if completed_distance       is not None: updates.append(f"CompletedDistance = {completed_distance}")
    if workout_id               is not None: updates.append(f"WorkoutID = '{workout_id}'")
    updates.append(f"ProgressDate = '{today}'")

    if not updates:
        return False

    sql = f"""
        UPDATE `christian-stokes-hu.ISE.GoalExercises`
        SET {', '.join(updates)}
        WHERE GoalExerciseID = '{goal_exercise_id}'
    """

    try:
        client.query(sql).result()
        return True
    except Exception as e:
        print(f"Error updating goal progress: {e}")
        return False


# ============================================================
# update_goal_status
# ============================================================
def update_goal_status(goal_id, status):
    """
    Updates a goal's status (active | completed | archived).
    Input:  goal_id (str), status (str)
    Output: True if successful, False otherwise
    """
    if client is None:
        return False

    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    sql = f"""
        UPDATE `christian-stokes-hu.ISE.Goals`
        SET Status = '{status}', UpdatedAt = '{now}'
        WHERE GoalID = '{goal_id}'
    """

    try:
        client.query(sql).result()
        return True
    except Exception as e:
        print(f"Error updating goal status: {e}")
        return False