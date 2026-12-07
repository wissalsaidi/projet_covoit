import os
import re
import uuid

from locust import HttpUser, LoadTestShape, between, task

MOT_DE_PASSE = "secret123"

# paliers d'utilisateurs, modifiables pour chercher la limite (ex : PALIERS=50,100,150)
PALIERS = [int(n) for n in os.environ.get("PALIERS", "10,25,50").split(",")]
DUREE_PALIER = int(os.environ.get("DUREE_PALIER", "20"))


def extraire_csrf(html):
    m = re.search(r'name="_csrf"[^>]*value="([^"]+)"', html)
    return m.group(1) if m else None


class CovoitUser(HttpUser):
    wait_time = between(1, 3)

    def on_start(self):
        reponse = self.client.get("/inscription")
        token = extraire_csrf(reponse.text)
        email = f"load_{uuid.uuid4().hex[:12]}@urca.fr"
        self.client.post("/inscription", data={
            "prenom": "Load",
            "nom": "Test",
            "email": email,
            "telephone": "0612345678",
            "motDePasse": MOT_DE_PASSE,
            "_csrf": token,
        })
        reponse = self.client.get("/connexion")
        token = extraire_csrf(reponse.text)
        with self.client.post("/connexion", data={
            "username": email,
            "password": MOT_DE_PASSE,
            "_csrf": token,
        }, catch_response=True) as reponse:
            if not reponse.url.endswith("/dashboard"):
                reponse.failure(f"Login echoue, url={reponse.url}")

    def get_verifie(self, url):
        with self.client.get(url, catch_response=True) as reponse:
            if "/connexion" in reponse.url:
                reponse.failure(f"Redirige vers /connexion, session perdue: {reponse.url}")

    @task(3)
    def accueil(self):
        self.client.get("/")

    @task(5)
    def dashboard(self):
        self.get_verifie("/dashboard")

    @task(2)
    def historique(self):
        self.get_verifie("/historique")

    @task(1)
    def profil(self):
        self.get_verifie("/profil")


class MonteeEnCharge(LoadTestShape):
    def tick(self):
        palier = int(self.get_run_time() // DUREE_PALIER)
        if palier >= len(PALIERS):
            return None
        return (PALIERS[palier], 5)
