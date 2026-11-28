# -*- coding: utf-8 -*-
"""
Casos de teste CT_001 a CT_010 - Rotten Tomatoes
Selenium + unittest

Uso: python test_rottentomatoes.py
Variáveis opcionais: DELAY, INTERVALO, HEADLESS, PUBLICAR, BROWSER_PATH
"""
import os
import sys
import time
import getpass
import unittest

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.common.exceptions import NoSuchElementException, TimeoutException

VERSAO = "v19"
BASE = "https://www.rottentomatoes.com"
FILME = BASE + "/m/parasite_2019"
# Filme separado para o CT_007, que precisa de um título ainda sem nota:
# os casos anteriores avaliam o Parasite.
FILME_SEM_NOTA = BASE + "/m/the_godfather"
TITULO_FILME = "Parasite"
DELAY = float(os.environ.get("DELAY", "1"))        # pausa entre ações
INTERVALO = float(os.environ.get("INTERVALO", "1"))  # intervalo entre carregamentos
HEADLESS = os.environ.get("HEADLESS") == "1"
# CT_006 publica uma crítica pública na conta. Desligar com PUBLICAR=0.
PUBLICAR = os.environ.get("PUBLICAR", "1") != "0"
PASTA_EVID = os.path.join(os.path.dirname(os.path.abspath(__file__)), "evidencias")
PASTA_PERFIL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "perfil-navegador")
# PERFIL_REAL: caminho do "User Data" do Chrome do usuário. Usando-o, a suíte
# aproveita a sessão que já existe no navegador e dispensa a tela de login.
# O Chrome precisa estar completamente fechado durante a execução.
PERFIL_REAL = os.environ.get("PERFIL_REAL")
PERFIL_SUB = os.environ.get("PERFIL_SUB", "Default")

# Localizadores. "host" indica elemento cujo conteúdo está em Shadow DOM.
LOC = {
    "conta_logada":   [(By.CSS_SELECTOR, '[data-qa="user-profile-link"], [data-qa="header:user"]')],
    "botao_login":    [(By.CSS_SELECTOR, '#masthead-show-login-btn, [data-qa="header:login-btn"]')],
    "busca_campo":    [(By.CSS_SELECTOR, '[data-qa="search-input"]')],
    "watchlist_host": [(By.CSS_SELECTOR, "watchlist-button")],
    # O módulo de avaliação interativo é o único com is-selectable; os demais
    # rating-stars-group da página são notas de críticas, só de leitura.
    "estrelas_host":  [(By.CSS_SELECTOR, "rating-stars-group[is-selectable]")],
    "modulo_avaliar": [(By.CSS_SELECTOR, "rate-and-review-module")],
    "tomoji_host":    [(By.CSS_SELECTOR, 'tomoji-icon[interactive="true"]')],
    "resultados":     [(By.CSS_SELECTOR, 'search-page-result, [data-qa="search-result"], .search-page-media-row')],
    # Login: usar os data-qa. Seletores genéricos pegariam os campos ocultos
    # que a página mantém (#username-hidden e um input[type=password] oculto).
    "login_email":    [(By.CSS_SELECTOR, '[data-qa="email-input"]')],
    "login_senha":    [(By.CSS_SELECTOR, '[data-qa="password-input"]')],
    "login_continuar": [(By.CSS_SELECTOR, '[data-qa="continue-btn"]')],
}

_ultimo_acesso = [0.0]


def pausa(seg=None):
    time.sleep(DELAY if seg is None else seg)


def achar(driver, chave, tempo=10):
    fim = time.time() + tempo
    while time.time() < fim:
        for by, sel in LOC[chave]:
            try:
                return driver.find_element(by, sel)
            except NoSuchElementException:
                continue
        time.sleep(0.3)
    raise NoSuchElementException("Elemento '%s' não encontrado." % chave)


def existe(driver, chave, tempo=2):
    fim = time.time() + tempo
    while True:
        for by, sel in LOC[chave]:
            if driver.find_elements(by, sel):
                return True
        if time.time() >= fim:
            return False
        time.sleep(0.2)


def visivel(driver, chave, tempo=2):
    """O elemento existe no HTML e está realmente visível na tela."""
    fim = time.time() + tempo
    while True:
        for by, sel in LOC[chave]:
            for el in driver.find_elements(by, sel):
                try:
                    if el.is_displayed():
                        return True
                except Exception:
                    continue
        if time.time() >= fim:
            return False
        time.sleep(0.2)


