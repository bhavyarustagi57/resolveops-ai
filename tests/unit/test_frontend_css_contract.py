from pathlib import Path

STYLES = (Path(__file__).parents[2] / "frontend" / "src" / "styles.css").read_text(encoding="utf-8")


def test_timeline_content_uses_the_full_shrink_safe_track() -> None:
    assert "grid-template-columns: minmax(0, 1fr);" in STYLES
    assert "grid-template-columns: 0 minmax(0, 1fr);" not in STYLES
    assert ".timeline-content,\n.technical-details {" in STYLES
    assert "@media (max-width: 960px)" in STYLES


def test_technical_details_stack_at_390_css_pixels() -> None:
    phone_rules = STYLES.split("@media (max-width: 480px)", maxsplit=1)[1]
    assert ".technical-details dl div" in phone_rules
    assert "grid-template-columns: minmax(0, 1fr);" in phone_rules
    assert "@media (max-width: 720px)" in STYLES
