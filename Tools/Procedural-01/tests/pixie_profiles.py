"""Exercise the local optimization worker against isolated copies of workshop exports."""
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import app
import pixie_export as export


class ProfileTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.library = app.Library(Path(temp.name))
        self.actor = self.library.root/'iris'
        self.actor.mkdir()
        for name in ('recipe.json', 'actor.glb', 'iris.zip', 'iris-pixie.zip'):
            shutil.copyfile(ROOT/'artifacts/iris'/name, self.actor/name)
        for name in ('preview.png', 'pose.blend', 'pose.html'):
            (self.actor/name).touch()
        self.base = self.actor/'iris-pixie.zip'

    def test_saved_profiles_are_separate_and_keep_the_source(self):
        stamps = {p.name: (p.stat().st_mtime_ns, export.bundle.sha(p.read_bytes())) for p in self.actor.iterdir()}
        expected = {'original': 'files/iris/iris-pixie.zip'}
        original = export.verify(self.base)
        for profile in ('play', 'crowd', 'focus'):
            result = self.library.pixie('iris', profile)
            expected[profile] = f'files/iris/iris-pixie-{profile}.zip'
            self.assertEqual(result['url'], expected[profile])
            cfg = export.verify(self.library.root/result['url'].removeprefix('files/'))
            self.assertEqual(cfg['source'], original['source'])
            self.assertNotEqual(cfg['runtime']['sha256'], original['runtime']['sha256'])
            self.assertEqual(cfg['runtime']['morphWeights'], 21)
            self.assertEqual((result['clips'], result['joints']), (22, 64))
        self.assertEqual(self.library.items()[0]['profiles'], expected)
        for name, stamp in stamps.items():
            path = self.actor/name
            self.assertEqual(stamp, (path.stat().st_mtime_ns, export.bundle.sha(path.read_bytes())))

    def test_first_export_can_target_a_variant(self):
        self.base.unlink()
        path = export.export(self.actor, 'play')
        self.assertEqual(path.name, 'iris-pixie-play.zip')
        self.assertFalse(self.base.exists())
        self.assertEqual(export.export(self.actor), self.base)
        self.assertTrue(path.exists())

    def test_invalid_profile_or_foreign_base_never_publishes(self):
        for profile in ('../escape', '', 'play.zip', 'PLAY', None, [], {}):
            with self.assertRaises(ValueError):
                self.library.pixie('iris', profile)
        self.assertFalse(self.library.status['busy'])
        shutil.copyfile(ROOT/'artifacts/violeta/violeta-pixie.zip', self.base)
        with self.assertRaises(ValueError):
            export.export(self.actor, 'play')
        self.assertEqual(export.verify(self.base)['id'], 'violeta')
        self.assertFalse((self.actor/'iris-pixie-play.zip').exists())


if __name__ == '__main__':
    unittest.main()
