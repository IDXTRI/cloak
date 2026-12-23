# Design

```
your text -> detect.py + names.py -> wall.py -> what the chatbot sees
the answer -> restore.py (with the wall's table) -> your answer
```

| File | Job |
|---|---|
| `text.py` | Reads Arabic digits as 0-9 and ignores vowel marks, while remembering where each letter was. |
| `detect.py` | Finds numbers, emails, addresses, secrets, birth dates, car plates, network addresses, computer names and user names. |
| `names.py`, `names.txt` | Find names from a word list (Arabic and Latin spellings side by side) and from hints nearby: a title, "my name is", a signature. |
| `standins.py` | The invented names and the shapes of the codes. |
| `wall.py` | Keeps the table of one conversation. |
| `restore.py` | Finds stand-ins in an answer, also altered ones. |
| `bot.py` | The practice chatbot. It gets only the text that would leave, and bends stand-ins on purpose. |
| `server.py`, `web/` | The page. |

## Rules

- **Once hidden, hidden everywhere.** If one sentence shows that a word is a name, it is hidden in the whole conversation.
- **A name is swapped part by part.** Sarah Al-Qahtani and her father Khalid Al-Qahtani keep a shared family name.
- **One person, one stand-in, in both scripts.** سارة and Sarah are the same entry.
- **An initial becomes another initial.** "R. K. Venkataraman" loses the R and the K too. They come back only beside a name.
- **Code numbers start at 101 and never repeat in a conversation.** The number finds the entry even if the rest of the code is mangled.
- **A guess is shown as a guess.** If the answer uses a spelling you never typed, the page underlines it.

- **A key is known by its shape or its place.** Random characters after a prefix, after a word like "secret", or in the line after somebody asks for the password.
- **Not every network address is private.** Your own PC (127.0.0.1), network masks and the well-known public ones (8.8.8.8) stay visible, and so do numbers after a word like "version".
- **A plate needs a car.** The same letters and digits could be an order number, so a word about a car must be on the same line, except for spaced Arabic letters.

## The page

- It listens on 127.0.0.1 only. Requests from other websites are refused, using the Host header and a key that changes at every start.
- The browser is told not to load from or send to anywhere else.
- Your text is never written to disk or logged. The browser remembers only your language and the night setting. Half-typed names leave no trace.
- Your browser's spell check is off in the text box, because some browsers send text away to check it.
