import math
from flask import render_template, request, redirect, flash, session
from eapp import app, dao, login, utils
from flask_login import login_user, logout_user, login_required


@app.route('/')
def index():
    products = dao.load_products(kw=request.args.get('kw'),
                                 cate_id=request.args.get('category_id'),
                                 page=int(request.args.get('page', 1)))

    page_size = app.config['PAGE_SIZE']

    return render_template('index.html', products=products, pages=math.ceil(dao.count_products()/page_size))


@app.route('/login')
def login_view():
    return render_template('login.html')


@app.route('/login', methods=['post'])
def login_process():
    username = request.form.get('username')
    password = request.form.get('password')

    user = dao.authenticate(username, password)
    if user:
        login_user(user=user)
    else:
        flash('Thông tin đăng nhập không hợp lệ! Vui lòng kiểm tra lại', 'danger')

    next = request.args.get('next')
    if next:
        return redirect(next)

    return redirect('/admin')


@app.route('/logout')
def logout_process():
    logout_user()
    return redirect('/login')


@app.route('/register')
def register_view():
    return render_template('register.html')

@app.route('/register', methods=['post'])
def register_process():
    password = request.form.get('password')
    confirm = request.form.get('confirm')
    username = request.form.get('username')

    if not password or not confirm or password != confirm:
        flash('Mật khẩu không khớp!', 'danger')
    elif dao.check_existing_username(username) is not None:
        flash(f'{username} đã tồn tại!', 'danger')
    else:
        data = request.form.copy()
        del data['confirm']
        avatar = request.files.get('avatar')

        try:
            dao.add_user(**data, avatar=avatar)
        except Exception as ex:
            flash(f'Hệ thống bị lỗi, do {str(ex)}', 'danger')
        else:
            return redirect('/login')

    return redirect('/register')


@app.route('/cart')
def cart():
    return render_template('cart.html')


@app.route('/api/carts', methods=['post'])
def add_to_cart():
    '''
        {
            "1": {
                "id": 1,
                "name": "ABC",
                "price": 123.
                "quantity": 2
            },  "2": {
                "id": 2,
                "name": "ABC",
                "price": 123.
                "quantity": 1
            }
        }
    '''
    cart = session.get('cart')
    if not cart:
        cart = {}

    id = str(request.json.get('id'))
    if id in cart:
        cart[id]["quantity"] += 1
    else:
        cart[id] = {
            "id": id,
            "name": request.json.get('name'),
            "price": request.json.get('price'),
            "quantity": 1
        }

    session['cart'] = cart

    return utils.count_cart(cart)


@app.route('/api/carts/<product_id>', methods=['put'])
def update_cart(product_id):
    cart = session.get('cart')

    if cart and product_id in cart:
        cart[product_id]['quantity'] = int(request.json.get('quantity', cart[product_id]['quantity']))

        session['cart'] = cart

    return utils.count_cart(cart)


@app.route('/api/carts/<product_id>', methods=['delete'])
def delete_cart(product_id):
    cart = session.get('cart')

    if cart and product_id in cart:
        del cart[product_id]

        session['cart'] = cart

    return utils.count_cart(cart)


@app.route('/api/pay', methods=['post'])
@login_required
def pay():
    try:
        cart = session.get('cart')
        dao.add_receipt(cart)
    except:
        return {'status': 500, 'err_msg': 'Hệ thống đang bị lỗi!'}
    else:
        del session['cart']
        return {'status': 200}


@app.context_processor
def common_responses():
    return {
        'carts': utils.count_cart(session.get('cart')),
        'categories': dao.load_categories()
    }

@login.user_loader
def load_user(user_id):
    return dao.get_user_by_id(user_id)


if __name__ == '__main__':
    with app.app_context():
        from eapp import admin
        app.run(debug=True)
