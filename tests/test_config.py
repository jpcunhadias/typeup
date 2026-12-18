from pathlib import Path

import pytest

from typeup.config import DEFAULT_FONT, load


def test_defaults_without_file(tmp_path: Path) -> None:
    cfg = load(tmp_path / "missing.toml")
    assert cfg.mainfont == DEFAULT_FONT
    assert cfg.mainfontoptions  # the default font is loaded by file name


def test_named_font_drops_file_options(tmp_path: Path) -> None:
    f = tmp_path / "config.toml"
    f.write_text('mainfont = "Helvetica Neue"\nfile_links = false\n')
    cfg = load(f)
    assert cfg.mainfont == "Helvetica Neue"
    assert cfg.mainfontoptions == []
    assert cfg.file_links is False


def test_unknown_key(tmp_path: Path) -> None:
    f = tmp_path / "config.toml"
    f.write_text("mainfnt = 'x'\n")
    with pytest.raises(ValueError, match="mainfnt"):
        load(f)


def test_env_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    f = tmp_path / "c.toml"
    f.write_text('fontsize = "12pt"\n')
    monkeypatch.setenv("TYPEUP_CONFIG", str(f))
    assert load().fontsize == "12pt"


def test_legend_table(tmp_path: Path) -> None:
    f = tmp_path / "config.toml"
    f.write_text('[legend]\nadded = "by the tutor"\n')
    assert load(f).legend == {"added": "by the tutor"}
    f.write_text('[legend]\nadedd = "x"\n')
    with pytest.raises(ValueError, match="adedd"):
        load(f)


@pytest.mark.parametrize(
    ("text", "key"),
    [
        ('file_links = "false"', "file_links"),
        ("mainfontoptions = 12", "mainfontoptions"),
        ('mainfontoptions = "Scale=0.9"', "mainfontoptions"),
        ("mainfontoptions = [1]", "mainfontoptions"),
        ("fontsize = 11", "fontsize"),
        ('margin = ""', "margin"),
        ('linestretch = "1.5"', "linestretch"),
        ("linestretch = true", "linestretch"),
        ("linestretch = 0", "linestretch"),
        ("linestretch = nan", "linestretch"),
        ("linestretch = inf", "linestretch"),
        ("linestretch = -inf", "linestretch"),
        ("legend = 12", "legend"),
        ("[legend]\nadded = 3", "legend.added"),
    ],
)
def test_wrong_value_types(tmp_path: Path, text: str, key: str) -> None:
    f = tmp_path / "config.toml"
    f.write_text(text + "\n")
    with pytest.raises(ValueError, match=rf"config\.toml: {key} must be"):
        load(f)


def test_int_linestretch_is_fine(tmp_path: Path) -> None:
    f = tmp_path / "config.toml"
    f.write_text("linestretch = 2\n")
    assert load(f).linestretch == 2


def test_invalid_toml_names_the_file(tmp_path: Path) -> None:
    f = tmp_path / "config.toml"
    f.write_text("fontsize = \n")
    with pytest.raises(ValueError, match="config.toml: not valid TOML"):
        load(f)


def test_layout_config(tmp_path: Path) -> None:
    path = tmp_path / "config.toml"
    assert load(path).layout == "classic"
    path.write_text('layout = "d"\n')
    assert load(path).layout == "d"
    path.write_text('layout = "unknown"\n')
    with pytest.raises(ValueError, match="layout must be"):
        load(path)
