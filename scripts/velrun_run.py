#!/usr/bin/env python3
"""Run a VELRUN test suite from a pipeline and report pass/fail.

Flow: sign in -> start the suite -> wait until it finishes -> save a summary and
every test report -> exit 0 (all passed), 1 (a test failed or was blocked) or
2 (could not run: sign-in refused, bad ids, timeout, platform error).

Python standard library only. Nothing secret is ever printed.

Settings (environment variables):
  VELRUN_URL          e.g. https://demo.velrun.ai
  VELRUN_PAT          Azure DevOps personal access token (a GitHub Secret)
  VELRUN_ORG_ID       organization id        } the ids in the app's address bar
  VELRUN_PROJECT_ID   project id             }
  VELRUN_SUITE_ID     the suite to run
  VELRUN_ENVIRONMENT_ID   optional: run on this environment (else the suite's default)
  VELRUN_TIMEOUT_MIN  optional, default 30
  VELRUN_POLL_SEC     optional, default 10
  OUT_DIR             optional, default ./results
"""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

OK, FAILED, COULD_NOT_RUN = 0, 1, 2


class Refused(Exception):
    """The platform answered with an error we should show the user."""


def call(method, url, token=None, body=None, raw=False, timeout=60, retries=0):
    headers = {"Accept": "application/json"}
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = "Bearer " + token
    last = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, data=data, headers=headers, method=method)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                payload = r.read()
                return payload if raw else (json.loads(payload) if payload else {})
        except urllib.error.HTTPError as e:
            text = e.read().decode("utf-8", "replace")
            e.close()
            if e.code >= 500 and attempt < retries:
                last = e
                time.sleep(2 * (attempt + 1))
                continue
            try:
                err = json.loads(text).get("error", {})
                msg = err.get("message") or text[:200]
                code = err.get("code", "")
            except ValueError:
                msg, code = text[:200], ""
            raise Refused(f"HTTP {e.code} {code}: {msg}".strip())
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            last = e
            if attempt < retries:
                time.sleep(2 * (attempt + 1))
                continue
            raise Refused(f"cannot reach the platform: {e}")
    raise Refused(str(last))


def settings(env):
    need = ["VELRUN_URL", "VELRUN_PAT", "VELRUN_ORG_ID", "VELRUN_PROJECT_ID", "VELRUN_SUITE_ID"]
    missing = [n for n in need if not env.get(n, "").strip()]
    if missing:
        raise Refused("missing settings: " + ", ".join(missing))
    return {
        "base": env["VELRUN_URL"].strip().rstrip("/"),
        "pat": env["VELRUN_PAT"].strip(),
        "org": env["VELRUN_ORG_ID"].strip(),
        "project": env["VELRUN_PROJECT_ID"].strip(),
        "suite": env["VELRUN_SUITE_ID"].strip(),
        "environment": env.get("VELRUN_ENVIRONMENT_ID", "").strip(),
        "timeout_s": float(env.get("VELRUN_TIMEOUT_MIN") or 30) * 60,
        "poll_s": float(env.get("VELRUN_POLL_SEC") or 10),
        "out": Path(env.get("OUT_DIR") or "results"),
    }


def summarise(detail):
    run = detail.get("run", {})
    tiles = detail.get("tiles", {})
    rows = []
    for g in detail.get("groups", []):
        for r in g.get("results", []):
            rows.append({"story": g.get("story_key", "?"), "tc_id": r.get("tc_id"),
                         "title": r.get("title", ""), "verdict": r.get("verdict"),
                         "duration_s": r.get("duration_s"), "has_report": bool(r.get("report"))})
    bad = tiles.get("failed", 0) + tiles.get("blocked", 0)
    passed = run.get("status") == "passed" and bad == 0
    return run, tiles, rows, passed


