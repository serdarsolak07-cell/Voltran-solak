import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent)); sys.path.insert(0,str(Path(__file__).parent.parent/"model-mcp")); sys.path.insert(0,str(Path(__file__).parent.parent/"beyin-mcp"))
import panel, model_mcp
assert panel.validate_ayarlar({"gorev":"oyuncu"})["gorev"]=="oyuncu"
html=Path(__file__).with_name("panel.py").read_text()
assert html.count('value="oyuncu"')==2 and "Oyuncu" in html
assert model_mcp.TASK_ROUTES["oyuncu"][0]=="gemini"
b=Path(__file__).parent.parent.joinpath("beyin-mcp/beyin_mcp.py").read_text()
assert "OYUNCU MODU" in b and 'body.get("gorev") == "oyuncu"' in b
print("OK oyuncu modu: panel secenegi + ayar + model rotasi + beyin talimati")
