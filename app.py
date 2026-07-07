import os
from datetime import datetime
from dotenv import load_dotenv

from flask import Flask, render_template, redirect, url_for, flash, request, abort
from flask_sqlalchemy import SQLAlchemy
from flask_login import (
    LoginManager, UserMixin, login_user, logout_user,
    login_required, current_user
)
from flask_bcrypt import Bcrypt
from flask_wtf import FlaskForm
from wtforms import (
    StringField, PasswordField, SelectField, TextAreaField,
    IntegerField, BooleanField
)
from wtforms.validators import DataRequired, Email, EqualTo, Length, Optional, NumberRange

load_dotenv()

# ── App setup ──────────────────────────────────────────────────
app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-change-me")
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///siwesconnect.db" 
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db            = SQLAlchemy(app)
bcrypt        = Bcrypt(app)
login_manager = LoginManager(app)
login_manager.login_view    = "login"
login_manager.login_message = "Please log in to access this page."

NIGERIAN_STATES = [
    "Abia","Adamawa","Akwa Ibom","Anambra","Bauchi","Bayelsa","Benue","Borno",
    "Cross River","Delta","Ebonyi","Edo","Ekiti","Enugu","Gombe","Imo","Jigawa",
    "Kaduna","Kano","Katsina","Kebbi","Kogi","Kwara","Lagos","Nasarawa","Niger",
    "Ogun","Ondo","Osun","Oyo","Plateau","Rivers","Sokoto","Taraba","Yobe",
    "Zamfara","Abuja (FCT)"
]

INDUSTRIES = [
    "Technology / IT","Finance / Banking","Oil & Gas","Telecoms",
    "Manufacturing","Healthcare","Education","Media","Engineering","Other"
]

DEPARTMENTS = [
    "Computer Science","Computer Engineering","Electrical Engineering",
    "Mechanical Engineering","Civil Engineering","Information Technology",
    "Accounting","Business Administration","Economics","Medicine","Law","Other"
]


# ══════════════════════════════════════════════════════════════
#  MODELS
# ══════════════════════════════════════════════════════════════

class User(UserMixin, db.Model):
    __tablename__ = "users"
    id            = db.Column(db.Integer, primary_key=True)
    email         = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role          = db.Column(db.String(20), nullable=False, default="student")
    created_at    = db.Column(db.DateTime, default=datetime.utcnow)

    student_profile = db.relationship("StudentProfile", backref="user", uselist=False, cascade="all, delete")
    company_profile = db.relationship("CompanyProfile", backref="user", uselist=False, cascade="all, delete")

    def set_password(self, pw):
        self.password_hash = bcrypt.generate_password_hash(pw).decode("utf-8")

    def check_password(self, pw):
        return bcrypt.check_password_hash(self.password_hash, pw)

    @property
    def supervisor_profile(self):
        return SupervisorProfile.query.filter_by(user_id=self.id).first()


class SupervisorProfile(db.Model):
    __tablename__ = "supervisor_profiles"
    id           = db.Column(db.Integer, primary_key=True)
    user_id      = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    first_name   = db.Column(db.String(80))
    last_name    = db.Column(db.String(80))
    department   = db.Column(db.String(100))
    university   = db.Column(db.String(150))
    phone        = db.Column(db.String(20))
    updated_at   = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    @property
    def full_name(self):
        return f"{self.first_name or ''} {self.last_name or ''}".strip() or "Supervisor"


class StudentProfile(db.Model):
    __tablename__ = "student_profiles"
    id                 = db.Column(db.Integer, primary_key=True)
    user_id            = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    first_name         = db.Column(db.String(80))
    last_name          = db.Column(db.String(80))
    phone              = db.Column(db.String(20))
    university         = db.Column(db.String(150))
    department         = db.Column(db.String(100))
    level              = db.Column(db.String(20))
    matric_no          = db.Column(db.String(50))
    skills             = db.Column(db.Text)
    preferred_state    = db.Column(db.String(60))
    preferred_industry = db.Column(db.String(80))
    bio                = db.Column(db.Text)
    updated_at         = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    applications = db.relationship("Application", backref="student", cascade="all, delete")

    @property
    def full_name(self):
        return f"{self.first_name or ''} {self.last_name or ''}".strip() or "Student"

    @property
    def initials(self):
        parts = self.full_name.split()
        return (parts[0][0] + (parts[1][0] if len(parts) > 1 else "")).upper()

    @property
    def skills_list(self):
        return [s.strip() for s in (self.skills or "").split(",") if s.strip()]

    @property
    def completion_pct(self):
        fields = [self.first_name, self.last_name, self.phone,
                  self.university, self.department, self.skills, self.preferred_state]
        filled = sum(1 for f in fields if f)
        return int((filled / len(fields)) * 100)


