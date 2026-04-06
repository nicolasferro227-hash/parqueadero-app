from flask import Flask, render_template, request, redirect
import pandas as pd
from datetime import datetime
import os
import re
import math

app = Flask(__name__, template_folder="templates")

archivo = "registros.csv"
columnas = ["Placa", "Hora Entrada", "Hora Salida", "Tiempo", "Valor"]

# Crear archivo si no existe
if not os.path.exists(archivo):
    pd.DataFrame(columns=columnas).to_csv(archivo, index=False)

def leer():
    return pd.read_csv(archivo, dtype=str).fillna("")

def guardar(df):
    df.astype(str).to_csv(archivo, index=False)

def limpiar(placa):
    return placa.strip().upper().replace(" ", "")

def validar(placa):
    return bool(re.match(r'^[A-Z]{3}[0-9]{3}$', placa) or
                re.match(r'^[A-Z]{3}[0-9]{2}[A-Z]$', placa))

def es_moto(placa):
    return bool(re.match(r'^[A-Z]{3}[0-9]{2}[A-Z]$', placa))

def formato(valor):
    return f"${valor:,.0f}".replace(",", ".")

def calcular(segundos, placa):
    minutos = math.ceil(segundos / 60)

    if segundos >= 8 * 3600:
        return 8000

    tarifa = 60 if es_moto(placa) else 120
    return minutos * tarifa

# -----------------------------
@app.route("/")
def index():
    df = leer()

    activos = df[df["Hora Salida"] == ""]

    total = 0
    for v in df["Valor"]:
        if v != "":
            total += int(v.replace("$", "").replace(".", ""))

    return render_template(
        "index.html",
        data=df.values.tolist(),  # 🔥 IMPORTANTE
        total=formato(total),
        activos=len(activos)
    )

# -----------------------------
@app.route("/entrada", methods=["POST"])
def entrada():
    placa = limpiar(request.form["placa"])

    if not validar(placa):
        return "Placa inválida ❌"

    df = leer()

    if not df[(df["Placa"] == placa) & (df["Hora Salida"] == "")].empty:
        return "Vehículo ya está dentro 🚫"

    hora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    nuevo = pd.DataFrame([[placa, hora, "", "", ""]], columns=columnas)
    df = pd.concat([df, nuevo], ignore_index=True)

    guardar(df)
    return redirect("/")

# -----------------------------
@app.route("/salida", methods=["POST"])
def salida():
    placa = limpiar(request.form["placa"])
    df = leer()

    for i in range(len(df)):
        if df.loc[i, "Placa"] == placa and df.loc[i, "Hora Salida"] == "":
            entrada = datetime.strptime(df.loc[i, "Hora Entrada"], "%Y-%m-%d %H:%M:%S")
            salida = datetime.now()

            tiempo = salida - entrada
            segundos = tiempo.total_seconds()

            horas = int(segundos // 3600)
            minutos = int((segundos % 3600) // 60)

            valor = calcular(segundos, placa)

            df.loc[i, "Hora Salida"] = salida.strftime("%Y-%m-%d %H:%M:%S")
            df.loc[i, "Tiempo"] = f"{horas}h {minutos}min"
            df.loc[i, "Valor"] = formato(valor)

            guardar(df)
            break

    return redirect("/")

# -----------------------------
if __name__ == "__main__":
    app.run(debug=True)