import pytest

EN_TETES_ATTENDUS = {
    "X-Content-Type-Options": "nosniff",
    "Content-Security-Policy": "default-src 'none'",
    "Cache-Control": "no-store",
}


@pytest.mark.parametrize("route", ["/health", "/tasks", "/tasks/999", "/tasks/search?q=x"])
def test_en_tetes_securite(client, route):
    """Les en-têtes de sécurité sont présents sur toutes les routes, y compris les erreurs."""
    resp = client.get(route)
    for nom, valeur in EN_TETES_ATTENDUS.items():
        assert resp.headers.get(nom) == valeur, f"{nom} absent ou incorrect sur {route}"
