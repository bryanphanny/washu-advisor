"""
Replaces the entire courses table with a curated ~150-course catalog.
Deletes all existing courses first, then inserts the new set.

Usage (from backend/):
    python -m app.seed.catalog_cleanup
"""

from app.database import get_db

# ── CSE ─────────────────────────────────────────────────────────────────────
CSE = [
    ("CSE 1007",  "Data Science Playground",                               1.0),
    ("CSE 1301",  "Introduction to Computer Science",                      3.0),
    ("CSE 1302",  "Introduction to Computer Engineering",                  3.0),
    ("CSE 1391",  "Seminar: Computer Science I",                           1.0),
    ("CSE 1392",  "Seminar: Computer Science II",                          1.0),
    ("CSE 2000",  "Engineering and Scientific Computing",                  3.0),
    ("CSE 2004",  "Web Development",                                       3.0),
    ("CSE 2107",  "Introduction to Data Science",                          3.0),
    ("CSE 2201",  "Internet of Things",                                    3.0),
    ("CSE 2301",  "Introduction to Parallel and Concurrent Programming",   3.0),
    ("CSE 2302",  "Programming Skills Workshop",                           1.0),
    ("CSE 2307",  "Programming Tools and Techniques",                      3.0),
    ("CSE 2400",  "Logic and Discrete Mathematics",                        3.0),
    ("CSE 2402",  "Discrete Math Seminar",                                 3.0),
    ("CSE 2407",  "Data Structures and Algorithms",                        3.0),
    ("CSE 2497",  "Seminar: Data Structures and Algorithms",               1.0),
    ("CSE 2506",  "Introduction to Human-Centered Design",                 3.0),
    ("CSE 2600",  "Introduction to Digital Logic and Computer Design",     3.0),
    ("CSE 3050",  "Responsible Data Science",                              3.0),
    ("CSE 3058",  "Programming Usable Interfaces",                         3.0),
    ("CSE 3101",  "Introduction to Intelligent Agents Using Science Fiction", 3.0),
    ("CSE 3103",  "Artificial Intelligence Lab",                           3.0),
    ("CSE 3104",  "Data Manipulation and Management",                      3.0),
    ("CSE 3106",  "Social Network Analysis",                               3.0),
    ("CSE 3300",  "Rapid Prototype Development and Creative Programming",  3.0),
    ("CSE 3302",  "Object-Oriented Software Development Laboratory",       3.0),
    ("CSE 3401",  "Parallel and Sequential Algorithms",                    3.0),
    ("CSE 3407",  "Analysis of Algorithms",                                3.0),
    ("CSE 3601",  "Introduction to Systems Software",                      3.0),
    ("CSE 3602",  "Computer Architecture",                                 3.0),
    ("CSE 3605",  "Elements of Computing Systems",                         3.0),
    ("CSE 4001",  "Independent Study",                                     6.0),
    ("CSE 4027",  "Introduction to Natural Language Processing",           3.0),
    ("CSE 4059",  "Applied Parallel Programming: GPUs",                    3.0),
    ("CSE 4061",  "Text Mining",                                           3.0),
    ("CSE 4101",  "AI and Society",                                        3.0),
    ("CSE 4102",  "Introduction to Artificial Intelligence",               3.0),
    ("CSE 4103",  "Web Privacy and Security",                              3.0),
    ("CSE 4106",  "Data Science for Complex Networks",                     3.0),
    ("CSE 4107",  "Introduction to Machine Learning",                      3.0),
    ("CSE 4109",  "Introduction to AI for Health",                         3.0),
    ("CSE 4202",  "Operating Systems Organization",                        3.0),
    ("CSE 4205",  "Programming Systems and Languages",                     3.0),
    ("CSE 4207",  "Cloud Computing With Big Data Applications",            3.0),
    ("CSE 4208",  "Multi-Paradigm Programming in C++",                     3.0),
    ("CSE 4301",  "Translation of Computer Languages",                     3.0),
    ("CSE 4303",  "Introduction to Computer Security",                     3.0),
    ("CSE 4304",  "Reverse Engineering and Malware Analysis",              3.0),
    ("CSE 4305",  "Database Management Systems",                           3.0),
    ("CSE 4307",  "Software Engineering Workshop",                         3.0),
    ("CSE 4308",  "Mobile Application Development",                        3.0),
    ("CSE 4393",  "Seminar: Capture the Flag (CTF) Studio",               1.0),
    ("CSE 4397",  "Technical Interviewing",                                2.0),
    ("CSE 4402",  "Introduction to Cryptography",                          3.0),
    ("CSE 4470",  "Introduction to Formal Languages and Automata",         3.0),
    ("CSE 4500",  "Video Game Programming",                                3.0),
    ("CSE 4502",  "Computer Graphics",                                     3.0),
    ("CSE 4504",  "Software Engineering for External Clients",             3.0),
    ("CSE 4507",  "Introduction to Visualization",                         3.0),
    ("CSE 4600",  "Switching Theory",                                      3.0),
    ("CSE 4602",  "Computer Systems Design",                               3.0),
    ("CSE 4607",  "Embedded Computing Systems",                            3.0),
    ("CSE 4608",  "Introduction to Quantum Computing",                     3.0),
    ("CSE 4690",  "Security of the Internet of Things",                    3.0),
    ("CSE 4703",  "Introduction to Computer Networks",                     3.0),
    ("CSE 4970",  "Senior Project I",                                      3.0),
    ("CSE 4971",  "Senior Project II",                                     3.0),
    ("CSE 4975",  "Undergraduate Honors Thesis",                           3.0),
]

