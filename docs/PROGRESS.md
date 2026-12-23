# Progress

Done (2026-12-22): the first version.

Done (2026-12-24): network addresses, computer names and more user names are hidden. About 540 more names, 1,450 more spellings. More kinds of passwords, addresses and birth dates. More altered stand-ins are recognised. Text made to be slow (40,000 letters without a space) takes under 2 seconds.

The engine is the one that got 93.9% on the seventh sealed set. The version before it got 81.0% on the same texts, or 93.2% against 94.9% without the new kinds.

Known misses, still open:
- Names: middle parts that are not in the list (محمد إرشاد خان, أنس عرفات, فاطمة الزهراء بناني), Dutch and Vietnamese names after a hint (Pieter de Vries, Nguyen Van Duc), جسار after "my son", سامر after "he told me", أبرار after "email", "deshawn" in small letters.
- User names without a digit or a dot: "user mbaker", "GitHub account joudcodes", and ghadi_77 after "the user name I have is".
- Secrets: "protected with ...", "preshared key ...".
- Birth dates: "DOB 12 Rajab 1415", and a corrected date ("the right one is 1409/11/1").
- Computer names: `cache01.lan.brightfern.net`, and half of "iPhone-Renad".
- False alarms: "from 4.18.0.2 to 5.0.1.7", "router IPv6", حسّن ("improve"), بدر ("full moon"), "a Ramadan campaign", "علي النت" ("the internet on me").
- Restoring: فيراس for فراس, اليسميني for الياسميني.

Ideas for later:
- A small local name model, next to the word list. The best next step.
- Compare with apii and Tabayyan on the same texts.
- A browser extension.
