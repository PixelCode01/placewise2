import re

from eligibility import check_drive

# Each skill with the other names people write for it.
SKILLS = {
    'python': [],
    'java': [],
    'javascript': ['js', 'ecmascript'],
    'typescript': [],
    'sql': ['mysql', 'sqlite', 'postgresql', 'postgres', 't-sql', 'pl/sql'],
    'flask': [],
    'django': [],
    'react': ['reactjs', 'react.js'],
    'vue': ['vuejs', 'vue.js'],
    'node': ['nodejs', 'node.js'],
    'git': ['github', 'gitlab'],
    'docker': [],
    'kubernetes': ['k8s'],
    'linux': [],
    'aws': ['amazon web services'],
    'machine learning': ['ml'],
    'deep learning': [],
    'data analysis': ['data analytics'],
    'excel': ['ms excel', 'microsoft excel'],
    'c': [],
    'c++': ['cpp'],
    'embedded systems': ['embedded', 'microcontrollers', 'microcontroller'],
    'c#': ['csharp'],
    'rest api': ['rest apis', 'restful api', 'restful apis'],
    'html': ['html5'],
    'css': ['css3'],
    'mongodb': ['mongo'],
    'postgresql': ['postgres'],
    'redis': [],
    'celery': [],
    'pandas': [],
    'numpy': [],
    'scikit': ['scikit-learn', 'sklearn'],
}


def _pattern(name):
    # Whole words only: "excellent" is not Excel and "digital" is not Git.
    return re.compile(r'(?<![\w+#.])' + re.escape(name) + r'(?![\w+#]|\.\w)')


PATTERNS = {skill: [_pattern(n) for n in [skill] + aliases] for skill, aliases in SKILLS.items()}


def mentions(text, skill):
    return any(p.search(text) for p in PATTERNS[skill])


def run_ats_check(student, drive):
    matched = []
    missing = []

    if drive.job_description:
        student_text = ', '.join(s.strip().lower() for s in (student.skills or '').split(','))
        for kw in extract_keywords(drive.job_description.lower()):
            (matched if mentions(student_text, kw) else missing).append(kw)

    total = len(matched) + len(missing)
    score = round(len(matched) / total * 100) if total else 0
    eligibility_ok, eligibility_notes = check_drive(student, drive)

    return {
        'score': score,
        'matched_skills': matched,
        'missing_skills': missing,
        'eligible': eligibility_ok,
        'eligibility_notes': eligibility_notes,
        'recommendation': grade(score, eligibility_ok)
    }


def extract_keywords(text):
    text = text.lower()
    return [skill for skill in SKILLS if mentions(text, skill)]


def grade(score, eligible):
    if not eligible:
        return 'not eligible'
    if score >= 80:
        return 'strong match'
    if score >= 50:
        return 'partial match'
    if score >= 20:
        return 'weak match'
    return 'no skill overlap'
