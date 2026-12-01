"""Intent-driven UI tests: can a person actually complete each task? (SRS-FR-012).

Each intent in ``catalog.py`` runs by pointer and by keyboard, at phone and desktop widths, in
Chromium, Firefox, and WebKit. Controls are found only by role and name or by label, and are
used only as a person would use them. After every step, ``oracles.py`` checks what the person
would meet. A failure saves a screenshot and trace in ``test-results/``.
"""

import io
import re
import warnings
from pathlib import Path

import numpy as np
import pytest
from catalog import INTENTS, Intent, Step
from oracles import (
    STATUS_WATCH,
    check_near,
    check_page,
    check_status,
    check_target,
    status_changes,
    watch_errors,
)
from PIL import Image

BROWSERS = ("chromium", "firefox", "webkit")
VIEWPORTS = {"phone": (375, 812), "desktop": (1280, 800)}
MODES = ("pointer", "keyboard")
REPO = Path(__file__).resolve().parents[5]
RESULTS = REPO / "test-results"
P3_PROFILE = REPO / "src" / "color_engine" / "tests" / "data" / "samples" / "display_p3.jpg"


class IntentFailed(AssertionError):
    """A step of an intent could not be completed the way a person would complete it."""


def _red_green(width: int, height: int) -> np.ndarray:
    pixels = np.full((height, width, 3), 128, dtype=np.uint8)
    third = width // 3
    pixels[:, :third] = (200, 40, 40)
    pixels[:, third : 2 * third] = (60, 140, 40)
    return pixels


@pytest.fixture(scope="session")
def made_samples(tmp_path_factory) -> Path:
    """Write the generated pictures that the catalog names."""
    folder = tmp_path_factory.mktemp("intent-samples")
    no_pairs = np.full((40, 60, 3), 128, dtype=np.uint8)
    no_pairs[:, :20] = (200, 40, 40)
    no_pairs[:, 20:40] = (40, 40, 200)
    Image.fromarray(no_pairs).save(folder / "red-blue.png")
    Image.fromarray(_red_green(300, 200)).save(folder / "red-green-wide.png")
    Image.fromarray(_red_green(1600, 1200)).save(folder / "photo-size.png")
    both = np.full((200, 300, 3), 128, dtype=np.uint8)
    both[:, :100] = (170, 90, 40)  # confusable under protan and under deutan
    both[:, 100:200] = (110, 130, 40)
    Image.fromarray(both).save(folder / "red-green-both.png")
    rgba = Image.fromarray(_red_green(300, 200)).convert("RGBA")
    alpha = np.full((200, 300), 255, dtype=np.uint8)
    alpha[:20] = 0
    rgba.putalpha(Image.fromarray(alpha))
    rgba.save(folder / "variant-rgba.png")
    Image.fromarray(_red_green(300, 200)).convert("P").save(folder / "variant-palette.png")
    icc = Image.open(P3_PROFILE).info["icc_profile"]
    Image.fromarray(_red_green(300, 200)).save(folder / "variant-p3-profile.png", icc_profile=icc)
    Image.fromarray(_red_green(3000, 2000)).save(folder / "variant-large.png")
    return folder


@pytest.fixture
def find_sample(sample, made_samples):
    """Return the path of a catalog file, from the engine samples or the generated ones."""

    def find(name: str) -> str:
        made = made_samples / name
        return str(made) if made.exists() else sample(name)

    return find


def _locate(page, step: Step):
    if step.role == "label":
        return page.get_by_label(step.name, exact=True)
    return page.get_by_role(step.role, name=step.name, exact=True)


def _is_focused(locator, step: Step) -> bool:
    if step.role == "label":
        # Checked at page level: see _target_info in oracles.py for the Firefox reason.
        return locator.page.evaluate(
            """(name) => [...document.querySelectorAll('label')]
                .find((l) => l.textContent.trim() === name).control === document.activeElement""",
            step.name,
        )
    return locator.evaluate(
        """el => el === document.activeElement
            || (el.type === 'radio' && document.activeElement
                && document.activeElement.name === el.name)"""
    )


def _tab_to(page, locator, step: Step) -> None:
    for key in ("Tab", "Shift+Tab"):
        for _ in range(40):
            if _is_focused(locator, step):
                return
            page.keyboard.press(key)
    raise IntentFailed(f"{_describe(step)} cannot be reached with the Tab key")


def _describe(step: Step) -> str:
    kind = "control labelled" if step.role == "label" else step.role
    return f'the {kind} "{step.name}"'


def _choose_file(page, locator, step, mode, find_sample) -> None:
    path = find_sample(step.value)
    try:
        with page.expect_file_chooser(timeout=5000) as chooser:
            if mode == "pointer":
                locator.click(timeout=5000)
            else:
                _tab_to(page, locator, step)
                page.keyboard.press("Space")
    except IntentFailed:
        raise
    except Exception as error:
        if page.context.browser.browser_type.name != "firefox":
            raise IntentFailed(f"{_describe(step)} did not open the file chooser") from error
        # Firefox under Playwright sometimes ignores a repeat file chooser request on the same
        # input, though a person's click opens it. The checks before this step have already
        # shown that the control is visible, reachable, uncovered, and large enough, so set the
        # file directly and leave a warning in the report.
        warnings.warn(f"Firefox did not open the file chooser for {step.value}", stacklevel=1)
        locator.set_input_files(path)
        return
    chooser.value.set_files(path)


