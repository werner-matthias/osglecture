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
NEUTRAL_GRADIENT = ("#959DA5", "#6A737D")
RESULTS = {
    # Badge label, Checks API conclusion, status width, and gradient stops.
    "success": ("passing", "success", 50, ("#34D058", "#28A745")),
    "failure": ("failing", "failure", 42, ("#CB2431", "#B31D28")),
    "not-tested": ("not tested", "neutral", 64, NEUTRAL_GRADIENT),
    "cancelled": ("cancelled", "cancelled", 60, NEUTRAL_GRADIENT),
    "unknown": ("unknown", "action_required", 60, NEUTRAL_GRADIENT),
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
    label, conclusion, _, _ = RESULTS[result]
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


def render_badge(result):
    label, _, status_width, (top, bottom) = RESULTS[result]
    title = f"Tests · macOS - {label}"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{108 + status_width}" height="20" role="img" aria-label="{title}">
  <title>{title}</title>
  <defs>
    <linearGradient id="workflow-fill" x2="0%" y2="100%">
      <stop stop-color="#444D56" offset="0%"/>
      <stop stop-color="#24292E" offset="100%"/>
    </linearGradient>
    <linearGradient id="state-fill" x2="0%" y2="100%">
      <stop stop-color="{top}" offset="0%"/>
      <stop stop-color="{bottom}" offset="100%"/>
    </linearGradient>
    <clipPath id="rounded-edges">
      <rect width="{108 + status_width}" height="20" rx="3"/>
    </clipPath>
  </defs>
  <g clip-path="url(#rounded-edges)">
    <rect width="108" height="20" fill="url(#workflow-fill)"/>
    <rect x="108" width="{status_width}" height="20" fill="url(#state-fill)"/>
  </g>
  <g font-family="'DejaVu Sans',Verdana,Geneva,sans-serif" font-size="11">
    <g fill="#010101" fill-opacity=".3" aria-hidden="true">
      <text x="22.2" y="15">Tests · macOS</text>
      <text x="112" y="15">{label}</text>
    </g>
    <g fill="#FFFFFF">
      <text x="22.2" y="14">Tests · macOS</text>
      <text x="112" y="14">{label}</text>
    </g>
  </g>
  <!-- Octicons mark-github-16, Copyright (c) 2026 GitHub Inc., MIT License.
  Permission is hereby granted, free of charge, to any person obtaining a copy
  of this software and associated documentation files (the "Software"), to deal
  in the Software without restriction, including without limitation the rights
  to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
  copies of the Software, and to permit persons to whom the Software is
  furnished to do so, subject to the following conditions:
  The above copyright notice and this permission notice shall be included in all
  copies or substantial portions of the Software.
  THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
  IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
  FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
  AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
  LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
  OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
  SOFTWARE. -->
  <path fill="#959DA5" transform="translate(4 3) scale(.875)"
    d="M6.766 11.328c-2.063-.25-3.516-1.734-3.516-3.656 0-.781.281-1.625.75-2.188-.203-.515-.172-1.609.063-2.062.625-.078 1.468.25 1.968.703.594-.187 1.219-.281 1.985-.281.765 0 1.39.094 1.953.265.484-.437 1.344-.765 1.969-.687.218.422.25 1.515.046 2.047.5.593.766 1.39.766 2.203 0 1.922-1.453 3.375-3.547 3.64.531.344.89 1.094.89 1.954v1.625c0 .468.391.734.86.547C13.781 14.359 16 11.53 16 8.03 16 3.61 12.406 0 7.984 0 3.563 0 0 3.61 0 8.031a7.88 7.88 0 0 0 5.172 7.422c.422.156.828-.125.828-.547v-1.25c-.219.094-.5.156-.75.156-1.031 0-1.64-.562-2.078-1.609-.172-.422-.36-.672-.719-.719-.187-.015-.25-.093-.25-.187 0-.188.313-.328.625-.328.453 0 .844.281 1.25.86.313.452.64.655 1.031.655s.641-.14 1-.5c.266-.265.47-.5.657-.656"/>
</svg>
'''


def publish_badge(event):
    run = dict(event["workflow_run"], run_attempt=int(os.environ["ATTEMPT"]))
    if not latest_badge_run(event["repository"]["default_branch"], run):
        return

    svg = render_badge(os.environ["RESULT"])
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
