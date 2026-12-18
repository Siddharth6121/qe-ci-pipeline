# QE CI sample: regression suite on GitHub Actions

A sample Playwright (TypeScript) suite that runs through a GitHub Actions pipeline.
The suite targets the public demo shop https://www.saucedemo.com.

## How it works
| Event | What happens |
|---|---|
| Pull request to `main` | Regression suite runs; result is a pass/fail check and a PR comment |
| Merge to `main` | Suite runs again; if green, the (placeholder) UAT deploy job starts |
| Manual run | Actions tab → *Regression suite* → *Run workflow*; pick `smoke`, `regression` or `all` and optionally a different app URL |

The deploy job has `needs: regression`, so a failing test stops the promotion.
To make the PR check **block merging**: Settings → Branches → add a rule for `main` →
*Require status checks to pass* → select **Regression tests**.

## Adding or changing a test
1. Add or edit a file in `tests/` and tag the test `@smoke` and/or `@regression`.
2. Commit it on a branch and open a pull request.
3. The pipeline runs it and reports the result on the PR.

## Configuration (no secrets in code)
| Name | Where | Purpose |
|---|---|---|
| `BASE_URL` | repo *Variable* | App under test (default: saucedemo) |
| `APP_USER`, `APP_PASSWORD` | repo *Secrets* | Test login (default: public demo user) |

## Results
Each run uploads the **playwright-report** artifact (HTML report, JUnit XML, JSON, plus
traces, screenshots and videos for failures) and writes a pass/fail table to the run summary.

## Run locally
```
npm ci && npx playwright install chromium
npm run test:smoke      # or test:regression / test
npx playwright show-report
```
