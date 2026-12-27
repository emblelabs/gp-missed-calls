"""Build the Emble Labs GP peak planner with XlsxWriter 3.2.9 and rsvg-convert.

Python 3.12
    python3 -B build_planner.py emblelabs-breaker.svg
The wordmark is the original https://emblelabs.com/assets/emblelabs-breaker.svg
and must already be on disk. No network access or data files are needed.
"""
from datetime import datetime
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import subprocess
import sys

import xlsxwriter


MARK_SHA = "26d2753cf63a331c0df9eca83a6696479cc8e6ece1577545443a8c9771c365ba"
GUIDE = "https://emblelabs.com/guides/clinic-missed-call-callbacks?utm_source=github&utm_medium=referral#call-window"
FILE = "gp-peak-planner.xlsx"
NAVY, BLUE, TEAL, SAND = "#20364B", "#35556B", "#145967", "#A33D1D"
CREAM, MIST, INK, RULE = "#FBFAF6", "#E8EFF0", "#253E51", "#D2DDE0"
EDIT, DEEP, PEAK, FLAG = "#EAF4F8", "#1A506B", "#B2E2D9", "#FCE3D8"
WHITE = "#FFFFFF"
DAY = ["Mon", "Tue", "Wed", "Thu", "Fri"]
SLOTS = [f"{h:02d}:00–{h+1:02d}:59" for h in range(8,18,2)]


def test_row(r):
    """Reject formulas even if their result looks like a constant."""
    formulas = ",".join(f"_xlfn.ISFORMULA({c}{r})" for c in "CDE")
    cells = f"C{r}:E{r}"
    return (
        f'=IFERROR(IF(OR({formulas}),"Values only",'
        f'IF(COUNT({cells})<>COUNTA({cells}),"Numbers only",'
        f'IF(MIN({cells})<0,"Negative",'
        f'IF(AND(COUNT(C{r}:D{r})=2,D{r}>C{r}),"Missed > in",'
        f'IF(COUNT({cells})<3,"Missing","OK"))))),"Check input")'
    )


def classify(r):
    """Zero never qualifies. Name all tied maxima in each row."""
    c,d,e = [f"AND({x}{r}>0,{x}{r}={x}$32)" for x in "CDE"]
    return (
        f'=IF($G$32<>25,"",IF(AND({c},{d},{e}),"All three",'
        f'IF(AND({c},{d}),"Inbound + missed",IF(AND({c},{e}),"Inbound + online",'
        f'IF(AND({d},{e}),"Missed + online",IF({c},"Inbound",'
        f'IF({d},"Missed",IF({e},"Online",""))))))))'
    )


