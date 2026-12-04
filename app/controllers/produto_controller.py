# controllers/produto_controller.py — CRUD produtos AAPM 
import math
import os
import shutil
from fastapi import APIRouter, Depends, Request, Form, UploadFile, File, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.produto import Produto
from app.models.categoria import Categoria
from app.models.movimentacao import Movimentacao  # Importado para remover histórico de movimentações
from app.auth import get_usuario_logado, get_admin

router = APIRouter(prefix="/produtos", tags=["Produtos"])

templates = Jinja2Templates(directory="app/templates")

# Pasta onde as imagens serão salvas dentro de /static
UPLOAD_DIR = "app/static/uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)  # cria a pasta se não existir


def gerar_intervalo_paginas(pagina: int, total_paginas: int, limite: int = 2):
    pagina = max(1, int(pagina) if pagina else 1)
    total_paginas = max(1, int(total_paginas) if total_paginas else 1)

    if total_paginas <= 1:
        return [1]

    paginas = set()
    paginas.add(1)
    paginas.add(total_paginas)

    for i in range(max(1, pagina - limite), min(total_paginas, pagina + limite) + 1):
        paginas.add(i)

    resultado = sorted(list(paginas))

    intervalo_com_dots = []
    prev = None
    for p in resultado:
        if prev is not None:
            if p - prev == 2:
                intervalo_com_dots.append(prev + 1)
            elif p - prev > 2:
                intervalo_com_dots.append("...")
        intervalo_com_dots.append(p)
        prev = p

    return intervalo_com_dots



# ============================================================
# LISTAGEM
# ============================================================

@router.get("/")
def listar_produtos(
    request: Request,
    busca: str = "",
    categoria_id: str = "0",
    db: Session = Depends(get_db),
    usuario = Depends(get_usuario_logado),
    pagina: int = 1,
    por_pagina: int = 10,
):

    # Corrige categoria_id quando vier vazio pela URL
    try:
        categoria_id = int(categoria_id) if categoria_id else 0
    except (ValueError, TypeError):
        categoria_id = 0

    query = db.query(Produto).filter(Produto.ativo == True)

    if busca:
        query = query.filter(Produto.nome.ilike(f"%{busca}%"))

    if categoria_id:
        query = query.filter(Produto.categoria_id == categoria_id)

    query = query.order_by(Produto.nome)

    total_produtos = query.count()

    pagina = max(pagina, 1)
    por_pagina = max(por_pagina, 1)

    total_paginas = math.ceil(total_produtos / por_pagina) if total_produtos else 1

    offset = (pagina - 1) * por_pagina

    produtos = query.offset(offset).limit(por_pagina).all()
    categorias  = db.query(Categoria).filter(Categoria.ativo == True).all()

    # Gera o intervalo com números e '...'
    intervalo_paginas = gerar_intervalo_paginas(pagina, total_paginas)

    return templates.TemplateResponse(
        request,
        "produtos/index.html",
        {
            "request":      request,
            "usuario":      usuario,
            "produtos":     produtos,
            "categorias":   categorias,
            "busca":        busca,
            "categoria_id": categoria_id,
            
            "pagina":       pagina,
            "por_pagina":   por_pagina,
            "total_paginas": total_paginas,
            "total_produtos": total_produtos,
            "intervalo_paginas": intervalo_paginas
        }
    )


# ============================================================
# CADASTRO
# ============================================================

@router.get("/novo")
def form_novo_produto(
    request: Request,
    db: Session = Depends(get_db),
    admin = Depends(get_admin)
):
    categorias = db.query(Categoria).filter(Categoria.ativo == True).all()

    return templates.TemplateResponse(
        request,
        "produtos/novo.html",
        {
            "request":    request,
            "usuario":    admin,
            "editando":   None,
            "categorias": categorias
        }
    )


@router.post("/novo")
async def criar_produto(
    request: Request,
    nome: str          = Form(...),
    preco: float       = Form(...),
    estoque_atual: int = Form(...),
    categoria_id: int  = Form(0),   # 0 = sem categoria
    imagem: UploadFile = File(None), # None = campo opcional
    db: Session        = Depends(get_db),
    admin              = Depends(get_admin)
):
    categorias = db.query(Categoria).filter(Categoria.ativo == True).all()

    # Verifica duplicidade de nome
    if db.query(Produto).filter(Produto.nome.ilike(nome)).first():
        return templates.TemplateResponse(
            request,
            "produtos/novo.html",
            {
                "request":    request,
                "usuario":    admin,
                "editando":   None,
                "categorias": categorias,
                "erro":       "Já existe um produto com este nome.",
                "valores":    {"nome": nome, "preco": preco,
                               "estoque_atual": estoque_atual,
                               "categoria_id": categoria_id}
            },
            status_code=400
        )

    # Processa o upload da imagem
    imagem_path = await _salvar_imagem(imagem)

    produto = Produto(
        nome          = nome,
        preco         = preco,
        estoque_atual = estoque_atual,
        categoria_id  = categoria_id or None,  # 0 vira NULL no banco
        imagem_path   = imagem_path,
    )

    db.add(produto)
    db.commit()

    return RedirectResponse(url="/produtos?criado=ok", status_code=302)


# ============================================================
# DETALHE
# ============================================================

