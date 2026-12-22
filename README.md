# CLOAK

**Conceals Leaks Of Any Kind.** CLOAK covers your private details before an AI chatbot sees them. It swaps them for stand-ins before you send your message, and puts the real ones back in the answer. It works in Arabic, English and both mixed, and it runs on your own PC.

![What you write on the left, what the chatbot sees on the right](docs/media/page-en.jpg)

**Despite the name, it does not catch everything.** On 120 new test texts it fully hid 92 of every 100 private details. Always read the right side before you send it.

## Try it

You need Python 3.11 or newer. It needs no other packages to run.

```
pip install -e .
cloak
```

A page opens at `http://127.0.0.1:5306`. Pick an example and press Send. The practice chatbot is a small script on your PC, not an AI, so no account, key or internet is needed.

To use a real chatbot, press **Copy**, paste into any chatbot, then paste its answer under **Use a real chatbot instead**.

From Python:

```python
from cloak import Wall

wall = Wall()
sent = wall.hide("أنا سارة القحطاني، جوالي 0551234567").text   # أنا لجين الياسميني، جوالي 05XXXX101
wall.restore("Dear LUJAIN, we will call 05 xxxx 101.").text     # Dear SARAH, we will call 0551234567.
```

## What it hides

Names, phone numbers, Saudi IDs, bank accounts, cards, emails, addresses, passwords and keys, birth dates, car plates, user names. You can select anything else and hide it, or click a stand-in to leave the real word visible.

- **Names become other names** of the same gender, so the chatbot's Arabic grammar still comes out right.
- **Numbers become codes with X's in them,** such as `05XXXX101`, so a stand-in is never somebody's real number.
- **Changed stand-ins are still recognised:** `LUJAIN`, `لجينَ`, `وللجين`, `٠٥ XXXX ١٠١`, or the name written in the other script.
- **When it is unsure about a word, it asks.**

Everything stays in memory and is forgotten when you close it.

## How well it works

I tested it on invented texts written by an AI model that never saw the code. The texts were committed before they were scored, and the score was committed before I read a single miss.

This is the code you see here, on 120 new texts with 265 private details:

| Type | Details | Hidden | Partly | Missed | False alarms |
|---|---|---|---|---|---|
| Names | 100 | 92 | 3 | 5 | 6 |
| Addresses | 29 | 24 | 5 | 0 | 1 |
| Phones | 28 | 28 | 0 | 0 | 0 |
| Passwords and keys | 24 | 20 | 1 | 3 | 0 |
| Emails | 20 | 20 | 0 | 0 | 0 |
| Saudi IDs | 18 | 18 | 0 | 0 | 2 |
| Birth dates | 14 | 14 | 0 | 0 | 0 |
| IBANs | 12 | 12 | 0 | 0 | 0 |
| Car plates | 12 | 9 | 0 | 3 | 0 |
| Cards | 8 | 8 | 0 | 0 | 0 |
| **All** | **265** | **245 (92.5%)** | **9** | **11** | **9** |

- Of the 28 texts with nothing private in them, 3 were changed by mistake.
- Of 53 invented answers with altered stand-ins, all 53 came back exactly right. Unaltered: 15 of 15.
- Every version got its own new texts, so their scores do not compare directly: 90.4%, 94.2%, 96.2%, and now 92.5%. The last set is harder. The version that got 96.2% gets 80.4% on it, or 88.7% against 92.9% without birth dates and plates, which it did not look for.

Another set of texts would give a different number. Run it yourself with `python bench/score.py heldout4`. All results are in [bench](bench/README.md).

## Limits

- The texts were invented by an AI model. Real messages are messier, so expect more misses.
- It misses names that are not in its list and have no hint around them, names that are also everyday words, like رمضان, parts of addresses, some long keys, and plates without the word "plate" nearby.
- An address told as a story ("the blue door opposite the old bakery") stays visible.
- It does not look for company names or IP addresses.
- It hides student and employee numbers on purpose, because they point to one person. The table counts those as false alarms.
- Hiding a name does not hide a story. "The only dentist in my village" can still point to one person.
- The chatbot cannot work with what it cannot see. Asked for the last four digits of a hidden number, it will get them wrong.
- Text only: no files, pictures or voice.

## بالعربية

يخفي CLOAK بياناتك الخاصة عن روبوتات المحادثة. يستبدل الأسماء والأرقام والعناوين وكلمات السر ببدائل قبل أن ترسل رسالتك، ثم يعيد بياناتك الحقيقية إلى الجواب. يعمل كله على جهازك، بالعربية والإنجليزية والنص المختلط، والصفحة نفسها متوفرة بالعربية.

لا يوجد مرشّح يلتقط كل شيء، فاقرأ ما سيخرج قبل أن ترسله.

![الصفحة بالعربية](docs/media/page-ar.jpg)

## More

[How it works](docs/DESIGN.md), [why it is built this way, and other tools](docs/DECISIONS.md), [what is next](docs/PROGRESS.md).

## Licence

MIT, Hassan ([@IDXTRI](https://github.com/IDXTRI)). The Cairo font is under the [SIL Open Font License](src/cloak/web/cairo-OFL.txt).
