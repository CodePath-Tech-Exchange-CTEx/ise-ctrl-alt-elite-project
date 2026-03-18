import streamlit as st
from google.cloud import bigquery
from google.oauth2 import service_account

# Create the credentials object from Streamlit secrets
info = st.secrets["connections"]["gcp"]
creds = service_account.Credentials.from_service_account_info(info)

# Initialize the BigQuery Client
client = bigquery.Client(credentials=creds, project=info["christian-stokes-hu"])

def get_workout_plan(routine_id):
    """
    Fetches the full list of exercises for a specific routine.
    Efficiency: One trip to the database to get the entire plan.
    """
    query = f"""
        SELECT exercise_name, sets, reps, weight, rest_seconds
        FROM `christian-stokes-hu.ISE.Routines`
        WHERE routine_id = 'RoutineID'
        ORDER BY exercise_order ASC
    """
    return client.query(query).to_dataframe().to_dict('records')

def save_finished_workout(user_id, routine_id, logs_list):
    """
    Saves the completed workout history.
    logs_list: A list of dicts like [{'ex': 'Curl', 'reps': 12}, {...}]
    Efficiency: Uses insert_rows_json to batch-upload every set in one request.
    """
    table_id = f"christian-stokes-hi.ISE.Workouts"
    
    # Add metadata to each entry (like timestamp and user_id)
    import datetime
    timestamp = datetime.datetime.now().isoformat()
    
    for entry in logs_list:
        entry['UserID'] = user_id
        entry['RoutineID'] = routine_id
        entry['EndTimestamp'] = timestamp

    errors = client.insert_rows_json(table_id, logs_list)
    return errors == []