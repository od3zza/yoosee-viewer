import json, os, sys
VERSAO_APP = "v0.1"

def pasta_base():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def caminho_recurso(relativo):
    if hasattr(sys, "_MEIPASS"):
        return os.path.join(sys._MEIPASS, relativo)
    return os.path.join(pasta_base(), relativo)

def arquivo_config():
    return os.path.join(pasta_base(), "yoosee_viewer_config.json")

def carregar_dados():
    path = arquivo_config()
    padrao = {"senha_global": "", "cameras": {}}
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                dados = json.load(f)
                padrao["senha_global"] = dados.get("senha_global", "")
                padrao["cameras"] = dados.get("cameras", {})
        except Exception:
            pass
    return padrao

def salvar_dados(dados):
    try:
        with open(arquivo_config(), "w", encoding="utf-8") as f:
            json.dump(dados, f, indent=2, ensure_ascii=False)
    except Exception:
        pass
