"""Configuration parsing tests. Run: python -m unittest discover -s tests"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("PITHOS_URL", "http://127.0.0.1:8080")

import pithos_mcp as pm  # noqa: E402


class LoadHosts(unittest.TestCase):
    def test_single_url_uses_shared_credential(self):
        h = pm.load_hosts({"PITHOS_URL": "http://192.0.2.5:8080/",
                           "PITHOS_USER": "admin", "PITHOS_PASS": "pw"})
        self.assertEqual(list(h), ["default"])
        self.assertEqual(h["default"]["url"], "http://192.0.2.5:8080")
        self.assertEqual(h["default"]["auth"], ("admin", "pw"))

    def test_hosts_order_and_per_host_credential(self):
        h = pm.load_hosts({
            "PITHOS_HOSTS": "lab=http://a:8080, nj=http://root:s%40cret@b:8081",
            "PITHOS_USER": "admin", "PITHOS_PASS": "shared"})
        self.assertEqual(list(h), ["lab", "nj"])
        self.assertEqual(h["lab"]["auth"], ("admin", "shared"))
        self.assertEqual(h["nj"]["auth"], ("root", "s@cret"))
        self.assertEqual(h["nj"]["url"], "http://b:8081")  # credential stripped

    def test_hosts_wins_over_url(self):
        h = pm.load_hosts({"PITHOS_HOSTS": "a=http://a:8080",
                           "PITHOS_URL": "http://other:8080"})
        self.assertEqual(list(h), ["a"])

    def test_legacy_tupperware_names(self):
        h = pm.load_hosts({"TUPPERWARE_URL": "http://old:8080"})
        self.assertEqual(h["default"]["url"], "http://old:8080")
        self.assertIsNone(h["default"]["auth"])

    def test_errors_never_echo_credentials(self):
        bad = [{"PITHOS_HOSTS": "x=ftp://u:topsecret@h"},
               {"PITHOS_HOSTS": "bad name=http://u:topsecret@h"},
               {"PITHOS_HOSTS": "a=http://h,a=http://u:topsecret@h"},
               {"PITHOS_URL": "http://u:topsecret@h:notaport"},
               {}]
        for env in bad:
            with self.assertRaises(pm.ConfigError) as cm:
                pm.load_hosts(env)
            self.assertNotIn("topsecret", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
