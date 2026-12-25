import json, os, subprocess, sys, time, urllib.request
os.chdir('/media/s/PROJELER/Voltran/ortak-hafiza')
sys.path.insert(0, '.')
import hafiza
hafiza.init_db()

print('1 cekirdek bos:', hafiza.cekirdek_oku())
print('2 cekirdek yaz:', hafiza.cekirdek_yaz('TEST cekirdek: kimlik satiri', kaynak='test-v3'))
print('3 cekirdek oku:', hafiza.cekirdek_oku()['icerik'])
print('4 sinir asimi:', hafiza.cekirdek_yaz('x' * 2500, kaynak='test-v3'))
print('5 cekirdek geri al:', hafiza.geri_al(kaynak='test-v3'))
print('6 cekirdek tekrar bos mu:', repr(hafiza.cekirdek_oku()['icerik']))

kid = hafiza.yaz('TEST v3 kaydi ilk hali', katman='kisa', kaynak='test-v3',
                 agac_yolu='test/v3', kavramlar=['test-kavram'])
print('7 kayit yaz id:', kid)
print('8 guncelle:', hafiza.guncelle(kid, 'TEST v3 kaydi ikinci hali', kaynak='test-v3'))
print('9 gecmis:', [(g['id'], g['islem'], g['kaynak']) for g in hafiza.gecmis_liste(5, kid)])
print('10 guncelleme geri al:', hafiza.geri_al(kaynak='test-v3'))
print('11 icerik ilk haline dondu mu:',
      [k['icerik'] for k in hafiza.kayitlar(dal='test/v3')])
print('12 sil:', hafiza.sil(kid, kaynak='test-v3'))
print('13 silme geri al:', hafiza.geri_al(kaynak='test-v3'))
print('14 kayit geri geldi mi:', [k['id'] for k in hafiza.kayitlar(dal='test/v3')])
# test kaydini temizle (gecmise silme olarak islenir, geri alinabilir)
print('15 test kaydi temizle:', hafiza.sil(kid, kaynak='test-v3'))

r = hafiza.ara('gece uyku')
print('16 ara cekirdek alani var mi:', 'cekirdek' in r,
      'sonuc:', len(r['sonuclar']), 'bag:', len(r['bag_yoluyla']),
      'anlam:', len(r['anlam_yoluyla']))
print('17 istatistik:', hafiza.istatistik())

# API
env = {k: v for k, v in os.environ.items() if k not in ('PYTHONHOME', 'PYTHONPATH')}
srv = subprocess.Popen([sys.executable, 'hafiza.py', 'sunucu'], env=env,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    time.sleep(1.5)
    def getir(yol):
        with urllib.request.urlopen('http://127.0.0.1:3925' + yol, timeout=5) as x:
            return json.loads(x.read())
    def gonder(yol, govde):
        req = urllib.request.Request('http://127.0.0.1:3925' + yol,
            data=json.dumps(govde).encode(), headers={'Content-Type': 'application/json'})
        with urllib.request.urlopen(req, timeout=5) as x:
            return json.loads(x.read())
    print('18 API saglik:', getir('/api/saglik'))
    print('19 API cekirdek:', getir('/api/cekirdek')['boyut'], 'karakter')
    print('20 API cekirdek yaz:', gonder('/api/cekirdek', {'icerik': 'TEST api cekirdek', 'kaynak': 'test-v3'}))
    print('21 API gecmis adet:', len(getir('/api/gecmis?limit=3')))
    print('22 API geri-al:', gonder('/api/geri-al', {'kaynak': 'test-v3'}))
    print('23 API ara cekirdek var mi:', 'cekirdek' in getir('/api/ara?q=uyku'))
finally:
    srv.terminate()
    srv.wait(timeout=5)
print('24 sunucu kapatildi')

# MCP
istekler = [
    {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
    {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
    {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
     "params": {"name": "hafiza_cekirdek", "arguments": {}}},
    {"jsonrpc": "2.0", "id": 4, "method": "tools/call",
     "params": {"name": "hafiza_sor", "arguments": {"sorgu": "gece uyku"}}},
    {"jsonrpc": "2.0", "id": 5, "method": "tools/call",
     "params": {"name": "hafiza_gecmis", "arguments": {"limit": 2}}},
]
girdi = '\n'.join(json.dumps(x) for x in istekler) + '\n'
cikti = subprocess.run([sys.executable, 'mcp_hafiza.py'], input=girdi,
                       capture_output=True, text=True, env=env, timeout=30).stdout
for satir in cikti.strip().split('\n'):
    d = json.loads(satir)
    if d.get('id') == 2:
        print('25 MCP aletler:', [a['name'] for a in d['result']['tools']])
    elif d.get('id') in (3, 4, 5):
        metin = d['result']['content'][0]['text']
        print(f"26 MCP cevap {d['id']}:", metin[:120])
print('TEST BITTI')
