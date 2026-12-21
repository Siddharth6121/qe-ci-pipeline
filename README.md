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

## Use it on another project or on real test cases

No code change is needed. Only the settings change.

1. **In VELRUN**, for the real project: connect the source and sync. Approve the real test cases and press ⚡ on each, so each has a script. Make a **suite** of them (for example "Regression"). Set the environment's URL and add a test account that can sign in to the real application.
2. **Find the ids.** Sign in and call `GET /api/me/orgs`, then the project list, then `GET /api/orgs/{org}/projects/{project}/suites` and `.../environments`. The ids are also in the page addresses in VELRUN.
3. **In GitHub**, change the variables `VELRUN_ORG_ID`, `VELRUN_PROJECT_ID`, `VELRUN_SUITE_ID` and `VELRUN_ENVIRONMENT_ID` (Settings → Secrets and variables → Actions). Update `VELRUN_PAT` if another user runs it.
4. **Open a PR** and check the result. To run a different suite or environment once, use *Run workflow* and fill in the two inputs.
5. **To use a different platform address**, set `VELRUN_URL`.
6. **For several suites** (for example a smoke suite on PRs and a full regression before UAT), copy the workflow, give each copy its own `VELRUN_SUITE_ID` variable name, and choose its triggers.

Before going live also: make the *VELRUN suite* check required on `main` so a failure blocks the merge, replace the placeholder steps in `deploy-uat` with the real deploy, add reviewers to the `uat` environment, and use a dedicated CI user with a short-lived token.

## Exit codes of `scripts/velrun_run.py`
`0` every test passed · `1` a test failed or was blocked · `2` could not run (sign-in refused,
wrong ids, timeout, platform error).

## Tests
`python -m unittest discover -s scripts/tests` runs the client against a local fake of the VELRUN API.
