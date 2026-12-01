"""Which problems a tagset has, and which tags are listed.

A problem is in a tagset if it has any of the tagset's tags (or the tagset is
``__ALL__``). Badge tags don't select problems.

A tag is *listed* unless it is a badge tag or matches one of the configured
``unlisted_tags`` patterns (shell-style wildcards, as in :mod:`fnmatch`). Only
listed tags are shown in lists of tags: a tagset's tags, and a problem's "Tags:"
line. Unlisted tags still select problems for tagsets and still get tag pages.

"""

import fnmatch
import typing

from ..types import PracticeBank, Problem, TagSet


def badge_tags(pb: PracticeBank) -> typing.Set[str]:
    """The tags that are configured as badges."""
    return {badge.tag for badge in pb.config.badges}


def matches_unlisted(tag: str, patterns: typing.Iterable[str]) -> bool:
    """Whether a tag matches one of the ``unlisted_tags`` patterns."""
    return any(fnmatch.fnmatchcase(tag, pattern) for pattern in patterns)


def is_listed(pb: PracticeBank, tag: str) -> bool:
    """Whether a tag is shown in lists of tags."""
    if tag in badge_tags(pb):
        return False
    return not matches_unlisted(tag, pb.config.unlisted_tags)


def listed_tags(pb: PracticeBank, tags: typing.Iterable[str]) -> typing.List[str]:
    """The listed tags among ``tags``, sorted alphabetically."""
    return sorted({tag for tag in tags if is_listed(pb, tag)})


def in_tagset(pb: PracticeBank, tagset: TagSet, problem: Problem) -> bool:
    """Whether a problem is in a tagset."""
    if tagset.tags == "__ALL__":
        return True
    return bool(problem.tags.intersection(set(tagset.tags) - badge_tags(pb)))


def problems_in(pb: PracticeBank, tagset: TagSet) -> typing.List[Problem]:
    """The problems in a tagset, in the bank's order."""
    return [problem for problem in pb.problems if in_tagset(pb, tagset, problem)]


def tagset_tags(pb: PracticeBank, tagset: TagSet) -> typing.List[str]:
    """The tags a tagset lists: the listed tags of its problems, sorted."""
    tags = set()
    for problem in problems_in(pb, tagset):
        tags.update(problem.tags)
    return listed_tags(pb, tags)
