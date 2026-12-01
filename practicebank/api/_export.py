"""Writes an index of a practice bank as a single JSON file, ``problems.json``.

The index is meant to be read by programs, including AI assistants that fetch it
from the web. It lists each problem's number, where it is on the site, its tags
(the topics it covers) and the skills it tests, but not the problem itself. Its
frontmatter's ``extra``, which may hold private notes, is included only if the
configuration's ``export_extra`` is true. Each problem is written on its own line.

"""

import functools
import json
import pathlib
import typing
import urllib.parse

from ..types import PracticeBank, Problem, TagSet
from . import _tagsets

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


def _drop_empty(d: dict) -> dict:
    return {k: v for k, v in d.items() if v not in (None, "", [], {})}


def tagsets_of(pb: PracticeBank, problem: Problem) -> typing.List[str]:
    """The identifiers of the tagsets a problem appears on, in config order."""
    return [
        ts.identifier
        for ts in pb.config.tagsets.values()
        if _tagsets.in_tagset(pb, ts, problem)
    ]


def problem_url(
    pb: PracticeBank, problem: Problem, base_url: typing.Optional[str]
) -> typing.Optional[str]:
    """Where a problem is on the site.

    The page of the first tagset that has it (or of its first tag, if no tagset
    has it), with a text fragment that scrolls to it.

    """
    tagsets = tagsets_of(pb, problem)
    if tagsets:
        page = _tagset_page(pb.config.tagsets[tagsets[0]])
    elif problem.tags:
        page = _tag_page(sorted(problem.tags)[0])
    else:
        return None
    return url_for(base_url, page) + _TEXT_FRAGMENT.format(identifier=problem.identifier)


def problem_file(problem: Problem) -> str:
    """The path of a problem's markdown file, relative to the site's root."""
    return f"problems/{problem.identifier}.md"


def _export_problem(
    pb: PracticeBank,
    problem: Problem,
    base_url: typing.Optional[str],
) -> dict:
    entry = {
        "number": problem.identifier,
        "url": problem_url(pb, problem, base_url),
        "file": (
            url_for(base_url, problem_file(problem)) if pb.config.problem_files else None
        ),
        "tags": sorted(problem.tags),
        "tagsets": tagsets_of(pb, problem),
        "main_skills": list(problem.main_skills),
        "supporting_skills": list(problem.supporting_skills),
        "extra": problem.extra if pb.config.export_extra else None,
    }
    return _drop_empty(entry)


def _dumps_line(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"), default=str)


def write_problems_json(
    pb: PracticeBank,
    output: pathlib.Path,
    base_url: typing.Optional[str] = None,
    tagset_tags: typing.Optional[typing.Callable[[TagSet], typing.List[str]]] = None,
) -> dict:
    """Writes ``problems.json`` in the output directory.

    Parameters
    ----------
    pb : PracticeBank
        The practice bank.
    output : pathlib.Path
        The output directory.
    base_url : Optional[str]
        The URL at which the output directory is served. URLs in the export are
        absolute if it is given, and relative to the output directory otherwise.
    tagset_tags : Callable[[TagSet], list[str]]
        Gives the tags a tagset lists. Defaults to the listed tags of its
        problems.

    Returns
    -------
    dict
        The exported data.

    """
    problems = [
        _export_problem(pb, problem, base_url)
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
                "tags": (tagset_tags or functools.partial(_tagsets.tagset_tags, pb))(ts),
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
