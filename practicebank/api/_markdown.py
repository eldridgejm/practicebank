"""Writes each problem as a markdown file, ``problems/<identifier>.md``.

The files are meant to be read by programs, such as an AI tutor that fetches one
problem at a time: each is small, and holds the problem's statement (with its
choices and parts) and then its solution, as markdown with the LaTeX math left in
(``$...$`` and ``$$...$$``), code fenced, and images as ``![](url)``.

"""

import pathlib
import re
import typing
from textwrap import dedent

import panprob

from .. import exceptions
from ..types import Problem

class _Parts(typing.NamedTuple):
    """A problem, or one of its parts, split into what the export lists separately."""

    statement: str
    choices: typing.Optional[dict]
    solution: str


def _inline_code(code: str) -> str:
    """Inline code in backticks, using enough of them to hold any in the code."""
    longest = max((len(m) for m in re.findall(r"`+", code)), default=0)
    fence = "`" * (longest + 1)
    pad = " " if code.startswith("`") or code.endswith("`") else ""
    return f"{fence}{pad}{code}{pad}{fence}"


def _fenced_code(code: str, language: typing.Optional[str]) -> str:
    code = re.sub(r"^\s*\n", "", dedent(code)).rstrip()
    longest = max((len(m) for m in re.findall(r"^`{3,}", code, re.M)), default=2)
    fence = "`" * (longest + 1)
    return f"{fence}{language or ''}\n{code}\n{fence}"


class _MarkdownRenderer:
    """Renders a panprob AST as markdown.

    Solutions, multiple-choice options and the contents of inline response boxes
    are collected separately, rather than rendered in the statement.

    """

    def __init__(self, image_url: typing.Callable[[str], str], default_code_language=None):
        self.image_url = image_url
        self.default_code_language = default_code_language

    # blocks -------------------------------------------------------------------------

    def split(self, children) -> _Parts:
        """Renders a sequence of block nodes, separating the solution and choices."""
        statement, solution, answers = [], [], []
        choices = None

        for child in children:
            if isinstance(child, panprob.ast.Solution):
                solution.append(self.blocks(child.children))
            elif isinstance(
                child,
                (panprob.ast.MultipleChoice, panprob.ast.MultipleSelect, panprob.ast.TrueFalse),
            ):
                if choices is not None:
                    raise panprob.exceptions.RenderError(
                        "more than one set of choices in a problem (or part)"
                    )
                choices = self.choices(child)
            else:
                statement.append(self.block(child, answers))

        solution_md = "\n\n".join(s for s in solution if s)
        if answers:
            boxes = "; ".join(answers)
            prefix = "Answer: " if len(answers) == 1 else "Answers (in order): "
            solution_md = (prefix + boxes + "\n\n" + solution_md).strip()

        return _Parts(
            statement="\n\n".join(s for s in statement if s),
            choices=choices,
            solution=solution_md,
        )

    def blocks(self, children) -> str:
        return "\n\n".join(s for s in (self.block(c, []) for c in children) if s)

    def block(self, node, answers: list) -> str:
        ast = panprob.ast
        if isinstance(node, ast.Paragraph):
            return self.inline(node.children, answers).strip()
        if isinstance(node, ast.DisplayMath):
            return f"$${node.latex.strip()}$$"
        if isinstance(node, ast.AlignMath):
            env = "align*" if node.starred else "align"
            return f"$$\\begin{{{env}}}{node.latex}\\end{{{env}}}$$"
        if isinstance(node, ast.Code):
            return _fenced_code(node.code, node.language or self.default_code_language)
        if isinstance(node, ast.ImageFile):
            return f"![]({self.image_url(node.relative_path)})"
        if isinstance(node, ast.Solution):
            # a solution nested somewhere unusual: keep it, marked
            return "Solution: " + self.blocks(node.children)
        if isinstance(node, (ast.Text, ast.InlineMath, ast.InlineCode, ast.InlineResponseBox)):
            return self.inline([node], answers)
        if isinstance(node, ast.CodeFile):
            raise panprob.exceptions.RenderError(
                f"code file {node.relative_path} was not read into the problem"
            )
        raise panprob.exceptions.RenderError(
            f"no markdown renderer for AST node '{type(node).__name__}'"
        )

    # inline -------------------------------------------------------------------------

    def inline(self, children, answers: list) -> str:
        ast = panprob.ast
        out = []
        for node in children:
            if isinstance(node, ast.Text):
                text = node.text
                if node.bold and node.italic:
                    text = f"***{text.strip()}***"
                elif node.bold:
                    text = f"**{text.strip()}**"
                elif node.italic:
                    text = f"*{text.strip()}*"
                if text != node.text:
                    # keep the spaces around emphasis outside of it
                    lead = " " if node.text.startswith(" ") else ""
                    trail = " " if node.text.endswith(" ") and len(node.text) > 1 else ""
                    text = lead + text + trail
                out.append(text)
            elif isinstance(node, ast.InlineMath):
                out.append(f"${node.latex.strip()}$")
            elif isinstance(node, ast.InlineCode):
                out.append(_inline_code(node.code))
            elif isinstance(node, ast.InlineResponseBox):
                answers.append(self.inline(node.children, []).strip())
                out.append("____")
            else:
                out.append(self.block(node, answers))
        return "".join(out)

    # choices ------------------------------------------------------------------------

    def choices(self, node) -> dict:
        ast = panprob.ast
        if isinstance(node, ast.TrueFalse):
            return {
                "type": "true/false",
                "options": {"A": "True", "B": "False"},
                "correct": ["A" if node.solution else "B"],
            }

        options, correct = {}, []
        for i, choice in enumerate(node.children):
            letter = _letter(i)
            options[letter] = self.blocks(choice.children)
            if choice.correct:
                correct.append(letter)

        result = {
            "type": "select all" if isinstance(node, ast.MultipleSelect) else "multiple choice",
            "options": options,
        }
        # without a marked choice, which are correct isn't known
        if correct:
            result["correct"] = correct
        return result


