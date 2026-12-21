#!/usr/bin/env python3
"""Suggest new words for the bank, drawn from how often people actually use them.

Walks wordfreq's list of the most common English words (built from subtitles,
social media, news, Wikipedia and web text) and keeps words that:
  - fall in the frequency band for the chosen difficulty (Zipf scale),
  - are plain lowercase words of a sensible length,
  - are base forms, not inflections ("leaders" -> "leader" is skipped),
  - are in a dictionary and not names or places (only listed capitalized);
    --include-new also shows newer words the dictionaries lack, flagged,
  - are not profanity,
  - are not already in words.js and don't look like a word that is
    (same stem rule as scripts/check-words.js).

It does not write clues or decide whether a word makes a fun round. The output
is a shortlist: pick the good ones, write clues, add them to words.js, then run
`npm run check-words` and `python3 scripts/word_frequency.py`.

Setup: pip install wordfreq simplemma english-words better-profanity

Examples:
  python3 scripts/find-candidates.py hard
  python3 scripts/find-candidates.py medium --count 100 --min-zipf 3.2
  python3 scripts/find-candidates.py hard --random --seed 7 > /tmp/batch.txt
  python3 scripts/find-candidates.py easy --include-new
"""
import argparse
import json
import random
import re
import subprocess
import sys
from pathlib import Path

try:
    import simplemma
    from better_profanity import profanity
    from english_words import get_english_words_set
    from wordfreq import top_n_list, zipf_frequency
except ImportError as e:
    sys.exit(f"Missing package ({e.name}). Run: pip install wordfreq simplemma english-words better-profanity")

# Frequency bands and minimum lengths per level. Chosen from what the current
# bank uses (roughly its 10th-90th percentile), shifted a little upward so new
# picks lean familiar. Difficulty mostly comes from the clue, so the bands overlap.
LEVELS = {
    "easy":   {"min_zipf": 3.4, "max_zipf": 5.0, "min_len": 3},
    "medium": {"min_zipf": 3.0, "max_zipf": 4.6, "min_len": 4},
    "hard":   {"min_zipf": 2.6, "max_zipf": 4.3, "min_len": 6},
}
MAX_LEN = 14
SCAN = 80000  # how deep into the frequency list to look

# Common words that pass every filter but make poor rounds.
SKIP = set("""
about above across after again against almost along already also although always among another
anyone anything anyway anywhere around because before behind below beneath beside besides between
beyond cannot could during either else enough every everyone everything everywhere except further
hence however indeed instead itself least maybe might myself neither never nobody nothing nowhere
often ourselves perhaps please rather really several should since somebody someone something
sometimes somewhere still such than that their themselves there therefore these thing things those
though through thus toward towards under unless until upon very whatever whenever where whereas
wherever whether which while whoever whom whose within without would yourself yeah okay gonna wanna
""".split())


def load_bank(root):
    out = subprocess.check_output(
        ["node", "-e",
         "const vm=require('vm'),fs=require('fs');const s={window:{}};"
         f"vm.runInNewContext(fs.readFileSync({json.dumps(str(root / 'words.js'))},'utf8'),s);"
         "process.stdout.write(JSON.stringify(s.window.WORD_BANK))"])
    return json.loads(out)


def stem(w):
    # Keep in sync with stem() in scripts/check-words.js.
    return re.sub(r"(ations?|ing|ers?|ed|ly|ness|ment|ful|less|ous|ism|ist|ity|ic|al|y|e|s)$", "", w)


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("level", choices=LEVELS)
    p.add_argument("--count", type=int, default=60, help="how many to print (default 60)")
    p.add_argument("--min-zipf", type=float)
    p.add_argument("--max-zipf", type=float)
    p.add_argument("--min-len", type=int)
    p.add_argument("--random", action="store_true", help="sample across the band instead of most-common first")
    p.add_argument("--seed", type=int, help="seed for --random, to repeat a batch")
    p.add_argument("--include-new", action="store_true",
                   help="also show words missing from the (older) dictionaries, e.g. 'selfie'; many are names")
    args = p.parse_args()

    cfg = dict(LEVELS[args.level])
    for k in ("min_zipf", "max_zipf", "min_len"):
        if getattr(args, k) is not None:
            cfg[k] = getattr(args, k)

    root = Path(__file__).resolve().parent.parent
    bank = load_bank(root)
    existing = {e["word"].lower() for entries in bank.values() for e in entries}
    for entries in bank.values():
        for e in entries:
            existing.update(a.lower() for a in e.get("alt", []))
    existing_stems = {stem(w) for w in existing if len(stem(w)) >= 4}

    # web2 keeps capitalization: a word listed only as "Texas" is a proper noun.
    cased = get_english_words_set(["web2"], lower=False, alpha=True)
    lower_ok = {w for w in cased if w.islower()}
    proper = {w.lower() for w in cased if w[:1].isupper()} - lower_ok
    dictionary = lower_ok | get_english_words_set(["gcide"], lower=True, alpha=True)

    found = []
    for w in top_n_list("en", SCAN):
        if not (w.isascii() and w.isalpha() and cfg["min_len"] <= len(w) <= MAX_LEN):
            continue
        z = zipf_frequency(w, "en")
        if z > cfg["max_zipf"]:
            continue
        if z < cfg["min_zipf"]:
            break  # the list is sorted by frequency
        if w in SKIP or w in existing or w in proper:
            continue
        if simplemma.lemmatize(w, lang="en") != w:
            continue
        s = stem(w)
        if len(s) >= 4 and (s in existing_stems or any(x.startswith(s) or s.startswith(x) for x in existing_stems)):
            continue
        if profanity.contains_profanity(w):
            continue
        if w in dictionary:
            found.append((z, w, ""))
        elif args.include_new:
            found.append((z, w, "  (new/unlisted: check it's a real word, not a name or slang)"))

    if args.random:
        random.Random(args.seed).shuffle(found)
    picks = found[: args.count]

    print(f"# {args.level}: {len(found)} candidates in Zipf {cfg['min_zipf']}-{cfg['max_zipf']}, "
          f"length {cfg['min_len']}+, showing {len(picks)}", file=sys.stderr)
    for z, w, note in picks:
        print(f"{z:.2f}  {w}{note}")


if __name__ == "__main__":
    main()
