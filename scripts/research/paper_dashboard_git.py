"""GitHub transport for publishing immutable observations on the shared dashboard branch."""
import base64
import json
import subprocess

BRANCH = "paper-dashboard-data"


def api(*args, payload=None):
    cmd = ["gh", "api", *args]
    if payload is not None:
        cmd.extend(["--input", "-"])
    output = subprocess.run(cmd, input=json.dumps(payload) if payload else None,
                            text=True, capture_output=True, check=True)
    return json.loads(output.stdout)


def blob(repo, sha):
    result = api(f"repos/{repo}/git/blobs/{sha}")
    if result["encoding"] != "base64" or result["sha"] != sha:
        raise ValueError("invalid GitHub blob response")
    return base64.b64decode(result["content"])


def commit_files(repo, head, contents, headline, deletions=()):
    mutation = """mutation($input:CreateCommitOnBranchInput!){
      createCommitOnBranch(input:$input){commit{oid}}}"""
    additions = [{"path": name, "contents": base64.b64encode(data).decode("ascii")}
                 for name, data in contents.items()]
    result = api("graphql", payload={"query": mutation, "variables": {"input": {
        "branch": {"repositoryNameWithOwner": repo, "branchName": BRANCH},
        "expectedHeadOid": head, "message": {"headline": headline},
        "fileChanges": {"additions": additions, **({"deletions": [
            {"path": name} for name in deletions]} if deletions else {})},
    }}})
    return result["data"]["createCommitOnBranch"]["commit"]["oid"]
