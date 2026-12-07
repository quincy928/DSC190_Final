# Project rules

- Never commit `.env` or any real credentials. Credentials come only from environment variables.
- Code in `clean/` must never import from `platforms/`.
- Every platform adapter implements the `Platform` protocol in `platforms/base.py`.
- Tests run against the fake backend only.
- `onboard run` is a dry run by default. Accounts are only created with `--commit`.
- Commit after each working step with a descriptive message. Never squash.
- Use `uv run` for everything (`uv run pytest`, `uv run onboard ...`).
