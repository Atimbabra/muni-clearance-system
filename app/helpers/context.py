from datetime import datetime
from .constants import DEPARTMENTS


def register_context(app):
    """Register template globals and custom Jinja2 filters."""

    @app.context_processor
    def inject_globals():
        return dict(
            now=datetime.utcnow(),
            DEPARTMENTS=DEPARTMENTS,
        )

    @app.template_filter('dt')
    def format_dt(value, fmt='%d %b %Y %H:%M'):
        if not value:
            return '—'
        if isinstance(value, str):
            try:
                value = datetime.fromisoformat(value)
            except ValueError:
                return value
        return value.strftime(fmt)

    @app.template_filter('date_only')
    def format_date(value):
        return format_dt(value, '%d %b %Y')

    @app.template_filter('clr_ref')
    def clr_ref(req_id):
        return f'CLR-{req_id:04d}'

    @app.template_filter('enumerate_items')
    def jinja_enumerate(iterable, start=0):
        return list(enumerate(iterable, start))
