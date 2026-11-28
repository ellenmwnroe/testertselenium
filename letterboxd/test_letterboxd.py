# -*- coding: utf-8 -*-
"""
Casos de teste CT_001 a CT_010 - Letterboxd
Selenium + unittest

Uso: python test_letterboxd.py
Variáveis opcionais: BROWSER (chrome|firefox), DELAY, INTERVALO, HEADLESS, BROWSER_PATH
"""
import os
import time
import getpass
import unittest
from datetime import datetime

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.firefox.options import Options as FirefoxOptions
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.action_chains import ActionChains
from selenium.common.exceptions import NoSuchElementException

BASE = "https://letterboxd.com"
FILME = BASE + "/film/parasite-2019/"
DELAY = float(os.environ.get("DELAY", "2.5"))
# Intervalo mínimo entre carregamentos de página, para não sobrecarregar o servidor.
INTERVALO = float(os.environ.get("INTERVALO", "4"))
HEADLESS = os.environ.get("HEADLESS") == "1"
NAVEGADOR = os.environ.get("BROWSER", "chrome").lower()
PASTA_EVID = os.path.join(os.path.dirname(os.path.abspath(__file__)), "evidencias")
PASTA_PERFIL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "perfil-navegador")

# Localizadores da página. Cada chave tem alternativas, tentadas em ordem.
LOC = {
    "conta_logada":  [(By.CSS_SELECTOR, ".nav-account, a.avatar, .profile-menu")],
    "login_usuario": [(By.NAME, "username"), (By.CSS_SELECTOR, "input#field-username")],
    "login_senha":   [(By.NAME, "password"), (By.CSS_SELECTOR, "input#field-password")],
    "busca_campo":   [(By.CSS_SELECTOR, "input#search-q, input[name='q'], input[type='search']")],
    "busca_abrir":   [(By.CSS_SELECTOR, "a.has-icon.icon-search, .nav-search a, a[href='/search/']")],
    "watchlist_add": [
        (By.XPATH, "//*[contains(@class,'-watchlist')]//*[contains(.,'Add to your watchlist') or contains(.,'Add to Watchlist') or contains(.,'Watchlist')][self::a or self::span or self::li][1]"),
        (By.CSS_SELECTOR, "li.action-large.-watchlist a, .watchlist-action a, [data-action*='watchlist']"),
    ],
    "watchlist_estado": [(By.CSS_SELECTOR, "li.-watchlist, .watchlist-action, [data-action*='watchlist']")],
    "assistido":     [(By.CSS_SELECTOR, "li.action-large.-watch, .watch-action, [data-action*='watch']:not([data-action*='watchlist'])")],
    "curtir":        [(By.CSS_SELECTOR, "li.action-large.-like, .like-action, [data-action*='like']")],
    "estrelas":      [(By.CSS_SELECTOR, ".rateit-range, .rating-large .rateit-range")],
    "lista_nova_url": BASE + "/list/new/",
    "lista_nome":    [(By.CSS_SELECTOR, "input#name, input[name='name']")],
    "lista_add":     [(By.CSS_SELECTOR, "input#frm-film-name, input[placeholder*='Add a film'], input[name='film-name']")],
    "lista_salvar":  [(By.XPATH, "//*[(self::button or self::input or self::a) and (contains(.,'Save') or @value='Save')]")],
}

_ultimo_acesso = [0.0]


def pausa(seg=None):
    time.sleep(DELAY if seg is None else seg)


def aguardar_verificacao(driver):
    """Pausa enquanto a verificação anti-robô estiver na tela."""
    def na_tela():
        try:
            titulo = (driver.title or "").lower()
            fonte = driver.page_source.lower()
        except Exception:
            return False
        marcas = ["just a moment", "attention required", "security check",
                  "verify you are human", "verifying you are human",
                  "challenges.cloudflare.com", "cf-challenge", "cf_chl",
                  "enable javascript and cookies"]
        return any(m in titulo or m in fonte for m in marcas)

    if not na_tela():
        return
    print("Verificação anti-robô na tela. Resolver no navegador.")
    fim = time.time() + 300
    while time.time() < fim and na_tela():
        time.sleep(1)
    if na_tela():
        diagnostico(driver, "verificacao_nao_resolvida")
    time.sleep(2)


