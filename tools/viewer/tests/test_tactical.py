from pathlib import Path
import copy
import struct
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from package import Reader
from export_math import transform,view_matrix
from scene_metadata import saved_full_tiles, tactical_metadata


def store(kind, height=0):
    data=struct.pack('<6i',1,1,0,1,1,1)+struct.pack('<6i',0,1 if kind=='floor' else 0,0,0,0,18)
    for i in range(18):
        if kind=='floor':
            data+=struct.pack('<6fIBiiB',47,47,height,0,0,1,0,253,3,0,int(i==0))
        else:data+=struct.pack('<IB',0,0)
    return data


def flags_store(values, dims=(3, 3, 2)):
    """A static flags store of one chunk (3 by 3 by 2 tiles), every tile present, `values` {element: flags}."""
    data=struct.pack('<6i',1,1,0,*dims)+struct.pack('<6i',0,18,0,0,0,18)
    for i in range(18):data+=struct.pack('<IB',values.get(i,0),1)
    return data


class TacticalTests(unittest.TestCase):
    def package(self,height=0):
        blob=store('flags')+store('flags')+store('floor',height)
        class P:
            exports=[{}]
            def cls(self,i):return 'XComWorldDataContainer'
            def native(self,i):return Reader(blob)
            def name(self,i):return 'Floor' if i==3 else 'Container'
        return P(),blob

    def test_source_layers_and_floor_bounds_are_reversible_view_metadata(self):
        p,_=self.package()
        grid=dict(origin=[0,0,-32],dimensions=[1,1,1],size=[96,96,64])
        def obj(layer,x=0):return dict(mesh='m',editorLayers=layer,matrix=view_matrix(transform([x,0,0],[0,0,0],[1,1,1])))
        objects=[obj([]),obj(['Periphery']),obj(['hallway roofs']),obj(['HiddenWalls']),obj([],1000)]
        before=copy.deepcopy(objects);notes=[]
        result=tactical_metadata(p,objects,{'m':dict(bounds=[0,0,0,1,1,1,2])},grid,lambda *v:notes.append(v))
        self.assertEqual(result['floorTiles'][0]['location'],[47,47,0])
        self.assertEqual(result['floorTiles'][0]['actor'],'Floor')
        self.assertEqual(result['fullTiles'],[])
        self.assertEqual(result['focusBounds'],dict(min=[-1,-32,-1],max=[95,192,95]))
        self.assertEqual(result['recommendedView'],'interior')
        self.assertEqual([o['sceneryRole'] for o in objects],['interior','backdrop','roof','helper','backdrop'])
        for old,new in zip(before,objects):self.assertEqual(new,{**old,'sceneryRole':new['sceneryRole']})
        self.assertEqual(notes,[])

    def test_full_tiles_are_the_static_flags_occupied_and_not_partly_as_runs_up_a_column(self):
        # (F-71, export 51) element i is tile (i % 3, i // 3 % 3, i // 9); OCCUPIED 0x8000, PARTLY 0x10000, FLOOR 0x2000
        blob=flags_store({0:0x8000,9:0x8000,1:0x18000,17:0xA000,4:0x2000,13:0x8000})
        class P:
            def native(self,i):return Reader(blob)
        self.assertEqual(saved_full_tiles(P(),1),[[0,0,0,1],[1,1,1,1],[2,2,1,1]])
        # a tile past the grid's dimensions is none of the map's
        blob=flags_store({0:0x8000,2:0x8000},dims=(2,3,2))
        self.assertEqual(saved_full_tiles(P(),1),[[0,0,0,0]])
        with self.assertRaises(ValueError):saved_full_tiles(P(),1,[3,3,2])

    def test_invalid_floor_data_is_diagnosed(self):
        p,blob=self.package();p.native=lambda i:Reader(blob[:-1]);notes=[]
        grid=dict(origin=[0,0,0],dimensions=[1,1,1],size=[96,96,64])
        self.assertIsNone(tactical_metadata(p,[],{},grid,lambda *v:notes.append(v)))
        self.assertEqual(len(notes),1)
        p,_=self.package(float('nan'));notes=[]
        self.assertIsNone(tactical_metadata(p,[],{},grid,lambda *v:notes.append(v)))
        self.assertIn('Nonfinite',notes[0][1])


sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'lab'))
import labpaths  # noqa: E402
BAR,NO_BAR=labpaths.install_map('URB_Bar')


@unittest.skipUnless(BAR and BAR.exists(),NO_BAR)
class BarFullTiles(unittest.TestCase):
    def test_the_ceiling_duct_fills_the_tiles_over_six_tiles_of_the_floor_strips_copy(self):
        # F-71 (EXP-28 run 1): over Bar's floor strip copied two tiles north, (13..18, 23, 4) are full in the map's own
        # bake (the ceiling's air duct) and (19..22, 23, 4) are not (the I-beams, higher)
        from package import Package
        import ladders
        p=Package(BAR)
        container=next(i for i in range(1,len(p.exports)+1) if p.cls(i)=='XComWorldDataContainer')
        full=ladders.full_tiles(dict(tactical=dict(fullTiles=saved_full_tiles(p,container))))
        self.assertEqual([x for x in range(12,24) if (x,23,4) in full],list(range(13,19)))
        self.assertFalse(any((x,23,3) in full for x in range(13,23)))


if __name__=='__main__':unittest.main()
