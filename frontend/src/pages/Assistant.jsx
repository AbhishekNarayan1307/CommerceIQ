
import { useState, useRef, useEffect } from "react";

import {
  Bot,
  Send,
  User,
  Sparkles,
  Database,
  BookOpen,
  LoaderCircle
} from "lucide-react";

import api from "../api/client";

import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { useDataset } from "../contexts/DatasetContext";






const suggestions = [
  "What is our total revenue?",
  "How do we retain AtRisk customers?",
  "What strategies should we use for Champions?",
  "Show me our customer segments."
];

function Assistant() {
  
  const { activeDatasetId } = useDataset();
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const messagesEndRef = useRef(null);


  useEffect(() => {
    setMessages([]);
    setError("");
    setQuestion("");
  }, [activeDatasetId]);
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({
      behavior: "smooth"
    });
  }, [messages, loading]);

  const sendMessage = async (event, customQuestion) => {
    event?.preventDefault();

    const userQuestion = (
      customQuestion ?? question
    ).trim();

    if (!userQuestion || loading) return;

    if (!activeDatasetId) {
      setError("Please select a dataset before asking a question.");
      return;
    }

    setQuestion("");
    setError("");
    setLoading(true);

    setMessages((previous) => [
      ...previous,
      {
        role: "user",
        content: userQuestion
      }
    ]);

    try {
      const response = await api.post("/chat", {
        dataset_id: Number(activeDatasetId),
        question: userQuestion
      });

      const result = response.data;

      setMessages((previous) => [
        ...previous,
        {
          role: "assistant",
          content: result.answer,
          route: result.route_used,
          sources: result.sources || []
        }
      ]);

    } catch (err) {
      console.error("Chat error:", err);

      setError(
        err.response?.data?.detail ||
        "Unable to get a response. Please try again."
      );

    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex h-[calc(100vh-5rem)] min-h-[600px] flex-col">

      {/* Header */}
      <header className="mb-6">
        <p className="text-xs uppercase tracking-[0.2em] text-platinum-muted">
          Workspace / Intelligence
        </p>

        <div className="mt-3 flex items-center gap-3">
          <div className="rounded-xl border border-obsidian-border bg-obsidian-elevated p-3">
            <BrainIcon />
          </div>

          <div>
            <h1 className="text-3xl font-semibold">
              AI Assistant
            </h1>

            <p className="mt-1 text-sm text-platinum-muted">
              Ask questions about your retail business.
            </p>
          </div>
        </div>
      </header>

      {/* Chat Container */}
      <section className="panel flex min-h-0 flex-1 flex-col overflow-hidden">

        {/* Assistant Identity */}
        <div className="flex items-center justify-between border-b border-obsidian-border p-4">
          <div className="flex items-center gap-3">
            <div className="rounded-lg bg-obsidian-elevated p-2">
              <Bot size={20} className="text-platinum" />
            </div>

            <div>
              <p className="text-sm font-medium">
                CommerceIQ Intelligence
              </p>

              <p className="text-xs text-platinum-muted">
                SQL Analytics + RAG Knowledge Assistant
              </p>
            </div>
          </div>

          <span className="flex items-center gap-2 text-xs text-status-success">
            <span className="h-2 w-2 rounded-full bg-status-success" />
            Online
          </span>
        </div>

        {/* Messages */}
        <div className="flex-1 space-y-6 overflow-y-auto p-5 sm:p-6">

          {messages.length === 0 && (
            <div className="mx-auto mt-10 max-w-xl text-center">
              <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-2xl border border-obsidian-border bg-obsidian-elevated">
                <Sparkles size={30} className="text-platinum" />
              </div>

              <h2 className="mt-6 text-xl font-semibold">
                Your retail intelligence companion
              </h2>

              <p className="mt-3 text-sm text-platinum-muted">
                Ask numerical questions about your data or
                business questions about customer retention,
                product strategy and retail performance.
              </p>

              <div className="mt-8 grid grid-cols-1 gap-3 sm:grid-cols-2">
                {suggestions.map((suggestion) => (
                  <button
                    key={suggestion}
                    onClick={() => sendMessage(null, suggestion)}
                    disabled={loading}
                    className="rounded-lg border border-obsidian-border bg-obsidian-elevated p-4 text-left text-sm text-platinum-light transition-colors hover:border-platinum-muted hover:bg-obsidian-card"
                  >
                    {suggestion}
                  </button>
                ))}
              </div>
            </div>
          )}

          {messages.map((message, index) => (
            <div
              key={index}
              className={`flex gap-3 ${
                message.role === "user"
                  ? "flex-row-reverse"
                  : "flex-row"
              }`}
            >
              <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-obsidian-border bg-obsidian-elevated">
                {message.role === "user" ? (
                  <User size={18} />
                ) : (
                  <Bot size={18} />
                )}
              </div>

              <div
                className={`max-w-[85%] rounded-xl border p-4 sm:max-w-[75%] ${
                  message.role === "user"
                    ? "border-obsidian-border bg-obsidian-elevated"
                    : "border-obsidian-border bg-obsidian-sidebar"
                }`}
              >
                <div className="text-sm leading-6 text-platinum-light">
                    <ReactMarkdown
                        remarkPlugins={[remarkGfm]}
                        components={{
                        p: ({ children }) => <p className="mb-3 last:mb-0">{children}</p>,
                        strong: ({ children }) => (
                            <strong className="font-bold text-white">{children}</strong>
                        ),
                        ul: ({ children }) => (
                            <ul className="mb-3 list-disc space-y-1 pl-5">{children}</ul>
                        ),
                        ol: ({ children }) => (
                            <ol className="mb-3 list-decimal space-y-1 pl-5">{children}</ol>
                        ),
                        li: ({ children }) => <li>{children}</li>,
                        code: ({ children }) => (
                            <code className="rounded bg-obsidian-elevated px-1 py-0.5">
                            {children}
                            </code>
                        ),
                        }}
                    >
                        {message.content}
                    </ReactMarkdown>
                    </div>

                {message.role === "assistant" && (
                  <div className="mt-4 border-t border-obsidian-border pt-3">

                    <div className="flex flex-wrap items-center gap-2">
                      {message.route && (
                        <span className="flex items-center gap-1 rounded-md border border-obsidian-border bg-obsidian-elevated px-2 py-1 text-xs text-platinum-muted">
                          {message.route === "rag" ? (
                            <BookOpen size={12} />
                          ) : (
                            <Database size={12} />
                          )}

                          {message.route === "rag"
                            ? "Knowledge Assistant"
                            : "SQL Analytics"}
                        </span>
                      )}
                    </div>

                    {message.sources?.length > 0 && (
                      <div className="mt-3">
                        <p className="mb-2 text-xs text-platinum-muted">
                          Sources
                        </p>

                        <div className="flex flex-wrap gap-2">
                          {message.sources.map((source) => (
                            <span
                              key={source}
                              className="rounded-md bg-obsidian-elevated px-2 py-1 text-xs text-platinum-muted"
                            >
                              {source}
                            </span>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                )}
              </div>
            </div>
          ))}

          {loading && (
            <div className="flex items-center gap-3 text-sm text-platinum-muted">
              <LoaderCircle size={18} className="animate-spin" />
              CommerceIQ is analyzing your question...
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>

        {/* Error */}
        {error && (
          <div className="mx-5 mb-3 rounded-lg border border-red-500/30 bg-red-500/10 p-3 text-sm text-red-300">
            {error}
          </div>
        )}

        {/* Message Input */}
        <form
          onSubmit={(event) => sendMessage(event)}
          className="border-t border-obsidian-border p-4"
        >
          <div className="flex items-center gap-3 rounded-xl border border-obsidian-border bg-obsidian-elevated px-4 py-2 focus-within:border-platinum-muted">

            <input
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              placeholder="Ask CommerceIQ anything..."
              disabled={loading}
              className="min-w-0 flex-1 bg-transparent py-2 text-sm text-white outline-none placeholder:text-platinum-muted"
            />

            <button
              type="submit"
              disabled={!question.trim() || loading}
              className="rounded-lg bg-platinum p-3 text-obsidian transition-colors hover:bg-platinum-light disabled:cursor-not-allowed disabled:opacity-40"
            >
              <Send size={17} />
            </button>
          </div>

          <p className="mt-3 text-center text-xs text-platinum-muted">
            AI-generated responses may contain errors.
            Verify important business decisions against your data.
          </p>
        </form>

      </section>
    </div>
  );
}

function BrainIcon() {
  return <Sparkles size={22} className="text-platinum" />;
}

export default Assistant;
