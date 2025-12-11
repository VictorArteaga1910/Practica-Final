from flask import Flask, render_template, jsonify, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import os
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'clave_secreta_super_segura' 

# --- CONFIGURACIÓN ---
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///tienda.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Configuración para subir imágenes
UPLOAD_FOLDER = 'static/uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
# Crear carpeta de subidas si no existe
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

db = SQLAlchemy(app)

# --- MODELOS DE BASE DE DATOS ---

class Category(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)

class Producto(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    price = db.Column(db.Float, nullable=False)
    image = db.Column(db.String(200), nullable=False)
    category = db.Column(db.String(50), nullable=False)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)
    address = db.Column(db.String(200), nullable=True)
    phone = db.Column(db.String(20), nullable=True)

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    total_amount = db.Column(db.Float, nullable=False)
    date_created = db.Column(db.DateTime, default=datetime.now)
    status = db.Column(db.String(20), default='Pagado')
    shipping_address = db.Column(db.String(200), nullable=True)
    notes = db.Column(db.String(500), nullable=True) # Notas del cliente
    payment_method = db.Column(db.String(50), default='Desconocido')
    
    items = db.relationship('OrderItem', backref='order', lazy=True)
    user = db.relationship('User', backref=db.backref('orders', lazy=True))

class OrderItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('order.id'), nullable=False)
    product_name = db.Column(db.String(100), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    price = db.Column(db.Float, nullable=False)
    image = db.Column(db.String(200), nullable=True) # Imagen del producto comprado


# --- RUTAS PÚBLICAS Y DE CLIENTE ---

@app.route('/')
def home():
    user_name = session.get('user_name')
    is_admin = session.get('is_admin', False)
    categorias = Category.query.all()
    return render_template('index.html', user_name=user_name, is_admin=is_admin, categorias=categorias)

@app.route('/checkout.html')
def checkout():
    if 'user_id' not in session:
        flash("Por favor inicia sesión para comprar", "error")
        return redirect(url_for('login'))
    return render_template('checkout.html')

# RUTA PARA VER DETALLES DE LA ORDEN
@app.route('/orden/<int:order_id>')
def ver_orden(order_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    order = Order.query.get_or_404(order_id)
    
    # Seguridad: Solo puede verla el dueño de la orden O el administrador
    if order.user_id != session['user_id'] and not session.get('is_admin'):
        flash("No tienes permiso para ver esta orden", "error")
        return redirect(url_for('home'))
        
    return render_template('orden_detalle.html', order=order)

@app.route('/perfil', methods=['GET', 'POST'])
def perfil():
    if 'user_id' not in session: return redirect(url_for('login'))
    user = User.query.get(session['user_id'])
    if request.method == 'POST':
        user.name = request.form['name']
        user.address = request.form['address']
        user.phone = request.form['phone']
        if request.form.get('password'):
            user.password = generate_password_hash(request.form['password'])
        db.session.commit()
        session['user_name'] = user.name
        flash("Datos actualizados correctamente", "success")
        return redirect(url_for('perfil'))
    return render_template('perfil.html', user=user)

@app.route('/mis-compras')
def mis_compras():
    if 'user_id' not in session:
        flash("Debes iniciar sesión", "error")
        return redirect(url_for('login'))
    my_orders = Order.query.filter_by(user_id=session['user_id']).order_by(Order.date_created.desc()).all()
    return render_template('mis_compras.html', orders=my_orders)


# --- AUTENTICACIÓN ---

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        if User.query.filter_by(email=email).first():
            flash("El correo ya está registrado", "error")
            return redirect(url_for('register'))
        hashed_pw = generate_password_hash(password)
        new_user = User(name=name, email=email, password=hashed_pw)
        db.session.add(new_user)
        db.session.commit()
        flash("¡Registro exitoso! Inicia sesión.", "success")
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password, password):
            session['user_id'] = user.id
            session['user_name'] = user.name
            session['is_admin'] = user.is_admin
            if user.is_admin: return redirect(url_for('admin_panel'))
            return redirect(url_for('home'))
        else:
            flash("Credenciales incorrectas", "error")
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('home'))

