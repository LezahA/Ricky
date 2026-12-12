#!/usr/bin/python3

import os
import json
import time
import random
import numpy as np
from sklearn.preprocessing import LabelEncoder
# Modelo
from sklearn.svm import LinearSVC
# Para validacion cruzada estratificada
from sklearn.model_selection import StratifiedKFold, cross_validate
from sklearn.pipeline import Pipeline
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    classification_report
)
# Para probar manejo de contextos
import re


# Banner inicial
print("\n----------------------------------------------------------------")
print("Ricky Chatbot Copyright (C) 2026  Hazel Azucena Calderon Bonilla")
print("                                  Hazel Metzi Calderon Bonilla")
print("This program comes with ABSOLUTELY NO WARRANTY.")
print("This is free software, and you are welcome to redistribute it")
print("under certain conditions.")
print("----------------------------------------------------------------")

# Hacer que intents.json sea cargado por ruta absoluta
rutaCerebro = os.path.dirname(os.path.abspath(__file__))
rutaIntents = os.path.join(rutaCerebro, "intents.json")

# Importar datos
with open(rutaIntents, 'r',encoding='utf-8') as dataset:
    data = json.load(dataset)

# Variables
tags = []
preguntas = []
respuestas = {}
contextoReq = {}
contextoSet = {}
contextoActual = None

# Preparar dataset
for intent in data.get("intents", []):
    tag = intent.get("tag")
    patterns = intent.get("patterns", [])
    responseIntent = intent.get("responses", [])

    # Validar si no hay tag
    if not tag:
        print("Warning: intent sin tag")
        continue
    # Validar si no hay preguntas
    if not patterns:
        print(f"Warning: {tag} sin preguntas")
        continue
    # Validar si no hay respuestas
    if not responseIntent:
        print(f"Warning: {tag} sin respuestas")
    # Validar si hay menos de 3 preguntas
    if len(patterns) < 3:
        print(f"Warning: {tag} tiene menos de 3 preguntas")

    respuestas[tag] = responseIntent

    # Guardar configuración de contextos 
    contextoSet[tag] = intent.get("setContext", None)
    contextoReq[tag] = intent.get("requiredContext", None)

    for pattern in patterns:
        if not isinstance(pattern, str) or not pattern.strip():
            print(f"Warning: patrón inválido en {tag}")
            continue

        preguntas.append(pattern)
        tags.append(tag)

# Comprobar que existan datos
if not preguntas:
    raise ValueError("No hay preguntas válidas para entrenar.")

if len(set(tags)) < 2:
    raise ValueError("Se necesitan al menos dos intents diferentes.")

# Codificar etiquetas
labelEncoder = LabelEncoder()
y = labelEncoder.fit_transform(tags)

print(f"Total de preguntas: {len(preguntas)}")
print(f"Total de intents: {len(labelEncoder.classes_)}")

# Pipeline con vectorizador y modelo
pipeline = Pipeline([
    ("tfidf", TfidfVectorizer(
        ngram_range=(1, 2),
        sublinear_tf=True,
        lowercase=True,
        strip_accents="unicode"
    )),
    ("modelo", LinearSVC(
        C=1.38,
        class_weight="balanced",
        max_iter=4000,
        dual="auto"
    ))
])

# Validación cruzada (nomas para evaluacion del pipeline)
cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

resultados = cross_validate(
    pipeline,
    preguntas,
    y,
    cv=cv,
    scoring={
        "accuracy": "accuracy", "f1_macro": "f1_macro"},
    n_jobs=-1
)

print("\nValidación cruzada ")
print(f"Accuracy: {resultados['test_accuracy'].mean():.3f} ± {resultados['test_accuracy'].std():.3f}")
print(f"F1 Macro:{resultados['test_f1_macro'].mean():.3f} ± {resultados['test_f1_macro'].std():.3f}")

# Entrenar modelo
pipeline.fit(preguntas,y)

print("\nModelo final entrenado correctamente :)")

