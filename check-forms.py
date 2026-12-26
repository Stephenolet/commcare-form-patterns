"""Static checks for XForms before they are uploaded to CommCare or another ODK-based server.

Usage: python check-forms.py forms/*.xml

For each form it checks that:
  - the XML is well formed and has one main instance;
  - every bind points at a node (or attribute) that exists in the main instance;
  - every question in the body points at an existing node and has a bind;
  - every /data/... path used in relevant, calculate, constraint and output expressions exists;
  - answer values compared in expressions (= 'x', != 'x', selected(path, 'x')) are real choices
    of that question;
  - choice values are unique within a question.
This does not replace the validator on the server, but it catches the slips that waste a round trip.
"""

import re
import sys
import xml.etree.ElementTree as ET

NS = {"x": "http://www.w3.org/2002/xforms", "h": "http://www.w3.org/1999/xhtml"}
# Paths in the main instance only; paths inside instance('...') lookups are preceded by a word character.
PATH = re.compile(r"(?<![\w)\]/])/data(?:/[A-Za-z_][\w.-]*)+(?:/@[\w]+)?")
CMP = re.compile(r"(?<![\w)\]/])(/data(?:/[\w.-]+)+)\s*!?=\s*'([^']*)'")
SEL = re.compile(r"selected\(\s*(/data(?:/[\w.-]+)+)\s*,\s*'([^']*)'\s*\)")


def local(tag: str) -> str:
    return tag.split("}")[-1]


def instance_paths(root):
    paths = set()

    def walk(node, prefix):
        p = f"{prefix}/{local(node.tag)}"
        paths.add(p)
        for attr in node.attrib:
            paths.add(f"{p}/@{local(attr)}")
        for child in node:
            walk(child, p)

    walk(root, "")
    return paths


def check(path):
    problems = []
    tree = ET.parse(path)
    model = tree.find(".//x:model", NS)
    main = [i for i in model.findall("x:instance", NS) if "src" not in i.attrib]
    if len(main) != 1:
        return [f"expected one main instance, found {len(main)}"]
    data = list(main[0])[0]
    paths = instance_paths(data)
    binds = {b.get("nodeset"): b for b in model.findall("x:bind", NS)}

    for nodeset, b in binds.items():
        if nodeset not in paths:
            problems.append(f"bind for missing node {nodeset}")

    choices = {}
    body = tree.find(".//h:body", NS)
    for el in body.iter():
        ref = el.get("ref")
        if ref is None:
            continue
        if ref not in paths:
            problems.append(f"question points at missing node {ref}")
        if local(el.tag) in {"input", "select", "select1", "trigger"} and ref not in binds:
            problems.append(f"question {ref} has no bind")
        if local(el.tag) in {"select", "select1"}:
            values = [v.text for v in el.findall("x:item/x:value", NS)]
            if len(values) != len(set(values)):
                problems.append(f"duplicate choice values in {ref}")
            choices[ref] = set(values)

    expressions = []
    for b in binds.values():
        for attr in ("relevant", "calculate", "constraint"):
            if b.get(attr):
                expressions.append((b.get("nodeset"), attr, b.get(attr)))
    for out in body.iter("{http://www.w3.org/2002/xforms}output"):
        expressions.append(("output", "value", out.get("value", "")))

    for where, attr, expr in expressions:
        for p in PATH.findall(expr):
            if p not in paths:
                problems.append(f"{where} {attr} uses missing path {p}")
        for p, v in CMP.findall(expr) + SEL.findall(expr):
            if p in choices and v not in choices[p]:
                problems.append(f"{where} {attr} compares {p} with '{v}', which is not one of its choices")
    return problems


def main():
    files = sys.argv[1:]
    if not files:
        sys.exit("Usage: python check-forms.py forms/*.xml")
    failed = 0
    for f in files:
        try:
            problems = check(f)
        except ET.ParseError as exc:
            problems = [f"not well-formed XML: {exc}"]
        print(f"{'OK ' if not problems else 'FAIL'} {f}")
        for p in problems:
            print(f"     {p}")
        failed += bool(problems)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
