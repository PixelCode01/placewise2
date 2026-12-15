import os
import re

import yaml

SPEC_PATH = os.path.join(os.path.dirname(__file__), '..', '..', 'api.yaml')


def spec_operations():
    spec = yaml.safe_load(open(SPEC_PATH))
    return {(path, method.upper()) for path, item in spec['paths'].items() for method in item}


def test_every_api_route_is_documented(app):
    documented = spec_operations()
    documented_paths = {p for p, _ in documented}
    missing = []
    for rule in app.url_map.iter_rules():
        if not rule.rule.startswith('/api/'):
            continue
        path = re.sub(r'<(?:\w+:)?(\w+)>', r'{\1}', rule.rule)[len('/api'):]
        if path not in documented_paths:
            missing.append(path)
    assert not missing, f'add these routes to api.yaml: {sorted(missing)}'


def test_documented_routes_exist(app):
    routes = {}
    for r in app.url_map.iter_rules():
        path = re.sub(r'<(?:\w+:)?(\w+)>', r'{\1}', r.rule)[len('/api'):]
        routes.setdefault(path, set()).update(r.methods)
    stale = [f'{m} {p}' for p, m in spec_operations() if p not in routes or m not in routes[p]]
    assert not stale, f'api.yaml documents routes that no longer exist: {stale}'


def test_spec_is_valid_openapi():
    from openapi_spec_validator import validate
    validate(yaml.safe_load(open(SPEC_PATH)))
