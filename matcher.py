from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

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

