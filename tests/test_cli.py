import pytest

from testcase_generator import __version__
from testcase_generator.cli import main


def test_main_default_greeting(capsys):
    assert main([]) == 0
    assert capsys.readouterr().out == "Hello, world!\n"


def test_main_with_name(capsys):
    assert main(["Alice"]) == 0
    assert capsys.readouterr().out == "Hello, Alice!\n"


def test_version_option(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["--version"])
    assert exc.value.code == 0
    assert __version__ in capsys.readouterr().out
