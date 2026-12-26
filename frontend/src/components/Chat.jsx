import {useEffect, useRef, useState} from "react";

import {streamChat} from "../services/stream";
import Icon from "./Icon";
import Markdown from "./Markdown";
import ToolTrace from "./ToolTrace";

const toolLabels = {
    search_restaurants: "Finding matching restaurants",
    get_menu: "Checking menus",
    add_to_cart: "Updating your cart",
    view_cart: "Reviewing your cart",
    preview_order: "Preparing a checkout preview",
    place_order: "Placing your order",
    track_order: "Checking order status",
    cancel_order: "Updating order status"
};

function Avatar({assistant}) {
    return assistant ? (
        <span className="avatar assistant-avatar" aria-label="Genie">
            <Icon name="sparkle" size={18} />
        </span>
    ) : (
        <span className="avatar user-avatar" aria-hidden="true">
            <Icon name="user" size={17} />
        </span>
    );
}

const prompts = [
    {
        title: "A comforting lunch",
        detail: "Help me find something warm and filling",
        icon: "utensils",
        prompt: "Help me find a comforting lunch."
    },
    {
        title: "Keep it light",
        detail: "Find a lighter meal that fits my preferences",
        icon: "leaf",
        prompt: "Find me a light meal that fits my food preferences."
    },
    {
        title: "Something spicy",
        detail: "Show me a few options with a little heat",
        icon: "sparkles",
        prompt: "I'd like something spicy. What are a few options?"
    }
];

