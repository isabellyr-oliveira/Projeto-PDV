# 🛒 AAPM - PDV (Sistema de Gestão e Frente de Caixa)

> 🏆 **Projeto vencedor do prêmio de Melhor Projeto** na conclusão do curso Técnico em Desenvolvimento de Sistemas — **Escola SENAI Francisco Matarazzo (2026)**.

Sistema web completo desenvolvido para modernizar o controle de vendas, estoque e gestão financeira da Associação de Pais e Mestres (AAPM), unindo uma frente de caixa ágil a um dashboard gerencial em tempo real.

---

## 📸 Telas do Sistema

### Dashboard Gerencial
![Dashboard Gerencial](docs/screenshots/dashboard.png)

### Frente de Caixa (PDV)
![Frente de Caixa (PDV)](docs/screenshots/pdv.png)

### Gestão de Produtos
![Gestão de Produtos](docs/screenshots/produtos.png)

### Gestão de Clientes
![Gestão de Clientes](docs/screenshots/clientes.png)

---

## ✨ Principais Funcionalidades

* **Dashboard Gerencial em Tempo Real:** Indicadores de faturamento diário, ticket médio, quantidade de vendas, gráfico de faturamento dos últimos 7 dias, distribuição por forma de pagamento e radar de estoque baixo.
* **Frente de Caixa (PDV) Ágil:**
  * Catálogo paginado (10 produtos por página) com busca instantânea.
  * Carrinho armazenado em `sessionStorage` para máxima velocidade no atendimento.
  * Aplicação automática de desconto para clientes associados (10%) e desconto manual restrito a administradores.
  * Suporte a **pagamento dividido** (ex.: PIX + Dinheiro ou Cartão) com validação do saldo.
* **Gestão de Estoque e Movimentações:** Baixa automática em transações atômicas ao finalizar vendas, registro de entradas/saídas e exclusão lógica (*soft delete*) para preservar o histórico.
* **Controle de Acesso (RBAC):** Autenticação segura com senhas criptografadas (`bcrypt`) e separação de permissões entre **Administrador** e **Operador**.
* **Cadastros Completos:** Gestão de Produtos, Categorias, Clientes (associados/não associados) e Usuários com interface padronizada e responsiva.

---

## 🛠️ Tecnologias Utilizadas

* **Back-end:** Python, FastAPI, SQLAlchemy (ORM), Alembic (Migrations)
* **Banco de Dados:** SQLite
* **Segurança:** Bcrypt, Passlib, Python-Jose
* **Front-end:** HTML5, CSS3 responsivo, JavaScript (Vanilla), Jinja2

---

## 🚀 Como Executar o Projeto Localmente

### 1. Clonar o repositório e instalar as dependências
```bash
git clone [https://github.com/isabellyr-oliveira/Projeto-PDV.git](https://github.com/isabellyr-oliveira/Projeto-PDV.git)
cd Projeto-PDV
pip install -r requirements.txt
