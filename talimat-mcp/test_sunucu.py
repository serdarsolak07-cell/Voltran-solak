#!/usr/bin/env python3
import json, urllib.request
TABAN = "http://127.0.0.1:3939"
def post(govde):
    req = urllib.request.Request(TABAN + "/mcp", data=json.dumps(govde).encode(),
                                 headers={"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=10).read())
print("saglik:", urllib.request.urlopen(TABAN + "/saglik", timeout=10).read().decode())
print("initialize:", post({"jsonrpc":"2.0","id":1,"method":"initialize"})["result"]["serverInfo"])
print("araclar:", [t["name"] for t in post({"jsonrpc":"2.0","id":2,"method":"tools/list"})["result"]["tools"]])
c = post({"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"talimat_uret","arguments":{
    "baslik":"Test Projesi","fikir":"Evdeki kameraları tek panelde gösteren Türkçe bir panel istiyorum."}}})
metin = c["result"]["content"][0]["text"]
print("talimat uretildi:", "Talimat: Test Projesi" in metin, "| hata yok:", not c["result"]["isError"])
print(post({"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"proje_listele","arguments":{}}})["result"]["content"][0]["text"])
print(post({"jsonrpc":"2.0","id":5,"method":"tools/call","params":{"name":"bos_port","arguments":{}}})["result"]["content"][0]["text"])
print("TEST TAMAM")