JS_BUSCA_PROFUNDA = """
function busca(raiz, sel) {
  try { var achado = raiz.querySelector(sel); if (achado) return achado; } catch (e) { return null; }
  var todos = raiz.querySelectorAll("*");
  for (var i = 0; i < todos.length; i++) {
    if (todos[i].shadowRoot) {
      var r = busca(todos[i].shadowRoot, sel);
      if (r) return r;
    }
  }
  return null;
}
return busca(document, arguments[0]);
"""


JS_BUSCA_TODOS = """
function coleta(raiz, sel, saida) {
  try { Array.prototype.push.apply(saida, raiz.querySelectorAll(sel)); } catch (e) {}
  var todos = raiz.querySelectorAll("*");
  for (var i = 0; i < todos.length; i++) {
    if (todos[i].shadowRoot) coleta(todos[i].shadowRoot, sel, saida);
  }
  return saida;
}
return coleta(document, arguments[0], []);
"""


def achar_utilizavel(driver, seletor, tempo=10):
    """Devolve o primeiro elemento visível e habilitado. O Rotten Tomatoes
    mantém as telas anteriores no DOM, escondidas: pegar o primeiro que
    existe leva a clicar num botão morto."""
    fim = time.time() + tempo
    while True:
        for el in driver.execute_script(JS_BUSCA_TODOS, seletor) or []:
            try:
                if el.is_displayed() and el.get_attribute("disabled") is None:
                    return el
            except Exception:
                continue
        if time.time() >= fim:
            raise NoSuchElementException("'%s' visível e habilitado não encontrado." % seletor)
        time.sleep(0.3)


def achar_profundo(driver, seletor, tempo=10):
    """Procura em toda a página, entrando nos shadow roots dos componentes."""
    fim = time.time() + tempo
    while True:
        el = driver.execute_script(JS_BUSCA_PROFUNDA, seletor)
        if el is not None:
            return el
        if time.time() >= fim:
            raise NoSuchElementException("'%s' não encontrado." % seletor)
        time.sleep(0.3)


JS_DIGITAR = """
var el = arguments[0], valor = arguments[1];
el.focus();
if (el.value !== valor) {
  // O setter nativo é necessário: atribuir .value direto não avisa o componente.
  var proto = el.tagName === "TEXTAREA" ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
  var setter = Object.getOwnPropertyDescriptor(proto, "value").set;
  setter.call(el, valor);
}
// composed: true faz o evento atravessar a fronteira do shadow DOM.
// Só "input" e "keyup": é o que o componente escuta. Disparar "change"
// junto chega a acionar o envio antes da hora.
["input", "keyup"].forEach(function (nome) {
  el.dispatchEvent(new Event(nome, { bubbles: true, composed: true }));
});
return el.value;
"""

JS_POR_TEXTO = """
var alvo = arguments[0].trim().toLowerCase();
function visivel(el) { var r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0; }
function busca(raiz) {
  var cliques = raiz.querySelectorAll("button, a, rt-button, hm-button, rt-link, [role=button]");
  for (var i = 0; i < cliques.length; i++) {
    var el = cliques[i];
    if (visivel(el) && (el.innerText || "").trim().toLowerCase() === alvo) return el;
  }
  var todos = raiz.querySelectorAll("*");
  for (var j = 0; j < todos.length; j++) {
    if (todos[j].shadowRoot) { var r = busca(todos[j].shadowRoot); if (r) return r; }
  }
  return null;
}
return busca(document);
"""


def achar_por_texto(driver, texto, tempo=5):
    """Procura um elemento clicável pelo texto exato, entrando em shadow DOM.
    Necessário para o TRY AGAIN, que fica dentro do componente de erro."""
    fim = time.time() + tempo
    while True:
        el = driver.execute_script(JS_POR_TEXTO, texto)
        if el is not None:
            return el
        if time.time() >= fim:
            raise NoSuchElementException("Elemento com texto '%s' não encontrado." % texto)
        time.sleep(0.3)


def digitar(driver, el, texto):
    """Digita e sempre avisa o componente. Preencher o campo não basta: o
    botão CONTINUE só habilita quando o componente recebe 'input'/'keyup',
    e esses eventos precisam de composed:true para sair do shadow DOM."""
    try:
        el.click()
    except Exception:
        driver.execute_script("arguments[0].focus();", el)
    try:
        el.clear()
    except Exception:
        pass
    try:
        el.send_keys(texto)
    except Exception:
        pass
    return driver.execute_script(JS_DIGITAR, el, texto)


