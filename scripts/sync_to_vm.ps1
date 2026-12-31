ssh khadija@192.168.111.160 "mkdir -p ~/chat-server/src/templates ~/chat-server/src/static/css ~/chat-server/src/static/js ~/chat-server/data ~/chat-server/certs"
scp .\src\*.py khadija@192.168.111.160:~/chat-server/src/
scp .\src\templates\index.html khadija@192.168.111.160:~/chat-server/src/templates/
scp .\src\static\css\app.css khadija@192.168.111.160:~/chat-server/src/static/css/
scp .\src\static\js\app.js khadija@192.168.111.160:~/chat-server/src/static/js/
