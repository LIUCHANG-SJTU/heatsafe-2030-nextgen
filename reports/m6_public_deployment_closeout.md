# M6 Public Deployment and Submission Closeout

## Outcome

The HeatSafe application is production-packaged and locally verified as one
stateless origin. A real public URL has not been deployed because this workspace
contains no container runtime, Cloudflare tooling, hosting target, domain
configuration, or deployment credentials.

`PUBLIC_URL = NOT_DEPLOYED`

`DEPLOYMENT_STATUS = LOCAL_PRODUCTION_READY_PUBLIC_HOST_PENDING`

## Production Boundary

- One multi-stage Dockerfile builds the React/Vite frontend and FastAPI backend.
- FastAPI serves the frontend and `/api/v1/...` from the same origin.
- Frozen processed data and provenance are copied read-only into the image.
- The GLM key remains server-side and is optional; no-key mode uses the existing deterministic grounded fallback.
- No CORS middleware is required for the recommended same-origin deployment.
- No database is required.

The current tested grid route is `/api/v1/demo/grids`; `/api/v1/grids` does not
exist and was not fabricated as an alias.

## Verification

| Check | Result |
|---|---|
| Backend tests | 425 passed, 4 live acquisition tests deselected |
| Frontend tests | 32 passed |
| Frontend production build | PASS |
| Existing offline Agent evaluation | 50/50 |
| Provider failure deterministic fallback | PASS |
| Production HTTP homepage and health | PASS |
| Demo and 400-grid API | PASS |
| Chinese and English Agent fallback | PASS |
| Compare, action and intervention-effect refusal | PASS |
| SSE stream | PASS |
| PowerPoint render / notes / PDF | 20 / 20 / 20 |
| PPT out-of-bounds shapes | 0 |
| Submission snapshot secret audit | PASS |

The Docker image itself was not built because Docker/Podman is unavailable in
this environment. The remaining container-runtime risk must be closed on the
selected host or a machine with Docker before publishing the URL.

## Frozen Science

- JSON: `85a568dc55c14288e9173d42815b4501369093ceda85ceb6edb47fa3e57632da`
- GeoJSON: `7afb32b7a666cf7020576309c245822e3723085f7b36a83a9433146296ccb8ec`

No new benchmark was introduced. The existing offline evaluation was rerun as a
regression; historical unseen-language holdout remains `12/18`.

## Submission Rehearsal

- Directory: `submission/`
- ZIP: `reports/PLACEHOLDER_ID-热韧智行-HeatSafe2030.zip`
- ZIP SHA-256: `e9b279b6d3db2fa2814ca02413acb2bf0e13d350768b4f8f1920ce7fb2afe4be`
- ZIP size: 8.62 MB
- ZIP files: 897

This rehearsal is intentionally not final. It contains placeholders for the
video, public URL and signed form, and still uses a placeholder numeric ID.

## Release Gates

- `DATABASE_REQUIRED = NO`
- `SOURCE_PACKAGE_READY = YES_REHEARSAL`
- `ENVIRONMENT_DOCUMENTATION_READY = YES`
- `PPT_DATA_SOURCE_COMPLIANCE = PASS`
- `SECRET_AUDIT = PASS`
- `READY_FOR_VIDEO = NO_WAIT_FOR_PUBLIC_URL`
- `READY_FOR_FINAL_ZIP = NO`
- `READY_FOR_COMPETITION_SUBMISSION = NO`