def diagnostico(driver, nome):
    """Registra o estado da página quando algo não sai como esperado."""
    os.makedirs(PASTA_EVID, exist_ok=True)
    caminho = os.path.join(PASTA_EVID, "DIAGNOSTICO_%s.png" % nome)
    try:
        driver.save_screenshot(caminho)
    except Exception:
        caminho = "(não foi possível salvar)"
    try:
        titulo, url = driver.title, driver.current_url
        tamanho = len(driver.page_source)
    except Exception:
        titulo, url, tamanho = "?", "?", 0
    print("\n--- DIAGNOSTICO (%s) ---" % nome)
    print("titulo : %s" % titulo)
    print("url    : %s" % url)
    print("html   : %d caracteres" % tamanho)
    print("imagem : %s" % caminho)
    print("---\n")


def achar(driver, chave, tempo=10):
    aguardar_verificacao(driver)
    fim = time.time() + tempo
    while time.time() < fim:
        for by, sel in LOC[chave]:
            try:
                return driver.find_element(by, sel)
            except NoSuchElementException:
                continue
        time.sleep(0.3)
    raise NoSuchElementException("Elemento '%s' não encontrado." % chave)


def existe(driver, chave):
    for by, sel in LOC[chave]:
        if driver.find_elements(by, sel):
            return True
    return False


def clicar(driver, el):
    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", el)
    pausa(0.6)
    try:
        el.click()
    except Exception:
        driver.execute_script("arguments[0].click();", el)


def recusar_cookies(driver):
    xp = "//button[contains(.,'Reject') or contains(.,'Decline') or contains(.,'Necessary')]"
    for b in driver.find_elements(By.XPATH, xp):
        try:
            b.click()
            return
        except Exception:
            pass


def novo_navegador(perfil=None):
    if NAVEGADOR == "firefox":
        opcoes = FirefoxOptions()
        if HEADLESS:
            opcoes.add_argument("-headless")
        if os.environ.get("BROWSER_PATH"):
            opcoes.binary_location = os.environ["BROWSER_PATH"]
        if perfil:
            os.makedirs(perfil, exist_ok=True)
            opcoes.add_argument("-profile")
            opcoes.add_argument(perfil)
        opcoes.set_preference("intl.accept_languages", "en-US, en")
        driver = webdriver.Firefox(options=opcoes)
        driver.set_window_size(1280, 900)
    else:
        opcoes = Options()
        if HEADLESS:
            opcoes.add_argument("--headless=new")
        if os.environ.get("BROWSER_PATH"):
            opcoes.binary_location = os.environ["BROWSER_PATH"]
        if perfil:
            opcoes.add_argument("--user-data-dir=" + perfil)
        opcoes.add_argument("--window-size=1280,900")
        opcoes.add_argument("--lang=en-US")
        driver = webdriver.Chrome(options=opcoes)
    driver.implicitly_wait(10)
    return driver


