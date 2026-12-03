import ResponsiveSelect from "./ResponsiveSelect";

import { useEffect, useState } from "react";

import {
    BarChart3,
    Clock,
    CalendarDays,
    CheckCircle,
    RefreshCw,
    AlertCircle,
    LoaderCircle,
    X
} from "lucide-react";

import {
    BarChart,
    Bar,
    LineChart,
    Line,
    XAxis,
    YAxis,
    CartesianGrid,
    Tooltip,
    ResponsiveContainer
} from "recharts";

import {
    getMyAnalytics,
    getStudentAnalytics
} from "../services/api";

import "./StudentAnalytics.css";


export default function StudentAnalytics({
    studentId = null,
    onClose = null
}) {

    const [data, setData] = useState(null);

    const [days, setDays] = useState(30);

    const [groupBy, setGroupBy] =
        useState("daily");

    const [loading, setLoading] =
        useState(true);

    const [error, setError] =
        useState("");

    const [refreshKey, setRefreshKey] =
        useState(0);


    // LOAD STUDENT ANALYTICS

    useEffect(() => {

        const controller = new AbortController();

        let active = true;

        async function loadAnalytics() {

            setLoading(true);

            setError("");

            setData(null);

            try {

                const result = studentId !== null

                    ? await getStudentAnalytics(
                        studentId,
                        days,
                        controller.signal
                    )

                    : await getMyAnalytics(
                        days,
                        controller.signal
                    );

                if (active) {

                    setData(result);
                }

            } catch (err) {

                if (
                    active &&
                    err.name !== "AbortError"
                ) {

                    setError(err.message);
                }

            } finally {

                if (active) {

                    setLoading(false);
                }
            }
        }

        loadAnalytics();

        return () => {

            active = false;

            controller.abort();
        };

    }, [studentId, days, refreshKey]);


    const summary = data?.summary || {};

    const chartData = (
        data?.[groupBy] || []
    ).map(item => ({

        ...item,

        label:
            item.date ||
            item.period ||
            item.label ||
            item.week ||
            item.month ||
            item.week_start ||
            "",

        duration_minutes:
            Number(item.duration_minutes || 0),

        present_sessions:
            Number(item.present_sessions || 0)
    }));


    const totalMinutes = Number(

        summary.total_duration_minutes ??

        (
            Number(
                summary.total_duration_seconds || 0
            ) / 60
        )
    );


    return (

        <section className="san-container">

            <div className="san-header">

                <div>

                    <h2>

                        <BarChart3 size={25} />

                        Student Analytics

                    </h2>

                    <p>

                        {data?.student?.name ||
                            "Classroom presence observations"}

                    </p>

                </div>

                <div className="san-actions">

                    <button

                        type="button"

                        disabled={loading}

                        onClick={() =>
                            setRefreshKey(n => n + 1)
                        }

                    >

                        <RefreshCw size={17} />

                        Refresh

                    </button>

                    {onClose && (

                        <button
                            type="button"
                            onClick={onClose}
                        >

                            <X size={19} />

                            Close

                        </button>

                    )}

                </div>

            </div>


            {/* FILTERS */}

            <div className="san-filters">

                <div>

                    <label>Time Period</label>

                    <ResponsiveSelect

                        value={days}

                        onChange={e =>
                            setDays(Number(e.target.value))
                        }

                    >

                        <option value={7}>
                            Last 7 Days
                        </option>

                        <option value={30}>
                            Last 30 Days
                        </option>

                        <option value={90}>
                            Last 90 Days
                        </option>

                        <option value={365}>
                            Last 365 Days
                        </option>

                    </ResponsiveSelect>

                </div>


                <div>

                    <label>Group By</label>

                    <ResponsiveSelect

                        value={groupBy}

                        onChange={e =>
                            setGroupBy(e.target.value)
                        }

                    >

                        <option value="daily">
                            Daily
                        </option>

                        <option value="weekly">
                            Weekly
                        </option>

                        <option value="monthly">
                            Monthly
                        </option>

                    </ResponsiveSelect>

                </div>

            </div>


            {/* LOADING */}

            {loading && (

                <div className="san-empty">

                    <LoaderCircle
                        size={32}
                        className="auth-spinner"
                    />

                    Loading student analytics...

                </div>

            )}


            {/* ERROR */}

            {error && (

                <div className="san-error">

                    <AlertCircle size={20} />

                    {error}

                </div>

            )}


            {!loading && !error && data && (

                <>


                    {/* STATISTICS */}

                    <div className="san-stats">

                        <div className="san-card">

                            <CalendarDays
                                size={27}
                                color="#2563eb"
                            />

                            <p>Recorded Sessions</p>

                            <h2>

                                {summary.recorded_sessions ??
                                    summary.total_sessions ??
                                    0}

                            </h2>

                        </div>


                        <div className="san-card">

                            <CheckCircle
                                size={27}
                                color="#16a34a"
                            />

                            <p>AI Present Sessions</p>

                            <h2>

                                {summary.present_sessions || 0}

                            </h2>

                        </div>


                        <div className="san-card">

                            <Clock
                                size={27}
                                color="#d97706"
                            />

                            <p>Recorded Presence</p>

                            <h2>

                                {totalMinutes.toFixed(1)} min

                            </h2>

                        </div>


                        <div className="san-card">

                            <BarChart3
                                size={27}
                                color="#7c3aed"
                            />

                            <p>Average Presence</p>

                            <h2>

                                {summary.present_sessions

                                    ? (
                                        totalMinutes /
                                        summary.present_sessions
                                    ).toFixed(1)

                                    : "0.0"

                                } min

                            </h2>

                        </div>

                    </div>


                    {/* DURATION CHART */}

                    <div className="san-card">

                        <h3>Recorded Presence Duration</h3>

                        {chartData.length > 0 ? (

                            <ResponsiveContainer
                                width="100%"
                                height={300}
                            >

                                <BarChart data={chartData}>

                                    <CartesianGrid
                                        strokeDasharray="3 3"
                                        vertical={false}
                                    />

                                    <XAxis
                                        dataKey="label"
                                        tick={{ fontSize: 11 }}
                                    />

                                    <YAxis />

                                    <Tooltip />

                                    <Bar

                                        dataKey="duration_minutes"

                                        name="Presence (minutes)"

                                        fill="#2563eb"

                                        radius={[5, 5, 0, 0]}

                                    />

                                </BarChart>

                            </ResponsiveContainer>

                        ) : (

                            <p className="san-empty">

                                No recorded presence data.

                            </p>

                        )}

                    </div>


                    {/* PRESENT SESSION CHART */}

                    <div className="san-card">

                        <h3>AI Presence History</h3>

                        {chartData.length > 0 ? (

                            <ResponsiveContainer
                                width="100%"
                                height={280}
                            >

                                <LineChart data={chartData}>

                                    <CartesianGrid
                                        strokeDasharray="3 3"
                                    />

                                    <XAxis
                                        dataKey="label"
                                        tick={{ fontSize: 11 }}
                                    />

                                    <YAxis
                                        allowDecimals={false}
                                    />

                                    <Tooltip />

                                    <Line

                                        type="monotone"

                                        dataKey="present_sessions"

                                        name="AI Present Sessions"

                                        stroke="#16a34a"

                                        strokeWidth={3}

                                    />

                                </LineChart>

                            </ResponsiveContainer>

                        ) : (

                            <p className="san-empty">

                                No session history available.

                            </p>

                        )}

                    </div>


                    <div className="san-note">

                        <AlertCircle size={20} />

                        These are AI-recorded presence
                        observations, not official
                        teacher-verified attendance.

                    </div>

                </>

            )}

        </section>
    );
}