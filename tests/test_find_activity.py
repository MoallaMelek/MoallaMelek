import datetime as dt
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from scripts.find_activity import git, matches, repositories


class ActivityTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.repo = Path(folder.name) / "sample project"
        self.repo.mkdir()
        git(self.repo, "init", "-b", "main")
        git(self.repo, "config", "user.name", "Test")
        git(self.repo, "config", "user.email", "test@example.invalid")
        self.day = dt.date(2026, 12, 30)

    def record(self, name, authored):
        (self.repo / "sample").write_text(name)
        git(self.repo, "add", "sample")
        with patch.dict(os.environ, GIT_AUTHOR_DATE=authored, GIT_COMMITTER_DATE="2027-01-05T12:00:00Z"):
            git(self.repo, "commit", "-m", name)
        return git(self.repo, "rev-parse", "HEAD").strip()

    def test_utc_and_author_day_survive_later_commit_date(self):
        sha = self.record("first", "2026-12-31T00:15:00+01:00")
        hit, = matches(self.repo, self.day)
        self.assertEqual((hit[0], hit[-1]), (sha, "local-branch"))
        self.assertEqual(len(list(matches(self.repo, self.day + dt.timedelta(days=1)))), 1)
        git(self.repo, "update-ref", "refs/remotes/origin/main", sha)
        self.assertEqual(next(matches(self.repo, self.day))[-1], "remote-tracked")

    def test_reflog_recovers_deleted_branch_without_checkout(self):
        base = self.record("base", "2026-12-25T12:00:00Z")
        git(self.repo, "switch", "-c", "topic")
        sha = self.record("later", "2026-12-30T12:00:00Z")
        git(self.repo, "switch", "main")
        git(self.repo, "branch", "-D", "topic")
        hit, = matches(self.repo, self.day)
        self.assertEqual((hit[0], hit[-1]), (sha, "other-ref-or-reflog"))
        self.assertEqual(git(self.repo, "rev-parse", "HEAD").strip(), base)

    def test_discovery_and_no_match(self):
        self.record("baseline", "2026-12-20T00:00:00Z")
        self.assertEqual(list(repositories(self.repo.parent, [])), [self.repo])
        self.assertEqual(list(matches(self.repo, self.day)), [])
