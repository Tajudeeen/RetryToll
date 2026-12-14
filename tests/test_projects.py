import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
import uuid

from api.project_call import execute


class ProjectCallTests(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/"calls.sqlite"
        self.a = dict(format="retrytoll-call-1", model="demo/test", estimate=50,
                      **{k:str(uuid.uuid4()) for k in ("project", "task", "operation")})
        self.body = dict(messages=[dict(role="user", content="private prompt")], max_tokens=50)

    def test_receipt_preserves_actual_cost_and_omits_text(self):
        def reply(payload):
            self.assertEqual(json.loads(payload)["model"], self.a["model"])
            return b'{"id":"test","usage":{"cost":0.0001051},"choices":[{"text":"private output"}]}'
        _, receipt = execute(self.a, self.body, self.path, reply)
        self.assertEqual(receipt["cost"],106)
        self.assertNotIn(b"private", self.path.read_bytes())
        with self.assertRaises(RuntimeError):
            execute(self.a, self.body, self.path, self.fail)

    def test_missing_cost_locks_operation(self):
        with self.assertRaises(KeyError):
            execute(self.a, self.body, self.path, lambda _: b'{"usage":{}}')
        with self.assertRaises(RuntimeError):
            execute(self.a, self.body, self.path, self.fail)

    def test_no_model_or_token_override(self):
        for change in (dict(model="other/test"),dict(max_tokens=True),dict(stream=True)):
            with self.assertRaises(ValueError):
                execute(self.a,dict(self.body,**change),self.path,self.fail)