class LetterboxdTests(unittest.TestCase):
    usuario = None
    logado = False
    driver_visitante = None

    @classmethod
    def setUpClass(cls):
        os.makedirs(PASTA_EVID, exist_ok=True)
        cls.driver = novo_navegador(PASTA_PERFIL)

    @classmethod
    def tearDownClass(cls):
        pausa(1)
        cls.driver.quit()
        if cls.driver_visitante:
            cls.driver_visitante.quit()

    @classmethod
    def visitante(cls):
        """Navegador separado para os casos sem login, para não encerrar a sessão."""
        if cls.driver_visitante is None:
            cls.driver_visitante = novo_navegador()
        return cls.driver_visitante

    def print_(self, nome):
        partes = self._testMethodName.split("_")
        arq = "%s_%s_%s.png" % (partes[1], partes[2], nome)
        self.driver.save_screenshot(os.path.join(PASTA_EVID, arq))

    def abrir(self, url):
        espera = INTERVALO - (time.time() - _ultimo_acesso[0])
        if espera > 0:
            time.sleep(espera)
        self.driver.get(url)
        _ultimo_acesso[0] = time.time()
        aguardar_verificacao(self.driver)
        recusar_cookies(self.driver)
        pausa()

    def sessao_ativa(self):
        return existe(self.driver, "conta_logada")

    def garantir_login(self):
        """Pré-condição dos casos que exigem usuário autenticado.
        O login é feito pela pessoa na janela do navegador; a sessão fica
        salva no perfil e é reaproveitada nas execuções seguintes."""
        cls = self.__class__
        if cls.logado:
            return
        # Vai direto para a tela de login. Se a sessão já estiver salva no
        # perfil, o site redireciona para a home e nada mais é preciso.
        self.abrir(BASE + "/sign-in/")
        if "/sign-in" in self.driver.current_url and not self.sessao_ativa():
            try:
                usuario = cls.usuario or os.environ.get("LB_USER") or input("Usuário: ").strip()
                senha = os.environ.get("LB_PASS") or getpass.getpass("Senha: ")
                achar(self.driver, "login_usuario", tempo=8).send_keys(usuario)
                campo = achar(self.driver, "login_senha", tempo=8)
                campo.send_keys(senha)
                pausa(1)
                campo.send_keys(Keys.RETURN)
                cls.usuario = usuario
            except NoSuchElementException:
                print("Campos de login não encontrados. Fazer o login na janela do navegador.")
            fim = time.time() + 300
            while time.time() < fim and not self.sessao_ativa():
                time.sleep(2)
        if not self.sessao_ativa():
            diagnostico(self.driver, "login_nao_detectado")
        self.assertTrue(self.sessao_ativa(), "Sessão não iniciada.")
        cls.usuario = cls.usuario or self.usuario_da_sessao()
        self.assertIsNotNone(cls.usuario, "Nome de usuário não identificado.")
        cls.logado = True

    def usuario_da_sessao(self):
        try:
            return self.driver.execute_script(
                "var a=document.querySelector('.nav-account a[href^=\"/\"], a.avatar');"
                "if(!a) return null;"
                "var m=a.getAttribute('href').match(/^\\/([^\\/]+)\\//);"
                "return m? m[1] : null;")
        except Exception:
            return None

    def como_visitante(self):
        self.driver = self.__class__.visitante()

    def acao_ativa(self, chave):
        el = achar(self.driver, chave)
        estado = (el.get_attribute("class") or "") + " " + (el.text or "")
        return any(p in estado.lower() for p in ["-on", "is-on", "selected", "remove", "-active", "watched", "liked"])

    def nota_exibida(self):
        return self.driver.execute_script(
            "var s=document.querySelector('.rateit-selected');"
            "var r=document.querySelector('.rateit-range');"
            "return s&&r? s.getBoundingClientRect().width/r.getBoundingClientRect().width : 0;")

    # CT_001 - Adicionar um filme à watchlist estando logado
    def test_CT_001_adicionar_watchlist_logado(self):
        self.garantir_login()
        # Passo 1
        self.abrir(FILME)
        # Pré-condição: filme fora da watchlist
        if self.acao_ativa("watchlist_estado"):
            clicar(self.driver, achar(self.driver, "watchlist_add")); pausa()
        self.print_("passo1_pagina_do_filme")
        # Passo 2
        self.assertTrue(existe(self.driver, "watchlist_add"), "Ação Watchlist não apareceu.")
        # Passo 3
        clicar(self.driver, achar(self.driver, "watchlist_add")); pausa()
        # Passo 4
        self.print_("passo4_depois_do_clique")
        self.assertTrue(self.acao_ativa("watchlist_estado"), "Botão não indicou filme na watchlist.")
        # Passo 5
        self.abrir("%s/%s/watchlist/" % (BASE, self.__class__.usuario))
        # Passo 6
        self.print_("passo6_watchlist")
        self.assertIn("parasite", self.driver.page_source.lower())

    # CT_002 - Tentar adicionar à watchlist sem estar logado
    def test_CT_002_adicionar_watchlist_sem_login(self):
        self.como_visitante()
        # Passo 1
        self.abrir(FILME)
        self.print_("passo1_visitante")
        # Passo 3
        try:
            clicar(self.driver, achar(self.driver, "watchlist_add", tempo=4)); pausa()
        except NoSuchElementException:
            pass
        # Passo 4
        self.print_("passo4_resposta")
        fonte = self.driver.page_source.lower()
        self.assertTrue("sign in" in fonte or "create account" in fonte or "/sign-in" in self.driver.current_url,
                        "O sistema não solicitou entrar ou criar conta.")
        # Passos 5 e 6
        self.assertFalse(self.acao_ativa("watchlist_estado") if existe(self.driver, "watchlist_estado") else False)

    # CT_003 - Avaliar um filme com nota válida
    def test_CT_003_avaliar_filme_4_estrelas(self):
        self.garantir_login()
        # Passo 1
        self.abrir(FILME)
        # Passo 2
        estrelas = achar(self.driver, "estrelas")
        self.print_("passo2_estrelas")
        # Passo 3: 4 de 5 estrelas = 80% da largura (offset a partir do centro)
        largura = estrelas.size["width"]
        ActionChains(self.driver).move_to_element_with_offset(
            estrelas, int(largura * 0.2), 0).click().perform()
        pausa()
        # Passo 4
        self.print_("passo4_nota_marcada")
        self.assertAlmostEqual(self.nota_exibida(), 0.8, delta=0.05, msg="Nota exibida diferente de 4 estrelas.")
        # Passos 5 e 6
        self.abrir(FILME)
        self.assertAlmostEqual(self.nota_exibida(), 0.8, delta=0.05)

    # CT_004 - Pesquisar um filme existente
    def test_CT_004_pesquisar_filme_existente(self):
        self.como_visitante()
        # Passo 1
        self.abrir(BASE + "/")
        try:
            clicar(self.driver, achar(self.driver, "busca_abrir", tempo=3)); pausa(1)
        except NoSuchElementException:
            pass
        # Passo 3
        campo = achar(self.driver, "busca_campo")
        campo.send_keys("Parasite"); pausa()
        self.print_("passo3_digitado")
        # Passo 5
        campo.send_keys(Keys.RETURN); pausa(3)
        # Passo 6
        self.print_("passo6_resultados")
        fonte = self.driver.page_source
        self.assertIn("Parasite", fonte)
        self.assertIn("2019", fonte)

    # CT_005 - Pesquisar um filme inexistente
    def test_CT_005_pesquisar_filme_inexistente(self):
        self.como_visitante()
        # Passos 1 e 3: a busca é enviada direto pela URL de resultados
        self.abrir(BASE + "/search/xyzqwk123/")
        # Passo 6
        self.print_("passo6_resultado")
        fonte = self.driver.page_source.lower()
        filmes = self.driver.find_elements(By.CSS_SELECTOR, "ul.results li, .results .film-detail")
        self.assertTrue("no results" in fonte or "no matches" in fonte or "nothing found" in fonte,
                        "Esperada mensagem de nenhum resultado.")
        self.assertEqual(len(filmes), 0, "Esperado nenhum filme listado. Listados: %d." % len(filmes))

    # CT_006 - Criar uma lista de filmes com todos os campos obrigatórios preenchidos
    def test_CT_006_criar_lista_com_nome(self):
        self.garantir_login()
        nome = "Filmes para assistir em 2026 - %s" % datetime.now().strftime("%H%M%S")
        # Passos 1 a 3
        self.abrir(LOC["lista_nova_url"])
        self.print_("passo3_formulario")
        # Passo 5
        achar(self.driver, "lista_nome").send_keys(nome); pausa()
        # Passo 6
        add = achar(self.driver, "lista_add")
        add.send_keys("Parasite"); pausa(3)
        add.send_keys(Keys.RETURN); pausa(2)
        self.print_("passo6_filme_adicionado")
        # Passo 7
        clicar(self.driver, achar(self.driver, "lista_salvar")); pausa(4)
        # Passo 8
        self.print_("passo8_lista_salva")
        fonte = self.driver.page_source
        self.assertIn(nome, fonte)
        self.assertIn("Parasite", fonte)

    # CT_007 - Criar uma lista de filmes sem informar o nome
    def test_CT_007_criar_lista_sem_nome(self):
        self.garantir_login()
        # Passos 1 a 4
        self.abrir(LOC["lista_nova_url"])
        # Passo 5
        add = achar(self.driver, "lista_add")
        add.send_keys("Parasite"); pausa(3)
        add.send_keys(Keys.RETURN); pausa(2)
        # Passo 6
        clicar(self.driver, achar(self.driver, "lista_salvar")); pausa(3)
        # Passo 7
        self.print_("passo7_resposta")
        self.assertIn("/list/new", self.driver.current_url, "A lista foi salva sem nome.")

    # CT_008 - Remover um filme da watchlist
    def test_CT_008_remover_da_watchlist(self):
        self.garantir_login()
        # Passo 1
        self.abrir(FILME)
        # Pré-condição: filme na watchlist
        if not self.acao_ativa("watchlist_estado"):
            clicar(self.driver, achar(self.driver, "watchlist_add")); pausa()
        # Passo 2
        self.print_("passo2_ja_na_lista")
        self.assertTrue(self.acao_ativa("watchlist_estado"))
        # Passo 3
        clicar(self.driver, achar(self.driver, "watchlist_add")); pausa()
        # Passo 4
        self.print_("passo4_removido")
        self.assertFalse(self.acao_ativa("watchlist_estado"))
        # Passos 5 e 6
        self.abrir("%s/%s/watchlist/" % (BASE, self.__class__.usuario))
        self.print_("passo6_watchlist")
        self.assertNotIn("parasite-2019", self.driver.page_source.lower())

    # CT_009 - Marcar um filme como assistido
    def test_CT_009_marcar_como_assistido(self):
        self.garantir_login()
        # Passo 1
        self.abrir(FILME)
        # Pré-condição: filme não marcado como assistido
        if self.acao_ativa("assistido"):
            clicar(self.driver, achar(self.driver, "assistido")); pausa()
        # Passo 2
        self.print_("passo2_antes")
        # Passo 3
        clicar(self.driver, achar(self.driver, "assistido")); pausa()
        # Passo 4
        self.print_("passo4_depois")
        self.assertTrue(self.acao_ativa("assistido"), "Filme não ficou marcado como assistido.")
        # Passos 5 e 6
        self.abrir("%s/%s/films/" % (BASE, self.__class__.usuario))
        self.print_("passo6_filmes_do_perfil")
        self.assertIn("parasite", self.driver.page_source.lower())

    # CT_010 - Curtir um filme
    def test_CT_010_curtir_filme(self):
        self.garantir_login()
        # Passo 1
        self.abrir(FILME)
        # Pré-condição: filme não curtido
        if self.acao_ativa("curtir"):
            clicar(self.driver, achar(self.driver, "curtir")); pausa()
        # Passo 2
        self.print_("passo2_antes")
        # Passo 3
        clicar(self.driver, achar(self.driver, "curtir")); pausa()
        # Passo 4
        self.print_("passo4_depois")
        self.assertTrue(self.acao_ativa("curtir"), "A curtida não foi registrada.")
        # Passos 5 e 6
        self.abrir(FILME)
        self.assertTrue(self.acao_ativa("curtir"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
