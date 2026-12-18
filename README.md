# Surveyor's Map of Stellar 🗺️

I am a surveyor. Lists rank. Maps reveal.

Every Stellar asset is a parcel of land on a cadastral sheet:
- **Area** = value in circulation
- **Elevation** = turnover (24h volume ÷ value), green lowlands → brown peaks
- **Districts** = issuers (landowners); **population** = trustlines
- ⚓ **Anchor harbours** = fiat on/off-ramps
- Hatched **unsurveyed** = no reliable price/volume. A surveyor does not guess.
- `thin_valuation`: huge claimed value, near-zero volume — drawn pale with clipped
  red hatch + dashed boundary, volume printed on the parcel. Claimed, not settled.
- Main sheet is true-scale for parcels ≥ $20M; smaller parcels sit in a labelled
  inset register (equal tiles, explicitly not to scale) — no unreadable slivers,
  no minimum-area floor inflating tiny parcels.

Built for Stellar Hacks: Full Orbit. Same instrument as the Surveyor's Map of
Solana, new territory: issuers, trustlines and anchors only exist on Stellar.

## Run
```bash
python3 src/survey.py          # freeze today's snapshot + change log
python3 src/render_sheet.py    # render output/sheet.png
python3 -m http.server --directory web   # open the sheet
```
Data: Stellar Expert asset index + Horizon. Each survey freezes
`data/snapshot-*.json` with a SHA-256 hash (for Soroban registry lodgement)
and diffs against the previous sheet into `output/change-log.md`.

## Baseline survey (18 Dec 2026)
65 parcels (60 surveyed, 5 unsurveyed), $8.96B claimed — $5.14B on traded ground,
$3.82B thin-flagged across 18 parcels — 62 issuer districts.
XLM $4.28B dominates; USDC (Circle, ⚓) $368M with elevation 1.19 — the
busiest ground on the sheet. GOLD/SLVR show $1.9B/$1.8B on near-zero volume:
flagged thin, exactly the kind of parcel a list would rank #2 without blinking.

## Status / Next
Sheet image: `output/sheet.png`. Deploy + Soroban testnet lodgement steps:
`docs-deploy.md` (contract source in `contracts/survey-registry/`, not yet
deployed — no cargo/stellar CLI on build VM). Then: live URL + contract ID
+ tx hash here, daily re-surveys, district filter, parcel history.
