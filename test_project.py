import unittest, tempfile, json
from pathlib import Path
import main as m


class Tests(unittest.TestCase):
    def test_source(self):
        index = m.Index('docs')
        self.assertEqual(index.search('onboarding')[0]['source'], 'operations.txt')
        self.assertEqual(m.route(index, 'When is the Atlas release scheduled?')['route'], 'answer')

    def test_insufficient(self):
        for q, action in [('tell me more', 'clarify'), ('parking fee','decline'), ('Atlas budget','retrieve_more')]:
            result = m.route(m.Index('docs'), q)
            self.assertEqual(result['route'], action)
            self.assertNotIn('answer', result)

    def test_missing_time(self):
        self.assertNotIn('answer', m.route(m.Index('docs'), 'When is the operations team?'))

    def test_disagreement(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp,'a.txt').write_text('Launch is on 12 March.\nLaunch is on 17 March.')
            self.assertEqual(m.route(m.Index(tmp), 'When is launch?')['route'], 'clarify')

    def test_actions(self):
        self.assertTrue(any('Omar' in x['text'] for x in m.extract(m.Index('docs'), 'actions')))
        self.assertEqual(len(m.extract(m.Index('docs'), 'summary')), 2)


    def test_recovery_and_conflict(self):
        import retrieval
        with tempfile.TemporaryDirectory() as td:
            file=Path(td)/'schedule.txt'
            file.write_text('The software engineering conference takes place on Monday.')
            result=retrieval.resolve(td,m.Index(td,32),'When is the software engineering conference?',32,'local')
            self.assertEqual(result['route'],'answer')
            self.assertEqual(len(result['attempts']),2)
            file.write_text('Workshop is Monday.\nWorkshop is Friday.')
            self.assertEqual(m.route(m.Index(td),'When is the workshop?')['route'],'clarify')
