import random
from datetime import datetime, timedelta
from sqlalchemy.orm import sessionmaker
from app.database import engine
from app.models.usuarios import Usuario
from app.models.produto import Produto
from app.models.cliente import Cliente
from app.models.movimentacao import Movimentacao, TipoMovimentacao
from app.models.venda import Venda, ItemVenda, PagamentoVenda

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def popular_banco():
    db = SessionLocal()
    try:
        # 1. Busca o usuário admin cadastrado
        admin = db.query(Usuario).first()
        admin_id = admin.id if admin else None

        # 2. Busca os produtos já cadastrados no sistema
        produtos = db.query(Produto).all()
        if not produtos:
            print("ERRO: Cadastre pelo menos 2 produtos antes de rodar o seed!")
            return

        # 3. Cadastra os 9 clientes solicitados
        lista_clientes = [
            {"nome": "Valdinei Soares", "is_associado": False},
            {"nome": "Gabriel Brito", "is_associado": False},
            {"nome": "Andreia Branco", "is_associado": True},
            {"nome": "Paulo Roberto", "is_associado": True},
            {"nome": "Maria da Silva", "is_associado": True},
            {"nome": "Rafael Oliveira", "is_associado": False},
            {"nome": "Sophia Bossay", "is_associado": False},
            {"nome": "Regiane Reis", "is_associado": False},
            {"nome": "Mauricio Fernandes", "is_associado": False},
        ]

        clientes_db = []
        for dados in lista_clientes:
            existente = db.query(Cliente).filter(Cliente.nome == dados["nome"]).first()
            if not existente:
                novo_cli = Cliente(
                    nome=dados["nome"],
                    is_associado=dados["is_associado"],
                    ativo=True
                )
                db.add(novo_cli)
                db.flush()
                clientes_db.append(novo_cli)
            else:
                clientes_db.append(existente)

        print(f"✔ {len(clientes_db)} clientes prontos no banco.")

        # 4. Registra movimentações iniciais de estoque nos últimos dias
        agora = datetime.now()
        movimentacoes_criadas = 0

        for idx, prod in enumerate(produtos):
            data_entrada = agora - timedelta(days=6 - (idx % 4), hours=3)
            qtd_entrada = random.randint(25, 50)
            mov = Movimentacao(
                tipo=TipoMovimentacao.ENTRADA,
                quantidade=qtd_entrada,
                preco_unitario=prod.preco,
                observacao="Reposição inicial de estoque AAPM",
                criado_em=data_entrada,
                produto_id=prod.id,
                usuario_id=admin_id
            )
            db.add(mov)
            movimentacoes_criadas += 1

        # 5. Gera vendas distribuídas nos últimos 7 dias (incluindo várias hoje)
        formas_pagamento = ["PIX", "Cartão de Crédito", "Cartão de Débito", "Dinheiro"]
        observacoes_venda = [
            "Retirada no balcão",
            "Pagamento confirmado na hora",
            None,
            "Compra de material escolar / uniforme",
            None
        ]

        vendas_por_dia = [
            (6, 2),  # 26/11: 2 vendas
            (5, 3),  # 27/11: 3 vendas
            (4, 2),  # 28/11: 2 vendas
            (3, 4),  # 29/11: 4 vendas
            (2, 3),  # 30/11: 3 vendas
            (1, 5),  # 01/12: 5 vendas
            (0, 6),  # 02/12 (Hoje): 6 vendas
        ]

        total_vendas = 0
        for dias_atras, qtd_vendas in vendas_por_dia:
            for v_idx in range(qtd_vendas):
                if dias_atras == 0:
                    minutos_atras = (v_idx + 1) * 25
                    data_venda = agora - timedelta(minutes=minutos_atras)
                else:
                    data_venda = agora - timedelta(days=dias_atras, hours=random.randint(1, 6), minutes=random.randint(0, 59))

                cliente = random.choice(clientes_db) if random.random() > 0.15 else None
                desconto_pct = 10.0 if (cliente and cliente.is_associado) else 0.0

                qtd_itens = min(len(produtos), random.randint(1, 3))
                itens_escolhidos = random.sample(produtos, qtd_itens)

                total_bruto = 0.0
                itens_venda_obj = []
                movs_saida_obj = []

                for prod in itens_escolhidos:
                    qtd_item = random.randint(1, 3)
                    subtotal = round(prod.preco * qtd_item, 2)
                    total_bruto += subtotal

                    itens_venda_obj.append(
                        ItemVenda(
                            produto_id=prod.id,
                            produto_nome=prod.nome,
                            quantidade=qtd_item,
                            preco_unitario=prod.preco
                        )
                    )

                    movs_saida_obj.append(
                        Movimentacao(
                            tipo=TipoMovimentacao.SAIDA,
                            quantidade=qtd_item,
                            preco_unitario=prod.preco,
                            observacao=f"Venda PDV ({cliente.nome if cliente else 'Balcão'})",
                            criado_em=data_venda,
                            produto_id=prod.id,
                            usuario_id=admin_id
                        )
                    )
                    movimentacoes_criadas += 1

                total_bruto = round(total_bruto, 2)
                total_liquido = round(total_bruto * (1 - desconto_pct / 100.0), 2)

                venda = Venda(
                    cliente_id=cliente.id if cliente else None,
                    usuario_id=admin_id,
                    desconto_percentual=desconto_pct,
                    total_bruto=total_bruto,
                    total_liquido=total_liquido,
                    observacao=random.choice(observacoes_venda),
                    criado_em=data_venda
                )
                db.add(venda)
                db.flush()

                for item_obj in itens_venda_obj:
                    item_obj.venda_id = venda.id
                    db.add(item_obj)

                for mov_obj in movs_saida_obj:
                    db.add(mov_obj)

                forma1 = random.choice(formas_pagamento)
                if total_liquido > 80 and random.random() > 0.65:
                    valor1 = round(total_liquido / 2, 2)
                    valor2 = round(total_liquido - valor1, 2)
                    forma2 = random.choice([f for f in formas_pagamento if f != forma1])
                    db.add(PagamentoVenda(venda_id=venda.id, forma_pagamento=forma1, valor=valor1))
                    db.add(PagamentoVenda(venda_id=venda.id, forma_pagamento=forma2, valor=valor2))
                else:
                    db.add(PagamentoVenda(venda_id=venda.id, forma_pagamento=forma1, valor=total_liquido))

                total_vendas += 1

        db.commit()
        print(f"✔ {movimentacoes_criadas} movimentações registradas.")
        print(f"✔ {total_vendas} vendas criadas nos últimos 7 dias!")
        print("Banco populado com sucesso para apresentação!")

    except Exception as e:
        db.rollback()
        print("Erro ao popular banco:", e)
    finally:
        db.close()

if __name__ == "__main__":
    popular_banco()