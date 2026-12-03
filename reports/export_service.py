
import csv

from io import BytesIO, StringIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.enums import TA_CENTER

from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    LongTable
)


# ==========================================
# CSV SECURITY
# ==========================================

def safe_csv_value(value):

    if value is None:

        return ""

    if isinstance(value, str):

        cleaned = value.lstrip()

        if cleaned.startswith(
            ("=", "+", "-", "@")
        ) or value.startswith(
            ("\t", "\r", "\n")
        ):

            return "'" + value

    return value


# ==========================================
# GENERATE CSV
# ==========================================

def generate_csv(report, report_type="summary"):

    output = StringIO()

    writer = csv.writer(output)

    if report_type == "history":

        headers = [

            "Date",

            "Roll Number",

            "Student Name",

            "Classroom",

            "Semester",

            "Subject Code",

            "Subject",

            "Attendance Status"
        ]

        writer.writerow(headers)

        for item in report["history"]:

            writer.writerow([

                safe_csv_value(value)

                for value in [

                    item["date"],

                    item["roll_no"],

                    item["student_name"],

                    item["classroom_name"],

                    item["semester"],

                    item["subject_code"],

                    item["subject_name"],

                    item["status"]
                ]
            ])

    else:

        headers = [

            "Roll Number",

            "Student Name",

            "Classroom",

            "Subject Code",

            "Subject",

            "Total Classes",

            "Present",

            "Absent",

            "Attendance Percentage"
        ]

        writer.writerow(headers)

        for item in report["summary_rows"]:

            writer.writerow([

                safe_csv_value(value)

                for value in [

                    item["roll_no"],

                    item["student_name"],

                    item["classroom"],

                    item["subject_code"],

                    item["subject"],

                    item["total_classes"],

                    item["present_classes"],

                    item["absent_classes"],

                    item["percentage"]
                ]
            ])

    return output.getvalue().encode(
        "utf-8-sig"
    )


# ==========================================
# PDF FOOTER
# ==========================================

def draw_footer(canvas, document):

    canvas.saveState()

    width, height = A4

    canvas.setStrokeColor(
        colors.HexColor("#cbd5e1")
    )

    canvas.line(
        35,
        43,
        width - 35,
        43
    )

    canvas.setFont(
        "Helvetica",
        8
    )

    canvas.setFillColor(
        colors.HexColor("#64748b")
    )

    canvas.drawString(

        35,

        29,

        "Multimodel Attandance System"
    )

    canvas.drawRightString(

        width - 35,

        29,

        f"Page {document.page}"
    )

    canvas.restoreState()


# ==========================================
# GENERATE PROFESSIONAL PDF
# ==========================================

