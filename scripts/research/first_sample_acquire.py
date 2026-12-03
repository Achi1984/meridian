"""Acquire a bounded, blob-filtered local archive for first_sample_outcomes.py."""
import argparse
import base64
import binascii
import json
import os
from pathlib import Path
import re
import resource
import subprocess
import sys
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from first_sample_outcomes import ARTIFACT, REPORT, STATE

PUBLICATION_LIMIT = 153
DEPTHS = (512, 2048, 8192)
MAX_BLOB_BYTES = 64_000_000
MAX_TOTAL_BYTES = 512_000_000
MAX_GIT_FILE_BYTES = 128_000_000
MAX_GIT_ARCHIVE_BYTES = 256_000_000
SHA = re.compile(r"[0-9a-f]{40}\Z")
REPOSITORY = re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+\Z")


class AcquisitionError(RuntimeError):
    pass


def valid_sha(value):
    if not SHA.fullmatch(value):
        raise AcquisitionError("revision must be a full lowercase 40-character SHA")
    return value


class GitHub:
    def __init__(self, repository, token, api_url):
        if not REPOSITORY.fullmatch(repository):
            raise AcquisitionError("invalid GitHub repository")
        if not token:
            raise AcquisitionError("GH_TOKEN is required")
        self.repository = repository
        self.token = token
        self.api_url = api_url.rstrip("/")

    def get(self, path, max_bytes):
        request = Request(
            f"{self.api_url}/repos/{self.repository}/{path}",
            headers={"Authorization": "Bearer " + self.token,
                     "Accept": "application/vnd.github+json",
                     "X-GitHub-Api-Version": "2022-11-28"},
        )
        try:
            with urlopen(request, timeout=30) as response:
                body = response.read(max_bytes + 1)
        except (HTTPError, URLError, TimeoutError) as exc:
            raise AcquisitionError(f"GitHub API request failed for {path}: {exc}") from exc
        if len(body) > max_bytes:
            raise AcquisitionError(f"GitHub API response exceeds limit for {path}")
        try:
            return json.loads(body)
        except (ValueError, UnicodeDecodeError) as exc:
            raise AcquisitionError(f"invalid GitHub API response for {path}") from exc

    def tip(self):
        data = self.get("git/ref/heads/paper-dashboard-data", 100_000)
        if data.get("object", {}).get("type") != "commit":
            raise AcquisitionError("data branch does not point to a commit")
        return valid_sha(data["object"].get("sha", ""))

    def blob(self, oid):
        valid_sha(oid)
        # Allow JSON-escaped line breaks in base64 while bounding the response.
        data = self.get(f"git/blobs/{oid}", (MAX_BLOB_BYTES + 2) // 3 * 8 + 4096)
        if (data.get("sha") != oid or data.get("encoding") != "base64"
                or type(data.get("size")) is not int or not 0 <= data["size"] <= MAX_BLOB_BYTES):
            raise AcquisitionError(f"invalid or oversized blob {oid}")
        try:
            raw = base64.b64decode("".join(data["content"].split()), validate=True)
        except (KeyError, AttributeError, ValueError, binascii.Error) as exc:
            raise AcquisitionError(f"invalid blob content {oid}") from exc
        if len(raw) != data["size"]:
            raise AcquisitionError(f"blob size mismatch {oid}")
        return raw


class Archive:
    def __init__(self, path, github, server_url):
        self.path = Path(path)
        self.github = github
        self.server_url = server_url.rstrip("/")
        self.env = {**os.environ, "GIT_NO_LAZY_FETCH": "1", "GIT_NO_REPLACE_OBJECTS": "1",
                    "GIT_TERMINAL_PROMPT": "0"}

    def git_env(self, authenticated=False):
        env = self.env.copy()
        if not authenticated:
            env["GIT_ALLOW_PROTOCOL"] = ""
        if authenticated:
            credential = base64.b64encode(f"x-access-token:{self.github.token}".encode()).decode()
            env.update(GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="http.extraheader",
                       GIT_CONFIG_VALUE_0=f"AUTHORIZATION: basic {credential}")
        return env

    def git(self, *args, data=None, authenticated=False):
        env = self.git_env(authenticated)
        options = {}
        if "fetch" in args:
            options["preexec_fn"] = limit_git_file_size
            options["timeout"] = 300
        return subprocess.check_output(["git", "-C", str(self.path), *args],
                                       input=data, env=env, **options)

    def initialize(self):
        if self.path.exists():
            raise AcquisitionError(f"archive path already exists: {self.path}")
        self.path.mkdir()
        self.git("init", "--quiet")
        self.git("remote", "add", "origin", f"{self.server_url}/{self.github.repository}.git")
        self.git("config", "remote.origin.promisor", "true")
        self.git("config", "remote.origin.partialclonefilter", "blob:none")

    def check_filter_capability(self):
        env = self.git_env(authenticated=True)
        env["GIT_TRACE_PACKET"] = "1"
        result = subprocess.run(
            ["git", "-C", str(self.path), "-c", "protocol.version=2",
             "ls-remote", "--refs", "origin", "refs/heads/paper-dashboard-data"],
            env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, check=True)
        # Only a server-advertised protocol v2 fetch capability is sufficient.
        advertised = [line.split(b"fetch=", 1)[1].split()
                      for line in result.stderr.splitlines()
                      if re.search(rb"packet:\s+\S+< fetch=", line)]
        if not any(b"filter" in features for features in advertised):
            raise AcquisitionError("Git server did not advertise protocol v2 fetch filter")

    def history(self, revision):
        self.check_filter_capability()
        for depth in DEPTHS:
            self.git("-c", "protocol.version=2", "-c", "fetch.unpackLimit=1",
                     "fetch", "--quiet", "--no-tags", "--filter=blob:none",
                     f"--depth={depth}", "origin", revision, authenticated=True)
            self.check_archive_size()
            commits = self.git("log", "--first-parent", "-n", str(PUBLICATION_LIMIT),
                               "--format=%H", revision, "--", REPORT).decode().splitlines()
            shallow = self.git("rev-parse", "--is-shallow-repository").strip() == b"true"
            boundary = bool(commits) and self.is_shallow_boundary(commits[-1])
            if not shallow or (len(commits) == PUBLICATION_LIMIT and not boundary):
                if not commits:
                    raise AcquisitionError("no discovery publications in data history")
                return commits
        raise AcquisitionError(
            f"history limit {DEPTHS[-1]} reached before {PUBLICATION_LIMIT} complete publications")

    def check_archive_size(self):
        size = sum(os.stat(os.path.join(root, name)).st_size
                   for root, _, files in os.walk(self.path / ".git") for name in files)
        if size > MAX_GIT_ARCHIVE_BYTES:
            raise AcquisitionError("Git history archive exceeds byte limit")

    def is_shallow_boundary(self, commit):
        parents = self.git("rev-list", "--parents", "-1", commit).split()
        raw = self.git("cat-file", "-p", commit).split(b"\n\n", 1)[0].splitlines()
        return len(parents) == 1 and any(line.startswith(b"parent ") for line in raw)

    def required_blobs(self, commits, *, paired_comparison=False):
        required = {}
        observation_paths = (STATE,) if paired_comparison else (STATE, ARTIFACT)
        for commit in commits:
            valid_sha(commit)
            if self.is_shallow_boundary(commit):
                continue
            entries = self.git("ls-tree", "-z", commit, "--", REPORT, *observation_paths)
            paths = {}
            for entry in entries.split(b"\0"):
                if entry:
                    metadata, name = entry.split(b"\t", 1)
                    mode, kind, oid = metadata.decode().split()
                    if kind != "blob" or mode not in ("100644", "100755"):
                        raise AcquisitionError(f"non-blob discovery path in {commit}")
                    paths[name.decode()] = valid_sha(oid)
            if not paired_comparison and ARTIFACT not in paths:
                continue
            changed = set(self.git("diff-tree", "--no-renames", "--root", "--no-commit-id", "--name-only",
                                   "-r", commit).decode().splitlines())
            needed = {REPORT} | changed.intersection(observation_paths)
            for path in needed:
                if path not in paths:
                    raise AcquisitionError(f"required {path} missing at {commit}")
                required.setdefault(paths[path], []).append(f"{commit}:{path}")
        return required

    def bounds(self, commits, required):
        reports = {source.split(":", 1)[0] for references in required.values()
                   for source in references if source.endswith(":" + REPORT)}
        used = [commit for commit in commits if commit in reports]
        if not used:
            raise AcquisitionError("no post-activation scanner publications in the selected history")
        oldest, newest = used[-1], used[0]
        def committed_ms(sha):
            return 1000 * int(self.git("show", "-s", "--format=%ct", valid_sha(sha)).strip())
        return {"firstPublicationCommit": oldest, "firstPublicationMs": committed_ms(oldest),
                "lastPublicationCommit": newest, "lastPublicationMs": committed_ms(newest)}

    def materialize(self, required):
        total = 0
        for oid, paths in required.items():
            try:
                raw = self.github.blob(oid)
            except AcquisitionError as exc:
                raise AcquisitionError(f"required blob for {', '.join(paths)}: {exc}") from exc
            total += len(raw)
            if total > MAX_TOTAL_BYTES:
                raise AcquisitionError("required blobs exceed total byte limit")
            actual = self.git("hash-object", "-w", "--stdin", data=raw).decode().strip()
            if actual != oid:
                raise AcquisitionError(f"blob hash mismatch for {', '.join(paths)}")


def limit_git_file_size():
    resource.setrlimit(resource.RLIMIT_FSIZE, (MAX_GIT_FILE_BYTES, MAX_GIT_FILE_BYTES))


def acquisition_metadata(commits):
    return {"selectedReportCommits": len(commits),
            "publicationLimit": PUBLICATION_LIMIT,
            "selectionLimitReached": len(commits) == PUBLICATION_LIMIT,
            "historyDepthCap": DEPTHS[-1],
            "oldestSelectedCommit": commits[-1]}


def attach_metadata(report_path, metadata_path):
    report_file = Path(report_path)
    report = json.loads(report_file.read_text())
    metadata = json.loads(Path(metadata_path).read_text())
    if report.get("protocol") != "first-sample-outcomes-v1" or not isinstance(metadata, dict):
        raise AcquisitionError("invalid report or acquisition metadata")
    if type(metadata.get("selectionLimitReached")) is not bool:
        raise AcquisitionError("invalid acquisition selection limit")
    if (metadata.get("firstPublicationCommit") != report.get("firstPublicationCommit")
            or metadata.get("lastPublicationCommit") != report.get("lastPublicationCommit")
            or metadata.get("lastPublicationMs") != report.get("outcomeCutoffMs")):
        raise AcquisitionError("acquisition and scoring publication windows disagree")
    report["acquisition"] = metadata
    report_file.write_text(json.dumps(report, indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", help="new local archive directory")
    parser.add_argument("--revision", default="", help="optional full data commit SHA")
    parser.add_argument("--metadata", required=True, help="acquisition metadata JSON path")
    parser.add_argument("--paired-comparison", action="store_true",
                        help="include pre-sidecar publications and only the paired scorer's report/state files")
    parser.add_argument("--attach-to-report", help="attach metadata to an existing report instead")
    args = parser.parse_args()
    try:
        if args.attach_to_report:
            attach_metadata(args.attach_to_report, args.metadata)
            return 0
        if not args.repo:
            raise AcquisitionError("--repo is required for acquisition")
        github = GitHub(os.environ["GITHUB_REPOSITORY"], os.environ.get("GH_TOKEN", ""),
                        os.environ.get("GITHUB_API_URL", "https://api.github.com"))
        revision = valid_sha(args.revision) if args.revision else github.tip()
        archive = Archive(args.repo, github, os.environ.get("GITHUB_SERVER_URL", "https://github.com"))
        archive.initialize()
        commits = archive.history(revision)
        required = archive.required_blobs(commits, paired_comparison=args.paired_comparison)
        metadata = {**acquisition_metadata(commits), **archive.bounds(commits, required)}
        archive.materialize(required)
        Path(args.metadata).write_text(json.dumps(metadata, indent=2) + "\n")
        print(revision)
    except (AcquisitionError, KeyError, OSError, ValueError, subprocess.SubprocessError) as exc:
        print(f"first-sample acquisition failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
