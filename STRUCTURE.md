# Structure

| Folder | What it holds |
| --- | --- |
| `constitution/` | The Namibian Constitution, one file per Article (`art-021.md`) |
| `acts/<year>/<NNN>-<slug>/` | An Act, by its year and number: Namibian Acts from 1990, and South African and South West African Acts in force in Namibia before that, e.g. `acts/1996/001-married-persons-equality/`, `acts/1977/051-criminal-procedure/` |
| `ordinances/<year>/<NNN>-<slug>/` | A South West Africa Ordinance, e.g. `ordinances/1973/020-accommodation-establishments-and-tourism/` |
| `proclamations/<year>/<NNN>-<slug>/` | A Proclamation (`ag-` for the Administrator-General's AG series), e.g. `proclamations/1985/ag-031-.../` |
| `subsidiary/<year>/<NNN>-<slug>/` | Regulations and rules, by the year and number of the Government Notice that made them, e.g. `subsidiary/2024/380-regulations-relating-to-terms-and-conditions-of-selection-comm/` |

Each folder holds one file per section (`sec-011.md` is section 11; `sec-051-a.md` is section 51A), regulation
(`reg-003.md`), rule (`rule-003.md`) or schedule (`sch-01.md`), the long title (`long-title.md`), and a `README.md`
with the source, the day the version took effect and the publisher's note on the law's commencement and amendments.
No folder holds more than 1,000 entries.

## Dates

Each version is one commit, dated 12:00 Africa/Windhoek on the day it took effect, which its `In-force:` trailer
repeats; `In-force-basis:` quotes where that day comes from. For the Legal Assistance Centre's texts it is the latest
commencement day LAC's header gives for the law or for an amending law whose changes the text includes ("brought into
force on 15 July 1996 by GN 154/1996"). Amendments LAC says are not yet in force are not in the text. A law whose
header gives no such day, or names a later amending law without one, is held (`data/held.json`). Git cannot store
dates before 1970: such commits are dated 1970-01-01, the real day in the subject and the `In-force:` trailer.

No date in this repository is the day we downloaded anything.
