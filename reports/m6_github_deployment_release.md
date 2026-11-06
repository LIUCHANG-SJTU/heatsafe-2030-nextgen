# M6.7 Private GitHub Deployment Release

Status: PASS. Source-control release only; no Render resources were created.

| Field | Verified result |
|---|---|
| GitHub account | LIUCHANG-SJTU |
| Repository | https://github.com/LIUCHANG-SJTU/heatsafe-2030-deploy |
| Visibility | PRIVATE |
| Default / only branch | main |
| Local and remote main SHA | c6856e43463f245e38b857470b0f3c6466a4c2cd |
| Remote SHA match | PASS |
| Tag | competition-deploy-v1 (lightweight, per latest instruction) |
| Local and remote tag target | c6856e43463f245e38b857470b0f3c6466a4c2cd |
| Tag SHA match | PASS |
| Secret pattern hits | 0 |
| Remote prohibited files | 0 |
| Remote tree | 203 files, required runtime paths present, not truncated |
| Local commits | 1, unchanged frozen release |
| Tracked worktree | CLEAN |
| Force push / history rewrite | NO / NO |
| Render deployment / public URL | NO / null |
| Ready for Render connection | YES |

## Frozen science

JSON SHA256:
`85a568dc55c14288e9173d42815b4501369093ceda85ceb6edb47fa3e57632da`

GeoJSON SHA256:
`7afb32b7a666cf7020576309c245822e3723085f7b36a83a9433146296ccb8ec`

Both worktree hashes match the required frozen values. The verified remote
commit is identical to the local frozen commit.

## Deployment-specific delta

The deployment repository already includes MapLibre 6.9.0 and the corresponding
namespace import / MapLayerMouseEvent TypeScript adaptation from M6.6. Its
previous 32/32 frontend tests, build, and HTTP smoke were not rerun as a new
benchmark in M6.7. Do not overwrite the deployment snapshot from the older
research frontend.

## Scope and security

Only these two reports were added to the original competition workspace in this
phase. Its existing legitimate changes were preserved. The post-commit local
deployment audit records were not added to or amended into the frozen commit.

The new private repository was created explicitly under LIUCHANG-SJTU, with no
remote initialization files. Only main and competition-deploy-v1 were pushed.
GitHub REST API verified private visibility, main SHA, tag SHA, branch list,
and the recursive remote tree. A transient TLS failure during the first tag
push was resolved with a normal retry; no force push was used.

No Render, Cloudflare, API-key configuration, video, PPT, science, or business
logic changes were made. Public deployment remains unexecuted.
