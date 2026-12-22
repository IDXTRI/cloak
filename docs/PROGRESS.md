# Progress

Done (2026-12-22): the first version, everything in the README. Local only, nothing pushed.

The engine is the one that got 92.5% on the fourth sealed set. Changing it makes that score old, so fix several things at once and then write a new set.

Known misses, still open:
- Keys: a webhook key (`whsec_...`), a cloud key introduced with "with secret", half of a Telegram bot token, a password given as "its ...".
- Plates: a letter and number plate without the word "plate" close by, and one with the number before Arabic letters after "ذات اللوحة".
- Addresses: "ص.ب", "طريق أبو بكر الصديق", "المنطقة الصناعية الثانية", "استراحة 9", and one that mixes both languages keep a part.
- Names that are also words, or not in the list: شهد, هيا, أسماء, أبانوب, فلمبان, Achterberg, "mei" in small letters.
- False alarms: Neil Armstrong, "الفول السوداني", "طريقة آمنة", "يدق علي", a join date after an ID.
- "I am Thomas K. Whitfield": the K gets a family name as its stand-in, so the sentence looks odd. Nothing leaks and it comes back right.
- "Will and Grace" as plain words: Grace is hidden.
- "Murjani" without "Al-" comes back as "Dossari", also without it.

Before publishing:
- The name `cloak` is taken on PyPI by an unrelated package, so a release there needs another package name. Check also that no similar tool uses it.
- Change the invented clinic address `noorclinic.sa` in the examples if that domain exists.

Ideas for later:
- A small local name model, next to the word list.
- Compare with apii and Tabayyan on the same texts.
- A browser extension.
