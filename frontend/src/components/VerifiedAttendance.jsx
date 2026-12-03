import ResponsiveSelect from "./ResponsiveSelect";

import { useEffect, useState } from "react";

import {
    CalendarDays,
    CheckCircle,
    XCircle,
    ChartNoAxesCombined,
    BookOpen,
    Clock,
    RefreshCw,
    LoaderCircle,
    AlertCircle
} from "lucide-react";

import {
    BarChart,
    Bar,
    XAxis,
    YAxis,
    CartesianGrid,
    Tooltip,
    Legend,
    ResponsiveContainer
} from "recharts";

import {
    getMyVerifiedAttendance
} from "../services/api";

import "./VerifiedAttendance.css";


export default function VerifiedAttendance() {

    const [data, setData] = useState(null);

    const [loading, setLoading] =
        useState(true);

    const [error, setError] =
        useState("");

    const [refreshKey, setRefreshKey] =
        useState(0);

    const [subjectFilter, setSubjectFilter] =
        useState("all");

    const [statusFilter, setStatusFilter] =
        useState("all");


    // ======================================
    // LOAD VERIFIED ATTENDANCE
    // ======================================

    useEffect(() => {

        const controller =
            new AbortController();

        let disposed = false;

        async function loadAttendance() {

            setLoading(true);

            setError("");

            try {

                const result =
                    await getMyVerifiedAttendance(
                        controller.signal
                    );

                if (!disposed) {

                    setData(result);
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

        loadAttendance();

        return () => {

            disposed = true;

            controller.abort();
        };

    }, [refreshKey]);


    // ======================================
    // PREPARE DATA
    // ======================================

    const summary = data?.summary;

    const subjects = data?.subjects || [];

    const history = data?.history || [];


    const chartData = subjects.map(

        subject => ({

            subject:

                `${subject.subject_code} - ${subject.classroom_name}`,

            present:
                subject.present_classes,

            absent:
                subject.absent_classes
        })
    );


    // ======================================
    // FILTER ATTENDANCE HISTORY
    // ======================================

    const filteredHistory = history.filter(

        record => {

            const key =

                `${record.subject_id}-${record.classroom_id}`;

            const subjectMatches =

                subjectFilter === "all"

                || subjectFilter === key;

            const statusMatches =

                statusFilter === "all"

                || record.status === statusFilter;

            return (

                subjectMatches && statusMatches
            );
        }
    );


    // ======================================
    // ATTENDANCE DASHBOARD
    // ======================================

    return (

        <section className="va-container">


            {/* HEADER */}

            <div className="va-heading">

                <div>

                    <h2>

                        <ChartNoAxesCombined size={27} />

                        My Academic Attendance

                    </h2>

                    <p>

                        Teacher-verified attendance
                        and subject-wise academic records.

                    </p>

                </div>


                <button

                    className="va-refresh"

                    type="button"

                    disabled={loading}

                    onClick={() =>

                        setRefreshKey(
                            previous => previous + 1
                        )
                    }

                >

                    <RefreshCw

                        size={18}

                        className={
                            loading ? "auth-spinner" : ""
                        }

                    />

                    Refresh

                </button>

            </div>


            {/* LOADING */}

            {loading && (

                <div className="va-empty">

                    <LoaderCircle

                        size={35}

                        className="auth-spinner"

                    />

                    Loading verified attendance...

                </div>

            )}


            {/* ERROR */}

            {error && (

                <div className="va-error">

                    <AlertCircle size={21} />

                    {error}

                </div>

            )}


            {!loading && !error && summary && (

                <>


                    {/* SUMMARY CARDS */}

                    <div className="va-stats">

                        {[

                            {
                                label: "Total Classes",
                                value: summary.total_classes,
                                Icon: CalendarDays,
                                color: "#2563eb"
                            },

                            {
                                label: "Present Classes",
                                value: summary.present_classes,
                                Icon: CheckCircle,
                                color: "#16a34a"
                            },

                            {
                                label: "Absent Classes",
                                value: summary.absent_classes,
                                Icon: XCircle,
                                color: "#dc2626"
                            },

                            {
                                label: "Overall Attendance",

                                value:
                                    summary.overall_percentage
                                        == null

                                    ? "N/A"

                                    : `${summary.overall_percentage}%`,

                                Icon: ChartNoAxesCombined,

                                color: "#7c3aed"
                            }

                        ].map(item => (

                            <div

                                className="va-card va-stat"

                                key={item.label}

                            >

                                <item.Icon

                                    size={27}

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


                    {/* PENDING REVIEW */}

                    {summary.pending_sessions > 0 && (

                        <div className="va-pending">

                            <Clock size={24} />

                            <div>

                                <strong>

                                    {summary.pending_sessions}

                                    {" session(s) pending review"}

                                </strong>

                                <p>

                                    These sessions will be
                                    included after teacher
                                    verification.

                                </p>

                            </div>

                        </div>

                    )}


                    {/* SUBJECT-WISE ATTENDANCE */}

                    <div className="va-card">

                        <h3>

                            <BookOpen size={22} />

                            Subject-wise Attendance

                        </h3>


                        {subjects.length === 0 && (

                            <div className="va-empty">

                                <BookOpen size={35} />

                                No finalized subject
                                attendance records yet.

                            </div>

                        )}


                        <div className="va-subject-grid">

                            {subjects.map(subject => {

                                const percentage =

                                    subject.percentage ?? 0;

                                const color =

                                    percentage >= 75

                                        ? "#16a34a"

                                        : "#d97706";

                                return (

                                    <div

                                        className="va-subject"

                                        key={

                                            `${subject.subject_id}-${subject.classroom_id}`
                                        }

                                    >


                                        <div className="va-subject-header">

                                            <div>

                                                <h4>

                                                    {subject.subject_name}

                                                </h4>

                                                <p>

                                                    {subject.subject_code}

                                                    {" · "}

                                                    {subject.classroom_name}

                                                </p>

                                            </div>


                                            <strong style={{ color }}>

                                                {subject.percentage == null

                                                    ? "N/A"

                                                    : `${percentage}%`
                                                }

                                            </strong>

                                        </div>


                                        <div className="va-progress">

                                            <div

                                                style={{

                                                    width:
                                                        `${percentage}%`,

                                                    backgroundColor:
                                                        color
                                                }}

                                            />

                                        </div>


                                        <div className="va-subject-counts">

                                            <span>

                                                Total:

                                                {" "}

                                                {subject.total_classes}

                                            </span>


                                            <span style={{

                                                color: "#16a34a"

                                            }}>

                                                Present:

                                                {" "}

                                                {subject.present_classes}

                                            </span>


                                            <span style={{

                                                color: "#dc2626"

                                            }}>

                                                Absent:

                                                {" "}

                                                {subject.absent_classes}

                                            </span>

                                        </div>

                                    </div>
                                );
                            })}

                        </div>


                        {subjects.length > 0 && (

                            <p className="va-note">

                                The 75% color threshold is
                                a visual reference only.

                            </p>

                        )}

                    </div>


                    {/* ATTENDANCE CHART */}

                    {subjects.length > 0 && (

                        <div className="va-card">

                            <h3>Attendance Overview</h3>

                            <ResponsiveContainer

                                width="100%"

                                height={320}

                            >

                                <BarChart

                                    data={chartData}

                                    margin={{

                                        bottom: 55
                                    }}

                                >

                                    <CartesianGrid

                                        strokeDasharray="3 3"

                                        vertical={false}

                                    />

                                    <XAxis

                                        dataKey="subject"

                                        tick={{ fontSize: 11 }}

                                        angle={-20}

                                        textAnchor="end"

                                        interval={0}

                                    />

                                    <YAxis

                                        allowDecimals={false}

                                    />

                                    <Tooltip />

                                    <Legend />

                                    <Bar

                                        dataKey="present"

                                        name="Present Classes"

                                        fill="#16a34a"

                                        radius={[5, 5, 0, 0]}

                                    />

                                    <Bar

                                        dataKey="absent"

                                        name="Absent Classes"

                                        fill="#dc2626"

                                        radius={[5, 5, 0, 0]}

                                    />

                                </BarChart>

                            </ResponsiveContainer>

                        </div>

                    )}


                    {/* VERIFIED ATTENDANCE HISTORY */}

                    <div className="va-card">

                        <h3>

                            <CalendarDays size={22} />

                            Verified Attendance History

                        </h3>


                        <div className="va-filters">

                            <div>

                                <label htmlFor="va-subject">

                                    Subject

                                </label>

                                <ResponsiveSelect

                                    id="va-subject"

                                    value={subjectFilter}

                                    onChange={event =>

                                        setSubjectFilter(
                                            event.target.value
                                        )
                                    }

                                >

                                    <option value="all">

                                        All Subjects

                                    </option>

                                    {subjects.map(subject => (

                                        <option

                                            key={

                                                `${subject.subject_id}-${subject.classroom_id}`
                                            }

                                            value={

                                                `${subject.subject_id}-${subject.classroom_id}`
                                            }

                                        >

                                            {subject.subject_name}

                                            {" — "}

                                            {subject.classroom_name}

                                        </option>

                                    ))}

                                </ResponsiveSelect>

                            </div>


                            <div>

                                <label htmlFor="va-status">

                                    Attendance Status

                                </label>

                                <ResponsiveSelect

                                    id="va-status"

                                    value={statusFilter}

                                    onChange={event =>

                                        setStatusFilter(
                                            event.target.value
                                        )
                                    }

                                >

                                    <option value="all">

                                        All Statuses

                                    </option>

                                    <option value="Present">

                                        Present

                                    </option>

                                    <option value="Absent">

                                        Absent

                                    </option>

                                </ResponsiveSelect>

                            </div>

                        </div>


                        <div className="va-table-wrapper">

                            <table className="va-table">

                                <thead>

                                    <tr>

                                        <th>Date</th>

                                        <th>Subject</th>

                                        <th>Classroom</th>

                                        <th>Semester</th>

                                        <th>Final Status</th>

                                    </tr>

                                </thead>


                                <tbody>

                                    {filteredHistory.map(record => (

                                        <tr key={record.academic_session_id}>

                                            <td>

                                                {new Date(
                                                    record.started_at
                                                ).toLocaleDateString("en-IN")}

                                            </td>


                                            <td>

                                                {record.subject_name}

                                            </td>


                                            <td>

                                                {record.classroom_name}

                                            </td>


                                            <td>

                                                {record.semester}

                                            </td>


                                            <td>

                                                <span className={

                                                    record.status === "Present"

                                                        ? "va-present"

                                                        : "va-absent"
                                                }>

                                                    {record.status}

                                                </span>

                                            </td>

                                        </tr>

                                    ))}

                                </tbody>

                            </table>

                        </div>


                        {filteredHistory.length === 0 && (

                            <div className="va-empty">

                                No matching attendance records.

                            </div>

                        )}


                        <p className="va-note">

                            Showing {filteredHistory.length}

                            {" of "}

                            {history.length}

                            {" finalized records."}

                        </p>

                    </div>


                    {/* DISCLAIMER */}

                    <div className="va-information">

                        <CheckCircle size={19} />

                        Official attendance is calculated
                        using teacher-verified finalized
                        sessions only.

                    </div>

                </>

            )}

        </section>
    );
}