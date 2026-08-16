from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
import psycopg2
import psycopg2.extras
import config


app = Flask(__name__)
app.secret_key = config.SECRET_KEY


# CONEXIÓN CON POSTGRESQL / SUPABASE

def get_db_connection():
    return psycopg2.connect(config.DATABASE_URL)


# INICIO

@app.route("/")
def inicio():
    return render_template("index.html")


# REGISTRO

@app.route("/registro", methods=["GET", "POST"])
def registro():

    if request.method == "POST":

        nombre = request.form["nombre"]
        correo = request.form["correo"]
        password = request.form["password"]

        password_encriptada = generate_password_hash(password)

        conn = get_db_connection()
        cursor = conn.cursor()

        # Verificar si el correo ya existe
        cursor.execute(
            "SELECT id FROM usuarios WHERE correo = %s",
            (correo,)
        )

        usuario_existente = cursor.fetchone()

        if usuario_existente:
            cursor.close()
            conn.close()

            flash("Ese correo ya está registrado.")
            return redirect(url_for("registro"))

        # Registrar usuario
        cursor.execute(
            """
            INSERT INTO usuarios (nombre, correo, password)
            VALUES (%s, %s, %s)
            """,
            (nombre, correo, password_encriptada)
        )

        conn.commit()

        cursor.close()
        conn.close()

        flash("Usuario registrado correctamente.")

        return redirect(url_for("login"))

    return render_template("registro.html")


# LOGIN

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        correo = request.form["correo"]
        password = request.form["password"]

        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT id, nombre, correo, password
            FROM usuarios
            WHERE correo = %s
            """,
            (correo,)
        )

        usuario = cursor.fetchone()

        cursor.close()
        conn.close()

        if usuario:

            if check_password_hash(usuario[3], password):

                session["id"] = usuario[0]
                session["nombre"] = usuario[1]

                return redirect(url_for("dashboard"))

            else:
                flash("Contraseña incorrecta.")

        else:
            flash("El usuario no existe.")

    return render_template("login.html")


# DASHBOARD

@app.route("/dashboard")
def dashboard():

    if "id" not in session:
        return redirect(url_for("login"))

    return render_template(
        "dashboard.html",
        nombre=session["nombre"]
    )


# DIARIO

@app.route("/diario", methods=["GET", "POST"])
def diario():

    if "id" not in session:
        return redirect(url_for("login"))

    conn = get_db_connection()
    cursor = conn.cursor()

    if request.method == "POST":

        titulo = request.form["titulo"]
        contenido = request.form["contenido"]

        cursor.execute(
            """
            INSERT INTO diario (usuario_id, titulo, contenido)
            VALUES (%s, %s, %s)
            """,
            (session["id"], titulo, contenido)
        )

        conn.commit()

        flash("Anotación guardada correctamente.")

    cursor.execute(
        """
        SELECT id, titulo, contenido, fecha
        FROM diario
        WHERE usuario_id = %s
        ORDER BY fecha DESC
        """,
        (session["id"],)
    )

    notas = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        "diario.html",
        nombre=session["nombre"],
        notas=notas
    )


# MINDFULNESS

@app.route("/mindfulness")
def mindfulness():

    if "id" not in session:
        return redirect(url_for("login"))

    return render_template(
        "mindfulness.html",
        nombre=session["nombre"]
    )


# RESPIRACIÓN

@app.route("/respiracion")
def respiracion():

    if "id" not in session:
        return redirect(url_for("login"))

    return render_template(
        "respiracion.html",
        nombre=session["nombre"]
    )

# TÉCNICAS DE RESPIRACIÓN

@app.route("/tecnicas_respiracion")
def tecnicas_respiracion():

    if "id" not in session:
        return redirect(url_for("login"))

    return render_template(
        "tecnicas_respiracion.html",
        nombre=session["nombre"]
    )

# PERFIL

@app.route("/perfil", methods=["GET", "POST"])
def perfil():

    if "id" not in session:
        return redirect(url_for("login"))

    conn = get_db_connection()
    cursor = conn.cursor()

    if request.method == "POST":

        nombre = request.form["nombre"].strip()

        if nombre == "":
            flash("El nombre no puede estar vacío.")

        else:

            cursor.execute(
                """
                UPDATE usuarios
                SET nombre = %s
                WHERE id = %s
                """,
                (nombre, session["id"])
            )

            conn.commit()

            session["nombre"] = nombre

            flash("Perfil actualizado correctamente.")

    # Obtener información del usuario
    cursor.execute(
        """
        SELECT nombre, correo
        FROM usuarios
        WHERE id = %s
        """,
        (session["id"],)
    )

    usuario = cursor.fetchone()

    # Contar notas
    cursor.execute(
        """
        SELECT COUNT(*)
        FROM diario
        WHERE usuario_id = %s
        """,
        (session["id"],)
    )

    total_notas = cursor.fetchone()[0]

    cursor.close()
    conn.close()

    return render_template(
        "perfil.html",
        usuario=usuario,
        total_notas=total_notas
    )


# CERRAR SESIÓN

@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("inicio"))


# ERROR 404

@app.errorhandler(404)
def pagina_no_encontrada(error):

    return render_template("404.html"), 404


# EDITAR NOTA

@app.route("/editar_nota/<int:id>", methods=["GET", "POST"])
def editar_nota(id):

    if "id" not in session:
        return redirect(url_for("login"))

    conn = get_db_connection()
    cursor = conn.cursor()

    if request.method == "POST":

        titulo = request.form["titulo"]
        contenido = request.form["contenido"]

        cursor.execute(
            """
            UPDATE diario
            SET titulo = %s,
                contenido = %s
            WHERE id = %s
            AND usuario_id = %s
            """,
            (titulo, contenido, id, session["id"])
        )

        conn.commit()

        cursor.close()
        conn.close()

        flash("Anotación actualizada correctamente.")

        return redirect(url_for("diario"))

    cursor.execute(
        """
        SELECT id, titulo, contenido
        FROM diario
        WHERE id = %s
        AND usuario_id = %s
        """,
        (id, session["id"])
    )

    nota = cursor.fetchone()

    cursor.close()
    conn.close()

    if not nota:
        return redirect(url_for("diario"))

    return render_template(
        "editar_nota.html",
        nota=nota,
        nombre=session["nombre"]
    )


# ELIMINAR NOTA

@app.route("/eliminar_nota/<int:id>")
def eliminar_nota(id):

    if "id" not in session:
        return redirect(url_for("login"))

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        DELETE FROM diario
        WHERE id = %s
        AND usuario_id = %s
        """,
        (id, session["id"])
    )

    conn.commit()

    cursor.close()
    conn.close()

    flash("Anotación eliminada.")

    return redirect(url_for("diario"))


# EJECUTAR APLICACIÓN

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True
    )
    