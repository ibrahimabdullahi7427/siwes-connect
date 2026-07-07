"""
SIWESConnect Recommendation Engine
Two-stage algorithm per project specification:
  Stage 1 — Hard constraint: eliminate orgs that don't accept "Computer Science"
  Stage 2 — TF-IDF vectoriser + cosine similarity on student profile vs org text
  Boost   — sector boost ×1.2 if preferred sector matches org sector
Output   — Top-5 with match percentage and missing skills list
"""

import re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# Skill taxonomy for gap analysis
CS_SKILLS = [
    "python", "java", "javascript", "c++", "sql", "html", "css",
    "react", "node", "flask", "django", "machine learning", "data analysis",
    "networking", "cybersecurity", "database", "web development", "linux",
    "git", "api", "cloud", "docker", "php", "matlab", "r", "statistics",
    "gis", "bioinformatics", "mobile", "android", "ios", "mongodb",
]


def build_student_text(profile):
    parts = [
        profile.department or "",
        profile.skills or "",
        profile.preferred_industry or "",
        profile.bio or "",
    ]
    return " ".join(p for p in parts if p).lower()


def build_org_text(org):
    """Works with both Organisation model objects and dicts."""
    if hasattr(org, "description"):
        return f"{org.description} {org.keywords} {org.sector} {org.accepted_courses}".lower()
    return f"{org['description']} {org['keywords']} {org['sector']}".lower()


def get_recommendations(profile, top_n=5):
    """
    Run two-stage TF-IDF recommendation pipeline.
    Reads organisations from the database (Organisation model).
    Falls back to organisations.py if DB is empty.
    """
    # Import here to avoid circular imports
    try:
        from app import Organisation
        eligible = [o for o in Organisation.query.filter_by(is_active=True).all()
                    if o.accepts_cs]
        if not eligible:
            raise ValueError("empty")
    except Exception:
        # Fallback to static file
        from organisations import ORGANISATIONS
        eligible = [o for o in ORGANISATIONS
                    if "Computer Science" in o.get("accepted_courses", [])]

    if not eligible or not profile:
        return []

    student_text = build_student_text(profile)

    if not student_text.strip():
        results = []
        for o in eligible[:top_n]:
            name = o.name if hasattr(o, "name") else o["name"]
            sector = o.sector if hasattr(o, "sector") else o["sector"]
            website = o.website if hasattr(o, "website") else o.get("website", "#")
            description = o.description if hasattr(o, "description") else o["description"]
            results.append({"name": name, "sector": sector, "website": website or "#",
                             "description": description, "score_pct": 40.0, "missing_skills": []})
        return results

    # TF-IDF vectorisation
    org_texts = [build_org_text(o) for o in eligible]
    corpus    = [student_text] + org_texts

    vectorizer = TfidfVectorizer(
        stop_words="english",
        ngram_range=(1, 2),
        max_features=5000,
        min_df=1,
        sublinear_tf=True,
    )
    tfidf_matrix = vectorizer.fit_transform(corpus)
    student_vec  = tfidf_matrix[0]
    org_vecs     = tfidf_matrix[1:]
    similarities = cosine_similarity(student_vec, org_vecs).flatten()

    # Sector boost ×1.2
    preferred = (profile.preferred_industry or "").strip().lower()
    for i, org in enumerate(eligible):
        org_sector = (org.sector if hasattr(org, "sector") else org["sector"]).lower()
        if preferred and org_sector == preferred:
            similarities[i] = min(similarities[i] * 1.2, 1.0)

    # Rank top-N
    ranked_idx = similarities.argsort()[::-1][:top_n]

    # Missing skills analysis
    student_skill_tokens = set(re.split(r"[\s,;/]+", (profile.skills or "").lower()))

    results = []
    for idx in ranked_idx:
        org   = eligible[idx]
        score = float(similarities[idx])

        name        = org.name        if hasattr(org, "name")        else org["name"]
        sector      = org.sector      if hasattr(org, "sector")      else org["sector"]
        website     = org.website     if hasattr(org, "website")     else org.get("website","#")
        description = org.description if hasattr(org, "description") else org["description"]
        keywords    = org.keywords    if hasattr(org, "keywords")    else org.get("keywords","")

        score_pct = min(round((score * 12 + 0.30) * 100, 1), 95.0)
        org_kw_tokens = set(re.split(r"[\s,]+", (keywords or "").lower()))
        missing = [s for s in CS_SKILLS if s in org_kw_tokens and s not in student_skill_tokens][:4]

        results.append({
            "name":           name,
            "sector":         sector,
            "website":        website or "#",
            "description":    description,
            "score_pct":      score_pct,
            "missing_skills": missing,
        })

    return results
