"""Usability checks that run around every intent step (SRS-FR-012).

Each check returns a sentence a person would understand, or ``None`` when all is well. They
look at what a user meets: whether a control can be seen, reached, and pressed, whether the
status region answered, whether pictures actually show, and whether anything broke.
"""

import time

MIN_TARGET = 24  # WCAG 2.2 SC 2.5.8 target size, in CSS pixels
FIRST_RESPONSE_SECONDS = 2
FINAL_RESPONSE_SECONDS = 30  # SRS-NFR-001
_ABORTED = ("ERR_ABORTED", "NS_BINDING_ABORTED", "cancelled", "Load request cancelled")

# Counts every change to the status region, so a message that changes and changes back is
# still seen as a response.
STATUS_WATCH = """
document.addEventListener('DOMContentLoaded', () => {
  window.__statusChanges = 0;
  const region = document.querySelector('[role="status"]');
  if (!region) return;
  new MutationObserver(() => { window.__statusChanges += 1; })
    .observe(region, { childList: true, characterData: true, subtree: true });
});
"""

_TARGET_INFO = """
(el) => {
  const r = el.getBoundingClientRect();
  const box = { l: r.left, t: r.top, r: r.right, b: r.bottom };
  const labels = el.labels ? [...el.labels] : [];
  if (el.type === 'radio' || el.type === 'checkbox') {
    for (const label of labels) {
      const q = label.getBoundingClientRect();
      box.l = Math.min(box.l, q.left); box.t = Math.min(box.t, q.top);
      box.r = Math.max(box.r, q.right); box.b = Math.max(box.b, q.bottom);
    }
  }
  const owns = (node) => node && (node === el || el.contains(node)
    || labels.some((label) => label === node || label.contains(node)));
  const describe = (node) => {
    if (!node) return 'nothing';
    const name = node.getAttribute('aria-label') || node.getAttribute('alt')
      || (node.textContent || '').trim().replace(/\\s+/g, ' ').slice(0, 40);
    const section = node.closest('section');
    const heading = section && section.querySelector('h2');
    const where = heading ? ` in "${heading.textContent.trim()}"` : '';
    return `a ${node.tagName.toLowerCase()}${name ? ` "${name}"` : ''}${where}`;
  };
  const points = [0.5, 0.25, 0.75].map((fx) => [r.left + r.width * fx, r.top + r.height / 2]);
  const hits = points.map(([x, y]) => document.elementFromPoint(x, y));
  const free = hits.some(owns);
  return {
    width: box.r - box.l,
    height: box.b - box.t,
    inView: r.top >= 0 && r.left >= 0 && r.bottom <= innerHeight && r.right <= innerWidth,
    coveredBy: free ? null : describe(hits[0]),
    disabled: !!el.disabled || el.getAttribute('aria-disabled') === 'true',
  };
}
"""

_IMAGES = """
() => {
  const visible = (el) => {
    const r = el.getBoundingClientRect();
    return el.checkVisibility() && r.width > 0 && r.height > 0;
  };
  const problems = [];
  const shown = [...document.images].filter((img) => img.checkVisibility());
  for (const img of shown) {
    const name = img.alt ? `"${img.alt}"` : 'a picture with no text alternative';
    if (!img.alt) problems.push(`${name} is shown`);
    else if (!img.complete || img.naturalWidth === 0) problems.push(`${name} did not load`);
    else if (!visible(img)) problems.push(`${name} takes up no space on screen`);
  }
  for (const figure of document.querySelectorAll('figure')) {
    const imgs = [...figure.querySelectorAll('img')].filter((img) => img.checkVisibility());
    if (imgs.length < 2) continue;
    const [a, b] = imgs.map((img) => img.getBoundingClientRect());
    if (Math.abs(a.left - b.left) > 1 || Math.abs(a.top - b.top) > 1
        || Math.abs(a.width - b.width) > 1 || Math.abs(a.height - b.height) > 1) {
      problems.push(`"${imgs[0].alt}" and "${imgs[1].alt}" do not cover the same area`);
    }
  }
  return problems;
}
"""

_FOCUS = """
() => {
  const el = document.activeElement;
  if (!el || el === document.body || el === document.documentElement) return 'nothing';
  return el.checkVisibility() ? null : `a hidden ${el.tagName.toLowerCase()}`;
}
"""


def _quote(step) -> str:
    kind = "control labelled" if step.role == "label" else step.role
    return f'the {kind} "{step.name}"'


def _target_info(locator, step) -> dict:
    if step.role != "label":
        locator.scroll_into_view_if_needed(timeout=5000)
        return locator.evaluate(_TARGET_INFO)
    # A labelled control is found in the page by its label text. Firefox under Playwright
    # stops opening the file chooser after a script runs on the file input's element handle,
    # which a person never meets, so this check avoids the handle.
    return locator.page.evaluate(
        f"""(name) => {{
            const label = [...document.querySelectorAll('label')]
                .find((l) => l.textContent.trim() === name);
            const el = label.control;
            el.scrollIntoView({{ block: 'nearest' }});
            return ({_TARGET_INFO})(el);
        }}""",
        step.name,
    )


