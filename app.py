"""
Controle de Gastos Pessoais - Streamlit + Pandas
PARTE 2 (final): tratamento de dados com pandas

Fluxo:
  ENTRADA    -> formulário de despesa, orçamento, upload de CSV
  PROCESSAM. -> limpeza/validação do CSV (pandas), filtros, agrupamentos, estatísticas
  SAÍDA      -> indicadores, alertas, gráficos, tabelas e download

Executar:  streamlit run app.py
"""

import io
import unicodedata
from datetime import date

import pandas as pd
import streamlit as st

# ---------------------------------------------------------------- Configuração
st.set_page_config(page_title="Controle de Gastos", page_icon="💰", layout="wide")

CATEGORIAS = ["Moradia", "Alimentação", "Transporte", "Saúde", "Lazer", "Educação", "Outros"]
COLUNAS = ["Data", "Categoria", "Descrição", "Valor (R$)"]


def brl(valor: float) -> str:
    """Formata número no padrão brasileiro: R$ 1.500,00"""
    texto = f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {texto}"


# ======================================================== TRATAMENTO (PANDAS) ==
# [INICIO_TRATAMENTO]
def _normaliza(txt: str) -> str:
    """minúsculas, sem acentos e sem espaços nas pontas."""
    txt = unicodedata.normalize("NFKD", str(txt)).encode("ascii", "ignore").decode()
    return txt.strip().lower()


def tratar_dataframe(raw: pd.DataFrame):
    """
    Limpa e valida um DataFrame importado.
    Retorna (df_limpo, relatorio) onde relatorio é um dict com contagens.
    """
    relatorio = {"lidas": len(raw)}

    # 1) Padroniza nomes de colunas
    mapa = {"data": "Data", "categoria": "Categoria", "descricao": "Descrição",
            "valor": "Valor (R$)", "valor (r$)": "Valor (R$)"}
    df = raw.rename(columns=lambda c: mapa.get(_normaliza(c), c))
    faltando = [c for c in COLUNAS if c not in df.columns]
    if faltando:
        raise ValueError(f"Colunas ausentes no arquivo: {', '.join(faltando)}")
    df = df[COLUNAS].copy()

    # 2) Converte tipos
    datas = df["Data"].astype(str).str.strip()
    iso = pd.to_datetime(datas, format="%Y-%m-%d", errors="coerce")   # 2026-11-01
    br = pd.to_datetime(datas, dayfirst=True, errors="coerce")        # 01/11/2026
    df["Data"] = iso.fillna(br)

    v = (df["Valor (R$)"].astype(str)
         .str.replace("R$", "", regex=False).str.replace(" ", "", regex=False))
    tem_virgula = v.str.contains(",", regex=False)          # "1.500,00" -> "1500.00"
    v = v.where(~tem_virgula,
                v.str.replace(".", "", regex=False).str.replace(",", ".", regex=False))
    df["Valor (R$)"] = pd.to_numeric(v, errors="coerce")

    # 3) Padroniza texto
    cat_ok = {_normaliza(c): c for c in CATEGORIAS}
    df["Categoria"] = (df["Categoria"].map(_normaliza).map(cat_ok).fillna("Outros"))
    df["Descrição"] = df["Descrição"].fillna("").astype(str).str.strip()

    # 4) Remove linhas inválidas (data/valor ausentes ou valor <= 0)
    invalidas = df["Data"].isna() | df["Valor (R$)"].isna() | (df["Valor (R$)"] <= 0)
    relatorio["invalidas"] = int(invalidas.sum())
    df = df[~invalidas]

    # 5) Remove duplicatas
    antes = len(df)
    df = df.drop_duplicates()
    relatorio["duplicadas"] = antes - len(df)

    df = df.sort_values("Data").reset_index(drop=True)
    relatorio["validas"] = len(df)
    return df, relatorio


