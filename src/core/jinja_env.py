"""Jinja2 template environment for report generation."""

from pathlib import Path
from jinja2 import Environment, FileSystemLoader, select_autoescape


_env: Environment | None = None


def get_jinja_env() -> Environment:
    """
    Get or create the Jinja2 environment.

    Returns:
        Configured Jinja2 Environment
    """
    global _env

    if _env is None:
        # Template directory
        template_dir = Path(__file__).parent.parent / "templates"
        template_dir.mkdir(parents=True, exist_ok=True)

        _env = Environment(
            loader=FileSystemLoader(str(template_dir)),
            autoescape=select_autoescape(["html", "xml"]),
            trim_blocks=True,
            lstrip_blocks=True,
        )

        # Add custom filters
        _env.filters["truncate_content"] = lambda s, length=500: (
            s[:length] + "..." if len(s) > length else s
        )

    return _env


def get_template(template_name: str):
    """
    Get a template by name.

    Args:
        template_name: Name of the template file (e.g., "report.md.j2")

    Returns:
        Jinja2 Template object
    """
    env = get_jinja_env()
    return env.get_template(template_name)


def render_template(template_name: str, **context) -> str:
    """
    Render a template with the given context.

    Args:
        template_name: Name of the template file
        **context: Template variables

    Returns:
        Rendered template string
    """
    template = get_template(template_name)
    return template.render(**context)
