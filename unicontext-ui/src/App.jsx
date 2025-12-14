// src/App.jsx
import { useState } from "react";

const API_BASE = "http://127.0.0.1:8000";

function App() {
  const [courseId, setCourseId] = useState("cs573-fall25");
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState("");
  const [contexts, setContexts] = useState([]);
  const [loading, setLoading] = useState(false);

  const askQuestion = async () => {
    if (!question.trim()) return;
    setLoading(true);
    setAnswer("");
    setContexts([]);

    const resp = await fetch(`${API_BASE}/courses/${courseId}/qa`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query: question, top_k: 6 }),
    });

    const data = await resp.json();
    setAnswer(data.answer || "");
    setContexts(data.contexts || []);
    setLoading(false);
  };

  const handleFileUpload = async (e) => {
    const file = e.target.files[0];
    if (!file) return;

    const formData = new FormData();
    formData.append("file", file);
    formData.append("source_type", "syllabus");
    formData.append("section", "Full document");
    formData.append("tags", "syllabus,upload");

    await fetch(`${API_BASE}/courses/${courseId}/ingest/file`, {
      method: "POST",
      body: formData,
    });

    alert("File ingested!");
  };

  return (
    <div style={{ padding: "1.5rem", maxWidth: 900, margin: "0 auto" }}>
      <h1>UniContext</h1>

      <div style={{ marginBottom: "1rem" }}>
        <label>
          Course ID:{" "}
          <input
            value={courseId}
            onChange={(e) => setCourseId(e.target.value)}
          />
        </label>
      </div>

      <div style={{ marginBottom: "1rem" }}>
        <label>
          Ingest syllabus/notes (PDF):
          <input type="file" onChange={handleFileUpload} />
        </label>
      </div>

      <div style={{ marginBottom: "1rem" }}>
        <textarea
          rows={3}
          style={{ width: "100%" }}
          placeholder="Ask a question about this course..."
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
        />
        <button onClick={askQuestion} disabled={loading}>
          {loading ? "Asking..." : "Ask"}
        </button>
      </div>

      <div style={{ marginTop: "1rem" }}>
        <h2>Answer</h2>
        <p>{answer}</p>
      </div>

      <div style={{ marginTop: "1rem" }}>
        <h3>Retrieved Contexts</h3>
        {contexts.map((c, idx) => (
          <div
            key={idx}
            style={{
              border: "1px solid #ddd",
              padding: "0.5rem",
              marginBottom: "0.5rem",
            }}
          >
            <div style={{ fontSize: "0.9rem", color: "#555" }}>
              {c.metadata?.source_type} – {c.metadata?.source_name} –{" "}
              {c.metadata?.section}
            </div>
            <div>{c.text}</div>
          </div>
        ))}
      </div>
    </div>
  );
}

export default App;
