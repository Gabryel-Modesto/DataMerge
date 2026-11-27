import json

from main import app

from flask import render_template, request, send_file, jsonify
from service.merge import juntarTabelas


# Extensões de arquivos que o DataMerge aceita
ALLOWED_EXTENSIONS = {'csv', 'xlsx', 'xls'}


# Verifica se o arquivo possui uma extensão permitida
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def erro(mensagem, status=400):
    return jsonify({"erro": mensagem}), status


@app.route("/")
def homepage():
    return render_template("index.html")


@app.route("/merge", methods=['POST'])
def postar():
    arquivo1 = request.files.get('arquivo1')
    arquivo2 = request.files.get('arquivo2')

    if arquivo1 is None or arquivo1.filename == "":
        return erro("Arquivo principal não foi enviado!")

    if arquivo2 is None or arquivo2.filename == "":
        return erro("Arquivo secundário não foi enviado!")

    if not allowed_file(arquivo1.filename):
        return erro("A extensão do arquivo principal não é permitida!")

    if not allowed_file(arquivo2.filename):
        return erro("A extensão do arquivo secundário não é permitida!")

    # Colunas usadas para comparar as tabelas (padrão: CODPROD)
    chave1 = request.form.get("chave1", "").strip() or "CODPROD"
    chave2 = request.form.get("chave2", "").strip() or "CODPROD"

    try:
        arquivo_saida, relatorio = juntarTabelas(arquivo1, arquivo2, chave1, chave2)
    except ValueError as e:
        # Erros previstos (coluna não encontrada, etc.)
        return erro(str(e))
    except Exception as e:
        app.logger.exception("Erro ao processar as planilhas")
        return erro(f"Erro ao processar as planilhas: {e}", 500)

    resposta = send_file(
        arquivo_saida,
        as_attachment=True,
        download_name="DataMerge.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    # O relatório vai no header; o front-end lê e mostra na tela
    resposta.headers["X-Relatorio"] = json.dumps(relatorio)
    resposta.headers["Access-Control-Expose-Headers"] = "X-Relatorio"
    return resposta