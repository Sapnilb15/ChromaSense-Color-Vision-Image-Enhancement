# Version control

**Who this is for:** the course instructor and reviewers who want to see how the team managed changes.
**Purpose:** describe the git workflow and show the project history.

## Workflow

- **Tool:** git, hosted on GitHub.
- **One branch per piece of work.** Each feature or refactor is done on its own branch (`refactorForSRS`, `feature/frontend-redesign`, `dev`).
- **One commit per task.** On `refactorForSRS`, each implementation increment from `dev/prompts/` is one commit (`Increment 01` to `Increment 22`), and its status is recorded in `dev/prompts/tracking.md`.
- **Merge only after the tests pass.** Work reaches `main` through a pull request. CI (`.github/workflows/ci.yml`) runs Ruff, import-linter, and every test suite on each pull request, and the branch is merged only when they pass.
- **Releases follow the SRS.** When the SRS changed, the team tagged a release and rebuilt against the new SRS.

## Releases

| Tag | Date | What it is |
| --- | --- | --- |
| `v0.5` | 2026-11-19 | ChromaSense 0.5 |
| `v1.0` | 2026-11-20 | ChromaSense 1.0 (pre-release) |

Release 0.5 was built against the first SRS. Release 1.0 was rebuilt against the November 2026 SRS; the 0.5 code is kept only in the `v0.5` tag.

## Pull requests

| PR | Branch | Merged |
| --- | --- | --- |
| #1 Refactor for srs | `refactorForSRS` | 2026-11-21 |
| #2 Feature/frontend redesign | `feature/frontend-redesign` | 2026-11-22 |

## History

Generated with `git log --graph --date=short --format='%h %ad %an%d %s' --all`.

```text
* 38227c3 2026-11-24 cmm519 (origin/main, origin/HEAD, main) Update SRS by removing instructions and source
*   d83e7fd 2026-11-21 Shivendra Bhagat Merge pull request #2 from Sapnilb15/feature/frontend-redesign
|\  
| * 259ecfa 2026-11-21 sh1vendra (origin/feature/frontend-redesign) cover comparison workflows and recovery across browsers
| * b52a565 2026-11-21 sh1vendra refine comparison labels and session recovery
| * ab77ff3 2026-11-21 sh1vendra make comparison results easier to read and reach
| * 3e8aa86 2026-11-21 sh1vendra document the new workspace controls
| * 0aea1aa 2026-11-21 sh1vendra redesign the image enhancement workspace
| * 20d6048 2026-11-21 sh1vendra ignore macos folder metadata
|/  
*   31bbe92 2026-11-20 cmm519 Merge pull request #1 from Sapnilb15/refactorForSRS
|\  
| * ea4ae39 2026-11-19 Corbin (origin/refactorForSRS) Increment 22: intent-driven UI tests (yellow)
| * 796e9c5 2026-11-19 Corbin Measure ChartQA bars by their rendered fill color
| * 70faa00 2026-11-19 Corbin Increment 21: professional documentation
| * ff4b2d3 2026-11-19 Corbin Add SRS-NFR-008 to the user files
| * cb986c3 2026-11-19 Corbin (tag: v1.0) Drop the manual screen reader walkthrough
| * edf139d 2026-11-19 Corbin Increment 20: documentation and diagrams
| * 9d49218 2026-11-19 Corbin Increment 19: processing time
| * 852213d 2026-11-19 Corbin Increment 18: accessibility, layout, and interface copy
| * 6ca502d 2026-11-19 Corbin Increment 17: profile, comparison, and download
| * 5d1114c 2026-11-19 Corbin Increment 16: page, upload, and status messages
| * 8711e37 2026-11-19 Corbin Increment 15: server and HTTP API
| * caed1ff 2026-11-19 Corbin Increment 14: session storage and cleanup
| * 5f1faa1 2026-11-19 Corbin Increment 13: view and export use cases
| * 5450ec0 2026-11-19 Corbin Increment 12: enhance use case and outcome policy
| * ea9cda4 2026-11-19 Corbin Increment 11: Application Core and the upload use case
| * 560812f 2026-11-19 Corbin Increment 10: acceptance evaluation (yellow)
| * 35f922d 2026-11-19 Corbin Increment 09: separation check (filter 5)
| * c10eec9 2026-11-19 Corbin Increment 08: targeted enhancement (filter 4)
| * a8edd73 2026-11-19 Corbin Increment 07: confusion detection (filter 3)
| * 72fa16a 2026-11-19 Corbin Restructure tracking.md for reading
| * ca77658 2026-11-19 Corbin Increment 06: palette extraction (filter 2)
| * a372171 2026-11-19 Corbin Remove placeholder next to the Machado data
| * 3dd4dc8 2026-11-19 Corbin Track the engine data folders
| * 5d54863 2026-11-19 Corbin Increment 05: image decode and validation (filter 1)
| * bfe3378 2026-11-19 Corbin Increment 04: color rules
| * 36aceef 2026-11-19 Corbin Increment 03: quality gates
| * 4372f2d 2026-11-19 Corbin Increment 02: Docker and dependencies
| * b1f0481 2026-11-19 Corbin Increment 01: project skeleton
| * 5444e24 2026-11-19 Corbin Replace Archive folder with the v0.5 release tag
| * 3223b98 2026-11-19 Corbin Restructure repo for the November 2026 SRS
|/  
| * e48fbe0 2026-11-19 Sapnilb15 (origin/dev) Make image upload retryable and verify the enhancement workflow
|/  
* ead1f93 2026-11-19 Sapnilb15 (tag: v0.5) Document ChromaSense scope and team ownership
* 598e97a 2026-11-19 cmm519 Delete .DS_Store
* f303959 2026-11-19 corbin copper transfer
* 88ca85b 2026-11-18 Sapnil Basnet Initial commit
```
