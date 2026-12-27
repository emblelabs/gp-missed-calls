"""Verify the public blank workbook, recalculate synthetic cases, inspect A4 printing.
Requires Python 3.12, openpyxl, pypdf and a local LibreOffice with soffice on PATH.
The original workbook is never written. Temporary copies are deleted after checks.
"""
from itertools import product
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import os
import xml.etree.ElementTree as ET

from openpyxl import load_workbook
from pypdf import PdfReader


FILE = Path(__file__).resolve().with_name("gp-peak-planner.xlsx")
GUIDE = "https://emblelabs.com/guides/clinic-missed-call-callbacks?utm_source=github&utm_medium=referral#call-window"


def inspect():
    with ZipFile(FILE) as archive:
        files = archive.namelist()
        assert not any(any(key in name.lower() for key in ("macro","vba","externallinks","connections"))
                       for name in files)
        assert len([name for name in files if name.startswith("xl/media/")])==1
        remote = [e.get("Target") for name in files if name.endswith(".rels")
                  for e in ET.fromstring(archive.read(name)) if e.get("TargetMode")=="External"]
        assert remote==[GUIDE.split("#")[0]]
    wb = load_workbook(FILE)
    assert wb.sheetnames == ["Peak planner"]
    sh = wb.active
    assert sh.protection.sheet and sh.freeze_panes=="C7"
    assert not any(r.hidden for r in sh.row_dimensions.values())
    assert not any(c.hidden for c in sh.column_dimensions.values())
    assert sh["A37"].hyperlink.target+"#"+sh["A37"].hyperlink.location==GUIDE
    unlocked = {c.coordinate for row in sh for c in row if not c.protection.locked}
    assert unlocked=={f"{col}{r}" for col in "CDE" for r in range(7,32)}
    assert all(sh[c].value is None for c in unlocked)
    assert len([c for row in sh for c in row if c.data_type=="f"])==60
    assert len(sh.conditional_formatting)==5
    checks=sh.data_validations.dataValidation
    assert len(checks)==3
    for col, check in zip("CDE",checks):
        assert check.type=="custom" and not check.allowBlank and check.showErrorMessage
        assert str(check.sqref)==f"{col}7:{col}31"
        assert "ISFORMULA" in check.formula1
    for i,(day,h) in enumerate(product(["Mon","Tue","Wed","Thu","Fri"], range(8,18,2)),7):
        assert sh[f"A{i}"].value==day
        assert sh[f"B{i}"].value==f"{h:02d}:00–{h+1:02d}:59"
    wb.close()


def status(row):
    if any(isinstance(x,str) and x.startswith("=") for x in row):
        return "Values only"
    if any(type(x) not in (int,float) for x in row if x is not None):
        return "Numbers only"
    if any(x<0 for x in row if x is not None):
        return "Negative"
    if None not in row[:2] and row[0]<row[1]:
        return "Missed > in"
    return "Missing" if None in row else "OK"