def markdown(run, tiles, rows, passed, base):
    icon = "✅" if passed else "❌"
    lines = [f"## {icon} VELRUN suite: {'PASS' if passed else 'FAIL'}  ({run.get('label', '')})", "",
             "| Passed | Failed | Blocked | Skipped |", "|---|---|---|---|",
             f"| {tiles.get('passed', 0)} | {tiles.get('failed', 0)} | "
             f"{tiles.get('blocked', 0)} | {tiles.get('skipped', 0)} |", "",
             "| Test case | Title | Result |", "|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['tc_id']} | {r['title']} | {r['verdict']} |")
    lines += ["", "Reports are in the **velrun-results** artifact of this run."]
    return "\n".join(lines) + "\n"


def main(env=None, log=print):
    env = os.environ if env is None else env
    try:
        s = settings(env)
        api = f"{s['base']}/api"
        proj = f"{api}/orgs/{s['org']}/projects/{s['project']}"

        log("Signing in to VELRUN ...")
        session = call("POST", f"{api}/auth/pat", body={"token": s["pat"]}, retries=2)
        token = session["access_token"]
        if env is os.environ and os.environ.get("GITHUB_ACTIONS"):
            print(f"::add-mask::{token}")

        log("Starting the suite ...")
        body = {"environment_id": s["environment"]} if s["environment"] else {}
        started = call("POST", f"{proj}/suites/{s['suite']}/run", token, body)
        run_no = (started.get("run") or {}).get("run_no")
        if run_no is None:
            raise Refused("the platform did not return a run number")
        log(f"Run R-{run_no} started. Waiting (limit {s['timeout_s'] / 60:.0f} min) ...")

        deadline = time.monotonic() + s["timeout_s"]
        last = None
        while True:
            detail = call("GET", f"{proj}/runs/{run_no}", token, retries=3)
            run, tiles, rows, passed = summarise(detail)
            state = (run.get("status"), json.dumps(tiles, sort_keys=True))
            if state != last:
                log(f"  status={run.get('status')}  passed={tiles.get('passed', 0)} "
                    f"failed={tiles.get('failed', 0)} blocked={tiles.get('blocked', 0)}")
                last = state
            if run.get("status") != "running":
                break
            if time.monotonic() > deadline:
                raise Refused(f"timed out waiting for R-{run_no}; it may still be running on the platform")
            time.sleep(s["poll_s"])

        out = s["out"]
        (out / "reports").mkdir(parents=True, exist_ok=True)
        for g in detail.get("groups", []):
            for r in g.get("results", []):
                if not r.get("report"):
                    continue
                path = (f"{proj}/runs/{run_no}/results/{urllib.parse.quote(g['story_key'])}/"
                        f"{urllib.parse.quote(r['tc_id'])}/report?download=true")
                try:
                    html = call("GET", path, token, raw=True, retries=2)
                    (out / "reports" / f"R{run_no}_{g['story_key']}_{r['tc_id']}.html").write_bytes(html)
                except Refused as e:
                    log(f"  could not download the report of {r['tc_id']}: {e}")
        (out / "summary.json").write_text(json.dumps(
            {"run_no": run_no, "status": run.get("status"), "passed": passed,
             "tiles": tiles, "results": rows}, indent=2))
        md = markdown(run, tiles, rows, passed, s["base"])
        (out / "summary.md").write_text(md)
        if env.get("GITHUB_STEP_SUMMARY"):
            with open(env["GITHUB_STEP_SUMMARY"], "a") as f:
                f.write(md)
        if env.get("GITHUB_OUTPUT"):
            with open(env["GITHUB_OUTPUT"], "a") as f:
                f.write(f"verdict={'pass' if passed else 'fail'}\nrun_no={run_no}\n")
        log("RESULT: " + ("PASS" if passed else f"FAIL (status {run.get('status')})"))
        return OK if passed else FAILED
    except Refused as e:
        log(f"ERROR: {e}")
        return COULD_NOT_RUN


if __name__ == "__main__":
    sys.exit(main())
