.. practicebank documentation master file, created by
   sphinx-quickstart on Wed Nov 15 22:52:09 2023.
   You can adapt this file completely to your liking, but it should at least
   contain the root `toctree` directive.

practicebank
============

`practicebank` is a static site generator that builds websites from a
collection of practice problems. Problems can be written in two formats: LaTeX
using `DSCTeX <https://eldridgejm.github.io/dsctex>`_, or in
Gradescope-flavored markdown. `practicebank` is built on top of `panprob
<https://eldridgejm.github.io/panprob/>`_.

Usage
-----

To build a website from a bank of practice problems, use the `build` subcommand, like so:

.. code:: bash

   practicebank build <path_to_practice_bank> <output_directory> --template <path_to_template>

The template file is optional. If provided, it should be in the form of a
Python format string containing the following fields:

- :code:`{title}`: The title of the page.
- :code:`{relative_path_to_root}`: The relative path to the root of the website.
- :code:`{body}`: The content of the page.

Embedding in another site
~~~~~~~~~~~~~~~~~~~~~~~~~

By default, each page is a standalone HTML document that loads MathJax and
highlight.js itself. To embed the pages in a site that wraps them in its own
theme, pass :code:`--fragment` instead of :code:`--template`:

.. code:: bash

   practicebank build <path_to_practice_bank> <output_directory> --fragment

Each page is then written as an HTML fragment without :code:`<html>`,
:code:`<head>` or :code:`<body>`, and without loading MathJax or highlight.js.
The host site should provide both. The output is designed to work with their
default configurations:

- Inline math is delimited by :code:`\(...\)` and display math by
  :code:`\[...\]`.
- Code blocks are written as :code:`<pre class="code"><code
  class="language-python">...</code></pre>`, with the problem's language.

Each correct option of a multiple-choice or select-all question is marked with
a :code:`data-correct` attribute on its :code:`<div class="choice">`, so that a
host page's scripts can check a student's answer.

Pages that contain problems include a small :code:`<style>` block, scoped to
practicebank's classes, that places each multiple-choice option on the same
line as its radio button or checkbox.
When badges are configured (see `Badges`_), they also include the badge
filter's own :code:`<style>` and :code:`<script>`, so the filter works in the
host's pages without anything from the host.

.. toctree::
   :maxdepth: 2
   :caption: Contents:

Creating Practice Banks
-----------------------

To use `practicebank`, you must first create a bank of practice problems.
Formally, a practice bank is a directory containing a `practicebank.yaml`
configuration file, and a collection of problem subdirectories. Each problem
subdirectory must be a number, and the subdirectory must contain either
:code:`problem.md` or :code:`problem.tex` (but not both).

An example directory structure of a practice bank is shown below:

.. code:: bash

    ├── 01/
    │   ├── image.png
    │   └── problem.md
    ├── 02/
    │   ├── code.py
    │   └── problem.tex
    ├── 03/
    │   ├── code.py
    │   └── problem.tex
    └── practicebank.yaml

The problem files themselves may contain metadata in the form of a YAML
frontmatter block. For markdown problems, this frontmatter consists of a line
of three dashes, followed by a YAML block, followed by another line of three
dashes. For LaTeX problems, the frontmatter consists of all lines at the top of
the file that begin with :code:`%%`; the :code:`%%` and at most one space after
it are removed from each line, and the rest is read as YAML, so indentation
after the :code:`%%` and its space is kept and nested blocks work. The YAML frontmatter may
contain five fields, all optional:

- :code:`tags`: a list of strings.
- :code:`source`: a string that describes the origin of the problem.
- :code:`main_skills`: a list of strings, the skills the problem is mainly
  about, and :code:`supporting_skills`: a list of strings, the skills it also
  uses. They are listed in :code:`problems.json`; the pages don't show them.
