# -*- coding: utf-8 -*-
"""
Verifica quais sites de filme permitem automação com Selenium.
Uso: python verificar_site.py
"""
import time

from selenium import webdriver
from selenium.webdriver.chrome.options import Options

SITES = [
    ("Letterboxd", "https://letterboxd.com/film/parasite-2019/"),
    ("Mubi", "https://mubi.com/en/films/parasite-2019"),
    ("Trakt", "https://trakt.tv/movies/parasite-2019"),
    ("Filmow", "https://filmow.com/parasita-t214215/"),
    ("TMDB", "https://www.themoviedb.org/movie/496243"),
    ("JustWatch", "https://www.justwatch.com/br/filme/parasita"),
    ("RottenTomatoes", "https://www.rottentomatoes.com/m/parasite_2019"),
]

MARCAS = ["just a moment", "attention required", "security check",
          "verify you are human", "verifying you are human",
          "challenges.cloudflare.com", "cf-challenge", "cf_chl",
          "access denied", "unusual traffic", "enable javascript and cookies"]


def bloqueios(driver):
    titulo = (driver.title or "").lower()
    fonte = driver.page_source.lower()
    return [m for m in MARCAS if m in titulo or m in fonte]


opcoes = Options()
opcoes.add_argument("--window-size=1280,900")
opcoes.add_argument("--lang=en-US")
driver = webdriver.Chrome(options=opcoes)
driver.implicitly_wait(5)

print("\n%-16s %-10s %s" % ("SITE", "RESULTADO", "DETALHE"))
print("-" * 70)
for nome, url in SITES:
    try:
        driver.get(url)
        time.sleep(6)
        marcas = bloqueios(driver)
        if marcas:
            print("%-16s %-10s %s" % (nome, "BLOQUEIA", ", ".join(marcas[:2])))
        else:
            print("%-16s %-10s %s" % (nome, "OK", (driver.title or "")[:42]))
    except Exception as e:
        print("%-16s %-10s %s" % (nome, "ERRO", str(e).splitlines()[0][:42]))
    time.sleep(3)

print("\nSites marcados como OK permitem a automação.")
time.sleep(3)
driver.quit()
