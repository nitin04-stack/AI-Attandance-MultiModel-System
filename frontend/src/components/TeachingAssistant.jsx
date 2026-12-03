import "./TeachingAssistant.css";
import { useEffect, useRef, useState } from "react";

import {

    Bot,
    Send,
    Sparkles,
    RefreshCw,
    User,
    LoaderCircle,
    AlertCircle,
    ShieldCheck,
    Trash2

} from "lucide-react";


import {

    getTeachingStatus,

    askTeachingAssistant

} from "../services/api";


const QUICK_QUESTIONS = [

    "Summarize this classroom session.",

    "Suggest ways to improve classroom participation.",

    "Explain the available classroom observations.",

    "Suggest three interactive teaching activities."
];


export default function TeachingAssistant({

    sessionId = null

}) {

    const [status, setStatus] =
        useState(null);

    const [question, setQuestion] =
        useState("");

    const [messages, setMessages] =
        useState([]);

    const [loading, setLoading] =
        useState(false);

    const [checking, setChecking] =
        useState(true);

    const [error, setError] =
        useState("");

    const [refreshKey, setRefreshKey] =
        useState(0);


    const chatEndRef = useRef(null);

    const requestLock = useRef(false);


    // ======================================
    // CHECK AI MODEL STATUS
    // ======================================

    useEffect(() => {

        const controller =
            new AbortController();

        let disposed = false;


        async function checkStatus() {

            setChecking(true);

            setError("");

            try {

                const result =
                    await getTeachingStatus(
                        controller.signal
                    );

                if (!disposed) {

                    setStatus(result);
                }

            } catch (err) {

                if (
                    !disposed &&
                    err.name !== "AbortError"
                ) {

                    setStatus(null);

                    setError(err.message);
                }

            } finally {

                if (!disposed) {

                    setChecking(false);
                }
            }
        }


        checkStatus();


        return () => {

            disposed = true;

            controller.abort();
        };

    }, [refreshKey]);


    // ======================================
    // CHAT AUTO SCROLL
    // ======================================

    useEffect(() => {

        chatEndRef.current?.scrollIntoView({

            behavior: "smooth",

            block: "nearest"
        });

    }, [messages, loading]);


    const modelReady = Boolean(

        status?.ollama_running &&

        status?.model_available
    );


    // ======================================
    // SEND QUESTION
    // ======================================

    async function sendQuestion(value) {

        const text = value.trim();

        if (
            !text ||
            requestLock.current ||
            !modelReady ||
            checking
        ) {

            return;
        }

        requestLock.current = true;

        setError("");

        setQuestion("");

        setLoading(true);


        setMessages(previous => [

            ...previous,

            {
                role: "user",
                content: text
            }
        ]);


        try {

            const result =
                await askTeachingAssistant(

                    text,

                    sessionId
                );


            setMessages(previous => [

                ...previous,

                {

                    role: "assistant",

                    content: result.answer,

                    dataAvailable:
                        result.data_available,

                    analyzedWindows:
                        result.analyzed_windows
                }
            ]);

        } catch (err) {

            setError(err.message);

        } finally {

            requestLock.current = false;

            setLoading(false);
        }
    }


    function handleSubmit(event) {

        event.preventDefault();

        sendQuestion(question);
    }


    // ======================================
    // ASSISTANT UI
    // ======================================

    return (

        <div className="ta-container">

            {/* ASSISTANT HEADER */}

            <div className="ta-header">

                <div className="ta-brand">

                    <div className="ta-logo">

                        <Bot size={30} />

                    </div>

                    <div>

                        <h2>AI Teaching Assistant</h2>

                        <p>

                            Local classroom intelligence

                        </p>

                    </div>

                </div>


                <div className="ta-header-actions">

                    <button

                        type="button"

                        title="Clear conversation"

                        aria-label="Clear conversation"

                        disabled={loading}

                        onClick={() => {

                            setMessages([]);

                            setError("");
                        }}

                    >

                        <Trash2 size={19} />

                    </button>


                    <button

                        type="button"

                        title="Refresh AI status"

                        aria-label="Refresh AI status"

                        disabled={checking || loading}

                        onClick={() =>

                            setRefreshKey(
                                previous => previous + 1
                            )
                        }

                    >

                        <RefreshCw

                            size={19}

                            className={
                                checking ? "auth-spinner" : ""
                            }

                        />

                    </button>

                </div>

            </div>


            {/* MODEL STATUS */}

            <div className="ta-status-bar">

                <span className={

                    modelReady

                        ? "ta-status-online"

                        : "ta-status-offline"
                }>

                    {checking

                        ? "Checking AI..."

                        : modelReady

                            ? "AI Online"

                            : "AI Offline"
                    }

                </span>


                <span>

                    {status?.model || "Local model"}

                </span>


                <span>

                    {sessionId

                        ? `Session: ${sessionId}`

                        : "General Teaching Mode"
                    }

                </span>

            </div>


            {/* OFFLINE INSTRUCTIONS */}

            {!checking && !modelReady && (

                <div className="ta-warning">

                    <AlertCircle size={21} />

                    <div>

                        <strong>

                            Local AI model is unavailable.

                        </strong>

                        <p>

                            Start Ollama and ensure
                            qwen2.5:1.5b is installed.

                        </p>

                    </div>

                </div>
            )}


            {/* CONVERSATION AREA */}

            <div className="ta-chat">


                {messages.length === 0 && (

                    <div className="ta-welcome">

                        <Sparkles size={45} />

                        <h2>

                            How can I help you teach today?

                        </h2>

                        <p>

                            Ask about classroom observations,
                            teaching strategies, session
                            summaries or learning activities.

                        </p>


                        <div className="ta-quick-grid">

                            {QUICK_QUESTIONS.map(

                                item => (

                                    <button

                                        key={item}

                                        type="button"

                                        disabled={
                                            !modelReady ||
                                            loading ||
                                            checking
                                        }

                                        onClick={() =>
                                            sendQuestion(item)
                                        }

                                    >

                                        <Sparkles size={17} />

                                        {item}

                                    </button>
                                )
                            )}

                        </div>

                    </div>
                )}


                {/* MESSAGES */}

                {messages.map((message, index) => (

                    <div

                        key={index}

                        className={

                            `ta-message ta-message-${message.role}`
                        }

                    >

                        <div className="ta-avatar">

                            {message.role === "assistant"

                                ? <Bot size={21} />

                                : <User size={21} />
                            }

                        </div>


                        <div className="ta-message-content">

                            <strong>

                                {message.role === "assistant"

                                    ? "AI Teaching Assistant"

                                    : "You"
                                }

                            </strong>


                            <div className="ta-message-text">

                                {message.content}

                            </div>


                            {message.role === "assistant" && (

                                <small>

                                    {message.dataAvailable

                                        ? `Based on ${message.analyzedWindows} recorded windows`

                                        : "General teaching guidance"
                                    }

                                </small>
                            )}

                        </div>

                    </div>
                ))}


                {/* GENERATING RESPONSE */}

                {loading && (

                    <div className="ta-thinking">

                        <LoaderCircle

                            size={22}

                            className="auth-spinner"

                        />

                        Generating teaching recommendations...

                    </div>
                )}


                <div ref={chatEndRef} />

            </div>


            {/* ERROR MESSAGE */}

            {error && (

                <div className="ta-warning">

                    <AlertCircle size={20} />

                    {error}

                </div>
            )}


            {/* QUESTION INPUT */}

            <form

                className="ta-input-form"

                onSubmit={handleSubmit}

            >

                <textarea

                    value={question}

                    placeholder="Ask your AI Teaching Assistant..."

                    onChange={event =>

                        setQuestion(event.target.value)
                    }

                    maxLength={1500}

                    rows={2}

                    disabled={loading || !modelReady}

                    onKeyDown={event => {

                        if (
                            event.key === "Enter" &&
                            !event.shiftKey &&
                            !event.nativeEvent.isComposing
                        ) {

                            event.preventDefault();

                            sendQuestion(question);
                        }
                    }}

                />


                <button

                    type="submit"

                    disabled={

                        loading ||

                        checking ||

                        !modelReady ||

                        !question.trim()
                    }

                >

                    {loading

                        ? <LoaderCircle

                            size={22}

                            className="auth-spinner"

                          />

                        : <Send size={22} />
                    }

                </button>

            </form>


            {/* PRIVACY NOTE */}

            <div className="ta-privacy">

                <ShieldCheck size={17} />

                Local AI · Aggregate classroom data ·
                Review suggestions before applying them.

            </div>

        </div>
    );
}