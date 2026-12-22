# Progress

Done (2026-12-22): the first version, everything in the README. Local only, nothing pushed.

The engine is the one that got 95.6% on the fifth sealed set. Changing it makes that score old, so fix several things at once and then write a new set.

Known misses, still open:
- Secrets: a safe code a sentence after the word "safe" (لقيته: ٨٨٢٠٤١), and a password after "Backup account uses". Neither has a hint word next to it.
- A birth date with the day in words: "الخامس من شعبان ١٤٢٠هـ" keeps "الخامس من".
- Addresses that keep a part: "برج ب", "الرقم الإضافي 3384", "مجمع 3", "Staff Housing Block 2", "Camp 4 ... Second Industrial City".
- Names: هدى after عمتك, عبدول كريم, تراوري, and "Ben to rotate the key".
- False alarms: "يا شيخ", مولود ("born"), الشهري ("monthly"), and the placeholder plate "XXX 0000".
- "Will and Grace" as plain words: Grace is hidden.
- Restoring: "Murjani" without "Al-" comes back as "Dossari", "Firass" as "Khalids", and a coral reef (الشعاب المرجانية) as a family name.

Before publishing:
- The name `cloak` is taken on PyPI by an unrelated package, so a release there needs another package name. Check also that no similar tool uses it.
- Change the invented clinic address `noorclinic.sa` in the examples if that domain exists.

Ideas for later:
- A small local name model, next to the word list.
- Compare with apii and Tabayyan on the same texts.
- A browser extension.
