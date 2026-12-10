# SentinelAI submission readiness

**Verification date:** 4 December 2026  
**Verified source branch:** `vercel-neon-deployment`  
**Verified commit:** `df08bc11cf4c0ba4651784f3791fc001b4e535f8`

## Verified engineering checks

| Check | Evidence | Result |
|---|---|---|
| Django backend suite | GitHub Actions run 251, 33 tests | Passed |
| ML pipeline suite | GitHub Actions run 251, 43 tests | Passed |
| React production build | GitHub Actions run 251 | Passed |
| Django system checks | GitHub Actions run 251 | Passed |
| Django production security checks | GitHub Actions run 251 | Passed |
| Migration drift check | GitHub Actions run 251 | Passed |
| Neon migrations | Production migration workflow run 6 | Passed |
| Production database connectivity | Public `/api/health/` smoke check | Passed |
| Public login page | Browser smoke check | Passed |
| Unauthenticated overview access | `/api/overview/` returned 403 | Expected access control |

CI run: https://github.com/Moana-star/SentinelAI/actions/runs/47329732246  
Migration run: https://github.com/Moana-star/SentinelAI/actions/runs/47335958927

## Deployment endpoint

The current branch deployment is publicly reachable at:

https://sentinelai-platform-preview.vercel.app

The project domain was assigned to the successful deployment built from the verified commit. The deployment's API health endpoint returned:

```json
{
  "status": "ok",
  "service": "SentinelAI API",
  "database": "connected"
}
```

The separate, unique preview deployment URL is protected by Vercel SSO. Use the project domain above for the public examiner login page. The older `https://sentinelai-platform-preview-jkdj8bpki-naom6083-2980.vercel.app` domain belongs to a separate Vercel project and is not the verified API deployment.

## Remaining blockers — do not represent these as complete

1. **Initial administrator provisioning:** the Neon database currently contains zero users and zero role groups. The bootstrap workflow is provided separately; add the three administrator secrets to the GitHub environment and run it once.
2. **Authenticated end-to-end test:** sign in with the provisioned administrator, then verify dashboard counts, dataset registration, approval gate, worker queue, alert review, investigation workflow, and audit history.
3. **Real benchmark data:** the database currently contains zero datasets, detection runs, and alerts. No CICIDS2017 or UNSW-NB15 CSV was found in the connected conversation/library files.
4. **Research results:** no real-dataset experiment, independent-dataset evaluation, or controlled latency/throughput/memory benchmark has been completed. Do not report detection accuracy, F1, false-positive reduction, or resource-efficiency claims as achieved.
5. **Pull request integration:** PR #3 is still open and GitHub reports it is not mergeable. The head branch is 60 commits ahead and one commit behind `main`; the production migration workflow file differs between the branches. Resolve and re-run CI before merging.
6. **Production project alignment:** the separate `sentinelai` Vercel project has a failed build because its root directory is `frontend/` while the repository-level build command expects the repository root. Its current production environment also does not have the complete Neon/Django configuration. Do not point the primary production domain at this project until it is aligned and verified.

## Research scope and limitations

SentinelAI is an offline, labelled network-flow dataset analysis and analyst decision-support platform. It is not a live packet-capture sensor and does not automatically block traffic. Synthetic fixtures in CI verify software behaviour only; they are not benchmark findings.

**Submission position:** the code and CI checks are in good shape, and a public login/API deployment is verified. The project is not yet a completed empirical research submission until administrator access, authenticated workflow testing, real dataset admission, and reproducible benchmark results are completed.