def check_target(locator, step, acting: bool) -> str | None:
    """Check that a person can find, see, and (when acting) press the step's control.

    Args:
        locator: The Playwright locator for the step's role and name.
        step: The catalog step.
        acting: Whether the step will press or change the control.

    Returns:
        A sentence describing the problem, or ``None``.
    """
    deadline = time.monotonic() + 5
    while locator.count() == 0 and time.monotonic() < deadline:
        time.sleep(0.1)
    count = locator.count()
    if count == 0:
        return f"{_quote(step)} is not on the page"
    if count > 1:
        return f"{count} elements are {_quote(step)}, so a person cannot tell which to use"
    if not locator.is_visible():
        return f"{_quote(step)} is hidden"
    info = _target_info(locator, step)
    if info["coveredBy"]:
        return f"{_quote(step)} is covered by {info['coveredBy']}"
    if not acting:
        return None
    if not info["inView"]:
        return f"{_quote(step)} cannot be scrolled fully into view"
    if info["width"] < MIN_TARGET or info["height"] < MIN_TARGET:
        return (
            f"{_quote(step)} is {info['width']:.0f} × {info['height']:.0f} pixels, smaller "
            f"than {MIN_TARGET} × {MIN_TARGET} to press"
        )
    if info["disabled"]:
        return f"{_quote(step)} is disabled"
    return None


def check_near(page, locator, step) -> str | None:
    """Check that the control sits within one screen below the heading in ``step.near``.

    Args:
        page: The Playwright page.
        locator: The step's control.
        step: The catalog step.

    Returns:
        A sentence describing the problem, or ``None``.
    """
    if not step.near:
        return None
    heading = page.get_by_role("heading", name=step.near, exact=True)
    if heading.count() != 1 or not heading.is_visible():
        return f'the heading "{step.near}" is not shown'
    top = heading.evaluate("el => el.getBoundingClientRect().top + scrollY")
    target = locator.evaluate("el => el.getBoundingClientRect().bottom + scrollY")
    screen = page.evaluate("innerHeight")
    if target - top > screen:
        return (
            f'{_quote(step)} is {target - top:.0f} pixels below "{step.near}", more than one '
            f"screen ({screen} pixels) of scrolling"
        )
    return None


def status_changes(page) -> int:
    """Return how many times the status region has changed since the page loaded."""
    return page.evaluate("window.__statusChanges || 0")


def check_status(page, step, changes_before: int) -> str | None:
    """Check that the status region answered quickly and ended with the expected text.

    Args:
        page: The Playwright page.
        step: The catalog step, with ``expect_status`` set.
        changes_before: ``status_changes`` read just before the action.

    Returns:
        A sentence describing the problem, or ``None``.
    """
    region = page.locator('[role="status"]')  # the shared live region, not the <output>s
    start = time.monotonic()
    while status_changes(page) == changes_before:
        if time.monotonic() - start > FIRST_RESPONSE_SECONDS:
            return f"nothing on the page responded within {FIRST_RESPONSE_SECONDS} seconds"
        time.sleep(0.05)
    text = ""
    while time.monotonic() - start < FINAL_RESPONSE_SECONDS:
        text = region.inner_text().strip()
        if text.startswith(step.expect_status):
            return None
        if text.startswith("Error:") and not step.expect_status.startswith("Error:"):
            break
        time.sleep(0.1)
    return f'the status says "{text}" but should start with "{step.expect_status}"'


def check_page(page, step, errors: list[str]) -> str | None:
    """Check pictures, focus, layout, and the console and network after a step.

    Args:
        page: The Playwright page.
        step: The catalog step.
        errors: Console errors, page errors, and failed requests collected so far. The list
            is emptied after each check.

    Returns:
        A sentence describing the problem, or ``None``.
    """
    if errors:
        found = "; ".join(errors)
        errors.clear()
        return f"the page reported errors: {found}"
    deadline = time.monotonic() + 10
    while (problems := page.evaluate(_IMAGES)) and time.monotonic() < deadline:
        time.sleep(0.1)
    if problems:
        return "; ".join(problems)
    if step.action != "see" and (lost := page.evaluate(_FOCUS)):
        return f"keyboard focus moved to {lost}, so a keyboard user loses their place"
    width = page.evaluate("[document.documentElement.scrollWidth, innerWidth]")
    if width[0] > width[1]:
        return f"the page scrolls sideways ({width[0]} pixels wide in a {width[1]} window)"
    return None


def watch_errors(page, expected_http_errors: tuple[int, ...]) -> list[str]:
    """Collect console errors, uncaught errors, and failed requests from the page.

    Args:
        page: The Playwright page.
        expected_http_errors: HTTP statuses of 400 or more that the intent expects.

    Returns:
        The list that fills as errors happen.
    """
    errors: list[str] = []

    def on_response(response):
        if response.status >= 400 and response.status not in expected_http_errors:
            errors.append(f"{response.status} for {response.request.method} {response.url}")
        # A script or style the browser may reuse without asking the server can be one from
        # an earlier build, which breaks the page after a rebuild (D1).
        if "/static/" in response.url and response.status == 200:
            cache = response.headers.get("cache-control", "")
            if "no-cache" not in cache and "no-store" not in cache:
                errors.append(
                    f"{response.url} may be reused from the browser cache without checking "
                    "the server, so a rebuilt page can run old scripts"
                )

    def on_failed(request):
        failure = request.failure or ""
        if not any(word in failure for word in _ABORTED):
            errors.append(f"{request.method} {request.url} failed ({failure})")

    def on_console(message):
        if message.type == "error" and not _expected_console(message.text, expected_http_errors):
            errors.append(f"console error: {message.text}")

    page.on("response", on_response)
    page.on("requestfailed", on_failed)
    page.on("console", on_console)
    page.on("pageerror", lambda error: errors.append(f"uncaught error: {error}"))
    return errors


def _expected_console(text: str, expected_http_errors: tuple[int, ...]) -> bool:
    # Browsers also log an expected HTTP error response to the console.
    return any(str(status) in text for status in expected_http_errors)
