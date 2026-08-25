# backend/app/integrations/github_client.py
"""GitHub App integration (PRD §5.7). Real client uses PyGithub: App JWT →
installation token → repo API. App permissions (contents:write, pull_requests:read,
commit_statuses:read) are configured on the GitHub App itself, not in code."""
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Protocol

import jwt
from github import Github, GithubIntegration

from app.config import get_settings

settings = get_settings()

_executor = ThreadPoolExecutor(max_workers=4)


class BranchStatus:
    def __init__(self, name: str, sha: str, committed_at: str):
        self.name = name
        self.sha = sha
        self.committed_at = committed_at


class GithubClient(Protocol):
    def commit_file(self, installation_id: int, repo_full_name: str, path: str, content: str, message: str, branch: str) -> str: ...
    def list_branch_status(self, installation_id: int, repo_full_name: str) -> list[BranchStatus]: ...


def _app_jwt() -> str:
    now = int(time.time())
    payload = {"iat": now - 30, "exp": now + 9 * 60, "iss": settings.github_app_id}
    return jwt.encode(payload, settings.github_private_key, algorithm="RS256")


def _run_sync(fn):
    """PyGithub is blocking; run off the event loop."""
    return _executor.submit(fn).result(timeout=60)


class PyGithubClient:
    def _repo(self, installation_id: int, repo_full_name: str):
        integration = GithubIntegration(settings.github_app_id, settings.github_private_key)
        token = integration.get_access_token(installation_id).token
        return Github(token).get_repo(repo_full_name)

    def commit_file(self, installation_id: int, repo_full_name: str, path: str, content: str, message: str, branch: str) -> str:
        def work() -> str:
            repo = self._repo(installation_id, repo_full_name)
            try:
                existing = repo.get_contents(path, ref=branch)
                result = repo.update_file(existing.path, message, content, existing.sha, branch=branch)
            except Exception:
                result = repo.create_file(path, message, content, branch=branch)
            return result["commit"].sha

        return _run_sync(work)

    def list_branch_status(self, installation_id: int, repo_full_name: str) -> list[BranchStatus]:
        def work() -> list[BranchStatus]:
            repo = self._repo(installation_id, repo_full_name)
            out = []
            for branch in repo.get_branches():
                c = branch.commit
                out.append(BranchStatus(branch.name, c.sha, c.commit.author.date.isoformat()))
            return out

        return _run_sync(work)


class FakeGithubClient:
    def __init__(self) -> None:
        self._files: dict[tuple[str, str], tuple[str, str]] = {}
        self._branches: dict[str, list[BranchStatus]] = {}

    def seed_branches(self, repo_full_name: str, branches: list[BranchStatus]) -> None:
        self._branches[repo_full_name] = branches

    def stored_file(self, repo_full_name: str, path: str) -> tuple[str, str] | None:
        return self._files.get((repo_full_name, path))

    def commit_file(self, installation_id: int, repo_full_name: str, path: str, content: str, message: str, branch: str) -> str:
        sha = f"fakesha{abs(hash((path, content))) % 10**10}"
        self._files[(repo_full_name, path)] = (content, sha)
        for b in self._branches.get(repo_full_name, []):
            if b.name == branch:
                b.sha = sha
                break
        else:
            self._branches.setdefault(repo_full_name, []).append(BranchStatus(branch, sha, "2026-01-01T00:00:00Z"))
        return sha

    def list_branch_status(self, installation_id: int, repo_full_name: str) -> list[BranchStatus]:
        return list(self._branches.get(repo_full_name, []))


_client: GithubClient | None = None


def get_github_client() -> GithubClient:
    global _client
    if _client is not None:
        return _client
    if settings.env == "testing" or settings.github_app_id.startswith("test-"):
        if settings.is_production and settings.github_app_id.startswith("test-"):
            raise RuntimeError("GitHub App not configured: test credentials in production")
        _client = FakeGithubClient()
    else:
        _client = PyGithubClient()
    return _client


def reset_client_cache() -> None:
    global _client
    _client = None
