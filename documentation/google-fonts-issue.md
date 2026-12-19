<!--
Draft issue for https://github.com/google/fonts/issues/new?template=4_anything-else.md
Title: Pre-submission question: Paleo-Hebrew families (lapidary + cursive) in the Phoenician block
Before posting: drag documentation/specimen.jpg into the editor where marked.
Copy everything below this comment into the issue body.
-->

**Describe the issue**

I'm developing two open-source (OFL) font families for the **Paleo-Hebrew alphabet**, the script
used to write Hebrew before the Aramaic "square" letters were adopted. I'd like to make them
available on Google Fonts. Before going further, I'd like to check that the project would be
welcome and ask for your guidance on a few points.

Google Fonts currently covers this script only through **Noto Sans Phoenician**, a monoline
Phoenician design. No family reflects the Hebrew forms of the script. The free Paleo-Hebrew fonts
I've found elsewhere are mostly hobby projects, and many map the letters onto the modern Hebrew
codepoints instead of Unicode's Phoenician block.

The two families follow the two traditions attested in the sources:

| Family | Style | Modelled on |
|---|---|---|
| **Ktav Ivri** | Lapidary: straight, even strokes | The Siloam tunnel inscription |
| **Ktav Ivri Cursive** | Ink hand: slanted reed-pen strokes, thick main strokes and thin flicked bars, tails sweeping left | The Lachish letters (III and IV) and the Arad ostraca |

Both keep the script's three height zones: letters share one body line, lamed rises above it, and
kaf, mem, nun, bet, resh, pe, ṣade and qof hang below it.

Repository: https://github.com/dldg/paleo-hebrew-fonts

It is an early draft (v0.100): UFO sources, a fontmake build, and the Google Fonts upstream
repository structure. FontBakery `check-googlefonts` reports no errors. The only failures are the
expected ones: Latin Core coverage, language shaping, rendering the family name (which is in Latin),
and a version below 1.000. The family name "Ktav Ivri" doesn't match any family on Google Fonts.

**Additional context: questions**

1. **Latin coverage.** The submission requirements ask for GF Latin Core. For a historical script
   like this, would a Phoenician-only family be acceptable (as with Noto Sans Phoenician), or should
   each family include a companion Latin?
2. **Encoding.** The fonts use the Unicode Phoenician block (U+10900–U+1091F), following Unicode's
   unification of Paleo-Hebrew with Phoenician. Many users will want to type on a Hebrew keyboard.
   Is it acceptable for a Google Fonts family to map the Hebrew letters (U+05D0–U+05EA) to
   Paleo-Hebrew glyphs, or should that be left to input methods and converters?
3. **Two families or one.** Should the lapidary and cursive styles be two separate families (as
   above), or one family with the cursive forms as an alternate set?
4. **Classification and tags.** How should these be categorized (Display, Handwriting), and is there
   anything specific you'd want for the language and script metadata?

**Screenshots**

[drag documentation/specimen.jpg here]

**Disclosure**

The initial glyphs and the build setup were generated with the help of an AI coding assistant
(Claude), from stroke skeletons written against photographs of the inscriptions and ostraca. Before
any submission, all letterforms will be reviewed and refined by hand against the primary sources.

Thank you!
