from streamlit.testing.v1 import AppTest


def test_app_starts():
    at = AppTest.from_file("../app/main.py").run()
    assert not at.exception
    assert at.title[0].value == "AgroAlerta Satelital"
    assert at.subheader[0].value == "Sin datos cargados"