- :code:`extra`: a mapping that practicebank ignores. It is reserved for other
  tools that keep their own metadata in problem files, so
  their keys can never clash with keys practicebank adds later. Its contents
  can be any YAML and are not checked (not even :code:`${...}` in strings is
  touched); they are available as :code:`Problem.extra`. It must be a mapping
  if given; an empty :code:`extra:` is the same as leaving it out.

Any other top-level key is an error, so a typo like :code:`tag:` is caught.
For example, the frontmatter for a markdown problem might look like:

.. code:: yaml

    ---
    tags:
      - "algebra"
      - "geometry"
    source: "2023-wi-midterm_01"
    ---

The frontmatter for a LaTeX problem might look like:

.. code:: latex

    %% tags: ["algebra", "geometry"]
    %% source: "2023-wi-midterm_01"
    %% main_skills: [mst-prim-trace, mst-kruskal-trace]
    %% supporting_skills: [graph-basics]
    %% extra:
    %%   difficulty: 3

Because only one space after :code:`%%` is removed, write every top-level key
as :code:`%% key:`. A line like :code:`%%  source:` (two spaces) among
one-space lines is indented one column too far, and the problem fails to load
with a YAML error. (If every line uses two spaces, the whole block is indented
alike and still loads.)

Configuration
-------------

The :code:`practicebank.yaml` file may contain the following keys, all of
which are optional:

- :code:`description`: Text shown at the top of the index page.
- :code:`tagsets`: A list of problem sets, each of which gets its own page
  listing every problem with one of its tags. Each has an :code:`identifier`
  (the page's file name), a :code:`title`, a :code:`description`, and
  :code:`tags`: a list of tags, or :code:`__ALL__` for every tag. A problem
  is in the set if it has any of these tags. See `Tagsets and listed tags`_.
- :code:`default_code_language`: The language given to code blocks that
  don't name one (e.g., a Markdown fence with no language), so that syntax
  highlighters that skip unlabelled blocks still highlight them.
- :code:`badges`: A list of tags to show as a symbol next to a problem's
  number instead of as tags. See `Badges`_.
- :code:`unlisted_tags`: A list of tag patterns, with shell-style wildcards
  (:code:`*`, :code:`?`, :code:`[...]`), for tags that are left out of lists
  of tags, e.g. :code:`["lecture-*"]`. Defaults to :code:`[]`. See
  `Tagsets and listed tags`_.
- :code:`base_url`: The URL at which the built site is served (e.g.
  :code:`https://example.com/practice`), used for absolute URLs in
  :code:`problems.json` and the prompt card. :code:`--base-url` on the command
  line overrides it. Without either, those URLs are relative to the site's root.
- :code:`export_extra`: whether :code:`problems.json` includes each problem's
  :code:`extra`. Defaults to :code:`false`, since :code:`extra` may hold notes
  that shouldn't be public.
- :code:`problem_files`: whether to write each problem as a markdown file,
  :code:`problems/<identifier>.md`. Defaults to :code:`false`. See
  `Problem files`_.
- :code:`prompt_card`: A card at the top of each tagset page with a prompt for
  students to copy. See `Prompt card`_.

For example:

.. code:: yaml

    description: Practice problems for the course.
    tagsets:
      - identifier: midterm-01
        title: Midterm 01
        description: Practice for Midterm 01.
        tags: [recursion, time complexity]
    badges:
      - tag: hard
        symbol: "🌶️"
        title: "One of the hardest problems on past exams"

Tagsets and listed tags
~~~~~~~~~~~~~~~~~~~~~~~

A tagset's :code:`tags` decide which problems it has: a problem is in the
tagset if it has any of them (or the tagset is :code:`__ALL__`). The tags the
tagset *lists*, though, under "Tags in this problem set:" on its page, under
its heading on the index, and as its :code:`tags` in `problems.json`_, are the
listed tags of the problems in it, sorted alphabetically. They needn't be the
tags it is defined by, and a tag the tagset names that none of its problems has
isn't listed.

A tag is listed unless it is a badge's tag or matches one of the patterns in
:code:`unlisted_tags`. Each problem's "Tags:" line shows only its listed tags.
An unlisted tag still works everywhere else: it selects problems for tagsets,
it gets its own page in :code:`tags/`, and it is among a problem's
:code:`tags` in :code:`problems.json`.

This lets a tagset be defined by tags that are exact but uninformative, while
it lists the topics its problems cover. For example, a course can tag each
problem with the lecture it belongs to, and define each exam by its lectures:

.. code:: yaml

    unlisted_tags: ["lecture-*"]
    tagsets:
      - identifier: midterm-01
        title: Midterm 01
        description: Practice for Midterm 01.
        tags: [lecture-01, lecture-02, lecture-03, lecture-04]

The Midterm 01 page then has exactly the problems from lectures 1 to 4, and
lists their topics (say, "recursion" and "time complexity"), but not
"lecture-01" to "lecture-04". Defining it by topics instead would also pull in
later problems that touch one of those topics.

Badges
~~~~~~

A badge is a tag that is shown as a symbol after the problem's number, as in
"Problem #294 🌶️", rather than in the problem's list of tags. Each entry in
:code:`badges` has:

- :code:`tag`: The tag, as it appears in problems' frontmatter.
- :code:`symbol`: The text shown after the problem's number.
- :code:`title` (optional): A tooltip for the symbol, also used as its
  accessible label. Defaults to the tag.
- :code:`filter_label` (optional): The label of the badge's filter switch
  (see below), e.g. "Show only the hardest problems 🌶️". Defaults to the
  symbol followed by "only", as in "🌶️ only".

A badge's tag gets no tag page, and isn't listed on the index, on tagset pages
(even a tagset that names it, or uses :code:`__ALL__`), or with a problem's
tags. It doesn't select problems for a tagset either: a problem with a badge
appears wherever its other tags put it. Its problem's
:code:`<div class="problem-outer">` carries a :code:`data-badges` attribute
listing its badges' tags.

When badges are configured, each page that lists problems (tagset pages and
tag pages, standalone or :code:`--fragment`) has a switch at the top for each
badge, labelled with its :code:`filter_label` or, by default, its symbol, as
in "🌶️ only". The switches sit between two thin rules, in the page's own font
and colors, and each whole row is clickable. Off, the page shows every
problem; on, only the problems with that badge (turning one switch on turns
the others off). Each switch is a :code:`<button role="switch">`, so it works
from the keyboard and with screen readers; its focus ring shows only for
keyboard focus. It's plain inline JavaScript and
CSS, included in the page itself:

- The choice is kept in the browser's :code:`localStorage`, so it carries over
  to the other pages.
- :code:`?only=<tag>` in a page's URL turns the filter on when the page loads,
  overriding the stored choice. The page's URL is kept in step with the
  toggle, so it can be shared.
- When the filter hides every problem on a page, the page says so, e.g. "No
  🌶️ problems in this topic."
- On a toggle, the switch moves at once and the problems are shown or hidden
  once it has finished sliding (or, with reduced motion, right after it is
  drawn). Showing a couple hundred problems with math takes the browser a
  noticeable moment, and this keeps that from freezing the switch.
- Without JavaScript, the toggle is hidden and every problem is shown.


problems.json
-------------

Besides the pages, :code:`practicebank build` (standalone or
:code:`--fragment`) writes :code:`problems.json`: an index of the practice bank
in one file, for programs to read, such as an AI assistant that picks problems
for a student to practice. It lists where each problem is, the topics it covers
(its tags) and the skills it tests, but not the problem itself: no statements,
choices or solutions. Each top-level key is on its own
line, and so is each problem.

At the top level:

- :code:`base_url`: the base URL, if one was given.
- :code:`problem_count`: the number of problems, and :code:`last_problem`: the
  highest problem number, so a reader can check that it saw every problem.
- :code:`tagsets`: each tagset's :code:`identifier`, :code:`title`, page
  :code:`url` and :code:`tags`: the tags it lists (see
  `Tagsets and listed tags`_).
- :code:`problems`: the problems, in order.

Each problem has:

- :code:`number`: its identifier, as in "Problem #190".
- :code:`url`: where it is on the site: the page of the first tagset that has
  it (or of its first tag, if no tagset has it), with a text fragment,
  :code:`#:~:text=Problem%20%23190`, that scrolls to it (pages have no
  per-problem anchors).
- :code:`tags`, including badge and unlisted tags, and :code:`tagsets`: the identifiers of
  the tagsets it appears on.
- :code:`main_skills` and :code:`supporting_skills`: the skills it tests, from
  its frontmatter.
- :code:`file`: the URL of its markdown file, if :code:`problem_files` is true
  (see `Problem files`_).
- :code:`extra`: its frontmatter's :code:`extra`, as it is, but only if
  :code:`export_extra` is true in the configuration.

Keys with no value (e.g. a problem with no tags) are left out.

Problem files
-------------

With :code:`problem_files: true`, :code:`practicebank build` also writes each
problem as a small markdown file, :code:`problems/<identifier>.md`, for a
program (such as an AI tutor) to read one problem at a time without fetching a
whole page of problems. Each file has:

- a heading, :code:`# Problem #190`, and a list of the problem's tags, skills
  and where it is on the site;
- :code:`## Problem`: its statement. Multiple-choice, select-all and true/false
  options follow it, lettered :code:`**A.**`, :code:`**B.**`, ..., after "Choose
  one.", "Choose all that apply." or "True or false?". A problem with parts has
  its shared setup, then :code:`### Part 1`, :code:`### Part 2`, ...;
- :code:`## Solution`: its solution, with the correct choices first
  ("Correct: B"), and a :code:`### Part N` for each part.

The text is markdown: math is left as LaTeX, in :code:`$...$` and
:code:`$$...$$`; code is fenced, with its language (or
:code:`default_code_language`); and images are :code:`![](url)`, with absolute
URLs given a base URL. The contents of inline response boxes are left out of
the statement (shown as :code:`____`) and given at the start of the solution.

Prompt card
-----------

:code:`prompt_card` puts a card at the top of each tagset page, below its
description, with a prompt for a student to paste into an AI assistant, and a
button that copies it:

.. code:: yaml

    base_url: https://example.com/practice
    prompt_card:
      title: Studying with AI
      text: Paste this into ChatGPT or Claude to get help practicing these problems.
      prompt: >-
        Read {base_url}/ai-tutor.md and follow its instructions to help me
        practice for {tagset_title}, picking problems from {problems_url}.

:code:`prompt` is required, and is filled in for each page; its placeholders
are :code:`{tagset_title}`, :code:`{tagset_identifier}`, :code:`{tagset_url}`,
:code:`{problems_url}` and :code:`{base_url}` (without a trailing slash).
Write a literal brace as :code:`{{` or :code:`}}`. :code:`title` and
:code:`text` (HTML, like a tagset's description) are optional;
:code:`button_label` defaults to "Copy prompt", and :code:`show_label` and
:code:`hide_label` to "Show prompt" and "Hide prompt".

The card is a tinted strip with an icon, the title and text, a button that
copies the prompt, and a toggle that shows it below the strip; the prompt is
hidden until the student shows it. It is an
:code:`<aside class="practicebank-prompt-card">`. Its colors are translucent,
over the page's own background and text color, so it suits light and dark
themes; a host site can change its accent color by setting
:code:`--practicebank-prompt-accent` on it (and the button's text color with
:code:`--practicebank-prompt-accent-text`, and the icon's with
:code:`--practicebank-prompt-icon`). On a narrow page, the buttons move to a
row of their own. Without JavaScript, the
buttons are hidden and the prompt is shown, so it can still be selected and
copied.


Indices and tables
==================

* :ref:`genindex`
* :ref:`modindex`
* :ref:`search`
