import io
import unittest
from contextlib import redirect_stdout

from repopulse import __version__
from repopulse.cli import main


class TestVersionFlag(unittest.TestCase):
    def test_version_flag(self):
        for flag in ("--version", "-V"):
            with self.subTest(flag=flag):
                out = io.StringIO()
                with redirect_stdout(out), self.assertRaises(SystemExit) as ctx:
                    main([flag])
                self.assertEqual(ctx.exception.code, 0)
                self.assertEqual(out.getvalue().strip(), f"repopulse {__version__}")


if __name__ == "__main__":
    unittest.main()
