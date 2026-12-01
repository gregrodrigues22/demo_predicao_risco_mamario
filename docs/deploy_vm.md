# Deploy em VM (Linux)

Receita para trocar o `streamlit run app.py` da VM pelo app Reflex. O comando de produção (`reflex run --env prod --single-port`) foi testado localmente: página, navegação e predição funcionando numa porta só. As partes de systemd e nginx seguem a documentação dessas ferramentas e não foram testadas numa VM. Deploy é sempre do Greg.

## 1. Preparar (uma vez)
```bash
sudo apt-get update && sudo apt-get install -y python3-venv python3-pip unzip curl nginx
# usuário próprio, com pasta pessoal gravável (o Reflex guarda Node/Bun em ~/.local/share/reflex)
sudo useradd -r -m -d /home/reflex -s /bin/bash reflex
sudo git clone https://github.com/gregrodrigues22/demo_predicao_risco_mamario.git /opt/demo_predicao_risco_mamario
sudo chown -R reflex:reflex /opt/demo_predicao_risco_mamario
sudo -u reflex -H bash -c 'cd /opt/demo_predicao_risco_mamario && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt'
```

## 2. Testar à mão (como o usuário reflex)
```bash
sudo -u reflex -H bash -c 'cd /opt/demo_predicao_risco_mamario && .venv/bin/reflex run --env prod --single-port --frontend-port 8000'
# em outro terminal: curl -s localhost:8000/ping  ->  "pong"
```
A primeira execução baixa Node/Bun para a pasta do usuário `reflex` e gera o build de produção (aqui levou menos de 1 minuto; numa VM pequena pode demorar mais). Frontend, backend e WebSocket ficam todos na porta 8000.

## 3. Serviço systemd
`/etc/systemd/system/risco-mamario.service`:
```ini
[Unit]
Description=Demo Predição de Risco Mamário (Reflex)
After=network.target

[Service]
User=reflex
WorkingDirectory=/opt/demo_predicao_risco_mamario
Environment=PATH=/opt/demo_predicao_risco_mamario/.venv/bin:/usr/bin:/bin
Environment=HOME=/home/reflex
ExecStart=/opt/demo_predicao_risco_mamario/.venv/bin/reflex run --env prod --single-port --frontend-port 8000
Restart=always

[Install]
WantedBy=multi-user.target
```
```bash
sudo systemctl daemon-reload && sudo systemctl enable --now risco-mamario
sudo systemctl status risco-mamario
```

## 4. nginx (com WebSocket)
`/etc/nginx/sites-available/risco-mamario`:
```nginx
server {
    listen 80;
    server_name SEU_DOMINIO;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 86400;
    }
}
```
```bash
sudo ln -s /etc/nginx/sites-available/risco-mamario /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx
# HTTPS: sudo apt-get install -y certbot python3-certbot-nginx && sudo certbot --nginx -d SEU_DOMINIO
```
Sem as linhas `Upgrade`/`Connection`, a página abre mas o resultado não atualiza ao marcar fatores (o Reflex conversa com o backend por WebSocket).

## 5. Atualizar depois
```bash
cd /opt/demo_predicao_risco_mamario && sudo -u reflex git pull
sudo -u reflex .venv/bin/pip install -r requirements.txt
sudo systemctl restart risco-mamario
```

## Observações
- Memória (estimativa, não medida): o modelo ONNX tem 14,9 MB no disco e o build do frontend usa Node; eu partiria de 2 GB de RAM e reduziria se o monitoramento mostrar folga.
- Se a VM antiga for reaproveitada, pare o serviço do Streamlit antes de liberar a porta.
