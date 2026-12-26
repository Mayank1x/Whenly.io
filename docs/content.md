# Content review and administration

The 9,360 sourced records include 785 table entries, 22 milestones, 2,880 records in [history.json](../data/history.json), 49 in [incidents.csv](../data/incidents.csv), 5,501 in [annual.csv](../data/annual.csv) and 123 in [highlights.csv](../data/highlights.csv). Each record links to its source. Difficulty 4 and 5 material is reserved for further reading, with an exception for Nobel Peace Prize entries when a year has no easier world event.

The expansion uses the [UNESCO World Heritage List](https://data.unesco.org/explore/dataset/whc001/), [Nobel Prize API](https://api.nobelprize.org/2.1/nobelPrizes?limit=1000) and Wikipedia contributors’ historical articles and tables. The date for a heritage site refers to inscription, not construction. A prize year refers to the assigned award year. The new film tables distinguish US studio releases from general release years. Verify the source terms and attribution before commercial publication.

The verified flag records source matching. The extraction checks table columns or the presence of the expected year in the opening paragraphs of a named reference. These checks do not verify every claim, sentence or release convention. The corpus still needs human editorial review before public competition. The landmark draft file includes rejected candidates. Only exported CSV and JSON files are imported. No runtime AI is required.

Every new round uses eight verified events from its answer year, one per category. Missing categories disqualify the year. Validation rejects mismatched years, secondary facts and text containing the answer year. Relative predicates are supported only for archival validation.

The daily scheduler checks each event subject against previous and scheduled clues for that year and category. It prefers unused subjects, then the least recently used. Difficulty breaks ties and the easiest selected hint opens the round. Practice has three editions per year with different subjects in every category. Each player cycles through the editions independently. The generator saves easy subjects for later rounds of the same year. For older installations, import the new records with `python manage.py import ../data/highlights.csv` from backend. If a year has a hard opening, new practice requests for that year can use three cached introductory editions. Existing attempts and shared links keep their original clues. A retry with the same request key returns the original attempt.

The annual snapshot covers 1900 through 2025. The incidents file adds 24 events from 2026. The current UTC year is playable as soon as all eight categories are covered. Film awards use the year of the ceremony when the clue describes winning the award. [annual.py](../data/annual.py) extracts names and dates from Wikipedia contributors’ category lists and tables, plus the NASA solar and lunar eclipse catalogs by Fred Espenak. The source URLs in the CSV identify each page. Years for songs and novels follow their source categories, which can refer to composition or publication. Event matching is automated and can inherit errors from the source. Review individual clues and source licensing before public release. Use the checked-in CSV for installation. The optional offline builder needs cached source HTML and Beautiful Soup.

For each new calendar year, add three or more distinct subjects per category using events that have already happened. Run `python manage.py coverage` after importing to check the playable hints in every year and category. Run the rotation test, load the new snapshot with expand and validate all editions. Daily scheduling skips years without complete coverage.

The table sources are Wikipedia contributors’ lists of Indian presidents, UN members, Wimbledon gentlemen’s singles champions, FIFA World Cup finals, Best Picture films, Eurovision winners, Turing Award recipients, Miss Universe titleholders and Nobel laureates in Literature, Physics and Economic Sciences. Source links stay attached to records. See each article’s history for contributors and revisions. The extraction uses names, years and relationships with separately written templates. Observe [Wikimedia reuse terms](https://foundation.wikimedia.org/wiki/Policy:Terms_of_Use) and [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) for applicable material. Examples of milestone references include [CERN](https://home.cern/science/computing/the-birth-of-the-web/short-history-web/) and [Apple](https://www.apple.com/newsroom/2007/06/28iPhone-Premieres-This-Friday-Night-at-Apple-Retail-Stores/).

Use the checked-in JSON for setup. The offline extraction scripts document the original process and depend on Beautiful Soup and local copies of the table pages under .cache, named after the article slug with .html appended. They are unnecessary at runtime. Source pages can change. Re-extract to a separate review checkout and diff records before importing. Never overwrite the live corpus from a fresh scrape.

## Adding facts

Use UTF-8 JSON arrays or CSV with headers. See [milestones](../data/milestones.json). Required fields are id, category, subject, event, year, source, region and notes. Use a stable new id for each version. Supply pre, post and exact wording as appropriate. Set difficulty from 1 to 5, precision to year, and verified to false until checked. Only verified facts enter generation. For an office or period, set inclusive start and end years for which the condition holds on December 31 and put the active statement in post. Leave end blank for an ongoing period. Numeric category order is World Events, Technology, Sports, Movies, Music, Science, Economy and Pop Culture, starting at zero.

Prize years use the year assigned by the prize body. Best Picture uses the film release year in the awards table. Review event dates, phrasing and recognisability against each source before publishing.

## Operator commands

Run in backend with a private database role. There is no public admin route.

| Command following python manage.py | Effect |
|---|---|
| init | Load bundled data, achievement definitions and schedule |
| expand | Import history and incident files. Convert today's legacy clues in place and replace legacy future, practice and reserve puzzles in a transaction. Past daily puzzles and old challenge links remain available. |
| import path.csv or import path.json | Validate records and insert or update unused facts in a transaction |
| review | List unverified entries. Reimport reviewed versions with verified true |
| coverage | Check for three distinct playable hints per category for each year through the current UTC year |
| validate | Check facts and report candidate counts, errors, difficulty and uniqueness per active puzzle |
| schedule 35 | Extend the UTC schedule and replenish the reserve |
| preview 3 | Print the next three puzzles including private solutions. Restrict logs |
| reports | Review reports with the original clue text |
| replace YYYY-MM-DD | Swap a future puzzle for a validated reserve |
| retire FACT_ID | Withdraw a bad version and regenerate affected upcoming puzzles. Wait for a live puzzle to close first |

Import a correction under a new ID and retire the old version. Only the one-time legacy conversion in expand edits today's published clues in place. Do not run the original init again after retiring bundled content. Keep anonymised notes on corrections. Year summaries are available only for closed puzzles and are deliberately excluded from search indexing until longer original articles exist.

## Category rounds and expanded sources

The additional events in data/extra.csv come from dated film, music, sport and device tables. Each row has a source URL. Rebuild offline with data/extra.py after saving the referenced pages as .cache/new-sources/<article_slug>.html. The parser uses Beautiful Soup and compares normalized subjects against the older datasets. Review any changed source table layouts before importing. The source snapshots are not required for gameplay.

Mixed practice and category rounds use three verified collection puzzles per year. Category rounds take one event in the chosen subject from each edition. A separate mode on the attempt preserves subject and range for replays and challenges. New collections are generated on first use. Keep the three edition IDs stable for existing attempts. For a content refresh, version the collection and retain the old version for active links.

The default category range starts at 2000. Players can also select all years. Misses show Earlier or Later. The year bounds follow previous guesses.

## Extended library

For a repeated year in the same practice mode, the API alternates collection and library packs. Each contains three immutable puzzles. The second pack removes previously used subjects where enough events exist. Daily scheduling uses the combined fact catalog for new dates. Existing attempts and scheduled dates retain their original clues.

To rebuild from cached sources run data/annual.py --extended and data/extra.py --extended, then data/library.py. The latter reads .cache/nobel-latest.json from https://api.nobelprize.org/2.1/nobelPrizes?limit=1000 and cached Wikipedia singles finals tables for the French Open (both draws) and Australian Open (women). The output is a snapshot. Review changes before import.

Run this in the private Supabase SQL editor to count active player IDs. Guest cookies, tests and bots can count separately. The five-minute measure includes starts, new guesses and clue unlocks, excluding idle tabs. Earlier attempts without an action timestamp use their start time.

```sql
select now() as sampled_at,
 count(distinct "user") filter (where coalesce(last_action, started) >= now()-interval '5 minutes') as playing_5m,
 count(distinct "user") as playing_24h,
 count(distinct "user") filter (where misses > 0 or extras > 0 or score > 0 and finished) as engaged_24h
from game_attempts
where coalesce(last_action, started) >= now()-interval '24 hours';
```

## Three-round daily play

Apply Alembic upgrades before deploying. Import data/releases.csv and run the schedule command. The releases importer reads cached Wikipedia tables under .cache/levels using article slugs as HTML filenames. Each row retains a source URL.

The private daily_puzzles.levels field contains three ordered puzzle IDs and their selection metadata. The scheduler prefers recognizable recent events first, then broader subjects and less obvious events. Only subjects with eligible facts appear. The legacy daily ID is retained for compatibility. Do not use the legacy preview or replace commands to modify a published set.

A correct answer banks up to 1,000 points. The next endpoint requires the current stage to be cleared. Clearing all three counts as a win. Players who run out of guesses or time keep points already earned.

## Catalog expansion to 50,000 records

The 32,068 additions in data/catalogue.csv are a fixed snapshot. Each record carries a source and selection notes. The verified flag means the row passed the source-specific importer and game checks. It does not certify an independent human review. Inspect corrections against the linked source. For a reported date change, retain the old ID for historical attempts and replace its future appearances.

Run data/catalogue.py offline with the input snapshots in .cache/facts. The sources mapping lists the six bulk download locations. Save the following additional pages under these filenames.

- yr1975.html through yr2025.html from the corresponding English Wikipedia year articles. The editorial prompts in data/turning_points.psv require the topic to be present in the year article. A topic match alone does not prove the full statement.
- euro.html from the [European Central Bank](https://www.ecb.europa.eu/euro/intro/html/index.en.html)
- imflist.html from [IMF membership dates](https://www.imf.org/external/np/sec/memdir/memdate.htm)
- worldbank.html from [World Bank Group member countries](https://www.worldbank.org/en/about/leadership/members)

Film facts use year and cast metadata from [Wikipedia Movie Data](https://github.com/prust/wikipedia-movie-data) with title and cast checks against the accompanying summary. Chart dates use [Hot 100 chart metadata](https://github.com/mhollingshead/billboard-hot-100). A chart appearance can follow the release year. The international football results are from [martj42](https://github.com/martj42/international_results). Launch data uses Jonathan McDowell’s [GCAT](https://planet4589.org/space/gcat/). Earthquakes use [USGS reviewed records](https://earthquake.usgs.gov/fdsnws/event/1/) and UTC dates. Artworks use exact dates from [Tate](https://github.com/tategallery/collection). Source files can change, so compare the rebuilt snapshot before deploying it.

Daily eligibility is deliberately narrower than catalog membership. Specialist difficulty 3 records are excluded. Opening clues are tracked separately from optional hints for 365 days. The scheduler first avoids recently used years, then favors fresh openers and prominent milestones. It can reuse a clue when necessary. Spotlight practice packs precede collection and library packs. Older puzzles retain their IDs for active games and challenge links.
