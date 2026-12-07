import json
from pathlib import Path

from docx import Document


def revise_final(path):
    document = Document(path)
    revisions = json.loads(
        Path(__file__).with_name("final_revisions.json").read_text(encoding="utf-8")
    )
    paragraphs = {
        paragraph.text.replace("—", "–"): paragraph
        for paragraph in document.paragraphs
    }
    for original, revised in revisions.items():
        run, = paragraphs[original].runs
        run.text = revised

    department = paragraphs["Кафедра стратегического и инновационного развития"]
    faculty = paragraphs["Факультет «Высшая школа управления»"]
    faculty._p.addprevious(department._p)
    document.save(path)
