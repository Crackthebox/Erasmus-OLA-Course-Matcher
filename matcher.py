from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

content=0.5
outcomes=0.25
ects=0.15
level=0.1
def score_level(home_level: str, host_level: str) -> float:
    if home_level.strip().lower() == host_level.strip().lower():
        return 1.0
    return 0.0


def score_ects(home_ects: int, host_ects: int) -> float:
    if home_ects <= 0 or host_ects <= 0:
        raise ValueError("ECTS credits must be positive integers")
    if home_ects > host_ects:
        home_ects, host_ects = host_ects, home_ects
    return home_ects / host_ects

def score_text_similarity(text_a: str, text_b: str) -> float:
    if not text_a or not text_b or not text_a.strip() or not text_b.strip():
        return 0.0
    vectorizer=TfidfVectorizer(stop_words="english")
    try:
        tfidf_matrix=vectorizer.fit_transform([text_a,text_b])
    except ValueError:
        return 0.0
    score = float(cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0])
    return min(1.0, max(0.0, score))

def score_content(home_description: str, host_description: str) -> float:
    return score_text_similarity(home_description, host_description)


def score_outcomes(home_outcomes: str, host_outcomes: str) -> float:
    return score_text_similarity(home_outcomes, host_outcomes)

def score_course_pair(home_course: dict, host_course: dict) -> dict:
    S_content = score_content(home_course["description"], host_course["description"])
    S_outcomes = score_outcomes(home_course["learning_outcomes"], host_course["learning_outcomes"])
    S_ects = score_ects(home_course["ects"], host_course["ects"])
    S_level = score_level(home_course["level"], host_course["level"])

    S_final = content * S_content + outcomes * S_outcomes + ects * S_ects + level * S_level
    S_final = round(S_final, 4)

    breakdown = {
        "content": round(S_content, 4),
        "outcomes": round(S_outcomes, 4),
        "ects": round(S_ects, 4),
        "level": round(S_level, 4),
    }

    explanation = []

    if S_content >= 0.5:
        explanation.append(f"Strong syllabus content similarity ({round(S_content * 100, 1)}%).")
    elif S_content >= 0.2:
        explanation.append(f"Moderate syllabus content similarity ({round(S_content * 100, 1)}%).")
    else:
        explanation.append(f"Low syllabus content similarity ({round(S_content * 100, 1)}%).")

    if S_outcomes >= 0.5:
        explanation.append(f"Strong learning outcomes overlap ({round(S_outcomes * 100, 1)}%).")
    elif S_outcomes >= 0.2:
        explanation.append(f"Moderate learning outcomes overlap ({round(S_outcomes * 100, 1)}%).")
    else:
        explanation.append(f"Low learning outcomes overlap ({round(S_outcomes * 100, 1)}%).")

    if S_ects == 1.0:
        explanation.append(f"Exact ECTS match ({home_course['ects']} ECTS).")
    else:
        explanation.append(f"Partial ECTS match (home: {home_course['ects']}, host: {host_course['ects']}).")

    if S_level == 1.0:
        explanation.append(f"Exact academic level match ({home_course['level']}).")
    else:
        explanation.append(f"Academic level mismatch (home: {home_course['level']}, host: {host_course['level']}).")

    return {
        "total_score": S_final,
        "breakdown": breakdown,
        "explanation": explanation,
    }

def rank_matches(home_course: dict, host_courses: list[dict], top_k: int = 5) -> list[dict]:
    if top_k <= 0:
        return []

    scored_pairs = []
    for host_course in host_courses:
        pair_result = score_course_pair(home_course, host_course)
        pair_result["host_course"] = host_course
        scored_pairs.append(pair_result)

    scored_pairs.sort(key=lambda x: x["total_score"], reverse=True)
    return scored_pairs[:top_k]



