# 🚀 Hortifruti Premium - Backend API

Esta é a API do Hortifruti Premium desenvolvida com Python e Flask. Ela expõe rotas JSON e gerencia o banco de dados SQLite, servindo imagens e administrando produtos e usuários.

## 🛠️ Tecnologias
- **Python 3**
- **Flask**
- **Flask-SQLAlchemy**
- **Flask-Cors** (Habilita comunicação com o Frontend local ou hospedado)

## 📁 Estrutura de Pastas
- `app.py`: Servidor Flask e rotas JSON.
- `banco.db` / `produtos.db`: Banco de dados SQLite local.
- `seed_db.py`: Script para popular o banco com produtos padrão.
- `static/imagens/`: Pasta onde ficam salvas as imagens dos produtos (servidas pela API).

## 🚀 Como Executar
1. Instale as dependências:
   ```bash
   pip install -r requirements.txt
   ```
2. (Opcional) Popule o banco com dados de teste:
   ```bash
   python seed_db.py
   ```
3. Inicie o servidor:
   ```bash
   python app.py
   ```
   A API estará disponível por padrão em `http://127.0.0.1:5000`.
