import {useState} from "react";

import Icon from "./Icon";

const toolDetails = {
    search_restaurants: {label: "Searching restaurants", icon: "pin"},
    get_menu: {label: "Checking a menu", icon: "utensils"},
    add_to_cart: {label: "Updating your cart", icon: "cart"},
    view_cart: {label: "Reviewing your cart", icon: "receipt"},
    preview_order: {label: "Preparing order preview", icon: "receipt"},
    place_order: {label: "Placing your order", icon: "check"},
    track_order: {label: "Checking order status", icon: "truck"},
    cancel_order: {label: "Updating order status", icon: "close"}
};

function statusCopy(status) {
    if (status === "running") {
        return "Working";
    }
    return status === "success" ? "Complete" : "Needs attention";
}

export default function ToolTrace({tools}) {
    const [open, setOpen] = useState(true);

    if (!tools.length) {
        return null;
    }

    const completeCount = tools.filter((tool) => tool.status === "success").length;
    const failedCount = tools.filter((tool) => tool.status === "failed").length;

    return (
        <section className={`tool-trace${open ? " is-open" : ""}`}>
            <button
                aria-expanded={open}
                className="tool-trace-toggle"
                onClick={() => setOpen((current) => !current)}
                type="button"
            >
                <span className="tool-trace-mark"><Icon name="sparkles" size={15} /></span>
                <span className="tool-trace-summary">
                    <strong>How Genie found this</strong>
                    <small>
                        {tools.length} {tools.length === 1 ? "action" : "actions"}
                        {failedCount ? ` · ${failedCount} needs attention` : ` · ${completeCount} complete`}
                    </small>
                </span>
                <Icon className={`trace-chevron${open ? " rotated" : ""}`} name="chevronDown" size={16} />
            </button>
            {open && (
                <ol className="tool-trace-list">
                    {tools.map((tool, index) => {
                        const detail = toolDetails[tool.name] || {
                            label: tool.name.replaceAll("_", " "),
                            icon: "sparkle"
                        };
                        return (
                            <li className={`tool-trace-item is-${tool.status}`} key={`${tool.name}-${index}`}>
                                <span className="tool-trace-icon"><Icon name={detail.icon} size={15} /></span>
                                <span className="tool-trace-name">{detail.label}</span>
                                <span className={`tool-trace-state state-${tool.status}`}>
                                    {tool.status === "running" ? (
                                        <span className="mini-spinner" />
                                    ) : (
                                        <Icon name={tool.status === "success" ? "checkCircle" : "warning"} size={14} />
                                    )}
                                    {statusCopy(tool.status)}
                                </span>
                                {Number.isFinite(tool.duration_ms) && (
                                    <span className="tool-trace-duration">{Math.round(tool.duration_ms)} ms</span>
                                )}
                            </li>
                        );
                    })}
                </ol>
            )}
        </section>
    );
}
