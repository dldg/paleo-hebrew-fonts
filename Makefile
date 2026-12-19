VENV    := .venv
PY      := $(VENV)/bin/python
FAMILIES := KtavIvri KtavIvriCursive
TTFS    := $(foreach f,$(FAMILIES),fonts/ttf/$(f)-Regular.ttf)
WOFF2S  := $(foreach f,$(FAMILIES),fonts/webfonts/$(f)-Regular.woff2)

.PHONY: help venv drafts build keyboard test proof clean

help:
	@echo "make venv    - create the Python environment with the font tools"
	@echo "make build   - compile sources/*.ufo into fonts/ttf and fonts/webfonts"
	@echo "make keyboard - Hebrew-keyboard copies of the fonts in fonts/keyboard (personal use)"
	@echo "make test    - run FontBakery (Google Fonts profile) on each family"
	@echo "make proof   - serve the specimen at http://127.0.0.1:8765/documentation/specimen.html"
	@echo "make drafts  - (re)generate draft UFOs from scripts/generate_ufos.py (overwrites hand edits!)"

venv: $(VENV)/.done
$(VENV)/.done: requirements.txt
	python3 -m venv $(VENV)
	$(VENV)/bin/pip install -U pip
	$(VENV)/bin/pip install -r requirements.txt
	touch $@

drafts: venv
	$(PY) scripts/generate_ufos.py --force

build: venv $(TTFS) $(WOFF2S)

fonts/ttf/%-Regular.ttf: sources/%-Regular.ufo
	mkdir -p fonts/ttf
	$(VENV)/bin/fontmake -u $< -o ttf --overlaps-backend pathops --output-path $@
	$(PY) scripts/fix_fonts.py $@

fonts/webfonts/%-Regular.woff2: fonts/ttf/%-Regular.ttf
	mkdir -p fonts/webfonts
	$(PY) -c "from fontTools.ttLib import TTFont; f=TTFont('$<'); f.flavor='woff2'; f.save('$@')"

KEYBOARD := $(foreach f,$(FAMILIES),fonts/keyboard/$(f)Keyboard-Regular.ttf)

PROFILE  := fonts/keyboard/KtavIvriKeyboardFonts.mobileconfig

LAYOUT   := fonts/keyboard/Paleo-Hebrew.keylayout

keyboard: build $(KEYBOARD) $(PROFILE) $(LAYOUT)

$(LAYOUT): scripts/make_keylayout.py
	$(PY) scripts/make_keylayout.py $@

$(PROFILE): $(KEYBOARD) scripts/make_font_profile.py
	$(PY) scripts/make_font_profile.py $@ $(KEYBOARD)

fonts/keyboard/%Keyboard-Regular.ttf: fonts/ttf/%-Regular.ttf scripts/make_keyboard_fonts.py
	$(PY) scripts/make_keyboard_fonts.py $<

test: build
	@for f in $(TTFS); do $(VENV)/bin/fontbakery check-googlefonts -l WARN -n --succinct $$f; done

proof: build
	$(PY) -m http.server 8765 --bind 127.0.0.1

clean:
	rm -rf fonts/ttf fonts/webfonts fonts/keyboard
