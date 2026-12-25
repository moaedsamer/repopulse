import pytest

from repopulse import __version__
from repopulse.cli import main


@pytest.mark.parametrize("flag", ["--version", "-V"])
def test_version_flag(flag, capsys):
    with pytest.raises(SystemExit) as excinfo:
        main([flag])
    assert excinfo.value.code == 0
    assert capsys.readouterr().out.strip() == f"repopulse {__version__}"
