"""Build-only reuse of a complete painted ground surface."""
from copy import deepcopy
import hashlib
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from test_paint_reuse import scene, samples
import baked_writer
from custom_materials import CustomMaterials
import paint_layout
import paint_reuse


def tint(layer):
    fields = samples.pictures(layer)
    if layer['id'] == 'paint1':
        fields['Diffuse'] *= .25
    return fields


class PaintLayout(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.cache = Path(temp.name)
        self.folder = self.cache.joinpath(*paint_layout.FOLDER)
        self.shape = scene()

    def get(self, shape=None, source=samples.pictures, limited=False):
        return paint_layout.get(self.cache, shape or self.shape, source, None, sparse=True, paint256=limited)

    def test_the_writer_keeps_clean_slots_and_linked_bytes_across_unrelated_edits(self):
        item = dict(materialSlots=[dict(slot=0, material=samples.SAND)])

        def build(cache, **edits):
            custom = CustomMaterials(None, cache=cache)
            with patch.object(custom, '_material', return_value=dict(record={}, files={})), \
                    patch.object(baked_writer, '_sources', return_value=samples.pictures):
                layout = baked_writer.prepare(custom, None, dict(item, **edits), self.shape)
            return layout, custom.paint_pages[paint_layout.shape_key(self.shape)][1]

        reference = build(None)
        self.assertEqual(build(self.cache), reference)
        self.assertIsNone(reference[1][-1])
        with patch.object(paint_reuse, 'grids', side_effect=AssertionError('unexpected replay')):
            self.assertEqual(build(self.cache, label='Renamed'), reference)
        with self.assertRaisesRegex(ValueError, 'missing input'):
            self.get(source=lambda layer: (_ for _ in ()).throw(ValueError('missing input')))

    def test_pixels_edge_stroke_mapping_order_quality_and_code_each_invalidate_the_whole_grid(self):
        edge = deepcopy(self.shape)
        brush = edge['surfacePaint']['surfaces'][0]['strokes'][0]
        brush['paths'] = [[[768, 90]]]
        moved = deepcopy(edge)
        moved['mapping']['surfaces']['top']['turn'] += 1
        ordered = deepcopy(edge)
        strokes = ordered['surfacePaint']['surfaces'][0]['strokes']
        strokes.append(dict(brush, layer='paint2'))
        first = self.get()
        self.assertNotEqual(first, self.get(source=tint))
        second = self.get(edge)
        self.assertEqual(second, self.get(edge))
        self.assertEqual(paint_reuse.layout(edge, *second), paint_reuse.plan(edge, samples.pictures, None))
        self.assertGreaterEqual(sum(page is not None for page in second[1]), 2)
        with patch.object(paint_reuse, 'grids', wraps=paint_reuse.grids) as render:
            self.get(moved)
            self.get(ordered)
            strokes.reverse()
            self.get(ordered)
            self.get(limited=True)
            with patch.object(paint_layout.made_store, 'code_digest', return_value=b'changed encoder'):
                self.get()
        self.assertEqual(render.call_count, 5)

    def test_full_pages_use_the_game_cache_and_rebuild_cut_or_corrupt_files(self):
        custom = CustomMaterials(None, paint_inputs=dict(cache=self.cache))

        def maps():
            with patch.object(baked_writer, '_sources', return_value=samples.pictures):
                return baked_writer._maps(custom, None, self.shape)

        pages = maps()
        path, = self.folder.glob('*.page')
        original = path.read_bytes()
        with patch.object(paint_layout.baked_mips, 'stream', side_effect=AssertionError('unexpected render')):
            self.assertEqual(maps(), pages)
        path.write_bytes(original[:-10])
        self.assertEqual(maps(), pages)
        self.assertEqual(path.read_bytes(), original)
        path.write_bytes(original[:-1] + bytes([original[-1] ^ 1]))
        self.assertEqual(maps(), pages)
        self.assertEqual(path.read_bytes(), original)

    def test_invalid_grids_and_lengths_are_refused_even_with_a_matching_checksum(self):
        key = bytes(32)
        for body in [bytes([0, 0]), bytes([8, 0]), bytes([1, 2]), bytes([1, 1]), bytes([1, 0, 1])]:
            data = paint_layout.MAGIC + hashlib.sha256(key + body).digest() + body
            self.assertIsNone(paint_layout._decode(data, key, 1, True))
        data = paint_layout._encode(key, 1, [None])
        self.assertIsNone(paint_layout._decode(data, key, 1, False))
        self.assertIsNone(paint_layout._decode(data, b'another key', 1, True))

    def test_interrupted_replace_oversized_entries_and_eviction_do_not_change_the_render(self):
        reference = self.get()
        path, = self.folder.glob('*.page')
        path.write_bytes(b'damaged')
        with patch.object(os, 'replace', side_effect=OSError('full')):
            self.assertEqual(self.get(), reference)
        self.assertEqual(path.read_bytes(), b'damaged')
        self.assertEqual(list(self.folder.glob('*.tmp')), [])
        with patch.object(paint_layout, 'MAX_ENTRY', 4):
            self.assertEqual(self.get(), reference)
        self.assertEqual(path.read_bytes(), b'damaged')
        self.assertEqual(self.get(), reference)
        size = path.stat().st_size
        os.utime(path, (10, 10))
        with patch.object(paint_layout, 'CAP', size * 3 // 2):
            self.assertEqual(self.get(limited=True), reference)
        self.assertFalse(path.exists())
        self.assertEqual(len(list(self.folder.glob('*.page'))), 1)
