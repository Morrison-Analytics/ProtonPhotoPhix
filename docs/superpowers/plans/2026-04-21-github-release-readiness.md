# GitHub Release Readiness Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Turn this Proton Drive media downloader into a clean, cross-platform, well-documented open-source project that builds, tests, and installs cleanly before it is published to GitHub.

**Architecture:** Replace the current flat, monolithic layout with a small package that separates CLI setup, runtime configuration, browser/page actions, download orchestration, and progress/state helpers. Treat packaging, test automation, repository hygiene, and user-facing documentation as first-class deliverables alongside the code refactor.

**Tech Stack:** Python 3.10+, Selenium, unittest or pytest, setuptools, uv, GitHub Actions

---

### Task 1: Clean the repository surface and fix packaging

**Files:**
- Create: `src/proton_drive_photos_downloader/__init__.py`
- Create: `src/proton_drive_photos_downloader/__main__.py`
- Modify: `pyproject.toml`
- Modify: `.gitignore`
- Modify: `README.md`

- [ ] **Step 1: Move the public runtime code into `src/proton_drive_photos_downloader/`**
- [ ] **Step 2: Update `pyproject.toml` to use explicit package discovery instead of flat-layout auto-discovery**
- [ ] **Step 3: Remove personal/generated artifacts from the publishable repo shape and tighten `.gitignore` for `dist/`, `unzipped/`, log files, and local exports**
- [ ] **Step 4: Run `uv build` and verify both sdist and wheel build successfully**

### Task 2: Replace global mutable paths with explicit runtime configuration

**Files:**
- Create: `src/proton_drive_photos_downloader/config.py`
- Create: `src/proton_drive_photos_downloader/progress.py`
- Modify: `src/proton_drive_photos_downloader/__main__.py`
- Modify: `src/proton_drive_photos_downloader/cli.py`
- Test: `tests/test_config.py`
- Test: `tests/test_progress.py`

- [ ] **Step 1: Introduce a small config object for output paths, timeouts, and Chrome mode instead of module-level mutable globals**
- [ ] **Step 2: Move CSV read/write helpers into `progress.py` and make them operate only on injected paths**
- [ ] **Step 3: Update the downloader class to accept config/paths explicitly in its constructor**
- [ ] **Step 4: Add unit tests for path resolution, progress CSV creation, resume loading, and timestamped writes**

### Task 3: Split browser automation from pipeline orchestration

**Files:**
- Create: `src/proton_drive_photos_downloader/browser.py`
- Create: `src/proton_drive_photos_downloader/page_scripts.py`
- Create: `src/proton_drive_photos_downloader/pipeline.py`
- Modify: `src/proton_drive_photos_downloader/cli.py`
- Test: `tests/test_pipeline_download_flow.py`
- Test: `tests/test_browser_navigation.py`

- [ ] **Step 1: Move injected JavaScript constants and page-query helpers into `page_scripts.py`**
- [ ] **Step 2: Move browser session setup and DOM interaction methods into `browser.py`**
- [ ] **Step 3: Keep month traversal and download sequencing in `pipeline.py` with narrow interfaces**
- [ ] **Step 4: Remove dead or half-finished helpers during the split and rerun the focused test suite**

### Task 4: Decide the public status of the unzip helper and make it portable

**Files:**
- Create: `src/proton_drive_photos_downloader/unzip_cli.py`
- Modify: `unzip_all.py`
- Modify: `README.md`
- Test: `tests/test_unzip_cli.py`

- [ ] **Step 1: Decide whether unzip support is part of the public CLI or an optional helper script**
- [ ] **Step 2: Replace the hard-coded Windows base path with CLI arguments such as `--input-dir` and `--output-dir`**
- [ ] **Step 3: Reuse the main project's logging/path helpers instead of ad hoc filesystem constants**
- [ ] **Step 4: Add tests for extraction destination selection, skip behavior, and error reporting**

### Task 5: Expand the automated validation surface

**Files:**
- Create: `tests/test_progress.py`
- Create: `tests/test_download_detection.py`
- Create: `tests/test_cli.py`
- Create: `tests/test_error_paths.py`
- Modify: `tests/test_pipeline_download_flow.py`
- Create: `docs/manual-verification.md`

- [ ] **Step 1: Cover pure helpers such as month parsing, zip naming, snapshot detection, and progress persistence**
- [ ] **Step 2: Add failure-path tests for missing month anchors, zero-item months, transfer errors, and startup failures**
- [ ] **Step 3: Add CLI smoke tests for `--fresh`, attach mode, `--output-dir`, and logging configuration**
- [ ] **Step 4: Write a short manual verification checklist for a real Proton Drive run on desktop**

### Task 6: Rewrite the README for public release

**Files:**
- Modify: `README.md`
- Create: `docs/architecture.md`
- Create: `docs/troubleshooting.md`

- [ ] **Step 1: Rewrite the opening to explain the problem, the tool's scope, and the safety model in plain language**
- [ ] **Step 2: Add separate install and setup instructions for Windows, macOS, and Linux**
- [ ] **Step 3: Document both Chrome launch modes, expected prompts, resume behavior, output files, and common failure modes**
- [ ] **Step 4: Add contributor/development setup, test commands, and a frank limitations section**

### Task 7: Add continuous validation for GitHub publication

**Files:**
- Create: `.github/workflows/ci.yml`
- Create: `docs/release-checklist.md`
- Modify: `README.md`

- [ ] **Step 1: Add a GitHub Actions matrix for Windows, macOS, and Linux**
- [ ] **Step 2: Run unit tests plus `uv build` in CI so packaging regressions are caught automatically**
- [ ] **Step 3: Add a lightweight release checklist covering clean tree, docs, tests, build, and manual Proton verification**
- [ ] **Step 4: Add status badges or a short verification section to the README once CI is in place**