def verify(path,values):
    wb = load_workbook(path,data_only=True)
    s = wb.active
    assert not [c.coordinate for row in s for c in row if c.data_type=="e" and c.column not in (3,4,5)]
    expected=[status(row) for row in values]
    for i,valid in enumerate(expected,7):
        # Some LibreOffice releases map pasted Boolean literals to TRUE()/FALSE().
        allowed = {valid, "Values only"} if any(type(x) is bool for x in values[i-7]) else {valid}
        assert s[f"G{i}"].value in allowed, (path.name,i,s[f"G{i}"].value,valid)
    assert s["G32"].value == expected.count("OK")
    assert s["A34"].value
    if any(v!="OK" for v in expected):
        assert all(s[f"F{i}"].value is None for i in range(7,32))
        assert all(s[f"{c}{i}"].value is None for i in [32,33] for c in "CDE")
        assert s["G33"].value is None
        prefix="Correct" if set(expected)-{"Missing","OK"} else "Complete"
        assert s["A5"].value.startswith(prefix)
    else:
        peaks=[]
        for j,c in enumerate("CDE"):
            counts=[row[j] for row in values]
            high=max(counts)
            slots={i for i,x in enumerate(counts) if x>0 and x==high}
            assert s[c+"32"].value==high
            assert s[c+"33"].value==len(slots)
            peaks.append(slots)
        for i in range(25):
            names = [name for name,slots in zip(["inbound","missed","online"],peaks) if i in slots]
            label = "All three" if len(names)==3 else " + ".join(names).capitalize() or None
            assert s[f"F{i+7}"].value==label, (path.name,i,label)
        triple=len(set.intersection(*peaks))
        assert s["G33"].value==triple
        if triple: msg=f"All three peak together in {triple} slot"+("s." if triple>1 else ".")
        elif any(peaks[i] & peaks[j] for i,j in [(0,1),(1,2),(2,0)]): msg="Two peaks coincide."
        elif not any(peaks): msg="All counts are zero."
        elif sum(map(bool,peaks))==1: msg="Only one column"
        else: msg="The positive peaks"
        assert s["A5"].value.startswith(msg), (path.name,s["A5"].value,msg)
    wb.close()


def convert(extension, files, out):
    run(["soffice","--headless","--convert-to",extension,"--outdir",out,*files],
        check=True,capture_output=True,timeout=120,env={**os.environ,"TMPDIR":str(out.parent)})


def main():
    inspect()
    blank = [(None,None,None)]*25
    verify(FILE,blank)
    base = [(3,1,1)]*25
    cases = [blank, [(0,0,0)]*25, base, [(0,0,6)]*25, [(5,0,0)]*25,
             [(3,1,2),(5,4,6)]+base[2:],
             [(10,1,1),(8,7,1),(3,1,7)]+base[3:],
             [(11,5,0),(12,1,10),(11,5,2)]+base[3:],
             [(13,1,0),(9,7,12)]+base[2:],
             [(10,5,0),(7,1,12)]+base[2:],
             [(10,0,10)]+[(1,0,1)]*24,
             [(25.75,8.125,10.5),(23.25,8.125,10.5),(25.75,1,2)]+base[3:],
             base[:-1]+[(12.5,12.5,40.5)]]
    for bad in [(0,1,0),(1,-1,0),(None,0,0),(2,1,None),(2,None,0),
                ("3",2,1),(2,0,True),(5,1,"missing"),(-1,0,0),(6,4,-1),
                ("=2+1",0,1),(2,"=1",1),(2,1,"=3"),(2,0,"=1/0"),(5,1,'=""')]:
        cases.append(base[:-1]+[bad])
    with TemporaryDirectory() as tmp:
        folder=Path(tmp)
        out=folder/"calc"
        out.mkdir()
        files=[]
        for i,items in enumerate(cases):
            wb=load_workbook(FILE)
            for r,row in enumerate(items,7):
                for c,value in enumerate(row,3):
                    wb.active.cell(r,c).value=value
            source=folder/f"case{i}.xlsx"
            wb.save(source)
            wb.close()
            files.append(source)
        convert("xlsx",files,out)
        for path,items in zip(files,cases):
            verify(out/path.name,items)
        prints = [FILE,files[2],files[11],files[-1]]
        convert("pdf",prints,out)
        for path in prints:
            pdf=PdfReader(out/(path.stem+".pdf"))
            assert len(pdf.pages)==1
            page=pdf.pages[0]
            assert abs(float(page.mediabox.width)-595)<2 and abs(float(page.mediabox.height)-842)<2
            text=" ".join(page.extract_text().split())
            for label in ["Fri","16:00","17:59","Slots at peak","Highest count","All three peaks",
                          "Emble Labs","staff to schedule","patient details"]:
                assert label in text,(path.name,label,text[-390:])
    print(f"Verified 75 blank inputs, 60 formulas, 25 weekday slots, {len(cases)} recalculated cases and four A4 print checks.")


if __name__=="__main__":
    main()
