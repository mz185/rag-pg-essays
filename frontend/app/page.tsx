"use client";

import ReactMarkdown from "react-markdown";
import { useState, useRef, useEffect } from "react";

interface Message {
  role: "user" | "assistant";
  content: string;
  sources?: string[];
}

export default function Home() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    const question = input.trim();
    if (!question || loading) return;

    setInput("");
    setMessages((prev) => [...prev, { role: "user", content: question }]);
    setLoading(true);

    try {
      const res = await fetch("http://localhost:8000/query", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question }),
      });

      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || "Something went wrong");
      }

      const data = await res.json();
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: data.answer, sources: data.sources },
      ]);
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : "Something went wrong";
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: `Error: ${message}` },
      ]);
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="min-h-screen bg-[#fafaf8] flex flex-col">
      {/* Header */}
      <header className="border-b border-[#e8e8e4] bg-[#fafaf8] sticky top-0 z-10">
        <div className="max-w-2xl mx-auto px-6 py-4 flex items-center justify-between">
          <div>
            <h1 className="font-serif text-xl text-[#1a1a1a] tracking-tight">
              Ask Paul Graham
            </h1>
            <p className="text-xs text-[#999] mt-0.5">
              Answers grounded in his essays
            </p>
          </div>
          <span className="text-xs font-mono text-[#bbb] bg-[#f0f0ec] px-2 py-1 rounded">
            RAG
          </span>
        </div>
      </header>

      {/* Messages */}
      <div className="flex-1 max-w-2xl mx-auto w-full px-6 py-8 space-y-8">
        {messages.length === 0 && (
          <div className="text-center pt-16">
            <p className="font-serif text-3xl text-[#1a1a1a] mb-3">
              What would you like to know?
            </p>
            <p className="text-sm text-[#999] mb-10">
              Ask anything about startups, writing, work, or life.
            </p>
            <div className="grid grid-cols-1 gap-2 text-left max-w-md mx-auto">
              {[
                "What does Paul Graham say about working hard?",
                "How should founders think about ideas?",
                "What makes great writing?",
              ].map((q) => (
                <button
                  key={q}
                  onClick={() => setInput(q)}
                  className="text-left text-sm text-[#555] border border-[#e8e8e4] rounded-lg px-4 py-3 hover:border-[#ccc] hover:bg-white transition-all"
                >
                  {q}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((msg, i) => (
          <div key={i} className={msg.role === "user" ? "flex justify-end" : ""}>
            {msg.role === "user" ? (
              <div className="bg-[#1a1a1a] text-white text-sm rounded-2xl rounded-tr-sm px-4 py-3 max-w-sm">
                {msg.content}
              </div>
            ) : (
              <div className="space-y-3">
                <div className="prose prose-sm prose-neutral max-w-none text-[#2a2a2a]">
                  <ReactMarkdown>{msg.content}</ReactMarkdown>
                </div>
                {msg.sources && msg.sources.length > 0 && (
                  <div className="flex flex-wrap gap-2 pt-1">
                    {msg.sources.map((s) => (
                      <span
                        key={s}
                        className="text-xs text-[#888] bg-[#f0f0ec] border border-[#e8e8e4] px-2 py-1 rounded font-mono"
                      >
                        {s}
                      </span>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>
        ))}

        {loading && (
          <div className="flex gap-1 items-center h-6">
            <span className="w-1.5 h-1.5 bg-[#bbb] rounded-full animate-bounce [animation-delay:0ms]" />
            <span className="w-1.5 h-1.5 bg-[#bbb] rounded-full animate-bounce [animation-delay:150ms]" />
            <span className="w-1.5 h-1.5 bg-[#bbb] rounded-full animate-bounce [animation-delay:300ms]" />
          </div>
        )}

        <div ref={bottomRef} />
      </div>

      {/* Input */}
      <div className="sticky bottom-0 bg-gradient-to-t from-[#fafaf8] via-[#fafaf8] to-transparent pt-6 pb-6">
        <form
          onSubmit={handleSubmit}
          className="max-w-2xl mx-auto px-6 flex gap-3"
        >
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask a question…"
            disabled={loading}
            className="flex-1 text-sm bg-white border border-[#e8e8e4] rounded-xl px-4 py-3 outline-none focus:border-[#aaa] transition-colors placeholder:text-[#bbb] disabled:opacity-50"
          />
          <button
            type="submit"
            disabled={!input.trim() || loading}
            className="bg-[#1a1a1a] text-white text-sm px-5 py-3 rounded-xl hover:bg-[#333] disabled:opacity-30 disabled:cursor-not-allowed transition-colors"
          >
            Ask
          </button>
        </form>
      </div>
    </main>
  );
}