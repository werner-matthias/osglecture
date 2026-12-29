"""Classify the macOS job, retry allocation failures, and publish its result."""

import base64
import json
import os
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


JOB_NAME = "macOS · Current TeX Live"
CHECK_NAME = "macOS · Test result"
ALLOCATION_ERROR = "The job was not acquired by Runner of type hosted even after multiple attempts"
RETRY_DELAYS = (120, 300)
BADGE_BRANCH = "ci-badges"
BADGE_FILE = "macos.svg"
RESULTS = {
    # Badge label, SVG color, and Checks API conclusion.
    "success": ("passing", "#237a37", "success"),
    "failure": ("failing", "#b52324", "failure"),
    "not-tested": ("not tested", "#606060", "neutral"),
    "cancelled": ("cancelled", "#606060", "cancelled"),
    "unknown": ("unknown", "#606060", "action_required"),
}


def api(path, *, method="GET", data=None, missing_ok=False):
    request = Request(
        f"{os.environ['GITHUB_API_URL']}/repos/{os.environ['GITHUB_REPOSITORY']}/{path}",
        data=json.dumps(data).encode() if data is not None else None,
        method=method,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {os.environ['GH_TOKEN']}",
            "Content-Type": "application/json",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    # Retry reads on transient failures. A write might already have succeeded.
    for attempt in range(3):
        try:
            with urlopen(request, timeout=30) as response:
                body = response.read()
                return json.loads(body) if body else None
        except HTTPError as error:
            if missing_ok and error.code == 404:
                return None
            if method != "GET" or error.code < 500 or attempt == 2:
                detail = error.read().decode(errors="replace")
                raise RuntimeError(f"{method} {path}: HTTP {error.code}: {detail}") from error
        except (URLError, TimeoutError):
            if method != "GET" or attempt == 2:
                raise
        time.sleep(5)


def allocation_failed(job):
    if (
        job["conclusion"] not in {"cancelled", "failure", "timed_out"}
        or job.get("runner_id")
        or job.get("runner_name")
        or job.get("steps") != []
    ):
        return False
    check_id = int(job["check_run_url"].rsplit("/", 1)[1])
    annotations = api(f"check-runs/{check_id}/annotations?per_page=100")
    return any(item["message"].strip() == ALLOCATION_ERROR for item in annotations)


def classify(run, job):
    conclusion = job["conclusion"] if job else run["conclusion"]
    if job and conclusion == "success":
        return "success", "The macOS build and tests passed."
    steps = (job.get("steps") or []) if job else []
    if (
        conclusion in {"failure", "timed_out", "startup_failure"}
        or any(step["conclusion"] == "failure" for step in steps)
        or (run["conclusion"] == "failure" and steps)
    ):
        return "failure", "The macOS workflow failed or timed out. See the run for details."
    if conclusion == "cancelled":
        return "cancelled", "The macOS run was cancelled without a confirmed runner allocation failure."
    return "unknown", "The macOS workflow ended without a conclusive test result."


def wait_for_completion(run_path, minimum_attempt, deadline):
    while time.monotonic() < deadline:
        run = api(run_path)
        if run["run_attempt"] >= minimum_attempt and run["status"] == "completed":
            return run
        time.sleep(60)
    raise RuntimeError("Timed out waiting for the macOS attempt to complete. See the original run.")


def latest_badge_run(default_branch, run):
    if run["event"] != "push" or run["head_branch"] != default_branch:
        return False
    query = urlencode({"branch": default_branch, "event": "push", "per_page": 1})
    response = api(f"actions/workflows/tests-macos.yml/runs?{query}")
    return any(
        latest["id"] == run["id"]
        and latest["run_attempt"] == run["run_attempt"]
        and latest["status"] == "completed"
        for latest in response["workflow_runs"]
    )


def write_check(run, result, summary):
    label, _, conclusion = RESULTS[result]
    external_id = f"macos-result:{run['id']}"
    payload = {
        "name": CHECK_NAME,
        "head_sha": run["head_sha"],
        "status": "completed",
        "conclusion": conclusion,
        "external_id": external_id,
        "details_url": run["html_url"],
        "output": {"title": label, "summary": f"{summary}\n\nRun attempt: {run['run_attempt']}."},
    }
    query = urlencode({"check_name": CHECK_NAME, "filter": "all", "per_page": 100})
    response = api(f"commits/{run['head_sha']}/check-runs?{query}")
    for check in response["check_runs"]:
        if check["external_id"] == external_id and check["app"]["slug"] == "github-actions":
            del payload["head_sha"]
            api(f"check-runs/{check['id']}", method="PATCH", data=payload)
            return
    api("check-runs", method="POST", data=payload)


def report(event):
    run_id = event["workflow_run"]["id"]
    run_path = f"actions/runs/{run_id}"
    minimum_attempt = event["workflow_run"]["run_attempt"]
    deadline = time.monotonic() + 4 * 60 * 60
    while True:
        run = wait_for_completion(run_path, minimum_attempt, deadline)
        attempt = run["run_attempt"]
        jobs = api(f"{run_path}/attempts/{attempt}/jobs?per_page=100")["jobs"]
        job = next((item for item in jobs if item["name"] == JOB_NAME), None)
        if not job or not allocation_failed(job):
            result, summary = classify(run, job)
            break
        if attempt > len(RETRY_DELAYS):
            result, summary = "not-tested", "GitHub could not allocate a macOS runner."
            break

        delay = RETRY_DELAYS[attempt - 1]
        print(f"No runner in attempt {attempt}. Rechecking in {delay} seconds.", flush=True)
        time.sleep(delay)
        current = api(run_path)
        if current["run_attempt"] == attempt and current["status"] == "completed":
            try:
                api(f"actions/jobs/{job['id']}/rerun", method="POST")
            except (RuntimeError, URLError, TimeoutError):
                # The POST can race with a manual rerun or lose its response.
                # Only continue if GitHub already advanced the attempt.
                if api(run_path)["run_attempt"] <= attempt:
                    raise
        # Observe the rerun in this Linux job. It need not generate another
        # workflow_run event when the repository token requested it.
        minimum_attempt = attempt + 1

    write_check(run, result, summary)
    print(summary, flush=True)
    badge = latest_badge_run(event["repository"]["default_branch"], run)
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
        print(f"result={result}", file=output)
        print(f"attempt={attempt}", file=output)
        print(f"badge={str(badge).lower()}", file=output)


def publish_badge(event):
    run = dict(event["workflow_run"], run_attempt=int(os.environ["ATTEMPT"]))
    if not latest_badge_run(event["repository"]["default_branch"], run):
        return

    label, color, _ = RESULTS[os.environ["RESULT"]]
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="124" height="20" role="img" aria-label="macOS: {label}">
  <title>Test - macOS: {label}</title>
  <rect width="124" height="20" rx="3" fill="{color}"/>
  <path d="M3 0H50V20H3Q0 20 0 17V3Q0 0 3 0Z" fill="#454545"/>
  <g fill="white" font-family="Verdana, sans-serif" font-size="11" text-anchor="middle">
    <text x="25" y="14">macOS</text>
    <text x="87" y="14">{label}</text>
  </g>
</svg>
'''
    ref = f"heads/{BADGE_BRANCH}"
    message = "Update macOS test badge"
    if api(f"git/ref/{ref}", missing_ok=True) is None:
        # Publish only the SVG, starting an independent Git history.
        entry = {"path": BADGE_FILE, "mode": "100644", "type": "blob", "content": svg}
        tree = api("git/trees", method="POST", data={"tree": [entry]})
        commit = api("git/commits", method="POST", data={
            "tree": tree["sha"], "message": message, "parents": [],
        })
        api("git/refs", method="POST", data={"ref": f"refs/{ref}", "sha": commit["sha"]})
        return

    path = f"contents/{BADGE_FILE}"
    current = api(f"{path}?ref={BADGE_BRANCH}", missing_ok=True)
    if current and base64.b64decode(current["content"]) == svg.encode():
        return
    content = base64.b64encode(svg.encode()).decode()
    payload = {"message": message, "branch": BADGE_BRANCH, "content": content}
    if current:
        payload["sha"] = current["sha"]
    api(path, method="PUT", data=payload)


if __name__ == "__main__":
    with open(os.environ["GITHUB_EVENT_PATH"], encoding="utf-8") as file:
        event = json.load(file)
    {"report": report, "badge": publish_badge}[sys.argv[1]](event)
