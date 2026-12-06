import os
import re
import time

from playwright.sync_api import Page, expect

BASE_URL = os.environ.get("BASE_URL", "http://localhost:8080")

EMAIL_BASE = f"test_{int(time.time())}"
COMPTEUR = 0
MOT_DE_PASSE = "secret123"


def email_unique():
    global COMPTEUR
    COMPTEUR += 1
    return f"{EMAIL_BASE}_{COMPTEUR}@urca.fr"


def inscrire(page: Page, email: str):
    page.goto(f"{BASE_URL}/inscription")
    page.fill('input[name="prenom"]', "Test")
    page.fill('input[name="nom"]', "Covoit")
    page.fill('input[name="email"]', email)
    page.fill('input[name="telephone"]', "0612345678")
    page.fill('input[name="motDePasse"]', MOT_DE_PASSE)
    page.fill("#confirmPwd", MOT_DE_PASSE)
    page.click('button[type="submit"]')
    expect(page).to_have_url(re.compile(r"/connexion"))


def connecter(page: Page, email: str):
    page.goto(f"{BASE_URL}/connexion")
    page.fill('input[name="username"]', email)
    page.fill('input[name="password"]', MOT_DE_PASSE)
    page.click('button[type="submit"]')
    expect(page).to_have_url(re.compile(r"/dashboard"))


def test_accueil_s_affiche(page: Page):
    page.goto(f"{BASE_URL}/")
    expect(page).to_have_title(re.compile("CovoURCA"))


def test_inscription_redirige_vers_connexion(page: Page):
    inscrire(page, email_unique())


def test_connexion_redirige_vers_dashboard(page: Page):
    email = email_unique()
    inscrire(page, email)
    connecter(page, email)


def test_deconnexion_redirige_vers_connexion(page: Page):
    email = email_unique()
    inscrire(page, email)
    connecter(page, email)
    page.click(".btn-logout")
    expect(page).to_have_url(re.compile(r"/connexion"))


def test_dashboard_sans_connexion_redirige_vers_connexion(page: Page):
    page.goto(f"{BASE_URL}/dashboard")
    expect(page).to_have_url(re.compile(r"/connexion"))
