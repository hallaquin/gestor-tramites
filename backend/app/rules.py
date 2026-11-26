"""Conditional rules: which requirements apply to a citizen's answers."""
from .models import Procedure, Requirement


class RuleError(ValueError):
    pass


def check_answers(procedure: Procedure, answers: dict[str, str]) -> None:
    valid = {q.key: {o.value for o in q.options} for q in procedure.questions}
    if set(answers) != set(valid):
        raise RuleError("Responda todas las preguntas")
    for key, value in answers.items():
        if value not in valid[key]:
            raise RuleError(f"Respuesta no válida para '{key}'")


def applies(requirement: Requirement, answers: dict[str, str]) -> bool:
    """Values of one question are OR-ed; different questions are AND-ed."""
    allowed: dict[str, set[str]] = {}
    for c in requirement.conditions:
        allowed.setdefault(c.question.key, set()).add(c.option_value)
    return all(answers.get(key) in values for key, values in allowed.items())


def applicable_requirements(procedure: Procedure, answers: dict[str, str]) -> list[Requirement]:
    return [r for r in procedure.requirements if applies(r, answers)]
