"""Every template's variable list must parse as the browser reads it: the attribute is single
quoted, so an apostrophe in a label ends it early and the template renders with no variables."""
import json
import pathlib
import re
import unittest

TEMPLATES = pathlib.Path(__file__).resolve().parent.parent / 'motion' / 'templates'


class VariablesTest(unittest.TestCase):
  def test_every_variable_list_parses(self):
    for path in sorted(TEMPLATES.glob('*/*/*.html')):
      if path.parts[-3] == 'retired':
        continue
      text = path.read_text()
      start = text.find("data-composition-variables='")
      if start < 0:
        continue
      start += len("data-composition-variables='")
      body = text[start:text.index("'", start)]
      with self.subTest(template=str(path.relative_to(TEMPLATES))):
        json.loads(body)


if __name__ == '__main__':
  unittest.main()