def ler_csv(conteudo: bytes) -> pd.DataFrame:
    """Lê CSV detectando separador (',' ou ';') e codificação (utf-8 ou latin-1)."""
    try:
        texto = conteudo.decode("utf-8-sig")
    except UnicodeDecodeError:
        texto = conteudo.decode("latin-1")
    return pd.read_csv(io.StringIO(texto), sep=None, engine="python", dtype=str)


def exportar_csv(df: pd.DataFrame) -> bytes:
    """CSV amigável para Excel brasileiro (separador ';', datas dd/mm/aaaa)."""
    out = df.copy()
    out["Data"] = out["Data"].dt.strftime("%d/%m/%Y")
    out["Valor (R$)"] = out["Valor (R$)"].map(lambda x: f"{x:.2f}".replace(".", ","))
    return out.to_csv(index=False, sep=";").encode("utf-8-sig")
# [FIM_TRATAMENTO]


def dados_exemplo() -> pd.DataFrame:
    return pd.DataFrame({
        "Data": pd.to_datetime(["2026-10-05", "2026-10-12", "2026-10-20", "2026-10-28",
                                "2026-11-03", "2026-11-07", "2026-11-12", "2026-11-18"]),
        "Categoria": ["Moradia", "Alimentação", "Transporte", "Lazer",
                      "Moradia", "Alimentação", "Transporte", "Lazer"],
        "Descrição": ["Aluguel", "Supermercado", "Combustível", "Show",
                      "Aluguel", "Supermercado", "Combustível", "Cinema"],
        "Valor (R$)": [1500.00, 380.00, 170.00, 220.00, 1500.00, 420.50, 180.00, 65.00],
    })


if "despesas" not in st.session_state:
    st.session_state.despesas = dados_exemplo()

# --------------------------------------------------------------------- Cabeçalho
st.title("💰 Controle de Gastos Pessoais")
st.caption(
    "Registre suas despesas, compare com o orçamento mensal e veja para onde o dinheiro está indo."
)

# ------------------------------------------------------ ENTRADA: barra lateral
with st.sidebar:
    st.header("➕ Nova despesa")
    with st.form("form_despesa", clear_on_submit=True):
        data = st.date_input("Data", value=date.today(), format="DD/MM/YYYY")
        categoria = st.selectbox("Categoria", CATEGORIAS)
        descricao = st.text_input("Descrição", placeholder="Ex.: Supermercado")
        valor = st.number_input("Valor (R$)", min_value=0.0, step=10.0, format="%.2f")
        enviar = st.form_submit_button("Adicionar", use_container_width=True)

    if enviar:
        if not descricao.strip():
            st.warning("Informe uma descrição.")
        elif valor <= 0:
            st.warning("O valor deve ser maior que zero.")
        else:
            nova = pd.DataFrame([{
                "Data": pd.Timestamp(data), "Categoria": categoria,
                "Descrição": descricao.strip(), "Valor (R$)": float(valor),
            }])
            st.session_state.despesas = (
                pd.concat([st.session_state.despesas, nova], ignore_index=True)
                .sort_values("Data").reset_index(drop=True)
            )
            st.success("Despesa adicionada!")

    st.divider()
    st.header("🎯 Orçamento mensal")
    orcamento = st.number_input("Limite por mês (R$)", min_value=0.0, value=3000.0, step=100.0)

    st.divider()
    st.header("📂 Importar CSV")
    st.caption("Colunas: Data, Categoria, Descrição, Valor")
    modelo = pd.DataFrame({"Data": ["15/11/2026"], "Categoria": ["Saúde"],
                           "Descrição": ["Farmácia"], "Valor": ["89,90"]})
    st.download_button("📄 Baixar modelo de CSV",
                       modelo.to_csv(index=False, sep=";").encode("utf-8-sig"),
                       "modelo_gastos.csv", "text/csv", use_container_width=True)
    arquivo = st.file_uploader("Selecione o arquivo", type="csv", label_visibility="collapsed")

    if arquivo is not None and st.button("Importar e tratar", use_container_width=True):
        try:
            novo, rel = tratar_dataframe(ler_csv(arquivo.getvalue()))
            base = st.session_state.despesas
            combinado = pd.concat([base, novo], ignore_index=True).drop_duplicates()
            ja_existentes = len(base) + len(novo) - len(combinado)
            st.session_state.despesas = combinado.sort_values("Data").reset_index(drop=True)
            st.success(f"{len(novo) - ja_existentes} lançamento(s) importado(s).")
            st.caption(
                f"Linhas lidas: {rel['lidas']} · inválidas removidas: {rel['invalidas']} · "
                f"duplicadas removidas: {rel['duplicadas'] + ja_existentes}"
            )
        except Exception as e:  # arquivo malformado, colunas faltando etc.
            st.error(f"Não foi possível importar: {e}")

    with st.expander("🗂️ Gerenciar dados"):
        if st.button("Restaurar dados de exemplo", use_container_width=True):
            st.session_state.despesas = dados_exemplo()
            st.rerun()
        if st.button("Apagar todos os lançamentos", use_container_width=True):
            st.session_state.despesas = pd.DataFrame(columns=COLUNAS).astype(
                {"Data": "datetime64[ns]", "Valor (R$)": float})
            st.rerun()

