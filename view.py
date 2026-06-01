import customtkinter as ctk
from tkinter import messagebox, simpledialog
from PIL import Image
import os
import sys
import config as cfg
import database as db
from datetime import datetime
from zoneinfo import ZoneInfo


# Função auxiliar para empacotamento de assets (ícones e logos)
def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

class JanelaLogin(ctk.CTkToplevel):
    def __init__(self, parent, callback_sucesso):
        super().__init__(parent)
        self.callback_sucesso = callback_sucesso

        self.title("Acesso Restrito - MyCoins")
        self.geometry("360x320")
        self.resizable(False, False)
        self.configure(fg_color=cfg.COR_BRANCO)

        # Garante foco e comportamento de janela modal (fica na frente)
        self.attributes("-topmost", True)
        self.protocol("WM_DELETE_WINDOW", self.master.quit)

        def definir_icone():
            try:
                self.wm_iconbitmap(resource_path("icon.ico"))
            except:
                pass

        self.after(200, definir_icone)

        ctk.CTkLabel(self, text="MyCoins Management",
                     font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold"),
                     text_color=cfg.COR_LARANJA).pack(pady=(25, 5))

        ctk.CTkLabel(self, text="Painel de Acesso Institucional",
                     font=ctk.CTkFont(size=12), text_color="gray").pack(pady=(0, 20))

        # --- NOVA SELEÇÃO DE ESCOLAS ---
        # Busca a lista de escolas cadastradas direto do banco de dados
        if cfg.supabase_configurado():
            lista_escolas_banco = db.listar_todas_escolas()
            if not lista_escolas_banco:
                lista_escolas_banco = ["Nenhuma escola cadastrada"]
        else:
            lista_escolas_banco = ["Configure o Supabase"]

        self.escola_var = ctk.StringVar(value="Selecione a sua Escola")
        self.combo_escola = ctk.CTkComboBox(self, variable=self.escola_var, values=lista_escolas_banco,
                                            state="readonly", width=260, height=35,
                                            border_color=cfg.COR_LARANJA, button_color=cfg.COR_LARANJA,
                                            button_hover_color="#E67E00")
        self.combo_escola.pack(pady=8)

        # Campo: Senha do Administrador
        self.entry_senha = ctk.CTkEntry(self, placeholder_text="Senha do Administrador", show="*", width=260,
                                        height=35)
        self.entry_senha.pack(pady=8)
        self.entry_senha.focus_set()

        self.entry_senha.bind("<Return>", lambda event: self.executar_login())

        self.btn_entrar = ctk.CTkButton(self, text="Entrar no Painel", fg_color=cfg.COR_LARANJA,
                                        hover_color="#E67E00", font=ctk.CTkFont(size=13, weight="bold"),
                                        height=40, width=260, command=self.executar_login)
        self.btn_entrar.pack(pady=25)

    def executar_login(self):
        escola = self.escola_var.get().strip()  # Pega o valor selecionado no ComboBox
        senha = self.entry_senha.get().strip()

        if escola == "Configure o Supabase":
            messagebox.showerror(
                "Configuração ausente",
                "Defina MYCOINS_SUPABASE_URL e MYCOINS_SUPABASE_KEY antes de entrar.",
                parent=self
            )
            return

        if escola == "Selecione a sua Escola" or escola == "Nenhuma escola cadastrada" or not senha:
            messagebox.showerror("Erro", "Selecione uma escola válida e digite a senha.", parent=self)
            return

        self.btn_entrar.configure(state="disabled", text="Autenticando...")
        self.update()

        # Valida as credenciais da escola diretamente no Supabase
        if db.fazer_login_escola(escola, senha):
            self.destroy()
            self.callback_sucesso()
        else:
            messagebox.showerror("Erro", "Senha incorreta para a escola selecionada!", parent=self)
            self.btn_entrar.configure(state="normal", text="Entrar no Painel")


