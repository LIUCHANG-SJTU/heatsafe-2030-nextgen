# Competition Source Packaging

Create source archives with:

```bash
./scripts/package_competition_source.sh /tmp/heatsafe-2030-competition-source.tar.gz
```

The script refuses to write inside the repository and excludes all environment files (including examples), virtual environments, caches, frontend dependencies/build output, nested archives, and large raw/manual raster inputs. It keeps the processed analysis artifacts needed by the application. Distribute `.env.example` separately only when deployment documentation requires it.

Before sharing an archive, list its contents and confirm that it contains no `.env`, API key, cache, or generated dependency directory. If a real environment file was previously committed or shared outside a trusted local workflow, rotate the affected key.

For the complete competition rehearsal package, use:

```bash
.venv/bin/python scripts/build_submission_rehearsal.py
```

That generator uses a source whitelist, includes only sanitized `.env.example`
files, runs a credential-pattern audit, and creates the explicitly non-final
`reports/PLACEHOLDER_ID-热韧智行-HeatSafe2030.zip`. Replace the numeric ID,
video placeholder, access-link placeholder and commitment-form placeholder only
after those real materials have been verified.
