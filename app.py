from flask import Flask, request, jsonify, g
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
import os
from werkzeug.utils import secure_filename
from functools import wraps
from werkzeug.security import generate_password_hash, check_password_hash
from itsdangerous import URLSafeTimedSerializer

# =========================
# APP & CORS
# =========================
app = Flask(__name__)
app.secret_key = "chave_super_secreta"
CORS(app)  # Habilita CORS para todas as rotas e origens por padrão

# =========================
# CONFIG
# =========================
BASE_DIR = os.path.abspath(os.path.dirname(__file__))

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(BASE_DIR, 'banco.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'imagens')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

db = SQLAlchemy(app)

# =========================
# MODELOS
# =========================
class Usuario(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    usuario = db.Column(db.String(50), unique=True)
    senha = db.Column(db.String(200))
    admin = db.Column(db.Boolean, default=False)


class Produto(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(100))
    descricao = db.Column(db.Text)
    preco = db.Column(db.Float)
    imagem = db.Column(db.String(100))

# =========================
# CRIAR BANCO + ADMIN
# =========================
with app.app_context():
    db.create_all()

    user = Usuario.query.filter_by(usuario="admin").first()

    if not user:
        admin = Usuario(
            usuario="admin",
            senha=generate_password_hash("123"),
            admin=True
        )
        db.session.add(admin)
        db.session.commit()
        print("Admin criado!")
    else:
        user.admin = True
        db.session.commit()
        print("Admin garantido!")

# =========================
# SERIALIZADOR DE TOKEN
# =========================
serializer = URLSafeTimedSerializer(app.secret_key)

def obter_usuario_logado():
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        return None
    token = auth_header.split(" ")[1]
    try:
        # Token expira em 24 horas (86400 segundos)
        data = serializer.loads(token, max_age=86400)
        return data
    except Exception:
        return None

# =========================
# DECORATORS
# =========================
def login_obrigatorio(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        user_data = obter_usuario_logado()
        if not user_data:
            return jsonify({"erro": "Login obrigatório"}), 401
        g.usuario = user_data
        return f(*args, **kwargs)
    return decorated_function


def admin_obrigatorio(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        user_data = obter_usuario_logado()
        if not user_data or not user_data.get("admin"):
            return jsonify({"erro": "Acesso negado. Apenas administradores."}), 403
        g.usuario = user_data
        return f(*args, **kwargs)
    return decorated_function

# =========================
# ROTAS API
# =========================

@app.route("/api/produtos", methods=["GET"])
def api_produtos():
    q = request.args.get('q', '')
    page = request.args.get('page', 1, type=int)
    per_page = 20
    
    query = Produto.query
    if q:
        query = query.filter(Produto.nome.contains(q))
    
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    produtos = pagination.items
    
    return jsonify({
        "produtos": [
            {
                "id": p.id,
                "nome": p.nome,
                "descricao": p.descricao,
                "preco": p.preco,
                "imagem": p.imagem
            } for p in produtos
        ],
        "page": pagination.page,
        "pages": pagination.pages,
        "has_prev": pagination.has_prev,
        "has_next": pagination.has_next,
        "prev_num": pagination.prev_num,
        "next_num": pagination.next_num
    })


@app.route("/api/produtos/<int:id>", methods=["GET"])
def api_ver_produto(id):
    produto = Produto.query.get_or_404(id)
    return jsonify({
        "id": produto.id,
        "nome": produto.nome,
        "descricao": produto.descricao,
        "preco": produto.preco,
        "imagem": produto.imagem
    })


@app.route("/api/produtos", methods=["POST"])
@admin_obrigatorio
def api_cadastrar_produto():
    nome = request.form.get("nome")
    descricao = request.form.get("descricao")
    preco_raw = request.form.get("preco")

    if not nome or not preco_raw:
        return jsonify({"erro": "Nome e preço são obrigatórios"}), 400

    try:
        preco = float(preco_raw.replace(",", "."))
    except ValueError:
        return jsonify({"erro": "Preço inválido"}), 400

    arquivo = request.files.get("imagem")
    filename = None

    if arquivo and arquivo.filename != "":
        filename = secure_filename(arquivo.filename)
        caminho = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        arquivo.save(caminho)

    novo_produto = Produto(
        nome=nome,
        descricao=descricao,
        preco=preco,
        imagem=filename
    )

    db.session.add(novo_produto)
    db.session.commit()

    return jsonify({
        "mensagem": "Produto cadastrado com sucesso!",
        "produto": {
            "id": novo_produto.id,
            "nome": novo_produto.nome,
            "descricao": novo_produto.descricao,
            "preco": novo_produto.preco,
            "imagem": novo_produto.imagem
        }
    }), 201


@app.route("/api/produtos/<int:id>", methods=["PUT", "POST"])
@admin_obrigatorio
def api_editar_produto(id):
    produto = Produto.query.get_or_404(id)

    # Suporta tanto FormData (multipart/form-data) quanto JSON
    if request.form:
        nome = request.form.get("nome", produto.nome)
        descricao = request.form.get("descricao", produto.descricao)
        preco_raw = request.form.get("preco")

        if preco_raw:
            try:
                produto.preco = float(str(preco_raw).replace(",", "."))
            except ValueError:
                return jsonify({"erro": "Preço inválido"}), 400

        produto.nome = nome
        produto.descricao = descricao

        arquivo = request.files.get("imagem")
        if arquivo and arquivo.filename != "":
            filename = secure_filename(arquivo.filename)
            caminho = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            arquivo.save(caminho)
            produto.imagem = filename
    else:
        # JSON
        data = request.get_json() or {}
        if "nome" in data:
            produto.nome = data["nome"]
        if "descricao" in data:
            produto.descricao = data["descricao"]
        if "preco" in data:
            try:
                produto.preco = float(str(data["preco"]).replace(",", "."))
            except ValueError:
                return jsonify({"erro": "Preço inválido"}), 400
        # Obs: upload de arquivo requer FormData, então não atualiza imagem via JSON puro.

    db.session.commit()
    return jsonify({
        "mensagem": "Produto atualizado com sucesso!",
        "produto": {
            "id": produto.id,
            "nome": produto.nome,
            "descricao": produto.descricao,
            "preco": produto.preco,
            "imagem": produto.imagem
        }
    })


@app.route("/api/produtos/<int:id>", methods=["DELETE"])
@admin_obrigatorio
def api_deletar_produto(id):
    produto = Produto.query.get_or_404(id)
    db.session.delete(produto)
    db.session.commit()
    return jsonify({"mensagem": "Produto deletado com sucesso!"})

# =========================
# AUTENTICAÇÃO API
# =========================

@app.route("/api/login", methods=["POST"])
def api_login():
    data = request.get_json() or {}
    usuario = data.get("usuario")
    senha = data.get("senha")

    if not usuario or not senha:
        return jsonify({"erro": "Usuário e senha são obrigatórios!"}), 400

    user = Usuario.query.filter_by(usuario=usuario).first()

    if user and check_password_hash(user.senha, senha):
        token = serializer.dumps({
            "id": user.id,
            "usuario": user.usuario,
            "admin": user.admin
        })
        return jsonify({
            "token": token,
            "usuario": {
                "id": user.id,
                "usuario": user.usuario,
                "admin": user.admin
            }
        })
    else:
        return jsonify({"erro": "Login ou senha inválidos!"}), 401


@app.route("/api/registrar", methods=["POST"])
def api_registrar():
    data = request.get_json() or {}
    usuario = data.get("usuario")
    senha = data.get("senha")

    if not usuario or not senha:
        return jsonify({"erro": "Usuário e senha são obrigatórios!"}), 400

    if Usuario.query.filter_by(usuario=usuario).first():
        return jsonify({"erro": "Este usuário já existe!"}), 400

    senha_hash = generate_password_hash(senha)

    novo_usuario = Usuario(
        usuario=usuario,
        senha=senha_hash,
        admin=False
    )

    db.session.add(novo_usuario)
    db.session.commit()

    return jsonify({"mensagem": "Usuário registrado com sucesso!"}), 201


@app.route("/api/auth/me", methods=["GET"])
@login_obrigatorio
def api_auth_me():
    return jsonify({
        "usuario": g.usuario
    })

# =========================
# RUN
# =========================
if __name__ == "__main__":
    app.run(debug=True)
