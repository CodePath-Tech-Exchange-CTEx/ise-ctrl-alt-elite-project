import unittest
from data_fetcher import get_user_routines
from data_fetcher import get_workout_plan, save_finished_workout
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

    print("\n" + "="*30)
    print("🏁 TESTS COMPLETE")
    print("="*30)


class TestUserRoutines(unittest.TestCase):
    def test_returns_dict(self):
        result = get_user_routines("user1")
        self.assertIsInstance(result, dict)

    def test_values_are_lists(self):
        result = get_user_routines("user1")
        for exercises in result.values():
            self.assertIsInstance(exercises, list)

    def test_exercise_structure(self):
        result = get_user_routines("user1")
        for exercises in result.values():
            for ex in exercises:
                self.assertIn("name", ex)
                self.assertIn("sets", ex)
                self.assertIn("reps", ex)
                self.assertIn("weight", ex)
                self.assertIn("rest_seconds", ex)


if __name__ == "__main__":
    unittest.main()