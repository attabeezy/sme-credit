"""Dashboard smoke checks use the project dependencies installed by uv sync."""

import importlib.util
import unittest
from pathlib import Path


@unittest.skipUnless(importlib.util.find_spec("streamlit"), "Run uv sync --locked for UI checks")
class DashboardTests(unittest.TestCase):
    def test_demo_renders_and_business_switch_clears_notes(self):
        from streamlit.testing.v1 import AppTest

        root = Path(__file__).resolve().parents[1]
        app = AppTest.from_file(str(root / "streamlit_app.py"), default_timeout=30).run()
        self.assertEqual(len(app.exception), 0)
        self.assertEqual(len(app.metric), 4)
        app.text_area(key="review_notes").set_value("Business-specific note").run()
        self.assertEqual(app.text_area(key="review_notes").value, "Business-specific note")
        app.selectbox[0].select("DEMO_REPAIR_SERVICE").run()
        self.assertEqual(len(app.exception), 0)
        self.assertEqual(app.text_area(key="review_notes").value, "")

    def test_upload_mode_without_file(self):
        from streamlit.testing.v1 import AppTest

        root = Path(__file__).resolve().parents[1]
        app = AppTest.from_file(str(root / "streamlit_app.py"), default_timeout=30).run()
        app.radio[0].set_value("Upload transaction CSV").run()
        self.assertEqual(len(app.exception), 0)
        self.assertEqual(len(app.metric), 0)


if __name__ == "__main__":
    unittest.main()