def _letter(i: int) -> str:
    letters = ""
    i += 1
    while i:
        i, r = divmod(i - 1, 26)
        letters = chr(ord("A") + r) + letters
    return letters



# problem files ========================================================================

_CHOICE_INSTRUCTIONS = {
    "multiple choice": "Choose one.",
    "select all": "Choose all that apply.",
    "true/false": "True or false?",
}


def _choices_markdown(choices: dict) -> str:
    lines = [_CHOICE_INSTRUCTIONS[choices["type"]]]
    for letter, text in choices["options"].items():
        lines.append(f"**{letter}.** {text}")
    return "\n\n".join(lines)


def _solution_markdown(parts: _Parts) -> str:
    """A solution: the correct choices, if known, then the explanation."""
    pieces = []
    if parts.choices and parts.choices.get("correct"):
        correct = parts.choices["correct"]
        if parts.choices["type"] == "true/false":
            answer = parts.choices["options"][correct[0]]
        else:
            answer = ", ".join(correct)
        pieces.append(f"Correct: {answer}")
    if parts.solution:
        pieces.append(parts.solution)
    return "\n\n".join(pieces)


def _statement_markdown(parts: _Parts) -> str:
    pieces = [parts.statement]
    if parts.choices:
        pieces.append(_choices_markdown(parts.choices))
    return "\n\n".join(p for p in pieces if p)


def render_problem(
    problem: Problem,
    tree,
    image_url: typing.Callable[[str], str],
    page_url: typing.Optional[str] = None,
    default_code_language: typing.Optional[str] = None,
) -> str:
    """Renders a problem as a markdown document: a header, the problem, the solution.

    Parameters
    ----------
    problem : Problem
        The problem.
    tree : panprob.ast.Problem
        Its parsed AST, with its code read in; image paths are given to
        ``image_url``.
    image_url : Callable[[str], str]
        Gives the URL of an image from its path in the AST.
    page_url : Optional[str]
        Where the problem is on the site, given in the header.
    default_code_language : Optional[str]
        The language of code blocks that don't name one.

    """
    renderer = _MarkdownRenderer(image_url, default_code_language)
    subproblems = [c for c in tree.children if isinstance(c, panprob.ast.Subproblem)]
    try:
        own = renderer.split(
            [c for c in tree.children if not isinstance(c, panprob.ast.Subproblem)]
        )
        parts = [renderer.split(sp.children) for sp in subproblems]
    except panprob.exceptions.RenderError as exc:
        raise exceptions.ProblemError(problem.identifier, str(exc))

    header = [f"# Problem #{problem.identifier}", ""]
    if problem.tags:
        header.append(f"- Tags: {', '.join(sorted(problem.tags))}")
    if problem.main_skills:
        header.append(f"- Main skills: {', '.join(problem.main_skills)}")
    if problem.supporting_skills:
        header.append(f"- Supporting skills: {', '.join(problem.supporting_skills)}")
    if page_url:
        header.append(f"- On the website: {page_url}")

    sections = ["\n".join(header).rstrip(), "## Problem"]
    statement = _statement_markdown(own)
    if statement:
        sections.append(statement)
    for i, part in enumerate(parts, start=1):
        sections += [f"### Part {i}", _statement_markdown(part)]

    sections.append("## Solution")
    own_solution = _solution_markdown(own)
    if own_solution:
        sections.append(own_solution)
    for i, part in enumerate(parts, start=1):
        solution = _solution_markdown(part)
        if solution:
            sections += [f"### Part {i}", solution]
    if not own_solution and not any(_solution_markdown(p) for p in parts):
        sections.append("(No solution is given.)")

    return "\n\n".join(s for s in sections if s) + "\n"


def write_problem_files(
    problems: typing.Sequence[Problem],
    trees: typing.Mapping[str, typing.Any],
    output: pathlib.Path,
    image_url: typing.Callable[[Problem, str], str],
    page_urls: typing.Mapping[str, typing.Optional[str]],
    default_code_language: typing.Optional[str] = None,
):
    """Writes ``problems/<identifier>.md`` in the output directory for each problem."""
    directory = output / "problems"
    directory.mkdir(parents=True, exist_ok=True)
    for problem in problems:
        text = render_problem(
            problem,
            trees[problem.identifier],
            lambda path, problem=problem: image_url(problem, path),
            page_url=page_urls.get(problem.identifier),
            default_code_language=default_code_language,
        )
        (directory / f"{problem.identifier}.md").write_text(text)
