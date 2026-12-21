#!/usr/bin/env python3
"""Search with explicit voltage must not show other voltages (R38, 21.12). Usage: search_voltage_check.py [theme_id]  (no id = live)"""
import sys, re, time, subprocess, urllib.parse
BASE = "https://tienda.mi-patin.es"
UA = "mp-gate/1.0"
tid = sys.argv[1] if len(sys.argv) > 1 else None
jar = "/tmp/svc.jar"
subprocess.run(["rm", "-f", jar])
def get(url):
    return subprocess.run(["curl", "-sg", "-c", jar, "-b", jar, "-A", UA, url], capture_output=True, text=True).stdout
if tid: get(f"{BASE}/?preview_theme_id={tid}")
QS = ["cargador 48v", "cargador 36v", "cargador 60v", "cargador 52v", "cargador 72v", "cargador 24v", "cargador 48 v",
      "cargador 48V GX16", "cargador 36v xiaomi", "cargador 42v", "bateria 36v", "bateria 48v", "bateria 60v", "bateria 52v",
      "cargador 48v dc", "cargador 60v julet", "cargador 36v dc 8mm", "charger 48v", "ladegerät 48v", "chargeur 60v",
      "bateria 36v xiaomi", "cargador 72v gx16", "cargador 52v gx16", "cargador 24v dc", "bms 36v", "bms 48v", "bms 60v", "cargador 12v", "cargador 84v", "cargador 67v"]
bad = 0
for q in QS:
    m = re.search(r"(\d+)\s?v\b", q.lower()); want = m.group(1)
    h = get(f"{BASE}/search/suggest?section_id=predictive-search&q={urllib.parse.quote_plus(q)}&resources[type]=product&resources[limit]=10")
    hs = sorted(set(re.findall(r'href="[^"]*?/products/([^"?]+)', h)))
    for x in hs:
        mm = re.match(r"(?:cargador|bateria|bms)[a-z-]*?-?(\d{2})v", x)
        mm = re.search(r"(?:cargador|bateria|bms)(?:-premium|-original)?-(\d{2,3})v", x)
        if mm and mm.group(1) != want:
            print(f"BAD q='{q}' want {want}V got {x}"); bad += 1
    time.sleep(2.5)
print(f"search_voltage: {bad} problems")
sys.exit(1 if bad else 0)
