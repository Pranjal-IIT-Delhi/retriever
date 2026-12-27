"""Reading and changing settings by name, for the console (`retriever` with no question) and
`retriever config`.

A value typed in the terminal is parsed for its setting's type (a list as `a,b` or JSON, a switch
as on/off), checked by building the settings with it, and written to the user config file in the
form `load_settings` reads back. Where a value comes from is told the same way `load_settings`
decides it: this session, then environment variables, then `./.env`, then the config file, then
the budget preset, then the default.
"""

from __future__ import annotations

import json
import os
import typing
from pathlib import Path
from typing import Any

from pydantic import TypeAdapter, ValidationError

from .config import BUDGET_PRESETS, CONSOLE_ONLY, Settings, config_file, load_settings

# Settings whose values are never printed in full.
SECRET_SUFFIXES = ("_api_key",)
TRUE_WORDS = {"on", "true", "yes", "1"}
FALSE_WORDS = {"off", "false", "no", "0"}


class SettingError(ValueError):
    """An unknown setting, or a value that setting does not take; the message says which."""


def names() -> list[str]:
    return list(Settings.model_fields)


def env_name(name: str) -> str:
    return "RETRIEVER_" + name.upper()


def is_secret(name: str) -> bool:
    return name.endswith(SECRET_SUFFIXES)


def check_name(name: str) -> str:
    """The setting `name` stands for (case and dashes ignored, RETRIEVER_ prefix allowed)."""
    key = name.strip().lower().replace("-", "_")
    key = key.removeprefix("retriever_")
    if key in Settings.model_fields:
        return key
    close = [n for n in names() if key and key in n]
    hint = f" Did you mean: {', '.join(close[:5])}?" if close else " `settings` lists them all."
    raise SettingError(f"No setting named {name!r}.{hint}")


def _is_list(annotation: Any) -> bool:
    return typing.get_origin(annotation) is list


def choices(name: str) -> list[str]:
    """The values a setting takes when it is a fixed set (a Literal), else []."""
    annotation = Settings.model_fields[name].annotation
    if typing.get_origin(annotation) is typing.Literal:
        return [str(a) for a in typing.get_args(annotation)]
    if annotation is bool:
        return ["on", "off"]
    return []


def parse_value(name: str, text: str) -> Any:
    """`text` as a value of setting `name`. Lists: JSON (`["a","b"]`) or comma-separated (`a, b`),
    `[]` or nothing for an empty list. Switches: on/off, true/false, yes/no. `""` is an empty text."""
    field = Settings.model_fields[name]
    annotation = field.annotation
    text = text.strip()
    if _is_list(annotation):
        if text.startswith("["):
            try:
                value: Any = json.loads(text)
            except json.JSONDecodeError as exc:
                raise SettingError(f"{name}: not a JSON list ({exc.msg})") from None
        else:
            value = [part.strip().strip("\"'") for part in text.split(",") if part.strip().strip("\"'")]
    elif typing.get_origin(annotation) is dict:
        try:
            value = json.loads(text or "{}")
        except json.JSONDecodeError as exc:
            raise SettingError(f"{name}: not a JSON object ({exc.msg})") from None
    elif annotation is bool:
        word = text.lower()
        if word not in TRUE_WORDS | FALSE_WORDS:
            raise SettingError(f"{name} is a switch: on or off")
        value = word in TRUE_WORDS
    elif text in ('""', "''"):
        value = ""
    else:
        value = text
    try:
        return TypeAdapter(annotation).validate_python(value)
    except ValidationError as exc:
        allowed = choices(name)
        if allowed:
            raise SettingError(f"{name} takes one of: {', '.join(allowed)}") from None
        raise SettingError(f"{name}: {exc.errors()[0]['msg']}") from None


def build(session: dict[str, Any]) -> Settings:
    """The settings with this session's changes on top, checked (ranges included)."""
    try:
        return load_settings(**session)
    except ValidationError as exc:
        error = exc.errors()[0]
        where = ".".join(str(p) for p in error.get("loc", ())) or "settings"
        raise SettingError(f"{where}: {error['msg']}") from None


def config_text(value: Any) -> str:
    """A value as written in the config file, in the form load_settings reads back."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, list | dict):
        return json.dumps(value)
    text = str(value)
    if text == "":
        return '""'  # an empty value, not a missing one: the default would come back
    if any(c in text for c in " #\"'\t") and "'" not in text:
        return f"'{text}'"
    return text


def show(name: str, value: Any, reveal: bool = False) -> str:
    """A value for the terminal: lists as JSON, keys hidden but for their last 4 characters."""
    if isinstance(value, list | dict):
        return json.dumps(value)
    if isinstance(value, bool):
        return "on" if value else "off"
    text = str(value)
    if is_secret(name) and text and text != "not-needed" and not reveal:
        return "•" * 6 + text[-4:] if len(text) > 8 else "•" * 6
    return text if text else '""'


def _read_env_file(path: Path) -> dict[str, str]:
    from .wizard import read_config

    return {k.upper(): v for k, v in read_config(path).items()}


def source(name: str, session: dict[str, Any], settings: Settings | None = None) -> str:
    """Where the value of `name` comes from: session, environment, .env, config file, budget or default."""
    key = env_name(name)
    if name in session:
        return "session"
    if name in CONSOLE_ONLY:  # only the config file is read for it
        return "config file" if key in _read_env_file(config_file()) else "default"
    if any(k.upper() == key for k in os.environ):
        return "environment"
    if key in _read_env_file(Path(".env")):
        return ".env"
    if key in _read_env_file(config_file()):
        return "config file"
    if name in BUDGET_PRESETS["standard"]:
        budget = settings.budget if settings else "standard"
        return f"budget ({budget})"
    return "default"


def default(name: str) -> Any:
    field = Settings.model_fields[name]
    return field.get_default(call_default_factory=True)


def description(name: str) -> str:
    return Settings.model_fields[name].description or ""


def save(values: dict[str, Any]) -> Path:
    """Write these settings to the user config file (merged with what is there)."""
    from .wizard import write_config

    path = config_file()
    write_config(path, {env_name(name): config_text(value) for name, value in values.items()})
    return path


def unset(names_: list[str]) -> Path:
    """Remove these settings from the user config file."""
    from .wizard import write_config

    path = config_file()
    write_config(path, {env_name(name): None for name in names_})
    return path


def overridden(name: str) -> str:
    """Where a saved value would be hidden from: an environment variable or ./.env, else ""."""
    key = env_name(name)
    if name in CONSOLE_ONLY:
        return ""
    if any(k.upper() == key for k in os.environ):
        return f"the environment variable {key}"
    if key in _read_env_file(Path(".env")):
        return f"{key} in ./.env"
    return ""
