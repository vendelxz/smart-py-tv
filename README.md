# smart-py-tv

Controle remoto virtual para TVs LG webOS, de uso pessoal. O celular abre uma página servida por um backend em Python no PC de casa, e o backend fala com a TV pela rede local.

## Como funciona

```
Celular (PWA)  --HTTP/WebSocket-->  Backend no PC (FastAPI)  --WebSocket-->  TV LG webOS
```

- O backend roda no PC, na mesma rede da TV, e serve o front pronto em `http://IP-do-PC:8000`.
- No celular, a página pode ser adicionada à tela inicial e abre como um app (PWA).
- Comandos (setas, OK, voltar, início, volume, mudo, energia) vão pelo WebSocket `/ws`. O backend responde com o estado da TV em tempo real.
- O cadastro de TVs usa a API REST `/api/tvs`: busca na rede (SSDP), cadastro por IP, pareamento e remoção.
- No primeiro uso a TV mostra um pedido de pareamento. A chave gerada fica em `backend/data/config.json` e não vai para o git.
- O backend reconecta sozinho quando a TV desliga ou sai da rede.

Limitação conhecida: o Wake-on-LAN não liga todos os modelos. Se a TV não ligar pelo app, use o botão físico; depois disso o controle funciona normalmente.

## Requisitos

- Python 3.12 ou mais novo
- Node.js 24 e npm
- PC e TV na mesma rede local

No Windows, rode o backend com Python direto (ou com docker-ce dentro do WSL2 em modo `mirrored`). WSL2 em modo NAT e Docker Desktop impedem a busca da TV e o Wake-on-LAN.

## Rodando localmente

### 1. Backend

```
cd backend
python -m venv .venv
.venv\Scripts\activate        # Windows
source .venv/bin/activate     # Linux e macOS
pip install -e ".[dev]"
```

### 2. Front

```
cd frontend
npm install
npm run build
```

O build vai para `backend/app/static` e passa a ser servido pelo backend.

### 3. Subir

Dentro de `backend/`, com o venv ativo:

```
python -m app
```

O servidor sobe em `0.0.0.0:8000`. No celular, conectado ao mesmo Wi-Fi, abra `http://IP-do-PC:8000`. Se o firewall perguntar, libere o Python só para redes privadas.

### 4. Cadastrar a TV

Com a TV ligada, abra a página, toque em "Buscar TVs" e depois em "Parear". Aceite o pedido na tela da TV com o controle físico.

Também dá para parear e testar pelo terminal:

```
python scripts/validate_tv.py IP-DA-TV
```

### Launcher para Windows

Janela que inicia e para o servidor sem terminal, mostra o estado da TV e os logs. Dentro de `launcher/`:

```
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
pyinstaller --noconfirm --onefile --windowed --name "Controle da TV" --collect-data customtkinter main.py
```

O executável sai em `launcher/dist/Controle da TV.exe` e pode ser copiado para a área de trabalho. Ele não é independente: usa o venv do backend (passo 1) e, se o build do front não existir, o Node. Na primeira vez, confira a pasta do backend na janela. Fechar a janela também para o servidor.

### Desenvolvimento do front

```
cd frontend
npm run dev
```

O Vite sobe em `0.0.0.0:5173` e repassa `/api` e `/ws` para o backend na porta 8000, que precisa estar rodando.

### Variáveis de ambiente

| Variável | Padrão | Uso |
|---|---|---|
| `SMART_TV_HOST` | `0.0.0.0` | Endereço do servidor |
| `SMART_TV_PORT` | `8000` | Porta do servidor |
| `SMART_TV_CONFIG` | `backend/data/config.json` | Arquivo com as TVs cadastradas |
| `SMART_TV_LOG_LEVEL` | `INFO` | Nível de log |

### Testes e qualidade

Backend, dentro de `backend/`:

```
pytest
ruff check . && ruff format --check . && mypy
```

Front, dentro de `frontend/`:

```
npm test
npm run lint && npm run format:check
```

Launcher, dentro de `launcher/`:

```
pytest
ruff check . && ruff format --check . && mypy
```

## Estrutura

```
backend/
    app/
        domain/      contrato TVControllerInterface, modelos e erros (sem dependências externas)
        adapters/    LGWebOSAdapter (único lugar que usa aiowebostv), busca SSDP e controlador falso para testes
        services/    TVManager (conexão, reconexão e estado) e persistência do config.json
        api/         WebSocket /ws e REST /api/tvs
        static/      build do front (gerado, fora do git)
        main.py      criação do app FastAPI
    scripts/         validate_tv.py (parear e testar) e watch_tvs.py (acompanhar estado)
    tests/
frontend/
    src/
        types/       protocol.ts, espelho das mensagens do backend
        services/    tvSocket.ts (WebSocket) e tvApi.ts (REST)
        hooks/       useTVRemote, useTVSetup e useHoldRepeat
        components/  D-pad, volume, mudo, energia, escolha de TV e avisos
        pages/       RemotePage (controle) e SetupPage (cadastro de TVs)
    public/          manifest e ícones do PWA
launcher/            janela para Windows (CustomTkinter) que inicia e para o servidor
```

### Stack

- Backend: Python, FastAPI, uvicorn e [aiowebostv](https://github.com/home-assistant-libs/aiowebostv)
- Front: React, TypeScript, Vite e Bootstrap 5 em tema escuro
- Testes: pytest e Vitest

## Segurança

O app não tem autenticação: foi feito para a rede de casa. Não exponha a porta do backend na internet.

## Licença

[Apache 2.0](LICENSE)

## Autor

[vendelxz](https://github.com/vendelxz)
