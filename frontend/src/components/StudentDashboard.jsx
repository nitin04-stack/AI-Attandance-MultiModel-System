import { useEffect, useState } from "react";

import {
    GraduationCap,
    LogOut,
    User,
    ClipboardCheck,
    BarChart3,
    Mail,
    Hash,
    Building2,
    AlertCircle,
    LoaderCircle,
    FileDown
} from "lucide-react";

import {
    getStudentProfile
} from "../services/api";

import StudentAnalytics from "./StudentAnalytics";

import VerifiedAttendance from "./VerifiedAttendance";

import "../auth.css";
import AttendanceReports from "./AttendanceReports";

export default function StudentDashboard({

    user,

    onLogout

}) {

    const [activeTab, setActiveTab] =
        useState("attendance");

    const [profile, setProfile] =
        useState(null);

    const [loading, setLoading] =
        useState(true);

    const [error, setError] =
        useState("");


    // ======================================
    // LOAD PERSONAL PROFILE
    // ======================================

    useEffect(() => {

        const controller =
            new AbortController();

        let disposed = false;


        async function loadProfile() {

            try {

                const result =
                    await getStudentProfile(
                        controller.signal
                    );

                if (!disposed) {

                    setProfile(
                        result.profile || result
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


        loadProfile();


        return () => {

            disposed = true;

            controller.abort();
        };

    }, []);


    const tabs = [

        {
            id: "attendance",

            label: "My Attendance",

            Icon: ClipboardCheck
        },

        {
            id: "analytics",

            label: "AI Observations",

            Icon: BarChart3
        },

        {
            id: "reports",
            label: "My Reports",
            Icon: FileDown
        },

        {
            id: "profile",

            label: "My Profile",

            Icon: User
        }
    ];


    // ======================================
    // STUDENT DASHBOARD
    // ======================================

    return (

        <div className="vs-dashboard">


            {/* TOP NAVIGATION */}

            <header className="vs-header">

                <div className="vs-brand">

                    <div className="vs-logo">

                        <GraduationCap size={34} />

                    </div>

                    <div>

                        <h2>

                            Multimodel Attandance System

                        </h2>

                        <p>Student Portal</p>

                    </div>

                </div>


                <button

                    type="button"

                    className="vs-logout"

                    onClick={onLogout}

                >

                    <LogOut size={18} />

                    Logout

                </button>

            </header>


            {/* MAIN CONTENT */}

            <main className="vs-main">


                {/* WELCOME BANNER */}

                <div className="vs-welcome">

                    <GraduationCap size={48} />

                    <div>

                        <h1>

                            Welcome, {

                                profile?.name ||

                                user?.full_name ||

                                "Student"
                            }

                        </h1>

                        <p>

                            View your verified attendance,
                            academic records and
                            classroom presence history.

                        </p>

                    </div>

                </div>


                {/* DASHBOARD TABS */}

                <nav className="vs-tabs">

                    {tabs.map(tab => (

                        <button

                            key={tab.id}

                            type="button"

                            className={

                                activeTab === tab.id

                                    ? "vs-tab vs-tab-active"

                                    : "vs-tab"
                            }

                            aria-pressed={
                                activeTab === tab.id
                            }

                            onClick={() =>

                                setActiveTab(tab.id)
                            }

                        >

                            <tab.Icon size={19} />

                            {tab.label}

                        </button>

                    ))}

                </nav>


                {/* VERIFIED ATTENDANCE */}

                {activeTab === "attendance" && (

                    <VerifiedAttendance />

                )}

                {activeTab === "reports" && (

                    <AttendanceReports role="student" />

                )}


                {/* ORIGINAL AI ANALYTICS */}

                {activeTab === "analytics" && (

                    <>

                        <div className="vs-observation-note">

                            <AlertCircle size={21} />

                            These are raw AI-recorded
                            presence observations.

                            Official attendance is available
                            under My Attendance.

                        </div>

                        <StudentAnalytics />

                    </>

                )}


                {/* STUDENT PROFILE */}

                {activeTab === "profile" && (

                    <div className="vs-profile">

                        <h2>

                            <User size={25} />

                            My Profile

                        </h2>


                        {loading && (

                            <div className="va-empty">

                                <LoaderCircle

                                    size={32}

                                    className="auth-spinner"

                                />

                                Loading profile...

                            </div>

                        )}


                        {error && (

                            <div className="va-error">

                                <AlertCircle size={20} />

                                {error}

                            </div>

                        )}


                        {!loading &&
                            !error &&
                            profile && (

                            <div className="vs-profile-grid">


                                <div>

                                    <User size={23} />

                                    <span>

                                        <small>

                                            Full Name

                                        </small>

                                        <strong>

                                            {profile.name}

                                        </strong>

                                    </span>

                                </div>


                                <div>

                                    <Hash size={23} />

                                    <span>

                                        <small>

                                            Roll Number

                                        </small>

                                        <strong>

                                            {profile.roll_no}

                                        </strong>

                                    </span>

                                </div>


                                <div>

                                    <Building2 size={23} />

                                    <span>

                                        <small>

                                            Department

                                        </small>

                                        <strong>

                                            {profile.department}

                                        </strong>

                                    </span>

                                </div>


                                <div>

                                    <Mail size={23} />

                                    <span>

                                        <small>

                                            Account Username

                                        </small>

                                        <strong>

                                            {user?.username ||
                                                profile.username ||
                                                "N/A"}

                                        </strong>

                                    </span>

                                </div>

                            </div>

                        )}

                    </div>

                )}

            </main>


            {/* FOOTER */}

            <footer className="vs-footer">

                Multimodel Attandance System

                {" · "}

                Secure Student Portal

            </footer>

        </div>
    );
}