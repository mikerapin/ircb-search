#!/usr/bin/env python3
"""Read the comics and their minutes out of an episode's own show notes.

Used by `export_data.py` for an episode the upstream table has not reached yet. The table is
built from these same notes, by a weekly GitHub Action in mikerapin/ircb-parsed-notes, so
when that job is late the comics are already sitting in the feed:

    <li>00:07:42 - Endeavour</li><li>00:55:31 - Discord Picks</li><li>01:13:14 - Wrap</li>

Only that timestamp list is read. The table also guesses at comics named in the prose with a
language model, and this doesn't try to: a missing guess arrives with the table, a wrong one
would be on the site until then.

NOT_A_COMIC is the upstream list (`get_non_comic_tags` in get_comics.py), kept the same so the
rows don't change under an episode when the table catches up, plus a line for the headings it
has never had to drop.
"""
import html
import re

from panel_line import BLOCK, TAG

STAMP = re.compile(r"^\s*(\d{1,2}(?::\d{1,2}){1,2})\s*[-–—]\s*(.+?)\s*$")
# Headings the table keeps as comics, so export_data.py drops them from its rows too.
TABLE_HEADINGS = r"honou?rable mentions?|\bupdate$"
NOT_A_COMIC = re.compile("|".join((
    r"last week in comics", r"intro", r"\bstart\b", r"wrap", r"credits", r"picks",
    r"interview with", r"chatting with", r"ircb", r"kickstarters", r"top of (?:our|the|your) pile",
    r"west michigan weather watch", r"big news", r"\bbreak\b", r"podcast", r"reading", r"warning",
    r"listener", r"been digging",
    TABLE_HEADINGS,
)), re.I)


def stated_comics(notes: str, show_id: str, url: str) -> list[dict]:
    """Rows shaped like public_feed_comics.xlsx, or [] when the notes list no timestamps."""
    text = html.unescape(TAG.sub("", BLOCK.sub("\n", notes or "")))
    rows, seen = [], set()
    for line in text.splitlines():
        m = STAMP.match(line)
        if not m:
            continue
        stamp, label = m.groups()
        if "goodreads" in label.lower():      # "Goodreads Book of the Month - Saga" is Saga
            label = re.split(r"\s[-–—]\s", label, maxsplit=1)[1:]
            label = label[0].strip() if label else ""
        if not label:
            continue
        if NOT_A_COMIC.search(label) or label in seen:
            continue
        seen.add(label)
        h, mins, secs = (["00"] + stamp.split(":"))[-3:]
        rows.append({"comic": label, "show_id": show_id, "segment": "Timestamps",
                     "timestamp": stamp, "direct_url": f"{url}?t={h}h{mins}m{secs}s"})
    return rows


def _selfcheck() -> None:
    # EP. 545's notes as the feed carries them, the first week the table missed in December 2026.
    real = ('<p>Mike, Nick, and Kait discuss one-volume manga.</p><p><strong>Timestamps:</strong>'
            '</p><ul><li>00:00:00 - Start</li><li>00:00:58 - I Want to Eat Your Pancreas</li>'
            '<li>00:10:25 - A Nick White Update</li><li>00:18:31 - Solanin</li>'
            '<li>00:45:02 - Discord Picks</li>'
            '<li>00:45:24 - X-O Manowar: Black, White, &#38; Gold #3</li>'
            '<li>01:00:32 - Wrap</li></ul><p><strong>Panel:</strong> Mike Rapin<br>'
            '<strong>Editor:</strong> Zander Riggs</p>')
    got = stated_comics(real, "id", "https://x.test/ep")
    assert [r["comic"] for r in got] == [
        "I Want to Eat Your Pancreas", "Solanin", "X-O Manowar: Black, White, & Gold #3"], got
    assert got[0] == {"comic": "I Want to Eat Your Pancreas", "show_id": "id",
                      "segment": "Timestamps", "timestamp": "00:00:58",
                      "direct_url": "https://x.test/ep?t=00h00m58s"}, got[0]

    # The 2026 notes that used <br> instead of a list, a mm:ss stamp, and a dash in the title.
    br = "<p>00:00 - Intro<br />12:30 – 1989nk - Sweethearts<br>1:02:03 — Klaus</p>"
    assert [(r["comic"], r["direct_url"][-10:]) for r in stated_comics(br, "i", "u")] == [
        ("1989nk - Sweethearts", "=00h12m30s"), ("Klaus", "t=1h02m03s")]

    good = ("<li>0:01 - Goodreads Theme of the Month: Free comics</li>"
            "<li>0:02 - Goodreads Book of the Month - Saga</li>")
    assert [r["comic"] for r in stated_comics(good, "i", "u")] == ["Saga"]

    assert stated_comics("<p>We talk about Saga for an hour.</p>", "i", "u") == []
    assert stated_comics(None, "i", "u") == []
    print("show_notes: all checks pass")


if __name__ == "__main__":
    _selfcheck()
