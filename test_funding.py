import json
import unittest
from pathlib import Path
from unittest.mock import patch
from audit import audit
from coordinator import Blocked, Coordinator
from funding import read_channel


class Funding(unittest.TestCase):
    def test_capture(self):
        d = json.loads(Path("evidence/settlement.json").read_text())
        audit(d)
        d["after"][0]["receiver"] += 1
        with self.assertRaises(ValueError):
            audit(d)

    @patch("funding.ckb")
    @patch("funding.rpc")
    def test_spent_cell_blocks_invoice(self, rpc, ckb):
        channel = dict(state=dict(state_name="ChannelReady"), enabled=True,
                       funding_udt_type_script=None, pending_tlcs=[],
                       offered_tlc_balance="0x0", received_tlc_balance="0x0",
                       local_balance="0x400", remote_balance="0x400",
                       channel_id="c", channel_outpoint="0x"+"ab"*32+"01000000")
        rpc.side_effect = [dict(chain_hash="g", pubkey=str(i)) for i in (1, 2)] + [
            dict(channels=[channel])] * 2
        ckb.side_effect = ["g", dict(tx_status=dict(status="committed")),
                           dict(status="dead")]
        job = Coordinator(":memory:", 1000)
        with patch("coordinator.rpc") as send, self.assertRaises(Blocked):
            job.purchase_once("job", 2, self.fail)
        send.assert_not_called()
        self.assertEqual(ckb.call_args.args[1]["index"], "0x1")
        self.assertTrue(job.reserve("other", 1000))

    @patch("funding.ckb", return_value="other")
    @patch("funding.rpc", return_value=dict(chain_hash="g"))
    def test_wrong_network(self, *_):
        with self.assertRaises(Blocked):
            read_channel(2, 1000)
