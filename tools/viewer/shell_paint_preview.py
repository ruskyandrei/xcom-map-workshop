"""Paintable shell charts for picking a local top, independent of mesh cuts."""
import paths
paths.use('bake')
import shell_paint  # noqa: E402


def preview(body):
    if not isinstance(body, dict) or body.keys() != {'generated'}:
        raise ValueError('Supply one generated shell to inspect its top charts.')
    return dict(charts=shell_paint.charts(body['generated'], triangles=True))
