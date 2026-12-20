# qe-ci-pipeline: run VELRUN test suites from GitHub Actions

A GitHub Actions workflow that triggers a test suite on the **VELRUN** QE platform,
waits for it, and reports pass/fail. A failure stops the promotion to UAT / production.

```
pull request / merge / manual run
        │
        ▼
GitHub Actions ──sign in──► VELRUN (demo.velrun.ai) ──► runs the suite
        │◄──────── pass / fail + HTML reports ─────────┘
        ▼
 PR check + comment · run summary · "velrun-results" artifact · gate before UAT deploy
```

## What runs when
| Event | Result |
|---|---|
| Pull request to `main` | Suite runs; the check goes green or red and a summary is commented on the PR |
| Merge to `main` | Suite runs again; the `deploy-uat` job starts only if it passed |
| Manual | Actions → *VELRUN regression* → *Run workflow* (optionally pick another suite or environment) |

To **block merging** on a failure: Settings → Branches → rule for `main` → *Require status checks* → **VELRUN suite**.
For a **human approval** before the UAT deploy: Settings → Environments → `uat` → *Required reviewers*.

## One-time setup
| Kind | Name | Value |
|---|---|---|
| Secret | `VELRUN_PAT` | Azure DevOps personal access token of a user registered on VELRUN |
| Variable | `VELRUN_ORG_ID` | organization id on the platform |
| Variable | `VELRUN_PROJECT_ID` | project id |
| Variable | `VELRUN_SUITE_ID` | the suite to run |
| Variable (optional) | `VELRUN_ENVIRONMENT_ID` | environment to run on (default: the suite's own) |
| Variable (optional) | `VELRUN_URL` | default `https://demo.velrun.ai` |

Until the three required variables are set, the suite job is **skipped** (the repo stays green).

## Exit codes of `scripts/velrun_run.py`
`0` every test passed · `1` a test failed or was blocked · `2` could not run (sign-in refused,
wrong ids, timeout, platform error).

## Tests
`python -m unittest discover -s scripts/tests` runs the client against a local fake of the VELRUN API.

## Demo
This line was added in a pull request to show the VELRUN suite running from the pipeline.
