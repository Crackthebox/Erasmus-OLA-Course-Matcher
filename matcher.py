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