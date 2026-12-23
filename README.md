# CLOAK

**Conceals Leaks Of Any Kind.** CLOAK covers your private details before an AI chatbot sees them. It swaps them for stand-ins before you send your message, and puts the real ones back in the answer. It works in Arabic, English and both mixed, and it runs on your own PC.

![What you write on the left, what the chatbot sees on the right](docs/media/page-en.jpg)

**Despite the name, it does not catch everything.** On 140 new test texts it fully hid 94 of every 100 private details. Always read the right side before you send it.

## Try it

You need Python 3.11 or newer. It needs no other packages to run.

```
git clone https://github.com/IDXTRI/cloak
cd cloak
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

Names, phone numbers, Saudi IDs, bank accounts, cards, emails, addresses, passwords and keys, birth dates, car plates, user names, network addresses (IP) and computer names. You can select anything else and hide it, or click a stand-in to leave the real word visible.

- **Names become other names** of the same gender, so the chatbot's Arabic grammar still comes out right.
- **Numbers become codes with X's in them,** such as `05XXXX101`, so a stand-in is never somebody's real number.
- **Changed stand-ins are still recognised:** `LUJAIN`, `لجينَ`, `وللجين`, `٠٥ XXXX ١٠١`, or the name written in the other script.
- **When it is unsure about a word, it asks.**

Everything stays in memory and is forgotten when you close it.

## How well it works

I tested it on invented texts written by an AI model that never saw the code. The texts were committed before they were scored, and the score was committed before I read a single miss.

This is the code you see here, on 140 new texts with 347 private details:

| Type | Details | Hidden | Partly | Missed | False alarms |
|---|---|---|---|---|---|
| Names | 118 | 108 | 4 | 6 | 5 |
| Addresses | 33 | 32 | 1 | 0 | 0 |
| Phones | 29 | 29 | 0 | 0 | 0 |
| Passwords and keys | 28 | 26 | 0 | 2 | 0 |
| Emails | 21 | 21 | 0 | 0 | 0 |
| Saudi IDs | 19 | 19 | 0 | 0 | 0 |
| Network addresses (new) | 19 | 19 | 0 | 0 | 2 |
| Computer names (new) | 17 | 15 | 1 | 1 | 1 |
| User names | 15 | 11 | 0 | 4 | 0 |
| Birth dates | 15 | 13 | 0 | 2 | 0 |
| IBANs | 13 | 13 | 0 | 0 | 0 |
| Car plates | 12 | 12 | 0 | 0 | 0 |
| Cards | 8 | 8 | 0 | 0 | 0 |
| **All** | **347** | **326 (93.9%)** | **6** | **15** | **8** |

- Of the 32 texts with nothing private in them, 3 were changed by mistake.
- Of 60 invented answers with altered stand-ins, 58 came back exactly right. Unaltered: 15 of 15.

Every version got its own new texts. Some sets are harder than others, so only the two numbers in one row compare:

| Set | Version at the time | Version before it, same texts |
|---|---|---|
| 1 | 90.4% | |
| 2 | 94.2% | |
| 3 | 96.2% | |
| 4 (harder, with birth dates and plates) | 92.5% | 80.4% |
| 5 | 95.6% | 94.1% |
| 6 | 95.5% | 95.1% |
| 7 (this one, with network addresses, computer names and user names) | 93.9% | 81.0% |

Most of the last step comes from the new kinds, which the older version did not look for. Without them it is 94.9% against 93.2%, and the altered answers came out the same, 58 of 60 with both. Word lists and rules seem to end near 95%, and the misses that are left are mostly names. Going further probably needs a small language model.

Run it yourself with `python bench/score.py heldout7`. All results are in [bench](bench/README.md).

## Limits

- The texts were invented by an AI model. Real messages are messier, so expect more misses.
- It misses names that are not in its list and have no hint around them, names that are also everyday words, like رمضان, plain user names such as `mbaker`, and some passwords.
- An address told as a story ("the blue door opposite the old bakery") stays visible.
- It does not look for company names.
- A version number with four parts, such as 4.18.0.2, can be mistaken for a network address. It comes back in the answer.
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

Not related to the Chrome extension with the same name.

## Licence

MIT, Hassan ([@IDXTRI](https://github.com/IDXTRI)). The Cairo font is under the [SIL Open Font License](src/cloak/web/cairo-OFL.txt).
