import ast
from pathlib import Path


def test_recherche_injection_sql(client):
    """Une requête ?q=' OR '1'='1 ne doit renvoyer aucune tâche."""
    client.post("/tasks", json={"title": "Tâche A"})
    client.post("/tasks", json={"title": "Tâche B"})
    resp = client.get("/tasks/search", query_string={"q": "' OR '1'='1"})
    assert resp.status_code == 200
    assert resp.get_json() == []


def test_import_yaml_objet_python_refuse(client):
    """Un document YAML contenant !!python/object/apply:os.system doit être refusé (400)."""
    payload = "!!python/object/apply:os.system ['echo vulnerable']"
    resp = client.post("/tasks/import", data=payload, content_type="application/x-yaml")
    assert resp.status_code == 400


def test_serveur_dev_securise():
    """Serveur de développement : pas de debug=True, pas d'écoute sur toutes les interfaces."""
    tree = ast.parse(Path("wsgi.py").read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and getattr(node.func, "attr", "") == "run":
            kwargs = {k.arg: k.value for k in node.keywords}
            if "debug" in kwargs:
                assert not (isinstance(kwargs["debug"], ast.Constant) and kwargs["debug"].value is True)
            if "host" in kwargs and isinstance(kwargs["host"], ast.Constant):
                assert kwargs["host"].value != "0.0.0.0"