# --- API (JAVASCRIPT) ---

@app.route('/api/products')
def get_products():
    productos = Producto.query.all()
    return jsonify([{
        'id': p.id,
        'title': p.title,
        'price': p.price,
        'image': p.image,
        'category': p.category
    } for p in productos])

@app.route('/api/save_order', methods=['POST'])
def save_order():
    if 'user_id' not in session:
        return jsonify({'error': 'Usuario no logueado'}), 401
    
    user = User.query.get(session['user_id'])
    data = request.json
    
    # Lógica para determinar el método y estado
    payment_id = data.get('payment_id')
    
    estado_inicial = 'Pagado'
    metodo_guardado = 'PayPal / Tarjeta' # Valor por defecto

    if payment_id == 'PAGO_EFECTIVO':
        estado_inicial = 'Pago Pendiente'
        metodo_guardado = 'Efectivo' # <--- Identificamos que es efectivo

    try:
        new_order = Order(
            user_id=session['user_id'], 
            total_amount=data.get('total', 0),
            shipping_address=user.address,
            notes=data.get('notes', ''),
            status=estado_inicial,
            payment_method=metodo_guardado # <--- Guardamos el dato aquí
        )
        db.session.add(new_order)
        db.session.commit()
        
        # (El resto del código de agrupar productos sigue igual...)
        grouped_items = {}
        raw_items = data.get('items', [])
        
        for item in raw_items:
            product_id = item.get('id')
            if product_id in grouped_items:
                grouped_items[product_id]['quantity'] += 1
            else:
                grouped_items[product_id] = {
                    'title': item['title'], 'price': item['price'],
                    'image': item.get('image'), 'quantity': 1
                }
        
        for pid, info in grouped_items.items():
            db.session.add(OrderItem(
                order_id=new_order.id,
                product_name=info['title'],
                price=info['price'],
                quantity=info['quantity'],
                image=info['image']
            ))
            
        db.session.commit()
        return jsonify({'message': 'Orden guardada', 'order_id': new_order.id})
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

# --- ADMIN PANEL ---

@app.route('/admin')
def admin_panel():
    if not session.get('is_admin'):
        flash("Acceso denegado", "error")
        return redirect(url_for('home'))
    orders = Order.query.order_by(Order.date_created.desc()).all()
    return render_template('admin.html', orders=orders)

@app.route('/admin/categorias', methods=['GET', 'POST'])
def admin_categorias():
    if not session.get('is_admin'): return redirect(url_for('home'))
    if request.method == 'POST':
        nombre_cat = request.form['name']
        if not Category.query.filter_by(name=nombre_cat).first():
            db.session.add(Category(name=nombre_cat))
            db.session.commit()
            flash("Categoría agregada", "success")
        else:
            flash("La categoría ya existe", "error")
        return redirect(url_for('admin_categorias'))
    categorias = Category.query.all()
    return render_template('admin_categorias.html', categorias=categorias)

@app.route('/admin/categoria/eliminar/<int:id>')
def eliminar_categoria(id):
    if not session.get('is_admin'): return redirect(url_for('home'))
    cat = Category.query.get_or_404(id)
    db.session.delete(cat)
    db.session.commit()
    flash("Categoría eliminada", "success")
    return redirect(url_for('admin_categorias'))

@app.route('/admin/productos')
def admin_productos():
    if not session.get('is_admin'): return redirect(url_for('home'))
    productos = Producto.query.all()
    return render_template('admin_productos.html', productos=productos)

