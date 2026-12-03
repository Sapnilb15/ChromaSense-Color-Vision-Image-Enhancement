# ChromaSense: how we built it: speaker notes

**Who this is for:** team members presenting the deck.

Slides: [slides.pdf](slides.pdf) (to present) and [slides.html](slides.html) (source, open in a browser).

## 1. ChromaSense

ChromaSense: upload a PNG or JPEG, pick protan or deutan and a severity, compare the enhanced image with the original, and download a PNG. This talk answers the professor’s questions: which design method we used, how we tested, and how we used version control. We start with the stack and the pipeline.

## 2. One container, all Python

Everything except the browser runs in one Docker container on port 9090, reachable on the local network. All pixel work happens on the server in Python; the browser does no color math. No database, no queue, no external services: uploaded images live in a per-session folder that is deleted when the session ends, after 30 idle minutes, or at restart.

## 3. Five filters, each taking and returning plain data

This is Pipe and Filter. No filter calls another; the Application Core use case decides the order. Filter 3 simulates the profile with Machado 2009 and flags a pair when it is at least 10 CIEDE2000 apart in the original but under 10 after simulation. Filter 4 changes only pixels in the mask, so everything else is identical in the exported PNG. In the release 0.5 evaluation, lightness separation removed 94.8 percent of confusable pairs, which is why we chose it over daltonization and hue rotation.

## 4. Clean Architecture, by Robert C. Martin

We used Clean Architecture from Uncle Bob, with Pipe and Filter inside the Color Engine. The rule is that source dependencies point inward. The Storage Adapter is called at run time by the core, but its code points inward because it implements a port, SessionImageStore, that the core owns. import-linter has four contracts that check this on every pull request. Because the core never imports FastAPI or the filesystem, its tests run with fakes, and the Color Engine tests run in a Docker stage with no web framework installed.

## 5. 187 automated tests in three kinds

Counts are test functions; many are parametrized, so pytest runs more cases. Data testing: the CIEDE2000 code is checked against the Sharma, Wu and Dalal 2005 table, simulation against the DaltonLens Machado reference, and the decoder against fixture files that are wrong in known ways. Pipeline testing is our interface testing: each filter takes and returns plain data, so we test it alone; filter 4 is even tested with a hand-made confusion result, without filters 2 and 3. Acceptance: the browser tests walk the SRS rows. Open items to be honest about: the held-out image set for the 80 percent target is not supplied yet, so that test is skipped; and the intent-suite files from increment 22 still need to be committed. Full list in docs/testing.md.

## 6. Git on GitHub: branch, commit per task, merge when green

We used git with GitHub. Each piece of work got its own branch, and each task was one commit: on refactorForSRS every implementation increment from the prompts folder is a single commit, and its status is recorded in tracking.md. Work reaches main only through a pull request, and the CI workflow ran lint, layer rules, and every test suite; both pull requests passed before merging. When the SRS changed we tagged a release: v0.5 for the first SRS and v1.0 for the November rebuild. The full git log is in docs/version-control.md.