# ── Finance / Accounting / Management ───────────────────────────────────────
FIN = [
    ("ACCT 2610", "Principles of Financial Accounting",           3.0,  "ACCT"),
    ("ACCT 2620", "Managerial Accounting",                        3.0,  "ACCT"),
    ("FIN 3150",  "Capital Markets and Financial Management",     3.0,  "FIN"),
    ("FIN 3175",  "Banking and Financial Institutions",           3.0,  "FIN"),
    ("FIN 4010",  "Advanced Valuation",                           1.5,  "FIN"),
    ("FIN 4023",  "Venture Capital Methods",                      1.5,  "FIN"),
    ("FIN 4024",  "Venture Capital Practice",                     1.5,  "FIN"),
    ("FIN 4025",  "Private Equity Methods",                       1.5,  "FIN"),
    ("FIN 4026",  "Private Equity Practice",                      1.5,  "FIN"),
    ("FIN 4232",  "Mergers and Acquisitions",                     1.5,  "FIN"),
    ("FIN 4280",  "Investment Praxis",                            3.0,  "FIN"),
    ("FIN 4370",  "Advanced Derivative Securities",               3.0,  "FIN"),
    ("FIN 4400",  "Real Estate Finance",                          1.5,  "FIN"),
    ("FIN 4410",  "Investments",                                  3.0,  "FIN"),
    ("FIN 4430",  "International Finance",                        3.0,  "FIN"),
    ("FIN 4480",  "Advanced Financial Management",                3.0,  "FIN"),
    ("FIN 4506",  "Financial Technology: Methods and Practice",   3.0,  "FIN"),
    ("FIN 4510",  "Options, Futures and Derivative Securities",   3.0,  "FIN"),
    ("FIN 4601",  "Research Methods in Finance",                  3.0,  "FIN"),
    ("MGT 4101",  "Business Strategy Capstone",                   3.0,  "MGT"),
]