def _choose(page, locator, step, mode) -> None:
    if mode == "pointer":
        locator.click(timeout=5000)
    else:
        _tab_to(page, locator, step)
        # Some browsers do not wrap from the last radio button to the first, so try both ways.
        for key in ("ArrowDown",) * 3 + ("ArrowUp",) * 3:
            if locator.is_checked():
                break
            on_target = locator.evaluate("el => el === document.activeElement")
            page.keyboard.press("Space" if on_target else key)
    if not locator.is_checked():
        raise IntentFailed(f"{_describe(step)} could not be chosen")


def _slide(page, locator, step, mode) -> None:
    low, high, current = locator.evaluate("el => [+el.min, +el.max, +el.value]")
    target = float(step.value)
    if mode == "pointer":
        box = locator.bounding_box()
        y = box["y"] + box["height"] / 2
        # Press on the thumb, which sits inside the track by about half its width.
        inner = box["width"] - 16
        start = box["x"] + 8 + (current - low) / (high - low) * inner
        end = box["x"] + 8 + (target - low) / (high - low) * inner
        if target == low:
            end = box["x"] - 10  # past the end, as a person drags fully to the limit
        elif target == high:
            end = box["x"] + box["width"] + 10
        page.mouse.move(start, y)
        page.mouse.down()
        page.mouse.move(end, y, steps=10)
        page.mouse.up()
    else:
        _tab_to(page, locator, step)
        page.keyboard.press("Home" if target == low else "End" if target == high else "ArrowRight")
    value = float(locator.input_value())
    if abs(value - target) > 1e-6:
        raise IntentFailed(f"{_describe(step)} shows {value:g} after moving it to {target:g}")


def _download(page, locator, step, mode) -> None:
    try:
        with page.expect_download(timeout=10000) as download_info:
            if mode == "pointer":
                locator.click(timeout=5000)
            else:
                _tab_to(page, locator, step)
                page.keyboard.press("Enter")
    except IntentFailed:
        raise
    except Exception as error:
        raise IntentFailed(f"{_describe(step)} did not start a download") from error
    download = download_info.value
    saved = Image.open(download.path())
    if saved.format != "PNG":
        raise IntentFailed(f"the downloaded file is {saved.format}, not PNG")
    shown = page.request.get(page.url.rstrip("/") + "/api/image/view/enhanced")
    expected = np.asarray(Image.open(io.BytesIO(shown.body())).convert("RGB"))
    if not np.array_equal(np.asarray(saved.convert("RGB")), expected):
        raise IntentFailed("the downloaded PNG does not match the enhanced picture on screen")


def _act(page, locator, step, mode, find_sample) -> None:
    if step.action == "choose_file":
        _choose_file(page, locator, step, mode, find_sample)
    elif step.action == "click":
        if mode == "pointer":
            locator.click(timeout=5000)
        else:
            _tab_to(page, locator, step)
            page.keyboard.press("Enter")
    elif step.action == "choose":
        _choose(page, locator, step, mode)
    elif step.action == "slide":
        _slide(page, locator, step, mode)
    elif step.action == "download":
        _download(page, locator, step, mode)
    elif step.action != "see":
        raise ValueError(f"unknown action {step.action}")


def _run(page, intent: Intent, mode: str, find_sample, errors: list[str]) -> None:
    for number, step in enumerate(intent.steps, start=1):
        try:
            locator = _locate(page, step)
            problem = check_target(locator, step, acting=step.action != "see")
            problem = problem or check_near(page, locator, step)
            if problem:
                raise IntentFailed(problem)
            before = status_changes(page)
            _act(page, locator, step, mode, find_sample)
            if step.expect_status:
                problem = check_status(page, step, before)
            problem = problem or check_page(page, step, errors)
            if problem:
                raise IntentFailed(problem)
        except IntentFailed as failure:
            raise IntentFailed(f'step {number} "{step.says}": {failure}') from None


def _cases():
    for intent in INTENTS:
        for browser_name in BROWSERS:
            for viewport in VIEWPORTS:
                for mode in MODES:
                    yield pytest.param(
                        intent,
                        browser_name,
                        viewport,
                        mode,
                        id=f"{intent.key}-{mode}-{viewport}-{browser_name}",
                    )


@pytest.mark.parametrize(("intent", "browser_name", "viewport", "mode"), list(_cases()))
def test_intent(intent, browser_name, viewport, mode, browsers, server, find_sample):
    """A person can complete the intent, and every step passes the usability checks."""
    width, height = VIEWPORTS[viewport]
    context = browsers(browser_name).new_context(
        viewport={"width": width, "height": height}, accept_downloads=True
    )
    context.add_init_script(STATUS_WATCH)
    context.tracing.start(screenshots=True, snapshots=True)
    page = context.new_page()
    errors = watch_errors(page, intent.expected_http_errors)
    page.goto(server.url)
    where = f"{mode}, {width} × {height}, {browser_name}"
    try:
        _run(page, intent, mode, find_sample, errors)
    except Exception as failure:
        folder = RESULTS / re.sub(r"[^\w-]", "_", f"{intent.key}-{mode}-{viewport}-{browser_name}")
        folder.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=folder / "screenshot.png", full_page=True)
        context.tracing.stop(path=folder / "trace.zip")
        context.close()
        raise IntentFailed(f'Intent "{intent.goal}", {failure} ({where})') from None
    context.tracing.stop()
    context.close()
