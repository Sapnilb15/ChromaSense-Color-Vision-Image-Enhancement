# ChromaSense web workflow testing

This checklist covers the upload, enhancement, comparison, and download flow on
the demo machine. Use the committed sample images in
[`src/color_engine/tests/data/samples/`](../src/color_engine/tests/data/samples/).

## Run the automated checks

From the repository root:

```bash
docker compose build dev
docker compose run --rm dev pytest src/portal/tests/browser
docker compose run --rm dev pytest src/color_engine/tests --cov=color_engine --cov-fail-under=70
```

To run only the keyboard workflow for PNG and JPEG:

```bash
docker compose run --rm dev pytest src/portal/tests/browser/test_accessibility.py -k full_workflow_by_keyboard
```

## Demo checklist

Start the portal with `docker compose up --build portal` and open
`http://127.0.0.1:9090` in a browser.

| Check | Steps | Expected result |
| --- | --- | --- |
| PNG and JPEG upload | Upload `valid.png`, then repeat with `valid.jpg`. | Each upload reports success. The new upload clears any previous enhancement. |
| Profile and severity | Select Deutan at 100% and enhance. Switch to Protan and run again. | The status reflects the selected profile and reports whether the image was adjusted. |
| Compare and save | With the Deutan result, move the comparison slider to both ends. Download the enhanced PNG and open it. | The slider shows the original at 0% and the enhanced image at 100%. The downloaded PNG matches the enhanced preview and retains the image dimensions. |
| Keyboard access | Use Tab to reach the file picker and each control. Use arrow keys for the profile and sliders, and Enter to enhance and download. | Focus remains visible. Each control can be reached and operated with the keyboard. |
| Invalid image recovery | Upload `not_an_image.png`, then upload `valid.png`. | The app explains the invalid file and accepts the next valid upload. |

For a manual run, record the date, commit, browser, device, and which steps
passed. Include the image, profile, severity, and exact message with any failure.

These workflow checks complement the
[held-out image evaluation](../docs/acceptance-results.md), which measures
simulated color separation against labeled target regions. Record participant
results separately when testing whether an enhancement helps people complete a
task.

## Verification on December 1, 2026

On macOS with Playwright Chromium, all 40 selected upload, enhancement,
comparison, download, and accessibility tests passed. Both the PNG and JPEG
keyboard workflows completed with visible focus. The app reported 1 adjusted
pair for the PNG fixture and 6 for the JPEG fixture at full Deutan severity.
These counts describe the bundled samples.
