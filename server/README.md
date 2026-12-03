# Server geo

Server-side regional traffic filtering rules.

Manual workflow: `build-server-geo` (main only).

Sources: `src/server/geosite/` and upstream v2fly GeoIP (RU only).

Outputs: `server/dist/geosite-server.dat`, `server/dist/geoip-server.dat` and SHA-256 sidecars. Independent of client assets and profiles.

Xray external rule references:
- `ext:geosite-server.dat:MORDA-SERVER-BLOCK`
- `ext:geoip-server.dat:RU`

Install the separate files on exit nodes before referencing them. Shared infrastructure and geolocation data may cause false positives.
