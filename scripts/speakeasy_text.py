"""The text side of speakeasy: personas, spoken forms and IPA fixes. No audio, no Kokoro, so it can
be tested with any Python (python -m unittest discover tests)."""
import os
import pathlib
import re

REPO = pathlib.Path(__file__).resolve().parent.parent
HOME = pathlib.Path(os.environ.get('LOCALAPPDATA', pathlib.Path.home())) / 'speakeasy'


# --- Personas ------------------------------------------------------------------------------------

def persona_dirs():
    """The shipped personas, then the user's own (same name: the user's wins)."""
    return [REPO / 'personas', HOME / 'personas']


def parse_persona(text, name):
    """A persona file: `---` front matter (key: value), then a Markdown writing guide. Fenced
    ```spoken and ```ipa blocks in the guide add spoken forms and IPA fixes for this persona."""
    m = re.match(r'---\r?\n(.*?)\r?\n---\r?\n(.*)', text, re.S)
    if not m:
        raise ValueError(f'persona {name}: no front matter')
    meta = {'name': name}
    for line in m.group(1).splitlines():
        if line.strip() and not line.lstrip().startswith('#'):
            key, _, value = line.partition(':')
            meta[key.strip()] = value.strip()
    meta['speed'] = float(meta.get('speed', 1.0))
    meta['noise'] = float(meta.get('noise', 0) or 0)
    meta['filter'] = meta.get('filter') or None
    meta['guide'] = m.group(2)
    def blocks(kind):
        return '\n'.join(re.findall(rf'```{kind}\r?\n(.*?)```', m.group(2), re.S))
    meta['spoken'] = parse_spoken(blocks('spoken'))
    meta['ipa'] = parse_ipa(blocks('ipa'))
    if 'voice' not in meta:
        raise ValueError(f'persona {name}: no voice')
    return meta


def load_personas():
    personas = {}
    for folder in persona_dirs():
        for f in sorted(folder.glob('*.md')) if folder.is_dir() else []:
            personas[f.stem] = parse_persona(f.read_text(encoding='utf-8'), f.stem)
    return personas


# --- Spoken forms: text → what to say, before the voice sees it ---------------------------------

def parse_spoken(text):
    """Lines of `<as written> => <as said>`; `#` at the start of a line is a comment."""
    pairs = {}
    for line in text.splitlines():
        line = line.strip()
        if line and not line.startswith('#'):
            written, sep, said = line.partition('=>')
            if not sep:
                raise ValueError(f'not `written => said`: {line}')
            pairs[written.strip()] = said.strip()
    return pairs


def read_file(path):
    return path.read_text(encoding='utf-8') if path and path.exists() else ''


def find_project(start=None):
    """The nearest `.speakeasy` folder from the current folder up: a project's own pronunciations
    (its product and people's names), checked in with the project."""
    here = pathlib.Path(start or pathlib.Path.cwd()).resolve()
    for folder in [here, *here.parents]:
        if (folder / '.speakeasy').is_dir():
            return folder / '.speakeasy'
    return None


def load_spoken(persona=None, user_file=None, project=None):
    """Shipped list, then the persona's, the project's, the user's: a later one wins for the same word."""
    spoken = parse_spoken(read_file(REPO / 'pronunciation' / 'spoken.txt'))
    if persona:
        spoken.update(persona['spoken'])
    if project:
        spoken.update(parse_spoken(read_file(project / 'spoken.txt')))
    spoken.update(parse_spoken(read_file(user_file if user_file else HOME / 'spoken.txt')))
    return spoken


CURRENCY = {'$': 'dollars', '€': 'euros', '£': 'pounds'}
RULES = [
    # v2.7 → version 2.7
    (re.compile(r'\bv(\d+(?:\.\d+)+)\b'), lambda m: 'version ' + m.group(1)),
    # 2.7.0 → 2 point 7 point 0 (the voice runs "seven point" together otherwise)
    (re.compile(r'\b(\d+(?:\.\d+){2,})\b'), lambda m: ' point '.join(m.group(1).split('.'))),
    # #8246 → number 82 46; the voice says "hash" and reads it as eight thousand ...
    (re.compile(r'#(\d{3,})\b'), lambda m: 'number ' + ' '.join(re.findall(r'\d\d?', m.group(1)))),
    (re.compile(r'#(\d{1,2})\b'), lambda m: 'number ' + m.group(1)),
    # 10:30 → 10 30, 9:00 → 9 o'clock
    (re.compile(r'\b(\d{1,2}):00\b'), lambda m: f"{m.group(1)} o'clock"),
    (re.compile(r'\b(\d{1,2}):0(\d)\b'), lambda m: f'{m.group(1)} oh {m.group(2)}'),
    (re.compile(r'\b(\d{1,2}):(\d{2})\b'), lambda m: f'{m.group(1)} {m.group(2)}'),
    # $9 → 9 dollars, €20 → 20 euros
    (re.compile(r'([$€£])(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)'), lambda m: f'{m.group(2)} {CURRENCY[m.group(1)]}'),
]


def to_spoken(text, spoken):
    """Apply the spoken forms (whole words, case-sensitive, longest first), then the rules."""
    if spoken:
        keys = sorted(spoken, key=len, reverse=True)
        pattern = re.compile(r'(?<!\w)(' + '|'.join(map(re.escape, keys)) + r')(?!\w)')
        text = pattern.sub(lambda m: spoken[m.group(1)], text)
    for rx, repl in RULES:
        text = rx.sub(repl, text)
    return text


# --- IPA fixes: after the text is turned into phonemes ------------------------------------------

def parse_ipa(text):
    """Lines of `<what the voice says> <what is wanted>`, both IPA; `#` starts a comment."""
    pairs = []
    for line in text.splitlines():
        line = line.split('#', 1)[0].strip()
        if line:
            said, wanted = line.split()
            pairs.append((said, wanted))
    return pairs


def load_ipa(persona=None, user_file=None, project=None):
    """The user's fixes first, then the project's, the persona's and the shipped ones: the first
    to match wins."""
    return (parse_ipa(read_file(user_file if user_file else HOME / 'lexicon.txt'))
            + (parse_ipa(read_file(project / 'lexicon.txt')) if project else [])
            + (persona['ipa'] if persona else [])
            + parse_ipa(read_file(REPO / 'pronunciation' / 'ipa.txt')))


# --- Length -------------------------------------------------------------------------------------

PAUSE_SECONDS = 0.35  # after each paragraph
# Syllables per second at speed 1.0, fitted on renders of four texts with the starter personas
# (prose, numbers and abbreviations); the estimate came within 9% of every one.
SYLLABLES_PER_SECOND = {'af_heart': 4.55, 'am_onyx': 4.1, 'am_michael': 3.8, 'bm_george': 4.0}
DEFAULT_SYLLABLES_PER_SECOND = 4.0
VOWEL = re.compile(r'[aeiouæɑɐɒɔəɘɚɛɜɝɞɪʊʌᵻɨʉyøœɤɯ]+[ːˑ]?[ɪʊə]?')


def syllables(phonemes):
    """One per vowel nucleus (a diphthong such as eɪ or aʊ counts once)."""
    return len(VOWEL.findall(phonemes))


def estimate_seconds(phonemes, voice, speed):
    """The length of the MP3, from the phonemes the voice will say: numbers and spelled-out letters
    count as what is said, not as one written word."""
    rate = SYLLABLES_PER_SECOND.get(voice, DEFAULT_SYLLABLES_PER_SECOND) * speed
    return sum(syllables(p) for p in phonemes) / rate + PAUSE_SECONDS * len(phonemes)
