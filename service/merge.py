
import pandas as pd
from io import BytesIO


def lerArquivo(arquivo):
    """Lê CSV, XLSX ou XLS como texto."""
    nome = arquivo.filename.lower()

    if nome.endswith(".csv"):
        return pd.read_csv(
            arquivo,
            sep=None,
            engine="python",
            dtype=str,
            encoding="utf-8-sig"
        )

    return pd.read_excel(arquivo, dtype=str)


def limparChave(df, coluna):
    """Remove espaços e o .0 das chaves."""
    df[coluna] = (
        df[coluna]
        .astype(str)
        .str.strip()
        .str.replace(r"\.0$", "", regex=True)
    )

    return df


def juntarTabelas(arquivo1, arquivo2, chave1="CODPROD", chave2="CODPROD"):

    principal = lerArquivo(arquivo1)
    cliente = lerArquivo(arquivo2)

    # Remove espaços dos nomes das colunas
    principal.columns = principal.columns.str.strip()
    cliente.columns = cliente.columns.str.strip()

    if chave1 not in principal.columns:
        raise ValueError(
            f"A coluna '{chave1}' não foi encontrada no arquivo principal."
        )

    if chave2 not in cliente.columns:
        raise ValueError(
            f"A coluna '{chave2}' não foi encontrada no arquivo secundário."
        )

    principal = limparChave(principal, chave1)
    cliente = limparChave(cliente, chave2)

    # Remove códigos duplicados da planilha secundária
    total_antes = len(cliente)

    cliente = cliente.drop_duplicates(
        subset=chave2,
        keep="first"
    )

    duplicados_removidos = total_antes - len(cliente)

    # Realiza a junção das planilhas
    resultado = pd.merge(
        principal,
        cliente,
        left_on=chave1,
        right_on=chave2,
        how="left",
        suffixes=("", "_cliente"),
        indicator=True,
    )

    # Preenchimento complementar das colunas
    colunas_cliente = [
        coluna for coluna in resultado.columns
        if coluna.endswith("_cliente")
    ]

    for coluna_cliente in colunas_cliente:

        coluna_principal = coluna_cliente.removesuffix("_cliente")

        if coluna_principal in resultado.columns:

            vazios = (
                resultado[coluna_principal].isna()
                | resultado[coluna_principal]
                .astype(str)
                .str.strip()
                .eq("")
            )

            resultado.loc[vazios, coluna_principal] = (
                resultado.loc[vazios, coluna_cliente]
            )

            resultado = resultado.drop(columns=[coluna_cliente])

    # Calcula os registros encontrados
    encontrados = int(
        (resultado["_merge"] == "both").sum()
    )

    resultado = resultado.drop(columns="_merge")

    # Remove chave duplicada
    if chave1 != chave2 and chave2 in resultado.columns:
        resultado = resultado.drop(columns=chave2)

    # Converte preços para números, preservando textos como INF. CUSTO
    if "PRECO RESPONDIDO" in resultado.columns:

        preco = pd.to_numeric(
            resultado["PRECO RESPONDIDO"],
            errors="coerce"
        )

        resultado["PRECO RESPONDIDO"] = preco.where(
            preco.notna(),
            resultado["PRECO RESPONDIDO"]
        )

    # Relatório da operação
    relatorio = {
        "total": len(principal),
        "encontrados": encontrados,
        "nao_encontrados": len(principal) - encontrados,
        "duplicados_removidos": duplicados_removidos,
    }

    # Exporta resultado para Excel
    arquivo_saida = BytesIO()

    with pd.ExcelWriter(arquivo_saida, engine="xlsxwriter") as writer:

        resultado.to_excel(
            writer,
            index=False,
            sheet_name="Resultado"
        )

        workbook = writer.book
        worksheet = writer.sheets["Resultado"]

        # Formatação monetária brasileira
        formato_moeda = workbook.add_format({
            "num_format": '"R$" #,##0.00',
            "align": "right"
        })

        # Formata a coluna PRECO RESPONDIDO
        if "PRECO RESPONDIDO" in resultado.columns:

            indice_coluna = resultado.columns.get_loc(
                "PRECO RESPONDIDO"
            )

            worksheet.set_column(
                indice_coluna,
                indice_coluna,
                22,
                formato_moeda
            )

    arquivo_saida.seek(0)

    return arquivo_saida, relatorio
