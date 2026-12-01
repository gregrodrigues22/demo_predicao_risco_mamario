# Deploy na vm-apps-sp (Docker + Caddy)

O app roda na VM compartilhada `vm-apps-sp` (Google Cloud, projeto `escolap2p`, São Paulo, IP 34.151.222.244), no mesmo padrão dos outros apps de lá:

- o **Caddy do sistema** (`/etc/caddy/Caddyfile`) faz o HTTPS e encaminha para o app;
- o app roda em **Docker**, publicado só no loopback, em `127.0.0.1:3021`;
- o código fica em `~/app/demo_predicao_risco_mamario`, e o compose em `deploy/docker-compose.yml`.

Deploy e qualquer mudança em produção são sempre do Greg, ou com o ok dele.

## Como a imagem funciona

O `Dockerfile` tem dois estágios. O primeiro instala o Reflex, baixa Bun/Node e compila o frontend (`reflex export --frontend-only`). O segundo tem só Python, o app, o modelo e os arquivos estáticos já compilados: o backend (Granian) serve frontend, API e WebSocket na porta 8000 do contêiner, sem Node rodando. O compose publica essa porta em `127.0.0.1:3021`.

O frontend é compilado com `REFLEX_API_URL=http://localhost:3021`. No navegador, o Reflex troca `localhost` pelo domínio da página e, quando a página está em HTTPS, passa a usar `https`/`wss` e descarta a porta. Por isso a mesma imagem funciona no túnel SSH (`http://localhost:3021`) e no domínio (`https://app-predicaolesaomamaria...`), sem recompilar.

Duas variáveis internas do Reflex 0.11 ficam no `Dockerfile`: `__REFLEX_SKIP_COMPILE=true` (não recompila as páginas ao subir) e `__REFLEX_MOUNT_FRONTEND_COMPILED_APP=true` (o backend serve o frontend compilado). O Reflex está fixado em `requirements.txt`; **ao atualizá-lo, conferir se esses nomes continuam valendo** (sintoma de que mudaram: `/ping` responde, mas `/` dá 404 ou o contêiner tenta gravar em `.web/styles`).

Restrições do contêiner (`deploy/docker-compose.yml`): usuário sem privilégios (uid 10001), disco somente leitura, `cap_drop: ALL`, `no-new-privileges`, teto de memória de 768 MB e rotação de log. Graváveis, em memória: `/tmp`, `/app/.states` (estado das sessões) e `/app/.web/backend` (marcador de páginas do Reflex). Um worker só, porque sem Redis o estado das sessões fica no processo.

Testado localmente com o mesmo compose: saudável em cerca de 20 s, `/ping` responde `"pong"`, predição na tela igual ao núcleo (48,7% para mulher de 50 anos sem fatores; 44,3% com história familiar de câncer de mama), página de explicação e aviso fixo presentes, sem erros no console. Memória: cerca de 245 MB parado e com 15 sessões simultâneas.

## Roteiro (um passo por vez)

Os comandos rodam no terminal da VM aberto pelo botão **SSH** do console do Google Cloud, salvo onde indicado.

### 1. Clonar o repositório

O repositório é público, então o clone por HTTPS não precisa de chave nenhuma. Não usar a chave pessoal `id_github_heor` da VM.

```bash
mkdir -p ~/app && git clone https://github.com/gregrodrigues22/demo_predicao_risco_mamario.git ~/app/demo_predicao_risco_mamario
```
Saída esperada: `Cloning into ...` e `done`. Para atualizar depois: `git -C ~/app/demo_predicao_risco_mamario pull`.

> Se o repositório virar privado: gerar uma deploy key só dele, somente leitura (`ssh-keygen -t ed25519 -f ~/.ssh/deploy_mamario -N ""`, cadastrar a `.pub` em Settings > Deploy keys do repo, `Host github-mamario` no `~/.ssh/config` com `IdentityFile ~/.ssh/deploy_mamario`) e clonar com `git@github-mamario:gregrodrigues22/demo_predicao_risco_mamario.git`.

### 2. Conferir a porta e a memória livre

```bash
ss -ltnp | grep -E ':3021\b' || echo "porta 3021 livre"; free -m
```
Saída esperada: `porta 3021 livre` e a tabela de memória (a coluna `available` precisa ter folga para os 768 MB do teto).

### 3. Construir e subir

```bash
cd ~/app/demo_predicao_risco_mamario/deploy && docker compose up -d --build
```
A primeira construção leva alguns minutos (baixa Python, Bun e os pacotes do frontend). Saída esperada no fim: `Container risco-mamario-app-1 Started`. O compose tem `name: risco-mamario`: sem isso, o projeto herdaria o nome da pasta (`deploy`), igual ao do app de diagnóstico, e o `up` substituiria o contêiner `deploy-app-1` dele.

### 4. Saúde e memória

