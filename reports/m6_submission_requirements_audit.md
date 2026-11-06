# M6 Submission Requirements Audit

Audit date: 2026-09-13

Official source: `2026_UN_Data_Marathon_China_Handbook.pdf`

## Result

HeatSafe 2030 satisfies the implemented-work requirements, but it is not yet a
final competition submission. The remaining external deliverables are the
public URL, approved presentation video, signed commitment form, and numeric
team ID used in the final ZIP filename.

| Requirement | Status | Evidence or remaining action |
|---|---|---|
| Solution PPT | PASS | Frozen 20-slide PPT, 20/20 notes, PowerPoint render and 20-page PDF |
| Dataset name, source institution and public access method in PPT | PASS | Slide 6 lists all three fields for WorldPop, Landsat 9, Sentinel-2, ERA5-Land, WHO and UN-Habitat |
| PPT explanation video, no more than 10 minutes | MISSING | Produce final 8:30-9:30 MP4 after the public URL is stable |
| Source code and dependency information, or accessible Agent link | PASS_REHEARSAL | Clean source snapshot and environment documentation exist; public link still pending |
| Public-data-only compliance | PASS | `docs/PUBLIC_DATA_SOURCES.md` plus frozen provenance records |
| Signed commitment form scan | MISSING | Team members must complete and hand-sign handbook Appendix 2 |
| No participant institution or personal information in PPT/video | PPT_PASS_VIDEO_PENDING | PPT slide text contains no email or personal identity; video does not yet exist |
| One ZIP named `数字标识码-团队名称-参赛作品名称.zip` | REHEARSAL_PASS | Placeholder ZIP validates structure; rename only after numeric ID and real deliverables exist |

Submission deadline in the handbook is 2026-10-10 18:00. The destination is
`rcisg@zhejianglab.com`.

## Delivery Strategy

GitHub should remain the private source-of-truth repository. Judges should not
need to clone it. Freeze a reviewed commit/tag, generate the clean source
snapshot, and deliver both the ZIP and public Agent URL. The source snapshot
must not include Git history, real environment files, dependencies, caches, or
raw large rasters.

The handbook says source/dependencies or an accessible Agent link. HeatSafe is
prepared to provide both, which is stronger for implementation-potential review.

## Video Timing

The content rule says the video must not exceed 10 minutes, while the scoring
table penalizes videos shorter than 8 minutes or longer than 12 minutes. The
safe target is 8:30-9:30.

## Current Gate

`READY_FOR_COMPETITION_SUBMISSION = NO`

Reason: public deployment, real video, signed commitment form, and numeric team
ID are not available yet.