def build(mark, destination):
    source = Path(mark).read_bytes()
    if sha256(source).hexdigest() != MARK_SHA:
        raise ValueError("Use the original Emble Labs Breaker wordmark.")
    png = subprocess.check_output(["rsvg-convert", "-w", "598"], input=source)
    wb = xlsxwriter.Workbook(destination, {"strings_to_urls": False})
    wb.set_properties(dict(title="GP peak planner", author="Emble Labs", company="Emble Labs",
                           subject="Compare inbound calls, missed calls and online submissions by weekday",
                           created=datetime(2026,12,27)))
    sh = wb.add_worksheet("Peak planner")
    sh.hide_gridlines(2)
    sh.set_paper(9)
    sh.set_portrait()
    sh.set_margins(left=.23, right=.23, top=.26, bottom=.25)
    sh.center_horizontally()
    sh.fit_to_pages(1,1)
    sh.print_area("A1:G37")
    sh.set_tab_color(TEAL)
    sh.set_zoom(95)
    sh.freeze_panes(6,2)
    sh.set_selection("C7")
    sh.protect("", {"select_locked_cells": True, "select_unlocked_cells": True})
    for i,width in enumerate((9,16,13,13,13,21,15)):
        sh.set_column(i,i,width)
    def fmt(**kw):
        style = dict(font_name="Calibri",font_size=11,font_color=INK,valign="vcenter",
                     align="center",bg_color=CREAM)
        return wb.add_format(style | kw)
    def wide(row, first, last, height, value, style, cache=None):
        sh.set_row(row-1,height)
        sh.merge_range(row-1,first,row-1,last,"",style)
        if cache is None:
            sh.write(row-1,first,value,style)
        else:
            sh.write_formula(row-1,first,value,style,cache)
    paper = fmt()
    tag = fmt(font_color=TEAL,bold=True,font_size=10,align="right",indent=1)
    title = fmt(bold=True,font_color=NAVY,font_size=21,align="left",indent=1)
    note = fmt(font_size=11,font_color=BLUE,align="left",indent=1,text_wrap=True)
    section = fmt(bg_color=MIST,font_color=TEAL,bold=True,align="left",indent=1)
    header = fmt(font_color=WHITE,bg_color=NAVY,bold=True,text_wrap=True)
    wide(1,0,1,33,"",paper)
    wide(1,2,6,33,"GENERAL PRACTICE     /     WEEKDAY DEMAND",tag)
    sh.insert_image("A1","emblelabs-breaker.png",
        dict(image_data=BytesIO(png),description="Emble Labs",x_scale=.248,y_scale=.248,
             x_offset=10,y_offset=12,object_position=3))
    wide(2,0,6,33,"When do calls and online requests peak?",title)
    wide(3,0,6,32,"Use the same weeks and local hours for all three columns. Average each slot across matching weekdays. "
         "For example, divide Monday 8–10 am calls by the number of Mondays included.",note)
    wide(4,0,6,31,"Enter values only in blue cells. Include 0 for a known zero and leave unknowns blank. "
         "Missed calls are part of inbound calls. Use aggregate counts only, without patient details.",note)
    msg = ('=IF(G32<25,IF(COUNTIF(G7:G31,"Missing")+G32<25,'
           '"Correct the marked rows. No peaks shown until every row is valid.",'
           '"Complete all three columns to compare the busiest times."),'
           'IF(MAX(C32:E32)=0,"All counts are zero. No peak to compare.",'
           'IF(COUNTIF(F7:F31,"All three")>0,'
           '"All three peak together in "&COUNTIF(F7:F31,"All three")&IF(COUNTIF(F7:F31,"All three")=1," slot."," slots."),'
           'IF(COUNTIF(F7:F31,"*+*")>0,"Two peaks coincide. No slot has all three peaks.",'
           'IF(COUNTIF(C32:E32,">0")<2,"Only one column has a positive peak.",'
           '"The positive peaks fall in different slots.")))))')
    wide(5,0,6,26,msg,section,"Complete all three columns to compare the busiest times.")
    sh.set_row(5,32)
    for col,val in enumerate(("Day","Local time","Inbound\ncalls","Missed\ncalls","Online\nsubmissions","Peak in this slot","Row check")):
        sh.write(5,col,val,header)
    invalid = wb.add_format(dict(bg_color=FLAG,font_color=SAND,bold=True))
    peak = wb.add_format(dict(bg_color=PEAK,font_color=TEAL,bold=True))
    triple = wb.add_format(dict(bg_color=TEAL,font_color=WHITE,bold=True))
    for day in range(5):
        for slot in range(5):
            r = 7+day*5+slot
            sh.set_row(r-1,18)
            edge = dict(bottom=1,bottom_color=BLUE if slot==4 else RULE)
            basic = dict(bg_color=WHITE if day%2 else CREAM,**edge)
            sh.write(r-1,0,DAY[day],fmt(bold=True,font_color=NAVY,**basic))
            sh.write(r-1,1,SLOTS[slot],fmt(font_size=10,**basic))
            for col in range(2,5):
                sh.write_blank(r-1,col,None,fmt(bg_color=EDIT,font_color=DEEP,
                                               num_format="General",locked=False,
                                               right=1,right_color=RULE,**edge))
            sh.write_formula("F"+str(r),classify(r),fmt(font_size=10,bold=True,font_color=TEAL,**basic),"")
            sh.write_formula("G"+str(r),test_row(r),fmt(font_size=10,font_color=BLUE,**basic),"Missing")
    for col in "CDE":
        expr = f'AND(ISNUMBER({col}7),NOT(_xlfn.ISFORMULA({col}7)),{col}7>=0'
        if col != "E":
            expr += ',OR(ISBLANK(C7),ISBLANK(D7),D7<=C7)'
        address = f"{col}7:{col}31"
        sh.data_validation(address, dict(validate="custom",value=f'=IFERROR({expr}),FALSE)',
            ignore_blank=False,error_type="stop",error_title="Check this count",
            error_message="Enter a number of zero or more. Missed calls cannot exceed inbound calls. Paste values only."))
        sh.conditional_format(address,dict(type="formula",criteria=f'=IFERROR(AND($G$32=25,{col}7>0,{col}7={col}$32),FALSE)',format=peak))
    sh.conditional_format("F7:F31",dict(type="formula",criteria='=$F7="All three"',format=triple))
    sh.conditional_format("G7:G31",dict(type="formula",criteria='=AND($G7<>"OK",$G7<>"Missing")',format=invalid))
    key = fmt(bg_color=MIST,bold=True,align="left",indent=1,font_color=BLUE,font_size=10)
    count = fmt(bg_color=MIST,bold=True,font_color=NAVY)
    wide(32,0,1,21,"Highest count",key)
    wide(33,0,1,21,"Slots at peak",key)
    for col in "CDE":
        sh.write_formula(col+"32",f'=IF($G$32=25,MAX({col}7:{col}31),"")',count,"")
        sh.write_formula(col+"33",f'=IF($G$32<25,"",IF({col}32=0,0,COUNTIF({col}7:{col}31,{col}32)))',count,"")
    sh.write("F32","Valid rows",key)
    sh.write_formula("G32",'=COUNTIF(G7:G31,"OK")',count,0)
    sh.write("F33","All three peaks",key)
    sh.write_formula("G33",'=IF(G32=25,COUNTIF(F7:F31,"All three"),"")',count,"")
    next_step = ('=IF(G32<25,"Enter all 25 rows. Check the last column for missing or invalid counts.",'
              'IF(MAX(C32:E32)=0,"Check that the source covers these hours before changing cover.",'
              'IF(G33>0,"Review call cover and online triage together in each shared peak slot.",'
              'IF(C32=0,"Check online cover. Confirm why no inbound calls were recorded.",'
              'IF(D32=0,"There are no missed calls. Check coverage at the inbound peak.",'
              '"Start with the missed-call peak. Check how many staff could answer then.")))))')
    wide(34,0,6,26,next_step,section,"Enter all 25 rows. Check the last column for missing or invalid counts.")
    wide(35,0,6,31,"Green marks each column’s highest positive count, including all ties. "
         "A missed call and an online request can come from the same person. Count each in its own column.",note)
    wide(36,0,6,29,"Counts measure volume. Shared peaks cannot tell you what caused demand or how many staff to schedule.",note)
    link = fmt(font_color=TEAL,underline=1,bold=True,align="left",indent=1)
    wide(37,0,6,25,"",link)
    sh.write_url("A37",GUIDE,link,"Compare two phone windows in the missed-call calculator at Emble Labs")
    wb.close()


if __name__=="__main__":
    build(sys.argv[1],FILE)