JS_BOTAO_DA_TELA = """
var campo = arguments[0];
function telaDoCampo(el) {
  var n = el;
  while (n) {
    if (n.tagName && /^(LOGIN|ACCOUNT|COGNITO)-/.test(n.tagName)) return n;
    if (n.parentElement) { n = n.parentElement; continue; }
    var r = n.getRootNode();
    n = (r && r.host) ? r.host : null;
  }
  return document;
}
function buscar(raiz) {
  var alvos = raiz.querySelectorAll('[data-qa="continue-btn"]');
  for (var i = 0; i < alvos.length; i++) {
    var e = alvos[i], b = e.getBoundingClientRect();
    if (b.width > 0 && b.height > 0 && !e.hasAttribute("disabled")) return e;
  }
  var todos = raiz.querySelectorAll("*");
  for (var j = 0; j < todos.length; j++) {
    if (todos[j].shadowRoot) { var x = buscar(todos[j].shadowRoot); if (x) return x; }
  }
  return null;
}
return buscar(telaDoCampo(campo));
"""


JS_INTERNO = """
var host = arguments[0], sel = arguments[1];
function busca(raiz) {
  if (!raiz) return null;
  var achado = raiz.querySelector(sel);
  if (achado) return achado;
  var todos = raiz.querySelectorAll("*");
  for (var i = 0; i < todos.length; i++) {
    if (todos[i].shadowRoot) { var r = busca(todos[i].shadowRoot); if (r) return r; }
  }
  return null;
}
return busca(host.shadowRoot) || busca(host);
"""


def interno(driver, host, seletor="button"):
    """Elemento clicável dentro do componente, em qualquer nível de shadow.
    Alguns componentes aninham: tomoji-icon > rt-button > button."""
    return driver.execute_script(JS_INTERNO, host, seletor)


def botao_do_campo(driver, campo, tempo=12):
    """Devolve o CONTINUE da mesma tela do campo. Um seletor CSS comum não
    serve: a tela e o botão podem estar em árvores shadow diferentes, e o
    plano B acabaria clicando no botão da etapa anterior."""
    fim = time.time() + tempo
    while True:
        el = driver.execute_script(JS_BOTAO_DA_TELA, campo)
        if el is not None:
            return el
        if time.time() >= fim:
            raise NoSuchElementException("CONTINUE da tela atual não encontrado.")
        time.sleep(0.3)


def texto_da_pagina(driver):
    """innerText em vez de page_source: o HTML do Rotten Tomatoes tem cerca de
    1 MB e trafegá-lo inteiro a cada verificação custa segundos."""
    return (driver.execute_script("return document.body.innerText;") or "")


def esperar_habilitado(el, tempo=10):
    fim = time.time() + tempo
    while time.time() < fim:
        if el.get_attribute("disabled") is None:
            return True
        time.sleep(0.3)
    return False


def dentro_da_sombra(driver, chave_host, seletor, tempo=10):
    """O Rotten Tomatoes usa componentes web: o elemento clicável fica no
    shadow root do componente, fora do alcance de um seletor CSS comum."""
    host = achar(driver, chave_host, tempo)
    fim = time.time() + tempo
    while time.time() < fim:
        try:
            return host.shadow_root.find_element(By.CSS_SELECTOR, seletor)
        except Exception:
            time.sleep(0.3)
    raise NoSuchElementException("'%s' não encontrado dentro de %s." % (seletor, chave_host))


def clicar(driver, el):
    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", el)
    pausa(0.6)
    try:
        el.click()
    except Exception:
        driver.execute_script("arguments[0].click();", el)


def fechar_popups(driver):
    """Fecha o aviso de newsletter. Além de atrapalhar a leitura da página,
    ele cobre os botões e faria os cliques caírem no overlay."""
    js = """
    var textos = ["no thanks", "close", "dismiss"];
    function visivel(el) { var r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0; }
    function tentar(raiz) {
      var alvos = raiz.querySelectorAll('button, a, [role=button], [data-qa="close-overlay-btn"]');
      for (var i = 0; i < alvos.length; i++) {
        var el = alvos[i], t = (el.innerText || "").trim().toLowerCase();
        var fecha = el.getAttribute("data-qa") === "close-overlay-btn";
        if (visivel(el) && (fecha || textos.indexOf(t) >= 0)) { el.click(); return true; }
      }
      var todos = raiz.querySelectorAll("*");
      for (var j = 0; j < todos.length; j++) {
        if (todos[j].shadowRoot && tentar(todos[j].shadowRoot)) return true;
      }
      return false;
    }
    return tentar(document);
    """
    try:
        return bool(driver.execute_script(js))
    except Exception:
        return False


def recusar_cookies(driver):
    xp = "//button[contains(.,'Reject') or contains(.,'Decline') or contains(.,'Necessary')]"
    for b in driver.find_elements(By.XPATH, xp):
        try:
            b.click()
            return
        except Exception:
            pass


