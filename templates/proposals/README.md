# Checkpoint proposals

Before each checkpoint, write `RUN/proposals/<checkpoint>.json`, then run:

```
python -m engine review RUN <checkpoint>
```

That builds `RUN/reviews/<checkpoint>.html`: a page showing how the system got here, a score chart, and a table of options with recommendations pre-ticked. The reviewer picks, writes a one-line reason, and downloads a decision file. Record it with:

```
python -m engine decide RUN <checkpoint> <checkpoint>-decision.json
```

## Format

```json
{
  "checkpoint": "cp3",
  "question": "Which concepts should we test first?",
  "path": [{"step": "Angles ranked", "detail": "18 angles from 6 interviews"}],
  "columns": ["avatar", "desire", "awareness", "format", "proof"],
  "pick": {"min": 2, "max": 3},
  "options": [
    {"id": "C1", "title": "One-line angle", "score": 71.2, "recommended": true,
     "why": "Why the system recommends it", "risks": "What could go wrong",
     "fields": {"avatar": "...", "desire": "..."},
     "evidence": ["Interview 3: \"quote\"", "Call 7: objection overcome"]}
  ],
  "notes": ["Anything the reviewer should know before choosing"]
}
```

## What each checkpoint shows

| Checkpoint | Reviewer | Options are | Columns to show | Pick |
| --- | --- | --- | --- | --- |
| cp1 | Founder | Avatars from the building blocks | problem, awareness, value, beliefs to shift, offer | 2 to 4 |
| cp2 | Ads expert | Reference ads and videos, plus complaint themes | type, format, hook, label, source | 3 to 8 |
| cp3 | Ads expert + founder | Concepts from the concept matrix, all producible per production.json | avatar, desire, awareness, format, messenger, proof, production | 2 to 3 |
| cp4 | Ads expert | Finished scripts | length, best hook, proof, lint alerts left | all that pass |
| cp5 | Ads expert | Live concepts with results | hook rate, hold rate, cost per lead, action | any |

Every option needs evidence. Without evidence, don't recommend it.
