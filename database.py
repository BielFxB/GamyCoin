from supabase import Client, create_client
import config as cfg

supabase: Client | None = None


def obter_supabase() -> Client:
    global supabase
    if supabase is None:
        if not cfg.supabase_configurado():
            raise RuntimeError(
                "Supabase não configurado. Defina MYCOINS_SUPABASE_URL e MYCOINS_SUPABASE_KEY."
            )
        supabase = create_client(cfg.SUPABASE_URL, cfg.SUPABASE_KEY)
    return supabase


def listar_todas_escolas():
    """Busca o nome de todas as escolas cadastradas no banco para listar no login."""
    try:
        resposta = obter_supabase().table("escolas") \
            .select("nome") \
            .order("nome") \
            .execute()
        return [escola["nome"] for escola in resposta.data]
    except Exception as e:
        print(f"Erro ao listar escolas: {e}")
        return []


def limpar_historico_entradas_nuvem():
    if not cfg.ESCOLA_ID:
        return False
    try:
        obter_supabase().table("historico_movimentacoes") \
            .delete() \
            .eq("escola_id", cfg.ESCOLA_ID) \
            .eq("tipo", "entrada") \
            .execute()
        return True
    except Exception as e:
        print(f"Erro ao apagar histórico de entradas: {e}")
        return False


# =====================================================================
# 1. FLUXO DE AUTENTICAÇÃO E LOGIN DA ESCOLA
# =====================================================================

def fazer_login_escola(nome_escola, senha_digitada):
    """
    Verifica se a escola existe e se a senha está correta.
    Se sim, carrega as configurações dela e salva o ESCOLA_ID na memória.
    """
    try:
        resposta = obter_supabase().table("escolas") \
            .select("*") \
            .eq("nome", nome_escola) \
            .eq("senha_admin", senha_digitada) \
            .execute()

        if resposta.data:
            escola = resposta.data[0]
            cfg.ESCOLA_ID = escola["id"]
            cfg.SENHA_ACESSO = escola["senha_admin"]
            cfg.MAX_MOEDAS_AULA = escola["max_moedas_aula"]
            cfg.META_ESTRELA = escola["meta_estrela"]
            cfg.BONUS_ESTRELA = escola["bonus_estrela"]
            return True
        return False
    except Exception as e:
        print(f"Erro ao autenticar escola: {e}")
        return False


# =====================================================================
# 2. GERENCIAMENTO DE ALUNOS
# =====================================================================

def carregar_alunos_local():
    """Retorna a lista de alunos apenas da escola conectada."""
    if not cfg.ESCOLA_ID:
        return []

    try:
        resposta = obter_supabase().table("alunos") \
            .select("*") \
            .eq("escola_id", cfg.ESCOLA_ID) \
            .order("nome") \
            .execute()

        alunos_formatados = []
        for aluno in resposta.data:
            alunos_formatados.append({
                "id_banco": aluno["id"],
                "Aluno": aluno["nome"],
                "Saldo": aluno["saldo"],
                "MaxSaldo": aluno["max_saldo"]
            })
        return alunos_formatados
    except Exception as e:
        print(f"Erro ao carregar alunos: {e}")
        return []


def atualizar_saldo_aluno_nuvem(id_aluno, novo_saldo, novo_max_saldo):
    """Atualiza as moedas de um aluno usando o ID único dele."""
    try:
        obter_supabase().table("alunos") \
            .update({"saldo": novo_saldo, "max_saldo": novo_max_saldo}) \
            .eq("id", id_aluno) \
            .eq("escola_id", cfg.ESCOLA_ID) \
            .execute()
        return True
    except Exception as e:
        print(f"Erro ao atualizar saldo: {e}")
        return False


def cadastrar_novo_aluno_nuvem(nome_aluno):
    """Cadastra um novo aluno vinculado à escola logada."""
    if not cfg.ESCOLA_ID:
        return False
    try:
        dados = {
            "escola_id": cfg.ESCOLA_ID,
            "nome": nome_aluno,
            "saldo": 0,
            "max_saldo": 0
        }
        obter_supabase().table("alunos").insert(dados).execute()
        return True
    except Exception as e:
        print(f"Erro ao cadastrar aluno: {e}")
        return False


# =====================================================================
# 3. GERENCIAMENTO DA LOJA INSTITUCIONAL
# =====================================================================

