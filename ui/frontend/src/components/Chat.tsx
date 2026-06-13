import { useState } from "react";
import { ChatMessage, streamQuery } from "../api/client";

export default function Chat() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const send = async () => {
    const query = input.trim();
    if (!query || loading) return;

    setInput("");
    setError("");
    setMessages((prev) => [...prev, { role: "user", content: query }]);
    setLoading(true);

    let answer = "";
    setMessages((prev) => [...prev, { role: "assistant", content: "" }]);

    await streamQuery(
      query,
      (token) => {
        answer += token;
        setMessages((prev) => {
          const copy = [...prev];
          copy[copy.length - 1] = { role: "assistant", content: answer };
          return copy;
        });
      },
      () => undefined,
      (done) => {
        const citations = (done.citations as Array<{ filename: string; page: number }>) ?? [];
        setMessages((prev) => {
          const copy = [...prev];
          copy[copy.length - 1] = { role: "assistant", content: answer, citations };
          return copy;
        });
        setLoading(false);
      },
      (message) => {
        setError(message);
        setLoading(false);
      },
    );
  };

  return (
    <section className="chat">
      <div className="messages">
        {messages.map((msg, idx) => (
          <div key={idx} className={`message ${msg.role}`}>
            <div className="role">{msg.role}</div>
            <div>{msg.content}</div>
            {msg.citations && msg.citations.length > 0 && (
              <div className="citations">
                Citations: {msg.citations.map((c) => `${c.filename} p.${c.page}`).join(", ")}
              </div>
            )}
          </div>
        ))}
        {error && <div className="error">{error}</div>}
      </div>
      <form
        className="composer"
        onSubmit={(e) => {
          e.preventDefault();
          void send();
        }}
      >
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about your engineering documents..."
          disabled={loading}
        />
        <button type="submit" disabled={loading || !input.trim()}>
          {loading ? "Thinking..." : "Ask"}
        </button>
      </form>
    </section>
  );
}
