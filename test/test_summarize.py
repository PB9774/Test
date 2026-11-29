import io
import json
import os
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from src.summarize import SummarizationError, summarize_findings


class SummarizerTests(unittest.TestCase):
    evidence = [{"id": 3, "title": "Heat pump", "excerpt": "Heat pumps transfer heat."}]
    finding = {"text": "Heat pumps transfer heat.", "sourceIds": [3]}

    def setUp(self):
        config = patch.dict(os.environ, {"LM_STUDIO_MODEL": "test-model"}, clear=True)
        config.start()
        self.addCleanup(config.stop)
        transport = patch("src.summarize.urlopen")
        self.send = transport.start()
        self.addCleanup(transport.stop)

    def reply(self, content, finish="stop"):
        choice = {"finish_reason": finish, "message": {"content": content}}
        self.send.return_value = io.BytesIO(json.dumps({"choices": [choice]}).encode())

    def check_error(self, expected):
        with self.assertRaises(SummarizationError) as caught:
            summarize_findings("Heat pumps", self.evidence)
        self.assertEqual(caught.exception.code, expected)

    def test_request_and_citations(self):
        self.reply(json.dumps({"findings": [self.finding]}))
        self.assertEqual(summarize_findings("Heat pumps", self.evidence), [self.finding])
        request = self.send.call_args.args[0]
        self.assertEqual(request.full_url, "http://127.0.0.1:1234/v1/chat/completions")
        self.assertFalse(request.has_header("Authorization"))
        self.assertEqual(self.send.call_args.kwargs["timeout"], 60)
        payload = json.loads(request.data)
        self.assertEqual(payload["model"], "test-model")
        self.assertEqual(payload["response_format"]["type"], "json_schema")
        self.assertEqual(json.loads(payload["messages"][1]["content"])["evidence"], self.evidence)

    def test_custom_server_and_empty_findings(self):
        os.environ.update(LM_STUDIO_API_TOKEN="test", LM_STUDIO_BASE_URL="http://localhost:4321/v1/")
        self.reply('{"findings":[]}')
        self.assertEqual(summarize_findings("Heat pumps", self.evidence), [])
        request = self.send.call_args.args[0]
        self.assertEqual(request.full_url, "http://localhost:4321/v1/chat/completions")
        self.assertEqual(request.get_header("Authorization"), "Bearer test")

    def test_empty_evidence_and_missing_model(self):
        del os.environ["LM_STUDIO_MODEL"]
        self.assertEqual(summarize_findings("Heat pumps", []), [])
        self.check_error("internal_error")
        self.send.assert_not_called()

    def test_invalid_findings(self):
        blank_finding = {"text": " ", "sourceIds": [3]}
        cases = [
            "invalid",
            "{}",
            json.dumps({"findings": [self.finding] * 5}),
            json.dumps({"findings": [blank_finding]}),
        ]
        for content in cases:
            with self.subTest(content=content):
                self.reply(content)
                self.check_error("upstream_error")

    def test_invalid_citations(self):
        for citations in [[1], [3, 3], [], ["3"], [True]]:
            with self.subTest(citations=citations):
                finding = {"text": "Heat pumps transfer heat.", "sourceIds": citations}
                self.reply(json.dumps({"findings": [finding]}))
                self.check_error("upstream_error")

    def test_incomplete_response(self):
        self.reply('{"findings":[]}', finish="length")
        self.check_error("upstream_error")

    def test_provider_errors(self):
        for error, expected in [
            (TimeoutError(), "upstream_timeout"),
            (URLError(TimeoutError()), "upstream_timeout"),
            (HTTPError("local", 504, "timeout", {}, None), "upstream_timeout"),
            (HTTPError("local", 403, "forbidden", {}, None), "upstream_error"),
            (ConnectionRefusedError(), "upstream_error"),
        ]:
            with self.subTest(error=error):
                self.send.side_effect = error
                self.check_error(expected)
