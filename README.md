cd ~/chat-server
source venv/bin/activate
export DB_PATH="/home/khadija/chat-server/data/chat.db"
export CERT_PATH="/home/khadija/chat-server/certs/server.crt"
export KEY_PATH="/home/khadija/chat-server/certs/server.key"
export COOKIE_SECURE="1"
cd src
python3 web_chat.py