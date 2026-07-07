# ══════════════════════════════════════════════════════════════
#  ADMIN MODELS (add to existing models section)
# ══════════════════════════════════════════════════════════════

# PartnerLogo model
class PartnerLogo(db.Model):
    __tablename__ = "partner_logos"
    id        = db.Column(db.Integer, primary_key=True)
    name      = db.Column(db.String(100), nullable=False)
    logo_url  = db.Column(db.String(300))
    website   = db.Column(db.String(200))
    order     = db.Column(db.Integer, default=0)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# ══════════════════════════════════════════════════════════════
#  ADMIN FORMS
# ══════════════════════════════════════════════════════════════

class AdminLoginForm(FlaskForm):
    email    = StringField("Email",    validators=[DataRequired(), Email()])
    password = PasswordField("Password", validators=[DataRequired()])

class LogoForm(FlaskForm):
    name     = StringField("Organisation Name", validators=[DataRequired()])
    logo_url = StringField("Logo URL",  validators=[Optional()])
    website  = StringField("Website",   validators=[Optional()])
    order    = IntegerField("Order",    default=0)

# ══════════════════════════════════════════════════════════════
#  ADMIN HELPER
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
