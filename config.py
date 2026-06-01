import os
import sys


def _carregar_env_local():
    if getattr(sys, "frozen", False):
        pasta_base = os.path.dirname(sys.executable)
    else:
        pasta_base = os.path.dirname(os.path.abspath(__file__))

    caminho_env = os.path.join(pasta_base, ".env")
    if not os.path.exists(caminho_env):
        return

    with open(caminho_env, encoding="utf-8") as arquivo:
        for linha in arquivo:
            linha = linha.strip()
            if not linha or linha.startswith("#") or "=" not in linha:
                continue
            chave, valor = linha.split("=", 1)
            os.environ.setdefault(chave.strip(), valor.strip().strip('"').strip("'"))


_carregar_env_local()

# --- CONFIGURAÇÕES DE IDENTIDADE VISUAL ---
COR_LARANJA = "#FF8C00"
COR_BRANCO = "#FFFFFF"
COR_CINZA_FUNDO = "#F5F5F5"
COR_VERDE_SUCESSO = "#1A5C1A"
COR_CINZA_TEXTO = "#333333"

# --- SEGURANÇA E REGRAS DINÂMICAS (ATUALIZÁVEIS) ---
# A senha real da escola é carregada depois do login.
SENHA_ACESSO = ""
MAX_MOEDAS_AULA = 40
META_ESTRELA = 500
BONUS_ESTRELA = 5

# --- CONTROLE MULTI-TENANT ---
ESCOLA_ID = None

# --- CONFIGURAÇÕES DO SISTEMA ---
NOME_SISTEMA = "GamyCoin - Gestão e Loja"
VERSAO = "2.0.0"

# --- ARQUIVOS E CAMINHOS ---
NOME_PLANILHA = "banco_moedas_robotica"
ARQUIVO_CHAVES = "keys.json"
LOGO_PROJETO = "logo_escola.png"

# --- CONFIGURAÇÕES DO SUPABASE ---
SUPABASE_URL = os.getenv("MYCOINS_SUPABASE_URL", "").strip()
SUPABASE_KEY = os.getenv("MYCOINS_SUPABASE_KEY", "").strip()


def supabase_configurado():
    return bool(SUPABASE_URL and SUPABASE_KEY)
