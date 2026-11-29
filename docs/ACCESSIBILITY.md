# Accessibility checklist and evidence

This document records the accessibility work that is implemented and tested, and separates it from checks that remain manual or unverified.

## Implemented

- A skip link precedes the main application content.
- Visible focus styles apply to interactive controls.
- `@media (prefers-reduced-motion: reduce)` disables non-essential motion.
- The section navigation uses `role="tablist"`, `role="tab"`, `role="tabpanel"`, `aria-selected`, `aria-controls` and `aria-labelledby`, with arrow, Home and End key handling.
- Nav buttons that open non-tab actions expose accessible names through text or `aria-label`.
- Form fields use labels, helper text and `aria-describedby`; invalid fields use `aria-invalid`.
- Onboarding validation errors are typed `FieldError` values, announced in a `role="alert"` summary and focused after submit.
- Loading and error states are announced with `role="status"`, `role="alert"` or `aria-live` regions.
- Numeric air-quality data has both chart and table representations; no meaning is conveyed only by color.
- Recommendation confidence uses text plus a distinct icon, and grouped remainder cards use labeled `<details>`.
- The forecast table labels local hours and timezone abbreviations, and defaulted timezones are disclosed in text.

## Automated evidence

The full gate runs `npm run test:coverage`. In the latest green gate, 12 test files and 42 tests passed. Relevant checks include:

- `frontend/src/App.test.tsx`: skip link, tab semantics, no refetch on hidden-tab changes and an axe scan.
- `frontend/src/features/onboarding/OnboardingForm.test.tsx`: labeled fields, error summary focus and an axe scan.
- `frontend/src/features/plan/PlanView.a11y.test.tsx`: plan view axe scan.
- `frontend/src/features/indoor/IndoorView.a11y.test.tsx`: indoor view axe scan.
- `frontend/src/features/plan/PlanView.contract.test.tsx`: real backend fixture renders numeric values and current-hour labels.
- `frontend/src/components/TabNav.test.tsx`: arrow, Home and End keyboard behavior.

Axe checks currently disable `color-contrast` because jsdom does not compute reliable rendered colors. Color contrast has not been verified in a real browser.

## Residual risks

- No browser-driven screen-reader session was available; all frontend tests run in jsdom with mocked `fetch`.
- Icon-only controls and state labeling were reviewed in code, but a final manual audit should confirm each control has an accessible name in the built application.
- Manual keyboard-only and zoom/reflow checks at 200% and 400% remain `NOT VERIFIED`.
