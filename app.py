import streamlit as st
from openai import OpenAI
import base64
from PIL import Image
import json
import pandas as pd

# ==========================================
# 📱 CONFIGURATION DE LA PAGE
# ==========================================
st.set_page_config(page_title="Scanner de Documents IA", layout="centered", page_icon="💳")

# ==========================================
# 🔐 GESTION DE LA CLÉ API (SECRETS)
# ==========================================
# Sur Streamlit Cloud, la clé est stockée dans les "Secrets"
# Si on est en local et qu'on n'a pas de fichier secrets, on demande à l'utilisateur.

api_key = None

if "OPENAI_API_KEY" in st.secrets:
    api_key = st.secrets["OPENAI_API_KEY"]
else:
    # Fallback pour utilisation locale sans secrets.toml
    api_key = st.text_input("🔑 Entrez votre clé API OpenAI :", type="password")

# ==========================================
# 🛠️ FONCTIONS UTILITAIRES
# ==========================================

def encode_image_to_base64(image_file):
    """Convertit le fichier image téléchargé directement en base64."""
    return base64.b64encode(image_file.getvalue()).decode('utf-8')

def get_custom_prompt(doc_type):
    """Génère l'instruction pour l'IA en fonction du type de document."""
    base_prompt = "Tu es un expert en OCR (Reconnaissance Optique de Caractères). Je vais te fournir une ou deux images (Recto et/ou Verso) d'un document."
    
    if doc_type == "🚗 Carte Grise (Certificat d'Immatriculation)":
        return base_prompt + (
            " Analyse ce certificat d'immatriculation français (Carte Grise). "
            "Combine les informations trouvées sur le recto et le verso. "
            "Extrais les champs suivants au format JSON : "
            "Immatriculation (Plaque), Date_Mise_en_Circulation, "
            "Titulaire (Nom/Prénom), Marque, Modele, VIN (Numéro de série), "
            "Adresse (souvent au verso ou sur le coupon), "
            "Numero_Formule (Numéro en gras sur le volet ou la couverture). "
            "Si un champ est illisible ou absent, utilise null."
        )
    elif doc_type == "🆔 Carte Nationale d'Identité (CNI)":
        return base_prompt + (
            " Analyse cette Carte Nationale d'Identité (Marocaine ou Française). "
            "Combine les informations trouvées sur le recto et le verso. "
            "Extrais les champs suivants au format JSON : "
            "Nom, Prenom, Date_Naissance, Lieu_Naissance, "
            "Numero_CIN (Numéro Carte Identité), Date_Validite (Expiration), "
            "Adresse (souvent au verso), "
            "ID_Parents (Père/Mère si visible au verso). "
            "Si un champ est illisible ou absent, utilise null."
        )
    else:
        return base_prompt + " Extrais tout le texte visible de manière structurée au format JSON."

# ==========================================
# 📱 INTERFACE DE L'APPLICATION
# ==========================================

st.title("💳 Scanner de Documents IA")
st.write("Téléchargez le **Recto** et le **Verso** pour une extraction complète des données.")

# 1. Sélecteur de Type de Document
doc_type = st.radio(
    "Choisissez le type de document :",
    ["🚗 Carte Grise (Certificat d'Immatriculation)", "🆔 Carte Nationale d'Identité (CNI)", "📄 Autre Document"],
    horizontal=True
)

st.divider()

# 2. Zone de Téléchargement (Cote à Cote)
col1, col2 = st.columns(2)

with col1:
    st.subheader("Recto (Face Avant)")
    front_file = st.file_uploader("Télécharger le Recto", type=["jpg", "png", "jpeg"], key="front")
    if front_file:
        st.image(front_file, width=250, caption="Aperçu Recto")

with col2:
    st.subheader("Verso (Face Arrière)")
    back_file = st.file_uploader("Télécharger le Verso (Optionnel)", type=["jpg", "png", "jpeg"], key="back")
    if back_file:
        st.image(back_file, width=250, caption="Aperçu Verso")

# 3. Traitement et Extraction
if front_file:
    # Le bouton pour lancer l'analyse
    if st.button('🚀 Scanner & Extraire les Données', type="primary", use_container_width=True):
        
        # Vérification de la clé API
        if not api_key:
            st.error("❌ Clé API manquante. Veuillez configurer les 'Secrets' sur Streamlit Cloud ou entrer la clé.")
        else:
            with st.spinner('🔍 Analyse des documents en cours... Veuillez patienter.'):
                try:
                    client = OpenAI(api_key=api_key)
                    
                    # Préparation du message pour l'API
                    user_content = [
                        {"type": "text", "text": "Extrais les données de ces images. Combine les informations."}
                    ]

                    # Ajout de l'image Recto
                    base64_front = encode_image_to_base64(front_file)
                    user_content.append({
                        "type": "image_url", 
                        "image_url": {"url": f"data:image/jpeg;base64,{base64_front}"}
                    })

                    # Ajout de l'image Verso (Si elle existe)
                    if back_file:
                        base64_back = encode_image_to_base64(back_file)
                        user_content.append({
                            "type": "image_url", 
                            "image_url": {"url": f"data:image/jpeg;base64,{base64_back}"}
                        })

                    # Appel à l'IA (GPT-4o)
                    response = client.chat.completions.create(
                        model="gpt-4o",
                        response_format={"type": "json_object"},
                        messages=[
                            {"role": "system", "content": get_custom_prompt(doc_type)},
                            {"role": "user", "content": user_content}
                        ],
                        temperature=0.0
                    )

                    # Récupération et affichage du résultat
                    json_str = response.choices[0].message.content
                    data = json.loads(json_str)

                    st.success("✅ Extraction Terminée avec succès !")
                    
                    st.subheader("📋 Données Extraites")

                    # Affichage sous forme de tableau propre
                    df = pd.DataFrame(list(data.items()), columns=["Champ", "Valeur Détectée"])
                    st.table(df)

                    # Option pour voir le JSON brut
                    with st.expander("Voir les données brutes (JSON)"):
                        st.json(data)

                except Exception as e:
                    st.error(f"Une erreur est survenue : {e}")
else:
    st.info("👆 Veuillez télécharger au moins l'image du **Recto** pour commencer.")