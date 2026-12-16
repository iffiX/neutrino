"""The dashboard, held against ui_behavior.md's "The dashboard".

What these pin: each active exit reads its node's name from the frame's
probes and falls back to its tag, a long name cut inside its pill; a day's
activity grid draws a label on every sixth hour, spanning the six cells.
"""

from pathlib import Path

FRONTEND_SRC_DIR = Path(__file__).resolve().parents[2] / "frontend/src"


def flat(name: str) -> str:
    """One frontend file with its whitespace folded to single spaces."""
    return " ".join((FRONTEND_SRC_DIR / name).read_text(encoding="utf-8").split())


def test_a_node_s_probe_carries_its_name_on_the_frame():
    types = flat("api_types.ts")
    probe = types.split("export interface NodeProbe {", 1)[1].split("}", 1)[0]

    assert "name: string;" in probe


def test_an_active_exit_reads_its_node_s_name_and_else_its_tag():
    exits = flat("active_exits.ts")
    page = flat("pages/dashboard_page.tsx")

    assert "name: probe?.name || outbound.tag," in exits
    assert (
        '<div className="dashboard_exit_tag" title={exit.name}> {exit.name} </div>'
    ) in page


def test_a_long_exit_name_is_cut_inside_its_pill():
    style = flat("pages/dashboard_page.css")

    assert ".dashboard_exit_text { min-width: 0; }" in style
    assert (
        ".dashboard_exit_tag { overflow: hidden; font-family: var(--font-mono); "
        "font-size: 13px; font-weight: 600; text-overflow: ellipsis; "
        "white-space: nowrap; }"
    ) in style


def test_a_day_s_hour_label_spans_its_six_cells():
    grid = flat("components/usage_grid.tsx")

    assert "const HOUR_LABEL_STEP = 6;" in grid
    assert 'const step = range === "week" ? 1 : HOUR_LABEL_STEP;' in grid
    assert (
        "{series.map((point, index) => index % step === 0 ? ( <span "
        'key={point.bucket} className="usage_grid_label" style={{ gridColumn: '
        "`span ${Math.min(step, series.length - index)}`, }} > "
        "{formatBucketLabel(point.bucket, range)} </span> ) : null, )}"
    ) in grid


def css_rule(style: str, selector: str) -> str:
    """The body of one CSS rule."""
    return style.split(f"{selector} {{", 1)[1].split("}", 1)[0]


def test_a_tile_s_value_and_detail_shrink_with_the_tile_on_one_line():
    style = flat("pages/dashboard_page.css")

    assert "container-type: inline-size;" in css_rule(
        style, ".dashboard_tiles .stat_tile"
    )
    value = css_rule(style, ".dashboard_tiles .stat_tile_value")
    assert "font-size: min(21px, 18cqi);" in value
    assert "white-space: nowrap;" in value
    detail = css_rule(style, ".dashboard_tiles .stat_tile_detail")
    assert "font-size: min(10px, 9cqi);" in detail
    assert "white-space: nowrap;" in detail
