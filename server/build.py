"""Build isolated server-side Xray routing assets."""
from pathlib import Path
import argparse
import hashlib
import re
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'src/server/geosite/MORDA-SERVER-BLOCK'
OUTPUT = ROOT / 'server/dist'
GEOIP_URL = 'https://github.com/v2fly/geoip/releases/latest/download/geoip.dat'
CODE = b'MORDA-SERVER-BLOCK'


def varint(value):
    out = bytearray()
    while value >= 128:
        out.append((value & 127) | 128)
        value >>= 7
    out.append(value)
    return bytes(out)


def blob(n, value):
    return varint(n * 8 + 2) + varint(len(value)) + value


def scalar(n, value):
    return varint(n * 8) + varint(value)


def read_varint(data, pos):
    value = 0
    for shift in range(0, 70, 7):
        if pos >= len(data):
            raise ValueError('Truncated varint')
        b = data[pos]
        pos += 1
        value |= (b & 127) << shift
        if b < 128:
            return value, pos
    raise ValueError('Invalid varint')


def fields(data):
    pos = 0
    while pos < len(data):
        key, pos = read_varint(data, pos)
        n, wire = key >> 3, key & 7
        if not n:
            raise ValueError('Invalid field number')
        if wire == 0:
            value, pos = read_varint(data, pos)
        elif wire in (1, 2, 5):
            if wire == 2:
                size, pos = read_varint(data, pos)
            else:
                size = 8 if wire == 1 else 4
            end = pos + size
            if end > len(data):
                raise ValueError('Truncated field')
            value, pos = data[pos:end], end
        else:
            raise ValueError('Unsupported wire type')
        yield n, wire, value


def load_domains(path):
    names = []
    for line in path.read_text(encoding='utf-8').splitlines():
        line = line.split('#', 1)[0].strip()
        if not line:
            continue
        if not line.startswith('domain:'):
            raise ValueError('Only domain suffix rules are supported')
        name = line[7:]
        if len(name) > 253 or not all(re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?', label)
                                      for label in name.split('.')):
            raise ValueError(f'Invalid domain: {name}')
        names.append(name)
    if not names or len(set(names)) != len(names):
        raise ValueError('Empty or duplicate domain list')
    return sorted(names)


def build_geosite(names):
    # GeoSiteList.entry / GeoSite.country_code / GeoSite.domain
    # Xray Domain.RootDomain = 2 (domain and subdomains).
    return blob(1, blob(1, CODE) + b''.join(
        blob(2, scalar(1, 2) + blob(2, name.encode('ascii'))) for name in names
    ))


def extract_ru(data):
    matches = []
    for n, w, entry in fields(data):
        if (n, w) != (1, 2):
            continue
        members = list(fields(entry))
        codes = [v for a, b, v in members if (a, b) == (1, 2)]
        if codes != [b'RU']:
            continue
        if any(a == 3 and b == 0 and v for a, b, v in members):
            raise ValueError('Unexpected inverse RU category')
        cidrs = [v for a, b, v in members if (a, b) == (2, 2)]
        if not cidrs:
            raise ValueError('Empty RU category')
        for cidr in cidrs:
            parts = list(fields(cidr))
            ips = [v for a, b, v in parts if (a, b) == (1, 2)]
            prefixes = [v for a, b, v in parts if (a, b) == (2, 0)]
            if (len(ips) != 1 or len(ips[0]) not in (4, 16) or
                    len(prefixes) != 1 or not 1 <= prefixes[0] <= len(ips[0]) * 8):
                raise ValueError('Invalid RU CIDR')
        matches.append(entry)
    if len(matches) != 1:
        raise ValueError('Expected exactly one RU category')
    return blob(1, matches[0])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--geoip-source', type=Path)
    args = parser.parse_args()
    names = load_domains(SOURCE)
    if args.geoip_source:
        data = args.geoip_source.read_bytes()
    else:
        with urllib.request.urlopen(GEOIP_URL, timeout=90) as response:
            data = response.read(64 * 1024 * 1024 + 1)
    if not data or len(data) > 64 * 1024 * 1024:
        raise ValueError('Unexpected upstream GeoIP size')
    assets = {'geosite-server.dat': build_geosite(names),
              'geoip-server.dat': extract_ru(data)}
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for filename, payload in assets.items():
        (OUTPUT / filename).write_bytes(payload)
        (OUTPUT / (filename + '.sha256')).write_bytes(
            (hashlib.sha256(payload).hexdigest() + '\n').encode('ascii'))
    print(f'{len(names)} domain suffix rules; isolated RU GeoIP category')


if __name__ == '__main__':
    main()
