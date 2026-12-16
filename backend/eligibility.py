"""Whether a student meets a drive's CGPA, branch and year rules."""

OPEN_TO_ALL = {'all', 'any', 'all branches', 'any branch'}


def allowed_branches(rule):
    """The branches a drive accepts, or None when it is open to every branch.

    Branches are compared as whole names. Looking for "all" or "any" inside
    the text made "Civil, Metallurgy" and "Botany" open to everyone.
    """
    names = [b.strip().lower() for b in (rule or '').split(',') if b.strip()]
    if not names or any(name in OPEN_TO_ALL for name in names):
        return None
    return names


def check(student, cgpa=None, branch=None, year=None):
    """(eligible, reasons) for one drive's rules."""
    reasons = []
    if cgpa and (student.cgpa is None or student.cgpa < cgpa):
        reasons.append(f'Min CGPA {cgpa} required (yours: {student.cgpa if student.cgpa is not None else "not set"})')
    allowed = allowed_branches(branch)
    if allowed is not None:
        if not student.branch:
            reasons.append(f'Branch not set on your profile (required: {branch})')
        elif student.branch.strip().lower() not in allowed:
            reasons.append(f'Branch must be one of: {branch}')
    if year:
        if not student.year:
            reasons.append(f'Year not set on your profile (required: year {year})')
        elif student.year != year:
            reasons.append(f'Year {year} required (yours: {student.year})')
    return not reasons, reasons


def check_drive(student, drive):
    return check(student, drive.eligibility_cgpa, drive.eligibility_branch, drive.eligibility_year)


def check_drive_dict(student, d):
    return check(student, d.get('eligibility_cgpa'), d.get('eligibility_branch'), d.get('eligibility_year'))
