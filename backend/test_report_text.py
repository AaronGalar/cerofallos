from types import SimpleNamespace

from backend.main import prepare_report_text


def test_corrects_common_typos_and_spanish_grammar_without_changing_valid_terms():
    report = SimpleNamespace(
        tests_performed="La prueva funciona.",
        result="La aplicacion no a respondido.",
        incidents="",
        evidence="",
        observations="",
        developer_summary="",
    )

    prepared = prepare_report_text(report)

    assert prepared["tests_performed"] == "La prueba funciona."
    assert prepared["result"] == "La aplicación no ha respondido."


def test_generates_an_editable_developer_summary_from_the_test_result():
    report = SimpleNamespace(
        tests_performed="Validar el inicio de sesión",
        result="El acceso funciona",
        incidents="",
        evidence="",
        observations="",
        developer_summary="",
    )

    prepared = prepare_report_text(report)

    assert "Validar el inicio de sesión" in prepared["developer_summary"]
    assert "El acceso funciona" in prepared["developer_summary"]
