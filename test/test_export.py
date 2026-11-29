"""Tests for problems.json and the prompt card."""

import json
import pathlib
from textwrap import dedent

from pytest import fixture, raises

from util import Example

from practicebank import build, exceptions


def _config(**extra):
    return {
        "tagsets": [
            {
                "identifier": "quiz-01",
                "title": "Quiz 01",
                "description": "Quiz 01 practice.",
                "tags": ["recursion"],
            },
            {
                "identifier": "midterm-01",
                "title": "Midterm 01",
                "description": "Midterm 01 practice.",
                "tags": ["recursion", "sorting"],
            },
        ],
        **extra,
    }


@fixture()
def bank(tmpdir):
    root = pathlib.Path(tmpdir) / "bank"
    example = Example(root)
    example.write_config(_config(base_url="https://example.com/practice/"))

    example.write_problem(
        "01",
        "dsctex",
        dedent(
            r"""
            %% tags: [recursion]
            %% extra:
            %%   main_skills: [rec-trace]
            %%   note: ${not interpolated}
            \begin{prob}
                What is $f(3)$, \textbf{exactly}? See \mintinline{python}{f}.

                \begin{minted}{python}
                def f(n):
                    return n
                \end{minted}

                \begin{soln}
                    It is $3$.

                    \[ f(3) = 3 \]
                \end{soln}
            \end{prob}
            """
        ).strip(),
    )

    example.write_problem(
        "02",
        "dsctex",
        dedent(
            r"""
            %% tags: [sorting]
            \begin{prob}
                Which is fastest?

                \begin{choices}
                    \choice Bubble sort
                    \correctchoice Mergesort
                \end{choices}

                \begin{soln}
                    Mergesort.
                \end{soln}
            \end{prob}
            """
        ).strip(),
    )

    example.write_problem(
        "03",
        "dsctex",
        dedent(
            r"""
            %% tags: [sorting]
            \begin{prob}
                Consider an array.

                \begin{subprobset}
                    \begin{subprob}
                        Is it sorted?

                        \begin{soln}
                            No.
                        \end{soln}
                    \end{subprob}
                    \begin{subprob}
                        Which apply?

                        \begin{choices}[rectangle]
                            \correctchoice Has $n$ elements
                            \correctchoice Is an array
                            \choice Is a tree
                        \end{choices}
                    \end{subprob}
                \end{subprobset}
            \end{prob}
            """
        ).strip(),
    )

    example.write_problem(
        "04",
        "gsmd",
        dedent(
            r"""
            ---
            tags: [recursion]
            ---
            Look at the figure.

            ![](./figure.png)

            How many nodes?

            [[5]]
            """
        ).strip(),
    )
    (root / "04" / "figure.png").write_bytes(b"\x89PNG fake")

    return root


def _load(out):
    return json.loads((out / "problems.json").read_text())


def test_problems_json_is_written_for_standalone_and_fragment_builds(bank, tmpdir):
    for fragment in (False, True):
        out = pathlib.Path(tmpdir / f"out-{fragment}")
        build(bank, out, fragment=fragment)
        assert _load(out)["problem_count"] == 4


def test_top_level_lists_counts_and_tagsets(bank, tmpdir):
    out = pathlib.Path(tmpdir / "out")
    build(bank, out)
    data = _load(out)

    assert data["base_url"] == "https://example.com/practice/"
    assert data["problem_count"] == 4
    assert data["last_problem"] == "04"
    assert data["tagsets"][1] == {
        "identifier": "midterm-01",
        "title": "Midterm 01",
        "url": "https://example.com/practice/midterm-01.html",
        "tags": ["recursion", "sorting"],
    }


def test_problem_has_url_tags_tagsets_and_extra(bank, tmpdir):
    out = pathlib.Path(tmpdir / "out")
    build(bank, out)
    p = _load(out)["problems"][0]

    assert p["number"] == "01"
    # the first tagset it is on, with a text fragment for its heading
    assert p["url"] == (
        "https://example.com/practice/quiz-01.html#:~:text=Problem%20%2301"
    )
    assert p["tags"] == ["recursion"]
    assert p["tagsets"] == ["quiz-01", "midterm-01"]
    assert p["extra"] == {"main_skills": ["rec-trace"], "note": "${not interpolated}"}


def test_statement_and_solution_are_markdown_with_math_left_in(bank, tmpdir):
    out = pathlib.Path(tmpdir / "out")
    build(bank, out)
    p = _load(out)["problems"][0]

    assert p["statement"] == (
        "What is $f(3)$, **exactly**? See `f`.\n\n"
        "```python\ndef f(n):\n    return n\n```"
    )
    assert p["solution"] == "It is $3$.\n\n$$f(3) = 3$$"
    assert "<" not in json.dumps(p)


def test_choices_are_listed_with_the_correct_ones(bank, tmpdir):
    out = pathlib.Path(tmpdir / "out")
    build(bank, out)
    p = _load(out)["problems"][1]

    assert p["statement"] == "Which is fastest?"
    assert p["choices"] == {
        "type": "multiple choice",
        "options": {"A": "Bubble sort", "B": "Mergesort"},
        "correct": ["B"],
    }
    assert p["solution"] == "Mergesort."


