from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.sql import func
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret')
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'sqlite:///students.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# -------------------- Models --------------------
class Student(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    roll_number = db.Column(db.String(50), unique=True, nullable=False)
    grades = db.relationship('Grade', backref='student', cascade='all, delete-orphan')

    def average(self):
        if not self.grades:
            return None
        return sum(g.score for g in self.grades) / len(self.grades)

class Grade(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    subject = db.Column(db.String(80), nullable=False)
    score = db.Column(db.Float, nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey('student.id'), nullable=False)

# -------------------- Student Tracker (OOP wrapper) --------------------
class StudentTracker:
    def add_student(self, name, roll):
        if Student.query.filter_by(roll_number=roll).first():
            return False, "Roll number already exists."
        student = Student(name=name, roll_number=roll)
        db.session.add(student)
        db.session.commit()
        return True, student

    def add_grade(self, roll, subject, score):
        student = Student.query.filter_by(roll_number=roll).first()
        if not student:
            return False, "Student not found."
        if score < 0 or score > 100:
            return False, "Score must be between 0 and 100."
        existing = Grade.query.filter_by(student_id=student.id, subject=subject).first()
        if existing:
            existing.score = score
        else:
            grade = Grade(subject=subject, score=score, student=student)
            db.session.add(grade)
        db.session.commit()
        return True, None

    def view_student(self, roll):
        return Student.query.filter_by(roll_number=roll).first()

    def class_average(self, subject=None):
        if subject:
            return db.session.query(func.avg(Grade.score)).filter(Grade.subject == subject).scalar()
        return db.session.query(func.avg(Grade.score)).scalar()

    def subject_topper(self, subject):
        return Grade.query.filter_by(subject=subject).order_by(Grade.score.desc()).first()

tracker = StudentTracker()

# -------------------- Routes --------------------
@app.route('/')
def index():
    students = Student.query.order_by(Student.roll_number).all()
    return render_template('index.html', students=students)

@app.route('/add-student', methods=['GET', 'POST'])
def add_student():
    if request.method == "POST":
        name = request.form['name'].strip()
        roll = request.form['roll_number'].strip()
        ok, msg = tracker.add_student(name, roll)
        if not ok:
            flash(msg, "danger")
        else:
            flash("Student added successfully!", "success")
        return redirect(url_for('index'))
    return render_template('add_student.html')

@app.route('/add-grade', methods=['GET', 'POST'])
def add_grade():
    students = Student.query.all()
    if request.method == "POST":
        roll = request.form['roll_number']
        subject = request.form['subject']
        score = float(request.form['score'])
        ok, msg = tracker.add_grade(roll, subject, score)
        if not ok:
            flash(msg, "danger")
        else:
            flash("Grade added/updated successfully", "success")
        return redirect(url_for('index'))
    return render_template('add_grade.html', students=students)

@app.route('/student/<roll>')
def student_detail(roll):
    student = tracker.view_student(roll)
    if not student:
        flash("Student not found", "danger")
        return redirect(url_for('index'))
    return render_template('student_detail.html', student=student)

@app.route('/class-average')
def class_average():
    subject = request.args.get('subject')
    avg = tracker.class_average(subject)
    return render_template('class_average.html', avg=avg, subject=subject)

@app.route('/subject-topper')
def subject_topper():
    subject = request.args.get('subject')
    topper = tracker.subject_topper(subject)
    return render_template('subject_topper.html', topper=topper, subject=subject)

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)
