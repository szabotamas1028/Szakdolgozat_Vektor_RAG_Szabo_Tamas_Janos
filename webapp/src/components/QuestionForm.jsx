import React from "react";
import { styles } from "../styles";

export default function QuestionForm({
  question,
  setQuestion,
  onAsk,
  loading,
}) {
  function handleKeyDown(e) {
    if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) {
      onAsk();
    }
  }

  return (
    <section style={styles.card}>
      <label htmlFor="question" style={styles.label}>
        Kérdés
      </label>

      <textarea
        id="question"
        value={question}
        onChange={(e) => setQuestion(e.target.value)}
        onKeyDown={handleKeyDown}
        placeholder="Például: Ki az adóalany?"
        rows={7}
        style={styles.textarea}
      />

      <div style={styles.actions}>
        <div style={styles.hint}>Ctrl+Enter küldés</div>

        <button
          onClick={onAsk}
          disabled={loading || !question.trim()}
          style={{
            ...styles.button,
            ...(loading || !question.trim() ? styles.buttonDisabled : {}),
          }}
        >
          {loading ? "Lekérdezés..." : "Küldés"}
        </button>
      </div>
    </section>
  );
}