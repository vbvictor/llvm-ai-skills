#!/usr/bin/env python3
r"""Post a pending review to a GitHub PR.

Usage: python3 <skill dir>/scripts/post_review.py <repo> <pr_number> <review_json_file>

Example:
    post_review.py llvm/llvm-project 182543 /tmp/pr_182543_review.json

The JSON file should contain:
{
  "commit_id": "<reviewed head SHA>",
  "body": "AI-generated review\n\nReview summary text",
  "comments": [
    {
      "path": "path/to/file.cpp",
      "line": 42,
      "side": "RIGHT",
      "body": "AI-generated review\n\nComment text here."
    }
  ]
}

Pass the reviewed SHA to detect updates to the PR. Older inputs without
commit_id use the current head. The helper always omits the event field
so GitHub creates a pending review for manual publication.
"""

import json
import subprocess
import sys


def run_gh(*args, payload=None):
    result = subprocess.run(
        ["gh", *args], input=payload, stdout=subprocess.PIPE, text=True, check=True
    )
    return result.stdout.strip()


def get_latest_commit_sha(repo, pr_number):
    output = run_gh("api", f"repos/{repo}/pulls/{pr_number}", "--jq", ".head.sha")
    if not output or output == "null":
        raise RuntimeError("Could not fetch commit SHA")
    return output


def validate_review(review):
    if "body" not in review:
        raise ValueError("Missing 'body' field in review JSON")
    comments = review.get("comments", [])
    for i, c in enumerate(comments):
        for field in ("path", "line", "body"):
            if field not in c:
                raise ValueError(f"Comment {i}: missing '{field}'")
        c.setdefault("side", "RIGHT")


def main():
    if len(sys.argv) != 4:
        print(f"Usage: {sys.argv[0]} <repo> <pr_number> <review_json_file>")
        print(f"Example: {sys.argv[0]} llvm/llvm-project 182543 /tmp/review.json")
        sys.exit(1)

    repo, pr_number, review_file = sys.argv[1], sys.argv[2], sys.argv[3]

    with open(review_file, encoding="utf-8") as f:
        review = json.load(f)

    validate_review(review)

    print(f"Fetching latest commit SHA for PR #{pr_number}...")
    commit_sha = get_latest_commit_sha(repo, pr_number)
    print(f"Commit: {commit_sha}")

    if "commit_id" in review and review["commit_id"] != commit_sha:
        sys.exit("The PR head changed. Review the new diff before posting.")
    review["commit_id"] = commit_sha
    # PENDING is a response state. GitHub creates a draft when event is absent.
    review.pop("event", None)

    comment_count = len(review.get("comments", []))

    print(f"Posting pending review with {comment_count} comments...")
    state = run_gh(
        "api",
        f"repos/{repo}/pulls/{pr_number}/reviews",
        "--method",
        "POST",
        "--input",
        "-",
        "--jq",
        ".state",
        payload=json.dumps(review),
    )
    if state != "PENDING":
        sys.exit(f"Unexpected review state {state!r}. Check GitHub before retrying.")

    print()
    print(f"Pending review created with {comment_count} inline comments.")
    print(f"Review the draft at https://github.com/{repo}/pull/{pr_number}")


if __name__ == "__main__":
    main()
