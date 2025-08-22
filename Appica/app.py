from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify, send_from_directory
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import os
from datetime import datetime
from functools import wraps
from datetime import datetime
import pymysql
import pymysql.cursors


app = Flask(__name__)
app.secret_key = 'ica_seguimiento_procesos_2025'
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

MYSQL_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '1234',
    'database': 'ica_seguimiento',
    'port': 3306,
    'charset': 'utf8mb4',
    'cursorclass': pymysql.cursors.DictCursor,
    'autocommit': True
}

def get_db_connection():
    """Create a new database connection"""
    try:
        connection = pymysql.connect(**MYSQL_CONFIG)
        return connection
    except Exception as e:
        return None

def test_db_connection():
    """Test if database connection is working"""
    try:
        connection = get_db_connection()
        if connection is None:
            return False
        
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            result = cursor.fetchone()
        connection.close()
        return True
    except Exception as e:
        return False

# Crear carpeta de uploads si no existe
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# ===== Helpers =====
def safe_float(value, default=0.0):
    if value is None or value == '':
        return default
    try:
        return float(value)
    except (ValueError, TypeError):
        return default

def safe_int(value, default=0):
    if value is None or value == '':
        return default
    try:
        return int(value)
    except (ValueError, TypeError):
        return default

# Decoradores
def login_required(f):
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    decorated_function.__name__ = f.__name__
    return decorated_function

def admin_required(f):
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session or session.get('rol') != 'ADMINISTRADOR':
            flash('Acceso denegado. Se requieren permisos de administrador.')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    decorated_function.__name__ = f.__name__
    return decorated_function

