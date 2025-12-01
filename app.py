from flask import Flask, render_template, url_for, flash, redirect, request, session
from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt
from flask_login import LoginManager, login_user, current_user, logout_user, login_required
from models import db, User, Product, Order, Review, ContactMessage, Post
import os

from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config['SECRET_KEY'] = '5791628bb0b13ce0c676dfde280ba245' # Change this in production!
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///cerveza.db'
app.config['UPLOAD_FOLDER'] = 'static/images'
app.config['ALLOWED_EXTENSIONS'] = {'png', 'jpg', 'jpeg', 'gif'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

db.init_app(app)
bcrypt = Bcrypt(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message_category = 'info'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# --- Routes ---

@app.route("/")
@app.route("/home")
def home():
    products = Product.query.all()
    # Sort by rating descending
    featured_products = sorted(products, key=lambda p: p.average_rating, reverse=True)[:3]
    return render_template('index.html', featured_products=featured_products)

@app.route("/shop")
def shop():
    page = request.args.get('page', 1, type=int)
    search_query = request.args.get('q')
    category_filter = request.args.get('category')
    
    query = Product.query
    
    if search_query:
        query = query.filter(Product.name.contains(search_query) | Product.description.contains(search_query))
    
    if category_filter:
        query = query.filter_by(category=category_filter)
        
    products = query.paginate(page=page, per_page=6)
    return render_template('shop.html', products=products)

@app.route("/about")
def about():
    return render_template('about.html')

@app.route("/contact", methods=['GET', 'POST'])
def contact():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        subject = request.form.get('subject')
        message = request.form.get('message')
        
        msg = ContactMessage(name=name, email=email, subject=subject, message=message)
        db.session.add(msg)
        db.session.commit()
        flash('Tu mensaje ha sido enviado. ¡Te contactaremos pronto!', 'success')
        return redirect(url_for('contact'))
    return render_template('contact.html')

from sqlalchemy.sql.expression import func

@app.route("/product/<int:product_id>")
def product_detail(product_id):
    product = Product.query.get_or_404(product_id)
    related_products = Product.query.filter(Product.category == product.category, Product.id != product.id).order_by(func.random()).limit(3).all()
    return render_template('product_detail.html', product=product, related_products=related_products)

@app.route("/product/<int:product_id>/review", methods=['POST'])
@login_required
def add_review(product_id):
    rating = request.form.get('rating')
    comment = request.form.get('comment')
    
    if not rating or not comment:
        flash('Por favor completa todos los campos', 'warning')
        return redirect(url_for('product_detail', product_id=product_id))
        
    review = Review(rating=int(rating), comment=comment, user_id=current_user.id, product_id=product_id)
    db.session.add(review)
    db.session.commit()
    flash('¡Gracias por tu reseña!', 'success')
    return redirect(url_for('product_detail', product_id=product_id))

@app.route("/cart")
def cart():
    print(f"Accessing Cart. Session: {session.get('cart')}")
    if 'cart' not in session:
        session['cart'] = {}
    
    cart_items = []
    total_price = 0
    
    for product_id, quantity in session['cart'].items():
        product = Product.query.get(int(product_id))
        if product:
            total = product.price * quantity
            cart_items.append({'product': product, 'quantity': quantity, 'total': total})
            total_price += total
            
    return render_template('cart.html', cart_items=cart_items, total_price=total_price)

@app.route("/add_to_cart/<int:product_id>", methods=['POST'])
def add_to_cart(product_id):
    print(f"Adding Product {product_id}. Form: {request.form}")
    quantity = int(request.form.get('quantity', 1))
    
    if 'cart' not in session:
        session['cart'] = {}
    
    cart = session['cart']
    product_id_str = str(product_id)
    
    if product_id_str in cart:
        cart[product_id_str] += quantity
    else:
        cart[product_id_str] = quantity
        
    session['cart'] = cart
    session.modified = True
    print(f"Cart updated. New Session: {session.get('cart')}")
    flash('Producto añadido al carrito', 'success')
    return redirect(url_for('cart'))

@app.route("/update_cart/<int:product_id>", methods=['POST'])
def update_cart(product_id):
    quantity = int(request.form.get('quantity', 1))
    product_id_str = str(product_id)
    
    if 'cart' in session and product_id_str in session['cart']:
        cart = session['cart']
        if quantity > 0:
            cart[product_id_str] = quantity
        else:
            del cart[product_id_str]
        session['cart'] = cart
        session.modified = True
        
    return redirect(url_for('cart'))

@app.route("/remove_from_cart/<int:product_id>")
def remove_from_cart(product_id):
    product_id_str = str(product_id)
    if 'cart' in session and product_id_str in session['cart']:
        cart = session['cart']
        del cart[product_id_str]
        session['cart'] = cart
        session.modified = True
        flash('Producto eliminado del carrito', 'info')
        
    return redirect(url_for('cart'))

@app.route("/wishlist")
@login_required
def wishlist():
    return render_template('wishlist.html')

@app.route("/wishlist/add/<int:product_id>")
@login_required
def add_to_wishlist(product_id):
    product = Product.query.get_or_404(product_id)
    if product in current_user.wishlist:
        flash('El producto ya está en tu lista de deseos', 'info')
    else:
        current_user.wishlist.append(product)
        db.session.commit()
        flash('Producto añadido a tu lista de deseos', 'success')
    return redirect(url_for('shop'))

@app.route("/wishlist/remove/<int:product_id>")
@login_required
def remove_from_wishlist(product_id):
    product = Product.query.get_or_404(product_id)
    if product in current_user.wishlist:
        current_user.wishlist.remove(product)
        db.session.commit()
        flash('Producto eliminado de tu lista de deseos', 'success')
    return redirect(url_for('wishlist'))

@app.route("/checkout")
@login_required
def checkout():
    if 'cart' not in session or not session['cart']:
        flash('Tu carrito está vacío', 'warning')
        return redirect(url_for('shop'))
        
    total_price = 0
    items_details = ""
    
    for product_id, quantity in session['cart'].items():
        product = Product.query.get(int(product_id))
        if product:
            total_price += product.price * quantity
            items_details += f"{quantity}x {product.name} - "
            
    order = Order(user_id=current_user.id, total_price=total_price, status='Pendiente')
    db.session.add(order)
    db.session.commit()
    
    # Generate WhatsApp Message
    import urllib.parse
    message = f"Hola, quiero confirmar mi pedido #{order.id}.\n\nDetalles:\n{items_details}\nTotal: ${total_price:.2f}\n\nUsuario: {current_user.username}"
    whatsapp_message = urllib.parse.quote(message)
    
    session.pop('cart', None)
    return render_template('order_confirmation.html', order=order, whatsapp_message=whatsapp_message)

@app.route("/register", methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('home'))
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')

        if password != confirm_password:
            flash('Las contraseñas no coinciden', 'danger')
            return redirect(url_for('register'))
        
        user_exists = User.query.filter((User.username == username) | (User.email == email)).first()
        if user_exists:
            flash('El usuario o email ya existe', 'warning')
            return redirect(url_for('register'))

        hashed_password = bcrypt.generate_password_hash(password).decode('utf-8')
        user = User(username=username, email=email, password=hashed_password)
        db.session.add(user)
        db.session.commit()
        flash('Tu cuenta ha sido creada. ¡Ahora puedes iniciar sesión!', 'success')
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route("/login", methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('home'))
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        user = User.query.filter_by(email=email).first()
        if user and bcrypt.check_password_hash(user.password, password):
            login_user(user)
            next_page = request.args.get('next')
            return redirect(next_page) if next_page else redirect(url_for('home'))
        else:
            flash('Inicio de sesión fallido. Por favor verifica email y contraseña', 'danger')
    return render_template('login.html')

@app.route("/logout")
def logout():
    logout_user()
    return redirect(url_for('home'))

@app.route("/profile")
@login_required
def profile():
    orders = Order.query.filter_by(user_id=current_user.id).order_by(Order.date_ordered.desc()).all()
    return render_template('profile.html', orders=orders)

@app.route("/admin")
@login_required
def admin():
    if not current_user.is_admin:
        flash('Acceso denegado. Solo administradores.', 'danger')
        return redirect(url_for('home'))
    
    products = Product.query.all()
    orders = Order.query.order_by(Order.date_ordered.desc()).all()
    
    # Stats
    total_products = len(products)
    total_users = User.query.count()
    total_orders = len(orders)
    total_sales = sum(order.total_price for order in orders)
    
    return render_template('admin_dashboard.html', products=products, orders=orders,
                           total_products=total_products, 
                           total_users=total_users, 
                           total_orders=total_orders, 
                           total_sales=total_sales)

@app.route("/admin/add_product", methods=['POST'])
@login_required
def add_product():
    if not current_user.is_admin:
        return redirect(url_for('home'))
    
    name = request.form.get('name')
    description = request.form.get('description')
    price = float(request.form.get('price'))
    category = request.form.get('category')
    
    image_file = 'default.jpg'
    if 'image' in request.files:
        file = request.files['image']
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            image_file = filename
    
    product = Product(name=name, description=description, price=price, category=category, image_file=image_file)
    db.session.add(product)
    db.session.commit()
    flash('Producto agregado exitosamente', 'success')
    return redirect(url_for('admin'))

@app.route("/admin/edit_product/<int:product_id>", methods=['POST'])
@login_required
def edit_product(product_id):
    if not current_user.is_admin:
        return redirect(url_for('home'))
        
    product = Product.query.get_or_404(product_id)
    product.name = request.form.get('name')
    product.description = request.form.get('description')
    product.price = float(request.form.get('price'))
    product.category = request.form.get('category')
    
    if 'image' in request.files:
        file = request.files['image']
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            product.image_file = filename
    
    db.session.commit()
    flash('Producto actualizado exitosamente', 'success')
    return redirect(url_for('admin'))

@app.route("/admin/delete_product/<int:product_id>")
@login_required
def delete_product(product_id):
    if not current_user.is_admin:
        return redirect(url_for('home'))
        
    product = Product.query.get_or_404(product_id)
    db.session.delete(product)
    db.session.commit()
    flash('Producto eliminado exitosamente', 'success')
    return redirect(url_for('admin'))

@app.route("/admin/messages")
@login_required
def admin_messages():
    if not current_user.is_admin:
        return redirect(url_for('home'))
    messages = ContactMessage.query.order_by(ContactMessage.date_posted.desc()).all()
    return render_template('admin_messages.html', messages=messages)

@app.route("/admin/order/<int:order_id>/update", methods=['POST'])
@login_required
def update_order_status(order_id):
    if not current_user.is_admin:
        return redirect(url_for('home'))
    
    order = Order.query.get_or_404(order_id)
    status = request.form.get('status')
    if status:
        order.status = status
        db.session.commit()
        flash('Estado del pedido actualizado', 'success')
    return redirect(url_for('admin'))

@app.route("/blog")
def blog():
    posts = Post.query.order_by(Post.date_posted.desc()).all()
    return render_template('blog.html', posts=posts)

@app.route("/post/<int:post_id>")
def post(post_id):
    post = Post.query.get_or_404(post_id)
    return render_template('post.html', post=post)

@app.route("/post/new", methods=['GET', 'POST'])
@login_required
def new_post():
    if not current_user.is_admin:
        return redirect(url_for('home'))
    
    if request.method == 'POST':
        title = request.form.get('title')
        content = request.form.get('content')
        post = Post(title=title, content=content, author=current_user)
        db.session.add(post)
        db.session.commit()
        flash('Tu publicación ha sido creada', 'success')
        return redirect(url_for('blog'))
    return render_template('create_post.html', title='Nueva Publicación')

@app.route("/post/<int:post_id>/update", methods=['GET', 'POST'])
@login_required
def update_post(post_id):
    post = Post.query.get_or_404(post_id)
    if not current_user.is_admin:
        return redirect(url_for('home'))
    
    if request.method == 'POST':
        post.title = request.form.get('title')
        post.content = request.form.get('content')
        db.session.commit()
        flash('Tu publicación ha sido actualizada', 'success')
        return redirect(url_for('post', post_id=post.id))
    
    return render_template('create_post.html', title='Actualizar Publicación', post=post)

@app.route("/post/<int:post_id>/delete", methods=['POST'])
@login_required
def delete_post(post_id):
    post = Post.query.get_or_404(post_id)
    if not current_user.is_admin:
        return redirect(url_for('home'))
    
    db.session.delete(post)
    db.session.commit()
    flash('Tu publicación ha sido eliminada', 'success')
    return redirect(url_for('blog'))

def create_admin():
    # Check if admin exists
    admin = User.query.filter_by(email='admin@craftbrew.com').first()
    if not admin:
        hashed_password = bcrypt.generate_password_hash('admin123').decode('utf-8')
        admin = User(username='Admin', email='admin@craftbrew.com', password=hashed_password, is_admin=True)
        db.session.add(admin)
        db.session.commit()
        print("Admin account created: admin@craftbrew.com / admin123")

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        create_admin()
    app.run(debug=True)