class CompanyProfile(db.Model):
    __tablename__ = "company_profiles"
    id          = db.Column(db.Integer, primary_key=True)
    user_id     = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    name        = db.Column(db.String(150))
    industry    = db.Column(db.String(80))
    state       = db.Column(db.String(60))
    address     = db.Column(db.String(200))
    website     = db.Column(db.String(150))
    description = db.Column(db.Text)
    verified    = db.Column(db.Boolean, default=False)
    updated_at  = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    placements  = db.relationship("Placement", backref="company", cascade="all, delete")

    @property
    def initials(self):
        return (self.name or "C")[0].upper()


class Placement(db.Model):
    __tablename__ = "placements"
    id          = db.Column(db.Integer, primary_key=True)
    company_id  = db.Column(db.Integer, db.ForeignKey("company_profiles.id"), nullable=False)
    title       = db.Column(db.String(150), nullable=False)
    department  = db.Column(db.String(100))
    industry    = db.Column(db.String(80))
    state       = db.Column(db.String(60))
    slots       = db.Column(db.Integer, default=1)
    duration    = db.Column(db.String(50))
    description = db.Column(db.Text)
    is_active   = db.Column(db.Boolean, default=True)
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)

    applications = db.relationship("Application", backref="placement", cascade="all, delete")

    @property
    def applicant_count(self):
        return len(self.applications)


class Application(db.Model):
    __tablename__ = "applications"
    id           = db.Column(db.Integer, primary_key=True)
    student_id   = db.Column(db.Integer, db.ForeignKey("student_profiles.id"), nullable=False)
    placement_id = db.Column(db.Integer, db.ForeignKey("placements.id"), nullable=False)
    status       = db.Column(db.String(20), default="pending")
    applied_at   = db.Column(db.DateTime, default=datetime.utcnow)
    note         = db.Column(db.Text)

    __table_args__ = (
        db.UniqueConstraint("student_id", "placement_id", name="uq_student_placement"),
    )


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


# ══════════════════════════════════════════════════════════════
#  FORMS
# ══════════════════════════════════════════════════════════════

class RegisterForm(FlaskForm):
    email    = StringField("Email",    validators=[DataRequired(), Email()])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=8)])
    confirm  = PasswordField("Confirm", validators=[DataRequired(), EqualTo("password")])
   

class LoginForm(FlaskForm):
    email    = StringField("Email",    validators=[DataRequired(), Email()])
    password = PasswordField("Password", validators=[DataRequired()])
    remember = BooleanField("Remember me")

class StudentProfileForm(FlaskForm):
    first_name         = StringField("First Name",  validators=[DataRequired()])
    last_name          = StringField("Last Name",   validators=[DataRequired()])
    phone              = StringField("Phone",       validators=[Optional()])
    university         = StringField("University",  validators=[DataRequired()])
    department         = SelectField("Department",  choices=[(d,d) for d in DEPARTMENTS])
    level              = SelectField("Level",       choices=[
                                                              ("300 Level","300 Level"),("400 Level","400 Level"),
                                                              ("500 Level","500 Level")])
    matric_no          = StringField("Matric No.",  validators=[Optional()])
    skills             = StringField("Skills (comma-separated)", validators=[Optional()])
    preferred_state    = SelectField("Preferred State",    choices=[("","Any")] + [(s,s) for s in NIGERIAN_STATES])
    preferred_industry = SelectField("Preferred Industry", choices=[("","Any")] + [(i,i) for i in INDUSTRIES])
    bio                = TextAreaField("Short Bio", validators=[Optional(), Length(max=400)])


