# Content review and administration

The seed has 785 entries derived from historical reference tables and 22 separately sourced milestones. Each JSON record includes a URL. The table entries were extracted from actual source rows, filtered for ambiguous repeat matchups and checked structurally. The verified flag on this corpus means supported by a source row or milestone reference. It does not mean every date, transliteration, first-release convention or sentence has had a second human review. Treat this as a sourced starter corpus pending editorial review before public competition. No invented filler or runtime AI is required.

The table sources are Wikipedia contributors’ lists of Indian presidents, UN members, Wimbledon gentlemen’s singles champions, FIFA World Cup finals, Best Picture films, Eurovision winners, Turing Award recipients, Miss Universe titleholders and Nobel laureates in Literature, Physics and Economic Sciences. Source links stay attached to records. See each article’s history for contributors and revisions. The extraction uses names, years and relationships with separately written templates. Observe [Wikimedia reuse terms](https://foundation.wikimedia.org/wiki/Policy:Terms_of_Use) and [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) for applicable material. Examples of milestone references include [CERN](https://home.cern/science/computing/the-birth-of-the-web/short-history-web/) and [Apple](https://www.apple.com/newsroom/2007/06/28iPhone-Premieres-This-Friday-Night-at-Apple-Retail-Stores/).

Use the checked-in JSON for setup. The offline extraction scripts document the original process and depend on Beautiful Soup and local copies of the table pages under .cache, named after the article slug with .html appended. They are unnecessary at runtime. Source pages can change. Re-extract to a separate review checkout and diff records before importing. Never overwrite the live corpus from a fresh scrape.

## Adding facts

Use UTF-8 JSON arrays or CSV with headers. See [milestones](../data/milestones.json). Required fields are id, category, subject, event, year, source, region and notes. Use a stable new id for each version. Supply pre, post and exact wording as appropriate. Set difficulty from 1 to 5, precision to year, and verified to false until checked. Only verified facts enter generation. For an office or period, set inclusive start and end years for which the condition holds on December 31 and put the active statement in post. Leave end blank for an ongoing period. Numeric category order is World Events, Technology, Sports, Movies, Music, Science, Economy and Pop Culture, starting at zero.

The engine computes sets of feasible years. Pre excludes the event year, post includes it, between includes the first and excludes the second milestone, exact uses one year and active includes each year-end within the interval. Prize years use the year assigned by the prize body. Best Picture uses the film release year in the awards table. The first clue must leave multiple options. An exact event can anchor the intersection of all eight categories. Review the clues for phrasing and recognisability as well as set arithmetic. Early technology, music and economics need more varied coverage. The generator cannot determine whether a natural-language assertion or source is trustworthy.

## Operator commands

Run in backend with a private database role. There is no public admin route.

| Command following python manage.py | Effect |
|---|---|
| init | Load bundled data, achievement definitions and schedule |
| import path.csv or import path.json | Validate records and insert or update unused facts in a transaction |
| review | List unverified entries. Reimport reviewed versions with verified true |
| coverage | Count each category by historical era and report gaps |
| validate | Check facts and report candidate counts, errors, difficulty and uniqueness per active puzzle |
| schedule 35 | Extend the UTC schedule and replenish the reserve |
| preview 3 | Print the next three puzzles including private solutions. Restrict logs |
| reports | Review reports with the original clue text |
| replace YYYY-MM-DD | Swap a future puzzle for a validated reserve |
| retire FACT_ID | Withdraw a bad version and regenerate affected upcoming puzzles. Wait for a live puzzle to close first |

Import a correction under a new ID and retire the old version. Neither the CLI nor the scheduler edits a published clue in place. Do not run the original init again after retiring bundled content. Keep anonymised notes on corrections. Year summaries are available only for closed puzzles and are deliberately excluded from search indexing until longer original articles exist.
