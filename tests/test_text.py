"""python -m unittest discover tests (any Python 3.10+; no Kokoro needed)."""
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'scripts'))
import speakeasy_text as st  # noqa: E402

SHIPPED = st.parse_spoken((st.REPO / 'pronunciation' / 'spoken.txt').read_text(encoding='utf-8'))


def say(text, spoken=SHIPPED):
    return st.to_spoken(text, spoken)


class Rules(unittest.TestCase):
    def test_versions(self):
        self.assertEqual(say('Ships 2.7.0 today.'), 'Ships 2 point 7 point 0 today.')
        self.assertEqual(say('Get v2.7 now.'), 'Get version 2.7 now.')
        self.assertEqual(say('It costs 2.5 more.'), 'It costs 2.5 more.')

    def test_numbers_with_hash(self):
        self.assertEqual(say('Issue #8246 is open.'), 'Issue number 82 46 is open.')
        self.assertEqual(say('Item #7.'), 'Item number 7.')

    def test_times(self):
        self.assertEqual(say('At 10:30, 9:00 and 9:05.'), "At 10 30, 9 o'clock and 9 oh 5.")

    def test_currency(self):
        self.assertEqual(say('$9 and €20, then £1,500.'), '9 dollars and 20 euros, then 1,500 pounds.')
        self.assertEqual(say('Only $9.99.'), 'Only 9.99 dollars.')


class SpokenForms(unittest.TestCase):
    def test_shipped(self):
        self.assertEqual(say('We use C# and .NET, e.g. on Node.js.'),
                         'We use C sharp and dot net, for example on Node J S.')

    def test_abbreviations_spelled(self):
        # The voice reads these as a word at the end of a clause ("Our CLI." → "kly").
        self.assertEqual(say('Ask QA about the CLI.'), 'Ask Q-eh about the C-L-I.')
        self.assertEqual(say('Read the FAQ, then the UX notes.'), 'Read the F-eh-Q, then the U-X notes.')
        self.assertEqual(say('CI/CD runs on AWS.'), 'C-I C-D runs on eh-W-S.')

    def test_whole_words_only(self):
        self.assertEqual(say('ETAs and BETA stay.'), 'ETAs and BETA stay.')

    def test_case_sensitive(self):
        self.assertEqual(say('eta stays.'), 'eta stays.')

    def test_longest_first(self):
        self.assertEqual(say('x', {'a': '1', 'a b': '2'}), 'x')
        self.assertEqual(st.to_spoken('a b', {'a': '1', 'a b': '2'}), '2')

    def test_persona_over_shipped(self):
        persona = {'spoken': {'SaaS': 'persona'}}
        spoken = st.load_spoken(persona, user_file=pathlib.Path('does-not-exist'))
        self.assertEqual(spoken['SaaS'], 'persona')

    def test_project_layer(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / '.speakeasy').mkdir()
            (root / '.speakeasy' / 'spoken.txt').write_text('SaaS => project\nAcme => ack-me\n', encoding='utf-8')
            (root / '.speakeasy' / 'lexicon.txt').write_text('ˈæk ˈæk\n', encoding='utf-8')
            (root / 'a' / 'b').mkdir(parents=True)
            project = st.find_project(root / 'a' / 'b')
            self.assertEqual(project, (root / '.speakeasy').resolve())
            user = root / 'user.txt'
            user.write_text('Acme => user\n', encoding='utf-8')
            spoken = st.load_spoken({'spoken': {'SaaS': 'persona'}}, user_file=user, project=project)
            self.assertEqual(spoken['SaaS'], 'project')   # project over persona
            self.assertEqual(spoken['Acme'], 'user')      # user over project
            ipa = st.load_ipa(None, user_file=root / 'none', project=project)
            self.assertEqual(ipa[0], ('ˈæk', 'ˈæk'))

    def test_bad_line(self):
        with self.assertRaises(ValueError):
            st.parse_spoken('no arrow here')


class Length(unittest.TestCase):
    def test_syllables(self):
        # "Hi Sam, Claude here." / "the new release went out": diphthongs count once
        self.assertEqual(st.syllables('hˈaɪ sˈæm, klˈɔːd hˈɪɹ.'), 4)
        self.assertEqual(st.syllables('ðə nˈuː ɹɪlˈiːs wɛnt ˈaʊt'), 6)

    def test_estimate(self):
        # Two paragraphs of 45.5 syllables' worth at af_heart's rate: 10 s of speech plus two pauses
        rate = st.SYLLABLES_PER_SECOND['af_heart']
        two = ['ə ' * 20, 'ə ' * int(rate * 10 - 20)]
        self.assertAlmostEqual(st.estimate_seconds(two, 'af_heart', 1.0), 10.7, delta=0.25)
        # Faster speed, shorter; an unknown voice uses the default rate (4 syllables a second)
        self.assertLess(st.estimate_seconds(two, 'af_heart', 1.5), 7.5)
        self.assertAlmostEqual(st.estimate_seconds(['ə ' * 40], 'xx_new', 1.0), 10.35, places=2)


class Personas(unittest.TestCase):
    def test_starter_set(self):
        personas = {f.stem: st.parse_persona(f.read_text(encoding='utf-8'), f.stem)
                    for f in (st.REPO / 'personas').glob('*.md')}
        self.assertEqual(set(personas), {'plain', 'chicago-gangster', 'newsreel', 'noir-detective', 'butler'})
        for name, p in personas.items():
            with self.subTest(name):
                self.assertTrue(p['description'])
                self.assertTrue(p['sample'])
                self.assertTrue(0.5 <= p['speed'] <= 2.0)
                self.assertIn('## Avoid', p['guide'])

    def test_persona_blocks(self):
        p = st.parse_persona('---\nvoice: am_onyx\nfilter: a=b:c=d\n---\n# X\n```spoken\nfoo => bar\n```\n'
                             '```ipa\n# note\nab cd\n```\n', 'x')
        self.assertEqual(p['filter'], 'a=b:c=d')
        self.assertEqual(p['spoken'], {'foo': 'bar'})
        self.assertEqual(p['ipa'], [('ab', 'cd')])

    def test_no_voice(self):
        with self.assertRaises(ValueError):
            st.parse_persona('---\nspeed: 1\n---\n', 'x')


if __name__ == '__main__':
    unittest.main()
