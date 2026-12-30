#!/usr/bin/env python3
"""Give an UNTITLED community map a real name, and credit its author.

The editor ships submissions as `untitled.map` with `name: UNTITLED` and no
`author:` line at all. Two of those in the queue at once collide on the file
path AND on the display name, and a map with no author silently credits
-BACKROOMS- instead of the person who drew it.

Rather than invent a naming scheme, this borrows the one the game already uses
for procgen levels: cur_map_name() in sh_src/m_main.c builds a pronounceable
8-char name out of four consonant-vowel pairs hashed from the level seed. The
generator here is a straight port, seeded from crc32(author + grid) instead of
the procgen seed, which buys two things: the same map always gets the same name
(re-running this is a no-op), and two different untitled maps never land on the
same one.

The name is a machine name, not the author's name for their level. It is there
so the map can ship at all; swapping it for something they like later is a
one-line edit to the `name:` field.

  tools/name_map.py maps/community/untitled.map --author axolotlinahoodie-hub
  tools/name_map.py maps/community/untitled.map --author foo --dry-run
"""
import argparse
import os
import re
import sys
import zlib

# sh_src/m_main.c cur_map_name(): CONS[] 12 entries, VOWS[] 5, Knuth mix.
CONS = "BDKLMNPRSTVZ"
VOWS = "AEIOU"
PLACEHOLDERS = {"", "UNTITLED", "UNNAMED", "NEW MAP", "NONAME"}


def phonemic(seed):
    """Four consonant-vowel pairs from a 32-bit seed. Port of cur_map_name()."""
    h = (seed * 2654435761) & 0xFFFFFFFF
    out = []
    for _ in range(4):
        out.append(CONS[h % 12]); h //= 12
        out.append(VOWS[h % 5]);  h //= 5
        h ^= h >> 7
    return "".join(out)


def grid_of(text):
    """The [grid] section, or the whole file if it has none. Seeding on the
    grid and not the header keeps the name stable when the header is rewritten
    (including by this script, so a second run is idempotent)."""
    return text.split("[grid]", 1)[1] if "[grid]" in text else text


def name_for(text, author):
    return phonemic(zlib.crc32((author + grid_of(text)).encode("utf-8")))


def field(text, key):
    m = re.search(r"(?m)^%s:[ \t]*(.*)$" % re.escape(key), text)
    return m.group(1).strip() if m else None


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mapfile")
    ap.add_argument("--author", required=True,
                    help="GitHub handle of the submitter, for the author: line")
    ap.add_argument("--dry-run", action="store_true",
                    help="print what would change and touch nothing")
    ap.add_argument("--force", action="store_true",
                    help="rename even if the map already has a real name")
    a = ap.parse_args()

    if not os.path.isfile(a.mapfile):
        sys.exit("name_map: no such file: %s" % a.mapfile)
    text = open(a.mapfile, encoding="utf-8").read()

    cur = (field(text, "name") or "").strip()
    had_author = field(text, "author")
    # A map can need the author backfilled WITHOUT needing a name: every one of
    # the five maps in the queue arrived already named but with no author: line
    # at all, which credits -BACKROOMS- instead of the person who built it.
    # Renaming and crediting are separate jobs; do whichever is missing.
    rename = a.force or cur.upper() in PLACEHOLDERS
    if not rename and had_author:
        print("name_map: %s is already called %r and credits %s, nothing to do "
              "(--force to rename anyway)" % (a.mapfile, cur, had_author))
        return 0

    new = name_for(text, a.author) if rename else cur
    out = text

    # name: — present or not, the file must end up with exactly one.
    if rename:
        if re.search(r"(?m)^name:", out):
            out = re.sub(r"(?m)^name:[ \t]*.*$", "name: " + new, out, count=1)
        else:
            out = re.sub(r"(?m)^(size:)", "name: %s\n\\1" % new, out, count=1)

    # author: — only filled when missing, never overwritten.
    if not had_author:
        if re.search(r"(?m)^role:", out):
            out = re.sub(r"(?m)^(role:[ \t]*.*)$", "\\1\nauthor: %s" % a.author,
                         out, count=1)
        else:
            out = re.sub(r"(?m)^(size:)", "author: %s\n\\1" % a.author, out, count=1)

    # The leading `# <filename>` comment, so it matches where the file lands.
    if rename:
        newbase = new.lower().replace(" ", "_") + ".map"
        out = re.sub(r"(?m)\A#[ \t]*.*\.map[ \t]*$", "# " + newbase, out, count=1)
        newpath = os.path.join(os.path.dirname(a.mapfile), newbase)
    else:
        newpath = a.mapfile

    print("  name:   %-14s -> %s" % (cur or "<none>", new))
    print("  author: %-14s -> %s" % (had_author or "<none>",
                                     had_author or a.author))
    print("  file:   %s -> %s" % (a.mapfile, newpath))
    if a.dry_run:
        print("name_map: dry run, nothing written")
        return 0
    if os.path.exists(newpath) and os.path.abspath(newpath) != os.path.abspath(a.mapfile):
        sys.exit("name_map: %s already exists, refusing to clobber" % newpath)

    open(a.mapfile, "w", encoding="utf-8").write(out)
    if os.path.abspath(newpath) != os.path.abspath(a.mapfile):
        os.rename(a.mapfile, newpath)
    print("name_map: wrote %s" % newpath)
    return 0


if __name__ == "__main__":
    sys.exit(main())
