# Ktav Ivri — Paleo-Hebrew fonts

Two open-source font families for the **Paleo-Hebrew alphabet** (כתב עברי קדום),
intended for submission to Google Fonts:

| Family | Style | Modelled on |
|---|---|---|
| **Ktav Ivri** | Lapidary ("print"): straight, even strokes | Carved inscriptions: Siloam tunnel, Mesha-era monuments, seals |
| **Ktav Ivri Cursive** | Ink hand: rounded strokes, slight lean, descenders sweeping left | Ostraca: Lachish letters, Arad, Samaria; Paleo-Hebrew in the Dead Sea Scrolls |

> **Status: early draft (v0.100).** The current glyphs were generated from simple stroke
> skeletons to bootstrap the project. Every letter still needs to be checked and redrawn
> against the primary sources before release.

## Encoding

Unicode does not encode Paleo-Hebrew separately: it is treated as a style of the
**Phoenician** script, block U+10900–U+1091F. The fonts map:

- the 22 letters, U+10900 (alep) … U+10915 (tau)
- numerals U+10916–U+1091B and the word separator U+1091F
- space, no-break space, ZWJ/ZWNJ

To type it, either use a Phoenician keyboard layout, or convert ordinary Hebrew text:
`documentation/specimen.html` contains a small converter (א→𐤀 … ת→𐤕, finals folded,
niqqud dropped).

### Keyboard fonts (personal use)

`fonts/keyboard/` holds **Ktav Ivri Keyboard** and **Ktav Ivri Cursive Keyboard**: copies of
the fonts that also map the ordinary Hebrew letters (U+05D0–U+05EA) to the Paleo-Hebrew
shapes. Type Hebrew on a normal keyboard, choose one of these fonts, and it shows in
Paleo-Hebrew; the text itself stays Hebrew, so it is searchable and reads as square script in
any other font. Final letters use the regular shapes, niqqud and cantillation marks are
hidden, and maqaf and sof pasuq show the word divider.

They are a convenience, not part of the Google Fonts submission: Unicode encodes Paleo-Hebrew
in the Phoenician block, and Hebrew text set in these fonts no longer looks like Hebrew to
anyone who did not choose them. They are rebuilt with `make keyboard`.

- **Mac:** double-click each `.ttf` and click Install in Font Book.
- **iPhone / iPad:** iOS does not open a `.ttf` from AirDrop. AirDrop
  `KtavIvriKeyboardFonts.mobileconfig` instead, then open Settings → Profile Downloaded →
  Install. The profile holds only the two fonts (iOS marks it "Not Verified" because it is
  unsigned); remove it in Settings → General → VPN & Device Management. The fonts work in apps
  that let you choose a font, such as Pages, Keynote and Word.

### Mac keyboard layout

`fonts/keyboard/Paleo-Hebrew.keylayout` types real Paleo-Hebrew (Phoenician block) text, so it
works with the regular Ktav Ivri fonts and shows in Apple's own Phoenician font where these
are not installed. The letters sit on the keys of the standard Mac Hebrew layout; the
final-letter keys type the regular letter, `/` types the word divider 𐤟, and Option gives
the numbers 𐤖 𐤚 𐤛 (1, 2, 3), 𐤗 (10, on 0), 𐤘 (20, on -) and 𐤙 (100, on =). With ⌘ the
keys are US QWERTY, so shortcuts keep working.

To install: copy it to `~/Library/Keyboard Layouts`, log out and back in, then add
**Paleo-Hebrew** in System Settings → Keyboard → Text Input → Edit → + (under Others).

## Building

Everything uses open-source tools ([fontmake](https://github.com/googlefonts/fontmake),
[fontTools](https://github.com/fonttools/fonttools), [skia-pathops](https://github.com/fonttools/skia-pathops),
[FontBakery](https://github.com/fonttools/fontbakery)). You need Python 3.9+.

```bash
make venv     # create .venv with the tools
make build    # sources/*.ufo -> fonts/ttf/*.ttf and fonts/webfonts/*.woff2
make test     # FontBakery, Google Fonts profile
make keyboard # fonts/keyboard: Hebrew-keyboard copies (personal use)
make proof    # open http://127.0.0.1:8765/documentation/specimen.html
```

## Editing the glyphs

The sources are **UFO** files in `sources/`, the open format every free font editor reads:

- [Fontra](https://fontra.xyz) — browser-based, open source, made by Google Fonts collaborators
  (`pip install fontra && fontra filesystem sources/`)
- [FontForge](https://fontforge.org) — desktop, open source
- Commercial options (Glyphs, FontLab, RoboFont) also read UFO.

`scripts/generate_ufos.py` created the first drafts from stroke skeletons. Tweaking a skeleton
and running `make drafts` is a fast way to iterate on the overall shapes. **Once you start
hand-editing the UFOs, stop running `make drafts`**: it overwrites the sources.

## Road to Google Fonts

See the [Google Fonts guide](https://googlefonts.github.io/gf-guide/). Pre-submission questions
(Latin coverage, encoding, one family or two) are open in
[google/fonts#11776](https://github.com/google/fonts/issues/11776). Remaining items:

- [x] Review and redraw every letter against the primary sources: all 22 formal letters against
      the Siloam inscription; 19 cursive letters against Lachish Letters II and III and the Arad ostraca
- [ ] Check cursive ṭet, qof and ṣade against a clear photo (none in the freely licensed images so
      far), and re-check the Lachish III forms against the original, since the photographed
      replica's text differs from it
- [ ] Decide on Latin support: FontBakery's `glyph_coverage` / `render_own_name` checks expect
      GF Latin Core; ask Google Fonts whether a Phoenician-only family is acceptable (as with
      Noto Sans Phoenician) or design a companion Latin
- [x] Spacing: shape-aware sidebearings and automatic collision kerning (`scripts/spacing.py`)
- [x] Review spacing and kerning by eye in longer texts ([`documentation/spacing-proof.html`](documentation/spacing-proof.html))
- [ ] Bump the version to 1.000 for the first release (`version_format` check)
- [x] Publish this repository on GitHub
- [x] Ask Google Fonts the pre-submission questions ([#11776](https://github.com/google/fonts/issues/11776))
- [x] Sign the Google CLA
- [ ] Submit to google/fonts (pull request adding `ofl/ktavivri/` and `ofl/ktavivricursive/`)

## License

[SIL Open Font License 1.1](OFL.txt), no Reserved Font Name.
