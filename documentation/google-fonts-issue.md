<!--
Draft issue for https://github.com/google/fonts/issues/new (template: "Anything Else").
Title: Pre-submission question: Paleo-Hebrew families (lapidary + cursive) in the Phoenician block
Before posting:
  - publish this repository on GitHub and replace REPO_URL below
  - attach documentation/specimen.jpg where marked (drag it into the GitHub editor)
-->

**Describe the issue**

I'm developing two open-source (OFL) font families for the **Paleo-Hebrew alphabet**, the script
used for Hebrew before the adoption of the Aramaic "square" letters, and would like to make them
available on Google Fonts. Before investing further, I'd like to check that the project would be
welcome and get your guidance on a few points.

Google Fonts currently covers this script only through **Noto Sans Phoenician**, a monoline
Phoenician design. There is no font reflecting the actual Hebrew traditions of the script, and
existing free Paleo-Hebrew fonts are mostly hobby projects of uneven quality, often mapped onto the
modern Hebrew codepoints instead of Unicode's Phoenician block.

The two families follow the two traditions attested in the sources:

| Family | Style | Modelled on |
|---|---|---|
| **Ktav Ivri** | Lapidary: straight, even strokes | Carved inscriptions: Siloam tunnel, Mesha-era monuments, seals |
| **Ktav Ivri Cursive** | Ink hand: rounded strokes, descenders sweeping left | Ostraca (Lachish, Arad, Samaria) and Paleo-Hebrew in the Dead Sea Scrolls |

Repository: REPO_URL. It is an early draft: UFO sources, fontmake build, FontBakery in CI,
following the Google Fonts project structure.

[attach documentation/specimen.jpg here]

**Questions**

1. **Latin coverage.** The submission requirements ask for GF Latin Core. For a historical script
   like this, would a Phoenician-only family be acceptable (as with Noto Sans Phoenician), or should
   each family include a companion Latin?
2. **Encoding.** The fonts use the Unicode Phoenician block (U+10900–U+1091F), following Unicode's
   unification of Paleo-Hebrew with Phoenician. Many users will want to type on a Hebrew keyboard.
   Is mapping the Hebrew letters (U+05D0–U+05EA) to Paleo-Hebrew glyphs acceptable in a Google Fonts
   family, or should that be left to input methods and converters?
3. **Two families or one.** Should the lapidary and cursive styles be two separate families (as
   above), or one family with the cursive forms as an alternate set?
4. **Classification / tags.** How should these be categorized (Display / Handwriting), and is there
   anything specific you'd want for the language and script metadata?

**Disclosure**

The initial glyph drafts and build setup were generated with the help of an AI coding assistant
(Claude), from stroke skeletons. All letterforms will be reviewed and redrawn by hand against the
primary sources before any submission.

Thank you!
