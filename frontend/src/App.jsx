import { useState, useEffect } from "react";

import {
    LayoutDashboard,
    ScanFace,
    Video,
    Users,
    Activity,
    Mic,
    AudioLines,
    BrainCircuit,
    ShieldCheck,
    BarChart3,
    Wifi,
    WifiOff,
    Clock,
    Database,
    History,
    ChevronRight,
    Menu,
    Bot,
    School,
    ClipboardCheck,
    FileDown
} from "lucide-react";

import {
    ResponsiveContainer,
    AreaChart,
    Area,
    CartesianGrid,
    XAxis,
    YAxis,
    Tooltip,
    LineChart,
    Line,
    Legend
} from "recharts";

import {
    WEBSOCKET_URL,
    getAccessToken,
    getLatestAnalytics,
    getAttendance,
    getSessions,
    getTimeline,
    getRecommendations,
    getSessionStatus
} from "./services/api";

import SessionControls from "./components/SessionControls";
import StudentManagement from "./components/StudentManagement";
import TeachingAssistant from "./components/TeachingAssistant";
import ClassroomManagement from "./components/ClassroomManagement";
import AttendanceReview from "./components/AttendanceReview";
import AttendanceReports from "./components/AttendanceReports";
import AttendanceCorrection from "./components/AttendanceCorrection";

import "./App.css";


// ==========================================
// SIDEBAR NAVIGATION
// ==========================================

const NAVIGATION = [

    {
        name: "Overview",
        icon: LayoutDashboard
    },

    {
        name: "Live Session",
        icon: Video
    },

    {
        name: "Attendance",
        icon: Users
    },

    {
        name: "Attendance Review",
        icon: ClipboardCheck
    },

    {
        name: "Reports",
        icon: FileDown
    },

    {
        name: "Attendance Correction",
        icon: ClipboardCheck
    },

    {
        name: "Students",
        icon: ScanFace
    },

    {
        name: "Classrooms",
        icon: School
    },

    {
        name: "Analytics",
        icon: BarChart3
    },

    {
        name: "AI Insights",
        icon: BrainCircuit
    },

    {
        name: "AI Teaching Assistant",
        icon: Bot
    },

    {
        name: "Session History",
        icon: History
    }
];


// ==========================================
// UTILITY FUNCTIONS
// ==========================================

function formatNumber(value, suffix = "") {

    if (value === null || value === undefined) {

        return "—";
    }

    const number = Number(value);

    if (!Number.isFinite(number)) {

        return "—";
    }

    return `${Number(number.toFixed(2))}${suffix}`;
}


function normalizeAnalytics(response) {

    if (

        !response ||

        response.data_available === false ||

        response.status === "waiting_for_data"

    ) {

        return null;
    }

    const data = response.data || response;

    if (!data.session_id) {

        return null;
    }

    return {

        ...data,

        activity_score:

            data.activity_score ??
            data.scoring?.activity_score ??
            null,

        activity_level:

            data.activity_level ??
            data.scoring?.activity_level ??
            null,

        feature_coverage:

            data.feature_coverage ??
            data.scoring?.feature_coverage ??
            null
    };
}


function mergeWindows(previous, incoming) {

    const windows = new Map();

    [...previous, ...incoming].forEach(item => {

        if (

            item &&

            item.window_id !== null &&

            item.window_id !== undefined

        ) {

            windows.set(
                item.window_id,
                item
            );
        }
    });

    return [...windows.values()].sort(

        (a, b) => a.window_id - b.window_id
    );
}


// ==========================================
// METRIC CARD COMPONENT
// ==========================================

function MetricCard({

    title,

    value,

    subtitle,

    icon: Icon,

    color

}) {

    return (

        <div className="metric-card">

            <div className={`metric-icon ${color}`}>

                <Icon size={23} />

            </div>

            <p className="metric-label">

                {title}

            </p>

            <h2>{value}</h2>

            <p className="metric-subtitle">

                {subtitle}

            </p>

        </div>
    );
}


