import pandas as pd
from io import BytesIO


def lerArquivo(arquivo):
    """Lê CSV, XLSX ou XLS. Tudo como texto (dtype=str) para não perder
    zeros à esquerda e para a chave ter o mesmo tipo nos dois arquivos."""
    nome = arquivo.filename.lower()

    if nome.endswith(".csv"):
        # sep=None deixa o pandas descobrir se é ; ou ,
        return pd.read_csv(
            arquivo, sep=None, engine="python", dtype=str, encoding="utf-8-sig"
        )

    return pd.read_excel(arquivo, dtype=str)


def limparChave(df, coluna):
    """Tira espaços e remove o '.0' que aparece quando o número vira texto."""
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

    # Tira espaços escondidos nos nomes das colunas
    principal.columns = principal.columns.str.strip()
    cliente.columns = cliente.columns.str.strip()

    if chave1 not in principal.columns:
        raise ValueError(f"A coluna '{chave1}' não foi encontrada no arquivo principal.")

    if chave2 not in cliente.columns:
        raise ValueError(f"A coluna '{chave2}' não foi encontrada no arquivo secundário.")

    principal = limparChave(principal, chave1)
    cliente = limparChave(cliente, chave2)

    # Chave repetida no secundário multiplicaria as linhas do principal.
    # Mantém só a primeira ocorrência de cada código.
    total_antes = len(cliente)
    cliente = cliente.drop_duplicates(subset=chave2, keep="first")
    duplicados_removidos = total_antes - len(cliente)

    resultado = pd.merge(
        principal,
        cliente,
        left_on=chave1,
        right_on=chave2,
        how="left",
        suffixes=("", "_cliente"),
        indicator=True,
    )

    encontrados = int((resultado["_merge"] == "both").sum())
    resultado = resultado.drop(columns="_merge")

    # Se as chaves têm nomes diferentes, a coluna da chave do secundário
    # vem duplicada no resultado; remove ela.
    if chave1 != chave2 and chave2 in resultado.columns:
        resultado = resultado.drop(columns=chave2)

    relatorio = {
        "total": len(principal),
        "encontrados": encontrados,
        "nao_encontrados": len(principal) - encontrados,
        "duplicados_removidos": duplicados_removidos,
    }

    # xlsxwriter é mais rápido e gasta menos memória que o openpyxl
    arquivo_saida = BytesIO()
    resultado.to_excel(arquivo_saida, index=False, engine="xlsxwriter")
    arquivo_saida.seek(0)

    return arquivo_saida, relatorio