"""Fails a CI run whose jobs got too slow. See standards/speed.md.

    python3 tools/ci_budget.py [--max-job-seconds 300] [--max-run-seconds 600]

Runs as the last job of a workflow (.github/workflows/ci-budget.yml). It reads
this run's jobs from the GitHub API and:
- fails if any job ran longer than --max-job-seconds,
- fails if the run would take longer than --max-run-seconds with a machine
  free for every job: its longest chain of jobs that waited for each other,
- fails if a job other than this one is still running, because a job that is
  not in this job's `needs` would escape the budget,
- fails if a job it needs failed, timed out or was cancelled, because this
  job is the required check that makes the others binding,
- warns (never fails) when a job took more than twice its usual time on the
  default branch, since shared runners are too noisy to fail on that.

Time waiting for a runner is not counted. After "Re-run failed jobs" GitHub
lists every job under the new attempt, so all are measured again. Standard
library only.

    python3 tools/ci_budget.py --jobs-file jobs.json [--baseline-file b.json]

checks saved API output instead of calling GitHub (used by the tests).
"""

import argparse
import http.client
import json
import os
import statistics
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta

SELF = "ci-budget"  # the job name in .github/workflows/ci-budget.yml
BASELINE_RUNS = 5
SLOWER_RATIO = 2.0  # warn when a job takes this many times its usual time...
SLOWER_SECONDS = 30  # ...and at least this many seconds more
CREATED_LATE = 5  # seconds
API_TRIES = 3
FAILED = ("failure", "timed_out", "cancelled")  # job conclusions that fail the run
# What a flaky connection raises (URLError and timeouts are OSErrors).
API_ERRORS = (OSError, http.client.HTTPException)


def api(path: str):
    url = os.environ.get("GITHUB_API_URL", "https://api.github.com") + path
    req = urllib.request.Request(url, headers={
        "Accept": "application/vnd.github+json",
        "Authorization": "Bearer " + os.environ["GITHUB_TOKEN"],
        "X-GitHub-Api-Version": "2022-11-28",
    })
    for attempt in range(API_TRIES):
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code < 500 or attempt == API_TRIES - 1:
                raise
        except API_ERRORS:
            if attempt == API_TRIES - 1:
                raise
        time.sleep(2 * (attempt + 1))


def fetch_jobs(repo: str, run_id: str, attempt: str | None = None) -> list[dict]:
    base = f"/repos/{repo}/actions/runs/{run_id}"
    if attempt:
        base += f"/attempts/{attempt}"
    jobs, page = [], 1
    while True:
        got = api(f"{base}/jobs?per_page=100&page={page}").get("jobs", [])
        jobs += got
        if len(got) < 100:
            return jobs
        page += 1


def seconds(start: str | None, end: str | None) -> float | None:
    if not start or not end:
        return None
    parse = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00"))
    return max(0.0, (parse(end) - parse(start)).total_seconds())


def created_at(job: dict) -> str | None:
    """When GitHub created the job. After "Re-run failed jobs" it says the
    time of the re-run for every job, the ones it didn't run again too: a job
    can't be created after it started, so there the time is unknown."""
    created, started = job.get("created_at"), job.get("started_at")
    return created if created and started and created <= started else None


def with_created(jobs: list[dict], earlier: list[dict]) -> list[dict]:
    """The jobs, with the creation time that an earlier attempt gave for the
    ones that didn't run again."""
    known = {(j.get("name"), j.get("started_at")): created_at(j) for j in earlier}
    return [j if created_at(j) else {**j, "created_at": known.get((j.get("name"), j.get("started_at")))}
            for j in jobs]


def is_self(job: dict) -> bool:
    return job.get("name", "").split(" / ")[-1] == SELF


def busy_seconds(spans: list[tuple[str, str]]) -> float:
    """Seconds during which at least one of the (start, end) spans was running."""
    parse = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00"))
    total, upto = 0.0, None
    for start, end in sorted((parse(a), parse(b)) for a, b in spans):
        if upto is None or start > upto:
            total += (end - start).total_seconds()
            upto = end
        elif end > upto:
            total += (end - upto).total_seconds()
            upto = end
    return max(0.0, total)