def carregar_itens_loja_nuvem():
    """Busca o catálogo de prêmios cadastrado para a escola logada."""
    if not cfg.ESCOLA_ID:
        return {}
    try:
        resposta = obter_supabase().table("itens_loja") \
            .select("*") \
            .eq("escola_id", cfg.ESCOLA_ID) \
            .execute()
        return {item["nome_item"]: item["preco"] for item in resposta.data}
    except Exception as e:
        print(f"Erro ao carregar itens da loja: {e}")
        return {}


def adicionar_item_loja_nuvem(nome_item, preco):
    """Adiciona um novo produto no catálogo da escola."""
    if not cfg.ESCOLA_ID:
        return False
    try:
        dados = {
            "escola_id": cfg.ESCOLA_ID,
            "nome_item": nome_item,
            "preco": preco
        }
        obter_supabase().table("itens_loja").insert(dados).execute()
        return True
    except Exception as e:
        print(f"Erro ao adicionar item na loja: {e}")
        return False


def salvar_item_loja_nuvem(nome_item, preco):
    """Atualiza o preço de um item já existente na loja daquela escola."""
    if not cfg.ESCOLA_ID:
        return False
    try:
        obter_supabase().table("itens_loja") \
            .update({"preco": preco}) \
            .eq("escola_id", cfg.ESCOLA_ID) \
            .eq("nome_item", nome_item) \
            .execute()
        return True
    except Exception as e:
        print(f"Erro ao atualizar item na loja: {e}")
        return False


def remover_item_loja_nuvem(nome_item):
    """Deleta um item da loja da escola permanentemente."""
    if not cfg.ESCOLA_ID:
        return False
    try:
        obter_supabase().table("itens_loja") \
            .delete() \
            .eq("escola_id", cfg.ESCOLA_ID) \
            .eq("nome_item", nome_item) \
            .execute()
        return True
    except Exception as e:
        print(f"Erro ao remover item da loja: {e}")
        return False


# =====================================================================
# 4. PARÂMETROS OPERACIONAIS (CONFIGURAÇÕES)
# =====================================================================

def salvar_configuracao_nuvem(coluna, valor):
    """Muda dinamicamente os parâmetros da escola."""
    if not cfg.ESCOLA_ID:
        return False

    mapa_colunas = {
        "SenhaAcesso": "senha_admin",
        "MaxMoedasAula": "max_moedas_aula",
        "MetaEstrela": "meta_estrela",
        "BonusEstrela": "bonus_estrela"
    }

    coluna_real = mapa_colunas.get(coluna)
    if not coluna_real:
        return False

    try:
        obter_supabase().table("escolas") \
            .update({coluna_real: valor}) \
            .eq("id", cfg.ESCOLA_ID) \
            .execute()
        return True
    except Exception as e:
        print(f"Erro ao salvar configuração: {e}")
        return False


# =====================================================================
# 5. HISTÓRICOS E OPERAÇÕES DE SALDO
# =====================================================================

def registrar_movimentacao(id_aluno, tipo, quantidade, detalhes):
    """Insere uma nova linha na tabela única de históricos."""
    if not cfg.ESCOLA_ID:
        return False

    try:
        dados_log = {
            "escola_id": cfg.ESCOLA_ID,
            "aluno_id": id_aluno,
            "tipo": tipo,
            "quantidade": quantidade,
            "detalhes": detalhes
        }
        obter_supabase().table("historico_movimentacoes").insert(dados_log).execute()
        return True
    except Exception as e:
        print(f"Erro ao registrar histórico: {e}")
        return False


def registrar_compra(id_aluno, saldo_atual, max_saldo, preco, item):
    """Desconta uma compra e registra histórico; reverte o saldo se o log falhar."""
    novo_saldo = int(saldo_atual) - int(preco)
    if novo_saldo < 0:
        return False, "Saldo insuficiente."

    if not atualizar_saldo_aluno_nuvem(id_aluno, novo_saldo, int(max_saldo)):
        return False, "Não foi possível atualizar o saldo no banco."

    if registrar_movimentacao(id_aluno, "compra", int(preco), f"Comprou Item: {item}"):
        return True, novo_saldo

    atualizar_saldo_aluno_nuvem(id_aluno, int(saldo_atual), int(max_saldo))
    return False, "A compra foi revertida porque o histórico não pôde ser registrado."


