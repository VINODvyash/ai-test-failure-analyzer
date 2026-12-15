# [Medium] examples/test_demo_failures.py::test_title_mismatch[chromium]: assert 'Checkout' in ''

| Field | Value |
|---|---|
| Bug ID | `3206672c80cc` |
| Severity | Medium |
| Category | Assertion Mismatch |
| Confidence | 50% (heuristic) |
| Seen | 1 time(s), last 2026-12-14T23:57:10+00:00 |
| Flaky | no |
| Page | about:blank |
| Duration | 0.041s |

## Steps to reproduce

1. Check out commit `573e405`.
2. Run `pytest "examples/test_demo_failures.py::test_title_mismatch[chromium]"`.
3. Observe the failure below.

## Expected vs actual

Expected: the test passes.

Actual:

```
assert 'Checkout' in ''
 +  where '' = title()
 +    where title = <Page url='about:blank'>.title
```

## Root cause

The application returned a value different from what the test expects.

## Suggested fix

Decide which side is wrong: update the expectation if the product changed on purpose, otherwise file an application bug.

## Browser console errors

- `TypeError: price is undefined`

## Screenshot

`<path>`

## Environment

- python: 3.13.18
- os: Linux 6.18.44-fc-v1782
- tool: ai-test-failure-analyzer 2.0.0
- commit: 573e405

<details><summary>Traceback</summary>

```text
page = <Page url='about:blank'>

    def test_title_mismatch(page: Page):
        page.set_content(HTML)
>       assert "Checkout" in page.title()
E       AssertionError: assert 'Checkout' in ''
E        +  where '' = title()
E        +    where title = <Page url='about:blank'>.title

test_demo_failures.py:10: AssertionError
```

</details>

<!-- aitf:3206672c80cc -->
