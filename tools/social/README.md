# guidetothai daily social kit

`make_social.py` turns one JSON spec (written from the day's blog post) into:

| File | Size | Use |
|---|---|---|
| post1.png | 1080×1350 | Instagram post: hook / cover |
| post2.png | 1080×1350 | Instagram post: checklist / key facts |
| captions.md | — | captions + hashtags, and talking points for the owner's own daily video |

The daily run makes posts only (no reel). A voiced reel is still possible: add a `reel` block to the spec (see git history of specs/2027-01-02.json).

## Run

```
pip install -r requirements.txt edge-tts --break-system-packages
# behind the session's HTTPS proxy, let edge-tts trust its CA once:
C=$(python3 -c "import certifi;print(certifi.where())"); grep -q ccr-added $C || { echo "# ccr-added" >> $C; cat ~/.ccr/ca-bundle.crt >> $C; }
python3 tools/social/make_social.py tools/social/specs/YYYY-MM-DD.json --out social-out/YYYY-MM-DD
```

The output folder is not committed (binaries). Only the spec is.
If the voice service can't be reached, the reel is made silent and the JSON result says `"voiced": false`.

## Spec

See `specs/2027-01-02.json` for a full example.

- `post1`: `kicker`, `title` (≤ 45 chars), `highlight` (WHOLE words copied exactly from the title, shown in orange), `subtitle` (≤ 140 chars), `cta`.
- `post2`: `kicker`, `title`, `items` (3–5 short lines, ≤ 48 chars each), `note` (optional), `footer`.
- `talk`: 4–6 short Arabic talking points for the owner's own daily video about the article (hook first, WhatsApp call to action last).
- optional `reel.voice`: `male` | `female`. `reel.scenes`: 5–6 scenes. Each: `text` (≤ 30 chars, big), `highlight` (whole words from `text`), `sub` (≤ 80 chars), `say` (the voiceover line, Gulf-friendly Arabic, ≤ 2 short sentences). The last scene has `"cta": true` and shows the WhatsApp number and site.
- `captions`: `post1`, `post2` (Arabic, end with the WhatsApp number written +66638259901 with no spaces), `hashtags` (6–8).

Rules: every fact must come from the day's article. Medical: no cure or guaranteed result, results vary, the doctor decides, never advise stopping medicines.
