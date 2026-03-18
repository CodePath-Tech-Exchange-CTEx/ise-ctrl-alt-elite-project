# navigation_module.py
"""
Navigation helper for the SDS Streamlit app.

Public functions:
- get_nav_options() -> list[str]
- validate_mapping(mapping: dict) -> None  # raises on invalid mapping keys/types
- render_navigation(mapping: dict, default: str = None) -> None
    Renders top tabs and calls mapping[tab_label]() for each tab.
"""

from typing import Dict, Callable, List
import streamlit as st

# canonical list of navigation tabs used by the app
_NAV_OPTIONS: List[str] = ["Home", "Posts", "Log Workout", "Routines", "Workouts", "Days Active", "Advice", "Profile"]


def get_nav_options() -> List[str]:
    """Return the list of navigation option labels (stable ordering)."""
    return list(_NAV_OPTIONS)


def validate_mapping(mapping: Dict[str, Callable]) -> None:
    """
    Validate that mapping is a dict whose keys are a subset of nav options.

    Raises:
        TypeError: if mapping is not a dict
        ValueError: if mapping contains keys not in nav options
    """
    if not isinstance(mapping, dict):
        raise TypeError("mapping must be a dict of {label: callable}")

    unknown_keys = [k for k in mapping.keys() if k not in _NAV_OPTIONS]
    if unknown_keys:
        raise ValueError(f"Unknown navigation keys: {unknown_keys}. "
                         f"Valid options: {_NAV_OPTIONS}")


def render_navigation(mapping: Dict[str, Callable], default: str = None) -> None:
    """
    Render top tabs and invoke mapping[tab_label]() inside each tab.

    mapping: dict where keys are some/all of the labels returned by get_nav_options()
             and values are callables (functions that render page content).
    default: unused in this simple implementation but kept for API compatibility.

    NOTE: This function performs Streamlit UI actions and must be called from the
    main Streamlit app runtime.
    """
    # Validate early — this raises for bad mappings (pure check)
    validate_mapping(mapping)

    labels = get_nav_options()
    # create tabs at the top of the page
    tabs = st.tabs(labels)

    # iterate label/tab pairs and run the corresponding renderer if provided
    for label, tab in zip(labels, tabs):
        with tab:
            renderer = mapping.get(label)
            if renderer:
                try:
                    renderer()
                except Exception as e:
                    st.error(f"Error rendering '{label}': {e}")
            else:
                # Default placeholder if user didn't provide a renderer for this label
                st.write(f"No content available for **{label}** yet.")