import { useEffect, useState } from "react";

import {
    LogOut,
    ShieldCheck
} from "lucide-react";

import App from "./App";

import Login from "./components/Login";

import StudentDashboard from
    "./components/StudentDashboard";

import {
    getCurrentUser,
    logoutUser
} from "./services/api";

import "./auth.css";


export default function AuthGate() {

    const [user, setUser] = useState(null);


    // ==========================================
    // LOGIN
    // ==========================================

    function handleLogin(userData) {

        setUser(userData);
    }


    // ==========================================
    // LOGOUT
    // ==========================================

    function handleLogout() {

        logoutUser();

        setUser(null);
    }


    // ==========================================
    // CHECK AUTHENTICATION PERIODICALLY
    // ==========================================

    useEffect(() => {

        if (!user) return;

        let disposed = false;

        const controller = new AbortController();

        const interval = setInterval(async () => {

            try {

                const profile =
                    await getCurrentUser(
                        controller.signal
                    );

                if (!disposed) {

                    setUser(previous => {

                        if (!previous) return null;

                        if (
                            previous.role !== profile.role ||
                            previous.user_id !== profile.user_id
                        ) {

                            logoutUser();

                            return null;
                        }

                        return previous;
                    });
                }

            } catch (error) {

                if (!disposed) {

                    logoutUser();

                    setUser(null);
                }
            }

        }, 30000);


        return () => {

            disposed = true;

            clearInterval(interval);

            controller.abort();
        };

    }, [user]);


    // ==========================================
    // LOGIN PAGE
    // ==========================================

    if (!user) {

        return (

            <Login onLogin={handleLogin} />

        );
    }


    // ==========================================
    // TEACHER DASHBOARD
    // ==========================================

    if (user.role === "teacher") {

        return (

            <>

                <App />

                <div className="teacher-account">

                    <ShieldCheck size={20} />

                    <div className="teacher-account-info">

                        <strong>{user.full_name}</strong>

                        <span>Teacher Account</span>

                    </div>

                    <button

                        className="teacher-logout"

                        onClick={handleLogout}

                        title="Logout"

                    >

                        <LogOut size={18} />

                        Logout

                    </button>

                </div>

            </>
        );
    }


    // ==========================================
    // STUDENT DASHBOARD
    // ==========================================

    if (user.role === "student") {

        return (

            <StudentDashboard

                user={user}

                onLogout={handleLogout}

            />
        );
    }


    // ==========================================
    // INVALID ROLE
    // ==========================================

    return (

        <div className="auth-page">

            <div className="auth-card">

                <h2>Access Denied</h2>

                <p>Invalid account role.</p>

                <button

                    className="auth-submit"

                    onClick={handleLogout}

                >

                    Return to Login

                </button>

            </div>

        </div>
    );
}