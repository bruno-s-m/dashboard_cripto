from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

app = FastAPI()

# Configura os diretórios para arquivos estáticos (CSS) e templates (HTML)
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# Rota para a PÁGINA 1: Dashboard Principal
@app.get("/", response_class=HTMLResponse)
async def get_dashboard(request: Request):
    # Por enquanto, apenas renderiza o HTML, sem passar dados do banco
    return templates.TemplateResponse("dashboard.html", {"request": request})

# Rota para a PÁGINA 2: Lista de Moedas
@app.get("/lista-moedas", response_class=HTMLResponse)
async def get_lista_moedas(request: Request):
    # Por enquanto, apenas renderiza o HTML, sem passar dados do banco
    return templates.TemplateResponse("lista_moedas.html", {"request": request})