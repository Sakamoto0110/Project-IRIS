"""Offline packaging regression. Uses only local study and gameplay archives."""
from pathlib import Path
import json
import sys
import tempfile
import unittest
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import pixie_export as export


class PackageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.archive=ROOT/'artifacts/violeta-api/violeta-api-pixie.zip'
        cls.cfg,cls.data,cls.mapping=export.contents(cls.archive)
        cls.files=export.engine_files('violeta-api')

    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.project=Path(temp.name)
        (self.project/'CMakeLists.txt').write_text('# Isolated game fixture\n')

    def test_install_only_pair_and_repeat(self):
        directory=export.install(self.archive,self.project)
        self.assertEqual(directory,self.project/'assets/npcs/violeta-api')
        self.assertEqual(sorted(p.name for p in directory.iterdir()), ['gameplay.glb','gameplay.json'])
        stamp=(directory/export.MODEL).stat().st_mtime_ns
        self.assertEqual(directory,export.install(self.archive,self.project))
        self.assertEqual(stamp,(directory/export.MODEL).stat().st_mtime_ns)

    def test_changed_target_survives(self):
        directory=export.install(self.archive,self.project)
        local=directory/export.MAPPING
        local.write_bytes(b'local edits')
        with self.assertRaises(ValueError):
            export.install(self.archive,self.project)
        self.assertEqual(local.read_bytes(),b'local edits')

    def test_incorrect_packages_fail_before_writing(self):
        altered=json.loads(self.mapping)
        altered['clips']['Run']['seconds']=12
        a,b=self.files
        for entries in [
            [(a, self.data), (b,self.mapping), ('extra.blend',b'')],
            [('../escape.glb',self.data), (b,self.mapping)],
            [(a, self.data[:-1]+bytes((self.data[-1]^1,))), (b,self.mapping)],
            [(a, self.data), (b,json.dumps(altered))],
        ]:
            wrong=self.project/'invalid.zip'
            with ZipFile(wrong,'w') as z:
                for name,data in entries:
                    z.writestr(name,data)
            with self.assertRaises(ValueError):
                export.install(wrong,self.project)
            self.assertFalse((self.project/'assets').exists())

    def test_only_verified_gameplay_archives(self):
        with self.assertRaises(ValueError):
            export.verify(ROOT/'artifacts/violeta-api/violeta-api.zip')
        for actor in ['iris','violeta','violeta-api']:
            cfg=export.verify(ROOT/'artifacts'/actor/(actor+'-pixie.zip'))
            self.assertEqual(cfg['id'],actor)
            self.assertEqual(cfg['runtime']['texturedPrimitives'],4 if actor=='violeta-api' else 0)
            self.assertEqual(cfg['runtime']['clips'],22)
            self.assertEqual(cfg['runtime']['joints'],64)


if __name__=='__main__':
    unittest.main()