def registrar_entrada_moedas(id_aluno, saldo_atual, max_saldo_atual, quantidade, detalhes):
    """Adiciona moedas e registra histórico; reverte o saldo se o log falhar."""
    novo_saldo = int(saldo_atual) + int(quantidade)
    novo_max_saldo = max(int(max_saldo_atual), novo_saldo)

    if not atualizar_saldo_aluno_nuvem(id_aluno, novo_saldo, novo_max_saldo):
        return False, "Não foi possível atualizar o saldo no banco."

    if registrar_movimentacao(id_aluno, "entrada", int(quantidade), detalhes):
        return True, {"Saldo": novo_saldo, "MaxSaldo": novo_max_saldo}

    atualizar_saldo_aluno_nuvem(id_aluno, int(saldo_atual), int(max_saldo_atual))
    return False, "O lançamento foi revertido porque o histórico não pôde ser registrado."


def registrar_transferencia(aluno_origem, aluno_destino, quantidade):
    """Transfere moedas e registra os dois históricos; reverte saldos se algum passo falhar."""
    qtd = int(quantidade)
    if qtd <= 0:
        return False, "Informe uma quantidade maior que zero."

    saldo_origem_anterior = int(aluno_origem["Saldo"])
    saldo_destino_anterior = int(aluno_destino["Saldo"])
    max_origem = int(aluno_origem.get("MaxSaldo", saldo_origem_anterior))
    max_destino_anterior = int(aluno_destino.get("MaxSaldo", saldo_destino_anterior))

    if qtd > saldo_origem_anterior:
        return False, "Saldo insuficiente."

    novo_saldo_origem = saldo_origem_anterior - qtd
    novo_saldo_destino = saldo_destino_anterior + qtd
    novo_max_destino = max(max_destino_anterior, novo_saldo_destino)

    origem_atualizada = atualizar_saldo_aluno_nuvem(
        aluno_origem["id_banco"], novo_saldo_origem, max_origem
    )
    destino_atualizado = origem_atualizada and atualizar_saldo_aluno_nuvem(
        aluno_destino["id_banco"], novo_saldo_destino, novo_max_destino
    )

    logs_ok = False
    if destino_atualizado:
        logs_ok = (
            registrar_movimentacao(
                aluno_origem["id_banco"], "transferencia", qtd,
                f"Enviado para {aluno_destino['Aluno']}"
            )
            and registrar_movimentacao(
                aluno_destino["id_banco"], "transferencia", qtd,
                f"Recebido de {aluno_origem['Aluno']}"
            )
        )

    if destino_atualizado and logs_ok:
        return True, {
            "origem": {"Saldo": novo_saldo_origem, "MaxSaldo": max_origem},
            "destino": {"Saldo": novo_saldo_destino, "MaxSaldo": novo_max_destino}
        }

    atualizar_saldo_aluno_nuvem(aluno_origem["id_banco"], saldo_origem_anterior, max_origem)
    atualizar_saldo_aluno_nuvem(
        aluno_destino["id_banco"], saldo_destino_anterior, max_destino_anterior
    )
    return False, "A transferência foi revertida porque não foi concluída com segurança."


def baixar_historico_nuvem(tipo_filtro):
    """Puxa os históricos filtrados por tipo para exportar o CSV."""
    if not cfg.ESCOLA_ID:
        return []

    try:
        query = obter_supabase().table("historico_movimentacoes") \
            .select("alunos(nome), tipo, quantidade, detalhes, criado_em") \
            .eq("escola_id", cfg.ESCOLA_ID)

        if tipo_filtro != "geral":
            query = query.eq("tipo", tipo_filtro)

        resposta = query.order("criado_em", desc=True).execute()

        linhas_csv = [["Aluno", "Operação", "Quantidade", "Detalhes", "Data/Hora"]]
        for log in resposta.data:
            nome_aluno = log["alunos"]["nome"] if log.get("alunos") else "Removido"
            linhas_csv.append([
                nome_aluno,
                log["tipo"].upper(),
                log["quantidade"],
                log["detalhes"],
                log["criado_em"]
            ])
        return linhas_csv
    except Exception as e:
        print(f"Erro ao baixar histórico: {e}")
        return []
