# navigation_module_test.py
import pytest
import navigation_module as nav

def test_get_nav_options_returns_list():
    opts = nav.get_nav_options()
    assert isinstance(opts, list)
    assert "Home" in opts
    assert "Log Workout" in opts
    assert "Routines" in opts
    assert "Recommendations" in opts
    assert "Milestones" in opts
    # ensure ordering stable
    assert opts[0] == "Home"

def test_validate_mapping_accepts_correct_keys():
    good_map = {"Home": lambda: None, "Log Workout": lambda: None}
    # should not raise
    nav.validate_mapping(good_map)

def test_validate_mapping_rejects_invalid_type():
    with pytest.raises(TypeError):
        nav.validate_mapping(["not", "a", "dict"])

def test_validate_mapping_rejects_unknown_keys():
    bad_map = {"Home": lambda: None, "UnknownTab": lambda: None}
    with pytest.raises(ValueError) as excinfo:
        nav.validate_mapping(bad_map)
    assert "Unknown navigation keys" in str(excinfo.value)