# Progress

Done (2026-12-22): the first version, everything in the README. Local only, nothing pushed.

The engine is the one that got 95.5% on the sixth sealed set. The round before it got 95.1% on the same texts, so more rules bring little now.

Known misses, still open:
- Names: ظفر إقبال after والسائق, فارس after "تحياتي،" on the same line, حمد in a chat, حلواني, Chiamaka, Farzana, and "ahmeds" in small letters.
- Secrets: `wifi_pass = "najd-Kite-4482"`, a gate code after "her current one is", and the front half of a bot token.
- Addresses: طريق الخرج with an industrial area, and a short address (RRRD2929) without the word "address".
- False alarms: "بمبلغ" after a name, "يا بعدي", "طريق بديل" ("another road").
- "Will and Grace" as plain words: Grace is hidden.
- Restoring: an extra article (الشارع XXXX105 gives الحي), "Al Murjani" and "Alyasmini" always come back as "Al-...", and لجينة is not recognised.

Before publishing:
- **The name.** A Chrome extension called [Cloak](https://chromewebstore.google.com/detail/cloak-auto-anonymize-for/cnemamhbfgaapjiafemkciccgkgibfgf) and a package called [CloakLLM](https://pypi.org/project/cloakllm/) do a similar job. Keep the name or change it before the first push.
- The first push may be stopped, because the test texts hold invented keys in real shapes. GitHub then shows a link for each, with the choice "used in tests".

Ideas for later:
- A small local name model, next to the word list. The best next step.
- Compare with apii and Tabayyan on the same texts.
- A browser extension.
