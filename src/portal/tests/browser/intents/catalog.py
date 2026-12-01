"""The intent catalog: what a person wants to do on the page, step by step (SRS-FR-012).

Each step names a control the way a person or a screen reader meets it: by its accessible
role and name, or by its label. No step names an ID, class, or CSS selector.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Step:
    """One thing a person does or looks for.

    Attributes:
        says: The step in plain words.
        role: An ARIA role for ``get_by_role``, or ``"label"`` for ``get_by_label``.
        name: The exact accessible name or label text.
        action: ``choose_file``, ``click``, ``choose``, ``slide``, ``download``, or ``see``.
        value: The file name for ``choose_file``, or the target value for ``slide``.
        expect_status: Text that the status region must start with after the step.
        near: A heading name; the control must sit within one screen below that heading.
    """

    says: str
    role: str
    name: str
    action: str
    value: str | None = None
    expect_status: str | None = None
    near: str | None = None


@dataclass(frozen=True)
class Intent:
    """A goal a person has, with the steps that reach it.

    Attributes:
        key: A short identifier used in test IDs and report folders.
        goal: The goal in plain words.
        srs_ids: The requirements this intent exercises.
        steps: The steps, in order.
        expected_http_errors: HTTP statuses of 400 or more that this intent expects.
    """

    key: str
    goal: str
    srs_ids: tuple[str, ...]
    steps: tuple[Step, ...]
    expected_http_errors: tuple[int, ...] = ()


FILE_INPUT = "Choose a PNG or JPEG image"
ENHANCE = "Enhance image"
DOWNLOAD = "Download enhanced PNG"
COMPARE_HEADING = "Step 3: Compare and download"
COMPARE_SLIDER = "Comparison position"


def _upload(file: str, width: int, height: int) -> Step:
    return Step(
        f"Choose the picture {file}",
        "label",
        FILE_INPUT,
        "choose_file",
        value=file,
        expect_status=f"Done: Image uploaded, {width} by {height} pixels.",
    )


def _choose(profile: str) -> Step:
    return Step(f"Choose the {profile} profile", "radio", profile, "choose")


def _enhance(expect: str) -> Step:
    return Step("Press Enhance image", "button", ENHANCE, "click", expect_status=expect)


def _see_enhanced(profile: str, severity: str = "1") -> Step:
    return Step(
        "See the enhanced picture",
        "img",
        f"Enhanced image for {profile.lower()}, severity {severity}",
        "see",
    )


ADJUSTED_ONE = "Done: Adjusted 1 of 1 color pairs likely to be confused."
ADJUSTED = "Done: Adjusted"

INTENTS: tuple[Intent, ...] = (
    Intent(
        key="enhance-and-download",
        goal="Enhance a photo and download it",
        srs_ids=("SRS-FR-001", "SRS-FR-003", "SRS-FR-008", "SRS-FR-010"),
        steps=(
            _upload("photo-size.png", 1600, 1200),
            Step("See the original picture", "img", "Original image", "see"),
            _choose("Deutan"),
            _enhance(ADJUSTED),
            _see_enhanced("Deutan"),
            Step(
                "Download the enhanced picture from near the comparison",
                "link",
                DOWNLOAD,
                "download",
                near=COMPARE_HEADING,
            ),
        ),
    ),
    Intent(
        key="rejected-then-valid",
        goal="Upload a file that is not an image, read why it was refused, then upload a valid one",
        srs_ids=("SRS-FR-002", "SRS-NFR-004"),
        steps=(
            Step(
                "Choose a text file renamed as PNG",
                "label",
                FILE_INPUT,
                "choose_file",
                value="not_an_image.png",
                expect_status="Error: This file is not a PNG or JPEG image.",
            ),
            _upload("valid.png", 60, 40),
            Step("See the original picture", "img", "Original image", "see"),
        ),
        expected_http_errors=(415,),
    ),
    Intent(
        key="no-confusable-colors",
        goal="Upload a picture with no confusable colors and read that nothing needed changing",
        srs_ids=("SRS-FR-009",),
        steps=(
            _upload("red-blue.png", 60, 40),
            _choose("Deutan"),
            _enhance(
                "Done: No colors likely to be confused were found for the deutan profile at "
                "severity 1. The original image is unchanged."
            ),
            Step("See the original picture in the comparison", "img", "Original image", "see"),
        ),
    ),
    Intent(
        key="compare-same-area",
        goal="Compare the same area of both images with the comparison slider",
        srs_ids=("SRS-FR-004", "SRS-FR-008"),
        steps=(
            _upload("valid.png", 60, 40),
            _choose("Deutan"),
            _enhance(ADJUSTED_ONE),
            Step("Slide to show only the original", "slider", COMPARE_SLIDER, "slide", "0"),
            Step("Slide to show only the enhanced", "slider", COMPARE_SLIDER, "slide", "100"),
            _see_enhanced("Deutan"),
        ),
    ),
    Intent(
        key="switch-profile",
        goal="Switch from Deutan to Protan and get a new result",
        srs_ids=("SRS-FR-011",),
        steps=(
            _upload("red-green-both.png", 300, 200),
            _choose("Deutan"),
            _enhance(ADJUSTED),
            _see_enhanced("Deutan"),
            _choose("Protan"),
            _enhance(ADJUSTED),
            _see_enhanced("Protan"),
        ),
    ),
    Intent(
        key="replace-picture",
        goal="Replace the picture and see no trace of the old result",
        srs_ids=("SRS-FR-011",),
        steps=(
            _upload("valid.png", 60, 40),
            _choose("Deutan"),
            _enhance(ADJUSTED_ONE),
            _see_enhanced("Deutan"),
            _upload("red-green-wide.png", 300, 200),
            Step("See the new original picture", "img", "Original image", "see"),
            _enhance(ADJUSTED),
            _see_enhanced("Deutan"),
        ),
    ),
    Intent(
        key="severity-limits",
        goal="Set severity to 0 and to 1 and enhance at each",
        srs_ids=("SRS-FR-003",),
        steps=(
            _upload("valid.png", 60, 40),
            _choose("Deutan"),
            Step("Set severity to 0", "slider", "Severity", "slide", "0"),
            _enhance(
                "Done: No colors likely to be confused were found for the deutan profile at "
                "severity 0. The original image is unchanged."
            ),
            Step("Set severity to 1", "slider", "Severity", "slide", "1"),
            _enhance(ADJUSTED_ONE),
            _see_enhanced("Deutan"),
        ),
    ),
    Intent(
        key="png-variants",
        goal="Enhance PNG files of different kinds and see both images each time (D1)",
        srs_ids=("SRS-FR-004", "SRS-FR-008"),
        steps=(
            _choose("Deutan"),
            _upload("variant-rgba.png", 300, 200),
            _enhance(ADJUSTED),
            _see_enhanced("Deutan"),
            _upload("variant-palette.png", 300, 200),
            _enhance(ADJUSTED),
            _see_enhanced("Deutan"),
            _upload("variant-p3-profile.png", 300, 200),
            _enhance(ADJUSTED),
            _see_enhanced("Deutan"),
            _upload("variant-large.png", 3000, 2000),
            _enhance(ADJUSTED),
            _see_enhanced("Deutan"),
        ),
    ),
)
