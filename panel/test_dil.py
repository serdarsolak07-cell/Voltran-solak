import urllib.request, urllib.error, json
def req(p,b=None):
    r=urllib.request.Request("http://127.0.0.1:3950"+p,
        data=json.dumps(b).encode() if b is not None else None,
        headers={"Content-Type":"application/json"})
    try:
        return urllib.request.urlopen(r,timeout=60).read().decode()
    except urllib.error.HTTPError as e:
        return "HTTP %s %s" % (e.code, e.read().decode())
print("health",req("/health"))
a=json.loads(req("/api/ayarlar")); print("dil once",a["dil"])
idx=req("/")
checks={
 "i18n": "I18N_EN" in idx and "Interface language" in idx and "applyLang" in idx,
 "sag-ust TR|EN": 'id="langswitch"' in idx and "setLang('tr')" in idx and "setLang('en')" in idx,
 "TR dugmesi": 'id="lang-tr"' in idx and ">TR<" in idx,
 "EN dugmesi": 'id="lang-en"' in idx and ">EN<" in idx,
 "ust barda": idx.index('id="langswitch"') < idx.index("</header>"),
 "kalici kayit": "jpost('/api/ayarlar',{dil:d})" in idx,
}
for k,v in checks.items(): print(k, "OK" if v else "FAIL")
assert all(checks.values()), checks
print("en",req("/api/ayarlar",{"dil":"en"})[:80])
assert json.loads(req("/api/ayarlar"))["dil"]=="en", "en kalici degil"
print("geri",req("/api/ayarlar",{"dil":a["dil"]})[:80])
son=json.loads(req("/api/ayarlar"))["dil"]; print("dil son",son)
assert son==a["dil"]
print("TEST_DIL GECTI")