# Funcion para resolver el contexto de la edad
def resolverContextoEdad(texto):
    # Entrada como parametro
    t = texto.lower()

    # Buscar y clasificar por coincidencia de texto
    if any (p in t for p in ["bebe", "bebé", "recien nacido", "recién nacido", "lactante", "gatito", "cachorro"]): 
        return "alimentacionGatoGatito"
    if any (p in t for p in ["joven", "año y medio"]):
        return "alimentacionGatoJoven"
    if any (p in t for p in ["adulto", "adulta"]):
        return "alimentaciongatoAdulto"
    if any (p in t for p in ["maduro", "madura", "senior"]):
        return "alimentaciongatoMayor"
    if any(p in t for p in ["viejito", "viejita", "anciano", "anciana", "geriatrico", "geriátrico", "super senior"]):
        return "alimentacionGatoMaster"

    # Detectar meses
    matchMeses = re.search(r"(\d+)\s*mes", t)
    if matchMeses:
        meses = int(matchMeses.group(1))
        if meses <= 6:
            return "alimentacionGatoGatito"
        elif meses <= 24:
            return "alimentacionGatoJoven"

    # Detectar años
    matchAnios = re.search(r"(\d+)\s*año", t)

    if matchAnios:
        anios = int(matchAnios.group(1))
        if anios <= 2:
            return "alimentacionGatoJoven"
        elif anios <= 6:
            return "alimentacionGatoAdulto"
        elif anios <= 10:
            return "alimentacionGatoMayor"
        else:
            return "alimentacionGatoMaster"

    return None

# Funcion para resolver genero
def resolverContextoGenero(texto):
    # Entrada como parametro
    t = texto.lower()

    if any(p in t for p in ["macho", "niño", "varon", "varón"]):
        return "cuidadosCastracionMacho"
    if any(p in t for p in ["hembra", "niña", "mujer"]):
        return "cuidadosesterilizacionHembra"
    return None

# Funcion responder
def responder(textoEntrada, umbral=-0.25, margenMin=0.25):
    global contextoActual

    # Con strip para limpiar posibles espacios en blanco
    textoEntrada = str(textoEntrada).strip()

    # Esperar de 2 a 3 segundos
    time.sleep(random.randint(2, 3))

    # Por si el usuario no escribe nada
    if not textoEntrada:
        return "No escribiste ninguna pregunta. ¿En qué puedo ayudarte?"

    # Si hay un contexto activo, intentar resolver primero la respuesta corta
    tagContexto = None
    if contextoActual == "esperandoEdadGato":
        tagContexto = resolverContextoEdad(textoEntrada)
    elif contextoActual == "generoGato":
        tagContexto = resolverContextoGenero(textoEntrada)

    if tagContexto and tagContexto in respuestas:
        contextoActual = contextoSet.get(tagContexto, None)
        return random.choice(respuestas[tagContexto])

    # Si no era una respuesta al contexto (o no había contexto), usar el modelo SVM

    # Extraer del pipeline el vectorizador y el modelo
    vectorizador = pipeline.named_steps["tfidf"]
    modeloSVC = pipeline.named_steps["modelo"]

    # Mandar entrada de usuario a vectorizador
    entradaUsuario = vectorizador.transform([textoEntrada])

    # Por si el modelo no entiende la entrada del usuario
    if entradaUsuario.nnz == 0:
        return "Que me estas queriendo decir?..."

    # Obtener probabilidades
    scores = modeloSVC.decision_function(entradaUsuario)[0]

    indice_pred = int(np.argmax(scores))
    confianza = float(scores[indice_pred])

    scoresOrdenados = np.sort(scores)[::-1]
    margen = float(scoresOrdenados[0] - scoresOrdenados[1])
    if confianza < umbral and margen < margenMin:
        return "No estoy seguro de haber entendido. ¿Puedes reformularlo?"

    # Obtener el tag predicho
    tagPredicho = labelEncoder.inverse_transform([indice_pred])[0]

    opciones = respuestas.get(tagPredicho, [])

    if opciones:
        contextoActual = contextoSet.get(tagPredicho, None)
        return random.choice(opciones)
    else:
        return "Lo siento, no tengo respuesta para eso"
    