# ---------------------------------------------------- PROCESSAMENTO: filtros
df = st.session_state.despesas.copy()
df["Mês"] = df["Data"].dt.to_period("M").astype(str)

st.subheader("🔎 Filtros")
f1, f2 = st.columns([1, 2])
meses = sorted(df["Mês"].unique(), reverse=True)
mes_sel = f1.selectbox("Mês", ["Todos"] + meses)
cats_disp = sorted(df["Categoria"].unique())
cats_sel = f2.multiselect("Categorias", cats_disp, default=cats_disp)

fdf = df[df["Categoria"].isin(cats_sel)]
if mes_sel != "Todos":
    fdf = fdf[fdf["Mês"] == mes_sel]

# ---------------------------------------------------- PROCESSAMENTO: cálculos
total = fdf["Valor (R$)"].sum()
n_meses = max(fdf["Mês"].nunique(), 1)
orcamento_periodo = orcamento * n_meses
restante = orcamento_periodo - total
uso = total / orcamento_periodo if orcamento_periodo > 0 else 0.0

por_categoria = fdf.groupby("Categoria")["Valor (R$)"].sum().sort_values(ascending=False)
maior_cat = por_categoria.index[0] if not fdf.empty else "—"

# ------------------------------------------------------------- Abas principais
aba1, aba2, aba3, aba4 = st.tabs(["📊 Painel", "📋 Lançamentos", "📈 Análise", "ℹ️ Sobre"])

# ---- Aba 1: indicadores + alertas + gráficos
with aba1:
    if fdf.empty:
        st.info("Nenhuma despesa para os filtros selecionados.")
    else:
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Total gasto", brl(total))
        c2.metric("Orçamento restante", brl(restante))
        c3.metric("Maior categoria", maior_cat)
        c4.metric("Nº de lançamentos", len(fdf))

        st.progress(min(uso, 1.0), text=f"Uso do orçamento: {uso * 100:.1f}%")
        if n_meses > 1:
            st.caption(f"Orçamento do período = {brl(orcamento)} × {n_meses} meses.")

        if uso < 0.7:
            st.success("✅ Dentro do orçamento. Você está com folga.")
        elif uso <= 1.0:
            st.warning("⚠️ Atenção: você já usou mais de 70% do orçamento.")
        else:
            st.error(f"🚨 Orçamento estourado em {brl(total - orcamento_periodo)}.")

        g1, g2 = st.columns(2)
        with g1:
            st.subheader("Gastos por categoria")
            st.bar_chart(por_categoria)
        with g2:
            st.subheader("Evolução (acumulado)")
            evolucao = fdf.groupby("Data")["Valor (R$)"].sum().sort_index().cumsum()
            st.line_chart(evolucao)

