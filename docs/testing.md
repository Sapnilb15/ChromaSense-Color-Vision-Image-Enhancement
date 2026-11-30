# Testing

**Who this is for:** the course instructor, reviewers, and team members presenting how ChromaSense was verified.
**Purpose:** list the kinds of testing the project uses, what each kind checks, and where the tests live.

All tests use pytest. CI (`.github/workflows/ci.yml`) runs lint, format, dependency rules, and every test suite on each pull request and on each push to `main`. A branch is merged only after these checks pass.

## Summary

| Kind | What it proves | Where | Tests |
| --- | --- | --- | --- |
| Data testing | The code gives the right numbers on published reference data and on hand-made fixture files | `src/color_engine/tests/rules/`, `src/color_engine/tests/pipeline/test_filter_1_decode.py` | 20 rule tests, 16 decode tests |
| Pipeline (interface) testing | Each filter, use case, port, and endpoint keeps its contract when tested alone with plain data or fakes | `src/color_engine/tests/pipeline/`, `src/portal/tests/core/`, `storage/`, `web_api/` | 40 filter tests (filters 2 to 5), 71 portal tests |
| Acceptance testing | The finished app meets the SRS `must` rows as a user sees them | `src/color_engine/tests/acceptance/`, `src/portal/tests/browser/`, `src/portal/tests/performance/` | 2 acceptance, 36 browser, 2 timing |
| Static checks | Code style, docstrings, and the Clean Architecture dependency rule | `ruff`, `lint-imports` | run in CI |

Counts are the `def test_` functions, 187 in all, and each test is counted once (filter 1 tests count as data tests). Many of them are parametrized, so pytest runs more cases than this.

## 1. Data testing

These tests compare the engine with trusted outside data, and feed the decoder files that are wrong in known ways.

| Data | Test | Checks |
| --- | --- | --- |
| Sharma, Wu, and Dalal (2005) CIEDE2000 test pairs | `rules/test_distance.py::test_sharma_pairs` | Our CIEDE2000 distance matches the published values |
| DaltonLens Machado (2009) simulator, used only in tests | `rules/test_simulation.py::test_matches_daltonlens_within_one_percent` | Our protan and deutan simulation matches the reference within 1 percent |
| Machado (2009) matrices at severity steps of 0.1 | `rules/test_simulation.py::test_interpolates_linearly_between_table_steps` | Severity between table steps is interpolated linearly |
| sRGB and CIELAB reference values | `rules/test_color_spaces.py` | Round trips for every gray and the primaries; known white and black |
| Fixture files made by `tests/data/samples/make_samples.py` | `pipeline/test_filter_1_decode.py` | A truncated JPEG, a text file renamed as PNG, an over-12-megapixel PNG header, a Display P3 JPEG, an EXIF-rotated JPEG, an animated PNG, and 16-bit gray are each accepted or rejected with the right reason |
| Size limits at the edge | `test_exactly_ten_megabytes_is_not_too_large`, `test_exactly_12_megapixels_is_accepted` | The limits are inclusive and checked before pixels are decoded |

## 2. Pipeline (interface) testing

The pipeline is Pipe and Filter: each filter takes plain data and returns plain data, so each one is tested alone at its interface. The use cases are tested with fakes for every port, and the Web API is tested with fake use cases. No layer needs the layer outside it to be tested.

| Interface | Tests | Example checks |
| --- | --- | --- |
| Filter 1 `decode_1` → `DecodedImage1` | `test_filter_1_decode.py` (16) | PNG pixels are exact; content, not the file name, decides the type |
| Filter 2 `extract_palette_2` → `Palette2` | `test_filter_2_palette.py` (12) | Known colors found within 2 CIEDE2000; two runs give the same palette |
| Filter 3 `detect_confusion_3` → `ConfusionResult3` | `test_filter_3_confusion.py` (12) | Red–green is flagged and red–blue is not; the mask is exact; severity 0 flags nothing |
| Filter 4 `enhance_4` → `EnhancedImage4` | `test_filter_4_enhance.py` (10) | No pixel outside the mask changes; no banding on noisy photos; works on a hand-made `ConfusionResult3` without filters 2 and 3 |
| Filter 5 `check_separation_5` → `SeparationReport5` | `test_filter_5_separation.py` (6) | Improved pairs counted; newly confusable pairs reported |
| Use cases with fake ports | `portal/tests/core/` (30) | A profile change reuses the palette; a new upload discards the old result; idle sessions are purged |
| Storage port on a temporary folder | `portal/tests/storage/` (14) | Files stay in the session folder; deleting a session leaves nothing; unsafe session IDs are rejected |
| HTTP endpoints with fake use cases | `portal/tests/web_api/test_api.py` (19) | Bodies over 10 MB get 413 before the use case runs; each rejection maps to a status and message; no extra routes exist |
| Server wired for real | `portal/tests/web_api/test_server_integration.py` (4) | Full workflow, startup cleanup, background purge |

## 3. Acceptance testing

| SRS row | Test | How |
| --- | --- | --- |
| SRS-NFR-007: at least 80 percent of eligible pairs improve for each profile | `color_engine/tests/acceptance/test_separation_target.py` | Runs filters 2 to 5 on the held-out set and reports improved and eligible pairs by profile. See [acceptance-results.md](acceptance-results.md) |
| SRS-FR-001 to SRS-FR-011: the main workflow | `portal/tests/browser/test_upload_page.py`, `test_profile_compare_download.py`, `test_workspace.py` | Playwright drives a real browser: upload, reject bad files, choose a profile, compare, download the PNG, change the profile |
| SRS-NFR-002, SRS-NFR-003: keyboard and accessibility | `portal/tests/browser/test_accessibility.py` | The full workflow by keyboard with visible focus; axe checks in every state; no horizontal scroll at phone width |
| SRS-NFR-006: no medical claims | `test_accessibility.py`, `core/test_outcome_policy.py` | Page copy, scripts, and outcome messages are searched for diagnosis or perception claims |
| SRS-NFR-001: 30 seconds | `portal/tests/performance/test_processing_time.py` | A 12 megapixel image finishes within 30 seconds; a 20 megapixel image is rejected within 2 seconds |

### Open items

- **Held-out set:** `src/color_engine/tests/data/acceptance/labels.json` lists no images yet, so the 80 percent test is skipped with `held-out set not supplied`. The measurement itself is checked on development graphics by `test_measurement_on_development_graphics`.
- **Intent suite (SRS-FR-012):** `dev/prompts/tracking.md` records 96 of 96 intent runs passing in three browsers (increment 22), but the `src/portal/tests/browser/intents/` files are not in the repository. They need to be committed before the claim can be shown.

## How to run

```bash
docker compose run --rm dev pytest src/color_engine/tests --cov=color_engine --cov-fail-under=70
docker compose run --rm dev pytest src/portal/tests
docker build --target engine-test .   # engine tests with no web framework installed
docker compose run --rm dev lint-imports --config src/portal/pyproject.toml
```
