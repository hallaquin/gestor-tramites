"""Conditional rules over the JSON content of a procedure version."""


class RuleError(ValueError):
    pass


def check_answers(questions: list[dict], answers: dict[str, str]) -> None:
    valid = {q["key"]: {o["value"] for o in q["options"]} for q in questions}
    if set(answers) != set(valid):
        raise RuleError("Responda todas las preguntas")
    for key, value in answers.items():
        if value not in valid[key]:
            raise RuleError(f"Respuesta no válida para '{key}'")


def applicable_requirements(requirements: list[dict], answers: dict[str, str]) -> list[dict]:
    """Values of one question are OR-ed; different questions are AND-ed."""
    return [
        r for r in requirements
        if all(answers.get(key) in values for key, values in r["conditions"].items())
    ]