# ── Mathematics ─────────────────────────────────────────────────────────────
MATH = [
    ("MATH 131",  "Calculus I",                                   3.0,  "MATH"),
    ("MATH 132",  "Calculus II",                                  3.0,  "MATH"),
    ("MATH 233",  "Calculus III (Honors)",                        3.0,  "MATH"),
    ("MATH 310",  "Foundations of Mathematics",                   3.0,  "MATH"),
    ("MATH 2130", "Calculus III",                                 3.0,  "MATH"),
    ("MATH 3200", "Introduction to Differential Equations",       3.0,  "MATH"),
    ("MATH 3300", "Matrix Algebra",                               3.0,  "MATH"),
    ("MATH 4111", "Introduction to Analysis",                     3.0,  "MATH"),
    ("MATH 4120", "Abstract Algebra I",                           3.0,  "MATH"),
    ("ESE 3260",  "Probability and Statistics",                   3.0,  "ESE"),
    ("ESE 3810",  "Signals and Systems",                          3.0,  "ESE"),
    ("SDS 2200",  "Elementary Probability and Statistics",        3.0,  "SDS"),
    ("SDS 3020",  "Applied Statistics",                           3.0,  "SDS"),
    ("SDS 4070",  "Regression and Applied Time Series",           3.0,  "SDS"),
]

# ── Natural Sciences ─────────────────────────────────────────────────────────
SCIENCE = [
    ("CHEM 105",  "Principles of General Chemistry I",            3.0,  "CHEM"),
    ("CHEM 105P", "Peer-Led Team-Learning: Gen Chem I",           1.0,  "CHEM"),
    ("CHEM 106",  "Principles of General Chemistry II",           3.0,  "CHEM"),
    ("CHEM 106P", "Peer-Led Team-Learning: Gen Chem II",          1.0,  "CHEM"),
    ("CHEM 111",  "Honors General Chemistry",                     3.0,  "CHEM"),
    ("CHEM 151",  "General Chemistry Laboratory I",               2.0,  "CHEM"),
    ("CHEM 152",  "General Chemistry Laboratory II",              2.0,  "CHEM"),
    ("CHEM 301",  "Organic Chemistry I",                          3.0,  "CHEM"),
    ("CHEM 302",  "Organic Chemistry II",                         3.0,  "CHEM"),
    ("BIOL 100A", "An Introduction to Biology",                   6.0,  "BIOL"),
    ("BIOL 2010", "Cell Biology",                                 3.0,  "BIOL"),
    ("BIOL 2651", "MedPrep I: The Lecture Series",                1.0,  "BIOL"),
    ("BIOL 2960", "Principles of Biology I",                      4.0,  "BIOL"),
    ("BIOL 3010", "Genetics",                                     3.0,  "BIOL"),
    ("PHYS 117",  "Introduction to Physics I",                    3.0,  "PHYS"),
    ("PHYS 118",  "Introduction to Physics II",                   3.0,  "PHYS"),
    ("PHYS 191",  "Physics I: Classical Mechanics",               3.0,  "PHYS"),
    ("PHYS 192",  "Physics II: Electromagnetism",                 3.0,  "PHYS"),
    ("PHYS 217",  "Introduction to Quantum Mechanics",            3.0,  "PHYS"),
]

# ── Writing / Engineering ────────────────────────────────────────────────────
WRITING = [
    ("CWP 118",   "College Writing",                              3.0,  "CWP"),
    ("CWP 1500",  "Academic and Professional Writing",            3.0,  "CWP"),
    ("CWP 3850",  "Technical Writing",                            3.0,  "CWP"),
    ("ENGR 3100", "Engineering Technical Communication",          3.0,  "ENGR"),
]

