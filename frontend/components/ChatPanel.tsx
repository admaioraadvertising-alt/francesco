"use client";

import { useEffect, useRef, useState } from "react";
import { ApiError, getChatHistory, postChatMessage } from "@/lib/api";
import type { ChatHistoryItem } from "@/lib/types";

const SUGGESTIONS = [
  "Why did you rank this opportunity first?",
  "Find more competitors.",
  "Go deeper into this audience.",
  "Give me stronger offer ideas.",
];

export default function ChatPanel({
  projectId,
  onReportUpdated,
}: {
  projectId: string;
  onReportUpdated: () => void;
}) {
  const [messages, setMessages] = useState<ChatHistoryItem[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    getChatHistory(projectId)
      .then(setMessages)
      .catch(() => setMessages([]));
  }, [projectId]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  async function send(text: string) {
    if (!text.trim() || loading) return;
    setError(null);
    setInput("");
    setMessages((prev) => [...prev, { role: "user", content: text, created_at: new Date().toISOString() }]);
    setLoading(true);
    try {
      const result = await postChatMessage(projectId, text);
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: result.reply, created_at: new Date().toISOString() },
      ]);
      if (result.report_updated) onReportUpdated();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to send message.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="card flex h-full flex-col">
      <div className="border-b border-line p-4">
        <h3 className="text-sm font-semibold text-ink">Ask AMA Researcher</h3>
        <p className="text-xs text-muted">Grounded in this project's saved research.</p>
      </div>

      <div className="flex-1 space-y-3 overflow-y-auto p-4">
        {messages.length === 0 && (
          <div className="space-y-2">
            <p className="text-xs text-muted">Try asking:</p>
            {SUGGESTIONS.map((s) => (
              <button
                key={s}
                onClick={() => send(s)}
                className="block w-full rounded-lg border border-line px-3 py-2 text-left text-xs text-ink hover:bg-gray-50"
              >
                {s}
              </button>
            ))}
          </div>
        )}
        {messages.map((m, i) => (
          <div key={i} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
            <div
              className={`max-w-[85%] rounded-xl px-3 py-2 text-sm ${
                m.role === "user" ? "bg-brand-500 text-white" : "bg-gray-100 text-ink"
              }`}
            >
              {m.content}
            </div>
          </div>
        ))}
        {loading && <p className="text-xs text-muted">Thinking…</p>}
        {error && <p className="text-xs text-red-600">{error}</p>}
        <div ref={bottomRef} />
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          send(input);
        }}
        className="flex gap-2 border-t border-line p-3"
      >
        <input
          className="input"
          placeholder="Ask a question or give an instruction…"
          value={input}
          onChange={(e) => setInput(e.target.value)}
        />
        <button type="submit" disabled={loading} className="btn-primary shrink-0">
          Send
        </button>
      </form>
    </div>
  );
}
