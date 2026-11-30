import pytest
from pathlib import Path
from streamlit.testing.v1 import AppTest

APP_PATH = Path(__file__).parent.parent.parent / "src" / "temporalguard" / "dashboard" / "app.py"

def test_dashboard_smoke():
    at = AppTest.from_file(str(APP_PATH), default_timeout=15)
    at.run()
    assert not at.exception
    assert "TemporalGuard" in at.sidebar.title[0].value

def test_dashboard_modules_render():
    at = AppTest.from_file(str(APP_PATH), default_timeout=15)
    at.run()
    # Test switching to Scenario Explorer
    at.sidebar.radio[0].set_value("2. Scenario Explorer")
    at.run()
    assert not at.exception

    # Test switching to Kubernetes Laboratory Explorer
    at.sidebar.radio[0].set_value("8. Kubernetes Laboratory Explorer")
    at.run()
    assert not at.exception
