# Progress

Done (2026-12-22): the first version, everything in the README. Local only, nothing pushed.

The engine is the one that got 96.2% on the third sealed set. Changing it makes that score old, so fix several things at once and then write a new set.

Known misses, still open:
- PINs with an Arabic name for them: رقمي السري, رمز الخزنة.
- A UK phone number without its country code, and addresses with parts such as مجمع or مستودع.
- Names with no hint around them: أبرار, Abdullahi Warsame.
- False alarms: إيميلي ("my email", also Emily), على written as علي, days after a doctor's name, student numbers, a toll-free line.
- More such names: مشاعل, وجدان, رمضان, لطيفة. The page asks about some of them.
- First initials: "L. Whitfield" keeps the "L.".
- "Will and Grace" as plain words: Grace is hidden.
- "Murjani" without "Al-" comes back as "Dossari", also without it.

Before publishing:
- The name `cloak` is taken on PyPI by an unrelated package, so a release there needs another package name. Check also that no similar tool uses it.
- Change the invented clinic address `noorclinic.sa` in the examples if that domain exists.

Ideas for later:
- A small local name model, next to the word list.
- Compare with apii and Tabayyan on the same texts.
- Birth dates and car plates.
- A browser extension.
