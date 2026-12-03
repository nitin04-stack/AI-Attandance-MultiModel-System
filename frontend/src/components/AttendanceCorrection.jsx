import ResponsiveSelect from "./ResponsiveSelect";

import { useEffect, useState, useRef } from "react";

import {
    getReviewSessions,
    getReviewDetails
} from "../services/api";

import {
    correctAttendance,
    getCorrectionHistory
} from "../services/managementApi";

import "./Management.css";
import "./AttendanceReview.css";


export default function AttendanceCorrection() {

    const [sessions, setSessions] = useState([]);

    const [sessionId, setSessionId] = useState("");

    const [students, setStudents] = useState([]);

    const [studentId, setStudentId] = useState("");

    const [status, setStatus] = useState("Present");

    const [reason, setReason] = useState("");

    const [history, setHistory] = useState([]);

    const [busy, setBusy] = useState(false);

    const [loading, setLoading] = useState(true);

    const [error, setError] = useState("");

    const [message, setMessage] = useState("");

    const [refreshKey, setRefreshKey] =
        useState(0);

    const lock = useRef(false);


    useEffect(() => {

        const controller = new AbortController();

        getReviewSessions(controller.signal)

            .then(data => {

                setSessions(

                    data.sessions.filter(
                        s => s.status === "completed"
                    )
                );
            })

            .catch(err => {

                if (err.name !== "AbortError") {

                    setError(err.message);
                }
            })

            .finally(() => setLoading(false));

        return () => controller.abort();

    }, []);


    useEffect(() => {

        setStudents([]);

        setHistory([]);

        setStudentId("");

        setReason("");

        if (!sessionId) return;

        const controller = new AbortController();

        let active = true;

        setLoading(true);

        Promise.all([

            getReviewDetails(
                sessionId,
                controller.signal
            ),

            getCorrectionHistory(
                sessionId,
                controller.signal
            )

        ]).then(([details, audit]) => {

            if (!active) return;

            setStudents(details.students || []);

            setHistory(audit.history || []);

        }).catch(err => {

            if (
                active &&
                err.name !== "AbortError"
            ) {

                setError(err.message);
            }

        }).finally(() => {

            if (active) setLoading(false);
        });

        return () => {

            active = false;

            controller.abort();
        };

    }, [sessionId, refreshKey]);


    async function handleSubmit(event) {

        event.preventDefault();

        if (
            lock.current ||
            !sessionId ||
            !studentId ||
            reason.trim().length < 5
        ) return;


        if (!window.confirm(
            "Correct this finalized attendance record?"
        )) return;


        lock.current = true;

        setBusy(true);

        setError("");

        setMessage("");

        try {

            const result = await correctAttendance(

                sessionId,

                {
                    student_id: Number(studentId),

                    new_status: status,

                    reason: reason.trim()
                }
            );

            setMessage(result.message);

            setRefreshKey(n => n + 1);

        } catch (err) {

            setError(err.message);

        } finally {

            lock.current = false;

            setBusy(false);
        }
    }


    return (

        <div className="ar-container">

            <div className="ar-heading">

                <div>

                    <h2>Attendance Correction</h2>

                    <p>
                        Correct finalized records
                        with permanent audit history.
                    </p>

                </div>

            </div>


            {error && (
                <div className="ar-error">
                    {error}
                </div>
            )}

            {message && (
                <div className="ar-success">
                    {message}
                </div>
            )}


            <form
                className="mg-correction"
                onSubmit={handleSubmit}
            >

                <label>Finalized Session</label>

                <ResponsiveSelect
                    required
                    disabled={busy || loading}
                    value={sessionId}
                    onChange={e =>
                        setSessionId(e.target.value)
                    }
                >

                    <option value="">
                        Select Session
                    </option>

                    {sessions.map(s => (

                        <option
                            key={s.academic_session_id}
                            value={s.academic_session_id}
                        >

                            {s.subject_name}

                            {" — "}

                            {s.classroom_name}

                            {" — "}

                            {new Date(s.started_at)
                                .toLocaleString()}

                        </option>
                    ))}

                </ResponsiveSelect>


                <label>Student</label>

                <ResponsiveSelect
                    required
                    disabled={busy || loading}
                    value={studentId}
                    onChange={e =>
                        setStudentId(e.target.value)
                    }
                >

                    <option value="">
                        Select Student
                    </option>

                    {students.map(s => (

                        <option
                            key={s.student_id}
                            value={s.student_id}
                        >

                            {s.name}

                            {" — "}

                            {s.attendance_status}

                        </option>
                    ))}

                </ResponsiveSelect>


                <label>Corrected Status</label>

                <ResponsiveSelect
                    value={status}
                    disabled={busy}
                    onChange={e =>
                        setStatus(e.target.value)
                    }
                >

                    <option value="Present">
                        Present
                    </option>

                    <option value="Absent">
                        Absent
                    </option>

                </ResponsiveSelect>


                <label>Reason for Correction</label>

                <textarea
                    required
                    minLength={5}
                    maxLength={500}
                    disabled={busy}
                    value={reason}
                    onChange={e =>
                        setReason(e.target.value)
                    }
                    placeholder="Explain why attendance requires correction..."
                />


                <button
                    className="ar-finalize-button"
                    disabled={
                        busy ||
                        loading ||
                        !studentId ||
                        !sessionId ||
                        reason.trim().length < 5
                    }
                >

                    {busy
                        ? "Saving..."
                        : "Save Correction"}

                </button>

            </form>


            <div className="ar-card">

                <h3>Correction Audit History</h3>

                <div className="ar-table-wrapper">

                    <table className="ar-table">

                        <thead>

                            <tr>

                                <th>Student</th>

                                <th>Old Status</th>

                                <th>New Status</th>

                                <th>Reason</th>

                                <th>Corrected At</th>

                            </tr>

                        </thead>

                        <tbody>

                            {history.map(item => (

                                <tr key={item.audit_id}>

                                    <td>{item.name}</td>

                                    <td>{item.old_status}</td>

                                    <td>{item.new_status}</td>

                                    <td>{item.reason}</td>

                                    <td>
                                        {new Date(item.corrected_at)
                                            .toLocaleString()}
                                    </td>

                                </tr>
                            ))}

                        </tbody>

                    </table>

                </div>

                {!history.length && (

                    <p className="ar-muted">
                        No attendance corrections recorded.
                    </p>
                )}

            </div>

        </div>
    );
}