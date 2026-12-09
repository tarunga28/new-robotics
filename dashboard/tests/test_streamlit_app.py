from pathlib import Path

from streamlit.testing.v1 import AppTest


def test_streamlit_dashboard_renders_without_backend() -> None:
    app_path = Path(__file__).resolve().parents[1] / "streamlit_app.py"
    result = AppTest.from_file(str(app_path)).run(timeout=30)

    assert not result.exception
    assert [tab.label for tab in result.tabs] == [
        "System overview",
        "Robot and diagnostics",
        "Pick-and-place simulation",
        "Task history",
    ]
    assert len(result.error) == 4
