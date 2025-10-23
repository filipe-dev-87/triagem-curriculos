# streamlit_ranking_avancado.py
import streamlit as st
import pandas as pd
import re
from io import BytesIO
from docx import Document
from PyPDF2 import PdfReader

st.set_page_config(page_title="Triagem Avançada de Currículos", layout="wide")
st.title("📊 Triagem Automatizada Avançada de Currículos")

st.markdown("""
Carregue currículos (PDF ou Word), ajuste os pesos dos critérios e veja o ranking atualizado em tempo real.
""")

# --- Funções de extração de texto ---
def extract_text_from_pdf(file):
    reader = PdfReader(file)
    text = ""
    for page in reader.pages:
        page_text = page.extract_text()
        if page_text:
            text += page_text + "\n"
    return text.lower()

def extract_text_from_docx(file):
    doc = Document(file)
    text = "\n".join([p.text for p in doc.paragraphs])
    return text.lower()

# --- Funções de pontuação ---
def score_formacao(text):
    if re.search(r"bacharel|tecnólogo|gradua", text): return 10
    elif re.search(r"técnico|curso de ti", text): return 7
    else: return 4

def score_experiencia(text):
    years = 0
    match = re.findall(r"(\d+)\s+anos?", text)
    if match:
        years = max([int(y) for y in match])
    if years >= 4: return 10
    elif years >= 2: return 7
    elif years >= 1: return 5
    else: return 3

def score_conhecimento(text):
    keywords = ["windows server", "n-able", "backup", "hardware", "redes", "fibra"]
    return min(10, sum([1 for k in keywords if k in text])*2)

def score_soft_skills(text):
    keywords = ["comunicação", "resiliência", "proativo", "trabalho em equipe"]
    return min(10, sum([1 for k in keywords if k in text])*2)

def score_idiomas(text):
    if "inglês fluente" in text or "english" in text: return 10
    elif "inglês básico" in text: return 6
    else: return 3

def score_certificacoes(text):
    keywords = ["microsoft", "itil", "comptia", "cisco"]
    return min(10, sum([1 for k in keywords if k in text])*2)

def score_aderencia(text):
    keywords = ["motivado", "comprometido", "inovador"]
    return min(10, sum([1 for k in keywords if k in text])*3)

def calculate_total(scores, weights):
    total = sum(scores[k] * weights[k] for k in scores)
    return round(total, 2)

# --- Upload de arquivos ---
uploaded_files = st.file_uploader("📂 Carregar Currículos", type=["pdf","docx"], accept_multiple_files=True)

# --- Ajuste dinâmico de pesos ---
st.sidebar.header("⚖️ Ajuste os pesos dos critérios (soma = 1.0)")
formacao_w = st.sidebar.slider("Formação", 0.0, 1.0, 0.10, 0.01)
experiencia_w = st.sidebar.slider("Experiência", 0.0, 1.0, 0.25, 0.01)
conhecimento_w = st.sidebar.slider("Conhecimento Técnico", 0.0, 1.0, 0.25, 0.01)
soft_skills_w = st.sidebar.slider("Soft Skills", 0.0, 1.0, 0.15, 0.01)
idiomas_w = st.sidebar.slider("Idiomas", 0.0, 1.0, 0.10, 0.01)
certificacoes_w = st.sidebar.slider("Certificações", 0.0, 1.0, 0.10, 0.01)
aderencia_w = st.sidebar.slider("Aderência Cultural", 0.0, 1.0, 0.05, 0.01)

# Normalizar pesos para soma = 1
total_slider = formacao_w + experiencia_w + conhecimento_w + soft_skills_w + idiomas_w + certificacoes_w + aderencia_w
weights = {
    "formacao": formacao_w/total_slider,
    "experiencia": experiencia_w/total_slider,
    "conhecimento": conhecimento_w/total_slider,
    "soft_skills": soft_skills_w/total_slider,
    "idiomas": idiomas_w/total_slider,
    "certificacoes": certificacoes_w/total_slider,
    "aderencia": aderencia_w/total_slider
}

st.sidebar.markdown(f"**Total normalizado:** {sum(weights.values()):.2f} ✅")

# --- Processamento ---
if uploaded_files:
    results = []
    for file in uploaded_files:
        try:
            if file.name.endswith(".pdf"):
                text = extract_text_from_pdf(file)
            else:
                text = extract_text_from_docx(file)
            
            scores = {
                "Formação": score_formacao(text),
                "Experiência": score_experiencia(text),
                "Conhecimento Técnico": score_conhecimento(text),
                "Soft Skills": score_soft_skills(text),
                "Idiomas": score_idiomas(text),
                "Certificações": score_certificacoes(text),
                "Aderência Cultural": score_aderencia(text)
            }
            # Mapear chaves do scores para o formato do dicionário de pesos
            scores_mapped = {
                "formacao": scores["Formação"],
                "experiencia": scores["Experiência"],
                "conhecimento": scores["Conhecimento Técnico"],
                "soft_skills": scores["Soft Skills"],
                "idiomas": scores["Idiomas"],
                "certificacoes": scores["Certificações"],
                "aderencia": scores["Aderência Cultural"]
            }

            total = calculate_total(scores_mapped, weights)

            results.append({"Nome": file.name, **scores, "Total": total})
        except Exception as e:
            st.error(f"Erro ao processar {file.name}: {e}")

    if results:
        df = pd.DataFrame(results)
        df["Ranking"] = df["Total"].rank(ascending=False, method="min").astype(int)
        df = df.sort_values(by="Ranking")
        
        st.subheader("🏆 Ranking dos Candidatos")
        st.dataframe(df)

        # --- Botão para exportar CSV ---
        csv = df.to_csv(index=False).encode('utf-8')
        st.download_button(
            label="📥 Baixar CSV",
            data=csv,
            file_name="ranking_candidatos.csv",
            mime="text/csv"
        )
