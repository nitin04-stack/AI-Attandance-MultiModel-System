import ResponsiveSelect from "./ResponsiveSelect";

import { useEffect, useState, useRef } from "react";

import {
    FileText,
    FileSpreadsheet,
    Download,
    CalendarDays,
    School,
    BookOpen,
    AlertCircle,
    CheckCircle,
    LoaderCircle
} from "lucide-react";

import {
    getClassrooms,
    getClassroomDetails,
    getMyVerifiedAttendance,
    downloadAttendanceReport
} from "../services/api";

import "./AttendanceReports.css";


export default function AttendanceReports({
    role = "teacher"
}) {

    const [classrooms, setClassrooms] =
        useState([]);

    const [subjects, setSubjects] =
        useState([]);

    const [students, setStudents] =
        useState([]);

    const [classroomId, setClassroomId] =
        useState("");

    const [subjectId, setSubjectId] =
        useState("");

    const [studentId, setStudentId] =
        useState("");

    const [startDate, setStartDate] =
        useState("");

    const [endDate, setEndDate] =
        useState("");

    const [reportType, setReportType] =
        useState("summary");

    const [loading, setLoading] =
        useState(true);

    const [detailsLoading, setDetailsLoading] =
        useState(false);

    const [downloading, setDownloading] =
        useState("");

    const [error, setError] =
        useState("");

    const [message, setMessage] =
        useState("");

    const downloadLock = useRef(false);


    // ======================================
    // LOAD AVAILABLE FILTERS
    // ======================================

    useEffect(() => {

        const controller =
            new AbortController();

        let disposed = false;

        async function loadData() {

            setLoading(true);

            setError("");

            try {

                if (role === "teacher") {

                    const result =
                        await getClassrooms(
                            controller.signal
                        );

                    if (!disposed) {

                        setClassrooms(
                            result.classrooms || []
                        );
                    }

                } else {

                    const result =
                        await getMyVerifiedAttendance(
                            controller.signal
                        );

                    if (!disposed) {

                        const allSubjects =
                            result.subjects || [];

                        const uniqueSubjects =
                            new Map();

                        for (const subject of allSubjects) {

                            uniqueSubjects.set(

                                subject.subject_id,

                                subject
                            );
                        }

                        setSubjects([

                            ...uniqueSubjects.values()
                        ]);
                    }
                }

            } catch (err) {

                if (
                    !disposed &&
                    err.name !== "AbortError"
                ) {

                    setError(err.message);
                }

            } finally {

                if (!disposed) {

                    setLoading(false);
                }
            }
        }

        loadData();

        return () => {

            disposed = true;

            controller.abort();
        };

    }, [role]);


    // ======================================
    // LOAD CLASSROOM DETAILS
    // ======================================

    useEffect(() => {

        if (role !== "teacher") return;

        setSubjectId("");

        setStudentId("");

        setSubjects([]);

        setStudents([]);

        if (!classroomId) {

            setDetailsLoading(false);

            return;
        }

        const controller =
            new AbortController();

        let disposed = false;

        setDetailsLoading(true);

        getClassroomDetails(

            classroomId,

            controller.signal

        ).then(data => {

            if (!disposed) {

                setSubjects(
                    data.subjects || []
                );

                setStudents(
                    data.students || []
                );
            }

        }).catch(err => {

            if (
                !disposed &&
                err.name !== "AbortError"
            ) {

                setError(err.message);
            }

        }).finally(() => {

            if (!disposed) {

                setDetailsLoading(false);
            }
        });

        return () => {

            disposed = true;

            controller.abort();
        };

    }, [classroomId, role]);


    // ======================================
    // DOWNLOAD REPORT
    // ======================================

    async function handleDownload(format) {

        if (downloadLock.current) return;

        setError("");

        setMessage("");

        if (

            startDate &&

            endDate &&

            startDate > endDate

        ) {

            setError(

                "Start date cannot be after end date."
            );

            return;
        }


        downloadLock.current = true;

        setDownloading(format);


        try {

            await downloadAttendanceReport({

                file_format:
                    format,

                report_type:
                    reportType,

                classroom_id:
                    classroomId,

                subject_id:
                    subjectId,

                student_id:

                    role === "teacher"

                        ? studentId

                        : "",

                start_date:
                    startDate,

                end_date:
                    endDate
            });


            setMessage(

                `${format.toUpperCase()} report download started.`
            );

        } catch (err) {

            setError(err.message);

        } finally {

            downloadLock.current = false;

            setDownloading("");
        }
    }


    const disabled =

        loading ||

        detailsLoading ||

        Boolean(downloading);


    // ======================================
    // REPORT UI
    // ======================================

    return (

        <section className="rp-container">

            <div className="rp-heading">

                <h2>

                    <FileText size={27} />

                    Attendance Reports

                </h2>

                <p>

                    Generate and download
                    verified academic attendance reports.

                </p>

            </div>


            {error && (

                <div className="rp-error">

                    <AlertCircle size={20} />

                    {error}

                </div>
            )}


            {message && (

                <div className="rp-success">

                    <CheckCircle size={20} />

                    {message}

                </div>
            )}


            <div className="rp-card">

                <h3>Report Configuration</h3>


                <div className="rp-filter-grid">


                    {/* CLASSROOM FILTER */}

                    {role === "teacher" && (

                        <div className="rp-field">

                            <label htmlFor="rp-classroom">

                                <School size={17} />

                                Classroom

                            </label>

                            <ResponsiveSelect

                                id="rp-classroom"

                                value={classroomId}

                                disabled={disabled}

                                onChange={event => {

                                    setSubjectId("");

                                    setStudentId("");

                                    setSubjects([]);

                                    setStudents([]);

                                    setClassroomId(
                                        event.target.value
                                    );
                                }}

                            >

                                <option value="">

                                    All Classrooms

                                </option>

                                {classrooms.map(classroom => (

                                    <option

                                        key={classroom.classroom_id}

                                        value={classroom.classroom_id}

                                    >

                                        {classroom.classroom_name}

                                    </option>

                                ))}

                            </ResponsiveSelect>

                        </div>
                    )}


                    {/* SUBJECT FILTER */}

                    <div className="rp-field">

                        <label htmlFor="rp-subject">

                            <BookOpen size={17} />

                            Subject

                        </label>

                        <ResponsiveSelect

                            id="rp-subject"

                            value={subjectId}

                            disabled={

                                disabled ||

                                (
                                    role === "teacher" &&
                                    !classroomId
                                )
                            }

                            onChange={event =>

                                setSubjectId(
                                    event.target.value
                                )
                            }

                        >

                            <option value="">

                                All Subjects

                            </option>

                            {subjects.map(subject => (

                                <option

                                    key={subject.subject_id}

                                    value={subject.subject_id}

                                >

                                    {subject.subject_code}

                                    {" — "}

                                    {subject.subject_name}

                                </option>
                            ))}

                        </ResponsiveSelect>

                    </div>


                    {/* STUDENT FILTER */}

                    {role === "teacher" && (

                        <div className="rp-field">

                            <label htmlFor="rp-student">

                                Student

                            </label>

                            <ResponsiveSelect

                                id="rp-student"

                                value={studentId}

                                disabled={
                                    disabled || !classroomId
                                }

                                onChange={event =>

                                    setStudentId(
                                        event.target.value
                                    )
                                }

                            >

                                <option value="">

                                    All Students

                                </option>

                                {students.map(student => (

                                    <option

                                        key={student.student_id}

                                        value={student.student_id}

                                    >

                                        {student.roll_no}

                                        {" — "}

                                        {student.name}

                                    </option>

                                ))}

                            </ResponsiveSelect>

                        </div>

                    )}


                    {/* REPORT TYPE */}

                    <div className="rp-field">

                        <label htmlFor="rp-type">

                            Report Type

                        </label>

                        <ResponsiveSelect

                            id="rp-type"

                            value={reportType}

                            disabled={disabled}

                            onChange={event =>

                                setReportType(
                                    event.target.value
                                )
                            }

                        >

                            <option value="summary">

                                Attendance Summary

                            </option>

                            <option value="history">

                                Detailed Session History

                            </option>

                        </ResponsiveSelect>

                    </div>


                    {/* START DATE */}

                    <div className="rp-field">

                        <label htmlFor="rp-start">

                            <CalendarDays size={17} />

                            Start Date

                        </label>

                        <input

                            id="rp-start"

                            type="date"

                            value={startDate}

                            disabled={disabled}

                            onChange={event =>

                                setStartDate(
                                    event.target.value
                                )
                            }

                        />

                    </div>


                    {/* END DATE */}

                    <div className="rp-field">

                        <label htmlFor="rp-end">

                            <CalendarDays size={17} />

                            End Date

                        </label>

                        <input

                            id="rp-end"

                            type="date"

                            value={endDate}

                            disabled={disabled}

                            min={startDate || undefined}

                            onChange={event =>

                                setEndDate(
                                    event.target.value
                                )
                            }

                        />

                    </div>

                </div>


                <button

                    type="button"

                    className="rp-reset"

                    disabled={disabled}

                    onClick={() => {

                        setClassroomId("");

                        setSubjectId("");

                        setStudentId("");

                        setStartDate("");

                        setEndDate("");

                        setReportType("summary");

                        setError("");

                        setMessage("");
                    }}

                >

                    Reset Filters

                </button>

            </div>


            {/* DOWNLOAD OPTIONS */}

            <div className="rp-download-grid">


                <div className="rp-card rp-export">

                    <FileText

                        size={43}

                        color="#dc2626"

                    />

                    <h3>PDF Report</h3>

                    <p>

                        Professional printable A4 report
                        with attendance summaries,
                        tables and page numbers.

                    </p>


                    <button

                        type="button"

                        className="rp-pdf"

                        disabled={disabled}

                        onClick={() =>
                            handleDownload("pdf")
                        }

                    >

                        {downloading === "pdf"

                            ? <LoaderCircle
                                className="auth-spinner"
                                size={19}
                              />

                            : <Download size={19} />
                        }

                        {downloading === "pdf"

                            ? "Generating PDF..."

                            : "Download PDF"
                        }

                    </button>

                </div>


                <div className="rp-card rp-export">

                    <FileSpreadsheet

                        size={43}

                        color="#16a34a"

                    />

                    <h3>CSV Report</h3>

                    <p>

                        Spreadsheet-compatible attendance
                        data for Microsoft Excel,
                        Google Sheets and data analysis.

                    </p>


                    <button

                        type="button"

                        className="rp-csv"

                        disabled={disabled}

                        onClick={() =>
                            handleDownload("csv")
                        }

                    >

                        {downloading === "csv"

                            ? <LoaderCircle
                                className="auth-spinner"
                                size={19}
                              />

                            : <Download size={19} />
                        }

                        {downloading === "csv"

                            ? "Generating CSV..."

                            : "Download CSV"
                        }

                    </button>

                </div>

            </div>


            <div className="rp-note">

                <CheckCircle size={19} />

                Reports contain only finalized,
                teacher-verified attendance.

                Date filters are based on
                Indian Standard Time.

            </div>

        </section>
    );
}