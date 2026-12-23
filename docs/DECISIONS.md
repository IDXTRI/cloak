# Decisions

## Other tools (looked up on 2026-12-22)

I read their public pages. I did not install or compare them, so "not mentioned" means only that.

| Tool | What it does | Arabic | Altered stand-ins |
|---|---|---|---|
| [Presidio](https://presidio.dataprivacystack.org/supported_entities/) | The best-known toolkit for finding personal data | No Arabic or Saudi types in its list | Not mentioned |
| [apii](https://pypi.org/project/apii/) | The closest to CLOAK: local, six Gulf countries, name models, puts values back | Yes | Not mentioned |
| [Tabayyan](https://pypi.org/project/tabayyan/) | Saudi IDs and other types, masks such as `[PHONE]`, optional way back | Yes | Not mentioned |
| [Cloak](https://chromewebstore.google.com/detail/cloak-auto-anonymize-for/cnemamhbfgaapjiafemkciccgkgibfgf), [CloakLLM](https://pypi.org/project/cloakllm/) | Not related, similar names: a browser extension and a Python package for the same problem | Not checked | Not checked |
| [PasteGuard](https://github.com/sgasser/pasteguard) | A local gateway in front of AI services, puts values back | Not mentioned | Not mentioned |
| [PrivAiTe](https://pypi.org/project/privaite/), [prompt-anonymizer](https://pypi.org/project/prompt-anonymizer/) | Built on Presidio, put values back | Not mentioned | Not mentioned |
| [OpenAI Privacy Filter](https://openai.com/index/introducing-openai-privacy-filter/) | An open model that finds personal data | No Arabic figures found | Finds only |

**The idea is not new, and apii covers more countries.** What CLOAK does differently:

1. Stand-ins are natural names of the same gender, so Arabic verbs and endings still agree.
2. Putting back is built for answers where the chatbot changed the stand-in: case, spacing, Arabic endings, the other script.
3. It asks about words it is unsure of.
4. It is about 2,300 lines of plain Python with no model and no dependencies, so you can read it before you trust it.
5. It publishes its misses, from texts sealed before scoring.

## Choices

- **Too much hidden beats too little.** A wrongly hidden word comes back in the answer. A missed one is gone for good.
- **The name stays CLOAK**, although a Chrome extension with the same name does a similar job. The README says they are not related, and the package is called `cloak-wall`.
- **A word list, not an AI model.** Small, fast and readable. The price is missed names. A local model is the obvious next step.
- **X's in codes.** A made-up phone number could belong to someone.
- **Plant names as family names** (Al-Yasmini, Ashcombe). They look like names but rarely collide with real text. Some still do: a "coral" (مرجانية) reef once came back as a family name.
- **A valid ID number is hidden unless a word like "order" is near.** With an ID word nearby it is hidden even if the checksum fails, because people mistype.
- **Network addresses are hidden without asking.** `192.168.1.20` says little about you, but a public one can point to your home, and a question for every address would be tiring. A mistake costs little, because the value comes back.
- **"Al" comes back as "Al-Qahtani"** however the chatbot wrote it (Al Yasmini, Alyasmini). Almost all the test answers wanted that.
- **Student and employee numbers are hidden,** though the test sets count that as a mistake. They point to one person.
- **A date is hidden only when it is a birth date.** Hiding every date would break most questions.
- **The practice chatbot is a script.** The demo needs no key and no network, and always works the same way.
- **No browser extension yet.** The engine has to earn trust first.
- **Sitr is copied from, not imported.** Both stay free of dependencies.
