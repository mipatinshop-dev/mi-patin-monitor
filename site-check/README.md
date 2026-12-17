# site-check — real-browser checks of mi-patin.es

Runs in GitHub Actions (cloud, real Google Chrome, full network), so checks need no PC.
Results are committed to `site-check-out/` on the same branch (summary.md, lighthouse.md, report.json, shots/).

What it checks per page (mobile 390 px, then desktop 1280 px): HTTP status, JS errors, console errors,
failed files, broken images, page wider than the screen, title/description/canonical/hreflang/og:image,
html lang, cookie banner shown in the page language, status chip text in the page language, phone field
country code, no active link to the shop, no Google/Meta request before consent. On / and /fr it accepts
cookies and checks that phone and WhatsApp clicks produce the Google Ads conversion events.
All Google/Meta requests are aborted, so the test never records a hit or a conversion. No form is sent.

Gentle on Tilda: one page load every 7 s (fast crawling gets the IP blocked).

Copy test (before publishing a change of the shared site-HEAD code): set SITEHEAD_FILE to the new code;
the checker swaps it into the downloaded HTML between the markers `<!--MP-SHARED-BEGIN-->` and
`<!--MP-SHARED-END-->` before the browser renders it. Nothing is published.