# ══════════════════════════════════════════════════════════════
#  PUBLIC ROUTES
# ══════════════════════════════════════════════════════════════

@app.route("/")
def index():

    stats = [
        {
            "value": f"{User.query.filter_by(role='student').count():,}",
            "label": "Students Registered"
        },
        {
            "value": f"{Organisation.query.filter_by(is_active=True).count()}+",
            "label": "Organisations"
        },
        {
            "value": "1",
            "label": "State Covered (FCT)"
        },
    ]

    steps = [
        {
            "num": "01",
            "icon": "📝",
            "title": "Create Your Account",
            "desc": "Register with your email and complete your profile."
        },
        {
            "num": "02",
            "icon": "🤖",
            "title": "Get AI Recommendations",
            "desc": "Our AI recommendation engine matches your profile with verified organisations."
        },
        {
            "num": "03",
            "icon": "🚀",
            "title": "Apply for SIWES",
            "desc": "Visit your preferred organisation and begin your SIWES application."
        }
    ]

    features = [
        {
            "icon": "🤖",
            "title": "AI Recommendation Engine",
            "desc": "Uses TF-IDF and cosine similarity to recommend organisations based on your profile."
        },
        {
            "icon": "🏢",
            "title": "Verified Organisations",
            "desc": "Browse verified organisations that accept Computer Science students."
        },
        {
            "icon": "🎯",
            "title": "Course-Based Matching",
            "desc": "Only organisations that accept Computer Science students are recommended."
        },
        {
            "icon": "📍",
            "title": "Abuja (FCT) Focused",
            "desc": "Recommendations are limited to verified organisations within the FCT."
        },
        {
            "icon": "📊",
            "title": "Match Score",
            "desc": "See how well your profile matches each organisation."
        },
        {
            "icon": "🌐",
            "title": "Official Websites",
            "desc": "Access each organisation's official website directly from the platform."
        }
    ]

    recent = (
        Placement.query
        .filter_by(is_active=True)
        .order_by(Placement.created_at.desc())
        .limit(3)
        .all()
    )

    logos = (
        PartnerLogo.query
        .filter_by(is_active=True)
        .order_by(PartnerLogo.order)
        .all()
    )

    return render_template(
        "index.html",
        stats=stats,
        steps=steps,
        features=features,
        recent_placements=recent,
        logos=logos
    )
@app.route("/how-it-works")
def how_it_works():
    return render_template("how_it_works.html")

@app.route("/features")
def features():
    return render_template("features.html")


# ══════════════════════════════════════════════════════════════
#  AUTH
# ══════════════════════════════════════════════════════════════