def generate_pdf(report, report_type="summary"):

    buffer = BytesIO()

    document = SimpleDocTemplate(

        buffer,

        pagesize=A4,

        rightMargin=35,

        leftMargin=35,

        topMargin=35,

        bottomMargin=60,

        title="Academic Attendance Report"
    )


    styles = getSampleStyleSheet()

    styles["Title"].textColor = (
        colors.HexColor("#1e40af")
    )

    styles["Title"].fontSize = 20

    styles["Title"].leading = 24

    styles["Title"].alignment = TA_CENTER

    styles["Normal"].fontSize = 10

    styles["Normal"].leading = 15


    cell_style = styles["Normal"].clone(
        "TableCell"
    )

    cell_style.fontSize = 8

    cell_style.leading = 11


    header_style = cell_style.clone(
        "TableHeader"
    )

    header_style.fontName = "Helvetica-Bold"

    header_style.textColor = colors.white


    def cell(value, header=False):

        return Paragraph(

            escape(str(
                value if value is not None else "N/A"
            )),

            header_style

            if header

            else cell_style
        )


    story = []


    # ======================================
    # REPORT HEADER
    # ======================================

    story.append(

        Paragraph(

            "Multimodel Attandance System",

            styles["Title"]
        )
    )

    story.append(

        Paragraph(

            "Teacher-Verified Academic Attendance Report",

            styles["Heading2"]
        )
    )

    story.append(Spacer(1, 10))


    filters = report["filters"]

    start_date = (
        filters["start_date"] or "Beginning"
    )

    end_date = (
        filters["end_date"] or "Latest"
    )


    metadata = [

        [
            "Generated by",
            report["generated_by"]
        ],

        [
            "Generated at (IST)",
            report["generated_at"]
        ],

        [
            "Report period",
            f"{start_date} to {end_date}"
        ],

        [
            "Report type",
            report_type.title()
        ]
    ]


    metadata_table = Table(

        [
            [cell(value) for value in row]

            for row in metadata
        ],

        colWidths=[120, 390]
    )

    metadata_table.setStyle(

        TableStyle([

            (
                "BACKGROUND",
                (0, 0),
                (0, -1),
                colors.HexColor("#f1f5f9")
            ),

            (
                "GRID",
                (0, 0),
                (-1, -1),
                0.4,
                colors.HexColor("#cbd5e1")
            ),

            (
                "VALIGN",
                (0, 0),
                (-1, -1),
                "TOP"
            ),

            (
                "BOTTOMPADDING",
                (0, 0),
                (-1, -1),
                8
            )
        ])
    )

    story.append(metadata_table)

    story.append(Spacer(1, 20))


    # ======================================
    # OVERALL SUMMARY
    # ======================================

    summary = report["summary"]

    percentage = (

        f'{summary["percentage"]}%'

        if summary["percentage"] is not None

        else "N/A"
    )

    story.append(

        Paragraph(
            "Attendance Summary",
            styles["Heading2"]
        )
    )


    summary_data = [

        [
            "Students",
            "Sessions",
            "Present Records",
            "Absent Records",
            "Attendance"
        ],

        [
            summary["total_students"],

            summary["total_sessions"],

            summary["present_records"],

            summary["absent_records"],

            percentage
        ]
    ]


    summary_table = Table(

        [
            [
                cell(value, header=index == 0)

                for value in row
            ]

            for index, row in enumerate(
                summary_data
            )
        ],

        colWidths=[102] * 5
    )

    summary_table.setStyle(

        TableStyle([

            (
                "BACKGROUND",
                (0, 0),
                (-1, 0),
                colors.HexColor("#1e40af")
            ),

            (
                "BACKGROUND",
                (0, 1),
                (-1, 1),
                colors.HexColor("#eff6ff")
            ),

            (
                "GRID",
                (0, 0),
                (-1, -1),
                0.5,
                colors.HexColor("#cbd5e1")
            ),

            (
                "BOTTOMPADDING",
                (0, 0),
                (-1, -1),
                10
            )
        ])
    )


    story.append(summary_table)

    story.append(Spacer(1, 20))


    # ======================================
    # REPORT RECORDS
    # ======================================

    if report_type == "history":

        story.append(

            Paragraph(

                "Detailed Attendance History",

                styles["Heading2"]
            )
        )

        headers = [

            "Date",

            "Roll No.",

            "Student",

            "Classroom",

            "Subject",

            "Status"
        ]

        data = [

            [
                item["date"],

                item["roll_no"],

                item["student_name"],

                item["classroom_name"],

                item["subject_name"],

                item["status"]
            ]

            for item in report["history"]
        ]

        widths = [
            70, 75, 100, 90, 115, 60
        ]

    else:

        story.append(

            Paragraph(

                "Student-wise Attendance Summary",

                styles["Heading2"]
            )
        )

        headers = [

            "Roll No.",

            "Student",

            "Classroom",

            "Subject",

            "Total",

            "Present",

            "Absent",

            "%"
        ]

        data = [

            [
                item["roll_no"],

                item["student_name"],

                item["classroom"],

                item["subject"],

                item["total_classes"],

                item["present_classes"],

                item["absent_classes"],

                item["percentage"]
            ]

            for item in report["summary_rows"]
        ]

        widths = [
            65, 95, 85, 100,
            35, 45, 40, 45
        ]


    if data:

        table_data = [

            [cell(value, True) for value in headers]

        ] + [

            [cell(value) for value in row]

            for row in data
        ]


        attendance_table = LongTable(

            table_data,

            colWidths=widths,

            repeatRows=1
        )


        attendance_table.setStyle(

            TableStyle([

                (
                    "BACKGROUND",
                    (0, 0),
                    (-1, 0),
                    colors.HexColor("#1e40af")
                ),

                (
                    "ROWBACKGROUNDS",
                    (0, 1),
                    (-1, -1),
                    [
                        colors.white,
                        colors.HexColor("#f8fafc")
                    ]
                ),

                (
                    "GRID",
                    (0, 0),
                    (-1, -1),
                    0.4,
                    colors.HexColor("#cbd5e1")
                ),

                (
                    "VALIGN",
                    (0, 0),
                    (-1, -1),
                    "TOP"
                ),

                (
                    "TOPPADDING",
                    (0, 0),
                    (-1, -1),
                    8
                ),

                (
                    "BOTTOMPADDING",
                    (0, 0),
                    (-1, -1),
                    8
                )
            ])
        )

        story.append(attendance_table)

    else:

        story.append(

            Paragraph(

                "No finalized records found "
                "for the selected filters.",

                styles["Normal"]
            )
        )


    story.append(Spacer(1, 25))


    # ======================================
    # REPORT NOTE
    # ======================================

    story.append(

        Paragraph(

            "Note: Attendance percentages are "
            "calculated from teacher-verified "
            "finalized sessions only. Pending "
            "and failed sessions are excluded.",

            styles["Normal"]
        )
    )


    if report["role"] == "teacher":

        story.append(Spacer(1, 30))

        story.append(

            Paragraph(

                "Teacher Signature: __________________",

                styles["Normal"]
            )
        )


    document.build(

        story,

        onFirstPage=draw_footer,

        onLaterPages=draw_footer
    )


    pdf_bytes = buffer.getvalue()

    buffer.close()

    return pdf_bytes