# Pipelined Proton Downloads Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Overlap month selection with the currently running Proton download so the next month is preselected before the prior ZIP finishes.

**Architecture:** Refactor the single-month download flow into smaller lifecycle methods for prepare, trigger, start-confirmation, completion wait, and finalize. Add a pipeline coordinator in `run()` that keeps at most one active transfer and one preselected month while preserving current failure handling.

**Tech Stack:** Python, Selenium, unittest/pytest-compatible tests

---

### Task 1: Add a regression test for pipelined orchestration

**Files:**
- Create: `tests/test_pipeline_download_flow.py`
- Modify: `proton_photos_downloader.py`

- [ ] **Step 1: Write the failing test**
- [ ] **Step 2: Run the test to verify it fails**
- [ ] **Step 3: Implement minimal orchestration changes**
- [ ] **Step 4: Run the focused test to verify it passes**

### Task 2: Refactor the downloader flow into pipeline stages

**Files:**
- Modify: `proton_photos_downloader.py`
- Test: `tests/test_pipeline_download_flow.py`

- [ ] **Step 1: Extract month preparation and download trigger helpers**
- [ ] **Step 2: Add "download started" confirmation before deselection**
- [ ] **Step 3: Add coordinator that preselects the next month during the current transfer**
- [ ] **Step 4: Preserve CSV/error handling and rerun tests**
