from validator import validate_svg

def test_rejects_invalid_xml():
    assert not validate_svg('<svg')['parseable']

def test_rejects_scripts():
    svg='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><script>alert(1)</script></svg>'
    assert not validate_svg(svg)['safe_svg']

def test_text_unproven_bounds():
    svg='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><title>Demo</title><text x="5" y="5">One</text><text x="5" y="25">Two</text><text x="5" y="50">Three</text><circle cx="50" cy="50" r="10"><animate attributeName="r" values="10;12;10" dur="2s" repeatCount="indefinite"/></circle></svg>'
    checks=validate_svg(svg)
    assert checks['parseable'] and checks['title_and_labels'] and checks['animated'] and checks['safe_svg']
    assert not checks['within_viewbox']
