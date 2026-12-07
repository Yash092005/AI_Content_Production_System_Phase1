
"""Framework Router: deterministic content-structure selection."""
import re

CONVERSION_OBJECTIVES = {"Drive conversion",
                         "Encourage action", "Generate leads"}

_PROBLEM = re.compile(
    r"\b(solve|problem|fix|struggl\w*|avoid|stop|overcome|issue|troubleshoot)\b",
    re.I,
)
_OUTCOME = re.compile(
    r"\b(transform\w*|achieve|improve|become|outcome|grow|better|upgrade)\b",
    re.I,
)


def _problem_job(s):
    return bool(_PROBLEM.search(s.get("jtbd", "")))


def _outcome_job(s):
    return bool(_OUTCOME.search(s.get("jtbd", "")))


RULES = [
    (
        "problem_solving",
        lambda s: _problem_job(s),
        "PAS",
        "The reader faces a problem, so explain the problem, why it matters, and the solution.",
    ),
    (
        "desired_outcome",
        lambda s: _outcome_job(s),
        "BAB",
        "The content focuses on a desired improvement, so describe the current state, desired state, and bridge.",
    ),
    (
        "conversion",
        lambda s: (
            s["content_type"] == "CTA Page"
            or s["user_intent"] == "Transactional"
            or s["objective"] in CONVERSION_OBJECTIVES
        ),
        "AIDA",
        "The content needs to build attention and interest, establish desire, and guide the reader to action.",
    ),
    (
        "informational",
        lambda s: (
            s["user_intent"] == "Informational"
            and s["objective"] in {"Educate", "Build awareness"}
        ),
        "BLUF",
        "The reader needs an answer, so present the main takeaway first and then supporting detail.",
    ),
    (
        "blog_comparison",
        lambda s: (
            s["content_type"] == "Blog"
            and s["user_intent"] == "Commercial"
            and "compare" in s.get("jtbd", "").lower()
        ),
        "BLUF",
        "The reader is comparing options, so provide the key verdict first, followed by the comparison and supporting details.",
    ),
]


def route(strategy):
    """Return {framework, reason, rule}. First matching rule wins."""
    for name, test, framework, reason in RULES:
        if test(strategy):
            return {
                "framework": framework,
                "reason": reason,
                "rule": name,
            }

    return {
        "framework": "AIDA",
        "rule": "general_default",
        "reason": "No specialized framework matched. AIDA provides a general-purpose content structure.",
    }