def chain_seconds(jobs: list[dict]) -> float:
    """Seconds the run takes when no job waits for a runner: its longest chain
    of jobs that each needed the one before. On busy machines jobs start
    minutes apart, and all of that was counted: SourceControl's `main` failed
    at 605s on 2026-12-26 with 13 jobs of 208s at most, none needing another.

    GitHub creates a job when the last one it needs has ended, so a job may
    have needed every job that ended by then. That can only count too much:
    CREATED_LATE leaves room for clocks that differ by a second or two."""
    parse = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00"))
    ended = []  # (when it ended, the seconds of its chain)
    for job in sorted(jobs, key=lambda j: parse(j["start"])):
        created = parse(job["created"]) + timedelta(seconds=CREATED_LATE)
        before = max((s for end, s in ended if end <= created), default=0.0)
        ended.append((parse(job["end"]), before + job["seconds"]))
    return max((s for _, s in ended), default=0.0)


def run_seconds(jobs: list[dict]) -> float:
    """What the run took, without waiting for a runner. Never more than the
    time with a job running, which also stands in when GitHub doesn't say
    when each job was created."""
    busy = busy_seconds([(j["start"], j["end"]) for j in jobs])
    return min(busy, chain_seconds(jobs)) if all(j["created"] for j in jobs) else busy


def this_attempt(jobs: list[dict], attempt: int | None) -> list[dict]:
    """Every job but this one, leaving out jobs carried over from an earlier
    attempt of the run (that attempt already checked them)."""
    return [
        j for j in jobs
        if not is_self(j) and (attempt is None or j.get("run_attempt") in (None, attempt))
    ]


def failed(jobs: list[dict], attempt: int | None = None) -> list[tuple[str, str]]:
    """(name, conclusion) of each finished job that failed, timed out or was
    cancelled, timed or not: a job that never got a start time still fails."""
    return [
        (j.get("name", "?"), j["conclusion"]) for j in this_attempt(jobs, attempt)
        if j.get("status") == "completed" and j.get("conclusion") in FAILED
    ]


def measure(jobs: list[dict], attempt: int | None = None) -> tuple[list[dict], list[str]]:
    """Returns (finished jobs with their seconds, names of jobs still running).

    With `attempt`, jobs carried over from an earlier attempt of the run are
    left out: that attempt already measured them.
    """
    done, running = [], []
    for job in this_attempt(jobs, attempt):
        if job.get("status") != "completed":
            running.append(job.get("name", "?"))
            continue
        if job.get("conclusion") == "skipped":
            continue
        secs = seconds(job.get("started_at"), job.get("completed_at"))
        if secs is None:
            continue
        steps = [
            (seconds(s.get("started_at"), s.get("completed_at")) or 0.0, s.get("name", "?"))
            for s in job.get("steps", [])
        ]
        done.append({
            "name": job.get("name", "?"),
            "seconds": secs,
            "start": job["started_at"],
            "end": job["completed_at"],
            "created": created_at(job),
            "slowest": max(steps, default=(0.0, ""), key=lambda s: s[0]),
        })
    return done, running


def usual_seconds(runs: list[list[dict]]) -> dict[str, float]:
    """Median seconds per job name across earlier runs."""
    seen: dict[str, list[float]] = {}
    for jobs in runs:
        for job in measure(jobs)[0]:
            seen.setdefault(job["name"], []).append(job["seconds"])
    return {name: statistics.median(v) for name, v in seen.items()}


def fetch_baseline(repo: str, run_id: str) -> list[list[dict]]:
    """Jobs of the last few green runs of this workflow on the default branch."""
    run = api(f"/repos/{repo}/actions/runs/{run_id}")
    branch = run["repository"].get("default_branch") or api(f"/repos/{repo}")["default_branch"]
    runs = api(
        f"/repos/{repo}/actions/workflows/{run['workflow_id']}/runs"
        f"?branch={branch}&event=push&status=success&per_page={BASELINE_RUNS}"
    ).get("workflow_runs", [])
    return [fetch_jobs(repo, str(r["id"])) for r in runs if str(r["id"]) != str(run_id)]