def test_parts_are_listed_separately(bank, tmpdir):
    out = pathlib.Path(tmpdir / "out")
    build(bank, out)
    p = _load(out)["problems"][2]

    assert p["statement"] == "Consider an array."
    assert p["parts"] == [
        {"statement": "Is it sorted?", "solution": "No."},
        {
            "statement": "Which apply?",
            "choices": {
                "type": "select all",
                "options": {"A": "Has $n$ elements", "B": "Is an array", "C": "Is a tree"},
                "correct": ["A", "B"],
            },
        },
    ]


def test_images_have_absolute_urls(bank, tmpdir):
    out = pathlib.Path(tmpdir / "out")
    build(bank, out)
    p = _load(out)["problems"][3]

    assert p["statement"] == (
        "Look at the figure.\n\n"
        "![](https://example.com/practice/images/04/figure.png)\n\n"
        "How many nodes?"
    )
    assert p["solution"] == "5"
    assert (out / "images" / "04" / "figure.png").exists()


def test_base_url_argument_overrides_config(bank, tmpdir):
    out = pathlib.Path(tmpdir / "out")
    build(bank, out, base_url="http://127.0.0.1:8000/practice")
    data = _load(out)

    assert data["tagsets"][0]["url"] == "http://127.0.0.1:8000/practice/quiz-01.html"
    assert "http://127.0.0.1:8000/practice/images/04/figure.png" in (
        data["problems"][3]["statement"]
    )


def test_urls_are_relative_without_a_base_url(tmpdir):
    root = pathlib.Path(tmpdir) / "bank"
    example = Example(root)
    example.write_config(_config())
    example.write_problem("01", "gsmd", "---\ntags: [recursion]\n---\nHi.")

    out = pathlib.Path(tmpdir / "out")
    build(root, out)
    data = _load(out)

    assert "base_url" not in data
    assert data["tagsets"][0]["url"] == "quiz-01.html"
    assert data["problems"][0]["url"] == "quiz-01.html#:~:text=Problem%20%2301"


def test_each_problem_is_on_its_own_line(bank, tmpdir):
    out = pathlib.Path(tmpdir / "out")
    build(bank, out)
    lines = (out / "problems.json").read_text().splitlines()
    assert sum(line.startswith('{"number":') for line in lines) == 4


# prompt card ==========================================================================


def _bank_with_card(tmpdir, card):
    root = pathlib.Path(tmpdir) / "bank"
    example = Example(root)
    example.write_config(_config(base_url="https://example.com/practice", prompt_card=card))
    example.write_problem("01", "gsmd", "---\ntags: [recursion]\n---\nHi.")
    return root


def test_prompt_card_is_on_tagset_pages_with_the_prompt_filled_in(tmpdir):
    root = _bank_with_card(
        tmpdir,
        {
            "title": "Studying with AI",
            "text": "Paste this into a chatbot.",
            "prompt": "Quiz me for {tagset_title} ({tagset_identifier}, {tagset_url}) "
            "with {problems_url} and {base_url}/guide.md & <friends>.",
        },
    )
    out = pathlib.Path(tmpdir / "out")
    build(root, out, fragment=True)

    html = (out / "midterm-01.html").read_text()
    assert '<aside class="practicebank-prompt-card">' in html
    assert "Studying with AI" in html
    assert "Paste this into a chatbot." in html
    assert (
        "Quiz me for Midterm 01 (midterm-01, https://example.com/practice/midterm-01.html) "
        "with https://example.com/practice/problems.json and "
        "https://example.com/practice/guide.md &amp; &lt;friends&gt;."
    ) in html
    assert "<span>Copy prompt</span></button>" in html
    assert ">Show prompt</button>" in html
    # the buttons start out hidden, and the prompt shown, for pages without
    # JavaScript; the script hides the prompt and shows the buttons
    assert '<div class="practicebank-prompt-actions" hidden>' in html
    assert '<p class="practicebank-prompt" id="practicebank-prompt-midterm-01">' in html

    # the card comes after the description and before the tags
    assert html.index("Midterm 01 practice.") < html.index("practicebank-prompt-card\"")
    assert html.index("practicebank-prompt-card\"") < html.index("Tags in this problem set")


def test_prompt_card_is_not_on_index_or_tag_pages(tmpdir):
    root = _bank_with_card(tmpdir, {"prompt": "Quiz me on {tagset_title}."})
    out = pathlib.Path(tmpdir / "out")
    build(root, out)

    assert "practicebank-prompt-card\"" not in (out / "index.html").read_text()
    assert "practicebank-prompt-card\"" not in (out / "tags" / "recursion.html").read_text()


def test_no_prompt_card_by_default(tmpdir):
    root = pathlib.Path(tmpdir) / "bank"
    Example(root).write_config(_config())
    out = pathlib.Path(tmpdir / "out")
    build(root, out)
    assert "practicebank-prompt-card\"" not in (out / "quiz-01.html").read_text()


def test_prompt_card_with_unknown_placeholder_is_a_config_error(tmpdir):
    root = _bank_with_card(tmpdir, {"prompt": "Quiz me on {topic}."})
    with raises(exceptions.ConfigError):
        build(root, pathlib.Path(tmpdir / "out"))