# ===== Rutas =====
@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        hashed_password = generate_password_hash(password)

        conn = pymysql.connect(host='localhost', user='root', password='1234', database='ica_seguimiento')
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM usuarios WHERE username = %s", (username,))
        if cursor.fetchone():
            flash("Usuario ya existe")
            return redirect(url_for('register'))

        cursor.execute("INSERT INTO usuarios (username, password) VALUES (%s, %s)", (username, hashed_password))
        conn.commit()
        cursor.close()
        conn.close()

        return redirect(url_for('login'))

    return render_template('auth/register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        try:
            connection = get_db_connection()
            if connection is None:
                flash('Error de conexión a la base de datos')
                return render_template('auth/login.html')
            
            with connection.cursor() as cursor:
                cursor.execute("SELECT * FROM usuarios WHERE username = %s", (username,))
                user = cursor.fetchone()
            
            if user and check_password_hash(user['password'], password):
                session['user_id'] = user['id']
                session['username'] = user['username']
                session['rol'] = user['rol']
                flash(f'Bienvenido, {user["nombre"]}!')
                connection.close()
                return redirect(url_for('dashboard'))
            else:
                flash('Usuario o contraseña incorrectos')
                
            connection.close()
                
        except Exception as e:
            flash(f'Error de conexión a la base de datos: {str(e)}')
            return render_template('auth/login.html')

    return render_template('auth/login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    try:
        connection = get_db_connection()
        if connection is None:
            flash('Error de conexión a la base de datos')
            return redirect(url_for('login'))
            
        with connection.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) AS total FROM clientes")
            total_clientes = cursor.fetchone()['total']

            cursor.execute("SELECT COUNT(*) AS total FROM procesos")
            total_procesos = cursor.fetchone()['total']

            cursor.execute("SELECT COUNT(*) AS total FROM usuarios")
            total_usuarios = cursor.fetchone()['total']

            cursor.execute("SELECT COUNT(*) AS total FROM documentos")
            total_documentos = cursor.fetchone()['total']

            cursor.execute("SELECT * FROM procesos ORDER BY fecha_creacion DESC LIMIT 5")
            procesos_recientes = cursor.fetchall()
        
        connection.close()

        return render_template(
            'dashboard/dashboard.html',
            total_clientes=total_clientes,
            total_procesos=total_procesos,
            total_usuarios=total_usuarios,
            total_documentos=total_documentos,
            procesos_recientes=procesos_recientes
        )
    except Exception as e:
        print(f"[v0] Dashboard error: {e}")
        flash(f'Error al cargar dashboard: {str(e)}')
        return redirect(url_for('login'))

# ========== RUTAS DE CLIENTES ==========
@app.route('/clientes')
@login_required
def clientes():
    connection = get_db_connection()
    with connection.cursor() as cursor:
        cursor.execute("SELECT * FROM clientes")
        clientes = cursor.fetchall()
    connection.close()
    return render_template('clientes/clientes.html', clientes=clientes)

@app.route('/clientes/crear', methods=['GET', 'POST'])
@login_required
def crear_cliente():
    if request.method == 'POST':
        try:
            data = {
                'nombre': request.form['nombre'].strip(),
                'ancho': safe_float(request.form.get('ancho')),
                'ancho_adicional': safe_float(request.form.get('ancho_adicional')),
                'largo': safe_float(request.form.get('largo')),
                'alto': safe_float(request.form.get('alto')),
                'tipo_caja': request.form['tipo_caja'],
                'cantidad_cajas_estiba': safe_int(request.form.get('cantidad_cajas_estiba'))
            }

            # Validaciones
            if not data['nombre'] or data['ancho'] <= 0 or data['largo'] <= 0 or data['alto'] <= 0 or data['cantidad_cajas_estiba'] <= 0:
                flash('Por favor complete todos los campos requeridos con valores válidos')
                return render_template('clientes/crear_cliente.html')

            # Cálculos
            data['ancho_total'] = data['ancho'] + data['ancho_adicional']
            data['volumen_m3'] = (data['ancho_total'] * data['largo'] * data['alto']) / 1000000
            data['peso_volumetrico'] = data['volumen_m3'] * 167

            connection = get_db_connection()
            with connection.cursor() as cursor:
                cursor.execute("""
                    INSERT INTO clientes (nombre, ancho, ancho_adicional, largo, alto, tipo_caja, cantidad_cajas_estiba, ancho_total, volumen_m3, peso_volumetrico)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                """, (
                    data['nombre'], data['ancho'], data['ancho_adicional'], data['largo'], data['alto'],
                    data['tipo_caja'], data['cantidad_cajas_estiba'], data['ancho_total'],
                    data['volumen_m3'], data['peso_volumetrico']
                ))
            connection.close()

            flash('Cliente creado exitosamente')
            return redirect(url_for('clientes'))
        except Exception as e:
            flash(f'Error al procesar los datos: {str(e)}')

    return render_template('clientes/crear_cliente.html')

@app.route('/clientes/<int:cliente_id>')
@login_required
def ver_cliente(cliente_id):
    connection = get_db_connection()
    with connection.cursor() as cursor:
        cursor.execute("SELECT * FROM clientes WHERE id = %s", (cliente_id,))
        cliente = cursor.fetchone()
    connection.close()

    if not cliente:
        flash('Cliente no encontrado')
        return redirect(url_for('clientes'))
    
    return render_template('clientes/ver_cliente.html', cliente=cliente)


@app.route('/clientes/<int:cliente_id>/editar', methods=['GET', 'POST'])
@login_required
def editar_cliente(cliente_id):
    connection = get_db_connection()
    with connection.cursor() as cursor:
        cursor.execute("SELECT * FROM clientes WHERE id = %s", (cliente_id,))
        cliente = cursor.fetchone()

    if not cliente:
        flash('Cliente no encontrado')
        return redirect(url_for('clientes'))
    
    if request.method == 'POST':
        try:
            data = {
                'nombre': request.form['nombre'].strip(),
                'ancho': safe_float(request.form.get('ancho')),
                'ancho_adicional': safe_float(request.form.get('ancho_adicional')),
                'largo': safe_float(request.form.get('largo')),
                'alto': safe_float(request.form.get('alto')),
                'tipo_caja': request.form['tipo_caja'],
                'cantidad_cajas_estiba': safe_int(request.form.get('cantidad_cajas_estiba'))
            }

            # Validar
            if not data['nombre'] or data['ancho'] <= 0 or data['largo'] <= 0 or data['alto'] <= 0 or data['cantidad_cajas_estiba'] <= 0:
                connection = get_db_connection()
                with connection.cursor() as cursor:
                    cursor.execute("SELECT * FROM tipos_caja")
                    tipos_caja = cursor.fetchall()
                connection.close()
                flash('Por favor complete todos los campos requeridos con valores válidos')
                return render_template('clientes/editar_cliente.html', cliente=cliente, tipos_caja=tipos_caja)

            # Calcular automáticos
            data['ancho_total'] = data['ancho'] + data['ancho_adicional']
            data['volumen_m3'] = (data['ancho_total'] * data['largo'] * data['alto']) / 1000000
            data['peso_volumetrico'] = data['volumen_m3'] * 167

            # Update
            connection = get_db_connection()
            with connection.cursor() as cursor:
                cursor.execute("""
                    UPDATE clientes 
                    SET nombre=%s, ancho=%s, ancho_adicional=%s, largo=%s, alto=%s, tipo_caja=%s, 
                        cantidad_cajas_estiba=%s, ancho_total=%s, volumen_m3=%s, peso_volumetrico=%s
                    WHERE id=%s
                """, (
                    data['nombre'], data['ancho'], data['ancho_adicional'], data['largo'], data['alto'],
                    data['tipo_caja'], data['cantidad_cajas_estiba'], data['ancho_total'],
                    data['volumen_m3'], data['peso_volumetrico'], cliente_id
                ))
            connection.close()

            flash('Cliente actualizado exitosamente')
            return redirect(url_for('ver_cliente', cliente_id=cliente_id))
        except Exception as e:
            flash(f'Error al procesar los datos: {str(e)}')
    
    connection = get_db_connection()
    with connection.cursor() as cursor:
        cursor.execute("SELECT * FROM tipos_caja")
        tipos_caja = cursor.fetchall()
    connection.close()

    return render_template('clientes/editar_cliente.html', cliente=cliente, tipos_caja=tipos_caja)


@app.route('/clientes/<int:cliente_id>/eliminar', methods=['POST'])
@login_required
@admin_required
def eliminar_cliente(cliente_id):
    connection = get_db_connection()
    with connection.cursor() as cursor:
        cursor.execute("DELETE FROM clientes WHERE id = %s", (cliente_id,))
    connection.close()

    flash('Cliente eliminado exitosamente')
    return redirect(url_for('clientes'))


# ========== RUTAS DE PROCESOS ==========
@app.route('/procesos')
@login_required
def procesos():
    connection = get_db_connection()
    with connection.cursor() as cursor:
        cursor.execute("SELECT * FROM procesos ORDER BY fecha_proceso DESC")
        procesos = cursor.fetchall()
    connection.close()
    return render_template('procesos/procesos.html', procesos=procesos)


@app.route('/procesos/crear', methods=['GET', 'POST'])
@login_required
def crear_proceso():
    if request.method == 'POST':
        data = {
            'nombre': request.form['nombre'],
            'fecha_proceso': request.form['fecha_proceso'],
            'usuario_creador': session['user_id'],
            'estado': 'EN_PROCESO'
        }

        connection = get_db_connection()
        with connection.cursor() as cursor:
            cursor.execute("""
                INSERT INTO procesos (nombre, fecha_proceso, usuario_creador, estado)
                VALUES (%s, %s, %s, %s)
            """, (data['nombre'], data['fecha_proceso'], data['usuario_creador'], data['estado']))
        connection.close()

        if cursor.lastrowid:
            flash('Proceso creado exitosamente')
            return redirect(url_for('editar_proceso', proceso_id=cursor.lastrowid))
        else:
            flash('Error al crear proceso')

    from datetime import date
    return render_template('procesos/crear_proceso.html', fecha_hoy=date.today().isoformat())


@app.route('/procesos/<int:proceso_id>')
@login_required
def ver_proceso(proceso_id):
    connection = get_db_connection()
    with connection.cursor() as cursor:
        cursor.execute("SELECT * FROM procesos WHERE id = %s", (proceso_id,))
        proceso = cursor.fetchone()
    connection.close()

    if not proceso:
        flash('Proceso no encontrado')
        return redirect(url_for('procesos'))
    
    return render_template('procesos/ver_proceso.html', proceso=proceso)


@app.route('/procesos/<int:proceso_id>/editar', methods=['GET', 'POST'])
@login_required
def editar_proceso(proceso_id):
    connection = get_db_connection()
    with connection.cursor() as cursor:
        cursor.execute("SELECT * FROM procesos WHERE id = %s", (proceso_id,))
        proceso = cursor.fetchone()

    if not proceso:
        connection.close()
        flash('Proceso no encontrado')
        return redirect(url_for('procesos'))
    
    if proceso['estado'] == 'COMPLETADO':
        connection.close()
        flash('No se puede editar un proceso completado')
        return redirect(url_for('ver_proceso', proceso_id=proceso_id))
    
    if request.method == 'POST':
        try:
            accion = request.form.get('accion')

            if accion == 'guardar':
                proceso_data = {}

                # Campos de texto
                text_fields = ['nombre', 'observaciones', 'orden_pedido_novedades', 
                              'solicitud_ica_nombre', 'solicitud_ica_cedula',
                              'check_carga', 'check_carga_novedades', 'fumigacion_observaciones',
                              'documentacion_lista_observacion', 'proceso_vcc_observaciones',
                              'recepcion_aeropuerto_novedades']
                
                for field in text_fields:
                    value = request.form.get(field, '').strip()
                    if value:
                        proceso_data[field] = value

                # Fecha
                if request.form.get('fecha_proceso'):
                    proceso_data['fecha_proceso'] = request.form.get('fecha_proceso')

                # Checkboxes
                checkbox_fields = ['orden_pedido_check', 'solicitud_ica_check', 'solicitud_fugran_check',
                                 'fumigacion_check', 'documentacion_lista_check', 'aprobado_completo',
                                 'refumigacion_check', 'retirada_carga_check', 'proceso_vcc_check',
                                 'recepcion_aeropuerto_check', 'check_final']
                for field in checkbox_fields:
                    proceso_data[field] = 1 if request.form.get(field) else 0

                # Campos JSON
                if request.form.get('orden_pedido_cultivos'):
                    proceso_data['orden_pedido_cultivos'] = request.form.get('orden_pedido_cultivos')
                if request.form.get('rechazos'):
                    proceso_data['rechazos'] = request.form.get('rechazos')

                # Generar update dinámico
                if proceso_data:
                    set_clause = ", ".join([f"{key} = %s" for key in proceso_data.keys()])
                    values = list(proceso_data.values())
                    values.append(proceso_id)

                    cursor.execute(f"UPDATE procesos SET {set_clause} WHERE id = %s", values)
                    connection.commit()

                    flash('Proceso guardado exitosamente')
                else:
                    flash('No se enviaron datos para actualizar')

            elif accion == 'completar':
                cursor.execute("UPDATE procesos SET estado = 'COMPLETADO' WHERE id = %s", (proceso_id,))
                connection.commit()
                flash('Proceso completado exitosamente')
                connection.close()
                return redirect(url_for('ver_proceso', proceso_id=proceso_id))

        except Exception as e:
            print(f"Error en editar_proceso: {e}")
            flash(f'Error al procesar la solicitud: {str(e)}')

    # Cargar clientes disponibles
    with connection.cursor() as cursor:
        cursor.execute("SELECT * FROM clientes")
        clientes_disponibles = cursor.fetchall()
    connection.close()

    return render_template('procesos/editar_proceso.html', 
                         proceso=proceso, 
                         clientes=clientes_disponibles)

# ========== RUTA: ELIMINAR PROCESO ==========
@app.route('/procesos/<int:proceso_id>/eliminar', methods=['POST'])
@login_required
@admin_required
def eliminar_proceso(proceso_id):
    try:
        connection = get_db_connection()
        with connection.cursor() as cursor:
            cursor.execute("DELETE FROM procesos WHERE id = %s", (proceso_id,))
        connection.commit()
        if cursor.rowcount > 0:
            flash('Proceso eliminado exitosamente')
        else:
            flash('Error al eliminar proceso')
    except Exception as e:
        connection.rollback()
        flash(f'Error en la BD: {str(e)}')
    finally:
        connection.close()
    return redirect(url_for('procesos'))


# ========== RUTAS DE BIBLIOTECA ==========
@app.route('/biblioteca')
@login_required
def biblioteca():
    filtro_documento = request.args.get('documento', '')
    filtro_fecha = request.args.get('fecha', '')
    filtro_proceso = request.args.get('proceso', '')

    connection = get_db_connection()
    query = """
        SELECT d.id, d.nombre_documento, d.fecha_proceso, d.archivo_path,
               t.nombre AS tipo_documento, p.nombre AS proceso, d.usuario_subida
        FROM documentos d
        LEFT JOIN tipos_documento t ON d.tipo_documento = t.id
        LEFT JOIN procesos p ON d.proceso_id = p.id
        WHERE 1=1
    """
    params = []
    if filtro_documento:
        query += " AND d.nombre_documento LIKE %s"
        params.append(f"%{filtro_documento}%")
    if filtro_fecha:
        query += " AND d.fecha_proceso = %s"
        params.append(filtro_fecha)
    if filtro_proceso:
        query += " AND d.proceso_id = %s"
        params.append(filtro_proceso)

    with connection.cursor() as cursor:
        cursor.execute(query, params)
        documentos = cursor.fetchall()

    with connection.cursor() as cursor:
        cursor.execute("SELECT id, nombre FROM tipos_documento ORDER BY nombre ASC")
        tipos_documento = cursor.fetchall()

    with connection.cursor() as cursor:
        cursor.execute("SELECT id, nombre FROM procesos ORDER BY nombre ASC")
        procesos = cursor.fetchall()

    connection.close()
    return render_template('biblioteca/biblioteca.html',
                           documentos=documentos,
                           tipos_documento=tipos_documento,
                           procesos=procesos,
                           filtro_documento=filtro_documento,
                           filtro_fecha=filtro_fecha,
                           filtro_proceso=filtro_proceso)


@app.route('/biblioteca/subir', methods=['GET'])
@login_required
def subir_documento():
    connection = get_db_connection()
    with connection.cursor() as cursor:
        cursor.execute("SELECT id, nombre FROM tipos_documento ORDER BY nombre ASC")
        tipos_documento = cursor.fetchall()

    with connection.cursor() as cursor:
        cursor.execute("SELECT id, nombre FROM procesos ORDER BY nombre ASC")
        procesos = cursor.fetchall()

    connection.close()
    return render_template('biblioteca/subir_documento.html',
                           tipos_documento=tipos_documento,
                           procesos=procesos)


@app.route('/biblioteca/subir', methods=['POST'])
@login_required
def procesar_subir_documento():
    try:
        if 'archivo' not in request.files:
            flash('No se seleccionó archivo', 'error')
            return redirect(url_for('biblioteca'))

        archivo = request.files['archivo']
        if archivo.filename == '':
            flash('No se seleccionó archivo', 'error')
            return redirect(url_for('biblioteca'))

        allowed_extensions = {'pdf', 'doc', 'docx', 'jpg', 'jpeg', 'png'}
        file_ext = archivo.filename.rsplit('.', 1)[1].lower() if '.' in archivo.filename else ''
        if file_ext not in allowed_extensions:
            flash('Tipo de archivo no permitido. Use: PDF, DOC, DOCX, JPG, PNG', 'error')
            return redirect(url_for('biblioteca'))

        # Guardar archivo
        filename = secure_filename(archivo.filename)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_')
        filename = timestamp + filename
        upload_path = app.config['UPLOAD_FOLDER']
        os.makedirs(upload_path, exist_ok=True)
        file_path = os.path.join(upload_path, filename)
        archivo.save(file_path)

        # Insertar en BD
        connection = get_db_connection()
        with connection.cursor() as cursor:
            cursor.execute("""
                INSERT INTO documentos (nombre_documento, tipo_documento, fecha_proceso,
                                        archivo_path, usuario_subida, proceso_id)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (
                request.form.get('nombre_documento', ''),
                request.form.get('tipo_documento', ''),
                request.form.get('fecha_proceso', ''),
                filename,
                session['user_id'],
                request.form.get('proceso_id') if request.form.get('proceso_id') else None
            ))
        connection.commit()
        documento_id = cursor.lastrowid

        # Crear notificación
        with connection.cursor() as cursor:
            cursor.execute("""
                INSERT INTO notificaciones (mensaje, usuario_id, fecha)
                VALUES (%s, %s, NOW())
            """, (f"Nuevo documento '{request.form.get('nombre_documento')}' subido", session['user_id']))
        connection.commit()

        flash('Documento subido exitosamente', 'success')

    except Exception as e:
        connection.rollback()
        flash(f'Error al procesar archivo: {str(e)}', 'error')

    finally:
        connection.close()
    return redirect(url_for('biblioteca'))


@app.route('/biblioteca/descargar/<int:documento_id>')
@login_required
def descargar_documento(documento_id):
    connection = get_db_connection()
    with connection.cursor() as cursor:
        cursor.execute("SELECT * FROM documentos WHERE id = %s", (documento_id,))
        documento = cursor.fetchone()
    connection.close()

    if documento:
        return send_from_directory(app.config['UPLOAD_FOLDER'], documento['archivo_path'], as_attachment=True)
    else:
        flash('Documento no encontrado', 'error')
        return redirect(url_for('biblioteca'))


@app.route('/biblioteca/eliminar/<int:documento_id>', methods=['POST'])
@login_required
def eliminar_documento(documento_id):
    try:
        connection = get_db_connection()
        with connection.cursor() as cursor:
            cursor.execute("SELECT * FROM documentos WHERE id = %s", (documento_id,))
            documento = cursor.fetchone()
        if not documento:
            return jsonify({'success': False, 'message': 'Documento no encontrado'})

        if session['rol'] != 'ADMINISTRADOR' and documento['usuario_subida'] != session['user_id']:
            return jsonify({'success': False, 'message': 'Sin permisos para eliminar este documento'})

        # Eliminar archivo físico
        archivo_path = os.path.join(app.config['UPLOAD_FOLDER'], documento['archivo_path'])
        if os.path.exists(archivo_path):
            os.remove(archivo_path)

        with connection.cursor() as cursor:
            cursor.execute("DELETE FROM documentos WHERE id = %s", (documento_id,))
        connection.commit()
        return jsonify({'success': True, 'message': 'Documento eliminado exitosamente'})

    except Exception as e:
        connection.rollback()
        return jsonify({'success': False, 'message': f'Error: {str(e)}'})
    finally:
        connection.close()


# ========== RUTAS DE DOCUMENTOS ==========
@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

@app.route('/api/notificaciones/documentos')
def notificaciones_documentos():
    try:
        connection = get_db_connection()
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT * FROM documentos 
                WHERE user_id != %s 
                AND timestamp >= NOW() - INTERVAL 5 MINUTE
            """, (session['user_id'],))
            nuevos_documentos = cursor.fetchall()
        connection.close()

        return jsonify({
            'success': True,
            'nuevos_documentos': len(nuevos_documentos),
            'documentos': nuevos_documentos
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/documentos/proceso/<int:proceso_id>')
def api_documentos_proceso(proceso_id):
    try:
        connection = get_db_connection()
        with connection.cursor() as cursor:
            cursor.execute("SELECT * FROM documentos WHERE proceso_id = %s", (proceso_id,))
            documentos = cursor.fetchall()
        connection.close()

        return jsonify({'success': True, 'documentos': documentos})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

# ========== RUTAS DE CUBICAJE ==========
@app.route('/cubicaje-volumen')
def cubicaje_volumen():
    return render_template('cubicaje/cubicaje_volumen.html')

@app.route('/cubicaje-porcentaje')
def cubicaje_porcentaje():
    return render_template('cubicaje/cubicaje_porcentaje.html')

@app.route('/cubicaje-inteligente')
def cubicaje_inteligente():
    return render_template('cubicaje/cubicaje_inteligente.html')

# ========== RUTAS DE USUARIOS ==========
@app.route('/usuarios', methods=['GET', 'POST'])
def usuarios():
    connection = get_db_connection()

    if request.method == 'POST':
        accion = request.form.get('accion')

        if accion == 'crear':
            with connection.cursor() as cursor:
                cursor.execute("""
                    INSERT INTO usuarios (username, password, nombre_completo, email, rol, activo)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """, (
                    request.form['username'],
                    generate_password_hash(request.form['password']),
                    request.form.get('nombre_completo', ''),
                    request.form.get('email', ''),
                    request.form['rol'],
                    1 if 'activo' in request.form else 0
                ))
            connection.commit()
            flash('Usuario creado exitosamente', 'success')

        elif accion == 'editar':
            user_id = request.form['user_id']
            data = [
                request.form['username'],
                request.form.get('nombre_completo', ''),
                request.form.get('email', ''),
                request.form['rol'],
                1 if 'activo' in request.form else 0,
                user_id
            ]
            query = """
                UPDATE usuarios
                SET username=%s, nombre_completo=%s, email=%s, rol=%s, activo=%s
                WHERE id=%s
            """
            with connection.cursor() as cursor:
                cursor.execute(query, data)
            connection.commit()
            flash('Usuario actualizado exitosamente', 'success')

        elif accion == 'eliminar':
            with connection.cursor() as cursor:
                cursor.execute("DELETE FROM usuarios WHERE id=%s", (request.form['user_id'],))
            connection.commit()
            flash('Usuario eliminado exitosamente', 'success')

        return redirect(url_for('usuarios'))

    with connection.cursor() as cursor:
        cursor.execute("SELECT * FROM usuarios")
        usuarios = cursor.fetchall()
    connection.close()
    return render_template('usuarios/usuarios.html', usuarios=usuarios)

@app.route('/usuarios/crear', methods=['GET', 'POST'])
def crear_usuario():
    if request.method == 'POST':
        connection = get_db_connection()
        with connection.cursor() as cursor:
            cursor.execute("""
                INSERT INTO usuarios (username, password, nombre_completo, email, rol, activo)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (
                request.form['username'],
                generate_password_hash(request.form['password']),
                request.form.get('nombre_completo', ''),
                request.form.get('email', ''),
                request.form['rol'],
                1 if request.form.get('activo') else 0
            ))
        connection.commit()
        connection.close()
        flash('Usuario creado exitosamente', 'success')
        return redirect(url_for('usuarios'))

    return render_template('usuarios/crear_usuario.html')

# ========== API CLIENTES ==========
@app.route('/api/clientes')
def api_clientes():
    connection = get_db_connection()
    with connection.cursor() as cursor:
        cursor.execute("SELECT * FROM clientes")
        clientes = cursor.fetchall()
    connection.close()
    return jsonify(clientes)

@app.route('/api/notificaciones')
def get_notificaciones():
    connection = get_db_connection()
    with connection.cursor() as cursor:
        cursor.execute("SELECT * FROM notificaciones WHERE user_id = %s", (session['user_id'],))
        notificaciones = cursor.fetchall()
    connection.close()
    return jsonify(notificaciones)

@app.route('/api/marcar-notificacion/<int:notif_id>', methods=['POST'])
def marcar_notificacion(notif_id):
    connection = get_db_connection()
    with connection.cursor() as cursor:
        cursor.execute("UPDATE notificaciones SET leida = 1 WHERE id = %s", (notif_id,))
    connection.commit()
    connection.close()
    return jsonify({'status': 'success'})

@app.route('/test-db')
def test_database():
    """Test route to check database connection"""
    try:
        connection = get_db_connection()
        if connection is None:
            return jsonify({
                'status': 'error',
                'message': 'Failed to create database connection',
                'config': MYSQL_CONFIG
            })
        
        with connection.cursor() as cursor:
            cursor.execute("SELECT VERSION()")
            version = cursor.fetchone()
            cursor.execute("SELECT DATABASE()")
            database = cursor.fetchone()
        
        connection.close()
        
        return jsonify({
            'status': 'success',
            'mysql_version': version,
            'current_database': database,
            'connection_type': 'PyMySQL Direct Connection'
        })
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'error': str(e),
            'error_type': str(type(e))
        })

if __name__ == '__main__':    
    app.run(debug=True, port=5000)
