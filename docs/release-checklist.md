# Release Checklist

## Before Publishing

1. Run `uv run python -m unittest discover -s tests -v`
2. Run `uv build`
3. Work through [manual verification](manual-verification.md) on at least one real desktop session
4. Review [troubleshooting](troubleshooting.md) and README examples for accuracy
5. Confirm `.gitignore` excludes local media exports, logs, build artifacts, and internal planning files
6. Confirm no personal archives, logs, or machine-specific output paths are staged for commit

## Before The First Public Push

1. Create the actual GitHub repository
2. Add real repository URLs to `pyproject.toml` if desired
3. Enable the CI workflow
4. Push a clean branch and confirm the CI matrix passes on Windows, macOS, and Linux
