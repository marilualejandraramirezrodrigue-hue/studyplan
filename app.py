from flask import (
    Flask, render_template, redirect,
    url_for, request, flash, abort
)
from flask_sqlalchemy import SQLAlchemy
from flask_login import (
    LoginManager, UserMixin,
    login_user, login_required,
    logout_user, current_user
)
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from datetime import datetime
import os

# ---------------- CONFIG ----------------

app = Flask(__name__)
app.config['SECRET_KEY'] = 'studyplan-secret'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///studyplan.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'static/uploads'

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# ---------------- MODELOS ----------------

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    email = db.Column(db.String(100), unique=True)
    password = db.Column(db.String(200))
    image = db.Column(db.String(200), default='default.png')
    gender = db.Column(db.String(10))


class Subject(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))


class Task(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200))
    due_date = db.Column(db.Date)
    priority = db.Column(db.String(20))
    completed = db.Column(db.Boolean, default=False)
    subject_id = db.Column(db.Integer, db.ForeignKey('subject.id'))
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))

# ---------------- LOGIN ----------------

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# ---------------- AUTH ----------------

@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = User.query.filter_by(
            email=request.form['email']
        ).first()

        if user and check_password_hash(
            user.password,
            request.form['password']
        ):
            login_user(user)
            return redirect(url_for('dashboard'))

        flash('Datos incorrectos')

    return render_template('login.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        user = User(
            name=request.form['name'],
            email=request.form['email'],
            password=generate_password_hash(request.form['password']),
            gender=request.form['gender']
        )
        db.session.add(user)
        db.session.commit()
        return redirect(url_for('login'))

    return render_template('register.html')


@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

# ---------------- DASHBOARD ----------------

@app.route('/dashboard')
@login_required
def dashboard():
    today = datetime.today().date()

    upcoming = Task.query.filter(
        Task.user_id == current_user.id,
        Task.due_date >= today,
        Task.completed == False
    ).order_by(Task.due_date).limit(5).all()

    return render_template(
        'dashboard.html',
        upcoming=upcoming
    )

# ---------------- SUBJECTS ----------------

@app.route('/subjects', methods=['GET', 'POST'])
@login_required
def subjects():

    if request.method == 'POST':
        subject = Subject(
            name=request.form['name'],
            user_id=current_user.id
        )
        db.session.add(subject)
        db.session.commit()

    subjects = Subject.query.filter_by(
        user_id=current_user.id
    ).all()

    return render_template(
        'subjects.html',
        subjects=subjects
    )


@app.route('/subjects/delete/<int:id>')
@login_required
def delete_subject(id):
    subject = Subject.query.get_or_404(id)

    if subject.user_id != current_user.id:
        abort(403)

    db.session.delete(subject)
    db.session.commit()

    return redirect(url_for('subjects'))

# ---------------- TASKS ----------------

@app.route('/tasks', methods=['GET', 'POST'])
@login_required
def tasks():

    subjects = Subject.query.filter_by(
        user_id=current_user.id
    ).all()

    if request.method == 'POST':
        task = Task(
            title=request.form['title'],
            due_date=datetime.strptime(
                request.form['due_date'], '%Y-%m-%d'
            ).date(),
            priority=request.form['priority'],
            subject_id=request.form['subject'],
            user_id=current_user.id
        )

        db.session.add(task)
        db.session.commit()

    tasks = Task.query.filter_by(
        user_id=current_user.id
    ).order_by(Task.due_date).all()

    return render_template(
        'tasks.html',
        tasks=tasks,
        subjects=subjects
    )

# ---------------- PROFILE ----------------

@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():

    if request.method == 'POST':
        file = request.files.get('image')

        if file and file.filename != '':
            filename = secure_filename(file.filename)
            file.save(os.path.join(
                app.config['UPLOAD_FOLDER'],
                filename
            ))

            current_user.image = filename
            db.session.commit()

    return render_template('profile.html')

# ---------------- PASSWORD ----------------

@app.route('/cambiar-password', methods=['POST'])
@login_required
def cambiar_password():

    actual = request.form.get('password_actual')
    nueva = request.form.get('nueva_password')
    confirmar = request.form.get('confirmar_password')

    if not check_password_hash(current_user.password, actual):
        flash('❌ Contraseña actual incorrecta')
        return redirect(url_for('profile'))

    if nueva != confirmar:
        flash('❌ Las contraseñas no coinciden')
        return redirect(url_for('profile'))

    current_user.password = generate_password_hash(nueva)
    db.session.commit()

    flash('✅ Contraseña actualizada correctamente')
    return redirect(url_for('profile'))

# ---------------- RUN ----------------

if __name__ == '__main__':
    app.run()