export default function Chat({token, onCartChange, onPreview, profile}) {
    const [messages, setMessages] = useState([]);
    const [input, setInput] = useState("");
    const [conversationId, setConversationId] = useState(null);
    const [loading, setLoading] = useState(false);
    const [activity, setActivity] = useState("");
    const [error, setError] = useState("");
    const bottomRef = useRef(null);
    const abortRef = useRef(null);
    const inputRef = useRef(null);

    useEffect(() => {
        bottomRef.current?.scrollIntoView({
            behavior: "smooth",
            block: "end"
        });
    }, [messages, activity]);

    useEffect(() => () => abortRef.current?.abort(), []);

    function updateMessage(id, updater) {
        setMessages((old) => old.map((message) => (
            message.id === id ? updater(message) : message
        )));
    }

    function completeTool(messageId, event) {
        updateMessage(messageId, (message) => {
            const tools = [...message.tools];
            for (let index = tools.length - 1; index >= 0; index -= 1) {
                if (tools[index].name === event.name && tools[index].status === "running") {
                    tools[index] = {
                        ...tools[index],
                        status: event.success ? "success" : "failed",
                        duration_ms: event.duration_ms
                    };
                    break;
                }
            }
            return {...message, tools};
        });
    }

    async function sendMessage(event, promptText) {
        event?.preventDefault();
        const text = (promptText ?? input).trim();
        if (!text || loading) {
            return;
        }

        const userId = crypto.randomUUID();
        const assistantId = crypto.randomUUID();
        setMessages((old) => [
            ...old,
            {id: userId, role: "user", text},
            {id: assistantId, role: "assistant", text: "", tools: []}
        ]);
        setInput("");
        setLoading(true);
        setActivity("Genie is thinking");
        setError("");

        const controller = new AbortController();
        abortRef.current = controller;

        try {
            await streamChat(
                token,
                text,
                conversationId,
                (streamEvent) => {
                    if (streamEvent.type === "conversation") {
                        setConversationId(streamEvent.conversation_id);
                    }

                    if (streamEvent.type === "thinking") {
                        setActivity("Genie is thinking");
                    }

                    if (streamEvent.type === "tool_start") {
                        setActivity(toolLabels[streamEvent.name] || "Checking that for you");
                        updateMessage(assistantId, (message) => ({
                            ...message,
                            tools: [
                                ...message.tools,
                                {
                                    name: streamEvent.name,
                                    status: "running",
                                    arguments: streamEvent.arguments
                                }
                            ]
                        }));
                    }

                    if (streamEvent.type === "tool_end") {
                        completeTool(assistantId, streamEvent);
                        if (["add_to_cart", "place_order", "cancel_order"].includes(streamEvent.name)) {
                            onCartChange();
                        }
                    }

                    if (streamEvent.type === "message") {
                        setActivity("");
                        updateMessage(assistantId, (message) => ({
                            ...message,
                            text: streamEvent.text
                        }));
                    }

                    if (streamEvent.type === "text_delta") {
                        updateMessage(assistantId, (message) => ({
                            ...message,
                            text: message.text + streamEvent.text
                        }));
                    }

                    if (streamEvent.type === "checkout_preview") {
                        onPreview(streamEvent.data);
                    }

                    if (streamEvent.type === "metrics") {
                        updateMessage(assistantId, (message) => ({
                            ...message,
                            metrics: streamEvent
                        }));
                    }

                    if (streamEvent.type === "error") {
                        setError(streamEvent.message);
                    }
                },
                controller.signal
            );
        } catch (requestError) {
            if (requestError.name !== "AbortError") {
                setError(requestError.message);
            }
        } finally {
            setLoading(false);
            setActivity("");
            onCartChange();
            inputRef.current?.focus();
        }
    }

    const city = profile?.city || "your city";

    return (
        <section className="chat-section" aria-label="Chat with Genie">
            <div className="chat-scroll-area">
                {!messages.length ? (
                    <div className="welcome-screen">
                        <div className="welcome-orbit" aria-hidden="true">
                            <span className="orbit-dot orbit-dot-one" />
                            <span className="orbit-dot orbit-dot-two" />
                            <span className="orbit-plate"><Icon name="utensils" size={28} /></span>
                        </div>
                        <span className="welcome-badge">
                            <Icon name="sparkle" size={14} />
                            YOUR AI FOOD CONCIERGE
                        </span>
                        <h2>What sounds <span>good?</span></h2>
                        <p className="welcome-copy">
                            Tell me what you’re craving. I’ll find real options around {city} that
                            respect the preferences on your profile.
                        </p>
                        <div className="prompt-grid" aria-label="Suggested prompts">
                            {prompts.map((prompt) => (
                                <button
                                    className="prompt-card"
                                    key={prompt.title}
                                    onClick={() => sendMessage(null, prompt.prompt)}
                                    type="button"
                                >
                                    <span className="prompt-icon"><Icon name={prompt.icon} size={18} /></span>
                                    <span className="prompt-copy">
                                        <strong>{prompt.title}</strong>
                                        <small>{prompt.detail}</small>
                                    </span>
                                    <span className="prompt-arrow" aria-hidden="true">↗</span>
                                </button>
                            ))}
                        </div>
                        <p className="welcome-safety">
                            <Icon name="shield" size={14} />
                            Your saved dietary and allergen preferences stay in the loop.
                        </p>
                    </div>
                ) : (
                    <div className="message-list">
                        <div className="conversation-date">
                            <span />
                            Your conversation with Genie
                            <span />
                        </div>
                        {messages.map((message) => {
                            const assistant = message.role === "assistant";
                            return (
                                <article
                                    className={`message-row${assistant ? " assistant-row" : " user-row"}`}
                                    key={message.id}
                                >
                                    {assistant && <Avatar assistant />}
                                    <div className={`message-column${assistant ? "" : " user-message-column"}`}>
                                        {assistant && <span className="message-author">Genie <span>AI concierge</span></span>}
                                        <div className={`message-bubble${assistant ? " assistant-bubble" : " user-bubble"}`}>
                                            {assistant && message.tools?.length > 0 && (
                                                <ToolTrace tools={message.tools} />
                                            )}
                                            {assistant ? (
                                                message.text ? (
                                                    <Markdown>{message.text}</Markdown>
                                                ) : (
                                                    <span className="assistant-placeholder">
                                                        <Icon name="sparkle" size={16} />
                                                        Finding the right words…
                                                    </span>
                                                )
                                            ) : (
                                                <p>{message.text}</p>
                                            )}
                                        </div>
                                        {message.metrics && (
                                            <span className="message-metrics">
                                                <Icon name="sparkles" size={12} />
                                                {message.metrics.tool_calls} actions
                                                <span>·</span>
                                                {(message.metrics.latency_ms / 1000).toFixed(1)}s
                                            </span>
                                        )}
                                    </div>
                                    {!assistant && <Avatar assistant={false} />}
                                </article>
                            );
                        })}

                        {loading && !messages[messages.length - 1]?.text && (
                            <div className="message-row assistant-row" aria-live="polite">
                                <Avatar assistant />
                                <div className="message-column">
                                    <span className="message-author">Genie <span>is on it</span></span>
                                    <div className="typing-bubble">
                                        <span className="typing-dots"><i /><i /><i /></span>
                                        <span>{activity || "Thinking through your request"}</span>
                                    </div>
                                </div>
                            </div>
                        )}
                        <div ref={bottomRef} />
                    </div>
                )}

                {error && (
                    <div className="chat-error" role="alert">
                        <Icon name="warning" size={17} />
                        <span>{error}</span>
                        <button aria-label="Dismiss chat error" onClick={() => setError("")} type="button">
                            <Icon name="close" size={16} />
                        </button>
                    </div>
                )}
            </div>

            <form className="composer-wrap" onSubmit={sendMessage}>
                <div className="composer">
                    <span className="composer-leading"><Icon name="sparkle" size={18} /></span>
                    <label className="visually-hidden" htmlFor="chat-message">Message Genie</label>
                    <textarea
                        autoComplete="off"
                        disabled={loading}
                        id="chat-message"
                        onChange={(event) => setInput(event.target.value)}
                        onKeyDown={(event) => {
                            if (event.key === "Enter" && !event.shiftKey) {
                                event.preventDefault();
                                sendMessage();
                            }
                        }}
                        placeholder="Ask Genie what’s on the menu…"
                        ref={inputRef}
                        rows={1}
                        value={input}
                    />
                    {loading ? (
                        <button
                            aria-label="Stop generating"
                            className="send-button stop-button"
                            onClick={() => abortRef.current?.abort()}
                            type="button"
                        >
                            <Icon name="stop" size={17} />
                        </button>
                    ) : (
                        <button
                            aria-label="Send message"
                            className="send-button"
                            disabled={!input.trim()}
                            type="submit"
                        >
                            <Icon name="arrowUp" size={19} />
                        </button>
                    )}
                </div>
                <p className="composer-note">
                    <Icon name="shield" size={12} />
                    Genie checks available menu data. Always review your order before confirming.
                </p>
            </form>
        </section>
    );
}