def evaluate(jobs, baseline, max_job: float, max_run: float, attempt: int | None = None):
    """Returns (errors, warnings, table rows, run seconds). Pure, so the tests can call it."""
    done, running = measure(jobs, attempt)
    usual = usual_seconds(baseline)
    errors, warnings, rows = [], [], []
    for name in running:
        errors.append(
            f"job '{name}' was still running, so it was not measured. "
            f"Add it to the budget job's `needs`."
        )
    for name, conclusion in failed(jobs, attempt):
        errors.append(f"job '{name}' ended {conclusion}; fix it before merging.")
    for job in sorted(done, key=lambda j: -j["seconds"]):
        secs, name, base = job["seconds"], job["name"], usual.get(job["name"])
        if secs > max_job:
            errors.append(
                f"job '{name}' took {secs:.0f}s, over the {max_job:.0f}s budget. "
                f"Make it faster, run less of it, or move slow checks after merge "
                f"(standards/speed.md)."
            )
        elif base and secs > base * SLOWER_RATIO and secs - base > SLOWER_SECONDS:
            warnings.append(
                f"job '{name}' took {secs:.0f}s; it usually takes {base:.0f}s on the "
                f"default branch. If this PR made it slower, fix that before merging."
            )
        step_secs, step_name = job["slowest"]
        rows.append((name, secs, base, f"{step_name} ({step_secs:.0f}s)" if step_name else ""))
    total = None
    if done:
        total = run_seconds(done)
        if total > max_run:
            errors.append(
                f"the run took {total:.0f}s, waiting for a runner not counted, "
                f"over the {max_run:.0f}s budget."
            )
    return errors, warnings, rows, total


def report(errors, warnings, rows, total, max_job, max_run) -> str:
    out = ["| Job | Seconds | Usual | Budget | Slowest step |", "|---|---:|---:|---:|---|"]
    for name, secs, base, step in rows:
        usual = f"{base:.0f}" if base else "-"
        out.append(f"| {name} | {secs:.0f} | {usual} | {max_job:.0f} | {step} |")
    if total is not None:
        out.append(f"| **whole run** | {total:.0f} | - | {max_run:.0f} | |")
    out += [f"\nFAIL {e}" for e in errors] + [f"\nWARN {w}" for w in warnings]
    out.append(f"\n{'FAILED' if errors else 'OK'}: {len(rows)} jobs, {len(errors)} problems")
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--max-job-seconds", type=float, default=300)
    p.add_argument("--max-run-seconds", type=float, default=600)
    p.add_argument("--jobs-file")
    p.add_argument("--baseline-file")
    a = p.parse_args(argv)

    baseline: list[list[dict]] = []
    attempt = None
    if a.jobs_file:
        with open(a.jobs_file, encoding="utf-8") as f:
            jobs = json.load(f)
        if a.baseline_file:
            with open(a.baseline_file, encoding="utf-8") as f:
                baseline = json.load(f)
    else:
        repo, run_id = os.environ["GITHUB_REPOSITORY"], os.environ["GITHUB_RUN_ID"]
        attempt_text = os.environ.get("GITHUB_RUN_ATTEMPT")
        attempt = int(attempt_text) if attempt_text else None
        jobs = fetch_jobs(repo, run_id, attempt_text)
        # The API can lag a few seconds behind a job that just finished.
        for _ in range(3):
            if not measure(jobs, attempt)[1]:
                break
            time.sleep(5)
            jobs = fetch_jobs(repo, run_id, attempt_text)
        try:
            for before in range((attempt or 1) - 1, 0, -1):
                if all(created_at(j) for j in jobs):
                    break
                jobs = with_created(jobs, fetch_jobs(repo, run_id, str(before)))
        except API_ERRORS as e:
            print(f"Can't tell when each job was created, so waits between jobs count: {e}")
        try:
            baseline = fetch_baseline(repo, run_id)
        except (*API_ERRORS, KeyError, ValueError) as e:
            print(f"No baseline, so no slower-than-usual warning: {e}")

    errors, warnings, rows, total = evaluate(
        jobs, baseline, a.max_job_seconds, a.max_run_seconds, attempt
    )
    text = report(errors, warnings, rows, total, a.max_job_seconds, a.max_run_seconds)
    print(text)
    for w in warnings:
        print(f"::warning::{w}")
    for e in errors:
        print(f"::error::{e}")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as f:
            f.write("## CI time budget\n\n" + text + "\n")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
