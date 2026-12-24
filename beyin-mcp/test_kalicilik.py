import sys, os
sys.path.insert(0, "Voltran/beyin-mcp")
import beyin_mcp as b
m = ("is:\n1. kod_yaz ile iptv/kur.py olustur ve kanallar.json yaz\n"
     "2. kod_calistir ile python3 iptv/kur.py calistir\n"
     "3. iptv/index.html olustur\n"
     "4. Masaustune IPTV.desktop kisayolu koy\n"
     "5. kac kanal calisiyor rapor ver")
print(b.yapilacaklari_cikar(m))
o = {"id":"test1234","mesajlar":[],"adimlar":[],"komutlar":[],
     "yapilacaklar":b.yapilacaklari_cikar(m),"hatalar":{},
     "durum":"calisiyor","gorev_metni":m,"mod":"otomatik","zaman":0}
print([(d["durum"], d["kanit"]) for d in b.dogrula(o)])
b.kaydet(o); b.OTURUMLAR.clear()
o2 = b.gorev_yukle("test1234")
print("yuklendi", o2["durum"], len(o2["yapilacaklar"]))
os.remove(b.GOREV_DIR/"test1234.json")
print("liste", b.gorev_listesi()["yarim"])
