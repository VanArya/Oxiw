# UI quality and verification checklist

This checklist distinguishes source-level implementation from browser-tested behavior.

## Implemented in source
- [x] Persian document language and RTL direction.
- [x] Shared dark-theme color, surface, typography, spacing, and content-width tokens.
- [x] Visible keyboard focus treatment and a skip link to the main content.
- [x] Reduced-motion preference support.
- [x] Responsive grid breakpoints for narrow phones, phones/tablets, and desktop.
- [x] Loading, error, and empty-state components.

## Requires live/manual verification
- [ ] Verify layout at 320px, 375px, 768px, 1024px, and 1440px widths.
- [ ] Keyboard-only navigation and focus order on all primary routes.
- [ ] Screen-reader landmark and form-label review.
- [ ] Contrast audit for muted text, borders, and interactive states.
- [ ] Test current Chrome, Firefox, Edge, and Safari (including iOS Safari).
- [ ] Verify loading, empty, not-found, and error states with real route/data conditions.
- [ ] Confirm deployed font rendering on Windows, Android, iOS, and macOS.

## Known limitations
- The repository does not currently include a self-hosted Vazirmatn font asset. The UI therefore uses a stable system-font stack until a licensed font file is added.
- The current product theme is dark-only. A user-selectable light/dark theme is not implemented.
- Responsive CSS is present, but source inspection is not a substitute for testing actual browsers and devices.
