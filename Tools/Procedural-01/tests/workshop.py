"""Check a fresh workshop without opening Blender or using external services."""
import http.client
import json
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import app
import catalog
import recipe


class WorkshopTests(unittest.TestCase):
    def test_presets(self):
        for name in ('iris', 'lyra', 'mika', 'sol', 'violeta', 'violeta-api'):
            self.assertEqual(recipe.load(ROOT / 'recipes' / f'{name}.json')['id'], name)
        self.assertEqual(catalog.actor()[0], recipe.load(ROOT / 'recipes/violeta.json'))

    def test_without_private_reference(self):
        with tempfile.TemporaryDirectory() as work, app.ThreadingHTTPServer(('127.0.0.1', 0), app.Handler) as server:
            server.library = app.Library(Path(work))
            with patch.object(app.sunburst_source, 'SOURCE', Path(work) / 'missing.png'), patch.object(app, 'generate') as generate:
                worker = threading.Thread(target=server.serve_forever, args=(0.05,))
                worker.start()
                connection = http.client.HTTPConnection(*server.server_address, timeout=5)
                try:
                    connection.request('GET', '/api/library')
                    data = json.loads(connection.getresponse().read())
                    self.assertEqual(data['items'], [])
                    self.assertEqual(data['defaultRecipe']['id'], 'iris')
                    self.assertFalse(data['sunburst'])
                    connection.request('GET', '/sunburst.png')
                    self.assertEqual(connection.getresponse().status, 404)
                    connection.request('POST', '/api/generate', (ROOT / 'recipes/violeta-api.json').read_bytes(),
                                       {'Content-Type': 'application/json'})
                    self.assertEqual(connection.getresponse().status, 400)
                    generate.assert_not_called()
                    self.assertFalse(server.library.status['busy'])
                finally:
                    connection.close()
                    server.shutdown()
                    worker.join()


if __name__ == '__main__':
    unittest.main()
