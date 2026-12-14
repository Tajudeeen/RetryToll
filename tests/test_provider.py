import threading
import unittest
from unittest.mock import patch

from provider import Client, server
from verifier import report


class ProviderTests(unittest.TestCase):
    def setUp(self):
        self.key = b"a"*32
        httpd = server(0,self.key,":memory:")
        thread = threading.Thread(target=httpd.serve_forever, args=(.01,), daemon=True)
        thread.start()
        self.addCleanup(httpd.store.close)
        self.addCleanup(httpd.server_close)
        self.addCleanup(thread.join)
        self.addCleanup(httpd.shutdown)
        self.endpoint = "http://127.0.0.1:" + str(httpd.server_port)
        self.client = Client(self.endpoint, self.key)
        self.enterContext(patch("provider.rpc", return_value={"pubkey":"test"}))
        self.enterContext(patch("provider.Handler.log_message"))

    def test_auth(self):
        with self.assertRaises(ValueError):
            Client(self.endpoint, b"b"*32).quote("1")
        with self.assertRaises(ValueError):
            Client("http://example.org", self.key)

    @patch("verifier.rpc", return_value=dict(status="Received",invoice=dict(amount="0x3e8")))
    def test_one_delivery(self, rpc):
        q = self.client.quote("n")
        h = "0x" + "a"*64
        with self.assertRaises(ValueError):
            self.client.verify(q,h,"p")
        with self.assertRaises(ValueError):
            self.client.verify(dict(q,amount=1),h,"n")
        self.assertEqual(self.client.verify(q,h,"n"), report("n"))
        with self.assertRaises(ValueError):
            self.client.verify(q,h,"n")
        with self.assertRaises(ValueError):
            self.client.verify(self.client.quote("p"),h,"p")
        self.assertEqual(rpc.call_count,1)

    @patch("coordinator.rpc")
    @patch("provider.Client.post", side_effect=TimeoutError)
    def test_offline_before_invoice(self, post, dispatch):
        from coordinator import Coordinator
        import os
        with patch.dict(os.environ, RETRYTOLL_VERIFIER=self.endpoint,
                        RETRYTOLL_SECRET=self.key.hex()):
            job = Coordinator(":memory:", 1000)
            with self.assertRaises(TimeoutError):
                job.verification("check-1","n")
            dispatch.assert_not_called()
            self.assertTrue(job.reserve("different", 1000))
            job.db.close()

    @patch("provider.Client.post")
    def test_unacceptable_quote(self, post):
        from provider import digest, SUITE
        import time
        q = dict(suite=SUITE, currency="Fibd", digest=digest("n"), amount=1000,
                 expires=int(time.time())+60, node="test")
        for change in [dict(amount=1001), dict(node="unknown"), dict(expires=0)]:
            post.return_value = q | change
            with self.assertRaises(ValueError):
                self.client.quote("n")
