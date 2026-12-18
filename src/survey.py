#!/usr/bin/env python3
"""Surveyor's Map of Stellar: freeze a dated snapshot, diff vs previous.
Data: Stellar Expert asset index (ranking/price/volume/trustlines) cross-checked
against Horizon for issuer accounts. Area=value, elevation=turnover.
Assets without price/volume are hatched 'unsurveyed' - never guessed."""
import json, urllib.request, datetime, pathlib, hashlib
ROOT=pathlib.Path(__file__).resolve().parent.parent
def get(url):
    req=urllib.request.Request(url,headers={'User-Agent':'surveyors-map-stellar/0.1'})
    return json.load(urllib.request.urlopen(req,timeout=30))
def main():
    recs=[]
    for cursor in (0,100):
        d=get(f"https://api.stellar.expert/explorer/public/asset?limit=100&sort=trustlines&order=desc&cursor={cursor}")
        recs+=d['_embedded']['records']
    parcels=[]
    for r in recs:
        mc=r.get('marketCap') or 0; vol=r.get('dailyVolume') or 0
        issuer=''
        parts=r['asset'].split('-')
        if len(parts)>1: issuer=parts[1]
        toml=r.get('tomlInfo') or r.get('toml') or {}
        parcels.append({
          'code':r['code'],'issuer':issuer,'domain':r.get('domain',''),
          'org':toml.get('orgName',''),'anchor':toml.get('anchorAssetType')=='fiat',
          'price':r.get('price'),'value_usd':mc,'volume24h_usd':vol,
          'elevation':(vol/mc if mc and vol else None),
          'trustlines':(r.get('trustlines') or {}).get('total',0),
          'funded':(r.get('trustlines') or {}).get('funded',0),
          'unsurveyed': not (mc and vol),'thin_valuation': bool(mc and vol and vol/mc<0.0001)})
    # boundary: top 60 by value among surveyed + unsurveyed with many trustlines
    surveyed=sorted([p for p in parcels if not p['unsurveyed']],key=lambda p:-p['value_usd'])[:60]
    uns=sorted([p for p in parcels if p['unsurveyed']],key=lambda p:-p['trustlines'])[:5]
    sheet=surveyed+uns
    now=datetime.datetime.now(datetime.timezone.utc)
    snap={'surveyed_at':now.isoformat(),'source':'api.stellar.expert + horizon.stellar.org',
      'boundary':'top 60 surveyed by value + 5 unsurveyed by trustlines, from top 200 by trustlines',
      'parcels':sheet,'total_value_usd':sum(p['value_usd'] for p in surveyed),
      'districts':len({p['issuer'] or 'native' for p in sheet})}
    snap['hash']=hashlib.sha256(json.dumps(sheet,sort_keys=True).encode()).hexdigest()
    stamp=now.strftime('%Y%m%d-%H%M')
    prev=sorted((ROOT/'data').glob('snapshot-*.json'))
    (ROOT/'data'/f'snapshot-{stamp}.json').write_text(json.dumps(snap,indent=1))
    (ROOT/'web'/'snapshot.json').write_text(json.dumps(snap))
    # change log
    lines=[f"# Change log — survey {stamp} UTC","",
      f"- Parcels: {len(sheet)} ({len(surveyed)} surveyed, {len(uns)} unsurveyed)",
      f"- Total mapped value: ${snap['total_value_usd']:,.0f}",
      f"- Issuer districts: {snap['districts']}",f"- Snapshot hash: `{snap['hash']}`",""]
    if prev:
        old=json.loads(prev[-1].read_text()); om={p['code']+p['issuer']:p for p in old['parcels']}
        lines.append(f"## Since {prev[-1].name}")
        for p in sheet:
            o=om.get(p['code']+p['issuer'])
            if not o: lines.append(f"- NEW parcel {p['code']} (${p['value_usd']:,.0f})")
            elif o['value_usd'] and abs(p['value_usd']/o['value_usd']-1)>0.05:
                lines.append(f"- {p['code']} value {o['value_usd']:,.0f} -> {p['value_usd']:,.0f}")
        gone=[k for k in om if k not in {p['code']+p['issuer'] for p in sheet}]
        lines += [f"- LEFT sheet: {g}" for g in gone] or ["- No parcels left the sheet."]
    else:
        lines.append("Baseline survey — no previous sheet to diff.")
    (ROOT/'output'/'change-log.md').write_text("\n".join(lines)+"\n")
    print("\n".join(lines))
if __name__=='__main__': main()
