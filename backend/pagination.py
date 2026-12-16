"""Optional paging for list endpoints.

Without ?page the endpoint returns the whole list as before, so existing
clients keep working. With ?page=N (and optionally ?per_page, at most 100)
it returns {"items": [...], "total": ..., "page": ..., "pages": ...}.
"""
from flask import jsonify, request

DEFAULT_PER_PAGE = 25
MAX_PER_PAGE = 100


def _int_arg(name, default, low, high):
    try:
        value = int(request.args.get(name, default))
    except (TypeError, ValueError):
        value = default
    return max(low, min(high, value))


def paginate(query, serialize):
    if 'page' not in request.args:
        return jsonify([serialize(x) for x in query.all()]), 200
    page = _int_arg('page', 1, 1, 10**6)
    per_page = _int_arg('per_page', DEFAULT_PER_PAGE, 1, MAX_PER_PAGE)
    total = query.order_by(None).count()
    items = query.limit(per_page).offset((page - 1) * per_page).all()
    return jsonify({
        'items': [serialize(x) for x in items],
        'total': total,
        'page': page,
        'per_page': per_page,
        'pages': (total + per_page - 1) // per_page,
    }), 200
