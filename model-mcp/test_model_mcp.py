#!/usr/bin/env python3
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ["MODEL_MCP_CONFIG"] = str(
    Path(tempfile.mkdtemp()) / "config.json")
os.environ["MODEL_MCP_ENV"] = str(Path(tempfile.mkdtemp()) / ".env")
for k in ("DEEPSEEK_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY",
          "XAI_API_KEY", "NVIDIA_API_KEY", "OPENROUTER_API_KEY",
          "ANTHROPIC_API_KEY"):
    os.environ.pop(k, None)

import model_mcp as m


class TestModel(unittest.TestCase):
    def test_8_aktif(self):
        self.assertEqual(len(m.ACTIVE), 8)
        ids = [p["id"] for p in m.ACTIVE]
        self.assertEqual(ids, ["deepseek", "gemini", "xai", "nvidia",
                               "openrouter", "particle", "yerel", "anthropic"])

    def test_particle_ayri_anahtar(self):
        p = m.resolve_provider("particle")
        self.assertEqual(p["env"], ["PARTICLE_API_KEY"])
        self.assertEqual(p["varsayilan_model"], "particle-ai/particle-1:free")
        self.assertEqual(p["base_url"], "https://openrouter.ai/api/v1")
        o = m.resolve_provider("openrouter")
        self.assertEqual(o["env"], ["OPENROUTER_API_KEY"])
        self.assertEqual(o["varsayilan_model"], "deepseek/deepseek-chat")

    def test_alias(self):
        self.assertEqual(m.resolve_provider("grok")["id"], "xai")
        self.assertEqual(m.resolve_provider("claude")["id"], "anthropic")
        self.assertIsNone(m.resolve_provider("yok-boyle"))

    def test_anahtar_gosterilmez(self):
        with mock.patch.dict(os.environ, {"DEEPSEEK_API_KEY": "sk-gizli123"}):
            out = json.dumps(m.tool_saglayicilar({}))
            self.assertNotIn("sk-gizli123", out)
            self.assertTrue(m.provider_view(m.ACTIVE[0])["anahtar_var"])

    def test_onaysiz_sohbet_red(self):
        with self.assertRaises(ValueError):
            m.tool_sohbet({"prompt": "selam"})

    def test_anahtarsiz_test_ag_yok(self):
        out = m.tool_test({"saglayici": "deepseek", "onay": True})
        self.assertEqual(out["durum"], "anahtar_yok")

    def test_sec_kod(self):
        out = m.tool_sec({"gorev": "kod"})
        self.assertEqual(out["yedek_zinciri"][0]["id"], "anthropic")

    def test_sohbet_mock(self):
        fake = {"choices": [{"message": {"content": "merhaba"}}],
                "usage": {"total_tokens": 3}}
        with mock.patch.dict(os.environ, {"DEEPSEEK_API_KEY": "x"}), \
                mock.patch.object(m, "http_json", return_value=fake) as hj:
            out = m.tool_sohbet({"prompt": "selam", "onay": True,
                                 "saglayici": "deepseek"})
            self.assertEqual(out["cevap"], "merhaba")
            self.assertIn("api.deepseek.com", hj.call_args[0][0])

    def test_yedek_zinciri(self):
        fake = {"choices": [{"message": {"content": "gemini cevap"}}]}
        env = {"DEEPSEEK_API_KEY": "x", "GEMINI_API_KEY": "y"}
        with mock.patch.dict(os.environ, env), \
                mock.patch.object(m, "http_json",
                                  side_effect=[OSError("down"), fake]):
            out = m.tool_sohbet({"prompt": "selam", "onay": True,
                                 "gorev": "genel"})
            self.assertEqual(out["saglayici"], "gemini")
            self.assertEqual(len(out["denenenler"]), 1)

    def test_zincir_sirasi(self):
        fake = {"choices": [{"message": {"content": "nvidia cevap"}}]}
        env = {"NVIDIA_API_KEY": "x", "OPENROUTER_API_KEY": "y"}
        with mock.patch.dict(os.environ, env), \
                mock.patch.object(m, "http_json", return_value=fake) as hj:
            out = m.tool_sohbet({"prompt": "selam", "onay": True,
                                 "zincir": ["nvidia", "openrouter"]})
            self.assertEqual(out["saglayici"], "nvidia")
            self.assertIn("integrate.api.nvidia.com", hj.call_args[0][0])

    def test_anthropic_mock(self):
        fake = {"content": [{"type": "text", "text": "claude cevap"}]}
        with mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "x"}), \
                mock.patch.object(m, "http_json", return_value=fake) as hj:
            out = m.tool_sohbet({"prompt": "selam", "onay": True,
                                 "saglayici": "anthropic"})
            self.assertEqual(out["cevap"], "claude cevap")
            self.assertIn("/v1/messages", hj.call_args[0][0])
            self.assertEqual(hj.call_args[0][2]["x-api-key"], "x")

    def test_mcp_liste(self):
        r = m.mcp_handle({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
        self.assertEqual(len(r["result"]["tools"]), 7)

    def test_mask(self):
        self.assertNotIn("sk-abcdef123456", m.mask("hata sk-abcdef123456"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
