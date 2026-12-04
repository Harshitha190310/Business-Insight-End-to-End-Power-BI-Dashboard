from pipeline import previews


def test_previews_render(model, tmp_path):
    files = previews.render_all(model, tmp_path)
    assert [f.name for f in files] == ["homepage.png", "finance.png", "sales.png", "marketing.png", "supplychain.png"]
    for f in files:
        assert f.exists() and f.stat().st_size > 50_000
        assert f.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


def test_formatters():
    assert previews.money(1_234_567) == "$1.2M"
    assert previews.money(2_500_000_000) == "$2.50B"
    assert previews.pct(0.1234) == "12.3%"
