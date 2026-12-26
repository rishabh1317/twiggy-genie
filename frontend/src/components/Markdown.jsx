import {Fragment} from "react";

function InlineMarkdown({text}) {
    const pattern = /(`[^`]+`|\[[^\]]+\]\([^)]+\)|\*\*.+?\*\*|__.+?__|~~.+?~~|\*[^*]+\*|_[^_]+_)/g;
    const parts = text.split(pattern).filter(Boolean);

    return parts.map((part, index) => {
        if (part.startsWith("`") && part.endsWith("`")) {
            return <code key={index}>{part.slice(1, -1)}</code>;
        }

        const link = part.match(/^\[([^\]]+)\]\(([^)]+)\)$/);
        if (link) {
            let url;
            try {
                url = new URL(link[2]);
            } catch {
                return <Fragment key={index}>{part}</Fragment>;
            }

            if (!["http:", "https:"].includes(url.protocol)) {
                return <Fragment key={index}>{link[1]}</Fragment>;
            }

            return (
                <a
                    key={index}
                    href={url.href}
                    target="_blank"
                    rel="noreferrer"
                >
                    {link[1]}
                </a>
            );
        }

        if ((part.startsWith("**") && part.endsWith("**")) ||
            (part.startsWith("__") && part.endsWith("__"))) {
            return <strong key={index}>{part.slice(2, -2)}</strong>;
        }

        if (part.startsWith("~~") && part.endsWith("~~")) {
            return <del key={index}>{part.slice(2, -2)}</del>;
        }

        if ((part.startsWith("*") && part.endsWith("*")) ||
            (part.startsWith("_") && part.endsWith("_"))) {
            return <em key={index}>{part.slice(1, -1)}</em>;
        }

        return <Fragment key={index}>{part}</Fragment>;
    });
}

function isBlockStart(line) {
    return /^#{1,6}\s/.test(line)
        || /^```/.test(line)
        || /^\s*>\s?/.test(line)
        || /^\s*([-*+]|\d+\.)\s+/.test(line)
        || /^\s*([-*_]\s*){3,}$/.test(line);
}

function tableCells(line) {
    return line.trim().replace(/^\|/, "").replace(/\|$/, "").split("|").map((cell) => cell.trim());
}

function isTableAt(lines, index) {
    if (index + 1 >= lines.length || !lines[index].includes("|")) {
        return false;
    }

    const separators = tableCells(lines[index + 1]);
    return separators.length > 1
        && separators.every((cell) => /^:?-{3,}:?$/.test(cell));
}

export default function Markdown({children}) {
    const lines = String(children || "").replace(/\r\n?/g, "\n").split("\n");
    const blocks = [];
    let index = 0;

    while (index < lines.length) {
        const line = lines[index];
        if (!line.trim()) {
            index += 1;
            continue;
        }

        if (/^```/.test(line)) {
            const language = line.slice(3).trim();
            const code = [];
            index += 1;
            while (index < lines.length && !/^```/.test(lines[index])) {
                code.push(lines[index]);
                index += 1;
            }
            index += 1;
            blocks.push(
                <pre key={blocks.length}>
                    <code className={language ? `language-${language}` : undefined}>
                        {code.join("\n")}
                    </code>
                </pre>
            );
            continue;
        }

        const heading = line.match(/^(#{1,6})\s+(.+)$/);
        if (heading) {
            const level = heading[1].length;
            const content = <InlineMarkdown text={heading[2]} />;
            const Heading = `h${level}`;
            blocks.push(<Heading key={blocks.length}>{content}</Heading>);
            index += 1;
            continue;
        }

        if (/^\s*([-*_]\s*){3,}$/.test(line)) {
            blocks.push(<hr key={blocks.length} />);
            index += 1;
            continue;
        }

        if (/^\s*>\s?/.test(line)) {
            const quote = [];
            while (index < lines.length && /^\s*>\s?/.test(lines[index])) {
                quote.push(lines[index].replace(/^\s*>\s?/, ""));
                index += 1;
            }
            blocks.push(
                <blockquote key={blocks.length}>
                    <InlineMarkdown text={quote.join(" ")} />
                </blockquote>
            );
            continue;
        }

        if (isTableAt(lines, index)) {
            const headers = tableCells(lines[index]);
            const rows = [];
            index += 2;
            while (index < lines.length && lines[index].includes("|") && lines[index].trim()) {
                rows.push(tableCells(lines[index]));
                index += 1;
            }
            blocks.push(
                <div className="markdown-table-wrap" key={blocks.length}>
                    <table>
                        <thead>
                            <tr>{headers.map((cell, cellIndex) => (
                                <th key={cellIndex}><InlineMarkdown text={cell} /></th>
                            ))}</tr>
                        </thead>
                        <tbody>
                            {rows.map((row, rowIndex) => (
                                <tr key={rowIndex}>
                                    {headers.map((_, cellIndex) => (
                                        <td key={cellIndex}>
                                            <InlineMarkdown text={row[cellIndex] || ""} />
                                        </td>
                                    ))}
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            );
            continue;
        }

        const firstListItem = line.match(/^\s*([-*+]|\d+\.)\s+(.+)$/);
        if (firstListItem) {
            const ordered = /^\d+\./.test(firstListItem[1]);
            const List = ordered ? "ol" : "ul";
            const items = [];
            while (index < lines.length) {
                const item = lines[index].match(/^\s*([-*+]|\d+\.)\s+(.+)$/);
                if (!item || /^\d+\./.test(item[1]) !== ordered) {
                    break;
                }
                items.push(<li key={items.length}><InlineMarkdown text={item[2]} /></li>);
                index += 1;
            }
            blocks.push(<List key={blocks.length}>{items}</List>);
            continue;
        }

        const paragraph = [line];
        index += 1;
        while (
            index < lines.length
            && lines[index].trim()
            && !isBlockStart(lines[index])
            && !isTableAt(lines, index)
        ) {
            paragraph.push(lines[index]);
            index += 1;
        }
        blocks.push(
            <p key={blocks.length}>
                <InlineMarkdown text={paragraph.join(" ")} />
            </p>
        );
    }

    return <div className="markdown-content">{blocks}</div>;
}