@router.get("/{produto_id}")
def detalhe_produto(
    produto_id: int,
    request: Request,
    editado: str = "",  # Captura o parâmetro ?editado=ok da URL
    db: Session = Depends(get_db),
    usuario = Depends(get_usuario_logado)
):
    produto = db.query(Produto).filter(
        Produto.id == produto_id,
        Produto.ativo == True
    ).first()

    if not produto:
        return RedirectResponse(url="/produtos", status_code=302)

    return templates.TemplateResponse(
        request,
        "produtos/detalhe.html",
        {
            "request": request, 
            "usuario": usuario, 
            "produto": produto,
            "editado": editado
        }
    )


# ============================================================
# EDIÇÃO
# ============================================================

@router.get("/{produto_id}/editar")
def form_editar_produto(
    produto_id: int,
    request: Request,
    db: Session = Depends(get_db),
    admin = Depends(get_admin)
):
    editando   = db.query(Produto).filter(Produto.id == produto_id).first()
    categorias = db.query(Categoria).filter(Categoria.ativo == True).all()

    if not editando:
        return RedirectResponse(url="/produtos", status_code=302)

    return templates.TemplateResponse(
        request,
        "produtos/editar.html",
        {
            "request":    request,
            "usuario":    admin,
            "editando":   editando,
            "categorias": categorias
        }
    )


@router.post("/{produto_id}/editar")
async def editar_produto(
    produto_id: int,
    request: Request,
    nome: str          = Form(...),
    preco: float       = Form(...),
    estoque_atual: int = Form(...),
    categoria_id: int  = Form(0),
    imagem: UploadFile = File(None),
    db: Session        = Depends(get_db),
    admin              = Depends(get_admin)
):
    editando   = db.query(Produto).filter(Produto.id == produto_id).first()
    categorias = db.query(Categoria).filter(Categoria.ativo == True).all()

    if not editando:
        return RedirectResponse(url="/produtos", status_code=302)

    # Verifica conflito de nome com outro produto
    conflito = db.query(Produto).filter(
        Produto.nome.ilike(nome),
        Produto.id != produto_id
    ).first()

    if conflito:
        return templates.TemplateResponse(
            request,
            "produtos/editar.html",
            {
                "request":    request,
                "usuario":    admin,
                "editando":   editando,
                "categorias": categorias,
                "erro":       "Já existe outro produto com este nome.",
            },
            status_code=400
        )

    # Processa nova imagem — só substitui se um arquivo foi enviado
    nova_imagem_path = await _salvar_imagem(imagem)
    if nova_imagem_path:
        # Remove a imagem antiga do disco para não acumular arquivos
        _remover_imagem(editando.imagem_path)
        editando.imagem_path = nova_imagem_path

    editando.nome          = nome
    editando.preco         = preco
    editando.estoque_atual = estoque_atual
    editando.categoria_id  = categoria_id or None

    db.commit()

    return RedirectResponse(url=f"/produtos/{produto_id}?editado=ok", status_code=302)


# ============================================================
# EXCLUSÃO FÍSICA E DESATIVAÇÃO
# ============================================================

@router.get("/{produto_id}/deletar")
def deletar_produto(
    produto_id: int,
    db: Session = Depends(get_db),
    admin = Depends(get_admin)
):
    """Remove permanentemente o produto do banco e apaga a imagem associada."""
    produto = db.query(Produto).filter(Produto.id == produto_id).first()

    if produto:
        # 1. Remove primeiro todas as movimentações associadas a este produto
        # Evita a violação da restrição NOT NULL em movimentacoes.produto_id
        db.query(Movimentacao).filter(Movimentacao.produto_id == produto_id).delete(synchronize_session=False)

        # 2. Remove a imagem física da pasta uploads se existir
        _remover_imagem(produto.imagem_path)
        
        # 3. Apaga o registro do produto
        db.delete(produto)
        db.commit()

    return RedirectResponse(url="/produtos?deletado=ok", status_code=302)


@router.post("/{produto_id}/desativar")
def desativar_produto(
    produto_id: int,
    db: Session = Depends(get_db),
    admin = Depends(get_admin)
):
    """Inativa o produto sem remover do banco (Exclusão Lógica)."""
    produto = db.query(Produto).filter(Produto.id == produto_id).first()

    if produto:
        produto.ativo = False
        db.commit()

    return RedirectResponse(url="/produtos?desativado=ok", status_code=302)


# ============================================================
# FUNÇÕES AUXILIARES DE IMAGEM
# ============================================================

async def _salvar_imagem(imagem: UploadFile | None) -> str | None:
    """
    Salva o arquivo enviado em /static/uploads/ e retorna
    o path relativo para guardar no banco.
    """
    if not imagem or not imagem.filename:
        return None

    extensoes_permitidas = {".jpg", ".jpeg", ".png", ".webp"}
    _, ext = os.path.splitext(imagem.filename.lower())

    if ext not in extensoes_permitidas:
        return None

    nome_arquivo = f"{imagem.filename}"
    caminho_completo = os.path.join(UPLOAD_DIR, nome_arquivo)

    with open(caminho_completo, "wb") as buffer:
        shutil.copyfileobj(imagem.file, buffer)

    return f"uploads/{nome_arquivo}"


def _remover_imagem(imagem_path: str | None) -> None:
    """Remove o arquivo de imagem do disco se ele existir."""
    if not imagem_path:
        return

    caminho = os.path.join("app/static", imagem_path)

    if os.path.exists(caminho):
        os.remove(caminho)