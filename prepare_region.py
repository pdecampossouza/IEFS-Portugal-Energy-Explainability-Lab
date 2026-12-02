"""Fetch one E-REDES CP4 and Open-Meteo grid; derive the same UTC 6-hour data contract.
Requires Internet. CP4 is a postal area, not a complete municipality.
This downloader's network calls must be verified on a connected computer.
"""
from __future__ import annotations
import argparse, csv, hashlib, json, math, time
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

START='2022-11-01'; END='2023-09-30'
E_API='https://e-redes.opendatasoft.com/api/explore/v2.1/catalog/datasets/consumos_horario_codigo_postal/exports/json'
W_API='https://archive-api.open-meteo.com/v1/archive'


def fetch_json(url):
    for i in range(3):
        try:
            with urlopen(Request(url,headers={'User-Agent':'IEFS-Teaching-Lab/0.1'}),timeout=120) as f:return json.load(f)
        except Exception as exc:
            if i==2:raise RuntimeError(f'Could not obtain {url}') from exc
            time.sleep(2**i)


def round_half_up(x,step):return math.floor(x/step+.5)*step


def aggregate(energy,weather):
    start=datetime.fromisoformat(START).replace(tzinfo=timezone.utc)
    end=datetime.fromisoformat(END).replace(tzinfo=timezone.utc)+timedelta(days=1)
    n=int((end-start).total_seconds()/3600);groups=defaultdict(list)
    for row in energy:
        t=datetime.fromisoformat(row['datahora'].replace('Z','+00:00'))
        if t.tzinfo is None:raise ValueError('Naive energy timestamp; ambiguous UTC conversion')
        groups[t.astimezone(timezone.utc)].append(row['consumo'])
    if int(weather.get('utc_offset_seconds',-999))!=0:raise ValueError('Weather must use GMT/UTC')
    h=weather['hourly'];keys=['temperature_2m','relative_humidity_2m','shortwave_radiation']
    if any(len(h[k])!=len(h['time']) for k in keys):raise ValueError('Weather arrays have different lengths')
    w={}
    for i,s in enumerate(h['time']):
        t=datetime.fromisoformat(s).replace(tzinfo=timezone.utc)
        if t in w:raise ValueError('Duplicate weather timestamp')
        w[t]=tuple(h[k][i] for k in keys)
    rows=[];flags=[]
    for i in range(0,n,6):
        t=start+timedelta(hours=i);hours=[t+timedelta(hours=k) for k in range(6)]
        valid=True;vals=[]
        for a in hours:
            v=groups.get(a,[])
            if len(v)!=1 or not isinstance(v[0],(int,float)) or not math.isfinite(v[0]) or v[0]<0:
                valid=False;flags.append({'utc':a.isoformat(),'values':v})
            else:vals.append(v[0])
        met=[w.get(a) for a in hours]
        if any(m is None or any(x is None or not math.isfinite(x) for x in m) for m in met):climate=['']*4
        else:
            temp,rh,solar=zip(*met)
            climate=[f'{round_half_up(sum(max(18-x,0) for x in temp),.5):.1f}',f'{round_half_up(sum(max(x-22,0) for x in temp),.5):.1f}',int(round_half_up(sum(rh)/6,1)),int(round_half_up(sum(solar)/6,10))]
        rows.append([t.isoformat(),f'{round_half_up(sum(vals)/1000,.01):.2f}' if valid else '',*climate])
    audit={'source_energy_rows':len(energy),'unique_energy_timestamps':len(groups),'weather_rows':len(w),'weather_grid_lat':weather.get('latitude'),'weather_grid_lon':weather.get('longitude'),'utc_offset_seconds':weather.get('utc_offset_seconds'),'blocks':len(rows),'valid_energy_blocks':sum(r[1]!='' for r in rows),'missing_weather_blocks':sum(r[2]=='' for r in rows),'ambiguous_or_missing_hours':flags}
    return rows,audit


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--postal-code',required=True);p.add_argument('--lat',type=float,required=True);p.add_argument('--lon',type=float,required=True);p.add_argument('--out',type=Path,required=True);args=p.parse_args()
    if len(args.postal_code)!=4 or not args.postal_code.isdigit():raise ValueError('Use a verified four-digit postal code')
    energy_url=E_API+'?'+urlencode({'where':f'codigo_postal="{args.postal_code}"','select':'datahora,consumo','order_by':'datahora'})
    weather_url=W_API+'?'+urlencode({'latitude':args.lat,'longitude':args.lon,'start_date':START,'end_date':END,'hourly':'temperature_2m,relative_humidity_2m,shortwave_radiation','timezone':'GMT'})
    energy=fetch_json(energy_url);weather=fetch_json(weather_url)
    if not isinstance(energy,list) or not energy:raise ValueError('No published energy observations for this CP4')
    rows,audit=aggregate(energy,weather);audit.update({'postal_code':args.postal_code,'query_lat':args.lat,'query_lon':args.lon,'energy_url':energy_url,'weather_url':weather_url,'retrieved_utc':datetime.now(timezone.utc).isoformat()})
    if audit['valid_energy_blocks']<int(.90*len(rows)) or audit['missing_weather_blocks']>int(.05*len(rows)):
        raise ValueError(f'Coverage below acceptance threshold; select a different verified postal area: {audit["valid_energy_blocks"]}/{len(rows)}')
    args.out.parent.mkdir(parents=True,exist_ok=True)
    with args.out.open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f);w.writerow(['block_start_utc','energy_mwh','heating_degree_hours_18','cooling_degree_hours_22','humidity_pct','radiation_w_m2']);w.writerows(rows)
    audit['sha256']=hashlib.sha256(args.out.read_bytes()).hexdigest()
    args.out.with_suffix('.audit.json').write_text(json.dumps(audit,indent=2),encoding='utf-8');print(json.dumps(audit,indent=2))

if __name__=='__main__':main()
