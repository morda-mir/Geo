# Shared Morda rules for RabbitHole / Mihomo

`build_morda_mihomo.py` exports only the categories referenced by
`dist/incy-routing-v2.json` from the existing `dist/geosite.dat` and
`dist/geoip.dat`. Both the original and V2 INCY profiles currently use the same
routing policy. Existing compiled assets and INCY/Happ profiles are read-only
inputs to this exporter.

## Published providers

Canonical base URL:
`https://raw.githubusercontent.com/morda-mir/Geo/main/dist/mihomo/`

| File | Mihomo behavior | Policy field |
|---|---|---|
| `block-domains.txt` | classical | BlockSites |
| `proxy-domains.txt` | classical | ProxySites |
| `proxy-ips.txt` | ipcidr | ProxyIp |
| `direct-domains.txt` | classical | DirectSites |
| `direct-ips.txt` | ipcidr | DirectIp |

Use `format: text` with these files. `manifest.json` records category references,
input SHA-256 values, provider hashes, counts, and the shared DNS policy.

Domain matching preserves the compiled domain type: exact, suffix, keyword,
or regular expression. IP providers preserve both IPv4 and IPv6 CIDRs.
Unsupported attributed/inverse categories, missing/duplicate categories,
empty lists, and catch-all proxy IP ranges fail the build rather than silently
changing routing behavior.

## Routing and DNS

The providers contain sets, not routing order. In the RabbitHole MIHOMO /
Default template, the order revised on 2026-11-04 is:

1. Block domains → REJECT.
2. Proxy domains → selected VPN server.
3. Explicit direct domains → DIRECT.
4. Selected proxy IP ranges → selected VPN server.
5. Direct/private IP ranges → DIRECT.
6. Unmatched traffic → DIRECT.

This refines the Mihomo template's matching order without changing the shared
domain/IP sets or existing Happ/INCY profiles. An explicit direct domain takes
priority over a shared proxy IP; an explicit proxy domain retains its priority.

Apply `no-resolve` to the IP `RULE-SET` entries to preserve the shared `AsIs`
policy instead of resolving every unrelated domain solely to test IP lists.
`no-resolve` does not prevent matching an IP already present in connection
metadata, which is why explicit direct domains precede proxy IP rules.
Roblox, Discord voice cloud ranges, and legacy Brawl Stars IPs are not reactivated.
The current proxy IP categories are Telegram, Facebook/Meta, Twitter, and the
narrow custom OpenAI set.

The template's default DNS is Yandex UDP `77.88.8.8`. A `nameserver-policy` for
`rule-set:morda-proxy-sites` uses Google DoH through the selected VPN group;
explicit direct domains also use Yandex UDP. An unlisted domain therefore does
not depend on the selected VPN just to resolve. Node/bootstrap DNS must be independent
of the VPN group to avoid a dependency loop. Changes to the shared DNS policy or
route order require reviewing the served YAML template as well as the providers.
The maintained template and deployment instructions are in
[morda/configs/rabbithole-routing.template.yaml](https://github.com/morda-mir/morda/blob/codex/sync-morda-localization/configs/rabbithole-routing.template.yaml)
and [the RabbitHole runbook](https://github.com/morda-mir/morda/blob/codex/sync-morda-localization/docs/remna-stack/rabbithole-install.md).

On RabbitHole select **Routing → Default**, which uses the provider's configured
rules. Off/Global sends all traffic through a selected proxy; Included/Excluded
replace provider rules with user selections. The app's separate built-in service
lists are not substitutes for these Morda providers.

Updating providers does not update DNS or rule order in an already downloaded
YAML. After changing MIHOMO / Default in Panel, refresh the existing RabbitHole
subscription and reconnect. A Git commit alone does not apply the Panel template.

HTTP providers can update every 86400 seconds while the core is running. A
deployment may relay the canonical files through the existing subscription host
so first-time downloads do not depend on direct GitHub access. Such a relay must
be restricted to the five provider names and manifest, not arbitrary URLs.

## Build and updates

```sh
python3 -m unittest discover -s tests -v
python3 build_morda_mihomo.py
python3 build_morda_mihomo.py --check
```

The existing `build-happ-compatible-geo` workflow remains the sole writer of
`dist/*.dat`. A successful non-PR run triggers `build-mihomo-routing`, which
checks out current main and exports providers from the newly generated assets.
Changes to the Mihomo exporter/tests/workflow can run the new workflow directly
without rebuilding Happ assets. Both workflows share the `geo-dist-main`
concurrency group. The new workflow commits only `dist/mihomo`.

The provider export is deterministic and has no external dependencies. Updating
domain/IP source rules continues to use the existing production workflow.