# ── Humanities & Social Sciences (curated sample) ───────────────────────────
HSS = [
    ("ECON 1011",  "Introduction to Microeconomics",              3.0,  "ECON"),
    ("ECON 1021",  "Introduction to Macroeconomics",              3.0,  "ECON"),
    ("ECON 3011",  "Intermediate Microeconomics",                 3.0,  "ECON"),
    ("ECON 3021",  "Intermediate Macroeconomics",                 3.0,  "ECON"),
    ("ECON 4100",  "Econometrics",                                3.0,  "ECON"),
    ("PSYCH 100B", "Introduction to Psychology",                  3.0,  "PSYCH"),
    ("PSYCH 204",  "Abnormal Psychology",                         3.0,  "PSYCH"),
    ("PSYCH 3030", "Cognitive Psychology",                        3.0,  "PSYCH"),
    ("PHIL 1630",  "Introduction to Ethics",                      3.0,  "PHIL"),
    ("PHIL 2600",  "Logic",                                       3.0,  "PHIL"),
    ("PHIL 3640",  "Philosophy of Mind",                          3.0,  "PHIL"),
    ("SOC 1010",   "Principles of Sociology",                     3.0,  "SOC"),
    ("SOC 1020",   "Social Problems",                             3.0,  "SOC"),
    ("SOC 3500",   "Research Methods in Sociology",               3.0,  "SOC"),
    ("POLS 1010",  "Introduction to American Politics",           3.0,  "POLS"),
    ("POLS 2030",  "Introduction to Comparative Politics",        3.0,  "POLS"),
    ("ANTHRO 1520","Introduction to Cultural Anthropology",       3.0,  "ANTHRO"),
    ("ANTHRO 2100","Archaeology and Human Origins",               3.0,  "ANTHRO"),
    ("ANTHRO 3050","Urban Anthropology",                          3.0,  "ANTHRO"),
    ("HISTORY 163","Freedom, Citizenship and the Making of American Life", 3.0, "HISTORY"),
    ("HISTORY 225","Modern European History",                     3.0,  "HISTORY"),
    ("HISTORY 301","American Political History",                  3.0,  "HISTORY"),
    ("AAS 206",    "Topics in African American and African Studies", 3.0, "AAS"),
    ("AAS 1000",   "Introduction to African American Studies",    3.0,  "AAS"),
    ("FILM 1600",  "Introduction to Film Studies",                3.0,  "FILM"),
    ("FILM 2610",  "American Cinema",                             3.0,  "FILM"),
    ("MUSIC 1700", "Introduction to Music History",               3.0,  "MUSIC"),
    ("WGSS 1100",  "Introduction to Women and Gender Studies",    3.0,  "WGSS"),
    ("WGSS 3100",  "Feminist Theory",                             3.0,  "WGSS"),
]


def build_rows() -> list[dict]:
    rows = []
    for code, name, credits in CSE:
        rows.append({"code": code, "name": name, "credits": credits, "department": "CSE"})
    for code, name, credits, dept in FIN:
        rows.append({"code": code, "name": name, "credits": credits, "department": dept})
    for code, name, credits, dept in MATH:
        rows.append({"code": code, "name": name, "credits": credits, "department": dept})
    for code, name, credits, dept in SCIENCE:
        rows.append({"code": code, "name": name, "credits": credits, "department": dept})
    for code, name, credits, dept in WRITING:
        rows.append({"code": code, "name": name, "credits": credits, "department": dept})
    for code, name, credits, dept in HSS:
        rows.append({"code": code, "name": name, "credits": credits, "department": dept})
    return rows


def run():
    db = get_db()

    print("Deleting all existing courses...")
    db.table("courses").delete().neq("code", "___NEVER___").execute()

    rows = build_rows()
    print(f"Inserting {len(rows)} curated courses...")

    # Insert in batches of 50 to stay well within payload limits
    batch_size = 50
    for i in range(0, len(rows), batch_size):
        db.table("courses").insert(rows[i:i + batch_size]).execute()
        print(f"  {min(i + batch_size, len(rows))}/{len(rows)} inserted")

    # Show department breakdown
    print("\nDepartment summary:")
    from collections import Counter
    counts = Counter(r["department"] for r in rows)
    for dept, n in sorted(counts.items()):
        print(f"  {dept:12s}: {n}")
    print(f"\nTotal: {len(rows)} courses")


if __name__ == "__main__":
    run()
