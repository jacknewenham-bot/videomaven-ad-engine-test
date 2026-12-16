# Checkpoint proposals

Before each checkpoint, write `RUN/proposals/<checkpoint>.json`, then run:

```
python -m engine review RUN <checkpoint>
```

That builds `RUN/reviews/<checkpoint>.html`: a page showing how the system got here, a score chart, and a table of options with recommendations pre-ticked. The reviewer picks, writes a one-line reason, and downloads a decision file. Record it with:

```
python -m engine decide RUN <checkpoint> --approve --picks C1,C4 --reviewer "Name" --notes "reason"
```

(Or pass a downloaded decision file instead of the flags.)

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
| cp4 | Ads expert | Finished scripts, before filming | length, best hook, proof, lint alerts left, production | all that pass |
| cp5 | Ads expert | First cuts | length, hook in first 3s, captions, sound off works, fixes | all that pass |
| cp6 | Ads expert | Live concepts with results | spend, cost per result, hook rate, hold rate, action | any |

Every option needs evidence. Without evidence, don't recommend it.
