import pathlib
import typing

from . import exceptions


class Problem(typing.NamedTuple):
    """A problem."""

    contents: str
    format: str
    tags: typing.Set[str]
    identifier: str
    path: pathlib.Path
    source: typing.Optional[str] = None
    # the skills the problem tests: the ones it is mainly about, and the ones it
    # also uses
    main_skills: typing.Sequence[str] = ()
    supporting_skills: typing.Sequence[str] = ()
    # metadata under the frontmatter's reserved ``extra`` key; practicebank
    # ignores it
    extra: typing.Dict[str, typing.Any] = {}


class TagSet(typing.NamedTuple):
    """A set of tags."""

    identifier: str
    title: str
    description: str
    tags: typing.Union[str, typing.Set[str]]


class Badge(typing.NamedTuple):
    """A tag that is shown as a symbol next to a problem's number.

    Badge tags are not listed with a problem's other tags and get no tag page.
    Pages that list problems can be filtered to show only problems with a badge.

    """

    tag: str
    symbol: str
    title: typing.Optional[str] = None
    filter_label: typing.Optional[str] = None


class PromptCard(typing.NamedTuple):
    """A card at the top of each tagset page with a prompt to copy.

    ``prompt`` is a template: ``{tagset_title}``, ``{tagset_identifier}``,
    ``{tagset_url}``, ``{problems_url}`` and ``{base_url}`` are filled in for
    each tagset page.

    """

    prompt: str
    title: typing.Optional[str] = None
    text: typing.Optional[str] = None
    button_label: str = "Copy prompt"
    show_label: str = "Show prompt"
    hide_label: str = "Hide prompt"


class Config(typing.NamedTuple):
    """A configuration for a :class:`PracticeBank`."""

    description: str
    tagsets: typing.Mapping[str, TagSet]
    badges: typing.Sequence[Badge] = ()
    default_code_language: typing.Optional[str] = None
    # the URL at which the built site is served, for absolute URLs in
    # problems.json and in the prompt card
    base_url: typing.Optional[str] = None
    # whether problems.json includes each problem's extra metadata, which may be
    # private, so it is left out unless asked for
    export_extra: bool = False
    # whether to write each problem as a markdown file, problems/<identifier>.md
    problem_files: bool = False
    prompt_card: typing.Optional[PromptCard] = None
    # patterns (shell-style wildcards) of tags that are left out of lists of
    # tags, but still select problems for tagsets and get tag pages
    unlisted_tags: typing.Sequence[str] = ()


class PracticeBank(typing.NamedTuple):
    config: Config
    problems: typing.Sequence[Problem]
    root: pathlib.Path
    invalid_problems: typing.Optional[typing.Sequence[exceptions.ProblemError]] = None
