from types import SimpleNamespace

from eligibility import allowed_branches, check


def student(cgpa=8.0, branch="CSE", year=4):
    return SimpleNamespace(cgpa=cgpa, branch=branch, year=year)


def test_branch_names_are_compared_whole():
    # "Metallurgy" contains "all" and "Botany" contains "any"; neither opens the drive to everyone.
    assert allowed_branches("Civil, Metallurgy") == ["civil", "metallurgy"]
    assert allowed_branches("Botany") == ["botany"]
    assert check(student(branch="CSE"), branch="Civil, Metallurgy") == (False, ["Branch must be one of: Civil, Metallurgy"])
    assert check(student(branch="Metallurgy"), branch="Civil, Metallurgy")[0]


def test_open_to_all_branches():
    for rule in ("All", "any", "All branches", "CSE, Any branch", "", None):
        assert allowed_branches(rule) is None, rule
    assert check(student(branch=None), branch="All")[0]


def test_missing_profile_fields_are_reported():
    ok, reasons = check(student(cgpa=None, branch=None, year=None), cgpa=7.0, branch="CSE", year=4)
    assert not ok
    assert reasons == [
        "Min CGPA 7.0 required (yours: not set)",
        "Branch not set on your profile (required: CSE)",
        "Year not set on your profile (required: year 4)",
    ]


def test_eligible_student():
    assert check(student(), cgpa=7.5, branch="cse, ECE", year=4) == (True, [])
    assert check(student(year=3), year=4) == (False, ["Year 4 required (yours: 3)"])