class JanelaHistorico(ctk.CTkToplevel):
    def __init__(self, parent):
        super().__init__(parent)

        self.title("Histórico Geral de Entradas")
        self.geometry("600x530")
        self.resizable(False, False)
        self.configure(fg_color=cfg.COR_BRANCO)

        self.attributes("-topmost", True)
        self.focus_force()

        def definir_icone():
            try:
                self.wm_iconbitmap(resource_path("icon.ico"))
            except:
                pass

        self.after(200, definir_icone)

        # --- CONTAINER DO TOPO (TÍTULOS + BOTÃO DE APAGAR) ---
        frame_topo = ctk.CTkFrame(self, fg_color="transparent")
        frame_topo.pack(fill="x", padx=20, pady=(20, 10))

        frame_titulos = ctk.CTkFrame(frame_topo, fg_color="transparent")
        frame_titulos.pack(side="left", fill="both", expand=True)

        ctk.CTkLabel(frame_titulos, text="Histórico de Entradas",
                     font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold"),
                     text_color=cfg.COR_LARANJA, anchor="w").pack(fill="x")

        ctk.CTkLabel(frame_titulos, text="Abaixo estão listadas todas as moedas geradas por esta unidade",
                     font=ctk.CTkFont(size=12), text_color="gray", anchor="w").pack(fill="x")

        # Botão de apagar posicionado no canto superior direito
        self.btn_apagar = ctk.CTkButton(frame_topo, text="Limpar Histórico", fg_color="#D9534F",
                                        hover_color="#C9302C", width=140, height=35,
                                        font=ctk.CTkFont(size=12, weight="bold"),
                                        command=self.confirmar_limpeza_historico)
        self.btn_apagar.pack(side="right", padx=(10, 0), anchor="center")

        # Container com rolagem para a tabela
        self.tabela_container = ctk.CTkScrollableFrame(self, fg_color="#F8F9FA", border_width=1, border_color="#E0E0E0")
        self.tabela_container.pack(padx=20, pady=(0, 20), fill="both", expand=True)

        # Carrega os dados da tabela pela primeira vez
        self.renderizar_logs()

    def renderizar_logs(self):
        # Limpa tudo o que houver dentro do container antes de desenhar (útil para recarregar a tela)
        for child in self.tabela_container.winfo_children():
            child.destroy()

        dados = db.baixar_historico_nuvem("entrada")

        if not dados or len(dados) <= 1:
            ctk.CTkLabel(self.tabela_container, text="Nenhum registro de entrada encontrado.",
                         font=ctk.CTkFont(size=14, slant="italic"), text_color="gray").pack(pady=40)
            self.btn_apagar.configure(state="disabled")  # Desativa o botão se a tabela já estiver vazia
            return

        self.btn_apagar.configure(state="normal")

        # Cabeçalho Visual da Tabela Interna
        header_frame = ctk.CTkFrame(self.tabela_container, fg_color="#1A1A1B", height=35, corner_radius=5)
        header_frame.pack(fill="x", padx=5, pady=5)
        header_frame.pack_propagate(False)

        ctk.CTkLabel(header_frame, text="Aluno", text_color="white", font=ctk.CTkFont(weight="bold"), width=150,
                     anchor="w").pack(side="left", padx=15)
        ctk.CTkLabel(header_frame, text="Qtd", text_color="white", font=ctk.CTkFont(weight="bold"), width=50,
                     anchor="center").pack(side="left", padx=10)
        ctk.CTkLabel(header_frame, text="Data", text_color="white", font=ctk.CTkFont(weight="bold"), width=80,
                     anchor="e").pack(side="right", padx=120)

        # Linhas de dados
        for i, linha in enumerate(dados[1:]):
            cor_linha = "#FFFFFF" if i % 2 == 0 else "#F1F1F1"

            row_frame = ctk.CTkFrame(self.tabela_container, fg_color=cor_linha, height=40, corner_radius=5)
            row_frame.pack(fill="x", padx=5, pady=2)
            row_frame.pack_propagate(False)

            data_banco = linha[4]
            try:
                from datetime import datetime
                from zoneinfo import ZoneInfo
                dt_utc = datetime.fromisoformat(data_banco)
                dt_brasil = dt_utc.astimezone(ZoneInfo("America/Sao_Paulo"))
                data_formatada = dt_brasil.strftime("%d/%m %H:%M")
            except:
                from datetime import datetime, timedelta
                try:
                    data_limpa = data_banco.split("+")[0].replace("Z", "")
                    dt_brasil = datetime.fromisoformat(data_limpa) - timedelta(hours=3)
                    data_formatada = dt_brasil.strftime("%d/%m %H:%M")
                except:
                    data_formatada = data_banco

            ctk.CTkLabel(row_frame, text=linha[0], text_color="black", font=ctk.CTkFont(weight="bold"), width=150,
                         anchor="w").pack(side="left", padx=15)
            ctk.CTkLabel(row_frame, text=f"+{int(linha[2])}", text_color="green", font=ctk.CTkFont(weight="bold"),
                         width=60, anchor="center").pack(side="left", padx=10)
            ctk.CTkLabel(row_frame, text=data_formatada, text_color="gray", width=120, anchor="e").pack(side="right",
                                                                                                        padx=95)

    def confirmar_limpeza_historico(self):
        """Dispara o alerta de confirmação e executa a limpeza no Supabase."""
        resposta = messagebox.askyesno(
            "Confirmar Exclusão",
            "⚠️ ATENÇÃO!\n\nVocê tem certeza que deseja APAGAR TODO o histórico de entradas de moedas desta escola?\n\nEsta ação é permanente e não poderá ser desfeita!",
            parent=self
        )

        if resposta:
            self.btn_apagar.configure(state="disabled", text="Apagando...")
            self.update()

            if db.limpar_historico_entradas_nuvem():
                messagebox.showinfo("Sucesso", "O histórico de entradas foi limpo com sucesso!", parent=self)
                # Recarrega a tabela visual para mostrar que ficou vazia
                self.renderizar_logs()
            else:
                messagebox.showerror("Erro", "Não foi possível limpar o histórico. Verifique a conexão.", parent=self)
                self.btn_apagar.configure(state="normal", text="🗑️ Limpar Histórico")

