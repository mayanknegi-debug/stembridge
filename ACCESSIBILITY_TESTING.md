# Accessibility Testing & Verification Protocol

> **Honest Scope Statement**: Automated tools such as `axe-core` catch structural and ARIA issues (typically ~30–40% of accessibility defects), **not** full screen-reader usability or mathematical speech accuracy. STEMBridge **does not claim complete accessibility** based solely on automated tests.

## 1. Automated Accessibility Testing (`Playwright` + `axe-core`)

Automated tests in `frontend/tests/e2e/accessibility.spec.ts` verify:
- Zero critical/serious `axe-core` WCAG 2.1 AA violations across all 7 pages (`/`, `/upload`, `/dashboard`, `/viewer`, `/history`, `/api-status`, `/settings`).
- Presence of skip-to-main-content link, `<main>`, `<nav>`, `<header>`, `<footer>`, and single `<h1>` per page.
- Keyboard-only focusability of primary navigation and form controls.

Run with:
```bash
cd frontend
npx playwright test
```

## 2. Manual Screen-Reader Testing (NVDA + MathCAT)

To verify real-world accessibility for blind and low-vision students, test the exported accessible HTML (`/api/documents/{id}/html`) with **NVDA** and the **MathCAT** NVDA add-on on Windows:

1. Install **NVDA** (latest stable) and the **MathCAT** add-on from NVDA Add-on Store.
2. Open a converted STEMBridge HTML file in Firefox or Chrome.
3. Verify **Landmark & Heading Navigation**:
   - Press `D` (NVDA landmark navigation) to jump between Banner, Navigation, and Main.
   - Press `H` / `1` / `2` / `3` to confirm logical heading hierarchy (`<h1>` Document Title → `<h2>` Page N → `<h3>` Section).
4. Verify **Page Reference Navigation**:
   - Confirm `role="doc-pagebreak"` announcements accurately indicate page boundaries.
5. Verify **Mathematical Speech & Braille (MathCAT)**:
   - Navigate to a `<math>` element and press `Enter` (or NVDA math interaction shortcut) to step through sub-expressions (numerators, denominators, exponents, integrals).
   - Confirm fractions, roots, and superscripts are spoken clearly and not flattened into ambiguous text.
6. Verify **Uncertain Expression Callouts**:
   - Navigate to an `<aside class="uncertain-math">` block and confirm NVDA announces the uncertainty warning, the **Original Extracted Content**, and the **AI Interpretation (LaTeX)** separately.
