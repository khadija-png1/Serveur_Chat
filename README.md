
# 🔐 CryptoPulse — Chat Sécurisé & Laboratoire Cryptographique

Application web de messagerie instantanée temps réel (**HTTPS / WSS**) conçue dans un cadre académique pour démontrer et comparer les mécanismes cryptographiques modernes (**TLS 1.3**, **AES-GCM**, **DES-LAB**) ainsi que les attaques actives sur le chiffré (*bit-flipping*).

---

## ✨ Fonctionnalités

- **Authentification sécurisée** : inscription, connexion, déconnexion avec hachage de mots de passe (`werkzeug.security`) et cookies de session `HttpOnly`, `SameSite=Lax`, `Secure`.
- **Messagerie temps réel (WebSockets sécurisés `WSS`)** : salon général (`ALL`) et messages privés (DM) persistés dans **SQLite**.
- **Chiffrement en transit (TLS 1.3)** : certificat serveur signé par une autorité racine interne (`Root-CA-Chat`) pour `chat-server.local`.
- **Laboratoire cryptographique interactif** :
  - Bascule en direct entre **`AES-GCM`** (AEAD, authentifié) et **`DES-LAB`** (historique, vulnérable).
  - Test de ***bit-flipping*** intégré : démontre le rejet (`InvalidTag`) en AES-GCM contre la malléabilité en DES-CBC.

> **Note de transparence architecturelle :** CryptoPulse assure le **chiffrement en transit (TLS/WSS)** et un **labo applicatif côté serveur** (`crypto_lab.py`). Ce n'est pas du E2EE strict (les messages sont traités et stockés côté serveur SQLite).

---

## 📁 Arborescence du projet

```text
Projet_Chat/
├── certs/                  # Certificats TLS (server.crt, server.key)
├── data/                   # Base SQLite (chat.db)
├── docs/                   # Documentation et supports de présentation
├── scripts/                # Scripts utilitaires
├── src/
│   ├── static/
│   │   ├── css/            # Feuilles de style
│   │   └── js/
│   │       └── app.js      # Logique client (Auth, WS, Labo Bit-Flip)
│   ├── templates/
│   │   └── index.html      # Interface web CryptoPulse
│   ├── auth.py             # Gestion des utilisateurs & hachage
│   ├── crypto_lab.py       # AES-GCM, DES-LAB & test bit-flipping
│   ├── db.py               # Initialisation & accès SQLite
│   └── web_chat.py         # Serveur Flask + WebSockets (HTTPS/WSS)
├── tests/                  # Tests
├── .env.example            # Exemple de variables d'environnement
├── .gitignore
├── README.md
└── requirements.txt        # Dépendances Python




🚀 Installation & Démarrage sur la VM Ubuntu
1. Préparer l'environnement virtuel (première fois)
cd ~/chat-server
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

2. Lancer le serveur CryptoPulse (démarrage courant)
cd ~/chat-server
source venv/bin/activate
export DB_PATH="/home/khadija/chat-server/data/chat.db"
export CERT_PATH="/home/khadija/chat-server/certs/server.crt"
export KEY_PATH="/home/khadija/chat-server/certs/server.key"
export COOKIE_SECURE="1"
cd src
python3 web_chat.py

🔄 Synchronisation Windows → VM (PowerShell)
# Envoyer app.js après modification
scp -O "D:\Projet_Chat\src\static\js\app.js" khadija@192.168.111.160:~/chat-server/src/static/js/app.js

# Envoyer web_chat.py après modification
scp -O "D:\Projet_Chat\src\web_chat.py" khadija@192.168.111.160:~/chat-server/src/web_chat.py

Configuration du nom de domaine local (Windows Admin)
Add-Content -Path "C:\Windows\System32\drivers\etc\hosts" -Value "`n192.168.111.160 chat-server.local"

🔍 Vérifications & Commandes de Démo
1. Vérifier la négociation TLS et la suite cryptographique (PowerShell)
openssl s_client -connect 192.168.111.160:8444 -servername chat-server.local -brief