@app.route("/register", methods=["GET","POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    form = RegisterForm()
    if form.validate_on_submit():
        if User.query.filter_by(email=form.email.data.lower()).first():
            flash("An account with that email already exists.", "error")
            return redirect(url_for("register"))
        user = User(email=form.email.data.lower(), role="student")
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.flush()
        db.session.add(StudentProfile(user_id=user.id))
        db.session.commit()
        login_user(user)
        flash("Account created! Complete your profile to get better matches.", "success")
        return redirect(url_for("profile"))
    return render_template("register.html", form=form)
        

@app.route("/login", methods=["GET","POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.lower()).first()
        if user and user.check_password(form.password.data):
            login_user(user, remember=form.remember.data)
            return redirect(request.args.get("next") or url_for("dashboard"))
        flash("Incorrect email or password.", "error")
    return render_template("login.html", form=form)

@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You've been logged out.", "info")
    return redirect(url_for("index"))


# ══════════════════════════════════════════════════════════════
#  STUDENT ROUTES
# ══════════════════════════════════════════════════════════════

@app.route("/dashboard")
@login_required
def dashboard():
    if current_user.role == "company":
        return redirect(url_for("company_dashboard"))
    if current_user.role == "supervisor":
        return redirect(url_for("supervisor_dashboard"))
    sp = current_user.student_profile
    # Use TF-IDF recommender
    try:
        from recommender import get_recommendations
        recommendations = get_recommendations(sp, top_n=5) if sp else []
    except Exception:
        recommendations = []
    

    recent_apps = (Application.query.filter_by(student_id=sp.id)
                   .order_by(Application.applied_at.desc()).limit(5).all()) if sp else []
    return render_template("dashboard.html", profile=sp,
                           recommendations=recommendations, recent_apps=recent_apps)

@app.route("/profile", methods=["GET","POST"])
@login_required
def profile():
    if current_user.role == "company":
        return redirect(url_for("company_profile"))
    sp   = current_user.student_profile
    form = StudentProfileForm(obj=sp)
    if form.validate_on_submit():
        form.populate_obj(sp)
        sp.updated_at = datetime.utcnow()
        db.session.commit()
        flash("Profile updated!", "success")
        return redirect(url_for("dashboard"))
    return render_template("profile.html", form=form, profile=sp)



# ══════════════════════════════════════════════════════════════
#  INIT & RUN
# ══════════════════════════════════════════════════════════════

# ══════════════════════════════════════════════════════════════
#  PARTNER LOGO MODEL
# ══════════════════════════════════════════════════════════════

class PartnerLogo(db.Model):
    __tablename__ = "partner_logos"
    id         = db.Column(db.Integer, primary_key=True)
    name       = db.Column(db.String(100), nullable=False)
    logo_url   = db.Column(db.String(300))
    website    = db.Column(db.String(200))
    order      = db.Column(db.Integer, default=0)
    is_active  = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Organisation(db.Model):
    """Editable organisation database — seeded from organisations.py, managed via admin."""
    __tablename__ = "organisations"
    id               = db.Column(db.Integer, primary_key=True)
    name             = db.Column(db.String(150), nullable=False)
    description      = db.Column(db.Text)
    accepted_courses = db.Column(db.Text)   # comma-separated
    keywords         = db.Column(db.Text)
    sector           = db.Column(db.String(80))
    website          = db.Column(db.String(200))
    is_active        = db.Column(db.Boolean, default=True)
    created_at       = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at       = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    @property
    def accepted_courses_list(self):
        return [c.strip() for c in (self.accepted_courses or "").split(",") if c.strip()]

    @property
    def accepts_cs(self):
        return "Computer Science" in self.accepted_courses_list


# ══════════════════════════════════════════════════════════════
#  ADMIN CONFIG & HELPERS
# ══════════════════════════════════════════════════════════════

ADMIN_EMAIL    = os.environ.get("ADMIN_EMAIL",    "admin@siwesconnect.com")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "Admin@2026!")

def admin_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.email != ADMIN_EMAIL:
            flash("Admin access required.", "error")
            return redirect(url_for("admin_login"))
        return f(*args, **kwargs)
    return decorated


# ══════════════════════════════════════════════════════════════
#  ADMIN FORMS
# ══════════════════════════════════════════════════════════════

class LogoForm(FlaskForm):
    name     = StringField("Organisation Name", validators=[DataRequired()])
    logo_url = StringField("Logo URL",  validators=[Optional()])
    website  = StringField("Website",   validators=[Optional()])
    order    = IntegerField("Order",    default=0)


class OrganisationForm(FlaskForm):
    name             = StringField("Organisation Name",    validators=[DataRequired()])
    description      = TextAreaField("Description",        validators=[DataRequired()])
    accepted_courses = StringField("Accepted Courses (comma-separated)", validators=[DataRequired()])
    keywords         = StringField("Keywords (space-separated)",         validators=[Optional()])
    sector           = SelectField("Sector", choices=[(i, i) for i in INDUSTRIES])
    website          = StringField("Website", validators=[Optional()])


# ══════════════════════════════════════════════════════════════
#  ADMIN ROUTES
# ══════════════════════════════════════════════════════════════

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if current_user.is_authenticated and current_user.email == ADMIN_EMAIL:
        return redirect(url_for("admin_dashboard"))
    form = LoginForm()
    if form.validate_on_submit():
        if form.email.data.lower() == ADMIN_EMAIL and form.password.data == ADMIN_PASSWORD:
            # Create admin user if doesn't exist
            admin = User.query.filter_by(email=ADMIN_EMAIL).first()
            if not admin:
                admin = User(email=ADMIN_EMAIL, role="admin")
                admin.set_password(ADMIN_PASSWORD)
                db.session.add(admin)
                db.session.commit()
            login_user(admin)
            return redirect(url_for("admin_dashboard"))
        flash("Invalid admin credentials.", "error")
    return render_template("admin_login.html", form=form)


@app.route("/admin")
@app.route("/admin/dashboard")
@admin_required
def admin_dashboard():
    from sqlalchemy import func

    total_students    = User.query.filter_by(role="student").count()
    total_companies   = User.query.filter_by(role="company").count()
    total_placements  = Placement.query.count()
    total_applications = Application.query.count()

    by_department = (db.session.query(StudentProfile.department, func.count(StudentProfile.id))
                     .group_by(StudentProfile.department)
                     .order_by(func.count(StudentProfile.id).desc())
                     .limit(8).all())

    by_state = (db.session.query(StudentProfile.preferred_state, func.count(StudentProfile.id))
                .group_by(StudentProfile.preferred_state)
                .order_by(func.count(StudentProfile.id).desc())
                .limit(8).all())

    by_level = (db.session.query(StudentProfile.level, func.count(StudentProfile.id))
                .group_by(StudentProfile.level)
                .order_by(func.count(StudentProfile.id).desc())
                .all())

    by_app_status = (db.session.query(Application.status, func.count(Application.id))
                     .group_by(Application.status).all())

    by_industry = (db.session.query(Placement.industry, func.count(Placement.id))
                   .group_by(Placement.industry)
                   .order_by(func.count(Placement.id).desc())
                   .limit(6).all())

    top_companies = (db.session.query(CompanyProfile.name, func.count(Application.id))
                     .join(Placement, Placement.company_id == CompanyProfile.id)
                     .join(Application, Application.placement_id == Placement.id)
                     .group_by(CompanyProfile.name)
                     .order_by(func.count(Application.id).desc())
                     .limit(5).all())

    recent_users = User.query.order_by(User.created_at.desc()).limit(8).all()

    stats = {
        "total_students":     total_students,
        "total_companies":    total_companies,
        "total_placements":   total_placements,
        "total_applications": total_applications,
        "by_department":      by_department,
        "by_state":           by_state,
        "by_level":           by_level,
        "by_app_status":      by_app_status,
        "by_industry":        by_industry,
        "top_companies":      top_companies,
        "recent_users":       recent_users,
    }
    return render_template("admin_dashboard.html", stats=stats)


@app.route("/admin/users")
@admin_required
def admin_users():
    role_filter = request.args.get("role", "")
    q = User.query.filter(User.email != ADMIN_EMAIL)
    if role_filter:
        q = q.filter_by(role=role_filter)
    users = q.order_by(User.created_at.desc()).all()
    return render_template("admin_users.html", users=users, role_filter=role_filter)


@app.route("/admin/users/<int:user_id>/delete", methods=["POST"])
@admin_required
def admin_delete_user(user_id):
    u = db.session.get(User, user_id) or abort(404)
    db.session.delete(u)
    db.session.commit()
    flash("User deleted.", "info")
    return redirect(url_for("admin_users"))


@app.route("/admin/companies/<int:company_id>/verify", methods=["POST"])
@admin_required
def admin_verify_company(company_id):
    cp = db.session.get(CompanyProfile, company_id) or abort(404)
    cp.verified = not cp.verified
    db.session.commit()
    flash(f"Company {'verified' if cp.verified else 'unverified'}.", "success")
    return redirect(url_for("admin_users", role="company"))


@app.route("/admin/logos", methods=["GET"])
@admin_required
def admin_logos():
    logos = PartnerLogo.query.order_by(PartnerLogo.order, PartnerLogo.created_at).all()
    form  = LogoForm()
    return render_template("admin_logos.html", logos=logos, form=form)


@app.route("/admin/logos/add", methods=["POST"])
@admin_required
def admin_add_logo():
    form = LogoForm()
    if form.validate_on_submit():
        logo = PartnerLogo(
            name=form.name.data,
            logo_url=form.logo_url.data,
            website=form.website.data,
            order=form.order.data or 0,
        )
        db.session.add(logo)
        db.session.commit()
        flash(f"'{logo.name}' added to partner logos.", "success")
    return redirect(url_for("admin_logos"))


@app.route("/admin/logos/<int:logo_id>/toggle", methods=["POST"])
@admin_required
def admin_toggle_logo(logo_id):
    logo = db.session.get(PartnerLogo, logo_id) or abort(404)
    logo.is_active = not logo.is_active
    db.session.commit()
    flash(f"Logo {'shown' if logo.is_active else 'hidden'} on landing page.", "info")
    return redirect(url_for("admin_logos"))


@app.route("/admin/logos/<int:logo_id>/delete", methods=["POST"])
@admin_required
def admin_delete_logo(logo_id):
    logo = db.session.get(PartnerLogo, logo_id) or abort(404)
    db.session.delete(logo)
    db.session.commit()
    flash("Logo removed.", "info")
    return redirect(url_for("admin_logos"))


# ── Organisation management ────────────────────────────────────

@app.route("/admin/organisations")
@admin_required
def admin_organisations():
    search  = request.args.get("q", "")
    sector  = request.args.get("sector", "")
    q = Organisation.query
    if search:
        q = q.filter(Organisation.name.ilike(f"%{search}%"))
    if sector:
        q = q.filter_by(sector=sector)
    orgs  = q.order_by(Organisation.name).all()
    form  = OrganisationForm()
    sectors = INDUSTRIES
    return render_template("admin_organisations.html",
                           orgs=orgs, form=form, sectors=sectors,
                           sel_sector=sector, search=search)


@app.route("/admin/organisations/add", methods=["POST"])
@admin_required
def admin_add_org():
    form = OrganisationForm()
    if form.validate_on_submit():
        org = Organisation(
            name             = form.name.data,
            description      = form.description.data,
            accepted_courses = form.accepted_courses.data,
            keywords         = form.keywords.data,
            sector           = form.sector.data,
            website          = form.website.data,
        )
        db.session.add(org)
        db.session.commit()
        flash(f"'{org.name}' added.", "success")
    return redirect(url_for("admin_organisations"))


@app.route("/admin/organisations/<int:org_id>/edit", methods=["GET", "POST"])
@admin_required
def admin_edit_org(org_id):
    org  = db.session.get(Organisation, org_id) or abort(404)
    form = OrganisationForm(obj=org)
    if form.validate_on_submit():
        form.populate_obj(org)
        org.updated_at = datetime.utcnow()
        db.session.commit()
        flash(f"'{org.name}' updated.", "success")
        return redirect(url_for("admin_organisations"))
    return render_template("admin_edit_org.html", form=form, org=org)


@app.route("/admin/organisations/<int:org_id>/toggle", methods=["POST"])
@admin_required
def admin_toggle_org(org_id):
    org = db.session.get(Organisation, org_id) or abort(404)
    org.is_active = not org.is_active
    db.session.commit()
    flash(f"'{org.name}' {'activated' if org.is_active else 'deactivated'}.", "info")
    return redirect(url_for("admin_organisations"))


@app.route("/admin/organisations/<int:org_id>/delete", methods=["POST"])
@admin_required
def admin_delete_org(org_id):
    org = db.session.get(Organisation, org_id) or abort(404)
    db.session.delete(org)
    db.session.commit()
    flash(f"Organisation deleted.", "info")
    return redirect(url_for("admin_organisations"))


# ══════════════════════════════════════════════════════════════
#  UPDATE INDEX TO SHOW PARTNER LOGOS
# ══════════════════════════════════════════════════════════════

# Override the index route to include logos
# (remove old @app.route("/") definition above and use this one)

# ══════════════════════════════════════════════════════════════
#  INIT & RUN
# ══════════════════════════════════════════════════════════════

with app.app_context():
    db.create_all()
    # Seed organisations from file if table is empty
    if Organisation.query.count() == 0:
        try:
            from organisations import ORGANISATIONS as ORG_SEED
            for o in ORG_SEED:
                db.session.add(Organisation(
                    name             = o["name"],
                    description      = o["description"],
                    accepted_courses = ", ".join(o.get("accepted_courses", [])),
                    keywords         = o.get("keywords", ""),
                    sector           = o.get("sector", "Technology / IT"),
                    website          = o.get("website", ""),
                    is_active        = True,
                ))
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            print(f"Seed error: {e}")

if __name__ == "__main__":
    app.run(debug=True)
