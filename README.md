# Word Up!

A pass-the-phone party game: read the clue out loud, everyone races to guess the word, and the host taps whoever got it first. First to the target score wins.

**Play:** https://robhernandez721-png.github.io/word-up-game/ — or just open `index.html` in a browser.

**Put it on your phone:** open the link, then use **Share → Add to Home Screen** (iPhone) or **⋮ → Install app** (Android). It opens full-screen like an app and works offline after the first visit.

## How it plays

- **Easy:** everyday stuff (umbrella, sneeze, penguin)
- **Medium:** modern life (deadline, spoiler, layover)
- **Hard:** 600+ words everyone knows but rarely says (irony, loophole, nepotism, schadenfreude)
- **Mix:** a bit of everything
- **Hint:** first tap shows the letter count, second tap shows the first letter
- **Reveal:** shows the answer plus any "also accept" answers
- **Take turns reading:** each word, a different player reads the clue and sits out guessing. Or pick **One host** if someone just wants to run the game.
- **Timer (optional):** 30, 45, or 60 seconds per word, with warning beeps for the last five seconds and an automatic reveal when time runs out
- **Scoring:** tap a player to give them the point; the answer shows automatically. **Undo** reverses a mis-tap.
- Words don't repeat until you've played the whole list, even across games on the same device
- Your group and settings are remembered, and a game in progress survives closing the page; you'll be offered **Resume** next time
- The screen stays awake during a game on phones that support it

## Adding or editing words

All words live in [`words.js`](words.js). Each entry looks like this:

```js
{ word: "loophole", pos: "noun", clue: "A gap in the rules that lets you get around them legally." },
{ word: "stalemate", pos: "noun", clue: "A situation where neither side can win or make a move.", alt: ["deadlock", "standoff"] },
```

**The rules for a good word**

1. **People actually know it.** Difficulty comes from the clue, not obscure vocabulary. If most adults wouldn't recognize the word, it doesn't belong at any level.
2. **The clue points to one answer.** Add fair alternatives to `alt` instead of making the clue vaguer.
3. **The clue doesn't give it away.** It can't use the word, a piece of it ("rain" for *rainbow*), or an `alt` answer.
4. **Read it aloud.** Clues are one sentence, 20 to 140 characters, and easy to say.

**Before you commit**, run:

```sh
node scripts/check-words.js        # required: duplicates, near-duplicates, clue leaks, length
python3 scripts/word_frequency.py  # optional: how common each word is (pip install wordfreq)
```

`check-words.js` also runs automatically on every push and pull request.

`word_frequency.py` scores each word on the Zipf scale using real modern English (subtitles, social media, news, web). Words below a level's floor are flagged for a human to decide on. Some well-known words score low because people rarely write them (*icicle*, *jaywalk*), and very new words may be missing entirely (*doomscrolling*).

### Finding new words

Rather than inventing words from memory, pull candidates from real usage data:

```sh
pip install wordfreq simplemma english-words better-profanity
python3 scripts/find-candidates.py hard                       # 60 most common unused words for Hard
python3 scripts/find-candidates.py hard --random --seed 3     # a random batch from across the range
python3 scripts/find-candidates.py medium --include-new       # also newer words dictionaries lack (flagged)
```

It lists words in the level's frequency range and skips:
- words already in the bank, or look-alikes of them
- plurals and other inflections
- names
- profanity
- words not found in a dictionary

That still leaves about 10,000 candidates per level. The script only shortlists. You still choose the words that make good rounds, write the clues, and run `check-words.js`.

## Development

```sh
npm install                 # one time: installs the browser test runner
npx playwright install chromium
npm test                    # browser tests: setup, words, rounds, timer, scoring, resume, offline, layout
npm run serve               # play locally at http://localhost:4173
```

CI runs the word check and the browser tests on every push and pull request.

## Hosting

Every push to `main` publishes the game to GitHub Pages automatically.

After you change the game, players get the new version the second time they open it, because the first launch loads the copy saved for offline play. If you add or rename a file, add it to `FILES` in `sw.js` and bump `CACHE`.
