import { useState } from "react";

import {
    ScanFace,
    User,
    Lock,
    Eye,
    EyeOff,
    ShieldCheck,
    LogIn,
    UserPlus,
    AlertCircle,
    LoaderCircle,
    GraduationCap,
    KeyRound,
    IdCard
} from "lucide-react";

import {
    loginUser,
    signupUser
} from "../services/api";


const initialForm = {
    full_name: "",
    username: "",
    password: "",
    confirm_password: "",
    reference_id: "",
    invitation_code: ""
};


export default function Login({ onLogin }) {

    const [mode, setMode] = useState("login");

    const [role, setRole] = useState("student");

    const [showPassword, setShowPassword] =
        useState(false);

    const [loading, setLoading] = useState(false);

    const [error, setError] = useState("");

    const [form, setForm] = useState(initialForm);

    const isSignup = mode === "signup";

    const isStudent = role === "student";


    // ==========================================
    // HANDLE INPUT
    // ==========================================

    function handleChange(event) {

        const { name, value } = event.target;

        setForm(previous => ({
            ...previous,
            [name]: value
        }));
    }


    // ==========================================
    // SWITCH LOGIN / SIGNUP
    // ==========================================

    function switchMode(nextMode) {

        setMode(nextMode);

        setError("");

        setShowPassword(false);

        setForm({ ...initialForm });
    }


    // ==========================================
    // SWITCH ACCOUNT ROLE
    // ==========================================

    function switchRole(nextRole) {

        setRole(nextRole);

        setForm(previous => ({
            ...previous,
            reference_id: "",
            invitation_code: ""
        }));

        setError("");
    }


    // ==========================================
    // LOGIN / SIGNUP
    // ==========================================

    async function handleSubmit(event) {

        event.preventDefault();

        if (loading) return;

        setError("");

        if (isSignup) {

            if (form.password.length < 10) {

                setError(
                    "Password must contain at least 10 characters"
                );

                return;
            }

            if (
                form.password !== form.confirm_password
            ) {

                setError("Passwords do not match");

                return;
            }

            if (
                isStudent &&
                !form.invitation_code.trim()
            ) {

                setError(
                    "Student invitation code is required"
                );

                return;
            }
        }

        setLoading(true);

        try {

            let result;

            if (isSignup) {

                const details = {

                    full_name: form.full_name.trim(),

                    username: form.username.trim(),

                    password: form.password,

                    role: role,

                    reference_id: form.reference_id.trim()
                };


                // Invitation only for students

                if (isStudent) {

                    details.invitation_code =
                        form.invitation_code.trim();
                }

                result = await signupUser(details);

            } else {

                result = await loginUser(

                    form.username.trim(),

                    form.password
                );
            }

            setForm({ ...initialForm });

            onLogin(result.user);

        } catch (err) {

            setError(

                err.message === "Failed to fetch"

                    ? "Unable to connect to backend server"

                    : err.message
            );

        } finally {

            setLoading(false);
        }
    }


    // ==========================================
    // LOGIN / SIGNUP PAGE
    // ==========================================

    return (

        <div className="auth-page">

            <div className={
                `auth-container ${isSignup ? "signup-container" : ""}`
            }>

                <div className="auth-brand">

                    <div className="auth-logo">

                        <ScanFace size={38} />

                    </div>

                    <h1>
                        Multimodel Attandance System
                    </h1>

                    <p>
                        Intelligent Classroom Management
                    </p>

                </div>


                <div className="auth-card">

                    {/* LOGIN AND SIGNUP TABS */}

                    <div className="auth-tabs">

                        <button
                            type="button"
                            disabled={loading}
                            className={!isSignup ? "active" : ""}
                            onClick={() => switchMode("login")}
                        >

                            <LogIn size={18} />

                            Login

                        </button>

                        <button
                            type="button"
                            disabled={loading}
                            className={isSignup ? "active" : ""}
                            onClick={() => switchMode("signup")}
                        >

                            <UserPlus size={18} />

                            Sign Up

                        </button>

                    </div>


                    <h2>
                        {isSignup
                            ? "Create Account"
                            : "Welcome Back"}
                    </h2>

                    <p className="auth-description">

                        {!isSignup

                            ? "Sign in to access your dashboard"

                            : isStudent

                                ? "Register using your student invitation"

                                : "Create your teacher account"
                        }

                    </p>


                    <form
                        className="auth-form"
                        onSubmit={handleSubmit}
                    >

                        {/* SIGNUP FIELDS */}

                        {isSignup && (

                            <>

                                {/* ACCOUNT ROLE */}

                                <div className="auth-group">

                                    <label>Register As</label>

                                    <div className="role-selection">

                                        <button

                                            type="button"

                                            disabled={loading}

                                            className={
                                                isStudent
                                                    ? "role-card selected"
                                                    : "role-card"
                                            }

                                            onClick={() =>
                                                switchRole("student")
                                            }

                                        >

                                            <GraduationCap size={27} />

                                            <strong>Student</strong>

                                        </button>


                                        <button

                                            type="button"

                                            disabled={loading}

                                            className={
                                                !isStudent
                                                    ? "role-card selected"
                                                    : "role-card"
                                            }

                                            onClick={() =>
                                                switchRole("teacher")
                                            }

                                        >

                                            <ShieldCheck size={27} />

                                            <strong>Teacher</strong>

                                        </button>

                                    </div>

                                </div>


                                {/* FULL NAME */}

                                <div className="auth-group">

                                    <label htmlFor="full_name">

                                        Full Name

                                    </label>

                                    <div className="auth-input">

                                        <User size={20} />

                                        <input

                                            id="full_name"

                                            name="full_name"

                                            value={form.full_name}

                                            placeholder="Enter full name"

                                            onChange={handleChange}

                                            minLength={2}

                                            maxLength={100}

                                            disabled={loading}

                                            required

                                        />

                                    </div>

                                </div>


                                {/* ROLL NUMBER / EMPLOYEE ID */}

                                <div className="auth-group">

                                    <label htmlFor="reference_id">

                                        {isStudent
                                            ? "Roll Number"
                                            : "Employee ID"}

                                    </label>

                                    <div className="auth-input">

                                        <IdCard size={20} />

                                        <input

                                            id="reference_id"

                                            name="reference_id"

                                            value={form.reference_id}

                                            placeholder={
                                                isStudent
                                                    ? "Enter registered roll number"
                                                    : "Enter employee ID"
                                            }

                                            onChange={handleChange}

                                            maxLength={100}

                                            disabled={loading}

                                            required

                                        />

                                    </div>

                                </div>


                                {/* STUDENT INVITATION ONLY */}

                                {isStudent && (

                                    <div className="auth-group">

                                        <label htmlFor="invitation_code">

                                            Invitation Code

                                        </label>

                                        <div className="auth-input">

                                            <KeyRound size={20} />

                                            <input

                                                id="invitation_code"

                                                type="password"

                                                name="invitation_code"

                                                value={form.invitation_code}

                                                placeholder="Enter student invitation code"

                                                autoComplete="off"

                                                onChange={handleChange}

                                                maxLength={128}

                                                disabled={loading}

                                                required

                                            />

                                        </div>

                                        <small className="auth-hint">

                                            Get your invitation code
                                            from your teacher.

                                        </small>

                                    </div>
                                )}

                            </>
                        )}


                        {/* USERNAME */}

                        <div className="auth-group">

                            <label htmlFor="username">

                                Username

                            </label>

                            <div className="auth-input">

                                <User size={20} />

                                <input

                                    id="username"

                                    name="username"

                                    value={form.username}

                                    placeholder="Enter username"

                                    autoComplete="username"

                                    onChange={handleChange}

                                    minLength={isSignup ? 3 : 1}

                                    maxLength={100}

                                    disabled={loading}

                                    required

                                />

                            </div>

                        </div>


                        {/* PASSWORD */}

                        <div className="auth-group">

                            <label htmlFor="password">

                                Password

                            </label>

                            <div className="auth-input">

                                <Lock size={20} />

                                <input

                                    id="password"

                                    name="password"

                                    type={
                                        showPassword
                                            ? "text"
                                            : "password"
                                    }

                                    value={form.password}

                                    placeholder="Enter password"

                                    autoComplete={
                                        isSignup
                                            ? "new-password"
                                            : "current-password"
                                    }

                                    onChange={handleChange}

                                    minLength={isSignup ? 10 : 1}

                                    maxLength={128}

                                    disabled={loading}

                                    required

                                />

                                <button

                                    type="button"

                                    className="password-toggle"

                                    aria-label={
                                        showPassword
                                            ? "Hide password"
                                            : "Show password"
                                    }

                                    onClick={() =>
                                        setShowPassword(
                                            previous => !previous
                                        )
                                    }

                                >

                                    {showPassword

                                        ? <EyeOff size={19} />

                                        : <Eye size={19} />
                                    }

                                </button>

                            </div>

                            {isSignup && (

                                <small className="auth-hint">

                                    Minimum 10 characters

                                </small>
                            )}

                        </div>


                        {/* CONFIRM PASSWORD */}

                        {isSignup && (

                            <div className="auth-group">

                                <label htmlFor="confirm_password">

                                    Confirm Password

                                </label>

                                <div className="auth-input">

                                    <Lock size={20} />

                                    <input

                                        id="confirm_password"

                                        name="confirm_password"

                                        type={
                                            showPassword
                                                ? "text"
                                                : "password"
                                        }

                                        value={form.confirm_password}

                                        placeholder="Confirm password"

                                        autoComplete="new-password"

                                        onChange={handleChange}

                                        minLength={10}

                                        maxLength={128}

                                        disabled={loading}

                                        required

                                    />

                                </div>

                            </div>
                        )}


                        {/* ERROR MESSAGE */}

                        {error && (

                            <div className="auth-error">

                                <AlertCircle size={18} />

                                <span>{error}</span>

                            </div>
                        )}


                        {/* SUBMIT BUTTON */}

                        <button

                            type="submit"

                            className="auth-submit"

                            disabled={loading}

                        >

                            {loading

                                ? <LoaderCircle
                                    size={20}
                                    className="auth-spinner"
                                  />

                                : isSignup

                                    ? <UserPlus size={20} />

                                    : <LogIn size={20} />
                            }

                            {loading

                                ? isSignup
                                    ? "Creating Account..."
                                    : "Signing In..."

                                : isSignup
                                    ? "Create Account"
                                    : "Sign In"
                            }

                        </button>

                    </form>


                    {/* SWITCH LOGIN / SIGNUP */}

                    <div className="auth-switch">

                        <span>

                            {isSignup

                                ? "Already have an account?"

                                : "Don't have an account?"
                            }

                        </span>

                        <button

                            type="button"

                            disabled={loading}

                            onClick={() =>

                                switchMode(
                                    isSignup
                                        ? "login"
                                        : "signup"
                                )
                            }

                        >

                            {isSignup ? "Login" : "Sign Up"}

                        </button>

                    </div>


                    <div className="auth-security">

                        <ShieldCheck size={18} />

                        <span>

                            Local account authentication

                        </span>

                    </div>

                </div>


                <p className="auth-footer">

                    Offline AI · Computer Vision · Classroom Analytics

                </p>

            </div>

        </div>
    );
}