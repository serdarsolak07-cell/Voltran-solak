import json, urllib.request
B = "http://127.0.0.1:3950"
def post(p, b):
    req = urllib.request.Request(B+p, data=json.dumps(b).encode(),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.status, r.read()
print("chat", post("/api/chat", {"message": "merhaba"})[1].decode()[:300])
s, wav = post("/api/ses/tts", {"text": "Merhaba dostum Voltran çalışıyor", "voice": "piper-tr"})
print("tts", s, len(wav), wav[:4])
req = urllib.request.Request(B+"/api/ses/stt", data=wav,
    headers={"Content-Type": "audio/wav"})
with urllib.request.urlopen(req, timeout=180) as r:
    print("stt", r.status, r.read().decode()[:300])
