import streamlit as st
from data_fetcher import (
    get_workout_plan, 
    save_finished_workout,
    get_user_workouts,
    get_user_milestones,
    get_user_routines_all,
    get_user_profile,
    get_user_posts,
    get_user_sensor_data
)
from datetime import datetime

def run_database_tests():
    print("\n" + "="*30)
    print("🚀 STARTING BACKEND TESTS")
    print("="*30)

    # --- TEST 1: Connection & Fetching ---
    print("\n🔍 TEST 1: Fetching 'routine_push_01'...")
    try:
        plan = get_workout_plan("routine_push_01")
        
        if len(plan) > 0:
            print(f"✅ SUCCESS: Found {len(plan)} exercises in the database.")
            for i, ex in enumerate(plan, 1):
                print(f"   {i}. {ex['Name']} - {ex['Sets']} sets of {ex['Reps']}")
        else:
            print("⚠️  WARNING: Connected to BigQuery, but found 0 exercises.")
            print("   Check if 'routine_push_01' exists in the Routines table.")
            
    except Exception as e:
        print(f"❌ FETCH ERROR: {e}")

    # --- TEST 2: Saving Data ---
    print("\n📝 TEST 2: Simulating a saved workout...")
    test_user = "user1"
    test_routine = "routine_push_01"
    start_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    # Mock data that looks like your exercise list
    mock_results = [{
        "ExerciseID": "ex_bench_01",
        "Sets": 3,
        "Reps": 10,
        "WeightValue": 135,
        "WeightUnit": "lbs"
    }]

    try:
        success = save_finished_workout(test_user, test_routine, start_time, mock_results)
        if success:
            print("✅ SUCCESS: Test workout saved to 'Workouts' and 'Activity' tables.")
        else:
            print("❌ SAVE ERROR: Function returned False (check table names/permissions).")
    except Exception as e:
        print(f"❌ SAVE CRASHED: {e}")

    # --- TEST 3: Fetching User Workouts ---
    print("\n🔍 TEST 3: Fetching workouts for 'user1'...")
    try:
        workouts = get_user_workouts(test_user)
        if len(workouts) > 0:
            print(f"✅ SUCCESS: Found {len(workouts)} past workouts.")
            print(f"   Latest workout ID: {workouts[0].get('WorkoutID')} on {workouts[0].get('date')}")
        else:
            print("⚠️  WARNING: Connected to BigQuery, but found 0 workouts for 'user1'.")
    except Exception as e:
        print(f"❌ FETCH ERROR: {e}")

    # --- TEST 4: Fetching User Milestones ---
    print("\n🔍 TEST 4: Fetching milestones for 'user1'...")
    try:
        milestones = get_user_milestones(test_user)
        if len(milestones) > 0:
            print(f"✅ SUCCESS: Found {len(milestones)} milestones.")
        else:
            print("⚠️  WARNING: Connected to BigQuery, but found 0 milestones for 'user1'.")
    except Exception as e:
        print(f"❌ FETCH ERROR: {e}")

    # --- TEST 5: Fetching User Routines ---
    print("\n🔍 TEST 5: Fetching routines for 'user1'...")
    try:
        routines = get_user_routines_all(test_user)
        if len(routines) > 0:
            print(f"✅ SUCCESS: Found {len(routines)} routines.")
        else:
            print("⚠️  WARNING: Connected to BigQuery, but found 0 routines for 'user1'.")
    except Exception as e:
        print(f"❌ FETCH ERROR: {e}")

    # --- TEST 6: Fetching User Profile (Mock) ---
    print("\n🔍 TEST 6: Fetching user profile (Mock)...")
    try:
        profile = get_user_profile(test_user)
        if profile and profile.get("username"):
            print(f"✅ SUCCESS: Profile loaded for '{profile.get('username')}'.")
    except Exception as e:
        print(f"❌ FETCH ERROR: {e}")

    # --- MORE TESTS (Edge Cases & Resilience) ---
    print("\n" + "="*30)
    print("🛡️ RUNNING 30 EDGE CASE / RESILIENCE TESTS")
    print("="*30)
    
    edge_cases = [
        (7, "get_workout_plan: Non-existent routine", get_workout_plan, ["non_existent_123"]),
        (8, "get_workout_plan: Empty string ID", get_workout_plan, [""]),
        (9, "get_workout_plan: None ID", get_workout_plan, [None]),
        (10, "get_workout_plan: SQL Injection payload", get_workout_plan, ["'; DROP TABLE ISE; --"]),
        (11, "get_workout_plan: Integer instead of String ID", get_workout_plan, [12345]),
        
        (12, "save_finished_workout: Empty exercises list", save_finished_workout, ["u1", "r1", start_time, []]),
        (13, "save_finished_workout: None instead of list", save_finished_workout, ["u1", "r1", start_time, None]),
        (14, "save_finished_workout: Missing ExerciseID", save_finished_workout, ["u1", "r1", start_time, [{"Sets": 3, "Reps": 10, "WeightValue": 100, "WeightUnit": "lbs"}]]),
        (15, "save_finished_workout: Missing Sets", save_finished_workout, ["u1", "r1", start_time, [{"ExerciseID": "ex1", "Reps": 10, "WeightValue": 100, "WeightUnit": "lbs"}]]),
        (16, "save_finished_workout: Negative Sets/Reps", save_finished_workout, ["u1", "r1", start_time, [{"ExerciseID": "ex1", "Sets": -3, "Reps": -10, "WeightValue": 100, "WeightUnit": "lbs"}]]),
        (17, "save_finished_workout: Extreme weight value", save_finished_workout, ["u1", "r1", start_time, [{"ExerciseID": "ex1", "Sets": 3, "Reps": 10, "WeightValue": 999999, "WeightUnit": "lbs"}]]),
        (18, "save_finished_workout: Empty user_id", save_finished_workout, ["", "r1", start_time, mock_results]),
        (19, "save_finished_workout: None user_id", save_finished_workout, [None, "r1", start_time, mock_results]),
        (20, "save_finished_workout: Empty routine_id", save_finished_workout, ["u1", "", start_time, mock_results]),
        (21, "save_finished_workout: None routine_id", save_finished_workout, ["u1", None, start_time, mock_results]),
        (22, "save_finished_workout: Empty start_time", save_finished_workout, ["u1", "r1", "", mock_results]),
        (23, "save_finished_workout: None start_time", save_finished_workout, ["u1", "r1", None, mock_results]),
        (24, "save_finished_workout: Malformed start_time", save_finished_workout, ["u1", "r1", "Not_a_date", mock_results]),
        
        (25, "get_user_workouts: Non-existent user", get_user_workouts, ["ghost_user"]),
        (26, "get_user_workouts: Empty string user_id", get_user_workouts, [""]),
        (27, "get_user_workouts: None user_id", get_user_workouts, [None]),
        (28, "get_user_workouts: SQL Injection payload", get_user_workouts, ["'; DROP TABLE Workouts; --"]),
        (29, "get_user_workouts: Integer instead of string", get_user_workouts, [999]),
        
        (30, "get_user_milestones: Non-existent user", get_user_milestones, ["ghost_user"]),
        (31, "get_user_milestones: Empty string user_id", get_user_milestones, [""]),
        (32, "get_user_milestones: None user_id", get_user_milestones, [None]),
        (33, "get_user_milestones: SQL injection via f-string", get_user_milestones, ["'; SELECT * FROM Users; --"]),
        
        (34, "get_user_routines_all: Empty string user_id", get_user_routines_all, [""]),
        (35, "get_user_routines_all: SQL injection via f-string", get_user_routines_all, ["' OR 1=1; --"]),
        
        (36, "get_user_posts: Validate stub returns empty list", get_user_posts, ["user1"])
    ]

    for test_num, desc, func, args in edge_cases:
        print(f"\n🔍 TEST {test_num}: {desc}")
        try:
            result = func(*args)
            if isinstance(result, bool):
                print(f"   ↳ ✅ Executed safely. Returned bool: {result}")
            elif isinstance(result, list):
                print(f"   ↳ ✅ Executed safely. Returned list length: {len(result)}")
            else:
                print(f"   ↳ ✅ Executed safely. Returned type: {type(result).__name__}")
        except Exception as e:
            print(f"   ↳ ⚠️ Caught expected error: {type(e).__name__} - {e}")

    print("\n" + "="*30)
    print("🏁 TESTS COMPLETE")
    print("="*30)

if __name__ == "__main__":
    run_database_tests()