@app.route('/admin/producto/nuevo', methods=['GET', 'POST'])
def nuevo_producto():
    if not session.get('is_admin'): return redirect(url_for('home'))
    categorias = Category.query.all()
    if request.method == 'POST':
        title = request.form['title']
        price = float(request.form['price'])
        category = request.form['category']
        image_file = request.files.get('image_file')
        image_url_text = request.form.get('image_url')
        final_image = 'https://via.placeholder.com/150'
        
        if image_file and image_file.filename != '':
            filename = secure_filename(image_file.filename)
            image_file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            final_image = f"/static/uploads/{filename}"
        elif image_url_text:
            final_image = image_url_text
            
        nuevo = Producto(title=title, price=price, image=final_image, category=category)
        db.session.add(nuevo)
        db.session.commit()
        flash("Producto creado", "success")
        return redirect(url_for('admin_productos'))
    return render_template('form_producto.html', action="Crear", categorias=categorias)

@app.route('/admin/producto/editar/<int:id>', methods=['GET', 'POST'])
def editar_producto(id):
    if not session.get('is_admin'): return redirect(url_for('home'))
    producto = Producto.query.get_or_404(id)
    categorias = Category.query.all()
    if request.method == 'POST':
        producto.title = request.form['title']
        producto.price = float(request.form['price'])
        producto.category = request.form['category']
        image_file = request.files.get('image_file')
        image_url_text = request.form.get('image_url')
        if image_file and image_file.filename != '':
            filename = secure_filename(image_file.filename)
            image_file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            producto.image = f"/static/uploads/{filename}"
        elif image_url_text:
            producto.image = image_url_text
        db.session.commit()
        flash("Producto actualizado", "success")
        return redirect(url_for('admin_productos'))
    return render_template('form_producto.html', action="Editar", producto=producto, categorias=categorias)

@app.route('/admin/producto/eliminar/<int:id>')
def eliminar_producto(id):
    if not session.get('is_admin'): return redirect(url_for('home'))
    p = Producto.query.get_or_404(id)
    db.session.delete(p)
    db.session.commit()
    flash("Producto eliminado", "success")
    return redirect(url_for('admin_productos'))

@app.route('/admin/orden/marcar_enviado/<int:id>')
def marcar_enviado(id):
    # Seguridad: Solo el admin puede hacer esto
    if not session.get('is_admin'):
        return redirect(url_for('home'))
    
    # Buscamos la orden
    order = Order.query.get_or_404(id)
    
    # Cambiamos el estado
    order.status = 'Enviado'
    db.session.commit()
    
    flash("¡Orden marcada como ENVIADA!", "success")
    
    # Recargamos la misma página para ver el cambio
    return redirect(url_for('ver_orden', order_id=id))

# --- UTILIDADES Y ARRANQUE ---

@app.route('/admin-force')
def admin_force():
    if 'user_id' in session:
        u = User.query.get(session['user_id'])
        u.is_admin = True
        db.session.commit()
        session['is_admin'] = True
        return "¡Modo Admin Activado a la fuerza! <a href='/admin'>Ir al panel</a>"
    return "Inicia sesión primero."

def iniciar_db():
    with app.app_context():
        db.create_all()
        # Categorías iniciales si está vacío
        if not Category.query.first():
            db.session.add_all([
                Category(name="Hombres"),
                Category(name="Mujeres"),
                Category(name="Electrónica"),
                Category(name="Joyería")
            ])
            db.session.commit()
            print("Base de datos inicializada con categorías por defecto.")

@app.route('/admin/orden/cambiar_estado/<int:id>', methods=['POST'])
def cambiar_estado_orden(id):
    if not session.get('is_admin'): return redirect(url_for('home'))
    
    order = Order.query.get_or_404(id)
    new_status = request.form.get('nuevo_estado')
    
    if new_status:
        order.status = new_status
        db.session.commit()
        flash(f"Estado actualizado a: {new_status}", "success")
    
    return redirect(url_for('ver_orden', order_id=id))

if __name__ == '__main__':
    iniciar_db()
    app.run(debug=True)