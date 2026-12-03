import ResponsiveSelect from "./ResponsiveSelect";

import { useEffect, useState, useRef } from "react";

import {
    ClipboardCheck,
    Users,
    CheckCircle,
    XCircle,
    Clock,
    RefreshCw,
    AlertCircle,
    LoaderCircle,
    Lock
} from "lucide-react";

import {
    getReviewSessions,
    getReviewDetails,
    finalizeAttendance
} from "../services/api";

import "./AttendanceReview.css";


function formatDuration(seconds) {

    const total = Math.max(
        0,
        Math.floor(Number(seconds) || 0)
    );

    const hours = Math.floor(total / 3600);

    const minutes = Math.floor(
        (total % 3600) / 60
    );

    const remaining = total % 60;

    return hours > 0

        ? `${hours}h ${minutes}m`

        : `${minutes}m ${remaining}s`;
}


export default function AttendanceReview() {

    const [sessions, setSessions] =
        useState([]);

    const [selectedSession, setSelectedSession] =
        useState("");

    const [details, setDetails] =
        useState(null);

    const [records, setRecords] =
        useState({});

    const [loading, setLoading] =
        useState(true);

    const [detailsLoading, setDetailsLoading] =
        useState(false);

    const [saving, setSaving] =
        useState(false);

    const [message, setMessage] =
        useState("");

    const [error, setError] =
        useState("");

    const [search, setSearch] =
        useState("");

    const [refreshKey, setRefreshKey] =
        useState(0);

    const saveLock = useRef(false);


    // ======================================
    // LOAD SESSIONS
    // ======================================

    useEffect(() => {

        const controller = new AbortController();

        let disposed = false;

        async function loadSessions() {

            setLoading(true);

            try {

                const data = await getReviewSessions(
                    controller.signal
                );

                if (!disposed) {

                    setSessions(
                        data.sessions || []
                    );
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

        loadSessions();

        return () => {

            disposed = true;

            controller.abort();
        };

    }, [refreshKey]);


    // ======================================
    // LOAD SELECTED SESSION
    // ======================================

    useEffect(() => {

        setDetails(null);

        setRecords({});

        setSearch("");

        if (!selectedSession) {

            setDetailsLoading(false);

            return;
        }

        const controller = new AbortController();

        let disposed = false;

        async function loadDetails() {

            setDetailsLoading(true);

            setError("");

            try {

                const data = await getReviewDetails(

                    selectedSession,

                    controller.signal
                );

                if (disposed) return;


                const initialRecords = {};


                for (const student of data.students) {

                    const status =
                        student.attendance_status;

                    initialRecords[student.student_id] = (

                        status === "Present" ||
                        status === "Absent"

                            ? status

                            : "Pending Review"
                    );
                }

                setDetails(data);

                setRecords(initialRecords);

            } catch (err) {

                if (
                    !disposed &&
                    err.name !== "AbortError"
                ) {

                    setError(err.message);
                }

            } finally {

                if (!disposed) {

                    setDetailsLoading(false);
                }
            }
        }

        loadDetails();

        return () => {

            disposed = true;

            controller.abort();
        };

    }, [selectedSession, refreshKey]);


    // ======================================
    // ATTENDANCE STATISTICS
    // ======================================

    const students = details?.students || [];

    const finalized =
        details?.session?.status === "completed";


    const presentCount = students.filter(

        student =>

            records[student.student_id] === "Present"

    ).length;


    const absentCount = students.filter(

        student =>

            records[student.student_id] === "Absent"

    ).length;


    const pendingCount =

        students.length -

        presentCount -

        absentCount;


    // ======================================
    // SEARCH STUDENTS
    // ======================================

    const filteredStudents = students.filter(

        student =>

            `${student.name} ${student.roll_no}`

                .toLowerCase()

                .includes(
                    search.trim().toLowerCase()
                )
    );


    // ======================================
    // UPDATE STUDENT STATUS
    // ======================================

    function updateStatus(studentId, status) {

        if (finalized || saving) return;

        setRecords(previous => ({

            ...previous,

            [studentId]: status
        }));
    }


    // ======================================
    // ACCEPT AI PRESENT SUGGESTIONS
    // ======================================

    function acceptAIPresent() {

        if (finalized || saving) return;


        const confirmed = window.confirm(

            "Have you verified the AI-detected "
            + "students are actually present?"
        );

        if (!confirmed) return;


        setRecords(previous => {

            const updated = { ...previous };

            for (const student of students) {

                if (

                    student.ai_detected &&

                    updated[student.student_id]
                        === "Pending Review"
                ) {

                    updated[student.student_id] =
                        "Present";
                }
            }

            return updated;
        });
    }


    // ======================================
    // FINALIZE ATTENDANCE
    // ======================================

    async function handleFinalize() {

        if (

            saveLock.current ||

            finalized ||

            pendingCount > 0 ||

            students.length === 0
        ) return;


        const confirmed = window.confirm(

            `Finalize attendance?\n\n`

            + `Present: ${presentCount}\n`

            + `Absent: ${absentCount}\n\n`

            + "Attendance cannot be edited "
            + "after finalization."
        );

        if (!confirmed) return;


        saveLock.current = true;

        setSaving(true);

        setError("");

        setMessage("");


        try {

            const payload = students.map(

                student => ({

                    student_id:
                        student.student_id,

                    status:
                        records[student.student_id]
                })
            );


            const result = await finalizeAttendance(

                selectedSession,

                payload
            );


            setMessage(result.message);


            setDetails(previous => ({

                ...previous,

                session: {

                    ...previous.session,

                    status: "completed"
                }
            }));


            setRefreshKey(
                previous => previous + 1
            );

        } catch (err) {

            setError(err.message);

        } finally {

            saveLock.current = false;

            setSaving(false);
        }
    }


    // ======================================
    // UI
    // ======================================

    return (

        <div className="ar-container">


            {/* HEADER */}

            <div className="ar-heading">

                <div>

                    <h2>

                        <ClipboardCheck size={27} />

                        Attendance Review

                    </h2>

                    <p>

                        Verify AI-generated attendance
                        and finalize classroom records.

                    </p>

                </div>


                <button

                    type="button"

                    className="ar-refresh"

                    disabled={saving || loading}

                    onClick={() => {

                        if (

                            !finalized &&

                            details &&

                            Object.values(records).some(

                                value =>
                                    value !== "Pending Review"
                            )

                            && !window.confirm(
                                "Refresh and discard "
                                + "unsaved review changes?"
                            )

                        ) return;

                        setRefreshKey(
                            previous => previous + 1
                        );
                    }}

                >

                    <RefreshCw size={18} />

                    Refresh

                </button>

            </div>


            {/* MESSAGES */}

            {message && (

                <div className="ar-success">

                    <CheckCircle size={21} />

                    {message}

                </div>
            )}


            {error && (

                <div className="ar-error">

                    <AlertCircle size={21} />

                    {error}

                </div>
            )}


            {/* SESSION SELECTION */}

            <div className="ar-card">

                <h3>Select Attendance Session</h3>

                <ResponsiveSelect

                    className="ar-select"

                    value={selectedSession}

                    disabled={saving || loading}

                    onChange={event => {

                        const nextSession =
                            event.target.value;

                        if (

                            details &&

                            !finalized &&

                            Object.values(records).some(

                                value =>
                                    value !== "Pending Review"
                            )

                            && !window.confirm(
                                "Discard unsaved "
                                + "attendance changes?"
                            )

                        ) return;

                        setDetails(null);

                        setRecords({});

                        setMessage("");

                        setSelectedSession(nextSession);
                    }}

                >

                    <option value="">

                        {loading

                            ? "Loading sessions..."

                            : "Select a classroom session"
                        }

                    </option>


                    {sessions.map(session => (

                        <option

                            key={session.academic_session_id}

                            value={session.academic_session_id}

                        >

                            {session.classroom_name}

                            {" | "}

                            {session.subject_name}

                            {" | "}

                            {new Date(
                                session.started_at
                            ).toLocaleString()}

                            {" | "}

                            {session.status === "completed"

                                ? "Finalized"

                                : "Pending Review"
                            }

                        </option>
                    ))}

                </ResponsiveSelect>


                {!loading && sessions.length === 0 && (

                    <p className="ar-muted">

                        No completed camera sessions
                        available for review.

                        Start and stop a classroom
                        session first.

                    </p>
                )}

            </div>


            {detailsLoading && (

                <div className="ar-empty">

                    <LoaderCircle

                        size={35}

                        className="auth-spinner"

                    />

                    Loading attendance records...

                </div>
            )}


            {details && !detailsLoading && (

                <>


                    {/* SESSION INFORMATION */}

                    <div className="ar-card ar-session-info">

                        <div>

                            <h3>

                                {details.session.subject_name}

                            </h3>

                            <p>

                                {details.session.classroom_name}

                                {" · "}

                                {details.session.subject_code}

                            </p>

                        </div>


                        <span className={

                            finalized

                                ? "ar-finalized"

                                : "ar-pending"
                        }>

                            {finalized

                                ? "Finalized"

                                : "Pending Review"
                            }

                        </span>

                    </div>


                    {/* SUMMARY CARDS */}

                    <div className="ar-stats">

                        {[

                            {
                                label: "Total Students",
                                value: students.length,
                                Icon: Users,
                                color: "#2563eb"
                            },

                            {
                                label: "Present",
                                value: presentCount,
                                Icon: CheckCircle,
                                color: "#16a34a"
                            },

                            {
                                label: "Absent",
                                value: absentCount,
                                Icon: XCircle,
                                color: "#dc2626"
                            },

                            {
                                label: "Pending Review",
                                value: pendingCount,
                                Icon: Clock,
                                color: "#d97706"
                            }

                        ].map((item) => (

                            <div

                                key={item.label}

                                className="ar-card ar-stat"

                            >

                                <item.Icon

                                    size={28}

                                    color={item.color}

                                />

                                <p>{item.label}</p>

                                <h2 style={{

                                    color: item.color

                                }}>

                                    {item.value}

                                </h2>

                            </div>
                        ))}

                    </div>


                    {/* ATTENDANCE TABLE */}

                    <div className="ar-card">

                        <h3>Student Attendance Records</h3>


                        <div className="ar-table-actions">

                            <input

                                className="ar-select"

                                type="search"

                                placeholder="Search name or roll number..."

                                value={search}

                                onChange={event =>

                                    setSearch(
                                        event.target.value
                                    )
                                }

                            />


                            {!finalized && (

                                <button

                                    type="button"

                                    className="ar-accept"

                                    disabled={saving}

                                    onClick={acceptAIPresent}

                                >

                                    <CheckCircle size={18} />

                                    Confirm AI Present

                                </button>

                            )}

                        </div>


                        <div className="ar-table-wrapper">

                            <table className="ar-table">

                                <thead>

                                    <tr>

                                        <th>Student Name</th>

                                        <th>Roll Number</th>

                                        <th>AI Observation</th>

                                        <th>Recorded Duration</th>

                                        <th>Final Status</th>

                                        <th>Subject Attendance</th>

                                    </tr>

                                </thead>


                                <tbody>

                                    {filteredStudents.map(

                                        student => (

                                            <tr
                                                key={student.student_id}
                                            >

                                                <td>

                                                    {student.name}

                                                </td>


                                                <td>

                                                    {student.roll_no}

                                                </td>


                                                <td>

                                                    <span className={

                                                        student.ai_detected

                                                            ? "ar-detected"

                                                            : "ar-not-detected"
                                                    }>

                                                        {student.ai_detected

                                                            ? "Detected Present"

                                                            : "Not Confirmed"
                                                        }

                                                    </span>

                                                </td>


                                                <td>

                                                    {student.duration == null

                                                        ? "Not recorded"

                                                        : formatDuration(
                                                            student.duration
                                                        )
                                                    }

                                                </td>


                                                <td>

                                                    <ResponsiveSelect

                                                        className={

                                                            `ar-status-select ${
                                                                records[
                                                                    student.student_id
                                                                ] === "Present"

                                                                    ? "ar-present-select"

                                                                    : records[
                                                                        student.student_id
                                                                    ] === "Absent"

                                                                        ? "ar-absent-select"

                                                                        : "ar-pending-select"
                                                            }`
                                                        }

                                                        value={

                                                            records[
                                                                student.student_id
                                                            ] || "Pending Review"
                                                        }

                                                        disabled={
                                                            finalized || saving
                                                        }

                                                        onChange={event =>

                                                            updateStatus(

                                                                student.student_id,

                                                                event.target.value
                                                            )
                                                        }

                                                    >

                                                        <option value="Pending Review">

                                                            Pending Review

                                                        </option>

                                                        <option value="Present">

                                                            Present

                                                        </option>

                                                        <option value="Absent">

                                                            Absent

                                                        </option>

                                                    </ResponsiveSelect>

                                                </td>


                                                <td>

                                                    <strong>

                                                        {student.subject_attendance
                                                            ?.percentage == null

                                                            ? "N/A"

                                                            : `${student.subject_attendance.percentage}%`
                                                        }

                                                    </strong>

                                                    <small className="ar-ratio">

                                                        {
                                                            student.subject_attendance
                                                                ?.present_classes || 0
                                                        }

                                                        {" / "}

                                                        {
                                                            student.subject_attendance
                                                                ?.total_classes || 0
                                                        }

                                                        {" classes"}

                                                    </small>

                                                </td>

                                            </tr>
                                        )
                                    )}

                                </tbody>

                            </table>

                        </div>


                        {filteredStudents.length === 0 && (

                            <p className="ar-muted">

                                No matching student records.

                            </p>
                        )}

                    </div>


                    {/* FINALIZATION */}

                    <div className="ar-card">

                        {finalized ? (

                            <div className="ar-success">

                                <Lock size={23} />

                                Attendance finalized.

                                Records are now locked.

                            </div>

                        ) : (

                            <>

                                <h3>Finalize Attendance</h3>

                                <p className="ar-muted">

                                    {pendingCount > 0

                                        ? `${pendingCount} students still require review.`

                                        : "All students have been reviewed. Verify the records before finalizing."
                                    }

                                </p>


                                <button

                                    type="button"

                                    className="ar-finalize-button"

                                    disabled={

                                        saving ||

                                        pendingCount > 0 ||

                                        students.length === 0
                                    }

                                    onClick={handleFinalize}

                                >

                                    {saving

                                        ? <LoaderCircle

                                            size={20}

                                            className="auth-spinner"

                                          />

                                        : <ClipboardCheck size={20} />
                                    }

                                    {saving

                                        ? "Saving Attendance..."

                                        : "Finalize Attendance"
                                    }

                                </button>

                            </>

                        )}

                    </div>


                    <div className="ar-note">

                        AI observations are suggestions,
                        not final attendance decisions.

                        Subject attendance percentage
                        includes only finalized classes
                        in the selected classroom.

                    </div>

                </>

            )}

        </div>
    );
}