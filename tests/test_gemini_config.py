import os
import unittest
from unittest.mock import patch

from gemini_config import model_name


class GeminiConfigTests(unittest.TestCase):
    def test_uses_current_model_by_default(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(model_name(), 'gemini-3.8-flash')

    def test_replaces_retired_model_override(self):
        with patch.dict(os.environ, {'GEMINI_MODEL': 'gemini-2.5-flash'}):
            self.assertEqual(model_name(), 'gemini-3.8-flash')

    def test_preserves_other_model_overrides(self):
        with patch.dict(os.environ, {'GEMINI_MODEL': 'custom-model'}):
            self.assertEqual(model_name(), 'custom-model')


if __name__ == '__main__':
    unittest.main()
