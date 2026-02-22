import argparse
from typing import List
from .docx_text import extract_paragraphs
from .parser import parse_sop
from .generator import from_steps, to_bpmn_xml


def main():
    p = argparse.ArgumentParser(prog="sop2bpmn")
    p.add_argument("input", help="Path to SOP .docx or .txt file")
    p.add_argument("output", help="Path to output .bpmn file")
    p.add_argument("--title", dest="title", default=None)
    args = p.parse_args()
    if args.input.lower().endswith(".txt"):
        with open(args.input, "r", encoding="utf-8") as f:
            paras = [l.strip() for l in f.readlines() if l.strip()]
    else:
        paras = extract_paragraphs(args.input)
    steps = [s.__dict__ for s in parse_sop(paras)]
    model = from_steps(steps, title=args.title)
    xml = to_bpmn_xml(model)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(xml)


if __name__ == "__main__":
    main()
