import json, pathlib
BASE = "http://127.0.0.1:3925"
def tool(name, desc, method, path, props, required=None, query=None, body=None):
    t = {
        "name": name,
        "description": desc,
        "inputs": {"type": "object", "properties": props, "required": required or []},
        "outputs": {"type": "object", "description": "JSON sonuc"},
        "tags": ["hafiza", "ortak-hafiza", "rag"],
        "tool_call_template": {
            "call_template_type": "http",
            "name": "ortak_hafiza",
            "url": BASE + path,
            "http_method": method,
            "content_type": "application/json",
        },
    }
    if query:
        t["tool_call_template"]["query_params"] = query
    if body:
        t["tool_call_template"]["body"] = body
    return t

S = {"type": "string"}
tools = [
    tool("hafiza_saglik", "Ortak hafiza servisinin saglik durumu", "GET", "/api/saglik", {}),
    tool("hafiza_ara", "Hafizada ara: FTS5 + kavram baglari + anlam aramasi. Sonuc cekirdek blogu da tasir.",
         "GET", "/api/ara",
         {"q": S, "katman": {"type": "string", "enum": ["kisa", "orta", "sonsuz"]},
          "kaynak": S, "dal": S, "limit": {"type": "integer", "default": 20}},
         ["q"], query={"q": "${q}", "katman": "${katman}", "kaynak": "${kaynak}", "dal": "${dal}", "limit": "${limit}"}),
    tool("hafiza_yaz", "Hafizaya kayit yaz. kaynak alani yazan sistemin etiketidir.",
         "POST", "/api/yaz",
         {"icerik": S, "katman": {"type": "string", "enum": ["kisa", "orta", "sonsuz"], "default": "kisa"},
          "kaynak": S, "agac_yolu": S, "etiketler": S,
          "kavramlar": {"type": "array", "items": S}, "onem": {"type": "integer", "default": 1}},
         ["icerik", "kaynak"],
         body={"icerik": "${icerik}", "katman": "${katman}", "kaynak": "${kaynak}",
               "agac_yolu": "${agac_yolu}", "etiketler": "${etiketler}",
               "kavramlar": "${kavramlar}", "onem": "${onem}"}),
    tool("hafiza_cekirdek_oku", "Cekirdek blogu oku (her sorguda otomatik donen kimlik bilgisi)",
         "GET", "/api/cekirdek", {}),
    tool("hafiza_cekirdek_yaz", "Cekirdek blogu yaz (boyut siniri config cekirdek_limit, zorla ile asilir)",
         "POST", "/api/cekirdek",
         {"icerik": S, "kaynak": S, "zorla": {"type": "boolean", "default": False}},
         ["icerik", "kaynak"],
         body={"icerik": "${icerik}", "kaynak": "${kaynak}", "zorla": "${zorla}"}),
    tool("hafiza_gecmis", "Surum gecmisini listele (yazma/guncelleme/silme kayitlari)",
         "GET", "/api/gecmis",
         {"limit": {"type": "integer", "default": 50}, "kayit_id": {"type": "integer"}, "tablo": S},
         [], query={"limit": "${limit}", "kayit_id": "${kayit_id}", "tablo": "${tablo}"}),
    tool("hafiza_geri_al", "Son islemi veya verilen gecmis_id islemini geri al",
         "POST", "/api/geri-al",
         {"gecmis_id": {"type": "integer"}, "kaynak": S},
         ["kaynak"], body={"gecmis_id": "${gecmis_id}", "kaynak": "${kaynak}"}),
    tool("hafiza_guncelle", "Kaydi guncelle (gecmise islenir, geri alinabilir)",
         "POST", "/api/guncelle",
         {"id": {"type": "integer"}, "icerik": S,
          "katman": {"type": "string", "enum": ["kisa", "orta", "sonsuz"]},
          "agac_yolu": S, "etiketler": S, "kaynak": S},
         ["id", "kaynak"],
         body={"id": "${id}", "icerik": "${icerik}", "katman": "${katman}",
               "agac_yolu": "${agac_yolu}", "etiketler": "${etiketler}", "kaynak": "${kaynak}"}),
    tool("hafiza_sil", "Kaydi sil (geri alinabilir)",
         "POST", "/api/sil",
         {"id": {"type": "integer"}, "kaynak": S},
         ["id", "kaynak"], body={"id": "${id}", "kaynak": "${kaynak}"}),
]
manual = {"utcp_version": "1.0.1", "manual_version": "1.0.0", "tools": tools}
pathlib.Path("utcp-manual.json").write_text(
    json.dumps(manual, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("manual yazildi, arac:", len(tools))
