# Security Policy

## Reporting a Vulnerability

Please report security issues or suspected credential exposure privately via GitHub Security Advisories instead of opening a public issue.

## Secret Handling

- Never commit API keys, `.dev.vars`, or `.env` files to source control.
- Production LLM credentials are stored exclusively as encrypted Cloudflare Worker Secrets (`wrangler secret put`).
- The public web client contains zero LLM keys and never calls model providers directly.
