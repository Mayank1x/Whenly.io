import json, collections, re
from pathlib import Path

p = Path("data/tables.json")
facts = json.loads(p.read_text(encoding="utf8"))
counts = collections.Counter(x["event"] for x in facts)
out = []
for x in facts:
    if (
        counts[x["event"]] > 1
        or x["subject"] == "Birdman or"
        or re.search(r"\d{4}", x["event"])
        or x["year"] < 1900
    ):
        continue
    if x["id"].startswith("Tennis") and (x["year"] < 1922 or "†" in x["event"]):
        continue
    if x["id"].startswith("Computing") and x["year"] > 2024:
        continue
    if x["id"].startswith("Song") and '"' in x["event"]:
        continue
    kind = x["id"].split("-")[0]
    who = x["subject"]
    event = x["event"].replace("against Netherlands", "against the Netherlands")
    x["event"] = event
    if kind in ["Physics", "Literature", "Economics", "Computing", "Cinema"]:
        x["post"] = event + " is this year or earlier."
        x["pre"] = event + " is still ahead."
        x["exact"] = "This is the year listed for " + event[0].lower() + event[1:] + "."
    if kind == "India":
        x["post"] = who + " has taken office as president of India."
        x["pre"] = who + " has yet to begin a term as president of India."
    if kind == "UN":
        x["post"] = who + " has joined the United Nations."
        x["pre"] = who + " has yet to join the United Nations."
    if kind == "Song":
        x["post"] = "“" + who + "” has won Eurovision."
        x["pre"] = "“" + who + "” has yet to win Eurovision."
    if kind == "Football":
        x["post"] = (
            who
            + " has beaten "
            + event.split("against ")[1]
            + " in a men’s World Cup final."
        )
        x["pre"] = event + " is still ahead."
    if kind == "Cinema":
        x["post"] = "“" + who + "” has reached cinemas."
        x["pre"] = "“" + who + "” has yet to reach cinemas."
    out.append(x)
print(len(out))
p.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf8")