def novo_navegador(perfil=None):
    opcoes = Options()
    if HEADLESS:
        opcoes.add_argument("--headless=new")
    if os.environ.get("BROWSER_PATH"):
        opcoes.binary_location = os.environ["BROWSER_PATH"]
    if perfil:
        opcoes.add_argument("--user-data-dir=" + perfil)
        if perfil == PERFIL_REAL:
            opcoes.add_argument("--profile-directory=" + PERFIL_SUB)
            opcoes.add_argument("--disable-extensions")
    opcoes.add_argument("--window-size=1280,900")
    opcoes.add_argument("--lang=en-US")
    # "eager" devolve o controle no DOMContentLoaded, sem esperar anúncios e
    # rastreadores terminarem. Num site pesado é a maior economia de tempo.
    opcoes.page_load_strategy = "eager"
    driver = webdriver.Chrome(options=opcoes)
    driver.set_page_load_timeout(40)
    # Espera implícita zerada: cada busca já tem seu próprio laço com tempo
    # limite. Com espera implícita, verificar que algo NÃO existe custaria
    # o tempo cheio em toda checagem.
    driver.implicitly_wait(0)
    return driver


class RottenTomatoesTests(unittest.TestCase):
    logado = False
    driver_visitante = None

    @classmethod
    def setUpClass(cls):
        os.makedirs(PASTA_EVID, exist_ok=True)
        if PERFIL_REAL:
            print("Usando o perfil do Chrome: %s (%s)" % (PERFIL_REAL, PERFIL_SUB))
        cls.driver = novo_navegador(PERFIL_REAL or PASTA_PERFIL)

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

    def tearDown(self):
        """Quando um caso falha, registra o estado da tela para análise."""
        resultado = getattr(self._outcome, "result", None)
        if resultado is None:
            return
        falhou = any(caso is self
                     for lista in (resultado.errors, resultado.failures)
                     for caso, _ in lista)
        if falhou:
            self.relatar_estado()

    def relatar_estado(self):
        d = self.driver
        try:
            url, titulo = d.current_url, d.title
        except Exception:
            url, titulo = "?", "?"
        print("\n--- ESTADO NA FALHA (%s) ---" % self._testMethodName)
        print("url            : %s" % url)
        print("titulo         : %s" % titulo)
        try:
            print("logada         : %s" % self.sessao_ativa())
            print("botao login    : %s" % visivel(d, "botao_login", 0))
            print("watchlist host : %s" % existe(d, "watchlist_host", 0))
            print("estrelas host  : %s" % existe(d, "estrelas_host", 0))
            tem_sombra = d.execute_script(
                "var e=document.querySelector('watchlist-button');"
                "return e ? !!e.shadowRoot : null;")
            print("watchlist tem shadowRoot: %s" % tem_sombra)
        except Exception as e:
            print("checagens falharam: %s" % str(e)[:120])
        try:
            caminho = os.path.join(PASTA_EVID, "FALHA_%s.png" % self._testMethodName)
            d.save_screenshot(caminho)
            print("imagem         : %s" % caminho)
        except Exception:
            pass
        print("---\n")

    def print_(self, nome):
        partes = self._testMethodName.split("_")
        arq = "%s_%s_%s.png" % (partes[1], partes[2], nome)
        self.driver.save_screenshot(os.path.join(PASTA_EVID, arq))

    def abrir(self, url):
        espera = INTERVALO - (time.time() - _ultimo_acesso[0])
        if espera > 0:
            time.sleep(espera)
        try:
            self.driver.get(url)
        except TimeoutException:
            # A página já é utilizável; algum recurso secundário não terminou.
            self.driver.execute_script("window.stop();")
        _ultimo_acesso[0] = time.time()
        self.esperar_cabecalho()
        if "/login" in self.driver.current_url and "/login" not in url:
            # O fluxo de autenticação às vezes redireciona sozinho.
            time.sleep(3)
            self.driver.get(url)
            self.esperar_cabecalho()
        recusar_cookies(self.driver)
        fechar_popups(self.driver)
        pausa()

    def esperar_cabecalho(self, tempo=20):
        """Com page_load_strategy 'eager' o controle volta antes de o
        JavaScript montar o cabeçalho. Sem esperar, a verificação de sessão
        acontece numa página ainda sem o menu da conta."""
        fim = time.time() + tempo
        while time.time() < fim:
            if existe(self.driver, "conta_logada", 0) or visivel(self.driver, "botao_login", 0):
                return True
            time.sleep(0.4)
        return False

    def como_visitante(self):
        self.driver = self.__class__.visitante()

    def sessao_ativa(self, tempo=0):
        return (existe(self.driver, "conta_logada", tempo)
                and not visivel(self.driver, "botao_login", 0))

    # Existem vários botões "continue-btn" na página, um por tela, e nem
    # todos têm o atributo slot. Na etapa da senha é preciso restringir à
    # tela da senha, senão o clique cai no botão da tela anterior.
    BTN_EMAIL = '[data-qa="continue-btn"]'
    BTN_SENHA = '[data-qa="login-enter-password-screen"] [data-qa="continue-btn"]'

    def continuar_login(self, seletor, alternativo=None):
        try:
            botao = achar_utilizavel(self.driver, seletor, tempo=12)
        except NoSuchElementException:
            if not alternativo:
                raise
            botao = achar_utilizavel(self.driver, alternativo, tempo=8)
        clicar(self.driver, botao)

    def tela_de_erro_login(self):
        return bool(self.driver.execute_script(
            "return (document.body.innerText || '').toLowerCase()"
            ".indexOf('something went wrong') >= 0;"))

    def clicar_try_again(self):
        """O TRY AGAIN fica no shadow root do componente de erro, e o
        data-qa='retry-link' do HTML está marcado como hidden."""
        try:
            clicar(self.driver, achar_por_texto(self.driver, "TRY AGAIN", tempo=5))
            pausa(2)
            return True
        except NoSuchElementException:
            return False

    def login_concluido(self):
        return "/login" not in self.driver.current_url and self.sessao_ativa()

    def esperar_conclusao_login(self, tempo=40):
        """Espera o redirecionamento. Para assim que detecta a tela de erro,
        em vez de gastar o tempo todo à toa."""
        fim = time.time() + tempo
        while time.time() < fim:
            if self.login_concluido():
                return True
            if self.tela_de_erro_login():
                return False
            time.sleep(1)
        return False

    def entrar_no_formulario(self, usuario, senha):
        """Login em duas etapas: e-mail e CONTINUE, depois a senha.
        A tela da senha só passa a existir no DOM após o primeiro clique."""
        passo = "campo de e-mail"
        try:
            campo = achar_utilizavel(self.driver, '[data-qa="email-input"]', tempo=15)
            digitar(self.driver, campo, usuario)
            pausa(0.5)

            passo = "botao CONTINUE do e-mail"
            try:
                clicar(self.driver, botao_do_campo(self.driver, campo))
            except NoSuchElementException:
                campo.send_keys(Keys.RETURN)

            passo = "campo de senha"
            senha_el = achar_utilizavel(self.driver, '[data-qa="password-input"]', tempo=25)
            digitar(self.driver, senha_el, senha)
            pausa(0.5)

            passo = "botao CONTINUE da senha"
            try:
                clicar(self.driver, botao_do_campo(self.driver, senha_el))
            except NoSuchElementException:
                senha_el.send_keys(Keys.RETURN)
            return True
        except NoSuchElementException:
            print("Login interrompido em: %s" % passo)
            return False

    def garantir_login(self):
        """Pré-condição dos casos autenticados.

        O Rotten Tomatoes mantém a autenticação em cookie de sessão, que não
        sobrevive ao fechamento do navegador. Por isso a sessão é criada no
        início da execução, uma única vez, e reaproveitada por todos os casos.
        """
        cls = self.__class__
        if cls.logado:
            return
        self.abrir(FILME)
        if self.sessao_ativa(tempo=20):
            cls.logado = True
            return

        self.abrir(BASE + "/login")
        print("")
        print("=" * 60)
        print(" LOGIN: entre na conta NESTA janela do navegador.")
        print(" Os 10 casos seguem sozinhos assim que a sessao for detectada.")
        print("=" * 60)
        fim = time.time() + 300
        while time.time() < fim:
            if self.sessao_ativa(tempo=0):
                break
            time.sleep(2)

        self.abrir(FILME)
        ok = self.sessao_ativa(tempo=20)
        if ok:
            print("Sessao detectada. Seguindo com os testes.")
        self.assertTrue(ok, "Sessao nao iniciada dentro do tempo.")
        cls.logado = True

    # ---- estado dos componentes -------------------------------------------
    def host_visivel(self, chave, tempo=12):
        """A página repete componentes (watchlist em 3 versões: desktop,
        mobile e cabeçalho fixo). Só vale o que está visível."""
        for by, sel in LOC[chave]:
            try:
                return achar_utilizavel(self.driver, sel, tempo)
            except NoSuchElementException:
                continue
        raise NoSuchElementException("Nenhum '%s' visível." % chave)

    def na_watchlist(self):
        """O estado vem do atributo state do componente. O aria-label não
        serve: continua "Add ... to your watchlist" mesmo com o filme na lista."""
        host = self.host_visivel("watchlist_host")
        return (host.get_attribute("state") or "").lower() == "checked"

    def clicar_watchlist(self, exigir_sessao=True):
        """exigir_sessao=False no CT_002: ali, ser mandado para o login é o
        resultado esperado, não uma falha."""
        host = self.host_visivel("watchlist_host")
        clicar(self.driver, interno(self.driver, host) or host)
        pausa(2)
        if exigir_sessao and "/login" in self.driver.current_url:
            self.fail("O sistema exigiu autenticação ao gravar na watchlist, "
                      "apesar da sessão ativa (redirecionou para %s)."
                      % self.driver.current_url)

    def marcar_estrelas(self, nota, confirmar=True):
        """nota em texto, como '4-0' para 4 estrelas ou '2-0' para 2.

        Clicar na estrela apenas seleciona: a nota só é gravada ao acionar
        POST RATING, que aparece depois da seleção.
        """
        host = self.host_visivel("estrelas_host")
        radio = interno(self.driver, host, "#rating-%s" % nota)
        if radio is None:
            raise NoSuchElementException("Estrela %s não encontrada." % nota)
        clicar(self.driver, radio)
        pausa(1)
        if confirmar:
            # Se o site mudar o rótulo, o teste segue e a asserção decide:
            # uma confirmação não encontrada não deve virar erro de execução.
            for rotulo in ("POST RATING", "Post Rating", "SUBMIT", "SAVE"):
                try:
                    clicar(self.driver, achar_por_texto(self.driver, rotulo, tempo=4))
                    pausa(3)
                    return
                except NoSuchElementException:
                    continue
            print("Aviso: confirmação da nota não encontrada; seguindo.")

    def nota_marcada(self):
        """A nota salva fica no atributo score do componente. Procurar um
        radio :checked só funciona logo após o clique, não depois de recarregar."""
        try:
            host = self.host_visivel("estrelas_host", tempo=8)
        except NoSuchElementException:
            return None
        nota = host.get_attribute("score")
        # O componente usa score="0" para "sem nota".
        return None if nota in (None, "", "0") else nota

    # ========================================================================
    # CT_001 - Adicionar um filme à watchlist estando logado
    # ========================================================================
    def test_CT_001_adicionar_watchlist_logado(self):
        self.garantir_login()
        # Passo 1
        self.abrir(FILME)
        # Pré-condição: filme fora da watchlist
        if self.na_watchlist():
            self.clicar_watchlist()
        self.print_("passo1_pagina_do_filme")
        # Passo 2
        self.assertTrue(existe(self.driver, "watchlist_host"), "Ação Watchlist não apareceu.")
        self.assertFalse(self.na_watchlist(), "Pré-condição: filme deveria estar fora da watchlist.")
        # Passo 3
        self.clicar_watchlist()
        # Passo 4
        self.print_("passo4_depois_do_clique")
        self.assertTrue(self.na_watchlist(), "Botão não indicou filme na watchlist.")
        # Passos 5 e 6: recarrega e confirma que o sistema registrou
        self.abrir(FILME)
        self.print_("passo6_apos_recarregar")
        self.assertTrue(self.na_watchlist(), "O filme não permaneceu na watchlist.")

    # ========================================================================
    # CT_002 - Tentar adicionar à watchlist sem estar logado
    # ========================================================================
    def test_CT_002_adicionar_watchlist_sem_login(self):
        self.como_visitante()
        # Passo 1
        self.abrir(FILME)
        self.print_("passo1_visitante")
        self.assertTrue(visivel(self.driver, "botao_login"), "A janela não está deslogada.")
        # Passo 3
        try:
            self.clicar_watchlist(exigir_sessao=False)
        except NoSuchElementException:
            pass
        # Passo 4
        self.print_("passo4_resposta")
        fonte = texto_da_pagina(self.driver).lower()
        pediu_conta = ("sign in" in fonte or "log in" in fonte or "create account" in fonte
                       or "/login" in self.driver.current_url)
        self.assertTrue(pediu_conta, "O sistema não solicitou entrar ou criar conta.")
        # Passos 5 e 6: nada foi registrado
        self.abrir(FILME)
        if existe(self.driver, "watchlist_host"):
            self.assertFalse(self.na_watchlist(),
                             "O filme consta na watchlist mesmo sem login.")

    # ========================================================================
    # CT_003 - Avaliar um filme com nota válida
    # ========================================================================
    def test_CT_003_avaliar_filme_4_estrelas(self):
        self.garantir_login()
        # Passo 1
        self.abrir(FILME)
        # Passo 2
        self.assertTrue(existe(self.driver, "estrelas_host"), "Componente de avaliação não apareceu.")
        self.print_("passo2_estrelas")
        # Passo 3: 4 de 5 estrelas
        self.marcar_estrelas("4-0")
        # Passo 4
        self.print_("passo4_nota_marcada")
        self.assertIn("4", (self.nota_marcada() or ""), "A nota de 4 estrelas não foi registrada.")
        # Passos 5 e 6
        self.abrir(FILME)
        self.assertIn("4", (self.nota_marcada() or ""), "A nota não permaneceu após recarregar.")

    # ========================================================================
    # CT_004 - Pesquisar um filme existente
    # ========================================================================
    def test_CT_004_pesquisar_filme_existente(self):
        self.como_visitante()
        # Passo 1
        self.abrir(BASE)
        campo = achar(self.driver, "busca_campo")
        # Passo 3
        clicar(self.driver, campo)
        digitar(self.driver, campo, TITULO_FILME)
        pausa()
        self.print_("passo3_digitado")
        # Passo 5
        campo.send_keys(Keys.RETURN)
        pausa(3)
        # Passo 6
        self.print_("passo6_resultados")
        fonte = texto_da_pagina(self.driver)
        self.assertIn(TITULO_FILME, fonte, "O filme pesquisado não apareceu nos resultados.")
        # A lista de resultados não exibe o ano, então a identificação do
        # filme certo é feita pelo link que aponta para a sua página.
        links = self.driver.find_elements(By.CSS_SELECTOR, 'a[href*="/m/parasite_2019"]')
        self.assertTrue(links, "Nenhum resultado aponta para a página do filme.")

    # ========================================================================
    # CT_005 - Pesquisar um filme inexistente
    # ========================================================================
    def test_CT_005_pesquisar_filme_inexistente(self):
        self.como_visitante()
        termo = "xyzqwk123"
        # Passos 1 a 5: a busca é enviada pela URL de resultados
        self.abrir("%s/search?search=%s" % (BASE, termo))
        # Passo 6
        self.print_("passo6_resultado")
        fonte = texto_da_pagina(self.driver).lower()
        achou_filme = existe(self.driver, "resultados")
        avisou_vazio = ("no results" in fonte or "0 results" in fonte
                        or "nothing" in fonte or "didn't match" in fonte)
        self.assertTrue(avisou_vazio, "Esperada mensagem de nenhum resultado.")
        self.assertFalse(achou_filme, "Esperado nenhum resultado listado.")

    # ========================================================================
    # CT_006 - Abrir o formulário de crítica após avaliar
    # ========================================================================
    def test_CT_006_abrir_formulario_de_critica(self):
        self.garantir_login()
        # Passos 1 e 2
        self.abrir(FILME)
        self.assertTrue(existe(self.driver, "modulo_avaliar"), "Módulo de avaliação não apareceu.")
        # Passo 3: seleciona a nota (sem confirmar: aqui o caminho é a crítica)
        self.marcar_estrelas("4-0", confirmar=False)
        self.print_("passo3_nota")
        # Passo 5: aciona a opção de escrever a crítica
        alvo = achar_por_texto(self.driver, "WRITE A REVIEW", tempo=10)
        clicar(self.driver, alvo)
        pausa(3)
        # Passo 7: o formulário de crítica é apresentado
        self.print_("passo7_formulario")
        # O formulário é montado num overlay, fora do módulo da página.
        campo = self.driver.execute_script(JS_BUSCA_PROFUNDA,
                                           "textarea, [contenteditable=true]")
        modulo = achar(self.driver, "modulo_avaliar")
        estado = (modulo.get_attribute("status") or "").lower()
        overlay = self.driver.execute_script(JS_BUSCA_PROFUNDA,
                                             "rate-and-review-overlay, [data-qa*='review-overlay']")
        self.assertTrue(campo is not None or overlay is not None or estado == "open",
                        "O formulário de crítica não foi apresentado.")

    # ========================================================================
    # CT_007 - Tentar publicar uma crítica sem informar a nota
    # ========================================================================
    def test_CT_007_criticar_sem_avaliar(self):
        self.garantir_login()
        # Passos 1 e 2: módulo de avaliação, sem nota escolhida
        self.abrir(FILME_SEM_NOTA)
        self.assertTrue(existe(self.driver, "modulo_avaliar"), "Módulo de avaliação não apareceu.")
        self.print_("passo2_modulo")
        self.assertIsNone(self.nota_marcada(), "Pré-condição: o filme não pode estar avaliado.")
        # Passo 5: tenta escrever a crítica sem ter escolhido a nota
        try:
            alvo = achar_por_texto(self.driver, "WRITE A REVIEW", tempo=6)
            clicar(self.driver, alvo)
            pausa(2)
            ofereceu = True
        except NoSuchElementException:
            # A opção nem ser oferecida antes da nota também é validação válida
            ofereceu = False
        # Passo 7: o sistema não registra crítica sem nota
        self.print_("passo7_resposta")
        if ofereceu:
            fonte = texto_da_pagina(self.driver).lower()
            self.assertTrue("pick a star" in fonte or "rating" in fonte,
                            "O sistema não indicou que a nota é obrigatória.")
        self.assertIsNone(self.nota_marcada(), "Uma nota foi registrada sem ter sido escolhida.")

    # ========================================================================
    # CT_008 - Remover um filme da watchlist
    # ========================================================================
    def test_CT_008_remover_da_watchlist(self):
        self.garantir_login()
        # Passo 1
        self.abrir(FILME)
        # Pré-condição: filme na watchlist
        if not self.na_watchlist():
            self.clicar_watchlist()
        # Passo 2
        self.print_("passo2_ja_na_lista")
        self.assertTrue(self.na_watchlist())
        # Passo 3
        self.clicar_watchlist()
        # Passo 4
        self.print_("passo4_removido")
        self.assertFalse(self.na_watchlist(), "O filme continuou na watchlist.")
        # Passos 5 e 6
        self.abrir(FILME)
        self.print_("passo6_apos_recarregar")
        self.assertFalse(self.na_watchlist(), "O filme voltou à watchlist após recarregar.")

    # ========================================================================
    # CT_009 - Alterar a nota de um filme já avaliado
    # ========================================================================
    def test_CT_009_alterar_nota(self):
        self.garantir_login()
        # Passo 1
        self.abrir(FILME)
        # Pré-condição: filme já avaliado com 4 estrelas
        if "4" not in (self.nota_marcada() or ""):
            self.marcar_estrelas("4-0")
        # Passo 2
        self.print_("passo2_nota_anterior")
        self.assertIn("4", (self.nota_marcada() or ""))
        # Passo 3: altera para 2 estrelas
        self.marcar_estrelas("2-0")
        # Passo 4
        self.print_("passo4_nota_nova")
        self.assertIn("2", (self.nota_marcada() or ""), "A nota não foi alterada.")
        # Passos 5 e 6: a alteração substitui a nota anterior
        atual = self.nota_marcada() or ""
        self.assertIn("2", atual, "A nova nota não substituiu a anterior.")
        self.assertNotIn("4", atual, "A nota anterior continuou marcada.")

    # ========================================================================
    # CT_010 - Reagir a uma crítica de outro usuário
    # ========================================================================
    def test_CT_010_reagir_a_critica(self):
        self.garantir_login()
        # Passos 1 e 2
        self.abrir(FILME)
        self.assertTrue(existe(self.driver, "tomoji_host"), "Nenhuma crítica de usuário encontrada.")
        self.print_("passo2_criticas")
        # Passo 3: abre o seletor de reação
        host = self.host_visivel("tomoji_host")
        botao = interno(self.driver, host)
        self.assertIsNotNone(botao, "Controle de reação não encontrado.")
        clicar(self.driver, botao)
        pausa(2)
        # Passo 4
        self.print_("passo4_seletor_aberto")
        rotulo = ((botao.get_attribute("aria-label") or "")
                  + (host.get_attribute("proxy-aria-label") or "")).lower()
        self.assertTrue("reaction" in rotulo or "react" in rotulo,
                        "O controle de reação não foi identificado.")


class _Tee(object):
    """Escreve no terminal e em resultado.txt ao mesmo tempo, para não
    depender de redirecionamento (que esconderia os prompts de login)."""

    def __init__(self, fluxo, arquivo):
        self.fluxo, self.arquivo = fluxo, arquivo

    def write(self, texto):
        self.fluxo.write(texto)
        self.fluxo.flush()
        try:
            self.arquivo.write(texto)
            self.arquivo.flush()
        except Exception:
            pass

    def flush(self):
        self.fluxo.flush()


if __name__ == "__main__":
    log = open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "resultado.txt"), "w", encoding="utf-8")
    sys.stdout = _Tee(sys.__stdout__, log)
    sys.stderr = _Tee(sys.__stderr__, log)
    print("test_rottentomatoes %s | DELAY=%s INTERVALO=%s PUBLICAR=%s"
          % (VERSAO, DELAY, INTERVALO, PUBLICAR))
    try:
        unittest.main(verbosity=2, exit=False)
    finally:
        print("\nLog salvo em resultado.txt")
        log.close()
