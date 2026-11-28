# -*- coding: utf-8 -*-
"""
Lista os elementos de uma página, para escolher os seletores dos testes.

Uso:
    python inspecionar.py https://www.themoviedb.org/movie/496243

Gera o arquivo elementos.txt na mesma pasta.
"""
import io
import os
import sys
import time

from selenium import webdriver
from selenium.webdriver.chrome.options import Options

URL = sys.argv[1] if len(sys.argv) > 1 else "https://www.themoviedb.org/movie/496243"
PERFIL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "perfil-inspecao")
SAIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "elementos.txt")

JS = r"""
function resumo(el) {
  var txt = (el.innerText || el.value || "").trim().replace(/\s+/g, " ").slice(0, 60);
  var attrs = [];
  ["id", "name", "type", "placeholder", "href", "title", "aria-label"].forEach(function (a) {
    var v = el.getAttribute(a);
    if (v) attrs.push(a + '="' + v.slice(0, 70) + '"');
  });
  for (var i = 0; i < el.attributes.length; i++) {
    var a = el.attributes[i];
    if (a.name.indexOf("data-") === 0) attrs.push(a.name + '="' + a.value.slice(0, 50) + '"');
  }
  return {
    tag: el.tagName.toLowerCase(),
    cls: (el.className && el.className.toString ? el.className.toString() : "").slice(0, 90),
    attrs: attrs.join(" "),
    txt: txt
  };
}
var vistos = [], saida = [];
var simples = ["INPUT", "BUTTON", "A", "SELECT", "TEXTAREA", "LI"];

// Percorre o DOM entrando tambem nos shadow roots dos componentes web.
function coletar(raiz, nivel) {
  if (nivel > 12) return;
  var todos;
  try { todos = raiz.querySelectorAll("*"); } catch (e) { return; }
  for (var i = 0; i < todos.length; i++) {
    var el = todos[i], tag = el.tagName;
    var interessa = simples.indexOf(tag) >= 0
      || tag.indexOf("-") > 0                     // elemento customizado (ex.: rt-button)
      || el.hasAttribute("data-qa")
      || el.getAttribute("role") === "button";
    if (interessa) {
      var r = el.getBoundingClientRect();
      if (!(r.width === 0 && r.height === 0 && tag !== "INPUT")) {
        var r2 = resumo(el);
        r2.sombra = nivel > 0;
        var chave = r2.tag + r2.cls + r2.attrs + r2.txt;
        if (vistos.indexOf(chave) < 0) { vistos.push(chave); saida.push(r2); }
      }
    }
    if (el.shadowRoot) coletar(el.shadowRoot, nivel + 1);
  }
}
coletar(document, 0);
return saida.slice(0, 500);
"""

def abrir_navegador(perfil):
    opcoes = Options()
    opcoes.add_argument("--user-data-dir=" + perfil)
    opcoes.add_argument("--window-size=1280,900")
    opcoes.add_argument("--lang=en-US")
    return webdriver.Chrome(options=opcoes)


try:
    driver = abrir_navegador(PERFIL)
except Exception:
    # Perfil em uso ou corrompido: usa um novo, para não travar a execução.
    PERFIL = PERFIL + "-" + time.strftime("%H%M%S")
    print("Perfil anterior indisponível. Usando um novo: %s" % os.path.basename(PERFIL))
    print("O login terá de ser feito novamente nesta janela.")
    driver = abrir_navegador(PERFIL)
driver.implicitly_wait(5)

driver.get(URL)
print("\nPágina aberta: %s" % URL)
print("Se precisar, faça login na janela e navegue até a tela que quer inspecionar.")
input("Quando a tela estiver pronta, aperte ENTER aqui... ")

JS_DESLOGADA = """
var el = document.querySelector('#masthead-show-login-btn, [data-qa="header:login-btn"]');
return !!(el && el.offsetParent !== null);
"""

while True:
    try:
        deslogada = driver.execute_script(JS_DESLOGADA)
    except Exception:
        deslogada = False
    if not deslogada:
        print("\nSituação: LOGADA.")
        break
    print("\nSituação: DESLOGADA. Esta janela (perfil 'perfil-inspecao') ainda mostra LOGIN/SIGNUP.")
    print("O login precisa ser feito NESTA janela, não no seu Chrome normal.")
    r = input("Logar aqui e apertar ENTER, ou digitar 'segue' para inspecionar assim mesmo: ")
    if r.strip().lower() == "segue":
        break

elementos = driver.execute_script(JS)
with io.open(SAIDA, "w", encoding="utf-8") as f:
    f.write("URL: %s\n" % driver.current_url)
    f.write("TITULO: %s\n" % driver.title)
    f.write("LOGADA: %s\n" % ("nao" if driver.execute_script(JS_DESLOGADA) else "sim"))
    f.write("=" * 70 + "\n")
    for e in elementos:
        marca = "[shadow] " if e.get("sombra") else ""
        linha = "%s<%s> class=%r %s | texto=%r" % (marca, e["tag"], e["cls"], e["attrs"], e["txt"])
        f.write(linha + "\n")

print("\n%d elementos salvos em: %s" % (len(elementos), SAIDA))
time.sleep(2)
driver.quit()
