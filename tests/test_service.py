import io
import json
import tempfile
import unittest
from pathlib import Path
from api.service import Service


class ServiceTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/"data.sqlite"
        self.admin = "a"*64
        self.app = Service(self.path, self.admin)
        self.policy = dict(cap=300, price=100, max_calls=4, review_after=2, fields=["ticket"])
        data = self.call(201, "/v1/tasks", self.policy, self.admin)
        self.task = "/v1/tasks/" + data["task"] + "/"
        self.agent = data["agent_token"]

    def call(self, expected, path, body=None, token=""):
        raw = json.dumps(body).encode()
        env = {"REQUEST_METHOD": "GET" if body is None else "POST",
               "PATH_INFO": path, "HTTP_AUTHORIZATION": "Bearer " + token,
               "CONTENT_TYPE": "application/json", "CONTENT_LENGTH": str(len(raw)),
               "wsgi.input": io.BytesIO(raw)}
        def check(status, headers):
            self.assertEqual(int(status.split()[0]), expected)
            self.assertEqual(dict(headers)["Cache-Control"], "no-store")
        return json.loads(self.app(env, check)[0])

    def test_public_preview(self):
        path = "/v1/preview"
        body = dict(policy=self.policy, responses=["{}", "null", '{"ticket":"ok"}'], approved_through=0)
        result = self.call(200, path, body)
        self.assertEqual((result["status"], result["spent"]), ("Awaiting approval", 200))
        result = self.call(200, path, dict(body, approved_through=3))
        self.assertEqual((result["status"], result["spent"]), ("Passed", 300))
        self.assertTrue(result["calls"][-1]["approved"])
        self.assertNotIn("ticket", json.dumps(result))
        for key, value, status in [("cap", 199, "Budget reached"), ("max_calls", 1, "Check limit reached")]:
            result = self.call(200, path, dict(body, policy=dict(self.policy, **{key:value})))
            self.assertEqual((result["status"], result["spent"]), (status, 100))
        self.assertEqual(self.call(200, self.task+"report", token=self.agent)["spent"], 0)
        for change in [dict(approved_through=True),dict(task=self.task),dict(responses=["{}"]*101),
                       dict(responses=["x"*33000]),dict(policy={}),dict(responses=[{}])]:
            self.call(400, path, dict(body, **change))

    def test_isolation(self):
        self.call(200, "/health")
        self.call(401, self.task+"report")
        self.call(403, "/v1/tasks", self.policy, self.agent)
        other = self.call(201, "/v1/tasks", self.policy, self.admin)
        self.call(403, self.task+"report", token=other["agent_token"])
        self.call(403, self.task+"approve", {}, self.agent)
        self.call(400, self.task+"check", dict(operation="a", candidate="{}", approved=True), self.agent)
        self.call(400, "/v1/tasks", dict(self.policy, cap=True), self.admin)
        self.call(400, self.task+"check", dict(operation="x", candidate=" " * 33000), self.agent)
        with self.assertRaises(RuntimeError):
            Service(self.path, "")

    def test_durable_approval(self):
        for i, candidate in enumerate(["not-json", '{"ticket":null}']):
            data = self.call(200, self.task+"check", dict(operation=str(i),candidate=candidate), self.agent)
            self.assertFalse(data["result"]["valid"])
        args = dict(operation="final",candidate='{"ticket":"PRIVATE-STRING"}')
        blocked = self.call(409,self.task+"check",args,self.agent)
        self.assertEqual(blocked["report"]["spent"], 200)
        self.assertIn("approval", blocked["error"])
        self.app = Service(self.path, self.admin)
        result = self.call(200,self.task+"approve",args,self.admin)
        self.assertTrue(result["result"]["valid"])
        self.assertEqual(result["report"]["available"], 0)
        self.assertEqual(result, self.call(200,self.task+"check",args,self.agent))
        self.call(409,self.task+"approve",dict(args,operation="extra"),self.admin)
        self.call(409,self.task+"check",dict(args,candidate="{}"),self.agent)
        self.assertNotIn(b"PRIVATE-STRING", self.path.read_bytes())
        self.assertNotIn(self.agent.encode(), self.path.read_bytes())

    def test_checkout_review_is_scoped(self):
        from trial_bench import REVIEW
        policy = dict(cap=300,price=100,max_calls=3,review_after=2,cases=REVIEW)
        task = self.call(201,"/v1/tasks",policy,self.admin)
        path = "/v1/tasks/"+task["task"]+"/"
        token = task["agent_token"]
        for mode in ("down","up"):
            body = dict(operation=mode,candidate=mode)
            res = self.call(200,path+"check",body,token)
            self.assertFalse(res["result"]["valid"])
            self.assertNotIn("cases",json.dumps(res))
            self.assertEqual(res,self.call(200,path+"check",body,token))
        body = dict(operation="nearest",candidate="nearest")
        self.call(400,path+"check",dict(body,operation="rename"),token)
        self.call(403,path+"approve",body,token)
        self.assertEqual(self.call(409,path+"check",body,token)["report"]["spent"],200)
        result = self.call(200,path+"approve",body,self.admin)
        self.assertEqual(result["report"]["spent"],300)
        self.assertTrue(result["result"]["valid"])
        self.assertEqual(result,self.call(200,path+"check",body,token))

    def test_case_validation(self):
        for cases in [[],[[101,50,49]],[[101,50,52]],[[1,True,1]],[[10,100,11]],[[10,101,5]],[[1,1,1]]*2,[[1,0,1,2]]]:
            self.call(400,"/v1/tasks",dict(cap=300,price=100,max_calls=3,
                      review_after=2,cases=cases),self.admin)

    def test_intervention_tradeoff(self):
        from trial_bench import REVIEW, run
        for cap in (99,100,199,200,299,300,301,1000):
            for rows in (REVIEW,[[101,50,49]],[[101,50,50]],[[101,50,51]]):
                auto = run(rows,cap,"automatic")
                self.assertEqual(auto,run(rows,cap,"approve"))
                self.assertLessEqual(auto[0],cap)
        self.assertEqual(run(REVIEW,300,"stop"), (200,"paused"))
        self.assertEqual(run(REVIEW,300,"automatic"), (300,"passed"))
        self.assertEqual(run([[101,50,49]],300,"automatic"), (300,"no match"))

    def test_pending_request_cannot_be_substituted(self):
        proposal = dict(operation="third",candidate='{"ticket":"example"}')
        self.call(409,self.task+"approve",proposal,self.admin)
        for i in ("a","b"):
            self.call(200,self.task+"check",dict(operation=i,candidate="{}"),self.agent)
        self.call(409,self.task+"approve",proposal,self.admin)
        info=self.call(409,self.task+"check",proposal,self.agent)["report"]
        self.assertEqual(info["reviews"][0]["status"],"pending")
        self.app=Service(self.path,self.admin)
        for change in (dict(operation="another"),dict(candidate="other")):
            self.call(409,self.task+"approve",dict(proposal,**change),self.admin)
        digest=info["reviews"][0]["digest"]
        self.call(403,self.task+"reject",dict(operation="third",digest=digest),self.agent)
        self.call(409,self.task+"reject",dict(operation="third",digest="x"),self.admin)
        report=self.call(200,self.task+"reject",dict(operation="third",digest=digest),self.admin)
        self.assertEqual(report["reviews"][0]["status"],"rejected")
        self.call(409,self.task+"approve",proposal,self.admin)
        self.assertEqual(self.call(409,self.task+"check",proposal,self.agent)["report"]["spent"],200)

    def test_operator_console_confirms_request(self):
        from unittest.mock import patch
        from api.reviewer import decide
        proposal=dict(operation="next",candidate='{"ticket":"ok"}')
        for n in ("one","two"):
            self.call(200,self.task+"check",dict(operation=n,candidate="{}"),self.agent)
        self.call(409,self.task+"check",proposal,self.agent)
        def local(url,token,path,body=None):
            return 200,self.call(200,path,body,token)
        candidate=self.path.parent/"input.txt"
        candidate.write_text("changed")
        task=self.task.strip("/").split("/")[-1]
        with patch("api.reviewer.request",local),patch("builtins.print"),patch("builtins.input",return_value="approve"):
            with self.assertRaises(ValueError):
                decide("loopback",self.admin,task,candidate)
            candidate.write_text(proposal["candidate"])
            self.assertTrue(decide("loopback",self.admin,task,candidate))
        self.assertEqual(self.call(200,self.task+"report",token=self.agent)["spent"],300)

    def test_feedback_has_bounded_counts_and_private_results(self):
        path = "/v1/feedback"
        admin = "/v1/operator/feedback"
        votes = dict(role="agency", overrun="no", intent="current")
        self.call(401, admin)
        self.call(403, admin, token=self.agent)
        for change in [dict(rows=[]), dict(role="private"), dict(intent=None), dict(overrun=["yes"])]:
            self.call(400, path, dict(votes, **change))
        for _ in range(2):
            self.assertEqual(self.call(201, path, votes), {"recorded": True})
        self.app = Service(self.path, self.admin)
        self.assertEqual(self.call(200, admin, token=self.admin), {"counts": [dict(votes, responses=2)]})
