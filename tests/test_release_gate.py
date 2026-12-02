import unittest
from tools.release_gate import assess_run,MATRIX,PACKAGE_JOBS
class ReleaseGateTests(unittest.TestCase):
    def setUp(self):
        self.repo="example/project";self.rev="a"*40;self.branch="candidate"
        self.run={"head_sha":self.rev,"head_branch":self.branch,"path":".github/workflows/ci.yml",
                  "event":"push","head_repository":{"full_name":self.repo},"repository":{"full_name":self.repo},
                  "status":"completed","conclusion":"success"}
        self.jobs=[{"name":name,"status":"completed","conclusion":"success"} for name in sorted(MATRIX)]
    def assess(self):
        return assess_run(self.run,self.jobs,self.repo,self.rev,self.branch,".github/workflows/ci.yml",MATRIX)
    def test_full_matrix(self):
        self.assertEqual(self.assess()["passed"],12)
        self.assertEqual(self.assess()["status"],"PASS")
    def test_cancelled(self):
        self.jobs[0]["conclusion"]="cancelled"
        self.assertEqual(self.assess()["status"],"BLOCKED")
    def test_queued(self):
        self.jobs[0]["status"]="queued"
        self.run["status"]="queued"
        self.assertEqual(self.assess()["status"],"BLOCKED")
    def test_missing_job(self):
        self.jobs.pop()
        with self.assertRaises(ValueError):self.assess()
    def test_duplicate_job(self):
        self.jobs[-1]=self.jobs[0]
        with self.assertRaises(ValueError):self.assess()
    def test_wrong_commit(self):
        self.run["head_sha"]="b"*40
        with self.assertRaises(ValueError):self.assess()
    def test_wrong_workflow(self):
        self.run["path"]=".github/workflows/package-ci.yml"
        with self.assertRaises(ValueError):self.assess()
    def test_fork(self):
        self.run["head_repository"]={"full_name":"other/project"}
        with self.assertRaises(ValueError):self.assess()
    def test_wrong_branch(self):
        self.run["head_branch"]="other"
        with self.assertRaises(ValueError):self.assess()
    def test_pull_request(self):
        self.run["event"]="pull_request"
        with self.assertRaises(ValueError):self.assess()
    def test_package_jobs(self):
        self.run["path"]=".github/workflows/package-ci.yml"
        jobs=[{"name":n,"status":"completed","conclusion":"success"} for n in PACKAGE_JOBS]
        self.assertEqual(assess_run(self.run,jobs,self.repo,self.rev,self.branch,self.run["path"],PACKAGE_JOBS)["status"],"PASS")