// ==========================================
// MAIN TEACHER DASHBOARD
// ==========================================

export default function App() {

    const [page, setPage] =
        useState("Overview");

    const [connected, setConnected] =
        useState(false);

    const [latest, setLatest] =
        useState(null);

    const [timeline, setTimeline] =
        useState([]);

    const [attendance, setAttendance] =
        useState(null);

    const [sessions, setSessions] =
        useState([]);

    const [recommendations, setRecommendations] =
        useState([]);

    const [apiError, setApiError] =
        useState("");

    const [connectionError, setConnectionError] =
        useState("");

    const [menuOpen, setMenuOpen] =
        useState(false);

    const [selectedSession, setSelectedSession] =
        useState("");

    const [sessionStatus, setSessionStatus] =
        useState(null);


    const activeSessionId =
        latest?.session_id;


    const runningSessionId =
        sessionStatus?.session?.engine_session_id;


    const viewingSessionId =

        page === "Live Session" &&
        sessionStatus?.running

            ? runningSessionId

            : selectedSession || activeSessionId;


    // ======================================
    // WEBSOCKET CONNECTION
    // ======================================

    useEffect(() => {

        let socket = null;

        let disposed = false;

        let reconnectTimer = null;


        function connectWebSocket() {

            if (disposed) return;

            const token = getAccessToken();

            if (!token) {

                setConnected(false);

                return;
            }


            socket = new WebSocket(
                WEBSOCKET_URL
            );


            socket.onopen = () => {

                if (disposed) {

                    socket.close();

                    return;
                }

                socket.send(

                    JSON.stringify({

                        type: "auth",

                        token
                    })
                );
            };


            socket.onmessage = event => {

                if (disposed) return;

                try {

                    const response = JSON.parse(
                        event.data
                    );

                    if (

                        response.type === "auth" &&

                        response.status === "authenticated"

                    ) {

                        setConnected(true);

                        setConnectionError("");

                        return;
                    }


                    if (response.type === "analytics") {

                        setLatest(

                            normalizeAnalytics(response)
                        );
                    }

                } catch (error) {

                    setConnectionError(
                        "Invalid analytics response"
                    );

                    console.error(error);
                }
            };


            socket.onerror = () => {

                if (!disposed) {

                    setConnected(false);
                }
            };


            socket.onclose = event => {

                if (disposed) return;

                setConnected(false);

                if (event.code === 1008) {

                    setConnectionError(

                        "WebSocket authentication rejected. "
                        + "Please login again."
                    );

                    return;
                }


                reconnectTimer = setTimeout(

                    connectWebSocket,

                    3000
                );
            };
        }


        connectWebSocket();


        return () => {

            disposed = true;

            clearTimeout(reconnectTimer);

            if (socket) {

                if (

                    socket.readyState === WebSocket.OPEN

                ) {

                    socket.close();

                } else if (

                    socket.readyState === WebSocket.CONNECTING

                ) {

                    const pendingSocket = socket;

                    pendingSocket.onopen = () => {

                        pendingSocket.close();
                    };
                }
            }
        };

    }, []);


    // ======================================
    // HTTP ANALYTICS FALLBACK
    // ======================================

    useEffect(() => {

        if (connected) return;

        const controller = new AbortController();

        let timer;

        async function loadLatest() {

            try {

                const response = await getLatestAnalytics(

                    controller.signal
                );

                if (!controller.signal.aborted) {

                    setLatest(

                        normalizeAnalytics(response)
                    );

                    setConnectionError("");
                }

            } catch (error) {

                if (

                    !controller.signal.aborted &&

                    error.name !== "AbortError"

                ) {

                    setConnectionError(
                        error.message
                    );
                }

            } finally {

                if (!controller.signal.aborted) {

                    timer = setTimeout(
                        loadLatest,
                        5000
                    );
                }
            }
        }

        loadLatest();

        return () => {

            controller.abort();

            clearTimeout(timer);
        };

    }, [connected]);


    // ======================================
    // SESSION STATUS POLLING
    // ======================================

    useEffect(() => {

        const controller = new AbortController();

        let timer;


        async function loadStatus() {

            try {

                const result = await getSessionStatus(

                    controller.signal
                );

                if (!controller.signal.aborted) {

                    setSessionStatus(result);
                }

            } catch (error) {

                if (

                    !controller.signal.aborted &&

                    error.name !== "AbortError"

                ) {

                    console.error(
                        "Session status error:",
                        error
                    );

                    setSessionStatus(null);
                }

            } finally {

                if (!controller.signal.aborted) {

                    timer = setTimeout(
                        loadStatus,
                        3000
                    );
                }
            }
        }


        loadStatus();


        return () => {

            controller.abort();

            clearTimeout(timer);
        };

    }, []);


    // ======================================
    // LOAD SAVED SESSION HISTORY
    // ======================================

    useEffect(() => {

        const controller = new AbortController();

        let timer;


        async function loadSessions() {

            try {

                const result = await getSessions(

                    controller.signal
                );

                if (!controller.signal.aborted) {

                    setSessions(

                        result.sessions || []
                    );
                }

            } catch (error) {

                if (

                    !controller.signal.aborted &&

                    error.name !== "AbortError"

                ) {

                    console.error(
                        "Session history error:",
                        error
                    );
                }

            } finally {

                if (!controller.signal.aborted) {

                    timer = setTimeout(
                        loadSessions,
                        8000
                    );
                }
            }
        }


        loadSessions();


        return () => {

            controller.abort();

            clearTimeout(timer);
        };

    }, []);


    // ======================================
    // RESET SESSION SPECIFIC DATA
    // ======================================

    useEffect(() => {

        setTimeline([]);

        setAttendance(null);

        setRecommendations([]);

        setApiError("");

    }, [viewingSessionId]);


    // ======================================
    // LOAD TIMELINE, ATTENDANCE AND INSIGHTS
    // ======================================

    useEffect(() => {

        if (!viewingSessionId) return;

        const controller = new AbortController();

        const signal = controller.signal;

        let timer;


        async function loadData() {

            try {

                const results = await Promise.allSettled([

                    getTimeline(
                        viewingSessionId,
                        signal
                    ),

                    getAttendance(
                        viewingSessionId,
                        signal
                    ),

                    getRecommendations(
                        viewingSessionId,
                        signal
                    )
                ]);


                if (signal.aborted) return;


                const [

                    historyResult,

                    attendanceResult,

                    recommendationsResult

                ] = results;


                const errors = [];


                if (historyResult.status === "fulfilled") {

                    const history = historyResult.value;

                    setTimeline(

                        history.timeline ||

                        history.analytics ||

                        []
                    );

                } else {

                    errors.push(

                        "Timeline: "

                        + historyResult.reason.message
                    );
                }


                if (attendanceResult.status === "fulfilled") {

                    setAttendance(
                        attendanceResult.value
                    );

                } else {

                    errors.push(

                        "Attendance: "

                        + attendanceResult.reason.message
                    );
                }


                if (

                    recommendationsResult.status
                        === "fulfilled"

                ) {

                    setRecommendations(

                        recommendationsResult.value
                            .recommendations || []
                    );

                } else {

                    errors.push(

                        "Recommendations: "

                        + recommendationsResult.reason.message
                    );
                }


                setApiError(
                    errors.join(" | ")
                );

            } finally {

                if (!signal.aborted) {

                    timer = setTimeout(
                        loadData,
                        5000
                    );
                }
            }
        }


        loadData();


        return () => {

            controller.abort();

            clearTimeout(timer);
        };

    }, [viewingSessionId, latest?.fusion_id]);


    // ======================================
    // PREPARE GRAPH DATA
    // ======================================

    const chartData = mergeWindows(

        timeline,

        latest &&

        latest.session_id === viewingSessionId

            ? [latest]

            : []
    );


    const data =

        latest && latest.session_id === viewingSessionId

            ? latest

            : chartData[chartData.length - 1] || null;


    const displayRecommendations =

        recommendations.length > 0

            ? recommendations

            : data?.recommendations || [];


    const showAnalytics = [

        "Overview",

        "Live Session",

        "Analytics"

    ].includes(page);


    function changePage(name) {

        setPage(name);

        setMenuOpen(false);

        if (

            name === "Live Session" ||

            name === "Overview"

        ) {

            setSelectedSession("");
        }
    }


    // ======================================
    // DASHBOARD UI
    // ======================================

    return (

        <div className="dashboard">

            {menuOpen && (
                <button
                    type="button"
                    className="mobile-sidebar-backdrop"
                    aria-label="Close navigation menu"
                    onClick={() => setMenuOpen(false)}
                />
            )}



            {/* SIDEBAR */}

            {menuOpen && (

                <div

                    className="sidebar-overlay"

                    onClick={() => setMenuOpen(false)}

                />
            )}


            <aside className={

                `sidebar ${menuOpen ? "sidebar-open" : ""}`

            }>


                <div className="brand">

                    <div className="brand-icon">

                        <ScanFace size={28} />

                    </div>

                    <div>

                        <h3>MA System</h3>

                        <span>AI Classroom</span>

                    </div>

                </div>


                <p className="nav-heading">

                    WORKSPACE

                </p>


                <nav>

                    {NAVIGATION.map(item => (

                        <button

                            type="button"

                            key={item.name}

                            className={

                                `nav-item ${

                                    page === item.name

                                        ? "active"

                                        : ""

                                }`
                            }

                            onClick={() =>

                                changePage(item.name)
                            }

                        >

                            <item.icon size={20} />

                            <span>{item.name}</span>

                            {page === item.name && (

                                <ChevronRight size={16} />

                            )}

                        </button>

                    ))}

                </nav>


                <div className="sidebar-bottom">

                    <ShieldCheck size={22} />

                    <div>

                        <strong>Local AI System</strong>

                        <p>Offline-first architecture</p>

                    </div>

                </div>

            </aside>


            {/* MAIN CONTENT */}

            <main className="main-content">


                {/* TOPBAR */}

                <header className="topbar">

                    <div className="header-title">

                        <button

                            type="button"

                            className="menu-button"

                            onClick={() =>

                                setMenuOpen(!menuOpen)
                            }

                        >

                            <Menu size={24} />

                        </button>

                        <span>

                            Classroom Intelligence Platform

                        </span>

                    </div>


                    <div className={

                        `connection ${

                            connected

                                ? "online"

                                : "offline"

                        }`

                    }>

                        {connected

                            ? <Wifi size={16} />

                            : <WifiOff size={16} />

                        }

                        {connected

                            ? "Realtime Connected"

                            : "Realtime Offline"

                        }

                    </div>

                </header>


                <section className="content">


                    {/* PAGE HEADING */}

                    <div className="page-heading">

                        <div>

                            <p className="eyebrow">

                                MULTIMODAL AI PLATFORM

                            </p>

                            <h1>

                                {page === "Overview"

                                    ? "Classroom Overview"

                                    : page

                                }

                            </h1>

                            <p>

                                Multimodel Attandance System

                            </p>

                        </div>


                        <div className="session-badge">

                            <span className="status-dot" />

                            {selectedSession

                                ? "Historical Session"

                                : sessionStatus?.running

                                    ? "Session Running"

                                    : "Latest Saved Analytics"

                            }

                        </div>

                    </div>


                    {/* ERRORS */}

                    {connectionError && showAnalytics && (

                        <div className="notice">

                            Connection: {connectionError}

                        </div>

                    )}


                    {apiError && showAnalytics && (

                        <div className="notice">

                            API Error: {apiError}

                        </div>

                    )}


                    {/* LIVE SESSION CONTROLS AT TOP */}

                    {page === "Live Session" && (

                        <div className="panel">

                            <SessionControls />

                            <div className="info-row">

                                <span>Engine Status</span>

                                <strong>

                                    {sessionStatus?.stopping

                                        ? "Stopping"

                                        : sessionStatus?.running

                                            ? "Running"

                                            : sessionStatus

                                                ? "Standby"

                                                : "Unavailable"

                                    }

                                </strong>

                            </div>


                            <div className="info-row">

                                <span>Analysis Window</span>

                                <strong>

                                    {data?.window_id ?? "—"}

                                </strong>

                            </div>


                            <div className="info-row">

                                <span>Analysis Mode</span>

                                <strong>

                                    {data?.mode ?? "—"}

                                </strong>

                            </div>


                            <div className="info-row">

                                <span>Faces Observed</span>

                                <strong>

                                    {formatNumber(
                                        data?.observed_faces
                                    )}

                                </strong>

                            </div>

                        </div>

                    )}


                    {/* NO ANALYTICS MESSAGE */}

                    {showAnalytics && !data && (

                        <div className="notice">

                            {sessionStatus?.running

                                ? "Session is starting or collecting data. Analytics will appear after the first completed analysis window."

                                : "No analytics available. Open Live Session, select a classroom and subject, then start the session."

                            }

                            {page !== "Live Session" && (

                                <button

                                    type="button"

                                    className="dashboard-primary"

                                    onClick={() =>

                                        changePage("Live Session")
                                    }

                                >

                                    Open Live Session

                                </button>
                            )}

                        </div>

                    )}


                    {/* METRIC CARDS */}

                    {showAnalytics && (

                        <>

                            <div className="metrics-grid">

                                <MetricCard

                                    title="Students Present"

                                    value={formatNumber(

                                        data?.present_count
                                    )}

                                    subtitle="Recorded attendance count"

                                    icon={Users}

                                    color="blue"

                                />


                                <MetricCard

                                    title="Activity Index"

                                    value={formatNumber(

                                        data?.activity_score
                                    )}

                                    subtitle={

                                        data?.activity_level ||

                                        "Observable classroom activity"
                                    }

                                    icon={Activity}

                                    color="purple"

                                />


                                <MetricCard

                                    title="Speech Detected"

                                    value={formatNumber(

                                        data?.speech_ratio,

                                        "%"
                                    )}

                                    subtitle="Speech activity ratio"

                                    icon={Mic}

                                    color="green"

                                />


                                <MetricCard

                                    title="Noise Detected"

                                    value={formatNumber(

                                        data?.noise_ratio,

                                        "%"
                                    )}

                                    subtitle="Audio noise ratio"

                                    icon={AudioLines}

                                    color="orange"

                                />

                            </div>


                            {/* CHARTS */}

                            <div className="charts-grid">


                                {/* ACTIVITY CHART */}

                                <div className="panel">

                                    <div className="panel-heading">

                                        <div>

                                            <h3>Activity Timeline</h3>

                                            <p>Analysis windows</p>

                                        </div>

                                        <Activity size={22} />

                                    </div>


                                    <div className="chart-container">

                                        {chartData.length > 0 ? (

                                            <ResponsiveContainer

                                                width="100%"

                                                height="100%"

                                            >

                                                <AreaChart data={chartData}>

                                                    <defs>

                                                        <linearGradient

                                                            id="activityFill"

                                                            x1="0"

                                                            y1="0"

                                                            x2="0"

                                                            y2="1"

                                                        >

                                                            <stop

                                                                offset="0%"

                                                                stopColor="#6366f1"

                                                                stopOpacity={0.3}

                                                            />

                                                            <stop

                                                                offset="100%"

                                                                stopColor="#6366f1"

                                                                stopOpacity={0}

                                                            />

                                                        </linearGradient>

                                                    </defs>


                                                    <CartesianGrid

                                                        strokeDasharray="3 3"

                                                        vertical={false}

                                                    />

                                                    <XAxis dataKey="window_id" />

                                                    <YAxis domain={[0, 100]} />

                                                    <Tooltip />


                                                    <Area

                                                        type="monotone"

                                                        dataKey="activity_score"

                                                        name="Activity Index"

                                                        stroke="#6366f1"

                                                        strokeWidth={3}

                                                        fill="url(#activityFill)"

                                                        dot={{ r: 3 }}

                                                        connectNulls={false}

                                                    />

                                                </AreaChart>

                                            </ResponsiveContainer>

                                        ) : (

                                            <div className="empty-state">

                                                <Activity size={32} />

                                                No activity data available

                                            </div>
                                        )}

                                    </div>

                                </div>


                                {/* AUDIO CHART */}

                                <div className="panel">

                                    <div className="panel-heading">

                                        <div>

                                            <h3>Audio Analytics</h3>

                                            <p>Speech and noise patterns</p>

                                        </div>

                                        <AudioLines size={22} />

                                    </div>


                                    <div className="chart-container">

                                        {chartData.length > 0 ? (

                                            <ResponsiveContainer

                                                width="100%"

                                                height="100%"

                                            >

                                                <LineChart data={chartData}>

                                                    <CartesianGrid

                                                        strokeDasharray="3 3"

                                                        vertical={false}

                                                    />

                                                    <XAxis dataKey="window_id" />

                                                    <YAxis

                                                        domain={[0, 100]}

                                                        unit="%"

                                                    />

                                                    <Tooltip />

                                                    <Legend />


                                                    <Line

                                                        dataKey="speech_ratio"

                                                        name="Speech"

                                                        stroke="#10b981"

                                                        strokeWidth={3}

                                                        dot={{ r: 3 }}

                                                        connectNulls={false}

                                                    />


                                                    <Line

                                                        dataKey="noise_ratio"

                                                        name="Noise"

                                                        stroke="#f59e0b"

                                                        strokeWidth={3}

                                                        dot={{ r: 3 }}

                                                        connectNulls={false}

                                                    />

                                                </LineChart>

                                            </ResponsiveContainer>

                                        ) : (

                                            <div className="empty-state">

                                                <Mic size={32} />

                                                No audio data available

                                            </div>

                                        )}

                                    </div>

                                </div>

                            </div>

                        </>

                    )}


                    {/* STUDENT MANAGEMENT */}

                    {page === "Students" && (

                        <StudentManagement />

                    )}


                    {/* CLASSROOM MANAGEMENT */}

                    {page === "Classrooms" && (

                        <ClassroomManagement />

                    )}


                    {/* ATTENDANCE REVIEW */}

                    {page === "Attendance Review" && (

                        <AttendanceReview />

                    )}


                    {/* ATTENDANCE CORRECTION */}

                    {page === "Attendance Correction" && (

                        <AttendanceCorrection />

                    )}


                    {/* REPORTS */}

                    {page === "Reports" && (

                        <AttendanceReports role="teacher" />

                    )}


                    {/* AI ASSISTANT */}

                    {page === "AI Teaching Assistant" && (

                        <TeachingAssistant

                            key={

                                selectedSession ||

                                activeSessionId ||

                                "general"
                            }

                            sessionId={

                                selectedSession ||

                                activeSessionId ||

                                null
                            }

                        />

                    )}


                    {/* ATTENDANCE SUMMARY */}

                    {page === "Attendance" && (

                        <div className="panel">

                            <div className="panel-heading">

                                <div>

                                    <h3>Attendance Summary</h3>

                                    <p>Saved AI attendance observations</p>

                                </div>

                                <Users size={24} />

                            </div>


                            <div className="metrics-grid">

                                <MetricCard

                                    title="Total Records"

                                    value={

                                        attendance?.total_records ?? "—"
                                    }

                                    subtitle="Saved records"

                                    icon={Database}

                                    color="blue"

                                />


                                <MetricCard

                                    title="Present Students"

                                    value={

                                        attendance?.unique_present_students

                                            ?? "—"
                                    }

                                    subtitle="Unique recorded students"

                                    icon={Users}

                                    color="green"

                                />


                                <MetricCard

                                    title="Presence Duration"

                                    value={formatNumber(

                                        attendance?.total_presence_seconds,

                                        " s"
                                    )}

                                    subtitle="Recorded presence"

                                    icon={Clock}

                                    color="purple"

                                />

                            </div>


                            <p className="muted">

                                These are AI observations.

                                Use Attendance Review for official

                                teacher-verified academic records.

                            </p>


                            <button

                                type="button"

                                className="dashboard-primary"

                                onClick={() =>

                                    changePage("Attendance Review")
                                }

                            >

                                Open Attendance Review

                            </button>

                        </div>

                    )}


                    {/* AI INSIGHTS */}

                    {["Overview", "AI Insights", "Analytics"].includes(page) && (

                        <div className="panel">

                            <div className="panel-heading">

                                <div>

                                    <h3>AI Teaching Insights</h3>

                                    <p>Rule-based recommendations</p>

                                </div>

                                <BrainCircuit size={24} />

                            </div>


                            {displayRecommendations.length > 0 ? (

                                displayRecommendations.map((item, index) => (

                                    <div

                                        className="recommendation"

                                        key={index}

                                    >

                                        <BrainCircuit size={20} />

                                        <div>

                                            <strong>

                                                {item.type || "Insight"}

                                            </strong>

                                            <p>

                                                {item.message || String(item)}

                                            </p>

                                        </div>

                                    </div>

                                ))

                            ) : (

                                <div className="empty-state">

                                    <BrainCircuit size={32} />

                                    <p>

                                        No recommendations generated

                                        for this session yet.

                                    </p>

                                </div>

                            )}

                        </div>

                    )}


                    {/* SESSION HISTORY */}

                    {page === "Session History" && (

                        <div className="panel">

                            <div className="panel-heading">

                                <div>

                                    <h3>Previous Sessions</h3>

                                    <p>Stored classroom analysis</p>

                                </div>

                                <Clock size={23} />

                            </div>


                            {sessions.length === 0 && (

                                <div className="empty-state">

                                    <History size={30} />

                                    No saved sessions available.

                                </div>

                            )}


                            {sessions.map(session => {

                                const id =

                                    typeof session === "string"

                                        ? session

                                        : session.session_id;


                                if (!id) return null;


                                return (

                                    <button

                                        type="button"

                                        key={id}

                                        className="session-row"

                                        onClick={() => {

                                            setSelectedSession(id);

                                            setPage("Analytics");
                                        }}

                                    >

                                        <Database size={20} />

                                        <span>{id}</span>

                                        <ChevronRight size={18} />

                                    </button>
                                );
                            })}

                        </div>

                    )}


                    {/* SYSTEM INFORMATION */}

                    {page === "Overview" && (

                        <div className="panel system-panel">

                            <div className="panel-heading">

                                <div>

                                    <h3>AI System Information</h3>

                                    <p>Configured processing architecture</p>

                                </div>

                                <ShieldCheck size={24} />

                            </div>


                            <div className="system-grid">

                                {[

                                    ["Face Recognition", "DeepFace VGG-Face"],

                                    ["Face Detection", "MediaPipe BlazeFace"],

                                    ["Head Pose", "MediaPipe"],

                                    ["Audio Processing", "WebRTC VAD + Librosa"],

                                    ["Backend", "FastAPI"],

                                    ["Database", "SQLite"]

                                ].map(([label, value]) => (

                                    <div

                                        className="system-item"

                                        key={label}

                                    >

                                        <span>{label}</span>

                                        <strong>{value}</strong>

                                    </div>

                                ))}

                            </div>

                        </div>

                    )}


                    {/* FOOTER */}

                    <footer>

                        Multimodel Attandance System · v2.0

                        <p>

                            Activity index represents observable signals,

                            not actual attention or academic performance.

                        </p>

                    </footer>

                </section>

            </main>

        </div>
    );
}