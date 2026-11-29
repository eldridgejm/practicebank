"""Tests for problem_files: each problem as problems/<identifier>.md."""

import json
import pathlib
from textwrap import dedent

from pytest import fixture

from util import Example

from practicebank import build


def _config(**extra):
    return {
        "base_url": "https://example.com/practice/",
        "tagsets": [
            {
                "identifier": "quiz-01",
                "title": "Quiz 01",
                "description": "Quiz 01 practice.",
                "tags": ["recursion", "sorting"],
            },
        ],
        **extra,
    }


@fixture()
def bank(tmpdir):
    root = pathlib.Path(tmpdir) / "bank"
    example = Example(root)
    example.write_config(_config(problem_files=True))

    example.write_problem(
        "01",
        "dsctex",
        dedent(
            r"""
            %% tags: [recursion]
            %% main_skills: [rec-trace]
            %% supporting_skills: [time-basics]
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
                    Mergesort runs in $\Theta(n \log n)$ time.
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


def _file(out, identifier):
    return (out / "problems" / f"{identifier}.md").read_text()


def test_each_problem_gets_a_file_for_standalone_and_fragment_builds(bank, tmpdir):
    for fragment in (False, True):
        out = pathlib.Path(tmpdir / f"out-{fragment}")
        build(bank, out, fragment=fragment)
        assert sorted(p.name for p in (out / "problems").iterdir()) == [
            "01.md",
            "02.md",
            "03.md",
            "04.md",
        ]


def test_file_has_a_header_the_problem_then_the_solution(bank, tmpdir):
    out = pathlib.Path(tmpdir / "out")
    build(bank, out)

    assert _file(out, "01") == dedent(
        """\
        # Problem #01

        - Tags: recursion
        - Main skills: rec-trace
        - Supporting skills: time-basics
        - On the website: https://example.com/practice/quiz-01.html#:~:text=Problem%20%2301

        ## Problem

        What is $f(3)$, **exactly**? See `f`.

        ```python
        def f(n):
            return n
        ```

        ## Solution

        It is $3$.

        $$f(3) = 3$$
        """
    )


def test_choices_are_lettered_and_the_solution_names_the_correct_ones(bank, tmpdir):
    out = pathlib.Path(tmpdir / "out")
    build(bank, out)
    text = _file(out, "02")

    assert "Which is fastest?\n\nChoose one.\n\n**A.** Bubble sort\n\n**B.** Mergesort" in text
    assert text.endswith(
        "## Solution\n\nCorrect: B\n\nMergesort runs in $\\Theta(n \\log n)$ time.\n"
    )
    # the answer isn't given away in the problem
    assert text.index("Correct: B") > text.index("## Solution")


def test_parts_are_numbered_in_the_problem_and_the_solution(bank, tmpdir):
    out = pathlib.Path(tmpdir / "out")
    build(bank, out)
    text = _file(out, "03")

    problem, solution = text.split("## Solution")
    assert "Consider an array.\n\n### Part 1\n\nIs it sorted?\n\n### Part 2\n\nWhich apply?" in problem
    assert "Choose all that apply." in problem
    assert "### Part 1\n\nNo.\n\n### Part 2\n\nCorrect: A, B\n" in solution


def test_images_have_absolute_urls(bank, tmpdir):
    out = pathlib.Path(tmpdir / "out")
    build(bank, out)
    text = _file(out, "04")

    assert "![](https://example.com/practice/images/04/figure.png)" in text
    assert text.endswith("## Solution\n\n5\n")
    assert (out / "images" / "04" / "figure.png").exists()


def test_problems_json_gives_each_problem_its_file(bank, tmpdir):
    out = pathlib.Path(tmpdir / "out")
    build(bank, out)
    problems = json.loads((out / "problems.json").read_text())["problems"]
    assert problems[0]["file"] == "https://example.com/practice/problems/01.md"


def test_no_problem_files_by_default(tmpdir):
    root = pathlib.Path(tmpdir) / "bank"
    example = Example(root)
    example.write_config(_config())
    example.write_problem("01", "gsmd", "---\ntags: [recursion]\n---\nHi.\n\n[[Hello.]]")

    out = pathlib.Path(tmpdir / "out")
    build(root, out)
    assert not (out / "problems").exists()
    assert "file" not in json.loads((out / "problems.json").read_text())["problems"][0]
