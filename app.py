from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_mysqldb import MySQL
from werkzeug.security import generate_password_hash, check_password_hash
import config

app = Flask(__name__)

app.config["MYSQL_HOST"] = config.MYSQL_HOST
app.config["MYSQL_USER"] = config.MYSQL_USER
app.config["MYSQL_PASSWORD"] = config.MYSQL_PASSWORD
app.config["MYSQL_DB"] = config.MYSQL_DB
app.secret_key = config.SECRET_KEY

mysql = MySQL(app)


@app.route("/")
def inicio():
    return render_template("index.html")


@app.route("/registro", methods=["GET", "POST"])
def registro():

    if request.method == "POST":

        nombre = request.form["nombre"]
        correo = request.form["correo"]
        password = request.form["password"]

        password_encriptada = generate_password_hash(password)

        cursor = mysql.connection.cursor()

        # Verificar si el correo ya existe
        cursor.execute(
            "SELECT id FROM usuarios WHERE correo=%s",
            (correo,)
        )

        usuario_existente = cursor.fetchone()

        if usuario_existente:
            cursor.close()
            flash("Ese correo ya está registrado.")
            return redirect(url_for("registro"))

        # Registrar usuario
        cursor.execute(
            """
            INSERT INTO usuarios(nombre, correo, password)
            VALUES(%s,%s,%s)
            """,
            (nombre, correo, password_encriptada),
        )

        mysql.connection.commit()
        cursor.close()

        flash("Usuario registrado correctamente.")

        return redirect(url_for("login"))

    return render_template("registro.html")


@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        correo = request.form["correo"]
        password = request.form["password"]

        cursor = mysql.connection.cursor()

        cursor.execute(
            "SELECT * FROM usuarios WHERE correo=%s",
            (correo,)
        )

        usuario = cursor.fetchone()

        cursor.close()

        if usuario:

            if check_password_hash(usuario[3], password):

                session["id"] = usuario[0]
                session["nombre"] = usuario[1]

                return redirect(url_for("dashboard"))

            else:
                flash("Contraseña incorrecta")

        else:
            flash("El usuario no existe")

    return render_template("login.html")


@app.route("/dashboard")
def dashboard():

    if "id" not in session:
        return redirect(url_for("login"))

    return render_template(
        "dashboard.html",
        nombre=session["nombre"]
    )


@app.route("/diario", methods=["GET", "POST"])
def diario():

    if "id" not in session:
        return redirect(url_for("login"))

    cursor = mysql.connection.cursor()

    if request.method == "POST":

        titulo = request.form["titulo"]
        contenido = request.form["contenido"]

        cursor.execute(
            """
            INSERT INTO diario(usuario_id, titulo, contenido)
            VALUES(%s,%s,%s)
            """,
            (session["id"], titulo, contenido)
        )

        mysql.connection.commit()

        flash("Anotación guardada correctamente.")

    cursor.execute(
        """
        SELECT id, titulo, contenido, fecha
        FROM diario
        WHERE usuario_id=%s
        ORDER BY fecha DESC
        """,
        (session["id"],)
    )

    notas = cursor.fetchall()

    cursor.close()

    return render_template(
        "diario.html",
        nombre=session["nombre"],
        notas=notas
    )


@app.route("/mindfulness")
def mindfulness():

    if "id" not in session:
        return redirect(url_for("login"))

    return render_template(
        "mindfulness.html",
        nombre=session["nombre"]
    )


@app.route("/respiracion")
def respiracion():

    if "id" not in session:
        return redirect(url_for("login"))

    return render_template(
        "respiracion.html",
        nombre=session["nombre"]
    )
    
@app.route("/perfil", methods=["GET", "POST"])
def perfil():

    if "id" not in session:
        return redirect(url_for("login"))

    cursor = mysql.connection.cursor()

    if request.method == "POST":

        nombre = request.form["nombre"].strip()

        if nombre == "":
            flash("El nombre no puede estar vacío.")
        else:
            cursor.execute(
                """
                UPDATE usuarios
                SET nombre=%s
                WHERE id=%s
                """,
                (nombre, session["id"])
            )

            mysql.connection.commit()

            session["nombre"] = nombre

            flash("Perfil actualizado correctamente.")

    # Obtener información del usuario
    cursor.execute(
        """
        SELECT nombre, correo
        FROM usuarios
        WHERE id=%s
        """,
        (session["id"],)
    )

    usuario = cursor.fetchone()

    # Contar las notas del usuario
    cursor.execute(
        """
        SELECT COUNT(*)
        FROM diario
        WHERE usuario_id=%s
        """,
        (session["id"],)
    )

    total_notas = cursor.fetchone()[0]

    cursor.close()

    return render_template(
        "perfil.html",
        usuario=usuario,
        total_notas=total_notas
    )


@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("inicio"))


@app.errorhandler(404)
def pagina_no_encontrada(error):

    return render_template("404.html"), 404

@app.route("/editar_nota/<int:id>", methods=["GET", "POST"])
def editar_nota(id):

    if "id" not in session:
        return redirect(url_for("login"))

    cursor = mysql.connection.cursor()

    if request.method == "POST":

        titulo = request.form["titulo"]
        contenido = request.form["contenido"]

        cursor.execute(
            """
            UPDATE diario
            SET titulo=%s, contenido=%s
            WHERE id=%s AND usuario_id=%s
            """,
            (titulo, contenido, id, session["id"])
        )

        mysql.connection.commit()
        cursor.close()

        flash("Anotación actualizada correctamente.")

        return redirect(url_for("diario"))

    cursor.execute(
        """
        SELECT id, titulo, contenido
        FROM diario
        WHERE id=%s AND usuario_id=%s
        """,
        (id, session["id"])
    )

    nota = cursor.fetchone()

    cursor.close()

    if not nota:
        return redirect(url_for("diario"))

    return render_template(
        "editar_nota.html",
        nota=nota,
        nombre=session["nombre"]
    )


@app.route("/eliminar_nota/<int:id>")
def eliminar_nota(id):

    if "id" not in session:
        return redirect(url_for("login"))

    cursor = mysql.connection.cursor()

    cursor.execute(
        """
        DELETE FROM diario
        WHERE id=%s AND usuario_id=%s
        """,
        (id, session["id"])
    )

    mysql.connection.commit()

    cursor.close()

    flash("Anotación eliminada.")

    return redirect(url_for("diario"))


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True
    )
    
    