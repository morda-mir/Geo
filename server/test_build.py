import tempfile
import unittest
from pathlib import Path

import build


class ServerBuildTests(unittest.TestCase):
    def test_domain_encoding(self):
        names = build.load_domains(build.SOURCE)
        self.assertIn('ru', names)
        self.assertIn('vk.com', names)
        self.assertEqual(len(names), len(set(names)))
        entry = list(build.fields(build.build_geosite(names)))
        self.assertEqual(len(entry), 1)
        fields = list(build.fields(entry[0][2]))
        self.assertEqual(fields[0], (1, 2, build.CODE))
        self.assertEqual(
            [list(build.fields(v)) for n, w, v in fields[1:]],
            [[(1, 0, 2), (2, 2, name.encode('ascii'))] for name in names])

    def test_reject_duplicate_domains(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / 'list'
            p.write_text('domain:ru\ndomain:ru\n')
            with self.assertRaises(ValueError):
                build.load_domains(p)

    def test_geoip_isolation(self):
        cidr = build.blob(1, bytes([192, 0, 2, 0])) + build.scalar(2, 24)
        ru = build.blob(1, b'RU') + build.blob(2, cidr)
        other = build.blob(1, b'US') + build.blob(2, cidr)
        self.assertEqual(build.extract_ru(build.blob(1, other) + build.blob(1, ru)),
                         build.blob(1, ru))
        for bad in (build.blob(1, other), build.blob(1, ru) * 2,
                    build.blob(1, ru + build.scalar(3, 1))):
            with self.assertRaises(ValueError):
                build.extract_ru(bad)

    def test_paths_are_isolated(self):
        self.assertEqual(build.SOURCE.parent, build.ROOT / 'src/server/geosite')
        self.assertEqual(build.OUTPUT, build.ROOT / 'server/dist')


if __name__ == '__main__':
    unittest.main()
