from flask import Flask, request, redirect, session
import pandas as pd
from datetime import datetime
import os
import re
import math

app = Flask(__name__)
app.secret_key = "clave_secreta"

# -----------------------------
# ARCHIVOS
# -----------------------------
usuarios_file = "usuarios.csv"

if not os.path.exists(usuarios_file):
    pd.DataFrame(columns=["usuario", "password"]).to_csv(usuarios_file, index=False)

def leer_usuarios():
    return pd.read_csv(usuarios_file, dtype=str).fillna("")

def guardar_usuarios(df):
    df.astype(str).to_csv(usuarios_file, index=False)

def archivo_usuario(usuario):
    return f"{usuario}_registros.csv"

# -----------------------------
# FUNCIONES VEHICULO
# -----------------------------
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
# LOGIN
# -----------------------------
@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = request.form["usuario"]
        pwd = request.form["password"]

        df = leer_usuarios()

        if not df[(df["usuario"] == user) & (df["password"] == pwd)].empty:
            session["user"] = user
            return redirect("/dashboard")
        else:
            return "Usuario incorrecto ❌"

    return """
    <h2>Login</h2>
    <form method="post">
        <input name="usuario" placeholder="Usuario">
        <input name="password" type="password" placeholder="Contraseña">
        <button>Ingresar</button>
    </form>
    <a href='/registro'>Crear cuenta</a>
    """

# -----------------------------
# REGISTRO
# -----------------------------
@app.route("/registro", methods=["GET", "POST"])
def registro():
    if request.method == "POST":
        user = request.form["usuario"]
        pwd = request.form["password"]

        df = leer_usuarios()

        nuevo = pd.DataFrame([[user, pwd]], columns=["usuario", "password"])
        df = pd.concat([df, nuevo], ignore_index=True)

        guardar_usuarios(df)
        return redirect("/")

    return """
    <h2>Registro</h2>
    <form method="post">
        <input name="usuario" placeholder="Usuario">
        <input name="password" type="password" placeholder="Contraseña">
        <button>Registrar</button>
    </form>
    """

# -----------------------------
# DASHBOARD
# -----------------------------
@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect("/")

    user = session["user"]
    archivo = archivo_usuario(user)

    columnas = ["Placa", "Hora Entrada", "Hora Salida", "Tiempo", "Valor"]

    if not os.path.exists(archivo):
        pd.DataFrame(columns=columnas).to_csv(archivo, index=False)

    df = pd.read_csv(archivo, dtype=str).fillna("")

    activos = len(df[df["Hora Salida"] == ""])

    total = 0
    for v in df["Valor"]:
        if v != "":
            total += int(v.replace("$", "").replace(".", ""))

    filas = ""
    for _, row in df.iterrows():
        filas += f"""
        <tr>
            <td>{row['Placa']}</td>
            <td>{row['Hora Entrada']}</td>
            <td>{row['Hora Salida']}</td>
            <td>{row['Tiempo']}</td>
            <td>{row['Valor']}</td>
        </tr>
        """

    return f"""
    <h2>Cliente: {user}</h2>
    <h3>Activos: {activos} | Total: {formato(total)}</h3>

    <form action="/entrada" method="post">
        <input name="placa" placeholder="Placa">
        <button>Entrada</button>
    </form>

    <form action="/salida" method="post">
        <input name="placa" placeholder="Placa">
        <button>Salida</button>
    </form>

    <br><a href='/logout'>Cerrar sesión</a>

    <table border="1">
    <tr>
    <th>Placa</th><th>Entrada</th><th>Salida</th><th>Tiempo</th><th>Valor</th>
    </tr>
    {filas}
    </table>
    """

# -----------------------------
# ENTRADA
# -----------------------------
@app.route("/entrada", methods=["POST"])
def entrada():
    user = session["user"]
    archivo = archivo_usuario(user)

    df = pd.read_csv(archivo, dtype=str).fillna("")

    placa = limpiar(request.form["placa"])

    if not validar(placa):
        return "Placa inválida"

    hora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    nuevo = pd.DataFrame([[placa, hora, "", "", ""]],
                         columns=["Placa", "Hora Entrada", "Hora Salida", "Tiempo", "Valor"])

    df = pd.concat([df, nuevo], ignore_index=True)
    df.to_csv(archivo, index=False)

    return redirect("/dashboard")

# -----------------------------
# SALIDA
# -----------------------------
@app.route("/salida", methods=["POST"])
def salida():
    user = session["user"]
    archivo = archivo_usuario(user)

    df = pd.read_csv(archivo, dtype=str).fillna("")

    placa = limpiar(request.form["placa"])

    for i in range(len(df)):
        if df.loc[i, "Placa"] == placa and df.loc[i, "Hora Salida"] == "":
            entrada = datetime.strptime(df.loc[i, "Hora Entrada"], "%Y-%m-%d %H:%M:%S")
            salida = datetime.now()

            segundos = (salida - entrada).total_seconds()

            valor = calcular(segundos, placa)

            df.loc[i, "Hora Salida"] = salida.strftime("%Y-%m-%d %H:%M:%S")
            df.loc[i, "Tiempo"] = str(int(segundos//60)) + " min"
            df.loc[i, "Valor"] = formato(valor)

            break

    df.to_csv(archivo, index=False)
    return redirect("/dashboard")

# -----------------------------
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

# -----------------------------
if __name__ == "__main__":
    app.run(debug=True)