# ---- Aba 2: tabela + remoção + download
with aba2:
    st.subheader("Histórico de despesas")
    if fdf.empty:
        st.info("Sem lançamentos para exibir.")
    else:
        exib = fdf[COLUNAS].copy()
        exib["Data"] = exib["Data"].dt.strftime("%d/%m/%Y")
        exib["Valor (R$)"] = exib["Valor (R$)"].map(brl)
        st.dataframe(exib, use_container_width=True, hide_index=True)

        with st.expander("🗑️ Remover lançamentos"):
            rotulo = lambda i: (f"{fdf.loc[i, 'Data']:%d/%m/%Y} · {fdf.loc[i, 'Descrição']} · "
                                f"{brl(fdf.loc[i, 'Valor (R$)'])}")
            remover = st.multiselect("Selecione", fdf.index.tolist(), format_func=rotulo)
            if st.button("Remover selecionados") and remover:
                st.session_state.despesas = (st.session_state.despesas
                                             .drop(index=remover).reset_index(drop=True))
                st.rerun()

    st.download_button("⬇️ Baixar relatório (CSV)", exportar_csv(fdf[COLUNAS]),
                       "gastos.csv", "text/csv", disabled=fdf.empty)

# ---- Aba 3: análise estatística com pandas
with aba3:
    st.subheader("Resumo estatístico")
    if fdf.empty:
        st.info("Sem dados para analisar.")
    else:
        dias = (fdf["Data"].max() - fdf["Data"].min()).days + 1
        maior = fdf.loc[fdf["Valor (R$)"].idxmax()]
        a1, a2, a3 = st.columns(3)
        a1.metric("Gasto médio por lançamento", brl(fdf["Valor (R$)"].mean()))
        a2.metric("Gasto médio por dia", brl(total / dias))
        a3.metric("Maior despesa", brl(maior["Valor (R$)"]), maior["Descrição"])

        st.markdown("**Por categoria**")
        resumo = fdf.groupby("Categoria")["Valor (R$)"].agg(
            Total="sum", Lançamentos="count", Média="mean"
        ).sort_values("Total", ascending=False)
        resumo["% do total"] = resumo["Total"] / total * 100
        r = resumo.copy()
        for col in ["Total", "Média"]:
            r[col] = r[col].map(brl)
        r["% do total"] = r["% do total"].map(lambda x: f"{x:.1f}%")
        st.dataframe(r, use_container_width=True)

        st.markdown("**Comparativo mensal por categoria**")
        pivo = fdf.pivot_table(index="Categoria", columns="Mês", values="Valor (R$)",
                               aggfunc="sum", fill_value=0.0)
        st.dataframe(pivo.map(brl) if hasattr(pivo, "map") else pivo.applymap(brl),
                     use_container_width=True)
        if pivo.shape[1] > 1:
            st.bar_chart(pivo)

# ---- Aba 4: contexto
with aba4:
    st.markdown(
        """
**Objetivo:** ajudar o usuário a acompanhar gastos mensais e evitar estourar o orçamento.

**Fluxo do app**
1. **Entrada:** formulário de despesa, orçamento mensal e upload de CSV.
2. **Processamento (pandas):**
   - leitura do CSV com detecção de separador e codificação;
   - padronização de colunas, conversão de datas (dd/mm/aaaa) e valores (`1.500,00`);
   - validação: remoção de linhas sem data/valor, valores ≤ 0 e duplicatas;
   - normalização de categorias (desconhecidas viram "Outros");
   - filtros por mês/categoria, `groupby`, `pivot_table`, médias e percentuais.
3. **Saída:** indicadores, alerta de orçamento, gráficos, tabelas e relatório CSV.

**Tecnologias:** Python, Streamlit e Pandas.
"""
    )
