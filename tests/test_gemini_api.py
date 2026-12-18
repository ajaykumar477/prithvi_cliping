import io
import unittest
import urllib.error
from unittest.mock import patch

from gemini_api import request_json


class GeminiApiTests(unittest.TestCase):
    def test_retries_temporary_service_error(self):
        unavailable = urllib.error.HTTPError(
            'https://example.test', 503, 'Unavailable', {}, io.BytesIO(b''))
        response = io.BytesIO(b'{"ok": true}')
        with patch('gemini_api.urllib.request.urlopen',
                   side_effect=[unavailable, response]) as open_request, \
             patch('gemini_api.time.sleep') as sleep:
            self.assertEqual(request_json(object(), timeout=1), {'ok': True})
        self.assertEqual(open_request.call_count, 2)
        sleep.assert_called_once_with(2)

    def test_does_not_retry_permanent_http_error(self):
        missing = urllib.error.HTTPError(
            'https://example.test', 404, 'Not Found', {}, io.BytesIO(b''))
        with patch('gemini_api.urllib.request.urlopen', side_effect=missing) as open_request:
            with self.assertRaises(urllib.error.HTTPError):
                request_json(object(), timeout=1)
        open_request.assert_called_once()

    def test_stops_after_three_transient_failures(self):
        errors = [
            urllib.error.HTTPError(
                'https://example.test', 503, 'Unavailable', {}, io.BytesIO(b''))
            for _ in range(3)
        ]
        with patch('gemini_api.urllib.request.urlopen', side_effect=errors) as open_request, \
             patch('gemini_api.time.sleep'):
            with self.assertRaises(urllib.error.HTTPError):
                request_json(object(), timeout=1)
        self.assertEqual(open_request.call_count, 3)

    def test_retries_non_json_response(self):
        responses = [io.BytesIO(b'Internal Server Error'), io.BytesIO(b'{"ok": true}')]
        with patch('gemini_api.urllib.request.urlopen',
                   side_effect=responses) as open_request, \
             patch('gemini_api.time.sleep') as sleep:
            self.assertEqual(request_json(object(), timeout=1), {'ok': True})
        self.assertEqual(open_request.call_count, 2)
        sleep.assert_called_once_with(2)

    def test_stops_after_three_non_json_responses(self):
        responses = [io.BytesIO(b'Internal Server Error') for _ in range(3)]
        with patch('gemini_api.urllib.request.urlopen',
                   side_effect=responses) as open_request, \
             patch('gemini_api.time.sleep'):
            with self.assertRaises(ValueError):
                request_json(object(), timeout=1)
        self.assertEqual(open_request.call_count, 3)


if __name__ == '__main__':
    unittest.main()
