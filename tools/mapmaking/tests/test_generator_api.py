"""The generator's interface as `mapmaker api` lists it (generator_api.py): every method and value of ctx, the
document, the sources and a prefab of the generator's own, from the code; words choosing some, each in full; the
tools' own methods left out; and the values it lists are the ones the context really has. No game install is read."""
import types
import unittest

import spine_fixtures as sf
import game_scene
import generator_api
import map_generator


class Listing(unittest.TestCase):
    def rows(self, *words):
        code, answer, _ = sf.run_main('api', *words)
        self.assertEqual(code, 0, answer)
        return answer

    def test_every_owner_and_none_of_the_tools_own(self):
        names = {generator_api.shown_name(r) for r in generator_api.listing()}
        for name in ('ctx.paste', 'ctx.prefab', 'ctx.intent', 'ctx.rng', 'd.piece', 'd.like', 'd.at_tile', 'd.move_base',
                     'd.delete_base', 'd.x', 'ctx.sources.name', 'ctx.sources.look', 'p.copy', 'p.save', 'p.building'):
            self.assertIn(name, names)
        for hidden in ('d.document', 'ctx.sources.save', 'ctx.sources.measure', 'ctx.sources.lighter', 'p.document', 'd._made'):
            self.assertNotIn(hidden, names)
        # every method says what it is
        self.assertEqual([generator_api.shown_name(r) for r in generator_api.listing() if not r['doc']], [])

    def test_the_values_listed_are_the_contexts_own(self):
        scene = game_scene.Scene(sf.scene_data())
        base = sf.project_document('6c0a3f52-91d2-4b8e-9d55-2f3c1e7a0b11')
        ctx = map_generator.Context(None, types.SimpleNamespace(key='yard'), dict(name='Spine Yard'), base, scene, sf.kept_sources(),
                                    7, None)
        for name, _ in generator_api.FIELDS:
            self.assertTrue(hasattr(ctx, name), name)

    def test_scene_records(self):
        records = self.rows('scene')['data']['records']
        self.assertIn('system', records['effects'])
        self.assertIn('brightness', records['lights'])
        self.assertIn('tiles', records['tileGrid'])
        self.assertIn('d.landing_location(i, j, ground)', self.rows('landing_location')['summary'])
        self.assertEqual(list(self.rows('ctx.scene.s', 'brightness')['data']['records']), ['lights'])

    def test_one_line_each_without_words(self):
        answer = self.rows()
        lines = answer['summary'].splitlines()
        self.assertTrue(any(line.startswith('  ctx.paste(prefab, x, y, z=0, deg=0, corner=True, tag=None)  A prefab') for line in lines))
        self.assertTrue(any(line.startswith('  d.delete_base(actor)  One of the base map') for line in lines))
        self.assertEqual(len(answer['data']['methods']), len(generator_api.listing()))
        self.assertEqual({k for row in answer['data']['methods'] for k in row}, {'owner', 'name', 'kind', 'signature', 'doc', 'summary'})

    def test_words_give_their_methods_in_full(self):
        answer = self.rows('paste')
        self.assertEqual([r['name'] for r in answer['data']['methods']], ['paste'])
        self.assertIn(answer['data']['methods'][0]['doc'].splitlines()[-1], answer['summary'])      # (in full)
        # the turn about the prefab's own corner, and what x, y and z name
        doc = ' '.join(answer['data']['methods'][0]['doc'].split())
        for words in ('turns it about that corner', 'from +x toward +y', 'z is the height of the map\'s ground',
                      '(x + py, y + 96 w - px) at 270'):
            self.assertIn(words, doc)
        answer = self.rows('d.piece', 'like')
        self.assertEqual(sorted(generator_api.shown_name(r) for r in answer['data']['methods']), ['d.like', 'd.piece', 'p.like'])
        self.assertIn('`flags`, `state` and `extra`', next(r['doc'] for r in answer['data']['methods'] if r['name'] == 'like'
                                                         and r['owner'] == 'ctx.doc'))
        piece = next(r['doc'] for r in answer['data']['methods'] if r['name'] == 'piece')
        self.assertIn('0 stands its mesh unturned', piece)
        self.assertIn('not a level', self.rows('at_tile')['data']['methods'][0]['doc'])
        # an owner's word takes all of it, and nothing else
        self.assertEqual({r['owner'] for r in self.rows('p')['data']['methods']}, {'p'})
        self.assertEqual(len(self.rows('sources')['data']['methods']), len(generator_api.names('ctx.sources')))

    def test_wall_and_slab_finishes_are_explained_for_maps_and_prefabs(self):
        for name, phrase in [('wall', 'stripes aligned'), ('slab', 'Restaurant wood starts clean'), ('ground', 'including sides')]:
            docs = {r['owner']: r['doc'] for r in self.rows(name)['data']['methods'] if r['name'] == name}
            for owner in ('ctx.doc', 'p'):
                self.assertIn(phrase, docs[owner])
                self.assertIn("{'asset': id, 'revision': n}", docs[owner])
                self.assertIn("'both'" if name == 'wall' else "'top'", docs[owner])

    def test_a_word_that_answers_nothing_names_them_all(self):
        answer = self.rows('nothing_of_the_kind')
        self.assertEqual(answer['data']['methods'], [])
        self.assertIn('d.piece', answer['summary'])
        self.assertEqual(answer['next'], 'mapmaker api (every one, a line each)')

    def test_the_first_sentence(self):
        self.assertEqual(generator_api.first_sentence('A copy (at its place. turned).  More text. And more.'),
                         'A copy (at its place. turned).')
        self.assertEqual(generator_api.first_sentence('A ladder: x.5 tiles\n  across. Next'), 'A ladder: x.5 tiles across.')
        self.assertEqual(generator_api.first_sentence('No stop'), 'No stop')


if __name__ == '__main__':
    unittest.main()
