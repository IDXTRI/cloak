# Test texts and scores

Every person, number and address here is invented. The IDs, IBANs and cards were made by `make_numbers.py`, so they pass their checksums but belong to nobody on purpose. The keys are random letters in the shape of real keys and open nothing.

| Folder | What it is |
|---|---|
| `practice`, `practice2` | 60 and 150 texts I tuned on. Their scores mean little. |
| `heldout` | First sealed set: 130 texts, 90 chatbot answers. |
| `heldout2` | Second sealed set: 110 texts, 80 chatbot answers. |
| `heldout3` | Third sealed set: 110 texts, 80 chatbot answers. |
| `heldout4` | Fourth sealed set: 120 texts, 80 chatbot answers, now with birth dates and car plates. |
| `heldout5` | Fifth sealed set: 120 texts, 80 chatbot answers. |
| `heldout6` | Sixth sealed set: 120 texts, 80 chatbot answers. |
| `heldout7` | Seventh sealed set: 140 texts, 90 chatbot answers, now with network addresses, computer names and user names. The score in the README. |

An AI model wrote the sealed sets from a description of the task, without seeing the engine. The order is in the git history: texts committed, engine frozen, score taken, only then were the misses read.

- `first-score.txt` is the fair score, taken before any miss was read.
- `heldout7` has only a first score: the engine has not changed since.
- `previous-engine.txt`, in `heldout4` to `heldout7`, is the engine before that one (commits `8bf25f3`, `e237191`, `2887952` and `b3f58d7`) on the same texts. It had not seen them either, so the two compare fairly.
- `after-fixes.txt` is the same set after I fixed what I saw. It is not a fair score.

```
python bench/score.py heldout7          # add --show to list the misses
python bench/speed.py practice-x5
```

The line `without*` leaves out network addresses, computer names and user names, which the older sets did not mark. In those sets they count as false alarms.

**Hidden** means every letter and digit that identifies someone is gone. **Partly** means some of it stayed, such as a house number.

The scorer changed slightly after the first set: the family word آل no longer counts as part of a name, and the answer table fills in the other spelling of a name, as the engine does.

## The answers

They are written against one fixed table (`fixed_wall` in `score.py`):

| Real | Stand-in |
|---|---|
| سارة / Sarah | لجين / Lujain |
| خالد / Khalid | فراس / Firas |
| عمر / Omar | مازن / Mazen |
| القحطاني / Al-Qahtani | الياسميني / Al-Yasmini |
| الدوسري / Al-Dossari | المرجاني / Al-Murjani |
| Emily Carter | Rowena Ashcombe |

plus the codes 101 to 109. "Exact" answers use the stand-ins as they are, "changed" ones alter them, and "none" ones hold no stand-in and must stay as they are.