```bash
sleep 30; curl -s http://127.0.0.1:3021/ping; echo; docker ps --filter name=risco-mamario --format '{{.Status}}'; docker stats --no-stream risco-mamario-app-1
```
Saída esperada: `"pong"`, `Up ... (healthy)` e uso de memória perto de 250 MiB / 768 MiB.

Se algo falhar: `docker compose logs --tail 50`.

### 5. (Opcional) Ver a tela antes de trocar o DNS

No Git Bash do computador, com o `gcloud` instalado e logado:

```bash
gcloud compute ssh vm-apps-sp --project escolap2p --zone ZONA_DA_VM -- -L 3021:127.0.0.1:3021
```
Com essa janela aberta, abrir `http://localhost:3021` no navegador. Mulher de 50 anos sem fatores deve dar 48,7%.

### 6. (Feito junto com o passo 8) TTL do registro A

O registro tinha TTL de 14400 s (4 h). Em vez de baixar o TTL e esperar 4 h, o IP e o TTL (300 s) foram trocados na mesma edição, no passo 8: quem tinha o endereço antigo em cache seguiu indo para Iowa (ainda ligada) por até 4 h, e quem consultou depois já recebeu o IP novo com TTL curto, o que deixa um rollback valendo em 5 minutos.

### 7. Acrescentar o bloco no Caddy

Copiar o bloco de `deploy/Caddyfile.host.exemplo` para o fim do `/etc/caddy/Caddyfile`:

```bash
sudo cp /etc/caddy/Caddyfile /etc/caddy/Caddyfile.bak-$(date +%F) && sed -n '/^app-predicaolesaomamaria/,$p' ~/app/demo_predicao_risco_mamario/deploy/Caddyfile.host.exemplo | sudo tee -a /etc/caddy/Caddyfile >/dev/null
```
Depois validar e recarregar:
```bash
sudo caddy validate --config /etc/caddy/Caddyfile && sudo systemctl reload caddy
```
Saída esperada: `Valid configuration`. O reload não afeta os outros apps. Enquanto o DNS ainda aponta para a VM de Iowa, o Caddy tenta o certificado, o Let's Encrypt vê o IP antigo e recusa (`34.44.69.13: ... unauthorized`); isso é esperado, o Caddy tenta de novo sozinho a cada poucos minutos e resolve depois do passo 8.

Se o app for embutido em iframe no site da P2P, trocar `X-Frame-Options DENY` por uma política `Content-Security-Policy frame-ancestors` com o domínio do site.

### 8. Virar o DNS

No painel de DNS (editor de zona do `patients2python.com.br`), editar só a linha `app-predicaolesaomamaria`: TTL `300` e endereço `34.151.222.244`. Conferir na VM (sem depender do `dig`, que pode não estar instalado):

```bash
curl -s "https://dns.google/resolve?name=app-predicaolesaomamaria.patients2python.com.br&type=A" | grep -o '"TTL":[0-9]*,"data":"[^"]*"'
```
Saída esperada: `"data":"34.151.222.244"`. Depois, certificado e HTTPS:
```bash
curl -sS -o /dev/null -w "%{http_code} %{ssl_verify_result}\n" --resolve app-predicaolesaomamaria.patients2python.com.br:443:127.0.0.1 https://app-predicaolesaomamaria.patients2python.com.br/ ; sudo journalctl -u caddy --since "-5min" --no-pager | grep -iE "obtained|error" | tail -4
```
Saída esperada: `200 0` e `certificate obtained successfully` (de 1 a 3 minutos depois da troca; para forçar nova tentativa, `sudo systemctl reload caddy`). Então abrir `https://app-predicaolesaomamaria.patients2python.com.br`, conferir a predição (48,7%) e marcar "História familiar de CA de mama" (44,3% na hora; se não mudar, o WebSocket não passou).

Feito em 2026-12-01: DNS trocado às 12h42 (horário de Brasília), certificado emitido às 12h44, conferido no navegador pelo Greg.

### 9. App antigo em Iowa

Decisão do Greg (2026-12-01): o `streamlit-mamario` continua ligado na VM de Iowa `instance-20250820-172849`. A VM inteira será desligada quando todos os apps tiverem migrado para a vm-apps-sp. Até lá, não mexer em nada nela.

## Volta (rollback)

1. No DNS, apontar o registro A de volta para a VM de Iowa (`34.44.69.13`). Com o TTL em 300 s, vale em cerca de 5 minutos.
2. Se o serviço antigo já tiver sido desligado: na VM de Iowa, `sudo systemctl enable --now streamlit-mamario`.
3. Na vm-apps-sp, se quiser liberar memória: `cd ~/app/demo_predicao_risco_mamario/deploy && docker compose down`.

## Atualizar o app

```bash
cd ~/app/demo_predicao_risco_mamario && git pull && cd deploy && docker compose up -d --build
```
O contêiner antigo só é trocado quando a imagem nova termina de construir; a troca leva cerca de 20 s, e as sessões abertas reconectam sozinhas.
