import json, unittest
from plugin_mcp import Catalog, call_tool, handle_rpc, load_config

class T(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cat = Catalog(load_config()["depo"])
    def test_katalog(self):
        self.assertGreater(len(self.cat.plugins), 50)
        s = self.cat.stats(); self.assertEqual(s["toplam"], len(self.cat.plugins))
    def test_arama(self):
        r = self.cat.search("code review"); self.assertTrue(r)
        r2 = self.cat.search("conductor"); self.assertTrue(any("conductor" in p["name"] for p in r2))
    def test_turkce(self):
        self.assertIsInstance(self.cat.search("güvenlik"), list)
    def test_get_validate(self):
        p = self.cat.plugins[0]
        self.assertEqual(call_tool(self.cat, "get_plugin", {"id": p["id"]})["id"], p["id"])
        self.assertIn("gecerli", call_tool(self.cat, "validate_plugin", {"id": p["id"]}))
    def test_dosya_guvenlik(self):
        p = self.cat.plugins[0]
        with self.assertRaises(Exception):
            call_tool(self.cat, "get_plugin_file", {"id": p["id"], "path": "../../etc/passwd"})
        with self.assertRaises(Exception):
            call_tool(self.cat, "get_plugin_file", {"id": p["id"], "path": ".env"})
    def test_rpc(self):
        r = handle_rpc(self.cat, {"jsonrpc": "2.0", "id": 1, "method": "initialize"})
        self.assertEqual(r["result"]["serverInfo"]["name"], "voltran-plugin-mcp")
        r = handle_rpc(self.cat, {"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        self.assertEqual(len(r["result"]["tools"]), 6)
        r = handle_rpc(self.cat, {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                                  "params": {"name": "plugin_stats", "arguments": {}}})
        self.assertGreater(json.loads(r["result"]["content"][0]["text"])["toplam"], 50)
    def test_tekrar_yok(self):
        ids = [p["id"] for p in self.cat.plugins]
        self.assertEqual(len(ids), len(set(ids)))

if __name__ == "__main__":
    unittest.main()
