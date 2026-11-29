"""Exports a practice bank as a single JSON file, ``problems.json``.

The export is meant to be read by programs, including AI assistants that fetch
it from the web, so it is compact: problems are written as markdown (with their
LaTeX math left in, as ``$...$`` and ``$$...$$``), not HTML, and nothing is
repeated. Each problem is written on its own line.

"""

import json
import pathlib
import re
import typing
import urllib.parse
from textwrap import dedent

import panprob

from .. import exceptions
from ..types import PracticeBank, Problem, TagSet

# the problem's number, as its heading on a page shows it ("Problem #190"), as a
# text fragment, so that a link scrolls to the problem. pages have no per-problem
# anchors. a text fragment matches whole words, so #19 doesn't match #190.
_TEXT_FRAGMENT = "#:~:text=Problem%20%23{identifier}"


def url_for(base_url: typing.Optional[str], relative: str) -> str:
    """Joins a path relative to the root of the built site onto the base URL.

    Without a base URL, the path is returned as it is (relative to the site's
    root).

    """
    if not base_url:
        return relative
    return base_url.rstrip("/") + "/" + relative


def _tagset_page(tagset: TagSet) -> str:
    return f"{tagset.identifier}.html"


def _tag_page(tag: str) -> str:
    return "tags/" + urllib.parse.quote(f"{tag}.html")


# markdown rendering ===================================================================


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


def _drop_empty(d: dict) -> dict:
    return {k: v for k, v in d.items() if v not in (None, "", [], {})}


def _export_problem(
    pb: PracticeBank,
    problem: Problem,
    tree,
    base_url: typing.Optional[str],
) -> dict:
    def image_url(path: str) -> str:
        # copy_images has already rewritten the path to be relative to the root
        return url_for(base_url, path)

    renderer = _MarkdownRenderer(image_url, pb.config.default_code_language)

    subproblems = [c for c in tree.children if isinstance(c, panprob.ast.Subproblem)]
    try:
        if subproblems:
            # the problem's own text: everything that isn't a part
            own = renderer.split(
                [c for c in tree.children if not isinstance(c, panprob.ast.Subproblem)]
            )
            parts = [
                _drop_empty(renderer.split(sp.children)._asdict()) for sp in subproblems
            ]
        else:
            own = renderer.split(tree.children)
            parts = []
    except panprob.exceptions.RenderError as exc:
        raise exceptions.ProblemError(problem.identifier, str(exc))

    tagsets = [
        ts.identifier
        for ts in pb.config.tagsets.values()
        if ts.tags == "__ALL__" or problem.tags.intersection(ts.tags)
    ]

    if tagsets:
        page = _tagset_page(pb.config.tagsets[tagsets[0]])
    elif problem.tags:
        page = _tag_page(sorted(problem.tags)[0])
    else:
        page = None

    entry = {
        "number": problem.identifier,
        "url": (
            url_for(base_url, page) + _TEXT_FRAGMENT.format(identifier=problem.identifier)
            if page
            else None
        ),
        "tags": sorted(problem.tags),
        "tagsets": tagsets,
        "extra": problem.extra,
        "statement": own.statement,
        "choices": own.choices,
        "solution": own.solution,
        "parts": parts,
    }
    return _drop_empty(entry)


def _dumps_line(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"), default=str)


def write_problems_json(
    pb: PracticeBank,
    trees: typing.Mapping[str, typing.Any],
    output: pathlib.Path,
    base_url: typing.Optional[str] = None,
    tagset_tags: typing.Optional[typing.Callable[[TagSet], typing.List[str]]] = None,
) -> dict:
    """Writes ``problems.json`` in the output directory.

    Parameters
    ----------
    pb : PracticeBank
        The practice bank.
    trees : Mapping[str, panprob.ast.Problem]
        Each problem's parsed AST, by identifier, with its code read in and its
        images' paths relative to the root of the built site.
    output : pathlib.Path
        The output directory.
    base_url : Optional[str]
        The URL at which the output directory is served. URLs in the export are
        absolute if it is given, and relative to the output directory otherwise.
    tagset_tags : Callable[[TagSet], list[str]]
        Gives the tags of a tagset.

    Returns
    -------
    dict
        The exported data.

    """
    problems = [
        _export_problem(pb, problem, trees[problem.identifier], base_url)
        for problem in pb.problems
    ]

    header = {
        "base_url": base_url,
        "problem_count": len(problems),
        "last_problem": max((p["number"] for p in problems), default=None),
        "tagsets": [
            {
                "identifier": ts.identifier,
                "title": ts.title,
                "url": url_for(base_url, _tagset_page(ts)),
                "tags": tagset_tags(ts) if tagset_tags else sorted(ts.tags),
            }
            for ts in pb.config.tagsets.values()
        ],
    }
    header = {k: v for k, v in header.items() if v is not None}

    # every key on its own line, and each problem on its own line: readable, and
    # nearly as small as JSON without any whitespace
    lines = ["{"]
    for key, value in header.items():
        lines.append(f"{json.dumps(key)}: {_dumps_line(value)},")
    lines.append('"problems": [')
    lines.append(",\n".join(_dumps_line(p) for p in problems))
    lines.append("]")
    lines.append("}")

    (output / "problems.json").write_text("\n".join(lines) + "\n")

    return {**header, "problems": problems}