class AppPontosRobo(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.withdraw()  # Oculta o ranking principal até que a escola faça o login

        self.lista_alunos = []
        self.itens_loja = {}
        self.widgets_ranking = []

        # Dispara o fluxo chamando a janela de login institucional
        self.janela_login = JanelaLogin(self, callback_sucesso=self.inicializar_sistema_pos_login)

    def inicializar_sistema_pos_login(self):
        """Executado exclusivamente após validação com sucesso do Supabase"""
        self.deiconify()  # Exibe a janela do painel principal
        self.montar_janela_principal()

    def montar_janela_principal(self):
        self.title(cfg.NOME_SISTEMA)
        self.geometry("1000x700")
        try:
            self.iconbitmap(resource_path("icon.ico"))
        except:
            pass
        self.configure(fg_color=cfg.COR_BRANCO)

        # Busca dados na nuvem amarrados pelo ESCOLA_ID configurado no login
        self.lista_alunos = db.carregar_alunos_local()
        self.itens_loja = db.carregar_itens_loja_nuvem()

        # Garante o campo MaxSaldo para qualquer registro antigo
        for aluno in self.lista_alunos:
            if 'MaxSaldo' not in aluno or aluno['MaxSaldo'] == "":
                aluno['MaxSaldo'] = aluno.get('Saldo', 0)

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # --- SIDEBAR BARRA LATERAL ---
        self.sidebar_frame = ctk.CTkFrame(self, width=240, corner_radius=0, fg_color="#1A1A1B")
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew")
        self.sidebar_frame.grid_rowconfigure(8, weight=1)

        try:
            caminho_logo = resource_path(cfg.LOGO_PROJETO)
            img_logo = ctk.CTkImage(light_image=Image.open(caminho_logo), size=(130, 130))
            ctk.CTkLabel(self.sidebar_frame, image=img_logo, text="").grid(row=0, column=0, padx=6, pady=20)
        except:
            ctk.CTkLabel(self.sidebar_frame, text="MyRobot", font=ctk.CTkFont(size=26, weight="bold"),
                         text_color=cfg.COR_LARANJA).grid(row=0, column=0, padx=20, pady=40)

        btn_estilo = {
            "fg_color": "transparent", "text_color": "#D1D1D1", "hover_color": "#2D2D2E",
            "anchor": "w", "height": 45, "font": ctk.CTkFont(family="Segoe UI", size=14, weight="bold")
        }

        ctk.CTkButton(self.sidebar_frame, text=" 👤  Novo Aluno", command=self.dialog_cadastrar_aluno,
                      **btn_estilo).grid(row=1, column=0, padx=15, pady=5, sticky="ew")
        ctk.CTkButton(self.sidebar_frame, text=" 🛒  Loja", command=self.abrir_loja, **btn_estilo).grid(row=2,
                                                                                                               column=0,
                                                                                                               padx=15,
                                                                                                               pady=5,
                                                                                                               sticky="ew")
        ctk.CTkButton(self.sidebar_frame, text=" 💸  Transferência", command=self.transferir_moedas, **btn_estilo).grid(
            row=3, column=0, padx=15, pady=5, sticky="ew")

        ctk.CTkButton(self.sidebar_frame, text=" 📜  Histórico Entradas", command=self.abrir_janela_historico,
                      **btn_estilo).grid(
            row=4, column=0, padx=15, pady=5, sticky="ew")

        ctk.CTkLabel(self.sidebar_frame, text="────────────────", text_color="#333", font=("Arial", 8)).grid(row=5,
                                                                                                             column=0,
                                                                                                             pady=10)

        self.aluno_var = ctk.StringVar(value="Selecione o Aluno")
        self.combo_alunos = ctk.CTkComboBox(self.sidebar_frame, variable=self.aluno_var, values=self.get_lista_nomes(),
                                            state="readonly", fg_color="#2D2D2E", border_color=cfg.COR_LARANJA,
                                            button_color=cfg.COR_LARANJA, button_hover_color="#E67E00")
        self.combo_alunos.grid(row=6, column=0, padx=20, pady=10, sticky="ew")

        ctk.CTkButton(self.sidebar_frame, text="LANÇAR MOEDAS", fg_color=cfg.COR_LARANJA, hover_color="#E67E00",
                      text_color="white", font=ctk.CTkFont(size=14, weight="bold"), height=50, corner_radius=8,
                      command=self.lancar_pontos_selecionado).grid(row=7, column=0, padx=20, pady=15, sticky="ew")

        ctk.CTkButton(self.sidebar_frame, text=" ⚙️  Configurações", command=self.abrir_configuracoes,
                      **btn_estilo).grid(row=9, column=0, padx=15, pady=20, sticky="ew")

        # --- CONTEÚDO PRINCIPAL ---
        self.main_content = ctk.CTkFrame(self, corner_radius=20, fg_color="#F8F9FA", border_width=1,
                                         border_color="#E0E0E0")
        self.main_content.grid(row=0, column=1, padx=25, pady=25, sticky="nsew")

        ctk.CTkLabel(self.main_content, text="RANKING", text_color="#1A1A1B",
                     font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold")).pack(pady=(25, 0))
        ctk.CTkLabel(self.main_content, text="MYCOINS", text_color=cfg.COR_LARANJA,
                     font=ctk.CTkFont(family="Impact", size=48)).pack(pady=(0, 5))

        self.entry_busca = ctk.CTkEntry(
            self.main_content,
            placeholder_text="🔍 Buscar aluno no ranking...",
            width=400,
            height=35,
            border_width=1,
            fg_color="#FFFFFF",
            border_color="#D1D1D1",
            text_color="#1A1A1B",
            placeholder_text_color="#A0A0A0"
        )
        self.entry_busca.pack(pady=(0, 20))
        self.entry_busca.bind("<KeyRelease>", self.filtrar_ranking)

        self.ranking_container = ctk.CTkScrollableFrame(self.main_content, fg_color="transparent")
        self.ranking_container.pack(padx=40, pady=10, fill="both", expand=True)

        self.atualizar_ranking(buscar_nuvem=False)

    def get_lista_nomes(self):
        nomes = sorted([aluno['Aluno'] for aluno in self.lista_alunos])
        return nomes if nomes else ["Nenhum aluno"]

    def atualizar_cores_cards(self):
        for card in self.widgets_ranking:
            card.configure(border_width=0)

    def atualizar_ranking(self, buscar_nuvem=True):
        if buscar_nuvem:
            self.lista_alunos = db.carregar_alunos_local()
            self.combo_alunos.configure(values=self.get_lista_nomes())

        alunos_ordenados = sorted(self.lista_alunos, key=lambda x: x.get('Saldo', 0), reverse=True)

        for child in self.ranking_container.winfo_children():
            child.destroy()

        self.widgets_ranking = []

        for i, aluno_data in enumerate(alunos_ordenados):
            nome_estudante = aluno_data['Aluno']
            cor_padrao = cfg.COR_BRANCO
            if i == 0:
                cor_padrao = "#FFD700"
            elif i == 1:
                cor_padrao = "#C0C0C0"
            elif i == 2:
                cor_padrao = "#CD7F32"

            card = ctk.CTkFrame(self.ranking_container, fg_color=cor_padrao, height=60, corner_radius=15)
            card.pack(fill="x", padx=10, pady=5)
            card.pack_propagate(False)
            card.nome_aluno = nome_estudante.lower()

            def on_enter(event, c=card):
                c.configure(fg_color="#FFE4CC", border_width=2, border_color=cfg.COR_LARANJA)

            def on_leave(event, c=card, cp=cor_padrao, n=nome_estudante):
                if self.aluno_var.get() != n:
                    c.configure(fg_color=cp, border_width=0)
                else:
                    c.configure(fg_color=cp, border_width=2, border_color=cfg.COR_LARANJA)

            def selecionar(event, n=nome_estudante, c=card):
                self.aluno_var.set(n)
                self.atualizar_cores_cards()
                c.configure(border_width=2, border_color=cfg.COR_LARANJA)
                self.main_content.focus_set()

            max_pontos = int(aluno_data.get('MaxSaldo', aluno_data['Saldo']))
            qtd_estrelas = max_pontos // cfg.META_ESTRELA
            estrelas_sufixo = f" {'⭐' * qtd_estrelas}" if qtd_estrelas > 0 else ""

            lbl_nome = ctk.CTkLabel(card, text=f"{i + 1}º  {nome_estudante}{estrelas_sufixo}",
                                    font=ctk.CTkFont(size=18, weight="bold"),
                                    text_color="black")
            lbl_nome.pack(side="left", padx=20)

            lbl_saldo = ctk.CTkLabel(card, text=f"{int(aluno_data['Saldo'])}", font=ctk.CTkFont(size=20, weight="bold"),
                                     text_color="black")
            lbl_saldo.pack(side="right", padx=20)

            for w in [card, lbl_nome, lbl_saldo]:
                w.bind("<Enter>", on_enter)
                w.bind("<Leave>", on_leave)
                w.bind("<Button-1>", selecionar)

            self.widgets_ranking.append(card)

    def filtrar_ranking(self, event=None):
        termo = self.entry_busca.get().lower().strip()
        for card in self.widgets_ranking:
            card.pack_forget()
        for card in self.widgets_ranking:
            if termo in card.nome_aluno:
                card.pack(fill="x", padx=10, pady=5)

    def transferir_moedas(self):
        nome_origem = self.aluno_var.get()
        aluno_origem = next((item for item in self.lista_alunos if item["Aluno"] == nome_origem), None)
        if not aluno_origem:
            messagebox.showwarning("Atenção", "Selecione o remetente.")
            return

        nomes_destino = [a['Aluno'] for a in self.lista_alunos if a['Aluno'] != nome_origem]
        jan_t = ctk.CTkToplevel(self)
        jan_t.title("Transferir")
        jan_t.geometry("300x280")
        jan_t.attributes("-topmost", True)

        ctk.CTkLabel(jan_t, text=f"De: {nome_origem}", font=ctk.CTkFont(weight="bold")).pack(pady=10)
        dest_var = ctk.StringVar(value=nomes_destino[0] if nomes_destino else "")
        ctk.CTkComboBox(jan_t, variable=dest_var, values=nomes_destino, state="readonly").pack(pady=5)
        ent = ctk.CTkEntry(jan_t, placeholder_text="Quantidade")
        ent.pack(pady=5)

        def confirmar():
            try:
                qtd = int(ent.get())
                aluno_dest = next((i for i in self.lista_alunos if i["Aluno"] == dest_var.get()), None)
                if not aluno_dest:
                    messagebox.showerror("Erro", "Selecione um destinatário válido.")
                    return
                sucesso, resultado = db.registrar_transferencia(aluno_origem, aluno_dest, qtd)
                if not sucesso:
                    messagebox.showerror("Erro", resultado)
                    return

                aluno_origem.update(resultado["origem"])
                aluno_dest.update(resultado["destino"])
                self.atualizar_ranking(buscar_nuvem=True)
                jan_t.destroy()
            except Exception as e:
                messagebox.showerror("Erro", f"Valor inválido ou erro no processo: {e}")

        ctk.CTkButton(jan_t, text="Enviar", fg_color=cfg.COR_LARANJA, command=confirmar).pack(pady=20)

    def abrir_loja(self):
        nome = self.aluno_var.get()
        if nome == "Selecione o Aluno":
            messagebox.showwarning("Erro", "Selecione um aluno primeiro.")
            return

        jan_l = ctk.CTkToplevel(self)
        jan_l.title("Loja")
        jan_l.geometry("400x500")
        jan_l.attributes("-topmost", True)

        for item, preco in self.itens_loja.items():
            f = ctk.CTkFrame(jan_l, fg_color="transparent")
            f.pack(fill="x", padx=15, pady=8)
            ctk.CTkLabel(f, text=f"{item}", font=ctk.CTkFont(size=14, weight="bold")).pack(side="left", padx=10)
            ctk.CTkButton(f, text=f"Comprar ({preco})", width=100, fg_color=cfg.COR_LARANJA, hover_color="#E67E00",
                          command=lambda i=item, p=preco: self.comprar(nome, i, p, jan_l)).pack(side="right", padx=10)

    def comprar(self, nome, item, preco, janela):
        aluno = next((a for a in self.lista_alunos if a["Aluno"] == nome), None)
        if not aluno:
            messagebox.showerror("Erro", "Aluno não encontrado.")
            return

        sucesso, resultado = db.registrar_compra(
            aluno["id_banco"],
            aluno["Saldo"],
            aluno.get("MaxSaldo", 0),
            preco,
            item
        )
        if not sucesso:
            messagebox.showerror("Erro", resultado)
            return

        aluno["Saldo"] = resultado
        self.atualizar_ranking(buscar_nuvem=True)
        janela.destroy()
        messagebox.showinfo("Sucesso", "Compra efetuada!")

    def lancar_pontos_selecionado(self):
        nome = self.aluno_var.get()
        if nome == "Selecione o Aluno":
            messagebox.showwarning("Atenção", "Selecione um aluno primeiro.")
            return

        aluno = next((a for a in self.lista_alunos if a["Aluno"] == nome), None)
        if not aluno:
            return

        jan_lancar = ctk.CTkToplevel(self)
        jan_lancar.title("Lançar Moedas")
        jan_lancar.geometry("320x250")
        jan_lancar.attributes("-topmost", True)
        jan_lancar.configure(fg_color=cfg.COR_BRANCO)
        jan_lancar.resizable(False, False)

        self.moedas_aula = cfg.MAX_MOEDAS_AULA

        max_pontos = int(aluno.get('MaxSaldo', 0))
        qtd_estrelas = max_pontos // cfg.META_ESTRELA
        bonus_estrelas = qtd_estrelas * cfg.BONUS_ESTRELA

        ctk.CTkLabel(jan_lancar, text=f"Lançamento para {nome}", font=ctk.CTkFont(size=16, weight="bold"),
                     text_color="#1A1A1B").pack(pady=(15, 10))

        frame_contador = ctk.CTkFrame(jan_lancar, fg_color="transparent")
        frame_contador.pack(pady=5)

        lbl_info_bonus = ctk.CTkLabel(jan_lancar, text="", font=ctk.CTkFont(size=14, slant="italic"), text_color="gray")
        lbl_info_bonus.pack(pady=5)

        def atualizar_interface_valores():
            lbl_valor.configure(text=str(self.moedas_aula))
            if bonus_estrelas > 0:
                total = self.moedas_aula + bonus_estrelas
                lbl_info_bonus.configure(text=f"Bônus de Estrelas: +{bonus_estrelas} (Total: {total}) ")
            else:
                lbl_info_bonus.configure(text="Nenhum bônus aplicado ")

        def alterar_valor(mudanca):
            novo_valor = self.moedas_aula + mudanca
            if 0 <= novo_valor <= cfg.MAX_MOEDAS_AULA:
                self.moedas_aula = novo_valor
                atualizar_interface_valores()

        btn_menos = ctk.CTkButton(frame_contador, text="-", width=40, height=40,
                                  font=ctk.CTkFont(size=18, weight="bold"),
                                  fg_color="#2D2D2E", hover_color="#404041", command=lambda: alterar_valor(-5))
        btn_menos.pack(side="left", padx=10)

        lbl_valor = ctk.CTkLabel(frame_contador, text=str(cfg.MAX_MOEDAS_AULA),
                                 font=ctk.CTkFont(family="Segoe UI", size=28, weight="bold"),
                                 text_color=cfg.COR_LARANJA, width=60)
        lbl_valor.pack(side="left", padx=10)

        btn_mais = ctk.CTkButton(frame_contador, text="+", width=40, height=40,
                                 font=ctk.CTkFont(size=18, weight="bold"),
                                 fg_color="#2D2D2E", hover_color="#404041", command=lambda: alterar_valor(5))
        btn_mais.pack(side="left", padx=10)

        atualizar_interface_valores()

        def salvar_lancamento():
            qtd_total = self.moedas_aula + bonus_estrelas
            sucesso, resultado = db.registrar_entrada_moedas(
                aluno["id_banco"],
                aluno["Saldo"],
                aluno.get("MaxSaldo", 0),
                qtd_total,
                "Pontuação de presença e atividade"
            )
            if not sucesso:
                messagebox.showerror("Erro", resultado)
                return

            aluno.update(resultado)
            self.atualizar_ranking(buscar_nuvem=True)
            jan_lancar.destroy()

        btn_confirmar = ctk.CTkButton(jan_lancar, text="Confirmar", fg_color=cfg.COR_LARANJA, hover_color="#E67E00",
                                      font=ctk.CTkFont(size=16, weight="bold"), height=45, command=salvar_lancamento)
        btn_confirmar.pack(pady=(25, 20))

    def dialog_cadastrar_aluno(self):
        nome = simpledialog.askstring("Novo", "Nome do Aluno:")
        if nome:
            nome = nome.strip().title()
            # Chama a função de criação que vincula o aluno com o ESCOLA_ID ativo
            if db.cadastrar_novo_aluno_nuvem(nome):
                messagebox.showinfo("Sucesso", f"Aluno '{nome}' cadastrado com sucesso!")
                self.atualizar_ranking(buscar_nuvem=True)
            else:
                messagebox.showerror("Erro", "Falha ao cadastrar o aluno no Supabase.")

    def abrir_configuracoes(self):
        jan_cfg = ctk.CTkToplevel(self)
        jan_cfg.title("Configurações do Painel")
        jan_cfg.geometry("500x550")
        jan_cfg.attributes("-topmost", True)
        jan_cfg.resizable(False, False)

        tabview = ctk.CTkTabview(jan_cfg, width=460, height=500, segmented_button_selected_color=cfg.COR_LARANJA)
        tabview.pack(padx=20, pady=10)

        tab_regras = tabview.add("Regras")
        tab_loja = tabview.add("Loja")
        tab_manutencao = tabview.add("Manutenção")
        tab_info = tabview.add("Informações")

        # --- ABA 1: REGRAS DO SISTEMA ---
        ctk.CTkLabel(tab_regras, text="Parâmetros Operacionais", font=ctk.CTkFont(size=14, weight="bold")).pack(pady=10)

        frame_max = ctk.CTkFrame(tab_regras, fg_color="transparent")
        frame_max.pack(fill="x", padx=10, pady=5)
        ctk.CTkLabel(frame_max, text="Máximo Moedas/Aula:", width=150, anchor="w").pack(side="left")
        ent_max = ctk.CTkEntry(frame_max, width=200)
        ent_max.insert(0, str(cfg.MAX_MOEDAS_AULA))
        ent_max.pack(side="right")

        frame_meta = ctk.CTkFrame(tab_regras, fg_color="transparent")
        frame_meta.pack(fill="x", padx=10, pady=5)
        ctk.CTkLabel(frame_meta, text="Meta para Estrela:", width=150, anchor="w").pack(side="left")
        ent_meta = ctk.CTkEntry(frame_meta, width=200)
        ent_meta.insert(0, str(cfg.META_ESTRELA))
        ent_meta.pack(side="right")

        frame_bonus = ctk.CTkFrame(tab_regras, fg_color="transparent")
        frame_bonus.pack(fill="x", padx=10, pady=5)
        ctk.CTkLabel(frame_bonus, text="Bônus por Estrela:", width=150, anchor="w").pack(side="left")
        ent_bonus = ctk.CTkEntry(frame_bonus, width=200)
        ent_bonus.insert(0, str(cfg.BONUS_ESTRELA))
        ent_bonus.pack(side="right")

        frame_senha_linha = ctk.CTkFrame(tab_regras, fg_color="transparent")
        frame_senha_linha.pack(fill="x", padx=10, pady=5)
        ctk.CTkLabel(frame_senha_linha, text="Segurança do App:", width=150, anchor="w").pack(side="left")

        btn_mudar_senha = ctk.CTkButton(frame_senha_linha, text="Alterar Senha", width=200, height=28,
                                        fg_color="transparent", text_color="gray50", hover_color="#F0F0F0",
                                        font=ctk.CTkFont(size=12, underline=True),
                                        command=lambda: self.janela_mudar_senha_fluxo(jan_cfg))
        btn_mudar_senha.pack(side="right")

        def salvar_regras():
            try:
                cfg.MAX_MOEDAS_AULA = int(ent_max.get())
                cfg.META_ESTRELA = int(ent_meta.get())
                cfg.BONUS_ESTRELA = int(ent_bonus.get())

                db.salvar_configuracao_nuvem("MaxMoedasAula", cfg.MAX_MOEDAS_AULA)
                db.salvar_configuracao_nuvem("MetaEstrela", cfg.META_ESTRELA)
                db.salvar_configuracao_nuvem("BonusEstrela", cfg.BONUS_ESTRELA)

                messagebox.showinfo("Sucesso", "Parâmetros atualizados na nuvem!")
            except Exception as e:
                messagebox.showerror("Erro", f"Valores numéricos inválidos: {e}")

        ctk.CTkButton(tab_regras, text="Salvar Parâmetros", fg_color=cfg.COR_LARANJA, command=salvar_regras).pack(
            pady=30)

        # --- ABA 2: GERENCIAMENTO DE ITENS DA LOJA ---
        ctk.CTkLabel(tab_loja, text="Adicionar / Editar Preços", font=ctk.CTkFont(size=14, weight="bold")).pack(pady=10)

        frame_item = ctk.CTkFrame(tab_loja, fg_color="transparent")
        frame_item.pack(fill="x", padx=10, pady=5)
        ctk.CTkLabel(frame_item, text="Nome do Item:", width=120, anchor="w").pack(side="left")
        ent_item_nome = ctk.CTkEntry(frame_item, width=220)
        ent_item_nome.pack(side="right")

        frame_preco = ctk.CTkFrame(tab_loja, fg_color="transparent")
        frame_preco.pack(fill="x", padx=10, pady=5)
        ctk.CTkLabel(frame_preco, text="Preço (MyCoins):", width=120, anchor="w").pack(side="left")
        ent_item_preco = ctk.CTkEntry(frame_preco, width=220)
        ent_item_preco.pack(side="right")

        def executar_add_item():
            nome = ent_item_nome.get().strip()
            preco = ent_item_preco.get().strip()
            if nome and preco.isdigit():
                if nome in self.itens_loja:
                    db.salvar_item_loja_nuvem(nome, int(preco))
                    messagebox.showinfo("Sucesso", f"Preço de '{nome}' atualizado.")
                else:
                    db.adicionar_item_loja_nuvem(nome, int(preco))
                    messagebox.showinfo("Sucesso", f"'{nome}' adicionado à loja.")

                self.itens_loja = db.carregar_itens_loja_nuvem()
                ent_item_nome.delete(0, "end")
                ent_item_preco.delete(0, "end")
                combo_remover.configure(values=list(self.itens_loja.keys()))
            else:
                messagebox.showerror("Erro", "Insira um nome válido e preço numérico")

        ctk.CTkButton(tab_loja, text="Adicionar ou Atualizar", fg_color=cfg.COR_LARANJA,
                      command=executar_add_item).pack(pady=15)

        ctk.CTkLabel(tab_loja, text="──────────────────────────", text_color="gray").pack()

        frame_remover = ctk.CTkFrame(tab_loja, fg_color="transparent")
        frame_remover.pack(fill="x", padx=10, pady=10)
        combo_remover = ctk.CTkComboBox(frame_remover, values=list(self.itens_loja.keys()), width=220, state="readonly")
        combo_remover.pack(side="left", padx=5)

        def executar_rem_item():
            item_alvo = combo_remover.get()
            if item_alvo:
                if messagebox.askyesno("Confirmar", f"Deseja deletar '{item_alvo}' da loja permanentemente?"):
                    db.remover_item_loja_nuvem(item_alvo)
                    self.itens_loja = db.carregar_itens_loja_nuvem()
                    combo_remover.configure(values=list(self.itens_loja.keys()))
                    combo_remover.set("")
                    messagebox.showinfo("Sucesso", "Item removido com sucesso.")

        ctk.CTkButton(frame_remover, text="Remover Item", fg_color="red", hover_color="#A30000",
                      command=executar_rem_item).pack(side="right", padx=5)

        # --- ABA 3: MANUTENÇÃO & RELATÓRIOS ---
        ctk.CTkLabel(tab_manutencao, text="Ações do Sistema", font=ctk.CTkFont(size=14, weight="bold")).pack(pady=15)
        ctk.CTkLabel(tab_manutencao, text="──────────────────────────", text_color="gray").pack(pady=5)
        ctk.CTkLabel(tab_manutencao, text="Baixar Relatórios (CSV)", font=ctk.CTkFont(size=12, weight="bold"),
                     text_color="gray").pack(pady=5)

        # --- ABA 4: INFORMAÇÕES DE SOFTWARE ---
        ctk.CTkLabel(tab_info, text="GamyCoins", font=ctk.CTkFont(family="Segoe UI", size=18, weight="bold"),
                     text_color=cfg.COR_LARANJA).pack(pady=(20, 5))
        ctk.CTkLabel(tab_info, text="Sistema de Gestão de Recompensas e Loja ",
                     font=ctk.CTkFont(size=12, slant="italic"), text_color="gray").pack(pady=(0, 15))

        frame_card_info = ctk.CTkFrame(tab_info, corner_radius=10)
        frame_card_info.pack(fill="x", padx=15, pady=10)

        ctk.CTkLabel(frame_card_info, text=f"Versão Atual: {cfg.VERSAO}", font=ctk.CTkFont(size=13, weight="bold"),
                     text_color="white").pack(pady=8)
        ctk.CTkLabel(frame_card_info, text="Desenvolvido por: Gabriel Friol", font=ctk.CTkFont(size=13, weight="bold"),
                     text_color="white").pack(pady=8)
        ctk.CTkLabel(tab_info, text="© 2026 Gabriel Friol. Todos os direitos reservados.", font=ctk.CTkFont(size=10),
                     text_color="gray").pack(side="bottom", pady=15)

        def exportar_backup_alunos_csv():
            from datetime import datetime
            import csv
            import os

            if not self.lista_alunos:
                messagebox.showerror("Erro", "Nenhum dado de aluno carregado localmente.")
                return

            pasta_downloads = os.path.join(os.path.expanduser("~"), "Downloads")
            nome_arquivo = f"backup_alunos_mycoins_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            caminho_completo = os.path.join(pasta_downloads, nome_arquivo)

            try:
                with open(caminho_completo, mode='w', newline='', encoding='utf-8') as arquivo:
                    escritor = csv.writer(arquivo, delimiter=';')
                    escritor.writerow(["Aluno", "Saldo Atual", "MaxSaldo (Recorde)"])
                    for aluno in self.lista_alunos:
                        escritor.writerow(
                            [aluno.get('Aluno', 'Desconhecido'), aluno.get('Saldo', 0), aluno.get('MaxSaldo', 0)])
                messagebox.showinfo("Backup Concluído", f"Backup salvo em Downloads!")
            except Exception as e:
                messagebox.showerror("Erro", f"Falha ao gerar arquivo de backup: {e}")

        def exportar_historico_csv(aba, label_nome):
            from datetime import datetime
            import csv
            import os

            linhas = db.baixar_historico_nuvem(aba)
            if not linhas:
                messagebox.showerror("Erro", f"Nenhum histórico encontrado para {label_nome}.")
                return

            pasta_downloads = os.path.join(os.path.expanduser("~"), "Downloads")
            nome_base_arquivo = f"relatorio_{aba}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            caminho_completo = os.path.join(pasta_downloads, nome_base_arquivo)

            try:
                with open(caminho_completo, mode='w', newline='', encoding='utf-8') as arquivo:
                    escritor = csv.writer(arquivo, delimiter=';')
                    escritor.writerows(linhas)
                messagebox.showinfo("Sucesso", f"Relatório de {label_nome} baixado com sucesso!")
            except Exception as e:
                messagebox.showerror("Erro", f"Falha ao salvar arquivo local: {e}")

        ctk.CTkButton(tab_manutencao, text="📥 Baixar Logs de Compras", fg_color="#4A4A4B", hover_color="#3A3A3B",
                      width=300, height=40,
                      command=lambda: exportar_historico_csv("compra", "Compras")).pack(pady=5)
        ctk.CTkButton(tab_manutencao, text="📥 Baixar Logs de Transferências", fg_color="#4A4A4B", hover_color="#3A3A3B",
                      width=300, height=40,
                      command=lambda: exportar_historico_csv("transferencia", "Transferências")).pack(pady=5)
        ctk.CTkButton(tab_manutencao, text="📥 Baixar Logs de Entradas", fg_color="#4A4A4B", hover_color="#3A3A3B",
                      width=300, height=40,
                      command=lambda: exportar_historico_csv("entrada", "Entradas de Moedas")).pack(pady=5)
        ctk.CTkLabel(tab_manutencao, text="──────────────────────────", text_color="gray").pack(pady=5)
        ctk.CTkButton(tab_manutencao, text="💾 Fazer Backup Local de Alunos", fg_color="#1A5C1A", hover_color="#124012",
                      width=300, height=40,
                      font=ctk.CTkFont(weight="bold"), command=exportar_backup_alunos_csv).pack(pady=5)

    def janela_mudar_senha_fluxo(self, janela_pai):
        jan_s = ctk.CTkToplevel(janela_pai)
        jan_s.title("Segurança - Alterar Senha")
        jan_s.geometry("350x250")
        jan_s.attributes("-topmost", True)
        jan_s.grab_set()

        jan_s.resizable(False, False)
        jan_s.configure(fg_color=cfg.COR_BRANCO)

        def validar_atual():
            if ent_atual.get() == cfg.SENHA_ACESSO:
                for widget in jan_s.winfo_children():
                    widget.destroy()
                montar_passo_2()
            else:
                messagebox.showerror("Erro", "Senha atual incorreta!", parent=jan_s)

        ctk.CTkLabel(jan_s, text="Alterar Senha", font=ctk.CTkFont(size=16, weight="bold"),
                     text_color=cfg.COR_LARANJA).pack(pady=15)
        ctk.CTkLabel(jan_s, text="Digite a senha atual para continuar:", font=ctk.CTkFont(size=12),
                     text_color="black").pack(pady=5)

        ent_atual = ctk.CTkEntry(jan_s, show="*", width=250, placeholder_text="Senha Atual")
        ent_atual.pack(pady=10)
        ent_atual.focus_set()

        ctk.CTkButton(jan_s, text="Verificar", fg_color=cfg.COR_LARANJA, command=validar_atual).pack(pady=15)

        def montar_passo_2():
            jan_s.geometry("350x300")
            ctk.CTkLabel(jan_s, text="Definir Nova Senha", font=ctk.CTkFont(size=16, weight="bold"),
                         text_color=cfg.COR_LARANJA).pack(pady=15)
            ent_nova = ctk.CTkEntry(jan_s, show="*", width=250, placeholder_text="Nova Senha")
            ent_nova.pack(pady=10)
            ent_conf = ctk.CTkEntry(jan_s, show="*", width=250, placeholder_text="Confirmar Nova Senha")
            ent_conf.pack(pady=10)

            def salvar_nova():
                n1 = ent_nova.get()
                n2 = ent_conf.get()
                if n1 == "" or n1 != n2:
                    messagebox.showerror("Erro", "As senhas não coincidem ou estão vazias!", parent=jan_s)
                    return
                cfg.SENHA_ACESSO = n1
                db.salvar_configuracao_nuvem("SenhaAcesso", n1)
                messagebox.showinfo("Sucesso", "Senha alterada com sucesso!", parent=jan_s)
                jan_s.destroy()

            ctk.CTkButton(jan_s, text="Salvar Nova Senha", fg_color=cfg.COR_VERDE_SUCESSO, command=salvar_nova).pack(
                pady=20)

    def abrir_janela_historico(self):
        JanelaHistorico(self)


if __name__ == "__main__":
    app = AppPontosRobo()
    app.mainloop()
